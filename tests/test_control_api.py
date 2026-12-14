"""Control-API tests for the M09 server component (issue #94).

Covers: first-run state and forced onboarding; identity-class separation;
authenticated machine-interface control endpoints with exact v1 envelopes
(M08 remote-bridge parity through ``scarcity_router.remote`` itself);
provider/resource/alias/client/worker administration; hash-only key
storage; redaction of diagnostics and secret-free export; persistence
across restart; and the single configuration source of truth.

Deterministic: synthetic collectors, injected clock, loopback listener.
"""

from __future__ import annotations

import hashlib
import copy
import http.client
import json
import sqlite3
import threading
import unittest
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import replace
from pathlib import Path
from typing import cast, override
from unittest.mock import patch

from scarcity_router.control_api import ControlPlane
from scarcity_router.control_errors import ControlHTTPError
from scarcity_router.errors import RemoteBridgeError
from scarcity_router.gateway_contracts import GatewayError
from scarcity_router.routing_core import AdministratorConstraints, ClientAuthorization, ClientRoutingProfile, CompatibilityCell
from scarcity_router.execution_sources import SourceRegistry
from scarcity_router.model_inventory import DiscoveredModel, ModelInventoryReport, SourceInventory
from scarcity_router.resource_state import QuotaFact, ResourceHealth, ResourceRegistry, ResourceStateSnapshot, WorkerStateReport
from scarcity_router.capacity import CapacityWindow
from scarcity_router.selection_types import EvidenceRef, ModelCatalog
from scarcity_router.machine_api import (
    ENVELOPE_SCHEMA_VERSION,
)
from scarcity_router.remote import RemoteScarcityClient, RemoteServerConfig
from scarcity_router.server_config import ResourceConfig, ServerConfiguration, SourceConfig
from scarcity_router.server_store import ServerStoreError
from scarcity_router.status import collect_status

from tests.openai_http_fixtures import ScriptedProviderServer
from tests.gateway_fixtures import observation, canonical, parse_chat_request
from tests.server_fixtures import (
    FAKE_ADMIN_PASSWORD,
    FAKE_ADMIN_CLAIM,
    FAKE_PROVIDER_SECRET,
    T_EVAL,
    ServerHarness,
    synthetic_collectors,
)

REPO = Path(__file__).resolve().parents[1]


def _csrf_headers(plane: ControlPlane, cookie: str) -> dict[str, str]:
    csrf = plane.csrf_token_for_cookie(cookie)
    assert csrf is not None
    return {"X-Scarcity-CSRF": csrf}


class FirstRunTests(ServerHarness):
    def test_concurrent_bootstrap_has_one_winner(self) -> None:
        from scarcity_router.control_api import hash_admin_password

        barrier = threading.Barrier(2)
        outcomes: list[str] = []

        def synchronized_hash(password: str, *, iterations: int) -> tuple[str, str, int]:
            _ = barrier.wait(timeout=10)
            return hash_admin_password(password, iterations=iterations)

        def claim() -> None:
            try:
                self.plane.service_bootstrap_admin(password=FAKE_ADMIN_PASSWORD, confirm=True, claim=FAKE_ADMIN_CLAIM)
            except ControlHTTPError:
                outcomes.append("refused")
            else:
                outcomes.append("accepted")

        with patch("scarcity_router.control_api.hash_admin_password", synchronized_hash):
            workers = [threading.Thread(target=claim) for _ in range(2)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(timeout=15)
        self.assertTrue(all(not worker.is_alive() for worker in workers))
        self.assertCountEqual(["accepted", "refused"], outcomes)

    def test_claim_required_expiry_and_reprovision(self) -> None:
        from scarcity_router.control_api import hash_token

        for claim in (None, "incorrect"):
            status, _body, headers = self.exchange("POST", "/control/bootstrap/admin", {
                "password": FAKE_ADMIN_PASSWORD, "confirm": True, "claim": claim,
            })
            self.assertEqual(401, status)
            self.assertFalse(any(name.lower() == "set-cookie" for name, _ in headers))
        self.assertTrue(self.plane.store.provision_admin_claim(
            token_hash=hash_token(FAKE_ADMIN_CLAIM), expires_at="2026-09-16T12:00:00.000Z"))
        status, _body, _headers = self.exchange("POST", "/control/bootstrap/admin", {
            "password": FAKE_ADMIN_PASSWORD, "confirm": True,
        })
        self.assertEqual(401, status)
        self.assertTrue(self.plane.store.provision_admin_claim(
            token_hash=hash_token(FAKE_ADMIN_CLAIM), expires_at="9999-01-01T00:00:00.000Z"))
        self.onboard(login=False)
        self.assertFalse(self.plane.store.provision_admin_claim(
            token_hash=hash_token("replacement"), expires_at="9999-01-01T00:00:00.000Z"))

    def test_concurrent_http_claims_one_session(self) -> None:
        from scarcity_router.control_api import hash_admin_password

        barrier = threading.Barrier(2)
        responses: list[tuple[int, object, list[tuple[str, str]]]] = []

        def synchronized_hash(password: str, *, iterations: int) -> tuple[str, str, int]:
            _ = barrier.wait(timeout=10)
            return hash_admin_password(password, iterations=iterations)

        def request() -> None:
            responses.append(self.exchange("POST", "/control/bootstrap/admin", {
                "password": FAKE_ADMIN_PASSWORD, "confirm": True,
            }))

        with patch("scarcity_router.control_api.hash_admin_password", synchronized_hash):
            workers = [threading.Thread(target=request) for _ in range(2)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(timeout=15)
        self.assertTrue(all(not worker.is_alive() for worker in workers))
        self.assertCountEqual([200, 401], [response[0] for response in responses])
        self.assertEqual(1, sum(name.lower() == "set-cookie" for _, _, headers in responses for name, _ in headers))

    def test_claim_survives_failed_transaction_and_restart(self) -> None:
        from scarcity_router.control_api import hash_token
        from scarcity_router.server_store import ServerStoreError

        store = self.plane.store
        connection = store._connection  # pyright: ignore[reportPrivateUsage]
        _ = connection.execute(
            "CREATE TRIGGER fail_bootstrap BEFORE INSERT ON administrator_identity "
            + "BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END"
        )
        with self.assertRaises(ServerStoreError):
            _ = store.consume_admin_claim(token_hash=hash_token(FAKE_ADMIN_CLAIM),
                password_salt_hex="aa", password_hash_hex="bb", pbkdf2_iterations=1000,
                at="2026-09-16T12:00:00.000Z")
        _ = connection.execute("DROP TRIGGER fail_bootstrap")
        self.assertIsNone(store.admin_identity())
        from scarcity_router.server_store import ServerStore
        other = ServerStore.open(self.data_dir)
        try:
            self.assertTrue(other.consume_admin_claim(token_hash=hash_token(FAKE_ADMIN_CLAIM),
                password_salt_hex="aa", password_hash_hex="bb", pbkdf2_iterations=1000,
                at="2026-09-16T12:00:00.000Z"))
            self.assertFalse(store.consume_admin_claim(token_hash=hash_token(FAKE_ADMIN_CLAIM),
                password_salt_hex="cc", password_hash_hex="dd", pbkdf2_iterations=1000,
                at="2026-09-16T12:00:00.000Z"))
            identity = store.admin_identity()
            assert identity is not None
            self.assertEqual("bb", identity.password_hash_hex)
        finally:
            other.close()

    def test_two_store_instances_compete_for_same_claim(self) -> None:
        from scarcity_router.control_api import hash_token
        from scarcity_router.server_store import ServerStore

        other = ServerStore.open(self.data_dir)
        barrier = threading.Barrier(2)
        results: list[bool] = []

        def consume(store: ServerStore, password_hash: str) -> None:
            _ = barrier.wait(timeout=10)
            results.append(store.consume_admin_claim(
                token_hash=hash_token(FAKE_ADMIN_CLAIM), password_salt_hex="aa",
                password_hash_hex=password_hash, pbkdf2_iterations=1000,
                at="2026-09-16T12:00:00.000Z"))

        workers = [threading.Thread(target=consume, args=(store, str(index)))
                   for index, store in enumerate((self.plane.store, other))]
        try:
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(timeout=15)
            self.assertTrue(all(not worker.is_alive() for worker in workers))
            self.assertCountEqual([True, False], results)
        finally:
            other.close()

    def test_no_admin_configured_forces_onboarding(self) -> None:
        status, _payload, _headers = self.exchange("GET", "/control/state")
        self.assertEqual(401, status)
        status, _payload, headers = self.exchange("GET", "/")
        self.assertEqual(303, status)
        locations = [value for name, value in headers if name.lower() == "location"]
        self.assertEqual(["/admin/onboarding"], locations)
        # The default configuration is the neutral one.
        self.assertEqual(
            {"schema_version": 2}, self.plane.configuration.to_document()
        )

    def test_bootstrap_sets_up_and_second_bootstrap_conflicts(self) -> None:
        status, _payload, headers = self.exchange(
            "POST",
            "/control/bootstrap/admin",
            {"password": FAKE_ADMIN_PASSWORD, "confirm": True},
        )
        self.assertEqual(200, status)
        cookies = [value for name, value in headers if name.lower() == "set-cookie"]
        self.assertTrue(cookies)
        status, _payload, _headers = self.exchange(
            "POST",
            "/control/bootstrap/admin",
            {"password": FAKE_ADMIN_PASSWORD, "confirm": True},
        )
        self.assertEqual(409, status)

    def test_bootstrap_rejects_weak_passwords(self) -> None:
        for password in ("short", "", None, "x" * 200, " padded-long-password-x "):
            with self.subTest(password=password):
                status, _payload, _headers = self.exchange(
                    "POST",
                    "/control/bootstrap/admin",
                    {"password": password, "confirm": True},
                )
                self.assertEqual(400, status)

    def test_bootstrap_requires_explicit_confirmation(self) -> None:
        status, _payload, _headers = self.exchange(
            "POST",
            "/control/bootstrap/admin",
            {"password": FAKE_ADMIN_PASSWORD},
        )
        self.assertEqual(400, status)

    def test_login_logout_cycle(self) -> None:
        self.onboard(login=False)
        status, _payload, _headers = self.exchange(
            "POST", "/control/session", {"password": "wrong-password-entirely"}
        )
        self.assertEqual(401, status)
        status, payload, headers = self.exchange(
            "POST", "/control/session", {"password": FAKE_ADMIN_PASSWORD}, with_session=False
        )
        self.assertEqual(200, status)
        self.assertEqual({"status": "ok"}, payload)
        cookies = [value for name, value in headers if name.lower() == "set-cookie"]
        self.assertTrue(cookies)
        login = {"Cookie": cookies[0].split(";", 1)[0]}
        path = "/control/session"
        self.assertEqual(401, self.exchange("GET", path, with_session=False)[0])
        status, payload, headers = self.exchange("GET", path, headers=login, with_session=False)
        self.assertEqual(200, status)
        self.assertIn(("Cache-Control", "no-store"), headers)
        session = cast("dict[str, str]", payload)
        self.assertEqual({"csrf_token"}, set(session))
        csrf = {"X-Scarcity-CSRF": session["csrf_token"]}
        # The bootstrap session is still valid, but cannot use the login's token.
        self.assertEqual(403, self.exchange("DELETE", path, headers=csrf)[0])
        self.assertEqual(200, self.exchange("DELETE", path, headers=login | csrf, with_session=False)[0])
        self.assertEqual(401, self.exchange("GET", path, headers=login, with_session=False)[0])


class IdentitySeparationTests(ServerHarness):
    def test_admin_session_cannot_call_machine_endpoints(self) -> None:
        self.onboard(login=False)
        status, _payload, _headers = self.exchange("GET", "/v1/status")
        self.assertEqual(401, status)

    def test_client_key_cannot_call_administration(self) -> None:
        self.onboard()
        client_headers = {"Authorization": f"Bearer {self.client_key}"}
        # Present the client key WITHOUT the administrator session cookie.""
        for method, path in (
            ("GET", "/control/state"),
            ("POST", "/control/providers"),
            ("POST", "/control/sources/example/model-policy"),
            ("DELETE", "/control/clients/whatever"),
        ):
            with self.subTest(path=path):
                status, _payload, _headers = self.exchange(
                    method,
                    path,
                    {} if method == "POST" else None,
                    headers=client_headers,
                    with_session=False,
                )
                self.assertEqual(401, status, path)
        # HTML navigation redirects to the login page instead of ever
        # rendering administration content for a client key.
        for path in ("/admin", "/admin/diagnostics"):
            with self.subTest(path=path):
                status, _payload, headers = self.exchange(
                    "GET",
                    path,
                    None,
                    headers=client_headers,
                    with_session=False,
                )
                self.assertEqual(303, status, path)
                locations = [
                    value for name, value in headers if name.lower() == "location"
                ]
                self.assertEqual(["/admin/login"], locations)

    def test_unknown_control_paths_are_404_after_authentication(self) -> None:
        self.onboard()
        status, _payload, _headers = self.exchange("GET", "/control/nope")
        self.assertEqual(404, status)


class SourcePolicyMigrationTests(ServerHarness):
    def test_admin_migrates_legacy_track_grant_without_deleting_source(self) -> None:
        self.onboard()
        source = SourceConfig("personal-openai", "codex_subscription", "Personal",
                              "worker-1", allowed_tracks=("openai/sol",))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            status, _payload = self.admin_post(
                "/control/sources/personal-openai/model-policy",
                {"allowed_models": ["gpt-6-sol"], "capacity_scope_ids": ["codex"]},
            )
        self.assertEqual(200, status)
        updated = self.plane.configuration.source_by_id("personal-openai")
        assert updated is not None
        self.assertEqual(("gpt-6-sol",), updated.allowed_models)
        self.assertEqual(("codex",), updated.capacity_scope_ids)
        self.assertEqual((), updated.allowed_tracks)
        self.assertEqual(source.worker_id, updated.worker_id)
        secret_marker = "SYNTHETIC-SECRET-DO-NOT-ECHO"
        status, response = self.admin_post(
            "/control/sources/personal-openai/model-policy", {
                "allowed_models": ["gpt-6-sol"], "context_evidence": [{
                    "model": "gpt-6-sol", "variant": "high", "runtime_version": "1.0.0", "input_tokens": 4096,
                    "evidence_ref": secret_marker, "verified_at": "2026-09-15T12:00:00.000Z",
                    "valid_until": "2026-09-16T12:00:00.000Z",
                }],
            },
        )
        self.assertEqual(400, status)
        self.assertNotIn(secret_marker, json.dumps(response))
        self.assertEqual(updated, self.plane.configuration.source_by_id("personal-openai"))

    def test_worker_reassignment_does_not_reuse_previous_observation(self) -> None:
        source = SourceConfig("owned", "codex_subscription", "Owned", "worker-1",
                              allowed_models=("synthetic-model",))
        inventory = SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at="2026-09-16T12:00:00.000Z", auth_state="authenticated",
            runtime_name="codex", runtime_version="1", models=(DiscoveredModel("synthetic-model", ("high",)),),
        )
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(ServerConfiguration(sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(ModelInventoryReport(worker_id="worker-1", sources=(inventory,)))  # pyright: ignore[reportPrivateUsage]
            registration = self.plane.current_application().registry.registry_snapshot(
                now="2026-09-16T12:00:00.000Z"
            ).entries[0]
            observation = ResourceStateSnapshot(
                schema_version=1, identity=registration.identity,
                observed_at="2026-09-16T12:00:00.000Z", health=ResourceHealth(status="ok"),
            )
            self.plane.apply_worker_report(WorkerStateReport(
                schema_version=1, worker_id="worker-1", reported_at="2026-09-16T12:00:00.000Z",
                resources=(observation,),
            ))
            new_source = replace(source, worker_id="worker-2")
            self.plane._save_config(ServerConfiguration(sources=(new_source,)))  # pyright: ignore[reportPrivateUsage]
            self.plane._apply_source_inventory(ModelInventoryReport(worker_id="worker-2", sources=(inventory,)))  # pyright: ignore[reportPrivateUsage]
        entry = self.plane.current_application().registry.registry_snapshot(
            now="2026-09-16T12:00:00.000Z"
        ).entries[0]
        self.assertIsNone(entry.observation)


class UnauthenticatedMutationTests(ServerHarness):
    def test_every_mutation_requires_a_session(self) -> None:
        self.onboard(login=False)
        for method, path, payload in (
            ("POST", "/control/providers", {"provider_id": "x"}),
            ("POST", "/control/resources", {}),
            ("PUT", "/control/aliases/anything", {"profile_id": "deep_coding"}),
            ("POST", "/control/clients", {"label": "x"}),
            ("DELETE", "/control/clients/client-a", None),
            ("POST", "/control/workers/pairing-codes", {"label": "x"}),
            ("DELETE", "/control/workers/worker-a", None),
            ("POST", "/control/resources/r1/enabled", {"enabled": True}),
            ("DELETE", "/control/session", None),
        ):
            with self.subTest(path=path):
                status, _payload, _headers = self.exchange(
                    method, path, payload, with_session=False
                )
                self.assertEqual(401, status, path)

    def test_session_mutations_without_csrf_are_forbidden(self) -> None:
        self.onboard(login=False)
        status, _payload, _headers = self.exchange(
            "POST", "/control/clients", {"label": "x"}
        )
        self.assertEqual(403, status)


class MachineEndpointTests(ServerHarness):
    def test_machine_endpoints_require_a_client_key(self) -> None:
        self.onboard(login=False)
        for path, method in (
            ("/v1/status", "GET"),
            ("/v1/select", "POST"),
            ("/v1/simulate", "POST"),
        ):
            status, _payload, _headers = self.exchange(
                method, path, {} if method == "POST" else None
            )
            self.assertEqual(401, status, path)

    def test_select_rejects_legacy_profile_with_actionable_payload(self) -> None:
        self.onboard()
        status, payload, _headers = self.exchange(
            "POST",
            "/v1/select",
            {"profile_id": "not-a-profile"},
            headers={"Authorization": f"Bearer {self.client_key}"},
        )
        self.assertEqual(400, status)
        error = cast("dict[str, object]", cast("dict[str, object]", payload)["error"])
        self.assertEqual("invalid_request", error["code"])
        self.assertIn("explicit requirement", cast(str, error["message"]))

    def test_unscoped_replenishment_is_refused_actionably(self) -> None:
        self.onboard()
        status, payload, _headers = self.exchange("POST", "/v1/select", {
            "requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}},
            "replenishment_states": [{"provider": "openai", "kind": "rate_limit_reset",
                                      "available_count": 1, "details_known": True,
                                      "retrieved_at": "2026-09-16T12:00:00.000Z"}],
        }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(400, status)
        self.assertIn("exact source", json.dumps(payload))


class RemoteBridgeParityTests(ServerHarness):
    """remote.py against the REAL server: bearer auth + v1 envelopes."""

    cookie: str = ""

    def _client(self) -> RemoteScarcityClient:
        config = RemoteServerConfig(
            base_url=f"http://127.0.0.1:{self.port}",
            api_key=self.client_key,
        )
        return RemoteScarcityClient(config)

    def test_remote_status_matches_locally_collected_envelope(self) -> None:
        self.onboard()
        remote = self._client().status()
        self.assertEqual(ENVELOPE_SCHEMA_VERSION, remote["schema_version"])
        observation = collect_status(
            collectors=synthetic_collectors(), clock=lambda: T_EVAL
        )
        remote_snapshots = remote["snapshots"]
        assert isinstance(remote_snapshots, list)
        self.assertEqual(
            [snapshot.to_dict() for snapshot in observation.snapshots],
            remote_snapshots,
        )
        self.assertTrue(remote_snapshots)
        # The additive D-039 eligibility field rides along.
        self.assertIn("eligibility", remote)

    def test_remote_select_and_simulate_round_trip(self) -> None:
        self.onboard()
        client = self._client()
        requirement: dict[str, object] = {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}}
        decision = client.select({"requirement": requirement})
        self.assertIn("decision", decision)
        self.assertIsNotNone(decision["decision"])
        self.assertEqual(2, decision["schema_version"])
        result = client.simulate({"requirement": requirement, "overrides": {}})
        self.assertIn("result", result)

    def test_authenticated_select_without_sources_does_not_invent_models(self) -> None:
        self.onboard()
        decision = self._client().select({"requirement": {
            "task_level": "L0", "capability_minima": {}, "hard_constraints": {},
        }})
        payload = cast("dict[str, object]", decision["decision"])
        self.assertIsNone(payload["selected"])
        self.assertEqual("runtime_inventory", payload["selection_input_kind"])

    def test_machine_selection_and_simulation_respect_resource_authority(self) -> None:
        self.onboard()
        sources = SourceRegistry()
        sources.sync_configuration((SourceConfig(
            "owned", "codex_subscription", "Owned", "worker-1", allowed_models=("synthetic-model",),
            capacity_scope_ids=("codex",),
        ),))
        _ = sources.apply_inventory(ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at="2026-09-16T12:00:00.000Z", auth_state="authenticated",
            runtime_name="codex", runtime_version="1", models=(DiscoveredModel("synthetic-model", ("high",)),),
        ),)))
        registration = sources.derived_registrations()[0]
        registry = ResourceRegistry(clock=lambda: "2026-09-16T12:00:00.000Z")
        registry.register(registration)
        registry.apply_snapshot(ResourceStateSnapshot(
            schema_version=1, identity=registration.identity,
            observed_at="2026-09-16T12:00:00.000Z", health=ResourceHealth(status="ok"),
            quota_facts=(QuotaFact("provider_telemetry", CapacityWindow(
                resource="tokens", kind="five_hour", scope_id="codex", duration_seconds=18000,
                used_percent=20, remaining_percent=80,
            )),),
        ))
        application = copy.copy(self.plane.current_application())
        application.catalog = sources.derived_catalog_entries(ModelCatalog(None, None, ()))
        application.registry = registry
        application.client_authorizations = None
        document: dict[str, object] = {"requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}}}
        with patch.object(self.plane, "current_application", return_value=application), \
             patch.object(application.adapters, "supports_resource", return_value=True), \
             patch("scarcity_router.control_api.collect_status", side_effect=RuntimeError("unrelated host collector")):
            selection = self._client().select(document)
            simulation = self._client().simulate({**document, "overrides": {}})
            selected = cast("dict[str, object]", selection["decision"])["selected"]
            self.assertIsNotNone(selected)
            application.compatibility_cells = (CompatibilityCell(
                channel="worker_bridged", provider="openai", model="synthetic-model", feature="tool_calls",
                value="PASS", adapter="synthetic-adapter", adapter_version="1.0.0",
                evidence=EvidenceRef(source="synthetic", identifier="tool-fixture", date="2026-09-16"),
            ),)
            tools: dict[str, object] = {"requirement": {"task_level": "L0", "capability_minima": {},
                                                       "hard_constraints": {"requires_tool_use": True}}}
            application.continuation_capability_source = lambda: frozenset((registration.identity.resource_id,))
            self.assertIsNotNone(cast("dict[str, object]", self._client().select(tools)["decision"])["selected"])
            tool_simulation = cast("dict[str, object]", self._client().simulate({**tools, "overrides": {}})["result"])
            self.assertIsNotNone(cast("dict[str, object]", tool_simulation["simulated"])["selected"])
            def no_capable_resources() -> frozenset[str]:
                return frozenset()
            for source in (None, no_capable_resources):
                application.continuation_capability_source = source
                self.assertIsNone(cast("dict[str, object]", self._client().select(tools)["decision"])["selected"])
                tool_simulation = cast("dict[str, object]", self._client().simulate({**tools, "overrides": {}})["result"])
                self.assertIsNone(cast("dict[str, object]", tool_simulation["simulated"])["selected"])
            def failed_capability() -> frozenset[str]:
                raise RuntimeError("synthetic unavailable capability source")
            application.continuation_capability_source = failed_capability
            self.assertIsNone(cast("dict[str, object]", self._client().select(tools)["decision"])["selected"])
            tool_simulation = cast("dict[str, object]", self._client().simulate({**tools, "overrides": {}})["result"])
            self.assertIsNone(cast("dict[str, object]", tool_simulation["simulated"])["selected"])
            simulated = cast("dict[str, object]", simulation["result"])
            self.assertEqual(selected, cast("dict[str, object]", simulated["baseline"])["selected"])
            exhausted = self._client().simulate({**document, "overrides": {"capacity_percentages": [{
                "provider": "openai", "scope_id": "codex", "resource": "tokens",
                "kind": "five_hour", "remaining_percent": 0,
            }]}})
            exhausted_result = cast("dict[str, object]", exhausted["result"])
            self.assertIsNone(cast("dict[str, object]", exhausted_result["simulated"])["selected"])
            future = self._client().simulate({**document, "overrides": {
                "evaluated_at": "2026-09-17T12:00:00.000Z",
            }})
            future_result = cast("dict[str, object]", future["result"])
            self.assertIsNone(cast("dict[str, object]", future_result["simulated"])["selected"])
            self.assertIsNotNone(cast("dict[str, object]", self._client().select(document)["decision"])["selected"])
            second_identity = replace(registration.identity, resource_id="other:synthetic-model:high")
            second = replace(registration, identity=second_identity)
            registry.register(second)
            first_observation = next(entry.observation for entry in registry.registry_snapshot(
                now="2026-09-16T12:00:00.000Z").entries if entry.identity.resource_id == registration.identity.resource_id)
            assert first_observation is not None
            registry.apply_snapshot(replace(first_observation, identity=second_identity))
            model_entry = application.catalog.entries[0]
            original_binding = model_entry.resource_capacity_bindings[0][1]
            application.catalog = replace(application.catalog, entries=(replace(
                model_entry,
                capacity_binding_resources=tuple(sorted((registration.identity.resource_id, second_identity.resource_id))),
                resource_capacity_bindings=tuple(sorted(((registration.identity.resource_id, original_binding),
                                                         (second_identity.resource_id, original_binding)))),
            ),))
            with self.assertRaises(RemoteBridgeError):
                _ = self._client().simulate({**document, "overrides": {"capacity_percentages": [{
                    "provider": "openai", "scope_id": "codex", "resource": "tokens",
                    "kind": "five_hour", "remaining_percent": 0,
                }]}})
            application.client_authorizations = {self.client_id: ClientAuthorization(blocked_resource_ids=(registration.identity.resource_id,))}
            allowed = self._client().select(document)
            public_route = cast("dict[str, object]", allowed["route"])
            target = cast("dict[str, object]", public_route["target"])
            self.assertEqual(second_identity.resource_id, cast("dict[str, object]", target["resource"])["resource_id"])

    def test_remote_select_surfaces_server_rejections(self) -> None:
        self.onboard()
        with self.assertRaises(RemoteBridgeError) as caught:
            _ = self._client().select({"profile_id": "no-such-profile"})
        self.assertIn("invalid request", str(caught.exception))

    def test_wrong_key_is_an_explicit_authentication_failure(self) -> None:
        self.onboard()
        config = RemoteServerConfig(
            base_url=f"http://127.0.0.1:{self.port}",
            api_key="sk-sr-completely-wrong-key",
        )
        with self.assertRaises(RemoteBridgeError) as caught:
            _ = RemoteScarcityClient(config).status()
        self.assertIn("authentication failed", str(caught.exception))

    def test_revoked_key_stops_working_immediately(self) -> None:
        self.onboard()
        client = self._client()
        _ = client.status()
        self.plane.service_revoke_client_key(self.client_id)
        with self.assertRaises(RemoteBridgeError) as caught:
            _ = client.status()
        self.assertIn("authentication failed", str(caught.exception))


class ClientKeyAdministrationTests(ServerHarness):
    def test_cleanup_after_failed_rebuild_cannot_leave_live_authority(self) -> None:
        from scarcity_router.gateway_contracts import GatewayError

        self.onboard()
        other = self.plane.service_issue_client_key({"label": "other"})
        authority = self.plane.current_application().authority_source
        assert authority is not None
        _ = authority(self.client_id)
        with patch.object(self.plane, "_rebuild_application", side_effect=RuntimeError("rebuild failed")):
            with self.assertRaises(RuntimeError):
                self.plane.service_revoke_client_key(self.client_id)
        with self.assertRaises(GatewayError):
            _ = authority(self.client_id)
        self.assertEqual(200, self.admin_post("/control/clients/cleanup", {
            "client_ids": [self.client_id], "confirm": True,
        })[0])
        with self.assertRaises(GatewayError):
            _ = authority(self.client_id)
        _ = authority(cast(str, other["client_id"]))
        for path in ("/v1/status", "/v1/models"):
            self.assertEqual(401, self.exchange("GET", path, with_session=False,
                headers={"Authorization": f"Bearer {self.client_key}"})[0])

    def test_cleanup_requires_admin_confirmation_and_atomic_revoked_selection(self) -> None:
        self.onboard()
        path = "/control/clients/cleanup"
        source = self.client_id
        self.plane.service_revoke_client_key(source)
        body = {"client_ids": [source], "confirm": True}
        self.assertEqual(401, self.exchange("POST", path, body, with_session=False)[0])
        self.assertEqual(403, self.exchange("POST", path, body)[0])
        for selection in ([], [source, source], [source, None], source):
            self.assertEqual(400, self.admin_post(path, {**body, "client_ids": selection})[0])
        self.assertEqual(400, self.admin_post(path, {**body, "confirm": 1})[0])
        self.assertEqual(409, self.admin_post(path, {**body, "client_ids": [source, "missing"]})[0])
        self.assertEqual((200, {"removed": 1}), self.admin_post(path, body))
        self.assertEqual(409, self.admin_post(path, body)[0])
        self.assertEqual(409, self.admin_post("/control/clients", {
            "label": "replacement", "client_id": source, "authorization": {},
        })[0])
        self.assertFalse(self.plane.import_client_key_hash(
            client_id="replacement", key_hash=hashlib.sha256(self.client_key.encode()).hexdigest(),
            label="replacement", created_at="2026-01-01T00:00:00Z"))
        self.assertEqual(401, self.exchange("GET", "/v1/status", with_session=False,
            headers={"Authorization": f"Bearer {self.client_key}"})[0])

    def test_cleanup_rolls_back_linked_source_until_observer_also_revoked(self) -> None:
        self.onboard()
        observer = self.plane.service_issue_client_key({
            "label": "observer", "role": "observer", "observe_route_client_id": self.client_id,
        })
        observer_id = cast(str, observer["client_id"])
        self.plane.service_revoke_client_key(self.client_id)
        path = "/control/clients/cleanup"
        both = {"client_ids": [self.client_id, observer_id], "confirm": True}
        self.assertEqual(409, self.admin_post(path, both)[0])
        self.assertEqual(409, self.admin_post(path, {"client_ids": [self.client_id], "confirm": True})[0])
        self.plane.service_revoke_client_key(observer_id)
        self.assertEqual((200, {"removed": 2}), self.admin_post(path, both))
        self.assertFalse(self.plane.store.list_client_keys())

    def _restart_with_data(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=10)
        self.plane.store.close()
        self.plane: ControlPlane = self.make_plane(self.data_dir)
        self._start_server()

    def _prepare_scoped_source(self) -> tuple[ModelInventoryReport, ModelInventoryReport, WorkerStateReport, str]:
        self.onboard()
        source = SourceConfig("owned", "codex_subscription", "Synthetic", "worker-1", allowed_models=("model",))
        def inventory(models: tuple[DiscoveredModel, ...], auth: str = "authenticated") -> ModelInventoryReport:
            return ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
                source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
                observed_at=canonical(T_EVAL), auth_state=auth, runtime_name="codex", runtime_version="1",
                models=models,
            ),))
        present = inventory((DiscoveredModel("model", ("high",)),))
        missing = inventory(())
        worker = WorkerStateReport(schema_version=1, worker_id="worker-1", reported_at=canonical(T_EVAL), resources=())
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, sources=(source,)))  # pyright: ignore[reportPrivateUsage]
            _ = self.plane.apply_combined_worker_report(worker, (present,))
            entries = self.plane.current_application().registry.registry_snapshot().entries
            identity = next(entry.identity for entry in entries if entry.identity.resource_id == "owned:model:high")
            grants = dict(self.plane.configuration.client_authorizations)
            grants[self.client_id] = ClientAuthorization(allowed_resources=(identity,))
            self.plane._save_config(replace(self.plane.configuration, client_authorizations=grants))  # pyright: ignore[reportPrivateUsage]
        return present, missing, worker, identity.resource_id

    def test_scoped_source_survives_unrelated_model_policy_changes(self) -> None:
        present, _missing, worker, resource_id = self._prepare_scoped_source()
        grant = self.plane.configuration.client_authorizations[self.client_id]
        evidence = {
            "model": "other", "variant": "high", "runtime_version": "1.0.0", "input_tokens": 4096,
            "evidence_ref": "local:test-attestation", "verified_at": "2026-09-01T00:00:00.000Z",
            "valid_until": "2026-10-01T00:00:00.000Z",
        }
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane.service_set_source_model_policy("owned", {"allowed_models": ["model", "other"]})
            self.plane.service_set_source_model_policy("owned", {
                "allowed_models": ["model", "other"], "context_evidence": [evidence],
            })
        self.assertEqual(grant, self.plane._current_execution_authority(self.client_id)[2])  # pyright: ignore[reportPrivateUsage]
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual(grant, self.plane._current_execution_authority(self.client_id)[2])  # pyright: ignore[reportPrivateUsage]

    def test_scoped_source_model_removal_and_readdition_stays_denied(self) -> None:
        present, _missing, worker, resource_id = self._prepare_scoped_source()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane.service_set_source_model_policy("owned", {"allowed_models": []})
            self.plane.service_set_source_model_policy("owned", {"allowed_models": ["model"]})
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]

    def test_scoped_source_rebinding_stays_denied_after_restart(self) -> None:
        present, _missing, worker, _resource_id = self._prepare_scoped_source()
        source = self.plane.configuration.source_by_id("owned")
        assert source is not None
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(  # pyright: ignore[reportPrivateUsage]
                self.plane.configuration, sources=(replace(source, quota_pool_id="different-pool"),),
            ))
            self.plane._save_config(replace(self.plane.configuration, sources=(source,)))  # pyright: ignore[reportPrivateUsage]
        self.assertEqual((), self.plane.configuration.client_authorizations[self.client_id].allowed_resources)
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]

    def test_scoped_source_retirement_remains_denied_after_reappearance_and_restart(self) -> None:
        present, missing, worker, resource_id = self._prepare_scoped_source()
        preview = self.plane.client_routes_view()[0]
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            for _ in range(2):
                _ = self.plane.apply_combined_worker_report(worker, (missing,))
                self.assertTrue(self.plane.configuration.client_authorizations[self.client_id].allowed_resources)
            _ = self.plane.apply_combined_worker_report(worker, (missing,))
            self.assertFalse(self.plane.current_application().registry.is_registered(resource_id))
            self.assertEqual((), self.plane.configuration.client_authorizations[self.client_id].allowed_resources)
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]
        after = self.plane.client_routes_view()[0]
        self.assertEqual(preview["identity"], after["identity"])
        self.assertNotEqual(preview["route_revision"], after["route_revision"])
        with self.assertRaisesRegex(ControlHTTPError, "selected route changed"):
            _ = self.plane.service_issue_client_key({
                "label": "stale source", "route_resource_id": resource_id,
                "expected_resource": preview["identity"], "route_revision": preview["route_revision"],
            })
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]

    def test_scoped_missing_model_counts_survive_repeated_restarts_and_deny_reappearance(self) -> None:
        present, missing, worker, resource_id = self._prepare_scoped_source()
        legacy_grants = dict(self.plane.configuration.client_authorizations)
        legacy_grants["legacy-client"] = ClientAuthorization()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, client_authorizations=legacy_grants))  # pyright: ignore[reportPrivateUsage]
        self._restart_with_data()
        for expected in (1, 2):
            with patch.object(self.plane, "_worker_id_exists", return_value=True):
                _ = self.plane.apply_combined_worker_report(worker, (missing,))
            self.assertEqual(expected, self.plane.configuration.scoped_source_misses[resource_id])
            self.assertTrue(self.plane.configuration.client_authorizations[self.client_id].allowed_resources)
            self._restart_with_data()
            self.assertEqual(expected, self.plane.configuration.scoped_source_misses[resource_id])
        before_retirement = self.plane.store.current_observer_resource_epoch()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (missing,))
            self.assertGreater(self.plane.store.current_observer_resource_epoch(), before_retirement)
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertEqual((), self.plane.configuration.client_authorizations[self.client_id].allowed_resources)
        self.assertEqual(ClientAuthorization(), self.plane.configuration.client_authorizations["legacy-client"])
        self.assertNotIn(resource_id, self.plane.configuration.scoped_source_misses)
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]

    def test_scoped_removed_effort_after_restart_stays_denied(self) -> None:
        present, _missing, worker, resource_id = self._prepare_scoped_source()
        self._restart_with_data()
        changed = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at=canonical(T_EVAL), auth_state="authenticated", runtime_name="codex", runtime_version="1",
            models=(DiscoveredModel("model", ("low",)),),
        ),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (changed,))
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual((), self.plane.configuration.client_authorizations[self.client_id].allowed_resources)
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertEqual((), self.plane._current_execution_authority(self.client_id)[2].allowed_resources)  # pyright: ignore[reportPrivateUsage]

    def test_new_scoped_grant_inherits_existing_authenticated_misses(self) -> None:
        _present, missing, worker, resource_id = self._prepare_scoped_source()
        grant = self.plane.configuration.client_authorizations[self.client_id]
        grants = dict(self.plane.configuration.client_authorizations)
        del grants[self.client_id]
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            self.plane._save_config(replace(self.plane.configuration, client_authorizations=grants))  # pyright: ignore[reportPrivateUsage]
            for _ in range(2):
                _ = self.plane.apply_combined_worker_report(worker, (missing,))
            self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
            grants = dict(self.plane.configuration.client_authorizations)
            grants[self.client_id] = grant
            self.plane._save_config(replace(self.plane.configuration, client_authorizations=grants))  # pyright: ignore[reportPrivateUsage]
        self.assertEqual(2, self.plane.configuration.scoped_source_misses[resource_id])
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (missing,))
        self.assertEqual((), self.plane.configuration.client_authorizations[self.client_id].allowed_resources)

    def test_scoped_miss_count_ignores_unverified_and_resets_on_presence(self) -> None:
        present, missing, worker, resource_id = self._prepare_scoped_source()
        unavailable = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at=canonical(T_EVAL), auth_state="unverified", runtime_name="codex", runtime_version="1", models=(),
        ),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (missing,))
            _ = self.plane.service_add_provider(_provider_document(provider_id="unrelated"))
            for _ in range(3):
                _ = self.plane.apply_combined_worker_report(worker, (unavailable,))
        self.assertEqual(1, self.plane.configuration.scoped_source_misses[resource_id])
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertNotIn(resource_id, self.plane.configuration.scoped_source_misses)
        self.assertTrue(self.plane.configuration.client_authorizations[self.client_id].allowed_resources)

    def test_scoped_miss_metadata_is_bounded_by_existing_grants(self) -> None:
        _present, _missing, _worker, resource_id = self._prepare_scoped_source()
        for invalid in ({resource_id: 0}, {resource_id: 3}, {"unknown:model:high": 1}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                _ = replace(self.plane.configuration, scoped_source_misses=invalid)

    def test_scoped_missing_count_publication_failure_rolls_back(self) -> None:
        _present, missing, worker, resource_id = self._prepare_scoped_source()
        persisted = self.plane.store.load_configuration_document()
        connection = self.plane.store._connection  # pyright: ignore[reportPrivateUsage]

        def deny_event_insert(action: int, name: str | None, _a: str | None, _b: str | None, _c: str | None) -> int:
            return sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_INSERT and name == "producer_events" else sqlite3.SQLITE_OK

        connection.set_authorizer(deny_event_insert)
        try:
            with patch.object(self.plane, "_worker_id_exists", return_value=True):
                with self.assertRaises(ServerStoreError):
                    _ = self.plane.apply_combined_worker_report(worker, (missing,))
        finally:
            connection.set_authorizer(None)
        self.assertEqual(persisted, self.plane.store.load_configuration_document())
        self.assertNotIn(resource_id, self.plane.configuration.scoped_source_misses)
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))

    def test_scoped_source_survives_temporary_unavailability_and_restart_rederivation(self) -> None:
        present, _missing, worker, resource_id = self._prepare_scoped_source()
        before = self.plane.configuration.client_authorizations[self.client_id]
        unavailable = ModelInventoryReport(worker_id="worker-1", sources=(SourceInventory(
            source_id="owned", adapter_id="codex:owned", kind="codex_subscription",
            observed_at=canonical(T_EVAL), auth_state="unverified", runtime_name="codex", runtime_version="1", models=(),
        ),))
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            for _ in range(3):
                _ = self.plane.apply_combined_worker_report(worker, (unavailable,))
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertEqual(before, self.plane.configuration.client_authorizations[self.client_id])
        self._restart_with_data()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            _ = self.plane.apply_combined_worker_report(worker, (present,))
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))
        self.assertEqual(before, self.plane._current_execution_authority(self.client_id)[2])  # pyright: ignore[reportPrivateUsage]

    def test_failed_retirement_publication_rolls_back_scoped_grant(self) -> None:
        _present, missing, worker, resource_id = self._prepare_scoped_source()
        with patch.object(self.plane, "_worker_id_exists", return_value=True):
            for _ in range(2):
                _ = self.plane.apply_combined_worker_report(worker, (missing,))
            before = self.plane.configuration.client_authorizations[self.client_id]
            persisted = self.plane.store.load_configuration_document()
            invalidate = self.plane.store._invalidate_observer_routes_in_transaction  # pyright: ignore[reportPrivateUsage]

            def invalidate_then_fail(resources: set[str]) -> None:
                invalidate(resources)
                raise sqlite3.OperationalError("synthetic failure after configuration update")

            with patch.object(self.plane.store, "_invalidate_observer_routes_in_transaction", side_effect=invalidate_then_fail):
                with self.assertRaises(ServerStoreError):
                    _ = self.plane.apply_combined_worker_report(worker, (missing,))
        self.assertEqual(before, self.plane.configuration.client_authorizations[self.client_id])
        self.assertEqual(persisted, self.plane.store.load_configuration_document())
        self.assertTrue(self.plane.current_application().registry.is_registered(resource_id))

    def test_scoped_issuance_serializes_configuration_mutation(self) -> None:
        self.onboard()
        provider = ScriptedProviderServer()
        provider.start()
        self.addCleanup(provider.stop)
        _ = self.plane.service_add_provider(_provider_document(base_url=provider.origin, secret=FAKE_PROVIDER_SECRET))
        for resource_id, entitlement in (("zai-plan-1", "subscription_included"), ("zai-plan-2", "payg_metered")):
            document = _resource_document()
            registration = cast("dict[str, object]", document["registration"])
            identity = cast("dict[str, object]", registration["identity"])
            identity.update({"resource_id": resource_id, "model": "glm-5.3", "entitlement": entitlement})
            registration["capabilities"] = {"context_limit_tokens": 272_000}
            _ = self.plane.service_add_resource(document)
        preview = next(route for route in self.plane.client_routes_view()
                       if cast("dict[str, object]", route["identity"])["resource_id"] == "zai-plan-1")
        entered, release, provider_started, provider_done = (threading.Event() for _ in range(4))
        issued_ids: list[str] = []
        errors: list[BaseException] = []
        original_save = self.plane._save_config  # pyright: ignore[reportPrivateUsage]

        def delayed_save(config: ServerConfiguration) -> None:
            if threading.current_thread().name == "scoped-issuer":
                entered.set()
                if not release.wait(5):
                    raise TimeoutError("synthetic issuance barrier timed out")
            original_save(config)

        def issue() -> None:
            try:
                result = self.plane.service_issue_client_key({
                    "label": "concurrent scope", "route_resource_id": "zai-plan-1",
                    "expected_resource": preview["identity"], "route_revision": preview["route_revision"],
                })
                issued_ids.append(cast(str, result["client_id"]))
            except BaseException as exc:
                errors.append(exc)

        def add_provider() -> None:
            provider_started.set()
            try:
                _ = self.plane.service_add_provider(_provider_document(provider_id="other"))
            except BaseException as exc:
                errors.append(exc)
            finally:
                provider_done.set()

        with patch.object(self.plane, "_save_config", side_effect=delayed_save):
            issuer = threading.Thread(target=issue, name="scoped-issuer")
            provider_thread = threading.Thread(target=add_provider, name="provider-mutator")
            issuer.start()
            try:
                self.assertTrue(entered.wait(5))
                provider_thread.start()
                self.assertTrue(provider_started.wait(5))
                self.assertFalse(provider_done.wait(0.1), "configuration mutation bypassed the state lock")
            finally:
                release.set()
                issuer.join(5)
                if provider_thread.ident is not None:
                    provider_thread.join(5)
        self.assertFalse(issuer.is_alive())
        self.assertFalse(provider_thread.is_alive())
        self.assertEqual([], errors)
        self.assertEqual(1, len(issued_ids))
        client_id = issued_ids[0]
        grant = self.plane.configuration.client_authorizations[client_id]
        self.assertEqual("zai-plan-1", grant.allowed_resources[0].resource_id if grant.allowed_resources else None)
        document = self.plane.store.load_configuration_document()
        self.assertIsNotNone(document)
        self.assertEqual(grant, ServerConfiguration.from_document(document).client_authorizations[client_id])
        self.assertEqual(grant, self.plane._current_execution_authority(client_id)[2])  # pyright: ignore[reportPrivateUsage]
        self._restart_with_data()
        self.assertEqual(grant, self.plane._current_execution_authority(client_id)[2])  # pyright: ignore[reportPrivateUsage]
        request = parse_chat_request({
            "model": "sr-pin:zai-plan-2/zai/glm-5.3/unconfigured",
            "messages": [{"role": "user", "content": "synthetic alternate target"}],
        })
        with self.assertRaises(GatewayError) as caught:
            _ = self.plane.current_application().execute(client_id=client_id, request=request)
        self.assertEqual("unauthorized_target", caught.exception.code)
        self.assertEqual(0, provider.request_count)

    def test_identical_resource_recreation_invalidates_old_preview(self) -> None:
        self.onboard()
        _ = self.plane.service_add_provider(_provider_document(secret=FAKE_PROVIDER_SECRET))
        resource = _resource_document()
        _ = self.plane.service_add_resource(resource)
        before = self.plane.client_routes_view()[0]
        self.plane.service_remove_resource("zai-plan-1")
        _ = self.plane.service_add_resource(resource)
        self._restart_with_data()
        after = self.plane.client_routes_view()[0]
        self.assertEqual(before["identity"], after["identity"])
        self.assertNotEqual(before["route_revision"], after["route_revision"])
        count = len(self.plane.store.list_client_keys())
        status, _ = self.admin_post("/control/clients", {
            "label": "stale", "route_resource_id": "zai-plan-1",
            "expected_resource": before["identity"], "route_revision": before["route_revision"],
        })
        self.assertEqual(400, status)
        self.assertEqual(count, len(self.plane.store.list_client_keys()))

    def test_scoped_grants_do_not_survive_endpoint_replacement(self) -> None:
        self.onboard()
        _ = self.plane.service_add_provider(_provider_document(secret=FAKE_PROVIDER_SECRET))
        _ = self.plane.service_add_resource(_resource_document())
        preview = self.plane.client_routes_view()[0]
        issued = self.plane.service_issue_client_key({
            "label": "scoped", "route_resource_id": "zai-plan-1",
            "expected_resource": preview["identity"], "route_revision": preview["route_revision"],
        })
        client_id = cast(str, issued["client_id"])
        self.plane.service_remove_provider("zai-http")
        self.assertEqual((), self.plane.configuration.client_authorizations[client_id].allowed_resources)
        _ = self.plane.service_add_provider(_provider_document(secret=FAKE_PROVIDER_SECRET))
        self.assertEqual((), self.plane.configuration.client_authorizations[client_id].allowed_resources)
        before = len(self.plane.store.list_client_keys())
        status, _ = self.admin_post("/control/clients", {
            "label": "stale", "route_resource_id": "zai-plan-1",
            "expected_resource": preview["identity"], "route_revision": preview["route_revision"],
        })
        self.assertEqual(400, status)
        self.assertEqual(before, len(self.plane.store.list_client_keys()))

    def test_scoped_key_rejects_resource_without_execution_adapter(self) -> None:
        self.onboard()
        resource = _resource_document()
        _ = resource.pop("endpoint_id")
        self.assertEqual(200, self.admin_post("/control/resources", resource)[0])
        status, preview = self.admin_get("/control/client-routes")
        self.assertEqual(200, status)
        routes = cast("list[dict[str, object]]", cast("dict[str, object]", preview)["routes"])
        self.assertFalse(routes[0]["adapter_configured"])
        before = len(self.plane.store.list_client_keys())
        status, _ = self.admin_post("/control/clients", {
            "label": "unavailable", "route_resource_id": "zai-plan-1",
            "expected_resource": routes[0]["identity"], "route_revision": routes[0]["route_revision"],
        })
        self.assertEqual(400, status)
        self.assertEqual(before, len(self.plane.store.list_client_keys()))

    def test_scoped_key_derives_grant_and_rejects_ambiguous_requests(self) -> None:
        self.onboard()
        self.assertEqual(200, self.admin_post("/control/providers", _provider_document(secret=FAKE_PROVIDER_SECRET))[0])
        self.assertEqual(200, self.admin_post("/control/resources", _resource_document())[0])
        expected = self.plane.current_application().registry.registry_snapshot().entries[0].identity
        status, preview = self.admin_get("/control/client-routes")
        self.assertEqual(200, status)
        routes = cast("list[dict[str, object]]", cast("dict[str, object]", preview)["routes"])
        self.assertEqual(expected.to_dict(), routes[0]["identity"])
        revision = routes[0]["route_revision"]
        before = len(self.plane.store.list_client_keys())
        invalid: tuple[dict[str, object], ...] = (
            {"label": "missing", "route_resource_id": "missing"},
            {"label": "observer", "role": "observer", "route_resource_id": "zai-plan-1"},
            {"label": "ambiguous", "route_resource_id": "zai-plan-1", "authorization": {}},
            {"label": "stale", "route_resource_id": "zai-plan-1", "expected_resource": {
                **expected.to_dict(), "entitlement": "payg_metered"}, "route_revision": revision},
            {"label": "missing expected", "route_resource_id": "zai-plan-1"},
            {"label": "orphan expected", "expected_resource": expected.to_dict()},
            {"label": "null route", "route_resource_id": None},
            {"label": "orphan revision", "route_revision": revision},
            {"label": "stale binding", "route_resource_id": "zai-plan-1",
             "expected_resource": expected.to_dict(), "route_revision": "stale"},
        )
        for document in invalid:
            with self.subTest(document=document):
                self.assertEqual(400, self.admin_post("/control/clients", document)[0])
        self.assertEqual(before, len(self.plane.store.list_client_keys()))
        application = self.plane.current_application()
        application.admin_constraints = AdministratorConstraints(blocked_resource_ids=("zai-plan-1",))
        status, preview = self.admin_get("/control/client-routes")
        self.assertEqual(200, status)
        blocked = cast("list[dict[str, object]]", cast("dict[str, object]", preview)["routes"])
        self.assertEqual(["resource_blocked"], blocked[0]["administrator_refusals"])
        status, _ = self.admin_post("/control/clients", {
            "label": "blocked", "route_resource_id": "zai-plan-1",
            "expected_resource": expected.to_dict(), "route_revision": revision,
        })
        self.assertEqual(400, status)
        self.assertEqual(before, len(self.plane.store.list_client_keys()))
        application.admin_constraints = AdministratorConstraints()
        status, session = self.admin_get("/control/session")
        self.assertEqual(200, status)
        status, issued, _ = self.exchange("POST", "/control/clients", {
            "label": "scoped", "route_resource_id": "zai-plan-1", "expected_resource": expected.to_dict(),
            "route_revision": revision,
        }, headers={"X-Scarcity-CSRF": cast("dict[str, str]", session)["csrf_token"]})
        self.assertEqual(200, status)
        client_id = cast(str, cast("dict[str, object]", issued)["client_id"])
        grant = self.plane.configuration.client_authorizations[client_id]
        self.assertEqual((expected,), grant.allowed_resources)
        self.assertEqual(grant, ClientAuthorization.from_dict(grant.to_dict()))
        persisted = self.plane.store.load_configuration_document()
        self.assertIsNotNone(persisted)
        self.assertEqual(grant, ServerConfiguration.from_document(persisted).client_authorizations[client_id])
        self.assertEqual(200, self.admin_post("/control/providers", _provider_document(
            provider_id="other", adapter_id="zai-coding-plan",
        ))[0])
        self.assertEqual(grant, self.plane.configuration.client_authorizations[client_id])
        status, _, _ = self.exchange("DELETE", "/control/resources/zai-plan-1",
                                     headers=_csrf_headers(self.plane, self.cookie))
        self.assertEqual(200, status)
        self.assertEqual((), self.plane.configuration.client_authorizations[client_id].allowed_resources)
        self.assertEqual(200, self.admin_post("/control/resources", _resource_document())[0])
        self.assertEqual((), self.plane.configuration.client_authorizations[client_id].allowed_resources)

    def test_strict_non_paid_grant_requires_explicit_boolean_and_keeps_old_keys_unchanged(self) -> None:
        self.onboard()
        before = self.plane.configuration.client_authorizations
        for value in ("true", 1, None):
            with self.subTest(value=value):
                status, payload = self.admin_post("/control/clients", {
                    "label": "strict", "authorization": {"strict_no_payg": value},
                })
                self.assertEqual(status, 400, payload)
                self.assertIn("strict_no_payg must be a boolean", str(payload))
        status, issued = self.admin_post("/control/clients", {
            "label": "strict", "authorization": {"strict_no_payg": True},
        })
        self.assertEqual(status, 200)
        client_id = cast(str, cast(dict[str, object], issued)["client_id"])
        self.assertTrue(self.plane.configuration.client_authorizations[client_id].strict_no_payg)
        self.assertEqual({key: self.plane.configuration.client_authorizations[key] for key in before}, before)

    def test_invalid_inference_only_grant_is_actionable_and_creates_no_key(self) -> None:
        self.onboard()
        before = len(self.plane.store.list_client_keys())
        for value in ("true", 1, None):
            with self.subTest(value=value):
                status, payload = self.admin_post("/control/clients", {
                    "label": "inference only", "authorization": {"inference_only": value},
                })
                self.assertEqual(status, 400, payload)
                self.assertIn("inference_only must be a boolean", str(payload))
        self.assertEqual(len(self.plane.store.list_client_keys()), before)

    def test_issued_key_is_hashed_in_the_store_and_shown_once(self) -> None:
        self.onboard(login=False)
        status, payload = self.admin_post("/control/clients", {"label": "openai sdk"})
        self.assertEqual(200, status)
        issued = cast("dict[str, object]", payload)
        api_key = cast(str, issued["api_key"])
        self.assertTrue(api_key.startswith("sk-sr-"))
        raw_store = self.plane.store.path.read_bytes()
        # The plaintext key never touches the disk; the hash does.
        self.assertNotIn(api_key.encode("utf-8"), raw_store)
        digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest().encode("utf-8")
        self.assertIn(digest, raw_store)

    def test_duplicate_client_id_conflicts(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/clients", {"label": "dup", "client_id": "client-b"}
        )
        self.assertEqual(200, status)
        status, _payload = self.admin_post(
            "/control/clients", {"label": "dup", "client_id": "client-b"}
        )
        self.assertEqual(409, status)

    def test_revocation_is_listed_and_effective(self) -> None:
        self.onboard()
        status, _payload, _headers = self.exchange(
            "DELETE",
            f"/control/clients/{self.client_id}",
            headers=_csrf_headers(self.plane, self.cookie),
        )
        self.assertEqual(200, status)
        status, payload = self.admin_get("/control/clients")
        clients = cast("list[object]", cast("dict[str, object]", payload)["clients"])
        entry = cast("dict[str, object]", clients[0])
        self.assertIsNotNone(entry["revoked_at"])
        with self.assertRaises(RemoteBridgeError):
            _ = RemoteScarcityClient(
                RemoteServerConfig(
                    base_url=f"http://127.0.0.1:{self.port}",
                    api_key=self.client_key,
                )
            ).status()


class WorkerPairingTests(ServerHarness):
    """Pairing admin over the ONE pairing system: M09 issues, M05 redeems.

    The control API ISSUES the pairing code; REDEMPTION happens inside
    the M05 worker protocol's TLS handshake — there is no HTTP redeem
    endpoint. These tests drive the same in-process endpoint the
    composed server uses through an injected in-memory transport.
    """

    def _pair_worker_over_protocol(self, code: str) -> tuple[str, str]:
        import threading

        from scarcity_router.worker_protocol import PairResultMessage
        from tests.worker_fixtures import MemoryTransport, ScriptedWorker

        server_side, worker_side = MemoryTransport.pair()
        endpoint = self.plane.worker_endpoint
        session = endpoint.attach_transport(server_side)
        endpoint.register_attached(session)
        thread = threading.Thread(target=session.run, daemon=True)
        thread.start()
        worker = ScriptedWorker(worker_side)
        result = worker.send_pair(code)
        assert isinstance(result, PairResultMessage), result
        identity_worker_id = result.worker_id
        credential = result.credential
        worker.transport.close()
        _ = thread.join(timeout=5)
        return identity_worker_id, credential

    def test_issue_then_protocol_pair_hello_and_revoke(self) -> None:
        self.onboard()
        status, payload = self.admin_post(
            "/control/workers/pairing-codes", {"label": "lab rig"}
        )
        self.assertEqual(200, status)
        pairing = cast("dict[str, object]", payload)
        code = cast(str, pairing["pairing_code"])
        # No worker id exists yet: identity is created at protocol pairing.
        self.assertNotIn("worker_id", pairing)
        # The code never reaches any disk in plaintext.
        from scarcity_router.worker_identity_store import default_worker_store_path

        raw_store = self.plane.store.path.read_bytes() + Path(
            default_worker_store_path(self.data_dir)
        ).read_bytes()
        self.assertNotIn(code.encode("utf-8"), raw_store)

        worker_id, credential = self._pair_worker_over_protocol(code)
        self.assertTrue(worker_id.startswith("w-"))
        # The M05 store now holds the identity; the workers view shows it.
        status, payload = self.admin_get("/control/workers")
        self.assertEqual(200, status)
        workers = cast("list[object]", cast("dict[str, object]", payload)["workers"])
        self.assertEqual(
            (worker_id,),
            tuple(
                cast("dict[str, object]", entry)["worker_id"]
                for entry in workers
            ),
        )

        # Revocation takes effect on the NEXT connection.
        status, _payload, _headers = self.exchange(
            "DELETE",
            f"/control/workers/{worker_id}",
            headers=_csrf_headers(self.plane, self.cookie),
        )
        self.assertEqual(200, status)
        import threading

        from scarcity_router.worker_protocol import ErrorMessage
        from tests.worker_fixtures import MemoryTransport, ScriptedWorker

        server_side, worker_side = MemoryTransport.pair()
        endpoint = self.plane.worker_endpoint
        session = endpoint.attach_transport(server_side)
        endpoint.register_attached(session)
        thread = threading.Thread(target=session.run, daemon=True)
        thread.start()
        rejected = ScriptedWorker(worker_side)
        answer = rejected.send_hello(worker_id, credential)
        assert isinstance(answer, ErrorMessage), answer
        self.assertEqual("credential_revoked", answer.code)
        rejected.transport.close()
        _ = thread.join(timeout=5)

    def test_http_redeem_endpoint_is_retired(self) -> None:
        self.onboard()
        status, payload, _headers = self.exchange(
            "POST",
            "/control/worker-pairing/redeem",
            {"code": "0000-0000"},
            headers=_csrf_headers(self.plane, self.cookie),
        )
        self.assertEqual(404, status)
        error = cast("dict[str, object]", payload)["error"]
        self.assertIn("unknown control endpoint", str(error))

    def test_rotate_returns_a_new_credential_once(self) -> None:
        self.onboard()
        status, payload = self.admin_post(
            "/control/workers/pairing-codes", {"label": "rot"}
        )
        self.assertEqual(200, status)
        code = cast("dict[str, object]", payload)["pairing_code"]
        worker_id, credential = self._pair_worker_over_protocol(cast(str, code))
        status, payload = self.admin_post(f"/control/workers/{worker_id}/rotate", {})
        self.assertEqual(200, status)
        rotated = cast("dict[str, object]", payload)
        new_credential = cast(str, rotated["worker_credential"])
        self.assertNotEqual(credential, new_credential)
        status, _payload = self.admin_post("/control/workers/no-such/rotate", {})
        self.assertEqual(404, status)

    def test_pairing_label_validation_is_a_client_error(self) -> None:
        self.onboard()
        # A label beyond the store's bounded length is a 400 with a safe
        # structural message, never a bare 500 (the store's ValueError).
        status, payload = self.admin_post(
            "/control/workers/pairing-codes", {"label": "x" * 500}
        )
        self.assertEqual(400, status)
        error = cast("dict[str, object]", payload)["error"]
        self.assertEqual("invalid_request", cast("dict[str, object]", error)["code"])

    def test_malformed_worker_id_is_not_found_never_a_500(self) -> None:
        self.onboard()
        # "Bad.Id" is a URL-safe path segment that FAILS the safe-id
        # grammar (uppercase): it must answer 404, never a bare 500 from
        # the store's ValueError.
        for method, path in (
            ("POST", "/control/workers/Bad.Id/rotate"),
            ("DELETE", "/control/workers/Bad.Id"),
        ):
            with self.subTest(path=path):
                status, _payload, _headers = self.exchange(
                    method,
                    path,
                    {} if method == "POST" else None,
                    headers=_csrf_headers(self.plane, self.cookie),
                )
                self.assertEqual(404, status, path)


def _provider_document(**overrides: object) -> dict[str, object]:
    document: dict[str, object] = {
        "provider_id": "zai-http",
        "adapter_id": "zai-coding-plan",
        "base_url": "https://api.z.ai",
    }
    document.update(overrides)
    return document


def _resource_document(**overrides: object) -> dict[str, object]:
    document: dict[str, object] = {
        "registration": {
            "identity": {
                "resource_id": "zai-plan-1",
                "channel": "server_direct_http",
                "provider": "zai",
                "model": "glm-5",
                "entitlement": "subscription_included",
            },
            "freshness_ttl_seconds": 3600,
        },
        "endpoint_id": "zai-http",
    }
    document.update(overrides)
    return document


class ProviderAndResourceTests(ServerHarness):
    def test_provider_add_with_secret_then_list_without_it(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/providers",
            _provider_document(secret=FAKE_PROVIDER_SECRET),
        )
        self.assertEqual(200, status)
        status, payload = self.admin_get("/control/providers")
        self.assertEqual(200, status)
        providers = cast("list[object]", cast("dict[str, object]", payload)["providers"])
        self.assertEqual(1, len(providers))
        document = cast("dict[str, object]", providers[0])
        self.assertTrue(document["credential_configured"])
        self.assertNotIn(FAKE_PROVIDER_SECRET, str(payload))

    def test_provider_router_loop_refused(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/providers",
            _provider_document(
                provider_id="self-loop", base_url="http://127.0.0.1:8787"
            ),
        )
        self.assertEqual(400, status)

    def test_plain_http_provider_off_loopback_refused(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/providers",
            _provider_document(
                provider_id="insecure", base_url="http://api.insecure.example"
            ),
        )
        self.assertEqual(400, status)

    def test_resource_crud_and_enable_disable(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/providers", _provider_document()
        )
        self.assertEqual(200, status)
        status, _payload = self.admin_post("/control/resources", _resource_document())
        self.assertEqual(200, status)
        snapshot = self.plane.current_application().registry.registry_snapshot()
        self.assertEqual(
            ("zai-plan-1",), tuple(entry.identity.resource_id for entry in snapshot.entries)
        )
        status, _payload = self.admin_post(
            "/control/resources/zai-plan-1/enabled", {"enabled": False}
        )
        self.assertEqual(200, status)
        snapshot = self.plane.current_application().registry.registry_snapshot()
        self.assertEqual((), tuple(snapshot.entries))
        status, payload = self.admin_get("/control/resources")
        resources = cast("list[object]", cast("dict[str, object]", payload)["resources"])
        entry = cast("dict[str, object]", resources[0])
        self.assertFalse(entry["enabled"])
        self.assertIsNotNone(entry["ladder"])
        status, _payload, _headers = self.exchange(
            "DELETE",
            "/control/resources/zai-plan-1",
            headers=_csrf_headers(self.plane, self.cookie),
        )
        self.assertEqual(200, status)
        status, payload = self.admin_get("/control/resources")
        self.assertEqual(
            [], cast("list[object]", cast("dict[str, object]", payload)["resources"])
        )

    def test_d058_capability_facts_survive_admin_mutations(self) -> None:
        """D-058 facts (output_limit_tokens, output_limit_control) survive
        every administrator mutation that copies the registration:
        disable -> re-enable, provider removal (endpoint detachment) and
        the persisted/exported configuration document."""
        self.onboard()
        status, _payload = self.admin_post(
            "/control/providers", _provider_document()
        )
        self.assertEqual(200, status)
        document = _resource_document()
        registration = cast("dict[str, object]", document["registration"])
        registration["capabilities"] = {
            "context_limit_tokens": 272_000,
            "output_limit_tokens": 32_000,
            "output_limit_control": False,
        }
        status, _payload = self.admin_post("/control/resources", document)
        self.assertEqual(200, status)

        def composed_facts() -> tuple[object, object, object]:
            snapshot = (
                self.plane.current_application().registry.registry_snapshot()
            )
            entry = next(
                entry
                for entry in snapshot.entries
                if entry.identity.resource_id == "zai-plan-1"
            )
            capabilities = entry.capabilities
            return (
                capabilities.context_limit_tokens,
                capabilities.output_limit_tokens,
                capabilities.output_limit_control,
            )

        self.assertEqual(composed_facts(), (272_000, 32_000, False))

        # disable -> re-enable (the _with_enabled copy path).
        status, _payload = self.admin_post(
            "/control/resources/zai-plan-1/enabled", {"enabled": False}
        )
        self.assertEqual(200, status)
        status, _payload = self.admin_post(
            "/control/resources/zai-plan-1/enabled", {"enabled": True}
        )
        self.assertEqual(200, status)
        self.assertEqual(composed_facts(), (272_000, 32_000, False))

        # The persisted/exported configuration document is equivalent for
        # those facts (byte-semantic values, not erasure-by-default).
        exported = self.plane.configuration.to_document()
        resources = cast("list[object]", exported["resources"])
        persisted = cast("dict[str, object]", resources[0])
        registration = cast("dict[str, object]", persisted["registration"])
        self.assertEqual(
            cast("dict[str, object]", registration["capabilities"]),
            {
                "context_limit_tokens": 272_000,
                "output_limit_tokens": 32_000,
                "output_limit_control": False,
            },
        )

        # Provider removal detaches the endpoint (the _with_endpoint copy
        # path) and keeps every capability fact.
        status, _payload, _headers = self.exchange(
            "DELETE",
            "/control/providers/zai-http",
            headers=_csrf_headers(self.plane, self.cookie),
        )
        self.assertEqual(200, status)
        exported = self.plane.configuration.to_document()
        resources = cast("list[object]", exported["resources"])
        persisted = cast("dict[str, object]", resources[0])
        self.assertIsNone(persisted.get("endpoint_id"))
        registration = cast("dict[str, object]", persisted["registration"])
        self.assertEqual(
            cast("dict[str, object]", registration["capabilities"]),
            {
                "context_limit_tokens": 272_000,
                "output_limit_tokens": 32_000,
                "output_limit_control": False,
            },
        )

    def test_resource_with_unknown_endpoint_is_rejected(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/resources", _resource_document(endpoint_id="missing-endpoint")
        )
        self.assertEqual(400, status)

    def test_resource_duplicate_conflicts(self) -> None:
        self.onboard()
        _status, _first = self.admin_post("/control/providers", _provider_document())
        status, _payload = self.admin_post("/control/resources", _resource_document())
        self.assertEqual(200, status)
        status, _payload = self.admin_post("/control/resources", _resource_document())
        self.assertEqual(409, status)


class AliasTests(ServerHarness):
    def test_legacy_alias_creation_is_refused_and_not_advertised(self) -> None:
        self.onboard()
        csrf = _csrf_headers(self.plane, self.cookie)
        status, _payload, _headers = self.exchange(
            "PUT",
            "/control/aliases/deep-coding",
            {"profile_id": "deep_coding"},
            headers=csrf,
        )
        self.assertEqual(400, status)
        status, _payload, _headers = self.exchange(
            "PUT",
            "/control/aliases/broken",
            {"profile_id": "no-such-profile"},
            headers=csrf,
        )
        self.assertEqual(400, status)
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            connection.request(
                "GET",
                "/v1/models",
                headers={"Authorization": f"Bearer {self.client_key}"},
            )
            response = connection.getresponse()
            listing = cast(object, json.loads(response.read()))
        finally:
            connection.close()
        document = cast("dict[str, object]", listing)
        entries = cast("list[dict[str, object]]", document["data"])
        self.assertNotIn("deep-coding", [entry["id"] for entry in entries])


class ConnectionAndGenerationTests(ServerHarness):
    """The quota-free connection test over a LOCAL, deterministic origin.

    The M04 readiness probe (D-050) really reaches the configured origin,
    so these tests bind it to an in-thread scripted provider — never to an
    external host (offline determinism).
    """

    provider: ScriptedProviderServer

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.provider = cast(ScriptedProviderServer, object())

    @override
    def setUp(self) -> None:
        super().setUp()
        self.provider = ScriptedProviderServer()
        self.provider.start()
        self.addCleanup(self.provider.stop)

    def _configure_resource(self, *, with_secret: bool) -> None:
        document = _provider_document(base_url=self.provider.origin)
        if with_secret:
            document["secret"] = FAKE_PROVIDER_SECRET
        status, _payload = self.admin_post("/control/providers", document)
        assert status == 200
        status, _payload = self.admin_post("/control/resources", _resource_document())
        assert status == 200

    def test_published_authority_withdrawal_after_admission_refuses_old_application(self) -> None:
        self.onboard()
        status, _payload = self.admin_post(
            "/control/providers", _provider_document(base_url=self.provider.origin, secret=FAKE_PROVIDER_SECRET),
        )
        self.assertEqual(status, 200)
        document = _resource_document()
        registration = cast("dict[str, object]", document["registration"])
        identity = cast("dict[str, object]", registration["identity"])
        identity["model"] = "glm-5.3"
        registration["capabilities"] = {"context_limit_tokens": 272_000}
        status, _payload = self.admin_post("/control/resources", document)
        self.assertEqual(status, 200)
        baseline = self.plane.configuration
        resource_id = "zai-plan-1"
        self.plane.apply_resource_observation(observation(
            baseline.resources[0].registration.identity, observed_at=canonical(T_EVAL),
        ))
        save_configuration = cast("Callable[[ServerConfiguration], None]", getattr(self.plane, "_save_config"))
        for action in ("disable", "remove", "block", "revoke-client"):
            with self.subTest(action=action):
                save_configuration(baseline)
                self.plane.apply_resource_observation(observation(
                    baseline.resources[0].registration.identity, observed_at=canonical(T_EVAL),
                ))
                admitted_application = self.plane.current_application()
                acquire = cast("Callable[[str], AbstractContextManager[object]]", getattr(admitted_application, "_acquire_reservation"))

                def withdraw_then_acquire(client_id: str) -> AbstractContextManager[object]:
                    if action == "disable":
                        self.plane.service_set_resource_enabled(resource_id, False)
                    elif action == "remove":
                        self.plane.service_remove_resource(resource_id)
                    elif action == "block":
                        save_configuration(replace(baseline, admin_constraints=AdministratorConstraints(
                            blocked_resource_ids=(resource_id,),
                        )))
                    else:
                        self.plane.service_revoke_client_key(client_id)
                    return acquire(client_id)

                request = parse_chat_request({
                    "model": "sr-pin:zai-plan-1/zai/glm-5.3/unconfigured",
                    "messages": [{"role": "user", "content": "original target only"}],
                })
                # Interpose only the scheduling boundary; real admission,
                # reservation, configuration rebuild and dispatch all run.
                with patch.object(admitted_application, "_acquire_reservation", side_effect=withdraw_then_acquire) as barrier:
                    with self.assertRaises(GatewayError) as caught:
                        _ = admitted_application.execute(client_id=self.client_id, request=request)
                self.assertEqual(barrier.call_count, 1, caught.exception.message)
                self.assertEqual(caught.exception.code, "unauthorized_target")
                self.assertEqual(caught.exception.http_status, 403)
                self.assertIsNot(self.plane.current_application(), admitted_application)
                self.assertEqual(self.provider.request_count, 0)

    def test_connection_test_fails_with_remediation_and_no_quota(self) -> None:
        self.onboard()
        self._configure_resource(with_secret=False)
        status, payload = self.admin_post(
            "/control/resources/zai-plan-1/connection-test", {}
        )
        self.assertEqual(200, status)
        document = cast("dict[str, object]", payload)
        self.assertEqual("failed", document["result"])
        self.assertIs(False, document["quota_consumed"])
        checks = cast("list[object]", document["checks"])
        remediations = [
            cast("dict[str, object]", check).get("remediation")
            for check in checks
            if isinstance(check, dict)
            and cast("dict[str, object]", check).get("passed") is not True
        ]
        self.assertTrue(any(remediations))

    def test_connection_test_passes_when_configured(self) -> None:
        self.onboard()
        self._configure_resource(with_secret=True)
        status, payload = self.admin_post(
            "/control/resources/zai-plan-1/connection-test", {}
        )
        self.assertEqual(200, status)
        self.assertEqual("passed", cast("dict[str, object]", payload)["result"])

    def test_generation_test_requires_confirmation_then_refuses_without_adapter(
        self,
    ) -> None:
        self.onboard()
        self._configure_resource(with_secret=True)
        status, _payload = self.admin_post(
            "/control/resources/zai-plan-1/generation-test", {}
        )
        self.assertEqual(400, status)
        status, _payload = self.admin_post(
            "/control/resources/zai-plan-1/generation-test", {"confirm": True}
        )
        self.assertEqual(409, status)


class GenerationTestWithTesterTests(ServerHarness):
    """The explicit generation-test path with an injected M04-style tester."""

    calls: list[str] = []

    @override
    def make_plane(
        self,
        data_dir: Path,
        *,
        collectors: object = None,
        generation_tester: object = None,
    ) -> ControlPlane:
        calls: list[str] = []

        def tester(resource: ResourceConfig) -> dict[str, object]:
            calls.append(resource.registration.identity.resource_id)
            return {"status": "completed", "resource_id": calls[-1]}

        self.calls = calls
        return super().make_plane(data_dir, generation_tester=tester)

    def test_confirmed_generation_test_runs_through_the_tester(self) -> None:
        self.onboard()
        status, _payload = self.admin_post("/control/providers", _provider_document())
        self.assertEqual(200, status)
        status, _payload = self.admin_post("/control/resources", _resource_document())
        self.assertEqual(200, status)
        status, payload = self.admin_post(
            "/control/resources/zai-plan-1/generation-test", {"confirm": True}
        )
        self.assertEqual(200, status)
        self.assertEqual(["zai-plan-1"], self.calls)
        self.assertEqual(
            "completed", cast("dict[str, object]", payload)["status"]
        )


class DiagnosticsRedactionAndExportTests(ServerHarness):
    def test_diagnostics_and_export_never_leak_secrets(self) -> None:
        self.onboard()
        _ = self.admin_post(
            "/control/providers",
            _provider_document(secret=FAKE_PROVIDER_SECRET),
        )
        for path in (
            "/control/diagnostics",
            "/control/export",
            "/control/state",
            "/control/providers",
            "/admin/diagnostics",
            "/admin/providers",
        ):
            status, payload, _headers = self.exchange("GET", path)
            self.assertEqual(200, status, path)
            self.assertNotIn(FAKE_PROVIDER_SECRET, str(payload), path)
            self.assertNotIn(self.client_key, str(payload), path)
        status, payload = self.admin_get("/control/export")
        document = cast("dict[str, object]", payload)
        self.assertIn("secret_policy", document)
        self.assertNotIn(FAKE_PROVIDER_SECRET, str(document))

    def test_diagnostics_reports_resource_ladder_states(self) -> None:
        self.onboard()
        _ = self.admin_post(
            "/control/providers", _provider_document(secret=FAKE_PROVIDER_SECRET)
        )
        _ = self.admin_post("/control/resources", _resource_document())
        status, payload = self.admin_get("/control/diagnostics")
        self.assertEqual(200, status)
        document = cast("dict[str, object]", payload)
        resources = cast("list[object]", document["resources"])
        ladder = cast("dict[str, object]", resources[0])
        self.assertTrue(ladder["detected"])
        self.assertTrue(ladder["authenticated"])
        # The server_direct_http adapter is composed from configuration
        # (provider preset + stored credential), so the ladder reflects
        # that the channel is runnable — then honestly stops at
        # "available": no observation exists yet.
        self.assertTrue(ladder["protocol_compatible"])
        self.assertFalse(ladder["available"])
        self.assertEqual("available", ladder["first_blocked_stage"])
        self.assertIsNotNone(ladder["remediation"])

    def test_export_matches_the_single_stored_configuration(self) -> None:
        """Exactly one source of truth: export == stored document."""
        self.onboard()
        _ = self.admin_post("/control/providers", _provider_document())
        _status, export = self.admin_get("/control/export")
        configuration = cast("dict[str, object]", export)["configuration"]
        self.assertEqual(
            configuration, self.plane.store.load_configuration_document()
        )


class PersistenceRestartTests(ServerHarness):
    def test_state_survives_a_full_reopen(self) -> None:
        self.onboard()
        _ = self.admin_post(
            "/control/providers",
            _provider_document(secret=FAKE_PROVIDER_SECRET),
        )
        # A persisted pre-migration alias remains in state, but is not used
        # as an invented replacement profile.
        self.plane._save_config(replace(self.plane.configuration, aliases={  # pyright: ignore[reportPrivateUsage]
            "deep-coding": ClientRoutingProfile("deep_coding")
        }))
        data_dir = self.data_dir
        store = self.plane.store
        self.server.shutdown()
        self.server.server_close()
        _ = self.thread.join(timeout=10)
        store.close()
        # "Restart": a fresh control plane over the same store.
        revived = self.make_plane(data_dir)
        try:
            self.assertTrue(revived.admin_configured())
            self.assertEqual(
                ("zai-http",),
                tuple(
                    provider.provider_id
                    for provider in revived.configuration.providers
                ),
            )
            self.assertEqual(("deep-coding",), tuple(revived.configuration.aliases))
            self.assertEqual(
                (self.client_id,), tuple(revived.store.active_client_key_hashes())
            )
            self.assertEqual(1, revived.state_document()["providers"])
        finally:
            revived.store.close()


if __name__ == "__main__":
    _ = unittest.main()
