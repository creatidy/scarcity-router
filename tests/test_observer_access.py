"""Observer role isolation and versioned HTTP projection tests."""

from __future__ import annotations

import json
import http.client
import os
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace
from typing import cast, override
from unittest import TestCase
from unittest.mock import Mock, patch

from scarcity_router.control_api import ControlPlane, ProducerEvent, ProducerEventSnapshot, ProducerReplay
from scarcity_router.errors import CapacityValidationError
from scarcity_router.gateway_adapters import AdapterRegistry
from scarcity_router.gateway_contracts import hash_client_key
from scarcity_router.capacity import CapacityWindow
from scarcity_router.model_inventory import DiscoveredModel, ModelInventoryReport, SourceInventory
from scarcity_router.observer_contract import project_route_decision, project_snapshot
from scarcity_router.providers.openai_http_presets import STRATA_COMPACT_MODEL
from scarcity_router.resource_state import QuotaFact, ResourceHealth, ResourceIdentity, ResourceRegistration, ResourceStateSnapshot, WorkerStateReport
from scarcity_router.routing_core import ClientAuthorization, RouteDecision
from scarcity_router.selector import canonical_instant
from scarcity_router.selection_types import ModelIdentity
from scarcity_router.server_config import ResourceConfig, ServerConfiguration, SourceConfig, SourceContextEvidence
from scarcity_router.server_store import MIGRATIONS, STORE_FILE_NAME, ServerStore, ServerStoreError
from scarcity_router.worker_identity_store import WorkerIdentityError
from tests.openai_http_fixtures import ScriptedProviderServer
from tests.server_fixtures import ServerHarness, T_NOW, resource_document


class ObserverAccessTests(ServerHarness):
    plane: ControlPlane
    observer_id: str = ""
    observer_key: str = ""

    @override
    def setUp(self) -> None:
        super().setUp()
        self.onboard()
        issued = self.plane.service_issue_client_key({"label": "synthetic observer", "role": "observer"})
        self.observer_id = cast(str, issued["client_id"])
        self.observer_key = cast(str, issued["api_key"])

    def observer(self, method: str, path: str, payload: object | None = None) -> tuple[int, object]:
        status, body, _ = self.exchange(method, path, payload, headers={"Authorization": f"Bearer {self.observer_key}"}, with_session=False)
        return status, body

    def test_strata_stream_observer_uses_exact_completed_response_id(self) -> None:
        provider = ScriptedProviderServer()
        provider.start()
        self.addCleanup(provider.stop)
        resource_id = "strata-compact"
        identity = ResourceIdentity(resource_id=resource_id, channel="server_direct_http",
                                   provider="strata", model=STRATA_COMPACT_MODEL, entitlement="local_ungated")
        endpoint = {"provider_id": "strata", "adapter_id": "strata-local", "base_url": provider.origin}
        self.assertEqual(400, self.admin_post("/control/providers", {
            **endpoint, "base_url": "https://example.invalid",
        })[0])
        self.assertEqual(200, self.admin_post("/control/providers", endpoint)[0])
        resource = resource_document(resource_id, provider="strata", model=STRATA_COMPACT_MODEL,
                                     entitlement="local_ungated", endpoint_id="strata")
        registration = cast(dict[str, object], resource["registration"])
        # Synthetic operator limits, not claims about the Strata runtime.
        registration["capabilities"] = {"context_limit_tokens": 8192, "output_limit_tokens": 4096,
                                        "output_limit_control": True}
        self.assertEqual(200, self.admin_post("/control/resources", resource)[0])
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=identity, observed_at=T_NOW, health=ResourceHealth(status="ok"),
        ))

        scoped = self.plane.service_issue_client_key({
            "label": "execution observer", "role": "observer", "observe_execution_client_id": self.client_id,
        })
        route_only = self.plane.service_issue_client_key({
            "label": "decision observer", "role": "observer", "observe_route_client_id": self.client_id,
        })
        other_client = self.plane.service_issue_client_key({"label": "unrelated inference client"})
        unrelated = self.plane.service_issue_client_key({
            "label": "other client's observer", "role": "observer", "observe_execution_client_id": other_client["client_id"],
        })
        provider.enqueue_stream([
            {"choices": [{"index": 0, "delta": {"role": "assistant", "content": "fixture reply"}, "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
        ])
        # The control-plane fixture issues deadlines relative to T_NOW.
        pin = f"sr-pin:{resource_id}/strata/{STRATA_COMPACT_MODEL}/unconfigured"
        at_limits = {"model": pin, "stream": True, "messages": [{"role": "user", "content": "a" * (8192 * 4)}],
                     "max_completion_tokens": 4096}
        headers = {"Authorization": f"Bearer {self.client_key}"}
        with patch("scarcity_router.providers.openai_http_adapter.datetime", wraps=datetime) as clock:
            cast(Mock, clock.now).return_value = datetime.fromisoformat(T_NOW)
            status, response, _ = self.exchange("POST", "/v1/chat/completions", at_limits,
                                                headers=headers, with_session=False)
        self.assertEqual(200, status, response)
        assert isinstance(response, str)
        self.assertIn("fixture reply", response)
        self.assertIn("data: [DONE]", response)
        request = provider.last_request
        self.assertEqual("/v1/chat/completions", request.path)
        self.assertNotIn("authorization", {name.lower() for name in request.headers})
        self.assertEqual({**at_limits, "model": STRATA_COMPACT_MODEL, "stream_options": {"include_usage": True}},
                         request.json)
        for override, code in (
            ({"messages": [{"role": "user", "content": "a" * (8192 * 4 + 1)}]}, "context_limit_insufficient"),
            ({"max_completion_tokens": 4097}, "output_limit_insufficient"),
            ({"reasoning_effort": "high"}, "reasoning_effort_unverified"),
        ):
            with self.subTest(code=code):
                refused, error, _ = self.exchange("POST", "/v1/chat/completions", {**at_limits, **override},
                                                  headers=headers, with_session=False)
                self.assertEqual(400, refused, error)
                self.assertEqual(code, cast(dict[str, dict[str, object]], error)["error"]["code"])
                self.assertIs(request, provider.last_request)
        first_frame = next(line[6:] for line in response.splitlines() if line.startswith("data: {"))
        request_id = cast(dict[str, object], json.loads(first_frame))["id"]

        provider.enqueue_stream([
            {"choices": [{"index": 0, "delta": {"reasoning_content": "reason"}, "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": 0, "id": "call-test",
                "type": "function", "function": {"name": "read_marker", "arguments": "{}"}}]},
                "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}]},
        ])
        tool = {"type": "function", "function": {"name": "read_marker", "parameters": {"type": "object"}}}
        initial = {"model": f"sr-pin:{resource_id}/strata/{STRATA_COMPACT_MODEL}/unconfigured",
                   "stream": True, "tools": [tool], "messages": [{"role": "user", "content": "read"}]}
        with patch("scarcity_router.providers.openai_http_adapter.datetime", wraps=datetime) as clock:
            cast(Mock, clock.now).return_value = datetime.fromisoformat(T_NOW)
            status, streamed, _ = self.exchange("POST", "/v1/chat/completions", initial,
                headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(200, status, streamed)
        assert isinstance(streamed, str)
        self.assertIn('"reasoning_content":"reason"', streamed.replace(" ", ""))
        self.assertIn("call-test", streamed)
        provider.enqueue_stream([
            {"choices": [{"index": 0, "delta": {"content": "completed"}, "finish_reason": None}]},
            {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
        ])
        continued = {**initial, "messages": [
            {"role": "user", "content": "read"},
            {"role": "assistant", "content": None, "reasoning_content": "reason", "tool_calls": [
                {"id": "call-test", "type": "function", "function": {"name": "read_marker", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": "call-test", "content": "marker"},
        ]}
        with patch("scarcity_router.providers.openai_http_adapter.datetime", wraps=datetime) as clock:
            cast(Mock, clock.now).return_value = datetime.fromisoformat(T_NOW)
            status, completed, _ = self.exchange("POST", "/v1/chat/completions", continued,
                headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(200, status, completed)
        assert isinstance(completed, str)
        self.assertIn("completed", completed)
        sent = cast(dict[str, object], provider.last_request.json)
        sent_messages = cast(list[dict[str, object]], sent["messages"])
        self.assertEqual("reason", sent_messages[-2]["reasoning_content"])
        self.assertEqual("marker", sent_messages[-1]["content"])

        def lookup(key: object, identifier: object = request_id) -> tuple[int, object]:
            http_status, body, _ = self.exchange("POST", "/observer/v1/execution", {"request_id": identifier},
                headers={"Authorization": f"Bearer {key}"}, with_session=False)
            return http_status, body

        self.assertEqual((200, {"schema_version": 1, "request_id": request_id, "executed_target": {
            "resource_id": resource_id, "provider": "strata", "model": STRATA_COMPACT_MODEL, "variant": "unconfigured",
        }}), lookup(scoped["api_key"]))
        self.assertEqual(404, lookup(scoped["api_key"], "chatcmpl-" + "0" * 32)[0])
        self.assertEqual(400, lookup(scoped["api_key"], "rd-" + "0" * 32)[0])
        self.assertEqual(400, lookup(scoped["api_key"], "resp-" + "0" * 32)[0])
        self.assertEqual(401, lookup(self.client_key)[0])
        for key in (self.observer_key, route_only["api_key"], unrelated["api_key"]):
            self.assertEqual(404, lookup(key)[0])
        self.plane.service_revoke_client_key(self.client_id)
        self.assertEqual(404, lookup(scoped["api_key"])[0])
        self.plane.service_revoke_client_key(cast(str, scoped["client_id"]))
        self.assertEqual(401, lookup(scoped["api_key"])[0])

    def test_strata_reasoning_attestation_is_bound_to_the_exact_resource(self) -> None:
        provider = ScriptedProviderServer()
        provider.start()
        self.addCleanup(provider.stop)
        self.assertEqual(200, self.admin_post("/control/providers", {
            "provider_id": "strata", "adapter_id": "strata-local", "base_url": provider.origin,
        })[0])
        for resource_id, build in (("default", None), ("unverified", None), ("verified", "0.1.75.2"), ("other-build", "0.1.75.3")):
            resource = resource_document(resource_id, provider="strata", model=STRATA_COMPACT_MODEL,
                                         entitlement="local_ungated", endpoint_id="strata")
            registration = cast(dict[str, object], resource["registration"])
            identity = cast(dict[str, object], registration["identity"])
            if resource_id != "default":
                identity["variant"] = "none"
            registration["capabilities"] = {"context_limit_tokens": 8192}
            if build is not None:
                resource["strata_reasoning_build"] = build
                registration["capabilities"] = {
                    "context_limit_tokens": 8192, "output_limit_tokens": 256,
                    "total_context_window_tokens": 262144,
                }
            status, body = self.admin_post("/control/resources", resource)
            self.assertEqual(400 if resource_id == "other-build" else 200, status, body)
            if status == 200:
                self.plane.apply_resource_observation(ResourceStateSnapshot(
                    schema_version=1, identity=ResourceIdentity.from_dict(identity), observed_at=T_NOW,
                    health=ResourceHealth(status="ok"),
                ))

        headers = {"Authorization": f"Bearer {self.client_key}"}
        for assertion in ({"enable_thinking": True}, {"thinking": {"type": "enabled"}}):
            status, body, _ = self.exchange("POST", "/v1/chat/completions", {
                "model": f"sr-pin:verified/strata/{STRATA_COMPACT_MODEL}/none", "stream": True,
                "reasoning_effort": "none", "messages": [{"role": "user", "content": "fixture input"}],
                **assertion,
            }, headers=headers, with_session=False)
            self.assertEqual(400, status, body)
            self.assertEqual("conflicting_reasoning_parameters", cast(dict[str, dict[str, object]], body)["error"]["code"])
        self.assertFalse(provider.requests)
        high = resource_document("verified-high", provider="strata", model=STRATA_COMPACT_MODEL,
                                 entitlement="local_ungated", endpoint_id="strata")
        high_registration = cast(dict[str, object], high["registration"])
        high_registration["identity"] = {**identity, "resource_id": "verified-high", "variant": "high"}
        high_registration["capabilities"] = {"context_limit_tokens": 4096, "output_limit_tokens": 128}
        high["strata_reasoning_build"] = "0.1.75.2"
        self.assertEqual("verified-high", self.plane.service_add_resource(high))
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=ResourceIdentity.from_dict(high_registration["identity"]),
            observed_at=T_NOW, health=ResourceHealth(status="ok"),
        ))
        for suffix in ("", "~high"):
            for assertion in ({"enable_thinking": False}, {"thinking": {"type": "disabled"}}):
                status, body, _ = self.exchange("POST", "/v1/chat/completions", {
                    "model": f"sr-pin:verified-high/strata/{STRATA_COMPACT_MODEL}/high{suffix}",
                    "stream": True, "messages": [{"role": "user", "content": "fixture input"}], **assertion,
                }, headers=headers, with_session=False)
                self.assertEqual(400, status, body)
                self.assertEqual("conflicting_reasoning_parameters", cast(dict[str, dict[str, object]], body)["error"]["code"])
        self.assertFalse(provider.requests)
        unauthorized = self.plane.service_issue_client_key({
            "label": "other provider", "authorization": ClientAuthorization(allowed_providers=("openai",)).to_dict(),
        })
        status, body, _ = self.exchange("GET", "/v1/models", headers=headers, with_session=False)
        self.assertEqual(200, status, body)
        extension = cast(dict[str, dict[str, object]], body)["x_scarcity_router"]
        prefix = f"sr-effort/v1/strata/{STRATA_COMPACT_MODEL}/"
        variants = {str(item["id"]): cast(dict[str, object], item["x_scarcity_router"])
                    for item in cast(dict[str, list[dict[str, object]]], body)["data"]
                    if str(item["id"]).startswith(prefix)}
        self.assertEqual({prefix + "high": 128, prefix + "none": 256},
                         {model: meta["max_output_tokens"] for model, meta in variants.items()})
        self.assertEqual(1, extension["capabilities_version"])
        pins = cast(list[dict[str, object]], extension["pinned_routes"])
        self.assertEqual([
            (f"sr-pin:verified-high/strata/{STRATA_COMPACT_MODEL}/high", "high", 4096, 128, None),
            (f"sr-pin:verified/strata/{STRATA_COMPACT_MODEL}/none", "none", 8192, 256, 262144),
        ], [(pin["model"], pin["default_reasoning_effort"], pin["effective_input_limit_tokens"],
             pin["effective_output_limit_tokens"], pin["total_context_window_tokens"]) for pin in pins])
        self.assertEqual({"mode": "enumerated", "allowed_levels": ["none"]}, pins[1]["reasoning"])
        self.assertEqual(200, (excluded := self.exchange(
            "GET", "/v1/models", headers={"Authorization": f"Bearer {unauthorized['api_key']}"},
            with_session=False,
        ))[0])
        self.assertNotIn("x_scarcity_router", cast(dict[str, object], excluded[1]))
        self.assertNotIn(STRATA_COMPACT_MODEL, str(excluded[1]))
        status, body, _ = self.exchange("POST", "/v1/chat/completions", {
            "model": pins[0]["model"], "reasoning_effort": "high", "max_completion_tokens": 129,
            "messages": [{"role": "user", "content": "fixture input"}],
        }, headers=headers, with_session=False)
        self.assertEqual(400, status, body)
        self.assertEqual("output_limit_insufficient", cast(dict[str, dict[str, object]], body)["error"]["code"])
        self.assertFalse(provider.requests)
        for effort in ("none", "high"):
            status, body, _ = self.exchange("POST", "/v1/chat/completions", {
                "model": f"sr-pin:verified/strata/{STRATA_COMPACT_MODEL}/none", "stream": True,
                "reasoning_effort": effort, "messages": [{"role": "user", "content": "fixture input"}],
            }, headers={"Authorization": f"Bearer {unauthorized['api_key']}"}, with_session=False)
            self.assertEqual(403, status, body)
            self.assertEqual("unauthorized_target", cast(dict[str, dict[str, object]], body)["error"]["code"])

        original_binding = AdapterRegistry.strata_binding
        replacement_endpoint = ScriptedProviderServer()
        replacement_endpoint.start()
        self.addCleanup(replacement_endpoint.stop)
        verified_reads = 0

        def reconfigured(registry: AdapterRegistry, identity: ResourceIdentity) -> tuple[str, ...] | None:
            nonlocal verified_reads
            binding = original_binding(registry, identity)
            if identity.resource_id == "verified" and binding is not None:
                verified_reads += 1
                if verified_reads > 1:
                    preset, _origin, model, effort = binding
                    return preset, replacement_endpoint.origin, model, effort
            return binding

        with patch.object(AdapterRegistry, "strata_binding", reconfigured):
            status, body, _ = self.exchange("POST", "/v1/chat/completions", {
                "model": f"sr-pin:verified/strata/{STRATA_COMPACT_MODEL}/none", "stream": True,
                "reasoning_effort": "none", "messages": [{"role": "user", "content": "fixture input"}],
            }, headers=headers, with_session=False)
        self.assertEqual(503, status, body)
        self.assertEqual("strata_binding_changed", cast(dict[str, dict[str, object]], body)["error"]["code"])
        self.assertFalse(provider.requests)
        self.assertFalse(replacement_endpoint.requests)
        legacy_pin = f"sr-pin:unverified/strata/{STRATA_COMPACT_MODEL}/none"
        status, body, _ = self.exchange("POST", "/v1/route", {
            "schema_version": 1, "model": legacy_pin,
            "requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}},
            "binding": {},
        }, headers=headers, with_session=False)
        self.assertEqual(200, status, body)
        execution = cast(dict[str, dict[str, object]], body)["execution"]
        context = cast(dict[str, object], execution["execution_requirements"])
        self.assertIsNone(context["reasoning_effort"])
        # Re-publish the same resource ID and variant with new build evidence.
        self.plane.service_remove_resource("unverified")
        attested = resource_document("unverified", provider="strata", model=STRATA_COMPACT_MODEL,
                                     entitlement="local_ungated", endpoint_id="strata")
        registration = cast(dict[str, object], attested["registration"])
        registration["identity"] = {**identity, "resource_id": "unverified"}
        registration["capabilities"] = {"context_limit_tokens": 8192}
        attested["strata_reasoning_build"] = "0.1.75.2"
        self.assertEqual("unverified", self.plane.service_add_resource(attested))
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=ResourceIdentity.from_dict(registration["identity"]), observed_at=T_NOW,
            health=ResourceHealth(status="ok"),
        ))
        status, body, _ = self.exchange("POST", "/v1/chat/completions", {
            "model": execution["model"], "execution_requirements": context,
            "messages": [{"role": "user", "content": "fixture input"}],
        }, headers=headers, with_session=False)
        self.assertEqual(400, status, body)
        self.assertEqual("execution_requirements_invalid", cast(dict[str, dict[str, object]], body)["error"]["code"])
        self.assertFalse(provider.requests)
        self.plane.service_remove_resource("unverified")
        del attested["strata_reasoning_build"]
        self.assertEqual("unverified", self.plane.service_add_resource(attested))
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=ResourceIdentity.from_dict(registration["identity"]), observed_at=T_NOW,
            health=ResourceHealth(status="ok"),
        ))
        scoped = self.plane.service_issue_client_key({
            "label": "unattested sibling only", "authorization": ClientAuthorization(allowed_resources=(
                ResourceIdentity.from_dict({**identity, "resource_id": "unverified"}),
            )).to_dict(),
        })
        scoped_headers = {"Authorization": f"Bearer {scoped['api_key']}"}
        status, body, _ = self.exchange("GET", "/v1/models", headers=scoped_headers, with_session=False)
        self.assertEqual(200, status, body)
        models = cast(dict[str, list[dict[str, object]]], body)["data"]
        compact = next(model for model in models if model["id"] == STRATA_COMPACT_MODEL)
        compact_metadata = cast(dict[str, object], compact["x_scarcity_router"])
        self.assertEqual([], compact_metadata["reasoning_efforts"])
        self.assertNotIn("x_scarcity_router", cast(dict[str, object], body))
        routes = cast(list[dict[str, object]], compact_metadata["routes"])
        self.assertEqual(["unverified"], [route["resource_id"] for route in routes])
        [capability] = cast(list[dict[str, object]], routes[0]["capabilities"])
        self.assertIsNone(capability["reasoning_effort"])
        self.assertIsNone(capability["total_context_window_tokens"])
        self.assertEqual({"mode": "unknown", "allowed_levels": []}, capability["reasoning"])
        for model, requires_controls, eligible in (
            (STRATA_COMPACT_MODEL, False, True),
            (STRATA_COMPACT_MODEL, True, False),
            (f"sr-pin:unverified/strata/{STRATA_COMPACT_MODEL}/none", True, False),
            (f"sr-pin:verified/strata/{STRATA_COMPACT_MODEL}/none", True, True),
        ):
            status, body, _ = self.exchange("POST", "/v1/route", {
                "schema_version": 1, "model": model,
                "requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}},
                "binding": {"explicit_variant": "none", "requires_reasoning_controls": requires_controls},
            }, headers=headers, with_session=False)
            self.assertEqual(200, status, body)
            execution = cast(dict[str, dict[str, object] | None], body)["execution"]
            self.assertEqual(eligible, execution is not None, body)
            if execution is not None:
                self.assertIn("sr-pin:unverified/" if not requires_controls else "sr-pin:verified/",
                              cast(str, execution["model"]))
        sent = None
        for resource_id, effort, allowed in (("verified", "none", True), ("unverified", "none", False),
                                             ("verified", "high", False), ("verified", None, True),
                                              (None, None, True), (None, "none", False)):
            if resource_id == "verified" and effort is None:
                self.plane.service_set_resource_enabled("verified", False)
                self.plane.service_set_resource_enabled("verified", True)
                document = self.plane.store.load_configuration_document()
                assert document is not None
                resources = cast(list[dict[str, object]], document["resources"])
                self.assertEqual(["0.1.75.2", "0.1.75.2"],
                                 [r["strata_reasoning_build"] for r in resources if "strata_reasoning_build" in r])
                self.plane.apply_resource_observation(ResourceStateSnapshot(
                    schema_version=1, identity=ResourceIdentity.from_dict({**identity, "resource_id": "verified"}),
                    observed_at=T_NOW, health=ResourceHealth(status="ok"),
                ))
            if allowed:
                provider.enqueue_stream([
                    {"choices": [{"index": 0, "delta": {"content": "fixture reply"}, "finish_reason": None}]},
                    {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
                ])
            with patch("scarcity_router.providers.openai_http_adapter.datetime", wraps=datetime) as clock:
                cast(Mock, clock.now).return_value = datetime.fromisoformat(T_NOW)
                status, body, _ = self.exchange("POST", "/v1/chat/completions", {
                    "model": STRATA_COMPACT_MODEL if resource_id is None else f"sr-pin:{resource_id}/strata/{STRATA_COMPACT_MODEL}/none",
                    "stream": True, **({"reasoning_effort": effort} if effort is not None else {}),
                    **({"enable_thinking": False} if resource_id is None and effort is None else {}),
                    "messages": [{"role": "user", "content": "fixture input"}],
                }, headers=scoped_headers if resource_id is None else headers, with_session=False)
            if allowed:
                self.assertEqual(200, status, body)
                wire = cast(dict[str, object], provider.last_request.json)
                if resource_id is None:
                    self.assertNotIn("reasoning_effort", wire)
                else:
                    self.assertEqual("none", wire["reasoning_effort"])
                sent = provider.last_request
            else:
                self.assertEqual(400, status, body)
                self.assertEqual("compatibility_unknown" if resource_id is None else "reasoning_effort_unverified",
                                 cast(dict[str, dict[str, object]], body)["error"]["code"])
                self.assertIs(sent, provider.last_request)

        selected = next(model for model in variants if model.endswith("/high"))
        chat = {"model": selected, "stream": True, "messages": [{"role": "user", "content": "fixture input"}]}
        before = len(provider.requests)
        self.assertEqual(404, self.exchange("POST", "/v1/chat/completions", chat, headers=scoped_headers, with_session=False)[0])
        self.assertEqual(before, len(provider.requests))
        provider.enqueue_stream([{"choices": [{"index": 0, "delta": {"content": "reply"}, "finish_reason": "stop"}]}])
        with patch("scarcity_router.providers.openai_http_adapter.datetime", wraps=datetime) as clock:
            cast(Mock, clock.now).return_value = datetime.fromisoformat(T_NOW)
            status, body, _ = self.exchange("POST", "/v1/chat/completions", chat, headers=headers, with_session=False)
        self.assertEqual(200, status, body)
        self.assertEqual("high", cast(dict[str, object], provider.last_request.json)["reasoning_effort"])
        self.plane.service_remove_resource("verified-high")
        self.assertEqual(404, self.exchange("POST", "/v1/chat/completions", chat, headers=headers, with_session=False)[0])
        self.assertEqual(before + 1, len(provider.requests))

    def test_execution_only_observer_cannot_use_legacy_observer_endpoints(self) -> None:
        grant = {"label": "execution observer", "role": "observer", "observe_execution_client_id": self.client_id}
        self.assertEqual(400, self.admin_post("/control/clients", {**grant, "observe_route_client_id": self.client_id})[0])
        key = self.plane.service_issue_client_key(grant)["api_key"]
        for method, endpoint, payload in (
            ("GET", "snapshot", None),
            ("POST", "replay", {}),
            ("POST", "decision", {"decision_id": "rd-" + "0" * 32}),
        ):
            with self.subTest(endpoint=endpoint):
                status, _, _ = self.exchange(method, f"/observer/v1/{endpoint}", payload,
                    headers={"Authorization": f"Bearer {key}"}, with_session=False)
                self.assertEqual(401, status)
        self.assertEqual(200, self.observer("GET", "/observer/v1/snapshot")[0])

    def retain_selected_source_decision(
        self, resource_id: str, identity: ModelIdentity, decision_suffix: str,
    ) -> tuple[str, str, str]:
        scoped = self.plane.service_issue_client_key({
            "label": "source decision observer", "role": "observer", "observe_route_client_id": self.client_id,
        })
        registration = next(item for item in self.plane.current_application().registry.registry_snapshot().entries
                            if item.identity.resource_id == resource_id)
        decision_id = "rd-" + decision_suffix * 32
        route = {"decision_id": decision_id, "target": {"model": identity.to_dict()}}
        decision = cast(RouteDecision, cast(object, SimpleNamespace(
            target=SimpleNamespace(resource=registration.identity),
            mi_participated=False, mi_use=None, observer_gate_exclusions=(),
            observer_candidate_identities=None, observer_selector_refusals=(),
            observer_mi_blocked=frozenset(), observer_mi_blocked_resources=(),
            observer_identity_refusals=(), observer_gate_token_refusals=(),
            observer_visible_resources=(), observer_selector_resources=(),
            observer_output_floor_from_cap=False, observer_token_refusals=(),
            observer_mi_resource_bindings=(),
        )))
        generation = self.plane.store.capture_observer_resource_generation(self.client_id)
        assert generation is not None
        self.plane.retain_observer_route(self.client_id, {"route": route, "mi_utilization": None},
                                         decision, generation)
        return cast(str, scoped["client_id"]), cast(str, scoped["api_key"]), decision_id

    def prepare_unverified_zcode_source(self) -> tuple[SourceConfig, ModelInventoryReport, ResourceIdentity]:
        from scarcity_router.model_inventory import source_resource_id

        source = SourceConfig("zcode", "zcode_subscription", "ZCode", "worker-1",
                              allowed_models=("plan-managed",))
        inventory = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="zcode", adapter_id="zcode:zcode", kind="zcode_subscription",
            observed_at=T_NOW, auth_state="unverified", runtime_name="zcode", runtime_version="1",
            models=(DiscoveredModel("plan-managed", ()),),
        ),))
        self.plane._registry_clock = lambda: T_NOW  # pyright: ignore[reportPrivateUsage]
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(inventory)  # pyright: ignore[reportPrivateUsage]
        resource_id = source_resource_id("zcode", "plan-managed")
        entry = next(item for item in self.plane.current_application().registry.registry_snapshot().entries
                     if item.identity.resource_id == resource_id)
        healthy = ResourceStateSnapshot(schema_version=1, identity=entry.identity,
            observed_at=T_NOW, health=ResourceHealth(status="ok"))
        self.plane.apply_worker_report(WorkerStateReport(schema_version=1, worker_id="worker-1",
            reported_at=T_NOW, resources=(healthy,)))
        return source, inventory, entry.identity

    def restart_plane(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        _ = self.thread.join(timeout=10)
        self.plane.store.close()
        self.plane = self.make_plane(self.data_dir)
        self._start_server()

    def test_only_admin_can_audit_observer_grants(self) -> None:
        path = "/control/clients"
        status, response = self.admin_post(path, {"label": "scoped", "role": "observer",
                                                  "observe_route_client_id": self.client_id})
        self.assertEqual(200, status)
        scoped = cast(dict[str, str], response)
        self.assertEqual(self.client_id, scoped["observe_route_client_id"])
        status, response = self.admin_get(path)
        self.assertEqual(200, status)
        clients = cast(list[dict[str, object]], cast(dict[str, object], response)["clients"])
        by_id = {client["client_id"]: client for client in clients}
        self.assertEqual(self.client_id, by_id[scoped["client_id"]]["observe_route_client_id"])
        self.assertIsNone(by_id[self.observer_id]["observe_route_client_id"])
        self.assertNotIn("observe_route_client_id", by_id[self.client_id])
        for client in clients:
            self.assertNotIn("api_key", client)
            self.assertNotIn("key_hash", client)
        for key in (scoped["api_key"], self.client_key):
            status, response, _ = self.exchange("GET", path, headers={"Authorization": f"Bearer {key}"}, with_session=False)
            self.assertIn(status, (401, 403))
            self.assertNotIn("observe_route_client_id", repr(response))

    def test_scoped_lookup_without_mi_is_bounded_and_revocable(self) -> None:
        path = "/observer/v1/decision"
        for role, client in (("inference", self.client_id), ("observer", self.observer_id), ("observer", "unknown")):
            status, _ = self.admin_post("/control/clients", {
                "label": "invalid grant", "role": role, "observe_route_client_id": client,
            })
            self.assertEqual(400, status)
        scoped = self.plane.service_issue_client_key({
            "label": "scoped", "role": "observer", "observe_route_client_id": self.client_id,
        })
        resource_generation = self.plane.store.capture_observer_resource_generation(self.client_id)
        assert resource_generation is not None
        headers = {"Authorization": f"Bearer {scoped['api_key']}"}
        decision_id = "rd-" + "1" * 32
        query = {"decision_id": decision_id}
        projected = {"schema_version": 1, **query, "outcome": "rejected", "model": None,
                     "reason": {"code": "no_solution"}}
        payload = json.dumps({**projected, "mi_participated": False, "mi_utilization": None}).encode()
        store = self.plane.store
        with patch("scarcity_router.server_store._OBSERVER_ROUTE_LIMIT", 1):
            store.retain_observer_route(self.client_id, "rd-" + "0" * 32, b"older", equivalence=b"older",
                                        resource_generation=resource_generation)
            store.retain_observer_route(self.client_id, decision_id, payload, equivalence=b"same cut",
                                        resource_generation=resource_generation)
            self.assertIsNone(store.get_observer_route(cast(str, scoped["client_id"]), "rd-" + "0" * 32))
        self.assertEqual((200, {**projected, "mi_evidence": {"status": "not_used"}}),
                         self.exchange("POST", path, query, headers=headers, with_session=False)[:2])
        for suffix, participation in (("6", {"mi_participated": True}), ("7", {})):
            missing_id = "rd-" + suffix * 32
            missing = {**projected, "decision_id": missing_id}
            payload_without_proof = json.dumps({**missing, **participation, "mi_utilization": None}).encode()
            store.retain_observer_route(self.client_id, missing_id, payload_without_proof,
                equivalence=payload_without_proof, resource_generation=resource_generation)
            self.assertEqual((200, {**missing, "mi_evidence": {"status": "unverifiable"}}), self.exchange(
                "POST", path, {"decision_id": missing_id}, headers=headers, with_session=False)[:2])
        store.retain_observer_route(self.client_id, decision_id, b"another receipt", equivalence=b"same cut",
                                    resource_generation=resource_generation)
        self.assertEqual((self.client_id, payload, resource_generation),
                         store.get_observer_route(cast(str, scoped["client_id"]), decision_id))
        store.retain_observer_route(self.client_id, decision_id, b"different receipt", equivalence=b"different cut",
                                    resource_generation=resource_generation)
        store.retain_observer_route(self.client_id, decision_id, payload, equivalence=b"same cut",
                                    resource_generation=resource_generation)
        self.assertEqual(404, self.exchange("POST", path, query, headers=headers, with_session=False)[0])
        for invalid in ({"decision_id": "rd-1"}, {**query, "extra": True}, {"decision_id": "0" * 257}):
            self.assertEqual(400, self.exchange("POST", path, invalid, headers=headers, with_session=False)[0])
        self.assertEqual(401, self.exchange("GET", "/v1/models", headers=headers, with_session=False)[0])
        readable_id = "rd-" + "4" * 32
        readable = json.dumps({**projected, "decision_id": readable_id, "mi_participated": False, "mi_utilization": None}).encode()
        store.retain_observer_route(self.client_id, readable_id, readable, equivalence=readable,
                                    resource_generation=resource_generation)
        readable_query = {"decision_id": readable_id}
        self.assertEqual(200, self.exchange("POST", path, readable_query, headers=headers, with_session=False)[0])
        self.plane.service_revoke_client_key(self.client_id)
        self.assertEqual(404, self.exchange("POST", path, readable_query, headers=headers, with_session=False)[0])

    def test_inflight_route_cannot_retain_after_resource_replacement(self) -> None:
        store = self.plane.store
        resource_id = "generation-test-resource"
        self.assertIsNone(store.capture_observer_resource_generation(self.client_id))
        scoped = self.plane.service_issue_client_key({
            "label": "generation scoped", "role": "observer", "observe_route_client_id": self.client_id,
        })
        decision_id = "rd-" + "d" * 32
        payload = json.dumps({"schema_version": 1, "decision_id": decision_id, "outcome": "rejected",
            "model": {"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"},
            "reason": {"code": "context_limit_insufficient"}, "mi_participated": False,
            "mi_utilization": None, "_visibility_resource_ids": [resource_id]}).encode()

        in_flight = store.capture_observer_resource_generation(self.client_id)
        assert in_flight is not None
        store.invalidate_observer_routes_for_resource(resource_id)
        store.retain_observer_route(self.client_id, decision_id, payload, equivalence=payload,
            resource_ids=(resource_id,), resource_generation=in_flight)
        self.assertIsNone(store.get_observer_route(cast(str, scoped["client_id"]), decision_id))

        replacement = store.capture_observer_resource_generation(self.client_id)
        assert replacement is not None
        store.retain_observer_route(self.client_id, decision_id, payload, equivalence=payload,
            resource_ids=(resource_id,), resource_generation=replacement)
        self.assertIsNotNone(store.get_observer_route(cast(str, scoped["client_id"]), decision_id))
        store.invalidate_observer_routes_for_resource(resource_id)
        self.assertIsNone(store.get_observer_route(cast(str, scoped["client_id"]), decision_id))

        generic_id = "rd-" + "a" * 32
        generic_payload = json.dumps({"schema_version": 1, "decision_id": generic_id, "outcome": "rejected",
            "model": None, "reason": {"code": "no_eligible_target"}, "mi_participated": True,
            "mi_utilization": {"source": "synthetic"}, "_visibility_resource_ids": [],
            "_mi_visibility_bindings": [{"resource_id": resource_id,
                "identity": {"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"}}]}).encode()
        stale_epoch = store.capture_observer_resource_generation(self.client_id)
        assert stale_epoch is not None
        store.invalidate_observer_routes_for_resource(resource_id)
        store.retain_observer_route(self.client_id, generic_id, generic_payload, equivalence=generic_payload,
            resource_generation=stale_epoch)
        self.assertIsNone(store.get_observer_route(cast(str, scoped["client_id"]), generic_id))

    def test_combined_report_publication_failure_keeps_observer_invalidation_atomic(self) -> None:
        from scarcity_router.model_inventory import source_resource_id

        now = datetime.now(timezone.utc)
        observed_at = canonical_instant(now)
        source = SourceConfig("owned", "codex_subscription", "Synthetic", "worker-1",
                              allowed_models=("retired-model",))
        inventory = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription", observed_at=observed_at,
            auth_state="authenticated", runtime_name="codex", runtime_version="1",
            models=(DiscoveredModel("retired-model", ("high",)),),
        ),))
        resource_id = source_resource_id("owned", "retired-model", "high")
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(inventory)  # pyright: ignore[reportPrivateUsage]

        scoped = self.plane.service_issue_client_key({
            "label": "atomicity observer", "role": "observer", "observe_route_client_id": self.client_id,
        })
        observer_id = cast(str, scoped["client_id"])
        store = self.plane.store
        generation = store.capture_observer_resource_generation(self.client_id)
        assert generation is not None
        decision_id = "rd-" + "7" * 32
        payload = json.dumps({"schema_version": 1, "decision_id": decision_id, "outcome": "rejected",
            "model": {"provider": "openai", "model": "retired-model", "variant": "high"},
            "reason": {"code": "hard_constraint_failed"}, "mi_participated": False,
            "mi_utilization": None, "_visibility_resource_ids": [resource_id]}).encode()
        store.retain_observer_route(self.client_id, decision_id, payload, equivalence=payload,
            resource_ids=(resource_id,), resource_generation=generation)
        before = self.plane.producer_event_snapshot()
        self.assertIsNotNone(store.get_observer_route(observer_id, decision_id))

        original_invalidate = store._invalidate_observer_routes_in_transaction  # pyright: ignore[reportPrivateUsage]

        def invalidate_then_fail(resources: set[str]) -> None:
            original_invalidate(resources)
            raise sqlite3.OperationalError("synthetic publication failure")

        with patch.object(store, "_invalidate_observer_routes_in_transaction", side_effect=invalidate_then_fail):
            with self.assertRaises(ServerStoreError):
                _ = store.append_producer_event(before.cursor.epoch, '{"changed":true}',
                    observer_resource_ids=(resource_id,))
        self.assertEqual(generation, store.current_observer_resource_epoch())
        self.assertIsNotNone(store.get_observer_route(observer_id, decision_id))
        self.assertEqual((before.cursor.sequence, (), None),
            store.read_producer_events(before.cursor.epoch, before.cursor.sequence))

        retired = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at=canonical_instant(now + timedelta(seconds=5)), auth_state="authenticated",
            runtime_name="codex", runtime_version="1", models=(),
        ),))
        report = WorkerStateReport(schema_version=1, worker_id="worker-1",
            reported_at=canonical_instant(now + timedelta(seconds=10)), resources=())
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            with patch.object(store, "append_producer_event", side_effect=ServerStoreError("synthetic")):
                with self.assertRaises(ServerStoreError):
                    _ = self.plane.apply_combined_worker_report(report, (retired,))
        self.assertEqual(generation, store.current_observer_resource_epoch())
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertIsNotNone(store.get_observer_route(observer_id, decision_id))
        self.assertEqual((before.cursor.sequence, (), None),
            store.read_producer_events(before.cursor.epoch, before.cursor.sequence))

    def test_retired_source_refusal_stays_unavailable_after_same_id_readoption(self) -> None:
        from scarcity_router.model_inventory import source_resource_id

        source = SourceConfig("owned", "codex_subscription", "Synthetic", "worker-1")
        report = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at="2026-09-16T12:00:00.000Z", auth_state="authenticated",
            runtime_name="codex", runtime_version="1",
            models=(DiscoveredModel("restricted-model", ("high",)),),
        ),))
        resource_id = source_resource_id("owned", "restricted-model", "high")
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(report)  # pyright: ignore[reportPrivateUsage]
            self.plane.service_set_source_model_policy("owned", {"allowed_models": ["restricted-model"]})
            self.plane._apply_source_inventory(report)  # pyright: ignore[reportPrivateUsage]
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        scoped = self.plane.service_issue_client_key({
            "label": "source refusal", "role": "observer", "observe_route_client_id": self.client_id,
        })
        store = self.plane.store
        decision_id = "rd-" + "e" * 32
        payload = json.dumps({"schema_version": 1, "decision_id": decision_id, "outcome": "rejected",
            "model": {"provider": "openai", "model": "restricted-model", "variant": "high"},
            "reason": {"code": "hard_constraint_failed"}, "mi_participated": False,
            "mi_utilization": None, "_visibility_resource_ids": [resource_id]}).encode()
        generation = store.capture_observer_resource_generation(self.client_id)
        assert generation is not None
        store.retain_observer_route(self.client_id, decision_id, payload, equivalence=payload,
            resource_ids=(resource_id,), resource_generation=generation)
        self.assertIsNotNone(store.get_observer_route(cast(str, scoped["client_id"]), decision_id))

        now = datetime.now(timezone.utc)
        prior_inventory = report.sources[0]
        rebound = ModelInventoryReport(worker_id=report.worker_id, sources=(SourceInventory(
            source_id=prior_inventory.source_id, adapter_id=prior_inventory.adapter_id, kind=prior_inventory.kind,
            observed_at=canonical_instant(now + timedelta(seconds=5)), auth_state=prior_inventory.auth_state,
            runtime_name=prior_inventory.runtime_name, runtime_version=prior_inventory.runtime_version,
            models=(DiscoveredModel("restricted-model", ("high", "medium")),)),))
        medium_resource_id = source_resource_id("owned", "restricted-model", "medium")
        registry_snapshot = self.plane.current_application().registry.registry_snapshot()
        source_registration = next(item for item in registry_snapshot.entries if item.identity.resource_id == resource_id)
        future_observation = canonical_instant(now + timedelta(days=1))
        worker_report = WorkerStateReport(schema_version=1, worker_id="worker-1",
            reported_at=canonical_instant(now + timedelta(days=1, seconds=1)),
            resources=(ResourceStateSnapshot(schema_version=1, identity=source_registration.identity,
                observed_at=future_observation, health=ResourceHealth(status="ok")),))
        epoch_before_rejected_report = store.capture_observer_resource_generation(self.client_id)
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            with patch.object(store, "invalidate_observer_routes_for_resources") as invalidate:
                with self.assertRaises(CapacityValidationError):
                    _ = self.plane.apply_combined_worker_report(worker_report, (rebound,))
                invalidate.assert_not_called()
        self.assertEqual(epoch_before_rejected_report, store.capture_observer_resource_generation(self.client_id))
        self.assertFalse(self.plane.current_application().registry.is_registered(medium_resource_id))
        self.assertIsNotNone(store.get_observer_route(cast(str, scoped["client_id"]), decision_id))

        retired = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at="2026-09-16T12:01:00.000Z", auth_state="authenticated",
            runtime_name="codex", runtime_version="1", models=(),
        ),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            for _ in range(3):
                self.plane._apply_source_inventory(retired)  # pyright: ignore[reportPrivateUsage]
            self.assertFalse(self.plane.current_application().registry.is_registered(resource_id))
            self.plane._apply_source_inventory(report)  # pyright: ignore[reportPrivateUsage]
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertIsNone(store.get_observer_route(cast(str, scoped["client_id"]), decision_id))

    def test_unchanged_unverified_zcode_inventory_clears_health_not_history(self) -> None:
        _source, inventory, identity = self.prepare_unverified_zcode_source()
        resource_id = identity.resource_id
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        observed_entry = next(item for item in self.plane.current_application().registry.registry_snapshot(
            now=T_NOW).entries if item.identity.resource_id == resource_id)
        assert observed_entry.observation is not None
        self.assertEqual("ok", observed_entry.observation.health.status)
        observer_id, observer_key, decision_id = self.retain_selected_source_decision(
            resource_id, ModelIdentity("zai", "plan-managed", "plan"), "f"
        )
        store = self.plane.store
        epoch = store.capture_observer_resource_generation(self.client_id)
        assert epoch is not None
        self.assertIsNotNone(store.get_observer_route(observer_id, decision_id))
        lookup_status, lookup, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": decision_id},
            headers={"Authorization": f"Bearer {observer_key}"}, with_session=False)
        self.assertEqual(200, lookup_status, lookup)
        self.assertEqual("selected", cast(dict[str, object], lookup)["outcome"])
        empty_report = WorkerStateReport(schema_version=1, worker_id="worker-1",
            reported_at=T_NOW, resources=())
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(empty_report, (inventory,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual(epoch, store.capture_observer_resource_generation(self.client_id))
        self.assertIsNotNone(store.get_observer_route(observer_id, decision_id))
        cleared_entry = next(item for item in self.plane.current_application().registry.registry_snapshot(
            now=T_NOW).entries
            if item.identity.resource_id == resource_id)
        self.assertIsNone(cleared_entry.observation)

    def test_same_source_incarnation_after_restart_preserves_observer_decision(self) -> None:
        _source, inventory, identity = self.prepare_unverified_zcode_source()
        observer_id, observer_key, decision_id = self.retain_selected_source_decision(
            identity.resource_id, ModelIdentity("zai", "plan-managed", "plan"), "a"
        )
        generation = self.plane.store.current_observer_resource_epoch()
        self.restart_plane()
        self.assertFalse(self.plane.current_application().registry.is_registered(identity.resource_id))

        report = WorkerStateReport(schema_version=1, worker_id="worker-1", reported_at=T_NOW,
            resources=(ResourceStateSnapshot(schema_version=1, identity=identity, observed_at=T_NOW,
                                              health=ResourceHealth(status="ok")),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(report, (inventory,))

        self.assertTrue(self.plane.current_application().registry.is_registered(identity.resource_id))
        self.assertEqual(generation, self.plane.store.current_observer_resource_epoch())
        self.assertIsNotNone(self.plane.store.get_observer_route(observer_id, decision_id))
        status, response, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": decision_id},
            headers={"Authorization": f"Bearer {observer_key}"}, with_session=False)
        self.assertEqual(200, status, response)
        result = cast(dict[str, object], response)
        self.assertEqual({"provider": "zai", "model": "plan-managed", "variant": "plan"}, result["model"])
        self.assertNotIn("_source_resource_incarnations", result)

    def test_source_removal_after_restart_tombstones_before_inventory(self) -> None:
        _source, _inventory, identity = self.prepare_unverified_zcode_source()
        observer_id, observer_key, decision_id = self.retain_selected_source_decision(
            identity.resource_id, ModelIdentity("zai", "plan-managed", "plan"), "b"
        )
        self.restart_plane()
        self.assertFalse(self.plane.current_application().registry.is_registered(identity.resource_id))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, sources=()))  # pyright: ignore[reportPrivateUsage]
        self.assertIsNone(self.plane.store.get_observer_route(observer_id, decision_id))
        status, response, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": decision_id},
            headers={"Authorization": f"Bearer {observer_key}"}, with_session=False)
        self.assertEqual(404, status, response)

    def test_source_rebind_after_restart_tombstones_before_inventory(self) -> None:
        source, _inventory, identity = self.prepare_unverified_zcode_source()
        observer_id, observer_key, decision_id = self.retain_selected_source_decision(
            identity.resource_id, ModelIdentity("zai", "plan-managed", "plan"), "c"
        )
        self.restart_plane()
        self.assertFalse(self.plane.current_application().registry.is_registered(identity.resource_id))
        rebound = replace(source, worker_id="worker-2")
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, sources=(rebound,)))  # pyright: ignore[reportPrivateUsage]
        self.assertIsNone(self.plane.store.get_observer_route(observer_id, decision_id))
        status, response, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": decision_id},
            headers={"Authorization": f"Bearer {observer_key}"}, with_session=False)
        self.assertEqual(404, status, response)

    def test_exact_runtime_context_evidence_survives_combined_report_and_restart(self) -> None:
        source_id = "evidence-source"
        slug = "synthetic-model"
        source = SourceConfig(source_id, "codex_subscription", "Synthetic", "worker-1",
            allowed_models=(slug,), context_evidence=(SourceContextEvidence(
                model=slug, variant="high", runtime_version="1.0.0", input_tokens=4096,
                evidence_ref="local:exact-runtime", verified_at="2026-09-16T11:00:00.000Z",
                valid_until="2026-10-16T12:00:00.000Z",
            ),))
        inventory = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id=source_id, adapter_id="codex:evidence-source", kind="codex_subscription",
            observed_at=T_NOW, auth_state="authenticated", runtime_name="codex", runtime_version="1.0.0",
            models=(DiscoveredModel(slug, ("high",)),), runtime_version_exact=True,
        ),))
        from scarcity_router.model_inventory import source_resource_id

        identity = ResourceIdentity(resource_id=source_resource_id(source_id, slug, "high"),
            channel="worker_bridged", provider=source.provider(), model=slug, variant="high",
            entitlement=source.entitlement, quota_pool_ids=(source.pool_id(),))
        report = WorkerStateReport(schema_version=1, worker_id="worker-1", reported_at=T_NOW,
            resources=(ResourceStateSnapshot(schema_version=1, identity=identity, observed_at=T_NOW,
                                              health=ResourceHealth(status="ok")),))
        self.plane._registry_clock = lambda: T_NOW  # pyright: ignore[reportPrivateUsage]
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            _ = self.plane.apply_combined_worker_report(report, (inventory,))
        entry = next(item for item in self.plane.current_application().registry.registry_snapshot(
            now=T_NOW).entries if item.identity.resource_id == identity.resource_id)
        self.assertEqual("local:exact-runtime", entry.capabilities.context_evidence_ref)
        self.assertEqual("1.0.0", entry.capabilities.context_evidence_runtime_version)
        self.assertIsNotNone(entry.observation)
        observer_id, observer_key, decision_id = self.retain_selected_source_decision(
            identity.resource_id, ModelIdentity("openai", slug, "high"), "e"
        )

        self.restart_plane()
        self.plane._registry_clock = lambda: T_NOW  # pyright: ignore[reportPrivateUsage]
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(report, (inventory,))
        restored = next(item for item in self.plane.current_application().registry.registry_snapshot(
            now=T_NOW).entries if item.identity.resource_id == identity.resource_id)
        self.assertEqual("local:exact-runtime", restored.capabilities.context_evidence_ref)
        self.assertIsNotNone(restored.observation)
        self.assertIsNotNone(self.plane.store.get_observer_route(observer_id, decision_id))
        status, response, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": decision_id},
            headers={"Authorization": f"Bearer {observer_key}"}, with_session=False)
        self.assertEqual(200, status, response)
        self.assertEqual({"provider": "openai", "model": slug, "variant": "high"},
                         cast(dict[str, object], response)["model"])

    def test_source_allowlist_changes_only_invalidate_affected_models(self) -> None:
        source_id = "policy-source"
        models = ("model-b", "model:tag")
        source = SourceConfig(source_id, "codex_subscription", "Synthetic", "worker-1",
                              allowed_models=models)
        inventory = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id=source_id, adapter_id="codex:policy-source", kind="codex_subscription",
            observed_at=T_NOW, auth_state="authenticated", runtime_name="codex", runtime_version="1.0.0",
            models=tuple(DiscoveredModel(model, ("high",)) for model in models),
        ),))
        from scarcity_router.model_inventory import source_resource_id

        identities = tuple(ResourceIdentity(resource_id=source_resource_id(source_id, model, "high"),
            channel="worker_bridged", provider=source.provider(), model=model, variant="high",
            entitlement=source.entitlement, quota_pool_ids=(source.pool_id(),)) for model in models)
        report = WorkerStateReport(schema_version=1, worker_id="worker-1", reported_at=T_NOW,
            resources=tuple(ResourceStateSnapshot(schema_version=1, identity=identity, observed_at=T_NOW,
                health=ResourceHealth(status="ok")) for identity in identities))
        self.plane._registry_clock = lambda: T_NOW  # pyright: ignore[reportPrivateUsage]
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            _ = self.plane.apply_combined_worker_report(report, (inventory,))
        retained = {
            identity.model: self.retain_selected_source_decision(identity.resource_id,
                ModelIdentity("openai", identity.model, "high"), suffix)
            for identity, suffix in zip(identities, ("1", "2"), strict=True)
        }

        self.restart_plane()
        expanded = replace(source, allowed_models=("model-b", "model-c", "model:tag"))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, sources=(expanded,)))  # pyright: ignore[reportPrivateUsage]
        for observer_id, _observer_key, decision_id in retained.values():
            self.assertIsNotNone(self.plane.store.get_observer_route(observer_id, decision_id))

        reduced = replace(expanded, allowed_models=("model-b", "model-c"))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, sources=(reduced,)))  # pyright: ignore[reportPrivateUsage]
        readded = replace(reduced, allowed_models=("model-b", "model-c", "model:tag"))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, sources=(readded,)))  # pyright: ignore[reportPrivateUsage]
        first_observer, first_key, first_decision = retained["model:tag"]
        second_observer, second_key, second_decision = retained["model-b"]
        self.assertIsNone(self.plane.store.get_observer_route(first_observer, first_decision))
        self.assertIsNotNone(self.plane.store.get_observer_route(second_observer, second_decision))
        status, response, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": first_decision},
            headers={"Authorization": f"Bearer {first_key}"}, with_session=False)
        self.assertEqual(404, status, response)
        status, response, _ = self.exchange("POST", "/observer/v1/decision", {"decision_id": second_decision},
            headers={"Authorization": f"Bearer {second_key}"}, with_session=False)
        self.assertEqual(200, status, response)
        self.assertEqual({"provider": "openai", "model": "model-b", "variant": "high"},
                         cast(dict[str, object], response)["model"])

    def test_config_persistence_failure_rolls_back_all_observer_invalidations(self) -> None:
        resource_ids = ("config-one", "config-two")
        resources = tuple(ResourceConfig(ResourceRegistration(
            ResourceIdentity(resource_id, "local_app_adapter", "ollama", "local", "local_ungated"),
            freshness_ttl_seconds=60,
        )) for resource_id in resource_ids)
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(resources=resources))  # pyright: ignore[reportPrivateUsage]
        scoped = self.plane.service_issue_client_key({
            "label": "atomic config observer", "role": "observer", "observe_route_client_id": self.client_id,
        })
        observer_id = cast(str, scoped["client_id"])
        store = self.plane.store
        generation = store.capture_observer_resource_generation(self.client_id)
        assert generation is not None
        decision_ids: list[str] = []
        for index, resource_id in enumerate(resource_ids):
            decision_id = "rd-" + str(index + 8) * 32
            decision_ids.append(decision_id)
            payload = json.dumps({"schema_version": 1, "decision_id": decision_id, "outcome": "rejected",
                "model": {"provider": "openai", "model": f"model-{index}", "variant": "unconfigured"},
                "reason": {"code": "no_eligible_target"}, "mi_participated": False,
                "mi_utilization": None, "_visibility_resource_ids": [resource_id]}).encode()
            store.retain_observer_route(self.client_id, decision_id, payload, equivalence=payload,
                resource_ids=(resource_id,), resource_generation=generation)
        previous_config = self.plane.configuration
        previous_application = self.plane.current_application()
        previous_document = store.load_configuration_document()
        previous_epoch = store.current_observer_resource_epoch()
        disabled = replace(previous_config, resources=tuple(replace(item, enabled=False) for item in resources))
        original_invalidate = store._invalidate_observer_routes_in_transaction  # pyright: ignore[reportPrivateUsage]
        calls = 0

        def invalidate_then_fail(resource_set: set[str], source_set: set[str] | None = None) -> None:
            nonlocal calls
            calls += 1
            original_invalidate(resource_set, source_set)
            if len(resource_set) > 1 or calls == 2:
                raise sqlite3.OperationalError("synthetic configuration persistence failure")

        with patch.object(store, "_invalidate_observer_routes_in_transaction", side_effect=invalidate_then_fail):
            with self.assertRaises(ServerStoreError):
                self.plane._save_config(disabled)  # pyright: ignore[reportPrivateUsage]
        self.assertEqual(1, calls)
        self.assertEqual(previous_config, self.plane.configuration)
        self.assertIs(previous_application, self.plane.current_application())
        self.assertEqual(previous_document, store.load_configuration_document())
        self.assertEqual(previous_epoch, store.current_observer_resource_epoch())
        for resource_id, decision_id in zip(resource_ids, decision_ids, strict=True):
            self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
            self.assertIsNotNone(store.get_observer_route(observer_id, decision_id))

    def test_roles_are_hash_only_isolated_and_individually_revocable(self) -> None:
        records = {record.client_id: record for record in self.plane.store.list_client_keys()}
        self.assertEqual("observer", records[self.observer_id].role)
        self.assertEqual(hash_client_key(self.observer_key), records[self.observer_id].key_hash)
        self.assertNotEqual(self.observer_key, records[self.observer_id].key_hash)
        self.assertNotIn(self.observer_id, self.plane.store.active_client_key_hashes())
        self.assertIn(self.client_id, self.plane.store.active_client_key_hashes())
        self.assertIn(self.observer_id, self.plane.store.active_client_key_hashes(role="observer"))
        pairing = self.plane._worker_identity_store.begin_pairing(label="synthetic")  # pyright: ignore[reportPrivateUsage]
        worker_id, worker_credential = self.plane._worker_identity_store.redeem_pairing_code(pairing.pairing_code)  # pyright: ignore[reportPrivateUsage]
        self.plane._worker_identity_store.authenticate(worker_id, worker_credential)  # pyright: ignore[reportPrivateUsage]
        with self.assertRaises(WorkerIdentityError):
            self.plane._worker_identity_store.authenticate(worker_id, self.observer_key)  # pyright: ignore[reportPrivateUsage]
        self.assertEqual(200, self.observer("GET", "/observer/v1/snapshot")[0])
        denied: tuple[tuple[str, str, object], ...] = (
            ("GET", "/v1/models", None), ("POST", "/v1/chat/completions", {}),
            ("GET", "/control/clients", None), ("POST", "/control/workers", {}),
            ("GET", "/v1/status", None),
        )
        for method, path, payload in denied:
            with self.subTest(path=path):
                self.assertIn(self.observer(method, path, payload)[0], (401, 403))
        status, _, _ = self.exchange("GET", "/observer/v1/snapshot", headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(401, status)
        status, _, _ = self.exchange("GET", "/v1/models", headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(200, status)
        snapshot = cast("dict[str, object]", self.observer("GET", "/observer/v1/snapshot")[1])
        self.plane.service_revoke_client_key(self.observer_id)
        self.assertEqual(401, self.observer("GET", "/observer/v1/snapshot")[0])
        self.assertEqual(401, self.observer("POST", "/observer/v1/replay", {"cursor": snapshot["cursor"]})[0])
        self.assertEqual(200, self.exchange("GET", "/v1/models", headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)[0])

    def test_snapshot_replay_and_redaction_share_one_projection(self) -> None:
        status, raw = self.observer("GET", "/observer/v1/snapshot")
        self.assertEqual(200, status)
        initial = cast("dict[str, object]", raw)
        identity = ResourceIdentity("local", "local_app_adapter", "ollama", "local", "local_ungated", quota_pool_ids=("private-pool",))
        resource = ResourceConfig(ResourceRegistration(identity, freshness_ttl_seconds=60), enabled=False)
        self.plane._save_config(ServerConfiguration(resources=(resource,)))  # pyright: ignore[reportPrivateUsage]
        status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": initial["cursor"]})
        self.assertEqual(200, status)
        replay = cast("dict[str, object]", raw)
        events = cast("list[dict[str, object]]", replay["events"])
        self.assertEqual(1, len(events))
        status, raw = self.observer("GET", "/observer/v1/snapshot")
        self.assertEqual(200, status)
        current = cast("dict[str, object]", raw)
        self.assertEqual(current["snapshot"], events[-1]["snapshot"])
        self.assertNotIn("private-pool", json.dumps(current))
        self.assertNotIn("quota_pool_ids", json.dumps(replay))
        self.assertNotIn(self.observer_key, json.dumps(replay))

    def test_stored_private_fields_are_never_returned_for_snapshot_or_replay(self) -> None:
        cut = self.plane.producer_event_snapshot()
        document = cast("dict[str, object]", json.loads(cut.payload))
        document["unapproved"] = "SYNTHETIC-PRIVATE-MARKER"
        document["resources"] = [{
            "identity": {"resource_id": "local", "channel": "local_app_adapter", "provider": "ollama", "model": "local", "variant": None, "entitlement": "local_ungated", "quota_pool_ids": ["SYNTHETIC-PRIVATE-MARKER"]},
            "origin": "configured", "enabled": True, "worker_connected": None, "observed_at": None,
            "freshness": "never_observed", "health": None, "availability": "unknown", "quota_facts": [],
            "raw_provider_status": "SYNTHETIC-PRIVATE-MARKER",
        }]
        payload = json.dumps(document)
        snapshot = ProducerEventSnapshot(cut.cursor, payload)
        event = ProducerEvent(cut.cursor, payload)
        replay = ProducerReplay(cut.cursor, (event,), None, None, True)
        with patch.object(self.plane, "producer_event_snapshot", return_value=snapshot), patch.object(self.plane, "producer_replay", return_value=replay):
            for method, path, body in (("GET", "/observer/v1/snapshot", None), ("POST", "/observer/v1/replay", {"cursor": asdict(cut.cursor)})):
                status, response = self.observer(method, path, body)
                self.assertEqual(200, status)
                self.assertNotIn("SYNTHETIC-PRIVATE-MARKER", json.dumps(response))

    def test_gap_restart_version_and_malformed_requests(self) -> None:
        initial = cast("dict[str, object]", self.observer("GET", "/observer/v1/snapshot")[1])
        cursor = cast("dict[str, object]", initial["cursor"])
        for altered, expected in (({**cursor, "schema_version": 2}, "schema_mismatch"),
                                  ({**cursor, "epoch": "0" * 32}, "epoch_mismatch"),
                                  ({**cursor, "sequence": cast(int, cursor["sequence"]) + 1}, "cursor_future")):
            status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": altered})
            self.assertEqual(200, status)
            response = cast("dict[str, object]", raw)
            self.assertEqual(expected, response["resync_reason"])
            self.assertIsNotNone(response["resync"])
        with patch("scarcity_router.server_store._PRODUCER_EVENT_LIMIT", 1):
            for name in ("one", "two"):
                identity = ResourceIdentity(name, "local_app_adapter", "ollama", "local", "local_ungated")
                resource = ResourceConfig(ResourceRegistration(identity, freshness_ttl_seconds=60), enabled=False)
                self.plane._save_config(ServerConfiguration(resources=(resource,)))  # pyright: ignore[reportPrivateUsage]
        status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": cursor})
        self.assertEqual(200, status)
        self.assertEqual("cursor_expired", cast("dict[str, object]", raw)["resync_reason"])
        self.assertEqual(405, self.observer("POST", "/observer/v1/snapshot", {})[0])
        self.assertEqual(405, self.observer("GET", "/observer/v1/replay")[0])
        self.assertEqual(400, self.observer("POST", "/observer/v1/replay", {"cursor": {"epoch": "bad"}})[0])
        self.assertEqual(400, self.observer("GET", "/observer/v1/snapshot?credential=ignored")[0])
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.putrequest("POST", "/observer/v1/replay")
            connection.putheader("Authorization", f"Bearer {self.observer_key}")
            connection.putheader("Content-Type", "application/json")
            connection.putheader("Content-Length", "1048577")
            connection.endheaders()
            reply = connection.getresponse()
            self.assertEqual(400, reply.status)
            _ = reply.read()
        finally:
            connection.close()

    def test_restart_requires_resync_and_preserves_observer_access(self) -> None:
        before = cast("dict[str, object]", self.observer("GET", "/observer/v1/snapshot")[1])
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=10)
        self.plane.close_worker_store()
        self.plane.store.close()
        self.plane = self.make_plane(self.data_dir)
        self._start_server()
        status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": before["cursor"]})
        self.assertEqual(200, status)
        self.assertEqual("epoch_mismatch", cast("dict[str, object]", raw)["resync_reason"])
        self.assertIsNotNone(cast("dict[str, object]", raw)["resync"])

    def test_missing_history_sequence_requires_snapshot_resync(self) -> None:
        before = cast("dict[str, object]", self.observer("GET", "/observer/v1/snapshot")[1])
        cursor = cast("dict[str, object]", before["cursor"])
        for name in ("one", "two"):
            identity = ResourceIdentity(name, "local_app_adapter", "ollama", "local", "local_ungated")
            resource = ResourceConfig(ResourceRegistration(identity, freshness_ttl_seconds=60), enabled=False)
            self.plane._save_config(ServerConfiguration(resources=(resource,)))  # pyright: ignore[reportPrivateUsage]
        with sqlite3.connect(self.plane.store.path) as connection:
            _ = connection.execute("DELETE FROM producer_events WHERE sequence = ?", (cast(int, cursor["sequence"]) + 1,))
        status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": cursor})
        self.assertEqual(200, status)
        response = cast("dict[str, object]", raw)
        self.assertEqual("history_gap", response["resync_reason"])
        self.assertIsNotNone(response["resync"])

    def test_reads_do_not_trigger_provider_collection_or_refresh(self) -> None:
        with patch.object(self.plane, "prepare_execution_admission", side_effect=AssertionError("unexpected refresh")):
            status, raw = self.observer("GET", "/observer/v1/snapshot")
            self.assertEqual(200, status)
            cursor = cast("dict[str, object]", raw)["cursor"]
            self.assertEqual(200, self.observer("POST", "/observer/v1/replay", {"cursor": cursor})[0])

    def test_observed_usage_is_normalized_and_private_scope_is_excluded(self) -> None:
        now = "2026-09-16T12:00:00.000Z"
        self.plane._registry_clock = lambda: now  # pyright: ignore[reportPrivateUsage]
        identity = ResourceIdentity("local", "local_app_adapter", "ollama", "local", "local_ungated")
        resource = ResourceConfig(ResourceRegistration(identity, freshness_ttl_seconds=60))
        self.plane._save_config(ServerConfiguration(resources=(resource,)))  # pyright: ignore[reportPrivateUsage]
        fact = QuotaFact(observation_class="direct_observation", window=CapacityWindow.from_dict({
            "resource": "tokens", "kind": "five_hour", "duration_seconds": 18000,
            "used_percent": 6, "remaining_percent": 94, "resets_at": "2026-09-16T13:00:00.000Z",
            "scope_id": "private-scope", "provider_metadata": {"window_id": "private-window"},
        }))
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=identity, observed_at=now, health=ResourceHealth(status="ok"),
            quota_facts=(fact,),
        ))
        status, raw = self.observer("GET", "/observer/v1/snapshot")
        self.assertEqual(200, status)
        snapshot = cast("dict[str, object]", cast("dict[str, object]", raw)["snapshot"])
        resources = cast("list[dict[str, object]]", snapshot["resources"])
        quotas = cast("list[dict[str, object]]", resources[0]["quota_facts"])
        self.assertEqual("direct_observation", quotas[0]["observation_class"])
        self.assertEqual(6, cast("dict[str, object]", quotas[0]["window"])["used_percent"])
        self.assertNotIn("private-scope", json.dumps(raw))
        self.assertNotIn("private-window", json.dumps(raw))

    def test_restricted_discovery_is_exposed_without_source_auth_details(self) -> None:
        source = SourceConfig("owned", "codex_subscription", "Synthetic", "worker-1")
        report = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at="2026-09-16T12:00:00.000Z", auth_state="authenticated",
            runtime_name="codex", runtime_version="1",
            models=(DiscoveredModel("restricted-model", ("high",)),),
        ),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(report)  # pyright: ignore[reportPrivateUsage]
        status, raw = self.observer("GET", "/observer/v1/snapshot")
        self.assertEqual(200, status)
        snapshot = cast("dict[str, object]", cast("dict[str, object]", raw)["snapshot"])
        discoveries = cast("list[dict[str, object]]", snapshot["discoveries"])
        self.assertEqual("model_not_allowed", discoveries[0]["reason"])
        self.assertNotIn("authentication", json.dumps(snapshot))
        self.assertNotIn("runtime_version", json.dumps(snapshot))

    def test_granted_discovery_and_historical_replay_survive_inventory_refresh(self) -> None:
        source = SourceConfig("owned", "codex_subscription", "Synthetic", "worker-1")
        report = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at="2026-09-16T12:00:00.000Z", auth_state="authenticated",
            runtime_name="codex", runtime_version="1",
            models=(DiscoveredModel("restricted-model", ("high",)),),
        ),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(report)  # pyright: ignore[reportPrivateUsage]
            before = cast("dict[str, object]", self.observer("GET", "/observer/v1/snapshot")[1])
            self.plane.service_set_source_model_policy("owned", {"allowed_models": ["restricted-model"]})
            status, raw = self.observer("GET", "/observer/v1/snapshot")
            self.assertEqual(200, status)
            waiting = cast("dict[str, object]", cast("dict[str, object]", raw)["snapshot"])
            discoveries = cast("list[dict[str, object]]", waiting["discoveries"])
            self.assertEqual("awaiting_inventory_refresh", discoveries[0]["reason"])
            status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": before["cursor"]})
            self.assertEqual(200, status)
            waiting_events = cast("list[dict[str, object]]", cast("dict[str, object]", raw)["events"])
            self.assertEqual(waiting, waiting_events[-1]["snapshot"])
            self.plane._apply_source_inventory(report)  # pyright: ignore[reportPrivateUsage]
        status, raw = self.observer("GET", "/observer/v1/snapshot")
        self.assertEqual(200, status)
        current = cast("dict[str, object]", cast("dict[str, object]", raw)["snapshot"])
        self.assertNotEqual("awaiting_inventory_refresh", cast("list[dict[str, object]]", current["discoveries"])[0]["reason"])
        status, raw = self.observer("POST", "/observer/v1/replay", {"cursor": before["cursor"]})
        self.assertEqual(200, status)
        events = cast("list[dict[str, object]]", cast("dict[str, object]", raw)["events"])
        self.assertTrue(any(event["snapshot"] == waiting for event in events))
        self.assertEqual(current, events[-1]["snapshot"])
        document = cast("dict[str, object]", json.loads(self.plane.producer_event_snapshot().payload))
        cast("list[dict[str, object]]", document["discoveries"])[0]["reason"] = "unapproved_reason"
        with self.assertRaises(ValueError):
            _ = project_snapshot(json.dumps(document))

    def test_faulted_producer_returns_safe_service_unavailable(self) -> None:
        with patch.object(self.plane, "producer_event_snapshot", side_effect=ServerStoreError("SYNTHETIC-PRIVATE")):
            status, raw = self.observer("GET", "/observer/v1/snapshot")
        self.assertEqual(503, status)
        self.assertNotIn("SYNTHETIC-PRIVATE", json.dumps(raw))

    def test_duplicate_authorization_headers_are_rejected(self) -> None:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.putrequest("GET", "/observer/v1/snapshot")
            connection.putheader("Authorization", f"Bearer {self.observer_key}")
            connection.putheader("Authorization", f"Bearer {self.observer_key}")
            connection.endheaders()
            reply = connection.getresponse()
            self.assertEqual(401, reply.status)
            _ = reply.read()
        finally:
            connection.close()

    def test_observer_role_cannot_accept_inference_grant(self) -> None:
        status, _ = self.admin_post("/control/clients", {"label": "observer", "role": "observer", "authorization": {}})
        self.assertEqual(400, status)

    def test_observer_never_displays_preexisting_inference_grant(self) -> None:
        config = self.plane.configuration
        grants = dict(config.client_authorizations)
        grants["reserved-observer"] = ClientAuthorization()
        self.plane._save_config(replace(config, client_authorizations=grants))  # pyright: ignore[reportPrivateUsage]
        _ = self.plane.service_issue_client_key({"client_id": "reserved-observer", "label": "observer", "role": "observer"})
        record = next(item for item in self.plane.clients_view() if item["client_id"] == "reserved-observer")
        self.assertEqual("observer", record["role"])
        self.assertIsNone(record["authorization"])


class ObserverDecisionProjectionTests(TestCase):
    def test_alias_considers_authorized_gate_failures_but_exact_pin_excludes_siblings(self) -> None:
        pinned = ModelIdentity("ollama", "pinned-model", "unconfigured")
        alternative = ModelIdentity("ollama", "alternative-model", "unconfigured")
        route: dict[str, object] = {"decision_id": "rd-" + "c" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [], "excluded": []},
            "target_exclusions": [{"resource_id": "alternative-resource", "provider": alternative.provider,
                "model": alternative.model, "variant": alternative.variant, "stage": "availability",
                "reason_codes": ["resource_unavailable"]}]}
        token_refusal = (("token-resource", pinned, "context_limit_insufficient",
                          "minimum_input_context_tokens", 993, 992),)
        alias = project_route_decision(route, gate_token_refusals=token_refusal,
            gate_exclusions=(("alternative-resource", alternative),))
        self.assertIsNone(alias["model"])
        self.assertEqual({"code": "no_eligible_target"}, alias["reason"])

        exact_pin = project_route_decision(route, gate_token_refusals=token_refusal)
        self.assertEqual(pinned.to_dict(), exact_pin["model"])
        self.assertEqual({"code": "context_limit_insufficient", "stage": "compatibility",
            "constraint": "minimum_input_context_tokens", "reason": "insufficient",
            "required_value": "993", "actual_value": "992"}, exact_pin["reason"])

    def test_distinct_selector_and_gate_candidates_remain_generic(self) -> None:
        first = ModelIdentity("ollama", "one", "unconfigured")
        second = ModelIdentity("ollama", "two", "unconfigured")
        first_candidate = {"identity": first.to_dict(), "reason_codes": ["hard_constraint_failed"],
                           "exclusion_stage": "hard_constraint", "hard_constraint_failures": []}
        route: dict[str, object] = {"decision_id": "rd-" + "9" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [first_candidate], "excluded": []},
            "target_exclusions": []}
        projected = project_route_decision(route, gate_token_refusals=(
            ("visible-resource", second, "context_limit_insufficient", "minimum_input_context_tokens", 993, 992),
        ))
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_selector_ties_do_not_pick_stable_identity_arbitrarily(self) -> None:
        identities = (ModelIdentity("ollama", "one", "unconfigured"),
                      ModelIdentity("ollama", "two", "unconfigured"))
        candidates = [{"identity": identity.to_dict(), "reason_codes": ["hard_constraint_failed"],
                       "exclusion_stage": "hard_constraint", "hard_constraint_failures": []}
                      for identity in identities]
        route: dict[str, object] = {"decision_id": "rd-" + "a" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": candidates, "excluded": []},
            "target_exclusions": []}
        projected = project_route_decision(route)
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_closest_selector_candidate_does_not_hide_other_excluded_identity(self) -> None:
        closest = ModelIdentity("ollama", "closest", "unconfigured")
        excluded = ModelIdentity("ollama", "excluded", "unconfigured")
        def candidate(identity: ModelIdentity) -> dict[str, object]:
            return {"identity": identity.to_dict(), "reason_codes": ["hard_constraint_failed"],
                    "exclusion_stage": "hard_constraint", "hard_constraint_failures": []}

        route: dict[str, object] = {"decision_id": "rd-" + "c" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [candidate(closest)], "excluded": [candidate(excluded)]},
            "target_exclusions": []}
        projected = project_route_decision(route)
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_conflicting_same_identity_selector_stages_remain_generic(self) -> None:
        identity = ModelIdentity("openai", "same-model", "unconfigured")
        candidate = {"identity": identity.to_dict(), "reason_codes": ["hard_constraint_failed"],
                     "exclusion_stage": "hard_constraint", "hard_constraint_failures": []}
        route: dict[str, object] = {"decision_id": "rd-" + "d" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [candidate], "excluded": []},
            "target_exclusions": []}
        projected = project_route_decision(route,
            selector_resources=(("source-a", identity),),
            selector_refusals=(
                ("source-a", identity, "hard_constraint", "hard_constraint_failed"),
                ("source-b", identity, "capacity", "quota_exhausted"),
            ), include_provenance=True)
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_mi_block_and_selector_token_refusal_remain_generic(self) -> None:
        identity = ModelIdentity("openai", "same-model", "unconfigured")
        candidate = {"identity": identity.to_dict(), "reason_codes": ["hard_constraint_failed"],
                     "exclusion_stage": "hard_constraint",
                     "hard_constraint_failures": [{"constraint": "minimum_input_context_tokens",
                                                    "reason": "context_limit_insufficient"}]}
        route: dict[str, object] = {"decision_id": "rd-" + "e" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [candidate], "excluded": []}, "target_exclusions": []}
        projected = project_route_decision(route,
            selector_resources=(("selector-resource", identity),),
            selector_refusals=(("selector-resource", identity, "hard_constraint", "hard_constraint_failed"),),
            mi_blocked=frozenset({identity}),
            mi_blocked_resources=(("mi-resource", identity),), include_provenance=True)
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_reservation_and_policy_refusal_stages_are_equivalent(self) -> None:
        identity = ModelIdentity("openai", "reserved-model", "unconfigured")
        candidate = {"identity": identity.to_dict(), "reason_codes": ["reservation_blocked"],
                     "exclusion_stage": "policy", "hard_constraint_failures": []}
        route: dict[str, object] = {"decision_id": "rd-" + "f" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [candidate], "excluded": []},
            "target_exclusions": [{"resource_id": "reservation-resource", "provider": "openai",
                                   "model": "reserved-model", "stage": "policy",
                                   "reason_codes": ["reservation_blocked"]}]}
        projected = project_route_decision(route,
            gate_exclusions=(("reservation-resource", identity),),
            selector_resources=(),
            selector_refusals=(("reservation-resource", identity, "reservation", "reservation_blocked"),),
            include_provenance=True)
        self.assertEqual(identity.to_dict(), projected["model"])
        self.assertEqual({"code": "reservation_blocked", "stage": "policy"}, projected["reason"])

    def test_ambiguous_gate_token_refusals_do_not_name_a_candidate(self) -> None:
        first = ModelIdentity("ollama", "one", "unconfigured")
        second = ModelIdentity("ollama", "two", "unconfigured")
        route: dict[str, object] = {"decision_id": "rd-" + "8" * 32, "target": None,
                                    "reason_codes": ["no_eligible_target"],
                                    "selection": {"closest_candidates": [], "excluded": []}}
        refusals = (("r1", first, "context_limit_insufficient", "minimum_input_context_tokens", 993, 992),
                    ("r2", second, "context_limit_insufficient", "minimum_input_context_tokens", 993, 992))
        projected = project_route_decision(route, gate_token_refusals=refusals)
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])
        projected = project_route_decision(route)
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_conflicting_resource_limits_for_one_identity_remain_generic(self) -> None:
        identity = ModelIdentity("ollama", "one", "unconfigured")
        route: dict[str, object] = {"decision_id": "rd-" + "b" * 32, "target": None,
            "reason_codes": ["no_eligible_target"],
            "selection": {"closest_candidates": [], "excluded": []}, "target_exclusions": []}
        projected = project_route_decision(route, gate_token_refusals=(
            ("resource-a", identity, "context_limit_insufficient", "minimum_input_context_tokens", 993, 992),
            ("resource-b", identity, "context_limit_insufficient", "minimum_input_context_tokens", 993, 900),
        ))
        self.assertIsNone(projected["model"])
        self.assertEqual({"code": "no_eligible_target"}, projected["reason"])

    def test_required_variant_gate_refusal_precedes_ineligible_sibling(self) -> None:
        required = ModelIdentity("openai", "example", "medium")
        sibling = ModelIdentity("openai", "example", "high")
        candidate = {"identity": sibling.to_dict(), "reason_codes": ["hard_constraint_failed"],
                     "exclusion_stage": "hard_constraint"}
        decision = {"decision_id": "rd-" + "5" * 32, "target": None,
                    "reason_codes": ["no_eligible_target"],
                    "selection": {"closest_candidates": [candidate], "excluded": [candidate]},
                    "target_exclusions": [{"resource_id": "known", "provider": required.provider,
                                           "model": required.model, "stage": "authorization",
                                           "reason_codes": ["resource_blocked"]}]}
        result = project_route_decision(decision, candidate_identities=frozenset({required}),
                                        gate_exclusions=(("known", required),))
        self.assertEqual(required.to_dict(), result["model"])
        self.assertEqual({"code": "resource_blocked", "stage": "authorization"}, result["reason"])
        result = project_route_decision(decision, candidate_identities=frozenset({required}))
        self.assertIsNone(result["model"])
        self.assertEqual({"code": "no_eligible_target"}, result["reason"])

    def test_exact_pin_exclusion_requires_visibility_and_identity(self) -> None:
        model = ModelIdentity("ollama", "example", "unconfigured")
        scoped = (("known", model),)
        exclusion = {"resource_id": "known", "provider": model.provider, "model": model.model,
                     "stage": "availability", "reason_codes": ["adapter_unavailable"]}
        decision: dict[str, object] = {"decision_id": "rd-" + "3" * 32, "target": None,
                    "reason_codes": ["pinned_request_failed"], "selection": {"closest_candidates": [], "excluded": []}}
        actual = project_route_decision({**decision, "target_exclusions": [exclusion]}, gate_exclusions=scoped)
        self.assertEqual(model.to_dict(), actual["model"])
        self.assertEqual({"code": "adapter_unavailable", "stage": "availability"}, actual["reason"])
        restricted = {"resource_id": "restricted", "stage": "availability", "reason_codes": ["adapter_unavailable"]}
        actual = project_route_decision({**decision, "target_exclusions": [restricted]}, gate_exclusions=scoped)
        self.assertIsNone(actual["model"])
        self.assertEqual({"code": "pinned_request_failed"}, actual["reason"])

    def test_only_token_constraints_expose_values(self) -> None:
        candidate = {
            "identity": {"provider": "ollama", "model": "model", "variant": "unconfigured"},
            "reason_codes": ["hard_constraint_failed"], "exclusion_stage": "hard_constraint",
            "hard_constraint_failures": [{"constraint": "privacy_constraint", "reason": "privacy_unsatisfied",
                                          "required_value": "123", "actual_value": "456"}],
        }
        projected = project_route_decision({"decision_id": "rd-" + "1" * 32, "target": None,
            "selection": {"closest_candidates": [candidate], "excluded": []}})
        self.assertEqual({"code": "hard_constraint_failed", "stage": "hard_constraint",
                          "constraint": "privacy_constraint", "reason": "privacy_unsatisfied"}, projected["reason"])

    def test_registry_exclusions_do_not_explain_unrelated_refusals(self) -> None:
        for codes, expected in (
            (["no_eligible_target", "pinned_request_failed", "pin_target_not_found"], "pin_target_not_found"),
            (["no_eligible_target"], "no_eligible_target"),
        ):
            with self.subTest(reason=expected):
                projected = project_route_decision({"decision_id": "rd-" + "2" * 32, "target": None,
                    "reason_codes": codes, "selection": {"closest_candidates": [], "excluded": []},
                    "target_exclusions": [{"provider": "ollama", "model": "unrelated", "variant": "unconfigured",
                                           "stage": "binding", "reason_codes": ["capability_unassessed"]}]})
                self.assertIsNone(projected["model"])
                self.assertEqual({"code": expected}, projected["reason"])


class ObserverMigrationTests(TestCase):
    def test_v5_existing_keys_remain_inference_after_role_migration(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / STORE_FILE_NAME
            connection = sqlite3.connect(path)
            try:
                for version, statements in MIGRATIONS:
                    if version > 5:
                        break
                    for statement in statements:
                        _ = connection.execute(statement)
                    _ = connection.execute("INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)", (version, "2026-09-16T12:00:00.000Z"))
                _ = connection.execute("INSERT INTO client_keys(client_id, key_hash, label, created_at, revoked_at) VALUES (?, ?, ?, ?, NULL)",
                                       ("existing", "0" * 64, "existing client", "2026-09-16T12:00:00.000Z"))
                connection.commit()
            finally:
                connection.close()
            os.chmod(path, 0o600)
            store = ServerStore.open(Path(root))
            try:
                self.assertEqual("inference", store.list_client_keys()[0].role)
                self.assertEqual({"existing": "0" * 64}, store.active_client_key_hashes())
                self.assertEqual({}, store.active_client_key_hashes(role="observer"))
            finally:
                store.close()
