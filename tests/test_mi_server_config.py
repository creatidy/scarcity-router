"""Offline validation of administrator-owned MI trust configuration."""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
import tempfile
import unittest
from collections.abc import Mapping
from dataclasses import asdict, replace
from decimal import Decimal
from pathlib import Path
from typing import Callable, cast, override
from unittest import mock

from scarcity_router.control_api import ControlPlane, GenerationTester
from scarcity_router.gateway_coordinator import RoutingAliasTable
from scarcity_router.gateway_contracts import GatewayError
from scarcity_router.gateway_openai import parse_chat_completion_request
from scarcity_router.mi_server_config import MIServer, load_mi_server_config, verify_route_publication
from scarcity_router.mi_consumer import canonical, ollama_context_reference
from scarcity_router.capacity import CapacityDiagnostic
from scarcity_router.resource_state import ExecutionCapabilities, RegistrySnapshot, ResourceHealth, ResourceIdentity, ResourceRegistryEntry, ResourceStateSnapshot
from scarcity_router.routing_core import ClientAuthorization, ClientRoutingProfile, PinnedTarget, RequestBinding, RouteDecision, RouteRequest, admit_pinned_target, route_request
from scarcity_router.selection_types import CapabilityMinima, HardConstraints, TaskProfileCatalog, TaskProfileDefinition, TaskRequirement
from scarcity_router.server_config import ServerConfiguration
from scarcity_router.selector import canonical_instant, neutral_selector_policy
from scarcity_router.server_store import ServerStore, ServerStoreError
from scarcity_router.status import StatusCollectors
from tests import test_mi_consumer as fixture
from tests.gateway_fixtures import ScriptedAdapter
from tests.server_fixtures import ServerHarness
from model_intelligence.contract import PublicEvidence
from model_intelligence.evidence import ModelClaim, NativeLimit
from model_intelligence.publication import CutReference

OLLAMA_CONFIGURATION = (("context", "8192"), ("max_output_tokens", None), ("stream", "false"))


def configuration(publication: Path, public: PublicEvidence | None = None,
                  reference: CutReference | None = None) -> dict[str, object]:
    public = fixture.public() if public is None else public
    reference = fixture.encoded(public)[1] if reference is None else reference
    claim = public.evidence.claims[0]
    assert isinstance(claim, ModelClaim) and isinstance(claim.payload, NativeLimit)
    model = claim.subject
    subject = asdict(model)
    subject["configuration"] = dict(model.configuration or ())
    identity = {"provider": model.provider_id, "model": model.provider_model_id,
                "variant": "unconfigured" if model.provider_id == "ollama" else fixture.ENTRY.identity.variant}
    scope = public.applicability
    return {
        "schema_version": 1,
        "publication": str(publication),
        "reference": asdict(reference),
        "scope": {
            "scope_id": scope.scope_id,
            "channel": scope.channel,
            "configuration": dict(scope.configuration or ()),
            "source_ids": sorted(scope.source_ids),
        },
        "bindings": [{
            "identity": identity, "subject": subject,
            "dimension": claim.payload.dimension, "meaning": claim.payload.meaning,
            "basis": claim.payload.basis,
        }],
        "max_bytes": fixture.BOUND,
    }


def ollama_public(interface: str = "/v1/chat/completions", *, channel: str = "server_direct_http") -> PublicEvidence:
    public = fixture.public()
    subject = replace(fixture.SUBJECT, model_id="ollama/synthetic-model", provider_id="ollama",
                      channel=channel, revision="synthetic-revision", interface_id=interface,
                      interface_provider_id="ollama", interface_version="0.33.1",
                      configuration=OLLAMA_CONFIGURATION)
    claim = public.evidence.claims[0]
    assert isinstance(claim, ModelClaim)
    return replace(public, applicability=replace(public.applicability, channel=subject.channel,
                                                 configuration=subject.configuration),
                   evidence=replace(public.evidence, claims=(replace(claim, subject=subject),)))


class MIServerConfigTests(unittest.TestCase):
    def test_partial_mi_gate_refusal_keeps_the_authorized_exact_pin(self) -> None:
        from scarcity_router.observer_contract import project_route_decision
        from scarcity_router.routing_core import public_route_document
        from tests.test_mi_admission import ActiveMIAdmissionTests

        request, admission = ActiveMIAdmissionTests().world(channel="server_direct_http")
        maximum, medium = (entry.identity for entry in request.catalog.entries[:2])
        pin = PinnedTarget("openai-sub", maximum)
        request = replace(request, candidate_identities=(maximum, medium),
                          request=RequestBinding(pinned_target=pin))
        self.assertIsNotNone(route_request(request).target)
        active = replace(request, mi_admission=admission)
        denied = route_request(active)
        self.assertIsNone(denied.target)
        self.assertNotIn(pin.resource_id, {item.resource_id for item in denied.target_exclusions})
        self.assertTrue(denied.mi_participated)
        self.assertEqual(((pin.resource_id, maximum),), denied.observer_mi_blocked_resources)
        projected = project_route_decision(public_route_document(denied, active),
            gate_exclusions=denied.observer_gate_exclusions,
            candidate_identities=denied.observer_candidate_identities,
            selector_refusals=denied.observer_selector_refusals,
            selector_resources=denied.observer_selector_resources,
            mi_blocked=denied.observer_mi_blocked,
            mi_blocked_resources=denied.observer_mi_blocked_resources)
        self.assertEqual(maximum.to_dict(), projected["model"])
        self.assertEqual({"code": "resource_blocked", "stage": "authorization"}, projected["reason"])

        restricted = replace(active, admin_constraints=replace(active.admin_constraints, blocked_resource_ids=(pin.resource_id,)))
        denied = route_request(restricted)
        projected = project_route_decision(public_route_document(denied, restricted), mi_blocked=denied.observer_mi_blocked)
        self.assertIsNone(projected["model"])
        self.assertFalse(denied.mi_participated)

    def test_selector_output_refusal_preserves_cap_or_floor(self) -> None:
        from scarcity_router.observer_contract import project_route_decision
        from scarcity_router.routing_core import public_route_document
        from tests.test_mi_admission import ActiveMIAdmissionTests

        request, admission = ActiveMIAdmissionTests().world(amount=32, meaning="output-allowance")
        registry = replace(request.registry_snapshot, entries=tuple(
            replace(entry, capabilities=replace(entry.capabilities, output_limit_tokens=256, output_limit_control=True))
            for entry in request.registry_snapshot.entries
        ))
        request = replace(request, registry_snapshot=registry)
        identity = request.catalog.entries[0].identity
        for field in ("maximum_output_tokens", "minimum_output_tokens"):
            with self.subTest(field=field):
                cap = 33 if field == "maximum_output_tokens" else None
                minimum = 33 if field == "minimum_output_tokens" else None
                route = replace(request, candidate_identities=(identity,), mi_admission=admission,
                    request=RequestBinding(maximum_output_tokens=cap),
                    task_requirement=TaskRequirement("L2", CapabilityMinima(), hard_constraints=HardConstraints(minimum_output_tokens=minimum)))
                refused = route_request(route)
                self.assertIsNone(refused.target)
                projected = project_route_decision(public_route_document(refused, route),
                                                  output_floor_from_cap=refused.observer_output_floor_from_cap)
                reason = cast(dict[str, str], projected["reason"])
                self.assertEqual(("hard_constraint", field, "33", "32"),
                                 tuple(reason[key] for key in ("stage", "constraint", "required_value", "actual_value")))

    def test_mi_on_a_nonmatching_variant_does_not_count_as_use(self) -> None:
        from tests.test_mi_admission import ActiveMIAdmissionTests

        request, admission = ActiveMIAdmissionTests().world(channel="server_direct_http")
        maximum, medium = (entry.identity for entry in request.catalog.entries[:2])
        self.assertNotEqual(maximum.variant, medium.variant)
        request = replace(request, candidate_identities=(maximum, medium),
            request=RequestBinding(), task_requirement=TaskRequirement("L2", CapabilityMinima(),
                hard_constraints=HardConstraints(required_variant=medium.variant)))
        result = route_request(replace(request, mi_admission=admission))
        self.assertIsNotNone(result.target)
        assert result.target is not None
        self.assertEqual(medium, result.target.model)
        self.assertFalse(result.mi_participated)
        assert result.mi_use is not None and result.mi_use.cut is not None and result.decision_id is not None
        with tempfile.TemporaryDirectory() as tmp:
            store = ServerStore.open(Path(tmp))
            try:
                cut = result.mi_use.cut
                server = MIServer(fixture.consumer(fixture.public()), cut.reference, store, hashlib.sha256(cut.data).hexdigest())
                self.assertEqual({"status": "unverifiable"}, verify_route_publication(store, result.decision_id, server.retain(result.mi_use)))
            finally:
                store.close()

    def test_exact_pin_effort_refusal_survives_qualified_sibling(self) -> None:
        from scarcity_router.observer_contract import project_route_decision
        from scarcity_router.routing_core import public_route_document
        from tests.test_mi_admission import ActiveMIAdmissionTests

        request, admission = ActiveMIAdmissionTests().world(amount=100_000, channel="server_direct_http")
        request = replace(request, compatibility_cells=())
        maximum, sibling = (entry.identity for entry in request.catalog.entries[:2])
        pin = PinnedTarget("openai-payg", maximum)
        request = replace(request, request=RequestBinding(pinned_target=pin))
        self.assertIsNotNone(route_request(request).target)
        active = replace(request, mi_admission=admission)
        decision = route_request(active)
        self.assertIsNone(decision.target)
        self.assertFalse(any(item.resource_id == pin.resource_id for item in decision.target_exclusions))
        self.assertIn((pin.resource_id, maximum, "binding", "reasoning_effort_unverified"),
                      decision.observer_identity_refusals)
        projection = project_route_decision(public_route_document(decision, active),
                                            identity_refusals=decision.observer_identity_refusals)
        self.assertEqual(maximum.to_dict(), projection["model"])
        self.assertEqual({"code": "reasoning_effort_unverified", "stage": "binding"}, projection["reason"])
        self.assertNotIn(sibling.variant, repr(projection))
        self.assertNotIn(pin.resource_id, repr(projection))

    def test_local_output_ceiling_preempts_mi_and_control_checks(self) -> None:
        from tests.test_mi_admission import ActiveMIAdmissionTests

        request, admission = ActiveMIAdmissionTests().world(amount=32, meaning="output-allowance")
        pin = PinnedTarget("openai-sub", request.catalog.entries[0].identity)
        registry = replace(request.registry_snapshot, entries=tuple(
            replace(entry, capabilities=replace(entry.capabilities, output_limit_tokens=16, output_limit_control=False))
            if entry.identity.resource_id == pin.resource_id else entry for entry in request.registry_snapshot.entries
        ))
        rejected = route_request(replace(request, registry_snapshot=registry, mi_admission=admission,
                                         request=RequestBinding(pinned_target=pin, maximum_output_tokens=24)))
        self.assertIsNone(rejected.target)
        self.assertFalse(rejected.mi_participated)
        self.assertIn((pin.resource_id, "output_limit_insufficient", "maximum_output_tokens", 24, 16),
                      rejected.observer_token_refusals)

    def test_exact_pin_output_gate_retains_the_original_mi_publication(self) -> None:
        from scarcity_router.routing_core import public_route_document
        from tests.test_mi_admission import ActiveMIAdmissionTests

        request, admission = ActiveMIAdmissionTests().world(amount=32, meaning="output-allowance")
        pin = PinnedTarget("openai-sub", request.catalog.entries[0].identity)
        request = replace(request, request=RequestBinding(pinned_target=pin),
            task_requirement=TaskRequirement("L2", CapabilityMinima(), hard_constraints=HardConstraints(minimum_output_tokens=33)))
        self.assertIsNotNone(route_request(request).target)
        decision = route_request(replace(request, mi_admission=admission))
        self.assertIsNone(decision.target)
        self.assertIn("output_limit_insufficient", next(item for item in decision.target_exclusions if item.resource_id == pin.resource_id).reason_codes)
        compatible_limit = replace(request, request=RequestBinding(pinned_target=pin, requires_streaming=True),
            task_requirement=TaskRequirement("L2", CapabilityMinima(), hard_constraints=HardConstraints(minimum_output_tokens=32)))
        incompatible = route_request(replace(compatible_limit, mi_admission=admission))
        self.assertIsNone(incompatible.target)
        exclusion = next(item for item in incompatible.target_exclusions if item.resource_id == pin.resource_id)
        self.assertEqual(("compatibility_unknown",), exclusion.reason_codes)
        assert incompatible.mi_use is not None and incompatible.decision_id is not None
        assert decision.mi_use is not None and decision.mi_use.cut is not None and decision.decision_id is not None
        cut = decision.mi_use.cut
        with tempfile.TemporaryDirectory() as tmp:
            store = ServerStore.open(Path(tmp))
            self.addCleanup(store.close)
            server = MIServer(fixture.consumer(fixture.public()), cut.reference, store, hashlib.sha256(cut.data).hexdigest())
            ref = server.retain(decision.mi_use)
            incompatible_ref = server.retain(incompatible.mi_use)
            replacement = fixture.public()
            publication = Path(tmp) / "replacement.json"
            data, replacement_ref = fixture.encoded(replacement)
            _ = publication.write_bytes(data)
            config = Path(tmp) / "trust.json"
            _ = config.write_text(json.dumps(configuration(publication, replacement, replacement_ref)))
            server.reload(config)
            self.assertNotEqual(cut.reference, server.reference)
            self.assertEqual({"status": "verified", "publication": asdict(cut.reference)},
                             verify_route_publication(store, decision.decision_id, ref))
            self.assertEqual({"status": "verified", "publication": asdict(cut.reference)},
                             verify_route_publication(store, incompatible.decision_id, incompatible_ref))
            route_document = public_route_document(decision, request)
            from scarcity_router.observer_contract import project_route_decision

            projected = project_route_decision(route_document, gate_exclusions=decision.observer_gate_exclusions,
                                               token_refusals=decision.observer_token_refusals)
            self.assertEqual({"code": "output_limit_insufficient", "stage": "compatibility",
                              "constraint": "minimum_output_tokens", "reason": "insufficient",
                              "required_value": "33", "actual_value": "32"}, projected["reason"])

    def test_no_effort_ollama_requires_a_direct_chat_binding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trust.json"
            publication = Path(tmp) / "publication.json"
            resource_id = "local"
            direct = ("ollama", "http://127.0.0.1:11434", "", "/v1/chat/completions")
            for channel, interface, execution_binding, matches in (
                ("server_direct_http", "/v1/chat/completions", direct, True),
                ("server_direct_http", "/api/generate", direct, False),
                # The same IDs survive changes to the worker's loopback destination.
                ("worker_bridged", "/v1/chat/completions", ("worker-1", "ollama"), False),
            ):
                with self.subTest(channel=channel, interface=interface):
                    attested = ResourceRegistryEntry(
                        ResourceIdentity(resource_id, channel, "ollama", "synthetic-model", "local_ungated"),
                        300, None, ExecutionCapabilities(
                            context_limit_tokens=8192, context_evidence_runtime_version="0.33.1",
                            context_evidence_verified_at=canonical_instant(fixture.T - fixture.DAY),
                            context_evidence_valid_until=canonical_instant(fixture.T + fixture.DAY),
                            context_evidence_ref=ollama_context_reference(
                                resource_id=resource_id, model="synthetic-model", revision="synthetic-revision",
                                physical_model_id=None, channel=channel, runtime_version="0.33.1",
                                configuration=OLLAMA_CONFIGURATION, execution_binding=execution_binding),
                        ), None, None, "never_observed", False,
                    )
                    public = ollama_public(interface, channel=channel)
                    data, reference = fixture.encoded(public)
                    _ = publication.write_bytes(data)
                    _ = path.write_text(json.dumps(configuration(publication, public, reference)))
                    config = load_mi_server_config(path)
                    config.consumer.load(config.publication, config.reference)
                    _, (binding,) = config.consumer.capture()
                    observed = binding.ollama_comparison_reference(
                        attested, fixture.T, execution_binding, None, False)
                    self.assertEqual(matches, observed == attested.capabilities.context_evidence_ref)

    def test_explicit_trust_configuration_and_publication_are_separate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            publication = directory / "publication.json"
            _ = publication.write_bytes(fixture.encoded(fixture.public())[0])
            path = directory / "trust.json"
            _ = path.write_text(json.dumps(configuration(publication)))
            config = load_mi_server_config(path)
            config.consumer.load(config.publication, config.reference)
            cut, _ = config.consumer.capture()
            assert cut is not None
            self.assertEqual(config.reference, cut.reference)

    def test_duplicate_and_unbounded_configuration_refused_without_reflection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trust.json"
            for data in ('{"secret":"not echoed","secret":"again"}', " " * (256 * 1024 + 1)):
                _ = path.write_text(data)
                with self.assertRaisesRegex(ValueError, "^mi_server_configuration_invalid$"):
                    _ = load_mi_server_config(path)

    def test_scope_identity_channel_and_effort_are_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trust.json"
            document = configuration(Path(tmp) / "publication.json")
            document["scope"] = {"scope_id": "owned-scope", "channel": None,
                                 "configuration": {}, "source_ids": []}
            _ = path.write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, "^mi_server_configuration_invalid$"):
                _ = load_mi_server_config(path)

    def test_each_binding_mismatch_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trust.json"
            baseline = configuration(Path(tmp) / "publication.json")
            for field, value in (("provider_model_id", "other-model"), ("provider_id", "other"),
                                 ("channel", "other-channel"), ("configuration", {"reasoning_effort": "low"}),
                                 ("configuration", {"reasoning_effort": None})):
                document = copy.deepcopy(baseline)
                binding = cast(list[dict[str, object]], document["bindings"])[0]
                subject = cast(dict[str, object], binding["subject"])
                subject[field] = value
                _ = path.write_text(json.dumps(document))
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "^mi_server_configuration_invalid$"):
                    _ = load_mi_server_config(path)

    def test_activation_survives_restart_and_refuses_untrusted_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            publication = directory / "publication.json"
            data, _ = fixture.encoded(fixture.public())
            _ = publication.write_bytes(data)
            path = directory / "trust.json"
            _ = path.write_text(json.dumps(configuration(publication)))
            store = ServerStore.open(directory / "state")
            first = load_mi_server_config(path).activate(store)
            self.assertIsNotNone(first.admission(fixture.T).captured[0])
            store.close()
            store = ServerStore.open(directory / "state")
            second = load_mi_server_config(path).activate(store)
            self.assertEqual(first.reference, second.reference)
            _ = publication.write_bytes(b"untrusted replacement")
            with self.assertRaisesRegex(ValueError, "^mi_publication_activation_failed$"):
                _ = load_mi_server_config(path).activate(store)
            _ = publication.write_bytes(data)
            self.assertEqual(first.reference, load_mi_server_config(path).activate(store).reference)
            store.close()

    def test_retention_is_atomic_bounded_and_immutable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ServerStore.open(Path(tmp) / "state")
            self.addCleanup(store.close)
            receipt_id = "1" * 64
            cut_id = hashlib.sha256(b"cut").hexdigest()
            store.retain_mi_receipt(receipt_id, b"receipt", cut_id, b"cut", "request-1", "client-1")
            store.retain_mi_receipt(receipt_id, b"receipt", cut_id, b"cut")
            self.assertEqual(receipt_id, store.get_mi_receipt_for_request("client-1", "request-1"))
            with self.assertRaises(ServerStoreError):
                store.retain_mi_receipt(receipt_id, b"different", cut_id, b"cut")
            with self.assertRaises(ServerStoreError):
                store.retain_mi_receipt("3" * 64, b"different", cut_id, b"cut", "request-1", "client-1")
            self.assertIsNone(store.get_mi_receipt("3" * 64))
            with mock.patch("scarcity_router.server_store._MI_RETAINED_BYTES", 12):
                with self.assertRaisesRegex(ServerStoreError, "storage limit"):
                    store.retain_mi_receipt("3" * 64, b"new", hashlib.sha256(b"other-cut").hexdigest(), b"other-cut")
            self.assertEqual(b"receipt", store.get_mi_receipt(receipt_id))
            self.assertIsNone(store.get_mi_receipt("3" * 64))
            self.assertIsNone(store.get_retained_mi_cut(hashlib.sha256(b"other-cut").hexdigest()))

    def test_viable_routes_bind_authorized_projection_without_private_resources(self) -> None:
        from scarcity_router.routing_core import ClientAuthorization, public_route_document, route_request
        from tests.test_mi_admission import ActiveMIAdmissionTests

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            publication = directory / "publication.json"
            _ = publication.write_bytes(fixture.encoded(fixture.public())[0])
            path = directory / "trust.json"
            _ = path.write_text(json.dumps(configuration(publication)))
            store = ServerStore.open(directory / "state")
            self.addCleanup(store.close)
            server = load_mi_server_config(path).activate(store)
            request, admission = ActiveMIAdmissionTests().world(amount=16000)
            request = replace(request, mi_admission=admission)
            unrestricted = route_request(request)
            assert unrestricted.target is not None
            preferred = unrestricted.target.resource.resource_id
            restricted_request = replace(request, client_authorization=ClientAuthorization(blocked_resource_ids=(preferred,)))
            restricted = route_request(restricted_request)
            assert restricted.target is not None
            self.assertNotEqual(preferred, restricted.target.resource.resource_id)
            for client, route_input, decision in (("client-all", request, unrestricted), ("client-limited", restricted_request, restricted)):
                assert decision.mi_use is not None
                public = public_route_document(decision, route_input)
                projection = server.retain_projection(decision.mi_use, public, client)
                reference = decision.mi_use.reference.to_dict()
                self.assertTrue(server.verify_projection(client, cast(str, projection["request_id"]), public, reference))
                self.assertFalse(server.verify_projection("other-client", cast(str, projection["request_id"]), public, reference))
                wrong_reference = {**reference, "identifier": "urn:mi:utilization:sha256:" + "0" * 64}
                self.assertFalse(server.verify_projection(client, cast(str, projection["request_id"]), public, wrong_reference))
                with mock.patch.object(store, "get_retained_mi_cut", return_value=b"wrong cut"):
                    self.assertFalse(server.verify_projection(client, cast(str, projection["request_id"]), public, reference))
                with mock.patch.object(store, "get_retained_mi_cut", return_value=None):
                    self.assertFalse(server.verify_projection(client, cast(str, projection["request_id"]), public, reference))
                if client == "client-limited":
                    self.assertNotIn(preferred, canonical(public).decode())


class OllamaMIHTTPTests(ServerHarness):
    _saved_environment: dict[str, str]

    @override
    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self._saved_environment = {}

    @override
    def setUp(self) -> None:
        home = tempfile.TemporaryDirectory(prefix="scarcity-router-ollama-home-")
        self.addCleanup(home.cleanup)
        self._saved_environment = dict(os.environ)
        os.environ.clear()
        os.environ.update({
            "HOME": home.name,
            "XDG_CONFIG_HOME": str(Path(home.name) / "config"),
            "XDG_CACHE_HOME": str(Path(home.name) / "cache"),
            "TMPDIR": home.name,
            "TEMP": home.name,
            "TMP": home.name,
            "PATH": os.defpath,
            "OLLAMA_HOST": "127.0.0.1:11434",
            "OLLAMA_API_KEY": "synthetic-test-key",
        })
        self.addCleanup(self._restore_test_environment)
        super().setUp()

    def _restore_test_environment(self) -> None:
        os.environ.clear()
        os.environ.update(self._saved_environment)

    @override
    def make_plane(self, data_dir: Path, *, collectors: StatusCollectors | None = None,
                   generation_tester: GenerationTester | None = None) -> ControlPlane:
        store = ServerStore.open(data_dir)
        public = ollama_public()
        data, reference = fixture.encoded(public)
        publication = data_dir / "publication.json"
        _ = publication.write_bytes(data)
        trust = data_dir / "trust.json"
        _ = trust.write_text(json.dumps(configuration(publication, public, reference)))
        return ControlPlane(store=store, clock=lambda: fixture.T, collectors=collectors,
                            generation_tester=generation_tester, pbkdf2_iterations=1000,
                            mi_server=load_mi_server_config(trust).activate(store), mi_config_path=trust)

    def _check_observer_route_lookup(self) -> CutReference:
        path = "/observer/v1/decision"
        publication = self.data_dir / "publication.json"
        trust = self.data_dir / "trust.json"
        public = ollama_public()
        previous = public.evidence.claims[0]
        assert isinstance(previous, ModelClaim)

        def reload(limit: int) -> CutReference:
            nonlocal public, previous
            claim = replace(previous, claim_id=f"observer-limit-{limit}", revises=previous.claim_id,
                            payload=replace(fixture.LIMIT, amount=Decimal(limit)))
            public = replace(public, evidence=public.evidence.extend(claims=(claim,)))
            previous = claim
            data, reference = fixture.encoded(public)
            _ = publication.write_bytes(data)
            _ = trust.write_text(json.dumps(configuration(publication, public, reference)))
            status, response = self.admin_post("/control/mi/reload", {})
            self.assertEqual(200, status, response)
            return reference

        def route(minimum: int | None, model: str = "synthetic-model", *, tools: bool = False,
                  output_minimum: int | None = None, output_maximum: int | None = None) -> tuple[str, dict[str, object]]:
            constraints: dict[str, object] = {"requires_tool_use": tools,
                                              "required_model": {"provider": "ollama", "model": model}}
            if minimum is not None:
                constraints["minimum_input_context_tokens"] = minimum
            if output_minimum is not None:
                constraints["minimum_output_tokens"] = output_minimum
            status, response, _ = self.exchange("POST", "/v1/route", {
                "schema_version": 1, "model": model,
                "binding": {"maximum_output_tokens": output_maximum} if output_maximum is not None else {},
                "requirement": {"task_level": "L0", "capability_minima": {},
                                "hard_constraints": constraints},
            }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
            self.assertEqual(200, status, response)
            envelope = cast(dict[str, object], response)
            return cast(str, cast(dict[str, object], envelope["route"])["decision_id"]), envelope

        def lookup(decision_id: str, key: object) -> tuple[int, object]:
            status, response, headers = self.exchange("POST", path, {"decision_id": decision_id},
                headers={"Authorization": f"Bearer {key}"}, with_session=False)
            self.assertIn(("Cache-Control", "no-store"), headers)
            return status, response

        original = reload(992)
        _ = self.plane.service_add_provider({"provider_id": "replacement-ollama", "adapter_id": "ollama",
                                              "base_url": "http://127.0.0.1:11435"})
        before_grant, _ = route(991)
        status, issued = self.admin_post("/control/clients", {
            "role": "observer", "label": "scoped lookup", "observe_route_client_id": self.client_id,
        })
        self.assertEqual(200, status, issued)
        observer = cast(dict[str, str], issued)
        no_demand, no_demand_result = route(None)
        self.assertIsNotNone(no_demand_result["execution"])
        self.assertIsNotNone(no_demand_result["mi_utilization"])
        status, no_demand_projection = lookup(no_demand, observer["api_key"])
        self.assertEqual(200, status, no_demand_projection)
        self.assertEqual({"status": "not_used"}, cast(dict[str, object], no_demand_projection)["mi_evidence"])
        single_resource_refusal, single_resource_result = route(993)
        self.assertIsNone(single_resource_result["execution"])
        status, exact_refusal = lookup(single_resource_refusal, observer["api_key"])
        self.assertEqual(200, status, exact_refusal)
        exact_decision = cast(dict[str, object], exact_refusal)
        self.assertEqual({"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"},
                         exact_decision["model"])
        self.assertEqual({"status": "verified", "publication": asdict(original)}, exact_decision["mi_evidence"])
        self.assertEqual({"code": "hard_constraint_failed", "stage": "hard_constraint",
                          "constraint": "minimum_input_context_tokens", "reason": "insufficient",
                          "required_value": "993", "actual_value": "992"}, exact_decision["reason"])
        _ = self.plane.service_add_resource({"endpoint_id": "local-ollama", "registration": {
            "identity": {"resource_id": "unattested-sibling", "provider": "ollama",
                         "model": "synthetic-model", "channel": "server_direct_http",
                         "entitlement": "local_ungated"},
            "freshness_ttl_seconds": 300,
            "capabilities": {"tool_calls": True, "streaming": True, "context_limit_tokens": 4096,
                             "output_limit_tokens": 256, "output_limit_control": True},
        }})
        sibling = self.plane.configuration.resource_by_id("unattested-sibling")
        assert sibling is not None
        self.plane.apply_resource_observation(ResourceStateSnapshot(schema_version=1,
            identity=sibling.registration.identity, observed_at=canonical_instant(fixture.T),
            health=ResourceHealth(status="unavailable", diagnostics=(CapacityDiagnostic("source_unavailable"),))))
        other_client = self.plane.service_issue_client_key({"label": "other inference"})
        other = self.plane.service_issue_client_key({"label": "other scope", "role": "observer",
                                                    "observe_route_client_id": other_client["client_id"]})
        unscoped = self.plane.service_issue_client_key({"label": "snapshot only", "role": "observer"})
        backend = self.plane.current_application().adapters.resolve("server_direct_http")
        assert backend is not None
        with mock.patch.object(type(backend), "execute", side_effect=AssertionError("unexpected dispatch")) as execute:
            accepted, yes = route(992)
            rejected, no = route(993)
            excluded, blocked = route(992, tools=True)
            self.assertIsNone(blocked["execution"])
            status, unavailable = lookup(excluded, observer["api_key"])
            self.assertEqual(200, status, unavailable)
            self.assertEqual({"status": "verified", "publication": asdict(original)},
                             cast(dict[str, object], unavailable)["mi_evidence"])
            refused = cast(dict[str, object], unavailable)
            self.assertEqual({"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"}, refused["model"])
            self.assertEqual({"code": "resource_blocked", "stage": "authorization"}, refused["reason"])
            output_refusal, _ = route(992, "observer-unbound-model", output_minimum=257)
            status, diagnostic = lookup(output_refusal, observer["api_key"])
            self.assertEqual(200, status, diagnostic)
            self.assertEqual({"code": "output_limit_insufficient", "stage": "compatibility",
                              "constraint": "minimum_output_tokens", "reason": "insufficient",
                              "required_value": "257", "actual_value": "256"}, cast(dict[str, object], diagnostic)["reason"])
            capped, _ = route(992, "observer-unbound-model", output_maximum=258)
            status, diagnostic = lookup(capped, observer["api_key"])
            self.assertEqual(200, status, diagnostic)
            self.assertEqual({"code": "output_limit_insufficient", "stage": "compatibility",
                              "constraint": "maximum_output_tokens", "reason": "insufficient",
                              "required_value": "258", "actual_value": "256"}, cast(dict[str, object], diagnostic)["reason"])
            unrelated, other_route = route(993, "observer-unbound-model")
            self.assertIsNotNone(other_route["execution"])
            self.assertIsNotNone(other_route["mi_utilization"])
            status, unbound = lookup(unrelated, observer["api_key"])
            self.assertEqual(200, status, unbound)
            self.assertEqual({"status": "not_used"}, cast(dict[str, object], unbound)["mi_evidence"])
            self.assertIsNotNone(yes["execution"])
            self.assertIsNone(no["execution"])
            replacement = reload(4096)
            self.assertNotEqual(original, replacement)
            for decision_id, outcome in ((accepted, "selected"), (rejected, "rejected")):
                status, result = lookup(decision_id, observer["api_key"])
                self.assertEqual(200, status, result)
                decision = cast(dict[str, object], result)
                self.assertEqual({"schema_version", "decision_id", "outcome", "model", "reason", "mi_evidence"}, set(decision))
                self.assertEqual((decision_id, outcome), (decision["decision_id"], decision["outcome"]))
                self.assertEqual({"status": "verified", "publication": asdict(original)}, decision["mi_evidence"])
                if outcome == "rejected":
                    self.assertIsNone(decision["model"])
                    self.assertEqual({"code": "no_eligible_target"}, decision["reason"])
                else:
                    self.assertEqual({"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"},
                                     decision["model"])
            current_application = self.plane.current_application()
            previous_authorizations = current_application.client_authorizations
            restricted_authorizations = {} if previous_authorizations is None else dict(previous_authorizations)
            restricted_authorizations[self.client_id] = ClientAuthorization(allowed_providers=("ollama",),
                blocked_resource_ids=("matching", "observer-unbound"))
            current_application.client_authorizations = restricted_authorizations
            with mock.patch.object(self.plane.store, "get_mi_receipt") as receipt_reader:
                status, restricted_evidence = lookup(accepted, observer["api_key"])
                self.assertEqual(200, status, restricted_evidence)
                restricted_route = cast(dict[str, object], restricted_evidence)
                self.assertEqual({"status": "unverifiable"}, restricted_route["mi_evidence"])
                self.assertNotIn("publication", cast(dict[str, object], restricted_route["mi_evidence"]))
                receipt_reader.assert_not_called()
            current_application.client_authorizations = previous_authorizations

            execute.assert_not_called()

        missing = lookup("rd-" + "0" * 32, observer["api_key"])
        self.assertEqual(404, missing[0])
        self.assertEqual(missing, lookup(before_grant, observer["api_key"]))
        self.assertEqual(missing, lookup(accepted, other["api_key"]))
        self.assertEqual(missing, lookup(accepted, unscoped["api_key"]))
        self.assertEqual(401, lookup(accepted, self.client_key)[0])
        for occupied in ({observer["client_id"]}, {other["client_id"], cast(str, unscoped["client_id"])}):
            with mock.patch.object(self.plane, "_observer_proofs", occupied):
                with mock.patch("scarcity_router.mi_server_config.verify_route_publication") as verifier:
                    status, result = lookup(accepted, observer["api_key"])
                    self.assertEqual(503, status, result)
                    self.assertEqual("observer_proof_busy", cast(dict[str, str], cast(dict[str, object], result)["error"])["code"])
                    status, saturated_not_used = lookup(unrelated, observer["api_key"])
                    self.assertEqual((200, unbound), (status, saturated_not_used))
                    status, saturated_used = lookup(no_demand, observer["api_key"])
                    self.assertEqual((200, no_demand_projection), (status, saturated_used))
                    verifier.assert_not_called()
        for value in (None, b"tampered cut"):
            with mock.patch.object(self.plane.store, "get_retained_mi_cut", return_value=value):
                status, result = lookup(rejected, observer["api_key"])
                self.assertEqual(200, status)
                self.assertEqual({"status": "unverifiable"}, cast(dict[str, object], result)["mi_evidence"])
                self.assertEqual((200, unbound), lookup(unrelated, observer["api_key"]))
                self.assertEqual({"status": "not_used"},
                                 cast(dict[str, object], lookup(no_demand, observer["api_key"])[1])["mi_evidence"])
        with mock.patch.object(self.plane.store, "get_mi_receipt", return_value=None):
            status, result = lookup(accepted, observer["api_key"])
            self.assertEqual(200, status)
            self.assertEqual({"status": "unverifiable"}, cast(dict[str, object], result)["mi_evidence"])
            self.assertEqual((200, unbound), lookup(unrelated, observer["api_key"]))
            self.assertEqual({"status": "not_used"},
                cast(dict[str, object], lookup(no_demand, observer["api_key"])[1])["mi_evidence"])
        self.assertEqual({"status": "unverifiable"}, verify_route_publication(self.plane.store, unrelated, other_route["mi_utilization"]))
        self.assertEqual({"status": "unverifiable"}, verify_route_publication(self.plane.store, accepted, no["mi_utilization"]))

        in_flight_id, _ = route(992)
        original_config = self.plane.configuration
        rebound_config = replace(original_config, resources=tuple(
            replace(resource, endpoint_id="replacement-ollama")
            if resource.registration.identity.resource_id == "matching" else resource
            for resource in original_config.resources
        ))

        def rebind_during_proof(store: ServerStore, decision_id: str, reference: object) -> dict[str, object]:
            if decision_id == in_flight_id:
                self.plane._save_config(rebound_config)  # pyright: ignore[reportPrivateUsage]
            return verify_route_publication(store, decision_id, reference)

        try:
            with mock.patch("scarcity_router.mi_server_config.verify_route_publication", side_effect=rebind_during_proof):
                self.assertEqual(404, lookup(in_flight_id, observer["api_key"])[0])
        finally:
            self.plane._save_config(original_config)  # pyright: ignore[reportPrivateUsage]

        application = self.plane.current_application()
        alias_id, resource_id, profile_id = "observer-alias", "alias-992", "observer-alias-profile"
        alias_resource_added = False
        previous_profiles: TaskProfileCatalog | None = None
        previous_aliases: RoutingAliasTable | None = None
        previous_authorizations = None
        previous_mi_server: MIServer | None = None
        try:
            _ = self.plane.service_add_resource({"endpoint_id": "local-ollama", "registration": {
                "identity": {"resource_id": resource_id, "provider": "ollama", "model": "synthetic-model",
                             "channel": "server_direct_http", "entitlement": "local_ungated"},
                "freshness_ttl_seconds": 300,
                "capabilities": {"tool_calls": True, "streaming": True, "context_limit_tokens": 992,
                                 "output_limit_tokens": 256, "output_limit_control": True},
            }})
            alias_resource_added = True
            application = self.plane.current_application()
            previous_profiles, previous_aliases = application.profiles, application.aliases
            previous_authorizations = application.client_authorizations
            previous_mi_server = application.mi_server
            application.mi_server = None
            application.profiles = TaskProfileCatalog((TaskProfileDefinition(profile_id, TaskRequirement(
                "L0", CapabilityMinima(), hard_constraints=HardConstraints(minimum_input_context_tokens=993),
            )),))
            application.aliases = RoutingAliasTable({alias_id: ClientRoutingProfile(profile_id=profile_id)})
            grants = {} if application.client_authorizations is None else dict(application.client_authorizations)
            grants[self.client_id] = ClientAuthorization(allowed_providers=("ollama",),
                blocked_resource_ids=("matching", "observer-unbound", "unattested-sibling"))
            application.client_authorizations = grants
            resource = self.plane.configuration.resource_by_id(resource_id)
            assert resource is not None
            self.plane.apply_resource_observation(ResourceStateSnapshot(
                schema_version=1, identity=resource.registration.identity,
                observed_at=canonical_instant(fixture.T), health=ResourceHealth(status="ok"),
            ))
            status, alias_route, _ = self.exchange("POST", "/v1/route", {
                "schema_version": 1, "model": alias_id, "requirement": {
                    "task_level": "L0", "capability_minima": {},
                    "hard_constraints": {"minimum_input_context_tokens": 993},
                }, "binding": {},
            }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
            self.assertEqual(200, status, alias_route)
            alias_envelope = cast(dict[str, object], alias_route)
            self.assertIsNone(alias_envelope["execution"])
            alias_decision = cast(dict[str, object], alias_envelope["route"])["decision_id"]
            status, alias_projection = lookup(cast(str, alias_decision), observer["api_key"])
            self.assertEqual(200, status, alias_projection)
            projected_alias = cast(dict[str, object], alias_projection)
            self.assertEqual({"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"},
                             projected_alias["model"])
            self.assertEqual({"code": "context_limit_insufficient", "stage": "compatibility",
                              "constraint": "minimum_input_context_tokens", "reason": "insufficient",
                              "required_value": "993", "actual_value": "992"}, projected_alias["reason"])
            application.profiles = TaskProfileCatalog((TaskProfileDefinition(profile_id, TaskRequirement(
                "L0", CapabilityMinima(), hard_constraints=HardConstraints(),
            )),))
            status, capped_alias_route, _ = self.exchange("POST", "/v1/route", {
                "schema_version": 1, "model": alias_id, "requirement": {
                    "task_level": "L0", "capability_minima": {}, "hard_constraints": {},
                }, "binding": {"maximum_output_tokens": 258},
            }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
            self.assertEqual(200, status, capped_alias_route)
            capped_envelope = cast(dict[str, object], capped_alias_route)
            self.assertIsNone(capped_envelope["execution"])
            capped_decision = cast(dict[str, object], capped_envelope["route"])["decision_id"]
            status, capped_projection = lookup(cast(str, capped_decision), observer["api_key"])
            self.assertEqual(200, status, capped_projection)
            capped_refusal = cast(dict[str, object], capped_projection)
            self.assertEqual({"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"},
                             capped_refusal["model"])
            self.assertEqual({"code": "output_limit_insufficient", "stage": "compatibility",
                              "constraint": "maximum_output_tokens", "reason": "insufficient",
                              "required_value": "258", "actual_value": "256"}, capped_refusal["reason"])
            application.profiles = TaskProfileCatalog((TaskProfileDefinition(profile_id, TaskRequirement(
                "L0", CapabilityMinima(), hard_constraints=HardConstraints(minimum_input_context_tokens=993),
            )),))
            status, combined_route, _ = self.exchange("POST", "/v1/route", {
                "schema_version": 1, "model": alias_id, "requirement": {
                    "task_level": "L0", "capability_minima": {}, "hard_constraints": {},
                }, "binding": {"maximum_output_tokens": 258},
            }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
            self.assertEqual(200, status, combined_route)
            combined_envelope = cast(dict[str, object], combined_route)
            self.assertIsNone(combined_envelope["execution"])
            combined_decision = cast(dict[str, object], combined_envelope["route"])["decision_id"]
            status, combined_projection = lookup(cast(str, combined_decision), observer["api_key"])
            self.assertEqual(200, status, combined_projection)
            self.assertEqual({"code": "context_limit_insufficient", "stage": "compatibility",
                              "constraint": "minimum_input_context_tokens", "reason": "insufficient",
                              "required_value": "993", "actual_value": "992"},
                             cast(dict[str, object], combined_projection)["reason"])
            restricted_grants = dict(grants)
            restricted_grants[self.client_id] = ClientAuthorization(allowed_providers=("ollama",),
                blocked_resource_ids=(resource_id, "matching", "observer-unbound"))
            application.client_authorizations = restricted_grants
            status, restricted_alias = lookup(cast(str, alias_decision), observer["api_key"])
            self.assertEqual(200, status, restricted_alias)
            restricted_projection = cast(dict[str, object], restricted_alias)
            self.assertIsNone(restricted_projection["model"])
            self.assertEqual({"code": "no_eligible_target"}, restricted_projection["reason"])
            self.assertNotIn("993", repr(restricted_projection))
            status, restricted_capped = lookup(cast(str, capped_decision), observer["api_key"])
            self.assertEqual(200, status, restricted_capped)
            self.assertIsNone(cast(dict[str, object], restricted_capped)["model"])
            self.assertEqual({"code": "no_eligible_target"}, cast(dict[str, object], restricted_capped)["reason"])
            status, restricted_combined = lookup(cast(str, combined_decision), observer["api_key"])
            self.assertEqual(200, status, restricted_combined)
            self.assertIsNone(cast(dict[str, object], restricted_combined)["model"])

            pin_grants = dict(grants)
            pin_grants[self.client_id] = ClientAuthorization(allowed_providers=("ollama",),
                blocked_resource_ids=("observer-unbound",))
            application.client_authorizations = pin_grants
            pinned_model = f"sr-pin:{resource_id}/ollama/synthetic-model/unconfigured"
            status, pinned_route, _ = self.exchange("POST", "/v1/route", {
                "schema_version": 1, "model": pinned_model, "requirement": {
                    "task_level": "L0", "capability_minima": {},
                    "hard_constraints": {"minimum_input_context_tokens": 993},
                }, "binding": {},
            }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
            self.assertEqual(200, status, pinned_route)
            pinned_envelope = cast(dict[str, object], pinned_route)
            self.assertIsNone(pinned_envelope["execution"])
            pinned_decision = cast(dict[str, object], pinned_envelope["route"])["decision_id"]
            status, pinned_projection = lookup(cast(str, pinned_decision), observer["api_key"])
            self.assertEqual(200, status, pinned_projection)
            self.assertEqual({"provider": "ollama", "model": "synthetic-model", "variant": "unconfigured"},
                             cast(dict[str, object], pinned_projection)["model"])
            pin_restricted = dict(pin_grants)
            pin_restricted[self.client_id] = ClientAuthorization(allowed_providers=("ollama",),
                blocked_resource_ids=(resource_id, "observer-unbound"))
            application.client_authorizations = pin_restricted
            status, restricted_pin = lookup(cast(str, pinned_decision), observer["api_key"])
            self.assertEqual(200, status, restricted_pin)
            self.assertIsNone(cast(dict[str, object], restricted_pin)["model"])
            self.assertEqual({"code": "no_eligible_target"}, cast(dict[str, object], restricted_pin)["reason"])
            application.client_authorizations = grants

            original_retain = ControlPlane.retain_observer_route
            replaced_before_retain = False

            def replace_before_retain(
                control: ControlPlane, source_client: str, result: Mapping[str, object],
                decision: RouteDecision, resource_generation: int | None,
            ) -> None:
                nonlocal replaced_before_retain
                if not replaced_before_retain:
                    replaced_before_retain = True
                    control.service_remove_resource(resource_id)
                    _ = control.service_add_resource({"endpoint_id": "replacement-ollama", "registration": {
                        "identity": {"resource_id": resource_id, "provider": "ollama", "model": "synthetic-model",
                                     "channel": "server_direct_http", "entitlement": "local_ungated"},
                        "freshness_ttl_seconds": 300,
                        "capabilities": {"tool_calls": True, "streaming": True, "context_limit_tokens": 1024,
                                         "output_limit_tokens": 256, "output_limit_control": True},
                    }})
                original_retain(control, source_client, result, decision, resource_generation)

            with mock.patch.object(ControlPlane, "retain_observer_route", replace_before_retain):
                status, stale_route, _ = self.exchange("POST", "/v1/route", {
                    "schema_version": 1, "model": alias_id, "requirement": {
                        "task_level": "L0", "capability_minima": {},
                        "hard_constraints": {"minimum_input_context_tokens": 993},
                    }, "binding": {},
            }, headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
            self.assertEqual(200, status, stale_route)
            stale_document = cast(dict[str, object], stale_route)
            stale_route_info = cast(dict[str, object], stale_document["route"])
            stale_id = cast(str, stale_route_info["decision_id"])
            self.assertTrue(replaced_before_retain)
            self.assertEqual(404, lookup(stale_id, observer["api_key"])[0])
            self.assertEqual(404, lookup(cast(str, alias_decision), observer["api_key"])[0])
        finally:
            if previous_profiles is not None and previous_aliases is not None:
                application.profiles, application.aliases = previous_profiles, previous_aliases
            application.client_authorizations = previous_authorizations
            application.mi_server = previous_mi_server
            if alias_resource_added:
                self.plane.service_remove_resource(resource_id)
            self.plane.service_remove_resource("unattested-sibling")
            self.plane._rebuild_application()  # pyright: ignore[reportPrivateUsage]
        self.plane.service_revoke_client_key(observer["client_id"])
        self.assertEqual(401, lookup(accepted, observer["api_key"])[0])
        return replacement

    def test_chat_limit_uses_only_the_attested_resource_and_retains_its_cut(self) -> None:
        self.onboard()
        _ = self.plane.service_add_provider({"provider_id": "local-ollama", "adapter_id": "ollama",
                                             "base_url": "http://127.0.0.1:11434"})

        def register(resource_id: str, *, revision: str = "synthetic-revision",
                     context: str = "8192", attested_id: str | None = None,
                     model: str = "synthetic-model", output_control: bool | None = True,
                     input_limit: int = 8192, output_limit: int | None = 256, healthy: bool = True,
                     shape: tuple[tuple[str, str | None], ...] = OLLAMA_CONFIGURATION[1:]) -> None:
            _ = self.plane.service_add_resource({"endpoint_id": "local-ollama", "registration": {
                "identity": {"resource_id": resource_id, "provider": "ollama", "model": model,
                             "channel": "server_direct_http", "entitlement": "local_ungated"},
                "freshness_ttl_seconds": 300,
                "capabilities": {
                    "tool_calls": True,
                    "streaming": True,
                    "context_limit_tokens": input_limit,
                    "output_limit_tokens": output_limit,
                    "output_limit_control": output_control,
                    "context_evidence_ref": ollama_context_reference(
                        resource_id=attested_id or resource_id, model=model, revision=revision,
                        physical_model_id=None, channel="server_direct_http", runtime_version="0.33.1",
                        configuration=(("context", context), *shape),
                        execution_binding=("ollama", "http://127.0.0.1:11434", "", "/v1/chat/completions")),
                    "context_evidence_runtime_version": "0.33.1",
                    "context_evidence_verified_at": canonical_instant(fixture.T - fixture.DAY),
                    "context_evidence_valid_until": canonical_instant(fixture.T + fixture.DAY),
                },
            }})
            if not healthy:
                return
            resource = self.plane.configuration.resource_by_id(resource_id)
            assert resource is not None
            self.plane.apply_resource_observation(ResourceStateSnapshot(
                schema_version=1, identity=resource.registration.identity,
                observed_at=canonical_instant(fixture.T), health=ResourceHealth(status="ok"),
            ))

        headers = {"Authorization": f"Bearer {self.client_key}"}

        def select(minimum: int, *, requires_tools: bool = False) -> dict[str, object]:
            status, result, _ = self.exchange("POST", "/v1/select", {"requirement": {
                "task_level": "L0", "capability_minima": {},
                "hard_constraints": {"minimum_input_context_tokens": minimum, "requires_tool_use": requires_tools},
            }}, headers=headers, with_session=False)
            self.assertEqual(200, status, result)
            return cast(dict[str, object], result)

        register("matching")
        register("observer-unbound", model="observer-unbound-model")
        active_cut = self._check_observer_route_lookup()
        self.plane.service_remove_resource("observer-unbound")
        self.plane.service_remove_resource("matching")
        register("matching")
        register("alias", attested_id="matching")

        def discovery_routes() -> dict[str, dict[str, object]]:
            status, body, _ = self.exchange("GET", "/v1/models", headers=headers, with_session=False)
            self.assertEqual(200, status, body)
            data = cast(dict[str, list[dict[str, object]]], body)["data"]
            [model] = [item for item in data if item["id"] == "synthetic-model"]
            metadata = cast(dict[str, list[dict[str, object]]], model["x_scarcity_router"])
            return {cast(str, row["resource_id"]): row for row in metadata["routes"]}

        # Two independent attestations share a 4096-token MI allowance.
        register("smaller", input_limit=2048, output_limit=128)
        discovered = discovery_routes()
        [smaller] = cast(list[dict[str, object]], discovered["smaller"]["capabilities"])
        self.assertEqual((2048, 128), (smaller["effective_input_limit_tokens"], smaller["effective_output_limit_tokens"]))
        larger_route = cast(dict[str, dict[str, dict[str, object]]], select(3072)["route"])
        self.assertEqual("matching", larger_route["target"]["resource"]["resource_id"])
        self.plane.service_remove_resource("smaller")
        register("offline", output_limit=None, healthy=False)
        offline = discovery_routes()["offline"]
        self.assertIsNone(offline["effective_output_limit_tokens"])
        self.assertEqual([], offline["capabilities"])
        self.plane.service_remove_resource("offline")
        [verified] = cast(list[dict[str, object]], discovered["matching"]["capabilities"])
        self.assertEqual(4096, verified["effective_input_limit_tokens"])
        self.assertEqual(256, verified["effective_output_limit_tokens"])
        self.assertEqual({"mode": "ollama_plain_chat", "max_completion_tokens": None, "stream": False},
                         verified["request_scope"])
        self.assertEqual(8192, discovered["matching"]["effective_context_limit_tokens"])
        self.assertEqual([], discovered["alias"]["capabilities"])
        at_limit = select(4096)
        route = cast(dict[str, object], at_limit["route"])
        target = route["target"]
        active_application = self.plane.current_application()
        self.assertIsNotNone(target, {"route": at_limit, "client_authorizations": active_application.client_authorizations,
                                      "admin_constraints": active_application.admin_constraints})
        selected = cast(dict[str, object], target)
        selected_resource = selected["resource"]
        self.assertIsNotNone(selected_resource, at_limit)
        self.assertEqual("matching", cast(dict[str, object], selected_resource)["resource_id"])
        self.assertIsNone(selected.get("reasoning_effort"))
        above = select(4097)
        refused = cast(dict[str, object], above["decision"])
        self.assertIsNone(refused["selected"])
        self.assertIn(canonical({"constraint": "minimum_input_context_tokens", "reason": "insufficient",
                                 "required_value": "4097", "actual_value": "4096"}), canonical(refused))
        def check_retained(response: dict[str, object], *, matching: bool) -> None:
            reference = cast(dict[str, str], response["mi_utilization"])
            receipt_id = reference["identifier"].removeprefix("urn:mi:utilization:sha256:")
            receipt = self.plane.store.get_mi_receipt(receipt_id)
            assert receipt is not None
            retained = cast(dict[str, object], json.loads(receipt))
            self.assertEqual(asdict(active_cut), retained["cut_reference"])
            context_bytes = base64.b64decode(cast(str, retained["context"]))
            self.assertNotIn(b"127.0.0.1", context_bytes)
            context = cast(dict[str, object], json.loads(context_bytes))
            refs = cast(list[dict[str, str | None]], context["ollama_binding_comparisons"])
            observed = next(row["observed_reference"] for row in refs if row["resource_id"] == "matching")
            self.assertIsNotNone(observed)
            registry = RegistrySnapshot.from_dict(context["registry"])
            resource = next(entry for entry in registry.entries if entry.identity.resource_id == "matching")
            self.assertEqual(matching, resource.capabilities.context_evidence_ref == observed)
            verify = {"projection": response["mi_projection"], **{
                key: response[key] for key in ("decision", "route", "mi_utilization")
            }}
            status, verified, _ = self.exchange("POST", "/v1/mi/verify-projection", verify,
                                                headers=headers, with_session=False)
            self.assertEqual((200, {"schema_version": 1, "valid": True}), (status, verified))

        for response in (at_limit, above):
            check_retained(response, matching=True)

        application = self.plane.current_application()
        executable: dict[str, object] = {"schema_version": 1, "model": "synthetic-model", "requirement": {
            "task_level": "L0", "capability_minima": {}, "hard_constraints": {},
        }}
        baseline_execution = application.select_executable(client_id=self.client_id, document={**executable, "binding": {}})
        self.assertIsNotNone(baseline_execution["execution"])
        executable_target = cast(dict[str, object], baseline_execution["execution"])
        pinned_model = cast(str, executable_target["model"])
        for options in ({"max_completion_tokens": 32}, {"stream": True}):
            with self.subTest(pinned_options=options), self.assertRaises(GatewayError) as mismatch:
                _ = application.execute(client_id=self.client_id, request=parse_chat_completion_request({
                    "model": pinned_model, "messages": [{"role": "user", "content": "test"}], **options,
                }))
            self.assertEqual((400, "mi_request_scope_mismatch"),
                             (mismatch.exception.http_status, mismatch.exception.code))

        from scarcity_router.routing_core import ClientAuthorization
        original_authorizations = application.client_authorizations
        application.client_authorizations = {self.client_id: ClientAuthorization(blocked_resource_ids=("matching",))}
        try:
            with self.assertRaises(GatewayError) as denied:
                _ = application.execute(client_id=self.client_id, request=parse_chat_completion_request({
                    "model": pinned_model, "messages": [{"role": "user", "content": "test"}],
                    "max_completion_tokens": 32,
                }))
            self.assertEqual((403, "unauthorized_target"), (denied.exception.http_status, denied.exception.code))
        finally:
            application.client_authorizations = original_authorizations

        changed_execution = application.select_executable(client_id=self.client_id, document={
            **executable, "binding": {"maximum_output_tokens": 32},
        })
        self.assertIsNone(changed_execution["execution"])
        self.assertIn(b"resource_blocked", canonical(changed_execution["route"]))
        tool_requirement: dict[str, object] = {
            "task_level": "L0", "capability_minima": {}, "hard_constraints": {"requires_tool_use": True},
        }
        tool_selection = select(1, requires_tools=True)
        self.assertIn(b"resource_blocked", canonical(tool_selection["route"]))
        self.assertIsNone(cast(dict[str, object], tool_selection["decision"])["selected"])
        tool_execution = application.select_executable(client_id=self.client_id, document={
            **executable, "requirement": tool_requirement, "binding": {},
        })
        self.assertIn(b"resource_blocked", canonical(tool_execution["route"]))
        self.assertIsNone(tool_execution["execution"])

        profile = TaskProfileDefinition("tools-required", TaskRequirement(
            "L0", CapabilityMinima(), hard_constraints=HardConstraints(requires_tool_use=True),
        ))
        snapshot = application.registry.registry_snapshot(now=canonical_instant(fixture.T))
        typed = RouteRequest(
            catalog=application.catalog, profiles=TaskProfileCatalog((profile,)), registry_snapshot=snapshot,
            policy=neutral_selector_policy(), evaluated_at=fixture.T, compatibility_cells=application.compatibility_cells,
            mi_admission=load_mi_server_config(self.data_dir / "trust.json").activate(self.plane.store).admission(fixture.T),
            ollama_bindings=(("matching", ("ollama", "http://127.0.0.1:11434", "", "/v1/chat/completions")),),
        )
        ordinary_chat = route_request(typed)
        assert ordinary_chat.target is not None
        self.assertTrue(ordinary_chat.ollama_mi_applied)
        pin = PinnedTarget.from_route_target(ordinary_chat.target)
        self.assertTrue(admit_pinned_target(typed, pinned_target=pin).ollama_mi_applied)

        for binding in (RequestBinding(maximum_output_tokens=32), RequestBinding(requires_streaming=True)):
            with self.subTest(binding=binding):
                incompatible = replace(typed, request=binding)
                rejected = route_request(incompatible)
                self.assertIsNone(rejected.target)
                self.assertIn("resource_blocked", next(exclusion for exclusion in rejected.target_exclusions
                                                       if exclusion.resource_id == "matching").reason_codes)
                admission = admit_pinned_target(incompatible, pinned_target=pin)
                self.assertFalse(admission.approved)
                self.assertIn("resource_blocked", admission.reason_codes)
                unbound = replace(incompatible, mi_admission=None)
                self.assertIsNotNone(route_request(unbound).target)
                self.assertTrue(admit_pinned_target(unbound, pinned_target=pin).approved)

        profiled = replace(typed, routing_profile=ClientRoutingProfile(profile_id=profile.profile_id))
        self.assertIsNone(profiled.task_requirement)
        self.assertFalse(profiled.request.requires_tool_calls)
        profiled_route = route_request(profiled)
        self.assertIsNone(profiled_route.target)
        self.assertIn("resource_blocked", next(exclusion for exclusion in profiled_route.target_exclusions
                                               if exclusion.resource_id == "matching").reason_codes)
        profiled_admission = admit_pinned_target(profiled, pinned_target=pin)
        self.assertFalse(profiled_admission.approved)
        self.assertIn("resource_blocked", profiled_admission.reason_codes)

        without_mi = replace(profiled, mi_admission=None)
        self.assertIsNotNone(route_request(without_mi).target)
        self.assertTrue(admit_pinned_target(without_mi, pinned_target=pin).approved)
        backend = application.adapters.resolve("server_direct_http")
        assert backend is not None
        offline = ScriptedAdapter()
        chat: dict[str, object] = {"model": "synthetic-model", "messages": [{"role": "user", "content": "test"}]}
        with mock.patch.object(type(backend), "execute", side_effect=offline.execute):
            plain_history: dict[str, object] = {**chat, "messages": [
                {"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"},
                {"role": "user", "content": "test"},
            ]}
            _ = application.execute(client_id=self.client_id, request=parse_chat_completion_request(plain_history))
            self.assertEqual(1, offline.dispatch_count)
            self.assertIsNone(offline.dispatches[0].max_output_tokens)
            tool_history: dict[str, object] = {"messages": [
                {"role": "user", "content": "Hi"},
                {"role": "assistant", "tool_calls": [{"id": "tool-1", "type": "function",
                  "function": {"name": "synthetic", "arguments": "{}"}}]},
                {"role": "user", "content": "test"},
            ]}
            for options in ({"max_completion_tokens": 32}, {"temperature": 0.5}, {"stream": True}, tool_history):
                parsed = parse_chat_completion_request({**chat, **options})
                with self.subTest(options=options), self.assertRaises(GatewayError):
                    _ = application.execute(client_id=self.client_id, request=parsed)
            self.assertEqual(1, offline.dispatch_count)

        register("unbound", model="unbound-model", output_control=None)
        application = self.plane.current_application()
        with mock.patch.object(type(backend), "execute", side_effect=offline.execute):
            _ = application.execute(client_id=self.client_id, request=parse_chat_completion_request({
                **chat, "model": "unbound-model", "max_completion_tokens": 32,
            }))
        self.assertEqual(2, offline.dispatch_count)
        self.assertEqual(32, offline.dispatches[1].max_output_tokens)
        unbound_tool_execution = application.select_executable(client_id=self.client_id, document={
            **executable, "model": "unbound-model", "requirement": tool_requirement, "binding": {},
        })
        self.assertIsNotNone(unbound_tool_execution["execution"])
        unbound_tool_selection = cast(dict[str, object], select(1, requires_tools=True)["route"])
        unbound_target = cast(dict[str, object], unbound_tool_selection["target"])
        self.assertEqual("unbound", cast(dict[str, object], unbound_target["resource"])["resource_id"])
        self.plane.service_remove_resource("unbound")

        for revision, context in (("changed-revision", "8192"), ("synthetic-revision", "16384")):
            self.plane.service_remove_resource("matching")
            register("matching", revision=revision, context=context)
            with self.subTest(revision=revision, context=context):
                invalid = select(1)
                self.assertIsNone(cast(dict[str, object], invalid["decision"])["selected"])
                self.assertNotIn("public input 4096 tokens", canonical(invalid["decision"]).decode())

        self.plane.service_remove_resource("matching")
        register("matching")
        self.assertIsNotNone(cast(dict[str, object], select(1)["decision"])["selected"])
        baseline = self.plane.configuration
        save = cast(Callable[[ServerConfiguration], None], getattr(self.plane, "_save_config"))
        save(replace(baseline, providers=tuple(
            replace(provider, base_url="http://127.0.0.1:11435") for provider in baseline.providers
        )))
        matching = self.plane.configuration.resource_by_id("matching")
        assert matching is not None
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=matching.registration.identity,
            observed_at=canonical_instant(fixture.T), health=ResourceHealth(status="ok"),
        ))
        mismatched = select(1)
        self.assertIsNone(cast(dict[str, object], mismatched["decision"])["selected"])
        check_retained(at_limit, matching=True)
        check_retained(mismatched, matching=False)

        save(baseline)
        self.plane.apply_resource_observation(ResourceStateSnapshot(
            schema_version=1, identity=matching.registration.identity,
            observed_at=canonical_instant(fixture.T), health=ResourceHealth(status="ok"),
        ))
        self.assertTrue(discovery_routes()["matching"]["capabilities"])
        self.plane.service_remove_resource("matching")
        register("matching", output_control=False)
        [uncapped] = cast(list[dict[str, object]], discovery_routes()["matching"]["capabilities"])
        self.assertEqual(256, uncapped["effective_output_limit_tokens"])
        self.assertIs(uncapped["output_limit_control"], False)
        self.assertIsNone(uncapped["minimum_request_output_limit_tokens"])
        self.assertIsNone(cast(dict[str, object], uncapped["request_scope"])["max_completion_tokens"])
        application = self.plane.current_application()
        for binding, accepted in (({}, True), ({"maximum_output_tokens": 256}, False)):
            result = application.select_executable(client_id=self.client_id, document={**executable, "binding": binding})
            self.assertEqual(accepted, result["execution"] is not None, result)

        # A successor publication keeps the existing observation and claim history.
        mi = self.plane.current_application().mi_server
        assert mi is not None
        cut = mi.admission(fixture.T).captured[0]
        assert cut is not None
        public = cut.public
        previous = public.evidence.claims[-1]
        assert isinstance(previous, ModelClaim)
        observation = replace(public.evidence.observations[0], observation_id="stale-successor", fresh_until=fixture.T)
        claim = replace(previous, claim_id="stale-limit", observation_id=observation.observation_id,
                        revises=previous.claim_id)
        stale = replace(public, evidence=public.evidence.extend(observations=(observation,), claims=(claim,)),
                        revisions=(*public.revisions, (observation.observation_id, "stale-successor")))
        data, reference = fixture.encoded(stale)
        publication = self.data_dir / "publication.json"
        _ = publication.write_bytes(data)
        _ = (self.data_dir / "trust.json").write_text(json.dumps(configuration(publication, stale, reference)))
        status, response = self.admin_post("/control/mi/reload", {})
        self.assertEqual(200, status, response)
        stale_route = discovery_routes()["matching"]
        self.assertEqual([], stale_route["capabilities"])
        self.assertEqual(8192, stale_route["effective_context_limit_tokens"])
        self.assertIsNone(cast(dict[str, object], select(1)["decision"])["selected"])

        # A separate trust store represents installation with a non-default scope.
        shape = (("max_output_tokens", "32"), ("stream", "true"))
        public = ollama_public()
        original = public.evidence.claims[0]
        assert isinstance(original, ModelClaim)
        configuration_shape = (OLLAMA_CONFIGURATION[0], *shape)
        public = replace(public, applicability=replace(public.applicability, configuration=configuration_shape),
                         evidence=replace(public.evidence, claims=(replace(
                             original, subject=replace(original.subject, configuration=configuration_shape),
                         ),)))
        data, reference = fixture.encoded(public)
        _ = publication.write_bytes(data)
        trust = self.data_dir / "trust.json"
        _ = trust.write_text(json.dumps(configuration(publication, public, reference)))
        store = ServerStore.open(self.data_dir / "scoped-publication")
        self.addCleanup(store.close)
        self.plane.service_remove_resource("matching")
        register("matching", shape=shape)
        application = self.plane.current_application()
        previous_mi = application.mi_server
        application.mi_server = load_mi_server_config(trust).activate(store)
        try:
            [verified] = cast(list[dict[str, object]], discovery_routes()["matching"]["capabilities"])
            self.assertEqual(4096, verified["effective_input_limit_tokens"])
            self.assertEqual({"mode": "ollama_plain_chat", "max_completion_tokens": 32, "stream": True},
                             verified["request_scope"])
            self.assertIsNone(cast(dict[str, object], select(1)["decision"])["selected"])
            for minimum, accepted in ((4096, True), (4097, False)):
                result = application.select_executable(client_id=self.client_id, document={
                    **executable, "binding": {"maximum_output_tokens": 32, "requires_streaming": True},
                    "requirement": {"task_level": "L0", "capability_minima": {},
                                    "hard_constraints": {"minimum_input_context_tokens": minimum}},
                })
                self.assertEqual(accepted, result["execution"] is not None, result)
        finally:
            application.mi_server = previous_mi


class MIServerHTTPTests(ServerHarness):
    @override
    def make_plane(self, data_dir: Path, *, collectors: StatusCollectors | None = None,
                   generation_tester: GenerationTester | None = None) -> ControlPlane:
        store = ServerStore.open(data_dir)
        publication = data_dir / "publication.json"
        _ = publication.write_bytes(fixture.encoded(fixture.public())[0])
        path = data_dir / "trust.json"
        _ = path.write_text(json.dumps(configuration(publication)))
        mi = load_mi_server_config(path).activate(store)
        return ControlPlane(store=store, clock=lambda: fixture.T, collectors=collectors,
                            generation_tester=generation_tester, pbkdf2_iterations=1000,
                            mi_server=mi, mi_config_path=path)

    def test_authenticated_decision_retains_opaque_provenance_across_rebuild(self) -> None:
        self.onboard()
        request: dict[str, object] = {"requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}}}
        status, _, _ = self.exchange("POST", "/v1/select", request, with_session=False)
        self.assertEqual(401, status)
        status, response, _ = self.exchange("POST", "/v1/select", request,
                                            headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(200, status)
        body = cast(dict[str, object], response)
        self.assertEqual("no_solution", cast(dict[str, object], body["route"])["status"])
        reference = cast(dict[str, str], body["mi_utilization"])
        receipt_id = reference["identifier"].removeprefix("urn:mi:utilization:sha256:")
        receipt = self.plane.store.get_mi_receipt(receipt_id)
        self.assertIsNotNone(receipt)
        second_store = ServerStore.open(self.data_dir)
        try:
            self.assertEqual(receipt, second_store.get_mi_receipt(receipt_id))
        finally:
            second_store.close()
        assert receipt is not None
        retained = cast(dict[str, object], json.loads(receipt))
        cut = self.plane.store.get_retained_mi_cut(cast(str, retained["cut_blob_sha256"]))
        assert cut is not None
        reference_data = cast(dict[str, object], retained["cut_reference"])
        from model_intelligence.publication import CutReference
        cut_ref = CutReference(cast(int, reference_data["format_version"]),
                               cast(str, reference_data["payload_schema"]), cast(str, reference_data["sha256"]))
        from model_intelligence.contract import decode_public_evidence
        from model_intelligence.utilization import decode_decision_utilization
        self.assertEqual(fixture.public(), decode_public_evidence(cut, cut_ref, max_bytes=fixture.BOUND))
        decision = base64.b64decode(cast(str, retained["decision"]))
        _ = decode_decision_utilization(base64.b64decode(cast(str, retained["utilization"])),
            response=canonical({"schema_version": 1, "decision": json.loads(decision), "mi_utilization": reference}),
            expected_cut=cut_ref, evaluated_at=fixture.T, decision=decision,
            context=base64.b64decode(cast(str, retained["context"])), max_bytes=fixture.BOUND)
        self.assertNotIn("context", body)

    def test_projection_verification_is_client_scoped_and_detects_changes(self) -> None:
        self.onboard()
        request: dict[str, object] = {"requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}}}
        headers = {"Authorization": f"Bearer {self.client_key}"}
        status, response, _ = self.exchange("POST", "/v1/select", request, headers=headers, with_session=False)
        self.assertEqual(200, status)
        body = cast(dict[str, object], response)
        verify = {"projection": body["mi_projection"], "route": body["route"], "decision": body["decision"],
                  "mi_utilization": body["mi_utilization"]}
        status, result, _ = self.exchange("POST", "/v1/mi/verify-projection", verify, headers=headers, with_session=False)
        self.assertEqual((200, {"schema_version": 1, "valid": True}), (status, result))
        changed = copy.deepcopy(verify)
        cast(dict[str, object], changed["route"])["status"] = "changed"
        status, result, _ = self.exchange("POST", "/v1/mi/verify-projection", changed, headers=headers, with_session=False)
        self.assertEqual((200, {"schema_version": 1, "valid": False}), (status, result))
        changed = copy.deepcopy(verify)
        changed["decision"] = {}
        status, result, _ = self.exchange("POST", "/v1/mi/verify-projection", changed, headers=headers, with_session=False)
        self.assertEqual((200, {"schema_version": 1, "valid": False}), (status, result))
        other = self.plane.service_issue_client_key({"label": "other"})
        status, result, _ = self.exchange("POST", "/v1/mi/verify-projection", verify,
                                          headers={"Authorization": f"Bearer {other['api_key']}"}, with_session=False)
        self.assertEqual((200, {"schema_version": 1, "valid": False}), (status, result))

    def test_viable_filtered_response_and_metadata_are_verifiable(self) -> None:
        from scarcity_router.routing_core import ClientAuthorization, route_request
        from tests.test_mi_admission import ActiveMIAdmissionTests

        self.onboard()
        request, admission = ActiveMIAdmissionTests().world(amount=16000)
        request = replace(request, mi_admission=admission)
        preferred_decision = route_request(request)
        assert preferred_decision.target is not None
        preferred = preferred_decision.target.resource.resource_id
        restricted = replace(request, client_authorization=ClientAuthorization(blocked_resource_ids=(preferred,)))
        restricted_decision = route_request(restricted)
        assert restricted_decision.target is not None
        second = self.plane.service_issue_client_key({"label": "restricted"})
        for key, route_input, hidden in ((self.client_key, request, None),
                                         (cast(str, second["api_key"]), restricted, preferred)):
            headers = {"Authorization": f"Bearer {key}"}
            with mock.patch.object(self.plane, "_machine_route_request", return_value=route_input):
                status, response, _ = self.exchange("POST", "/v1/select", {
                    "requirement": {"task_level": "L0", "capability_minima": {}, "hard_constraints": {}}
                }, headers=headers, with_session=False)
            self.assertEqual(200, status)
            body = cast(dict[str, object], response)
            if hidden is not None:
                self.assertNotIn(hidden, canonical(body).decode())
            status, verified, _ = self.exchange("POST", "/v1/mi/verify-projection", {
                "projection": body["mi_projection"], "decision": body["decision"],
                "route": body["route"], "mi_utilization": body["mi_utilization"],
            }, headers=headers, with_session=False)
            self.assertEqual((200, {"schema_version": 1, "valid": True}), (status, verified))
            if hidden is not None:
                self.assertNotIn(hidden, canonical(verified).decode())

    def test_reload_requires_admin_and_preserves_captured_cut(self) -> None:
        self.onboard()
        server = self.plane.current_application().mi_server
        assert server is not None
        captured = server.admission(fixture.T)
        second_store = ServerStore.open(self.data_dir)
        self.addCleanup(second_store.close)
        second = load_mi_server_config(self.data_dir / "trust.json").activate(second_store)
        original = fixture.public()
        claim = original.evidence.claims[0]
        from model_intelligence.evidence import ModelClaim
        assert isinstance(claim, ModelClaim)
        revised = replace(original, evidence=original.evidence.extend(claims=(
            replace(claim, claim_id="new-claim", revises=claim.claim_id,
                    payload=replace(fixture.LIMIT, amount=Decimal(2048))),
        )))
        data, reference = fixture.encoded(revised)
        publication = self.data_dir / "publication.json"
        _ = publication.write_bytes(data)
        document = configuration(publication)
        document["reference"] = asdict(reference)
        _ = (self.data_dir / "trust.json").write_text(json.dumps(document))
        status, _, _ = self.exchange("POST", "/control/mi/reload", {},
            headers={"Authorization": f"Bearer {self.client_key}"}, with_session=False)
        self.assertEqual(401, status)
        status, _ = self.admin_post("/control/mi/reload", {})
        self.assertEqual(200, status)
        self.assertNotEqual(captured.expected, server.admission(fixture.T).expected)
        with self.assertRaisesRegex(ValueError, "mi_cut_changed_restart_or_reload"):
            _ = second.admission(fixture.T)
        self.assertEqual(fixture.encoded(original)[1], captured.expected)
        _ = publication.write_bytes(b"invalid")
        status, _ = self.admin_post("/control/mi/reload", {})
        self.assertEqual(400, status)
        self.assertEqual(reference, server.admission(fixture.T).expected)

    def test_binding_only_reload_invalidates_other_instance_not_captured_decision(self) -> None:
        self.onboard()
        server = self.plane.current_application().mi_server
        assert server is not None
        second_store = ServerStore.open(self.data_dir)
        self.addCleanup(second_store.close)
        path = self.data_dir / "trust.json"
        second = load_mi_server_config(path).activate(second_store)
        captured = second.admission(fixture.T)
        document = configuration(self.data_dir / "publication.json")
        bindings = cast(list[dict[str, object]], document["bindings"])
        added = copy.deepcopy(bindings[0])
        identity = cast(dict[str, object], added["identity"])
        identity["variant"] = "additional-variant"
        bindings.append(added)
        _ = path.write_text(json.dumps(document))
        status, _ = self.admin_post("/control/mi/reload", {})
        self.assertEqual(200, status)
        self.assertEqual(1, len(captured.captured[1]))
        self.assertEqual(2, len(server.admission(fixture.T).captured[1]))
        with self.assertRaisesRegex(ValueError, "mi_cut_changed_restart_or_reload"):
            _ = second.admission(fixture.T)


if __name__ == "__main__":
    _ = unittest.main()
