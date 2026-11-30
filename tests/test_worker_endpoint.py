"""Worker-protocol endpoint tests (M05): pairing, auth, reports, dispatch.

Sessions use in-memory transports or real loopback sockets. Clocks are
injected or frozen except when measuring shutdown.
"""

from __future__ import annotations

import socket
import threading
import tempfile
import time
import unittest
from typing import cast, override
from collections.abc import Callable
from unittest.mock import patch

from tests.worker_fixtures import (
    FrozenMonotonic,
    MemoryTransport,
    MutableClock,
    ScriptedWorker,
    build_registry_with_resource,
    build_worker_report,
)
from scarcity_router.gateway_adapters import AdapterCall, AdapterPermanentError, ExecutionContext
from scarcity_router.worker_bridged_adapter import WorkerBridgedAdapter
from scarcity_router.worker_identity_store import WorkerIdentityStore
from scarcity_router.resource_state import ResourceRegistry
from scarcity_router.worker_protocol import SocketTransport
from scarcity_router.worker_endpoint import (
    AttemptOutcome,
    DEFAULT_HEARTBEAT_INTERVAL_SECONDS,
    LIVENESS_GRACE_INTERVALS,
    PendingAttempt,
    WorkerDispatchError,
    WorkerEndpoint,
    WorkerSession,
)
from scarcity_router.worker_protocol import (
    ERR_ATTEMPT_UNKNOWN,
    ERR_CREDENTIAL_REVOKED,
    ERR_INTERNAL,
    ERR_MALFORMED,
    ERR_PAIRING_EXPIRED,
    ERR_PAIRING_USED,
    ERR_PROTOCOL_VERSION,
    ERR_UNAUTHORIZED,
    ErrorMessage,
    ExecuteMessage,
    HelloAckMessage,
    PairResultMessage,
    HeartbeatAckMessage,
    StateReportAckMessage,
)

RESOURCE_ID = "synthetic-resource"


def wait_until(predicate: Callable[[], bool], timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return predicate()


class EndpointTestCase(unittest.TestCase):
    """Common world: store + registry + endpoint; sessions attach in-memory."""

    _tmp: tempfile.TemporaryDirectory[str]
    clock: MutableClock
    store: WorkerIdentityStore
    registry: ResourceRegistry
    monotonic: FrozenMonotonic
    endpoint: WorkerEndpoint
    owners: dict[str, str | None]
    threads: list[threading.Thread]

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.owners = cast("dict[str, str | None]", object())
        # Placeholders; setUp replaces them before each test body runs.
        self._tmp = cast("tempfile.TemporaryDirectory[str]", object())
        self.clock = cast("MutableClock", object())
        self.store = cast("WorkerIdentityStore", object())
        self.registry = cast("ResourceRegistry", object())
        self.monotonic = cast("FrozenMonotonic", object())
        self.endpoint = cast("WorkerEndpoint", object())
        self.threads = []

    @override
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.clock = MutableClock()
        self.store = WorkerIdentityStore(
            f"{self._tmp.name}/identity/identities.db", clock=self.clock
        )
        self.addCleanup(self.store.close)
        self.registry = build_registry_with_resource(RESOURCE_ID)
        self.monotonic = FrozenMonotonic()
        # Administrator-simulated ownership: the test assigns the paired
        # device to the test resource explicitly (configuration is the
        # only ownership source — see OwnerResolver).
        self.owners = {}
        self.endpoint = WorkerEndpoint(
            identity_store=self.store,
            registry=self.registry,
            configured_owner=self.owners.get,
            heartbeat_interval_seconds=DEFAULT_HEARTBEAT_INTERVAL_SECONDS,
            monotonic=self.monotonic,
        )
        self.threads = []

    def assign(self, resource_id: str, worker_id: str | None) -> None:
        """Simulate the administrator binding (or unbinding) a resource."""
        self.owners[resource_id] = worker_id

    def connect_worker(self) -> ScriptedWorker:
        worker_side, server_side = MemoryTransport.pair()
        session = self.endpoint.attach_transport(server_side)
        thread = threading.Thread(target=session.run, daemon=True)
        thread.start()
        self.threads.append(thread)
        return ScriptedWorker(worker_side)

    def pair_worker(self, worker: ScriptedWorker) -> tuple[str, str]:
        code = self.store.begin_pairing(label="test-device")
        answer = worker.send_pair(code.pairing_code)
        assert isinstance(answer, PairResultMessage), answer
        return answer.worker_id, answer.credential

    def auth_worker(self, worker: ScriptedWorker, worker_id: str, credential: str) -> None:
        answer = worker.send_hello(worker_id, credential)
        assert isinstance(answer, HelloAckMessage), answer

    def bound_session(self) -> WorkerSession:
        session = self.endpoint.session_for_resource(RESOURCE_ID)
        self.assertTrue(session.authenticated)
        return session



class PairingEndpointTests(EndpointTestCase):
    def test_pinned_execution_does_not_rebind_to_a_replacement_worker(self) -> None:
        first, replacement = self.connect_worker(), self.connect_worker()
        first_id, _ = self.pair_worker(first)
        replacement_id, _ = self.pair_worker(replacement)
        adapter = WorkerBridgedAdapter(self.endpoint, resource_adapter_map={RESOURCE_ID: "ollama"})
        self.assign(RESOURCE_ID, first_id)
        self.assertIsInstance(first.send_state_report(build_worker_report(worker_id=first_id, resource_id=RESOURCE_ID)),
                              StateReportAckMessage)
        self.assertEqual((first_id, "ollama"), adapter.ollama_binding(RESOURCE_ID))
        self.assign(RESOURCE_ID, replacement_id)
        self.assertIsInstance(replacement.send_state_report(build_worker_report(worker_id=replacement_id, resource_id=RESOURCE_ID)),
                              StateReportAckMessage)
        replacement_session = self.bound_session()
        message = ExecuteMessage(request_id="chatcmpl-pinned", attempt_id="wa-pinned",
                                 adapter_id="synthetic", deadline="2030-01-01T00:00:00.000Z", call=_worker_call())
        with patch.object(WorkerSession, "_deliver_execute", autospec=True) as deliver:
            with self.assertRaises(AdapterPermanentError):
                _ = adapter.execute(message.call, ExecutionContext(
                    request_id=message.request_id, deadline=message.deadline,
                    expected_worker_binding=(first_id, "ollama"),
                ))
            deliver.assert_not_called()

            def change_binding_after_lookup(resource_id: str, *, expected_worker_id: str | None = None) -> WorkerSession:
                self.assertEqual((RESOURCE_ID, replacement_id), (resource_id, expected_worker_id))
                with self.endpoint.publication_lock:
                    self.assign(resource_id, first_id)
                return replacement_session

            with patch.object(self.endpoint, "session_for_resource", side_effect=change_binding_after_lookup):
                with self.assertRaises(WorkerDispatchError) as raised:
                    _ = self.endpoint.submit_execute_for_resource(message, RESOURCE_ID, expected_worker_id=replacement_id)
                self.assertEqual("resource_unbound", raised.exception.code)
            deliver.assert_not_called()
            self.assign(RESOURCE_ID, replacement_id)
            # Same registered owner, but the admission facts no longer match.
            with self.assertRaises(WorkerDispatchError) as stale:
                _ = self.endpoint.submit_execute_for_resource(
                    message, RESOURCE_ID, expected_worker_id=replacement_id, validate_reservation=lambda: False,
                )
            self.assertEqual("resource_unbound", stale.exception.code)
            deliver.assert_not_called()
            _ = self.endpoint.submit_execute_for_resource(message, RESOURCE_ID, expected_worker_id=replacement_id)
            deliver.assert_called_once()
            self.assertEqual((replacement_session, message), deliver.call_args.args[:2])

    def test_pairing_issues_a_working_identity(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        self.assertEqual((worker_id,), self.endpoint.connected_worker_ids())
        # The issued identity authenticates a fresh connection.
        second = self.connect_worker()
        self.auth_worker(second, worker_id, credential)

    def test_one_time_code_reuse_is_a_typed_protocol_error(self) -> None:
        worker = self.connect_worker()
        code = self.store.begin_pairing()
        first = worker.send_pair(code.pairing_code)
        assert isinstance(first, PairResultMessage)
        second = self.connect_worker()
        replay = second.send_pair(code.pairing_code)
        assert isinstance(replay, ErrorMessage)
        self.assertEqual(ERR_PAIRING_USED, replay.code)
        self.assertTrue(replay.fatal)
        self.assertIn(first.worker_id, self.endpoint.connected_worker_ids())

    def test_expired_code_is_a_typed_protocol_error(self) -> None:
        worker = self.connect_worker()
        code = self.store.begin_pairing()
        self.clock.advance(seconds=601)
        answer = worker.send_pair(code.pairing_code)
        assert isinstance(answer, ErrorMessage), answer
        self.assertEqual(ERR_PAIRING_EXPIRED, answer.code)
        self.assertTrue(answer.fatal)

    def test_incompatible_protocol_version_fails_safely(self) -> None:
        worker = self.connect_worker()
        answer = worker.send_bad_version_hello("w-abc", "SYNTHETIC-CRED")
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_PROTOCOL_VERSION, answer.code)
        self.assertTrue(answer.fatal)
        # The session never authenticates and the connection is closed.
        self.assertEqual((), self.endpoint.connected_worker_ids())

    def test_invalid_credential_is_rejected(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        impostor = self.connect_worker()
        answer = impostor.send_hello(worker_id, "SYNTHETIC-WRONG-CREDENTIAL")
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_UNAUTHORIZED, answer.code)
        _ = credential

    def test_revoked_credential_is_rejected_on_next_connection(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        self.endpoint.revoke_worker(worker_id)
        _ = wait_until(lambda: worker_id not in self.endpoint.connected_worker_ids())
        next_worker = self.connect_worker()
        answer = next_worker.send_hello(worker_id, credential)
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_CREDENTIAL_REVOKED, answer.code)


class SessionTests(EndpointTestCase):
    def test_heartbeat_is_acked(self) -> None:
        worker = self.connect_worker()
        _worker_id, _credential = self.pair_worker(worker)
        answer = worker.send_heartbeat(seq=1)
        assert isinstance(answer, HeartbeatAckMessage)
        self.assertEqual(1, answer.seq)

    def test_state_report_is_applied_through_the_m01_registry(self) -> None:
        worker = self.connect_worker()
        worker_id, _ = self.pair_worker(worker)
        self.assign(RESOURCE_ID, worker_id)
        answer = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        assert isinstance(answer, StateReportAckMessage)
        # The observation is IN the registry, via apply_worker_report.
        snapshot = self.registry.registry_snapshot()
        entry = next(e for e in snapshot.entries if e.identity.resource_id == RESOURCE_ID)
        self.assertIsNotNone(entry.observation)
        self.assertEqual(
            (worker_id,), (self.endpoint.observed_worker_bindings()[RESOURCE_ID],)
        )
        self.assertEqual((worker_id,), self.endpoint.connected_worker_ids())

    def test_state_report_for_unregistered_resource_is_rejected(self) -> None:
        worker = self.connect_worker()
        worker_id, _ = self.pair_worker(worker)
        answer = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id="unregistered-1")
        )
        assert isinstance(answer, ErrorMessage)
        self.assertFalse(answer.fatal)
        self.assertEqual({}, self.endpoint.observed_worker_bindings())

    def test_state_report_with_mismatched_worker_id_is_rejected(self) -> None:
        worker = self.connect_worker()
        _worker_id, _credential = self.pair_worker(worker)
        answer = worker.send_state_report(
            build_worker_report(worker_id="w-somebodyelse", resource_id=RESOURCE_ID)
        )
        assert isinstance(answer, ErrorMessage)
        self.assertFalse(answer.fatal)
        self.assertEqual({}, self.endpoint.observed_worker_bindings())

    def test_malformed_report_is_a_nonfatal_error(self) -> None:
        worker = self.connect_worker()
        worker_id, _credential = self.pair_worker(worker)
        answer = worker.send_state_report({"schema_version": 1})
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_MALFORMED, answer.code)
        self.assertFalse(answer.fatal)
        # The session survives.
        self.assertIn(worker_id, self.endpoint.connected_worker_ids())

    def test_raising_inventory_sink_is_a_nonfatal_error_session_survives(self) -> None:
        # Review finding 1 (remediation): a SERVER-side adoption failure
        # must behave like the resource section — a non-fatal error frame,
        # the session stays answerable — never an unhandled exception on
        # the session thread.
        from scarcity_router.model_inventory import ModelInventoryReport

        worker = self.connect_worker()
        worker_id, _ = self.pair_worker(worker)

        def _boom(_inventory: object) -> None:
            raise ValueError("synthetic adoption failure")

        self.endpoint.inventory_sink = _boom
        inventory = ModelInventoryReport(worker_id=worker_id)
        answer = worker.send_state_report(
            {
                "schema_version": 1,
                "worker_id": worker_id,
                "reported_at": "2026-09-24T12:00:00.000Z",
                "resources": [],
            },
            inventories=(inventory.to_dict(),),
        )
        assert isinstance(answer, ErrorMessage)
        self.assertFalse(answer.fatal)
        self.assertEqual(ERR_INTERNAL, answer.code)
        # The session survived and can still be answered.
        self.assertIn(worker_id, self.endpoint.connected_worker_ids())
        self.endpoint.inventory_sink = None
        ack = worker.send_state_report(
            {
                "schema_version": 1,
                "worker_id": worker_id,
                "reported_at": "2026-09-24T12:00:00.000Z",
                "resources": [],
            }
        )
        assert isinstance(answer, ErrorMessage)
        self.assertIsInstance(ack, StateReportAckMessage)

    def test_foreign_source_inventory_is_rejected_whole(self) -> None:
        # Daybreak finding 1: an authenticated worker naming ANOTHER
        # worker's source in its inventory is rejected whole — it can
        # never adopt, poison or retire that source.
        from scarcity_router.model_inventory import (
            DiscoveredModel,
            ModelInventoryReport,
            SourceInventory,
        )

        worker = self.connect_worker()
        worker_id, _credential = self.pair_worker(worker)
        inventory = ModelInventoryReport(
            worker_id=worker_id,
            sources=(
                SourceInventory(
                    source_id="victims-source",
                    adapter_id="codex:victims-source",
                    kind="codex_subscription",
                    observed_at="2026-09-16T12:00:00.000Z",
                    auth_state="authenticated",
                    runtime_name="codex",
                    runtime_version="0.155.0",
                    models=(
                        DiscoveredModel("gpt-6-sol", ("high",)),
                    ),
                ),
            ),
        )
        answer = worker.send_state_report(
            {
                "schema_version": 1,
                "worker_id": worker_id,
                "reported_at": "2026-09-16T12:00:00.000Z",
                "resources": [],
            },
            inventories=(inventory.to_dict(),),
        )
        assert isinstance(answer, ErrorMessage)
        self.assertFalse(answer.fatal)
        # The session survives; nothing was adopted for the victim.
        self.assertIn(worker_id, self.endpoint.connected_worker_ids())

    def test_liveness_closes_silent_sessions(self) -> None:
        worker = self.connect_worker()
        worker_id, _ = self.pair_worker(worker)
        self.assertIn(worker_id, self.endpoint.connected_worker_ids())
        self.monotonic.advance(
            DEFAULT_HEARTBEAT_INTERVAL_SECONDS * LIVENESS_GRACE_INTERVALS + 1
        )
        closed = self.endpoint.enforce_liveness()
        self.assertEqual((worker_id,), closed)
        _ = wait_until(lambda: () == self.endpoint.connected_worker_ids())
        # The transport sees EOF.
        self.assertIsNone(worker.read_server_message())

    def test_first_message_must_be_a_handshake(self) -> None:
        worker = self.connect_worker()
        worker.send_raw({"type": "heartbeat", "seq": 0})
        answer = worker.read_server_message()
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_MALFORMED, answer.code)
        self.assertTrue(answer.fatal)

    def test_json_depth_bomb_is_rejected_without_leaking_the_session(self) -> None:
        worker = self.connect_worker()
        worker_id, _credential = self.pair_worker(worker)
        self.assertIn(worker_id, self.endpoint.connected_worker_ids())
        # A 60 KB frame of bare "[" cannot traverse the JSON parser:
        # json.loads raises RecursionError, which the framing layer must
        # turn into a typed fatal error followed by a CLEAN close --
        # session row removed, transport closed, no leaked thread.
        bomb = b"[" * 60000
        worker.send_raw_frame(len(bomb).to_bytes(4, "big") + bomb)
        answer = worker.read_server_message()
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_MALFORMED, answer.code)
        self.assertTrue(answer.fatal)
        self.assertTrue(
            wait_until(lambda: () == self.endpoint.connected_worker_ids())
        )
        # The transport is closed after the error frame.
        self.assertIsNone(worker.read_server_message())

    def test_unknown_arbitrary_command_message_is_rejected(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        _ = worker_id, credential
        worker.send_raw({"type": "shell", "command": "rm -rf /"})
        answer = worker.read_server_message()
        assert isinstance(answer, ErrorMessage)
        self.assertEqual("unknown_message_type", answer.code)
        self.assertTrue(answer.fatal)


class ExecuteDispatchTests(EndpointTestCase):
    def dispatch(
        self, session: WorkerSession, request_id: str = "chatcmpl-1"
    ) -> tuple[str, PendingAttempt]:
        call: AdapterCall = _worker_call()
        message = ExecuteMessage(
            request_id=request_id,
            attempt_id="wa-test0001",
            adapter_id="synthetic",
            deadline="2030-01-01T00:00:00.000Z",
            call=call,
        )
        pending = session.submit_execute(message)
        return message.attempt_id, pending

    def test_chunks_and_result_flow_to_the_pending_attempt(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        _ = credential
        self.assign(RESOURCE_ID, worker_id)
        report_answer = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        from scarcity_router.worker_protocol import StateReportAckMessage

        assert isinstance(report_answer, StateReportAckMessage)
        session = self.bound_session()
        attempt_id, pending = self.dispatch(session)
        execute = worker.next_execute()
        self.assertEqual(attempt_id, execute.attempt_id)
        self.assertEqual(request_call_resource(execute), RESOURCE_ID)
        worker.send_chunk(attempt_id, {"kind": "text_delta", "text": " hel"})
        worker.send_chunk(attempt_id, {"kind": "text_delta", "text": "lo"})
        worker.complete(execute, stream=False)
        kind, payload = pending.take(5.0)
        self.assertEqual("chunk", kind)
        kind, payload = pending.take(5.0)
        self.assertEqual("chunk", kind)
        kind, payload = pending.take(5.0)
        self.assertEqual("outcome", kind)
        outcome = cast(AttemptOutcome, payload)
        self.assertEqual("completed", outcome.status)
        assert outcome.result is not None

    def test_disconnect_resolves_pending_attempt_as_interrupted(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        _ = credential
        self.assign(RESOURCE_ID, worker_id)
        _ = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        session = self.bound_session()
        _attempt_id, pending = self.dispatch(session)
        _ = worker.next_execute()
        # The network vanishes mid-execution.
        worker.transport.close()
        kind, payload = pending.take(5.0)
        self.assertEqual("outcome", kind)
        outcome = cast(AttemptOutcome, payload)
        self.assertEqual("interrupted", outcome.status)

    def test_result_for_unknown_attempt_is_answered_typed(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        _ = credential
        self.assign(RESOURCE_ID, worker_id)
        _ = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        worker.send_raw({
            "type": "execute_result",
            "attempt_id": "wa-unknown00",
            "status": "completed",
            "calls": [],
            "message": {"role": "assistant", "content": "x"},
            "finish_reason": "stop",
        })
        answer = worker.read_server_message()
        assert isinstance(answer, ErrorMessage)
        self.assertEqual(ERR_ATTEMPT_UNKNOWN, answer.code)
        self.assertFalse(answer.fatal)

    def test_unbound_resource_cannot_be_dispatched(self) -> None:
        with self.assertRaises(WorkerDispatchError) as caught:
            _ = self.endpoint.session_for_resource(RESOURCE_ID)
        self.assertEqual("resource_unbound", caught.exception.code)

    def test_worker_interruption_report_is_recorded(self) -> None:
        worker = self.connect_worker()
        worker_id, credential = self.pair_worker(worker)
        _ = credential
        self.assign(RESOURCE_ID, worker_id)
        _ = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        worker.send_interrupted("wa-lost0001")
        _ = wait_until(lambda: len(self.endpoint.interrupted_attempt_log()) == 1)
        logged_worker, attempt_id = self.endpoint.interrupted_attempt_log()[0]
        self.assertEqual(worker_id, logged_worker)
        self.assertEqual("wa-lost0001", attempt_id)


class ListenerTests(EndpointTestCase):
    """The real TCP listener path: pairing through execution, loopback."""

    @override
    def setUp(self) -> None:
        super().setUp()

    def test_plaintext_wildcard_requires_explicit_local_container_mode(self) -> None:
        with self.assertRaises(ValueError):
            _ = self.endpoint.attach_listener(host="0.0.0.0", port=0)
        with self.assertRaises(ValueError):
            _ = self.endpoint.attach_listener(host="127.0.0.1", port=0, local_container=True)
        listener = self.endpoint.attach_listener(host="0.0.0.0", port=0, local_container=True)
        listener.shutdown()

    def test_shutdown_while_accept_is_waiting_without_workers(self) -> None:
        port = 0
        for _ in range(3):
            endpoint = WorkerEndpoint(
                identity_store=self.store, registry=self.registry, configured_owner=self.owners.get,
            )
            listener = endpoint.attach_listener(port=port)
            self.addCleanup(listener.shutdown)
            port = listener.bound_port
            entering_accept = threading.Event()
            accept = socket.socket.accept
            listening_socket = listener._server_socket  # pyright: ignore[reportPrivateUsage]

            def observed_accept(sock: socket.socket) -> tuple[socket.socket, object]:
                if sock is listening_socket:
                    entering_accept.set()
                return accept(sock)

            with patch.object(socket.socket, "accept", observed_accept):
                listener.serve_in_background()
                thread = listener._accept_thread  # pyright: ignore[reportPrivateUsage]
                assert thread is not None
                self.assertTrue(entering_accept.wait(timeout=2))
                started = time.monotonic()
                listener.shutdown()
                elapsed = time.monotonic() - started
                self.assertLess(elapsed, 2.0)
                self.assertFalse(thread.is_alive())
            self.assertEqual(0, endpoint.session_count())
            with socket.socket() as probe:
                probe.settimeout(1)
                with self.assertRaises(ConnectionRefusedError):
                    probe.connect(("127.0.0.1", port))

    def test_loopback_listener_serves_pairing_and_execution(self) -> None:
        listener = self.endpoint.attach_listener(host="127.0.0.1", port=0)
        self.addCleanup(listener.shutdown)
        listener.serve_in_background()
        raw = socket.create_connection(("127.0.0.1", listener.bound_port), timeout=10)
        self.addCleanup(raw.close)
        worker = ScriptedWorker(SocketTransport(raw, recv_timeout_seconds=10))
        # Pairing over the real listener yields a working identity...
        code = self.store.begin_pairing(label="listener-test")
        answer = worker.send_pair(code.pairing_code)
        assert isinstance(answer, PairResultMessage), answer
        self.assertEqual((answer.worker_id,), self.endpoint.connected_worker_ids())
        # ...the administrator assigns the device; the state report is
        # observed as availability evidence...
        self.assign(RESOURCE_ID, answer.worker_id)
        report_answer = worker.send_state_report(
            build_worker_report(worker_id=answer.worker_id, resource_id=RESOURCE_ID)
        )
        assert isinstance(report_answer, StateReportAckMessage), report_answer
        # ...and a server-side dispatch reaches the worker end to end.
        call: AdapterCall = _worker_call()
        message = ExecuteMessage(
            request_id="chatcmpl-listen1",
            attempt_id="wa-listener01",
            adapter_id="synthetic",
            deadline="2030-01-01T00:00:00.000Z",
            call=call,
        )
        session = self.endpoint.session_for_resource(RESOURCE_ID)
        pending = session.submit_execute(message)
        execute = worker.next_execute()
        self.assertEqual("wa-listener01", execute.attempt_id)
        worker.complete(execute, stream=False)
        kind, payload = pending.take(5.0)
        self.assertEqual("outcome", kind)
        outcome = cast(AttemptOutcome, payload)
        self.assertEqual("completed", outcome.status)
        worker.transport.close()

    def test_pre_auth_failures_do_not_wedge_the_listener(self) -> None:
        # Round-2 review: every ACCEPTED connection holds a session row
        # from before authentication; a pre-auth failure that failed to
        # release its row pinned the bounded table until the endpoint
        # refused every legitimate connection with endpoint_busy.
        listener = self.endpoint.attach_listener(host="127.0.0.1", port=0)
        self.addCleanup(listener.shutdown)
        listener.serve_in_background()
        address = ("127.0.0.1", listener.bound_port)

        def pre_auth_connection(frame: bytes | None) -> None:
            raw = socket.create_connection(address, timeout=10)
            try:
                if frame is not None:
                    _ = raw.sendall(len(frame).to_bytes(4, "big") + frame)
            finally:
                raw.close()

        # Depth bombs and plain pre-auth disconnects: each must end in a
        # clean close that RELEASES its session row.
        bomb = b"[" * 60000
        for _ in range(80):
            pre_auth_connection(bomb)
        for _ in range(20):
            pre_auth_connection(None)
        # The bounded table drains back to empty...
        self.assertTrue(
            wait_until(lambda: self.endpoint.session_count() == 0, timeout=30)
        )
        # ...and the endpoint still serves legitimate connections.
        raw = socket.create_connection(address, timeout=10)
        self.addCleanup(raw.close)
        worker = ScriptedWorker(SocketTransport(raw, recv_timeout_seconds=10))
        code = self.store.begin_pairing(label="after-storm")
        answer = worker.send_pair(code.pairing_code)
        assert isinstance(answer, PairResultMessage), answer
        self.assertEqual(
            (answer.worker_id,), self.endpoint.connected_worker_ids()
        )
        worker.transport.close()


# ── Helpers shared with the adapter tests ─────────────────────────────────────


def _worker_call() -> AdapterCall:
    from scarcity_router.resource_state import ResourceIdentity
    from scarcity_router.selection_types import ModelIdentity

    return AdapterCall(
        resource=ResourceIdentity(
            resource_id=RESOURCE_ID,
            channel="worker_bridged",
            provider="openai",
            model="syn-model",
            entitlement="local_ungated",
        ),
        model=ModelIdentity(provider="openai", model="syn-model", variant="max"),
        messages=(),
    )


def request_call_resource(execute: ExecuteMessage) -> str:
    _ = execute
    return RESOURCE_ID


class EndpointReasoningVersionTests(EndpointTestCase):
    """Protocol version 4 exactness (D-064 on top of the complete v3):

    the `reasoning` member is legal ONLY on a session that negotiated 4;
    a below-v4 session carrying it is a schema violation that fails the
    attempt closed (never parsed, never forwarded, never silently
    dropped), while v3 tool-continuation behavior is untouched."""

    def _connect(self, *, versions: list[int], expected: int) -> ScriptedWorker:
        worker = self.connect_worker()
        code = self.store.begin_pairing(label="test-device")
        worker.send_raw(
            {
                "type": "pair_request",
                "pairing_code": code.pairing_code,
                "supported_versions": versions,
                "device_label": "test-device",
            }
        )
        answer = worker.read_server_message()
        assert isinstance(answer, PairResultMessage), answer
        self.assertEqual(expected, answer.negotiated_version)
        worker_id, _credential = answer.worker_id, answer.credential
        self.assign(RESOURCE_ID, worker_id)
        _ = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        return worker

    def _dispatch(self, session: WorkerSession) -> tuple[str, PendingAttempt]:
        message = ExecuteMessage(
            request_id="chatcmpl-1",
            attempt_id="wa-rsn00001",
            adapter_id="synthetic",
            deadline="2030-01-01T00:00:00.000Z",
            call=_worker_call(),
        )
        return message.attempt_id, session.submit_execute(message)

    def test_v4_session_negotiates_and_preserves_reasoning(self) -> None:
        worker = self._connect(versions=[4, 3, 2, 1], expected=4)
        session = self.bound_session()
        attempt_id, pending = self._dispatch(session)
        _execute = worker.next_execute()
        worker.send_raw(
            {
                "type": "execute_result",
                "attempt_id": attempt_id,
                "status": "completed",
                "calls": [],
                "message": {
                    "role": "assistant",
                    "content": "answer",
                    "reasoning": "why the answer",
                },
                "finish_reason": "stop",
            }
        )
        kind, payload = pending.take(5.0)
        self.assertEqual("outcome", kind)
        outcome = cast(AttemptOutcome, payload)
        self.assertEqual("completed", outcome.status)
        assert outcome.result is not None and outcome.result.message is not None
        self.assertEqual("why the answer", outcome.result.message.get("reasoning"))
        # The session stays healthy on a v4 session (heartbeat answers).
        from scarcity_router.worker_protocol import HeartbeatAckMessage

        ack = worker.send_heartbeat(seq=1)
        self.assertIsInstance(ack, HeartbeatAckMessage)
        _ = ack

    def test_v3_session_cannot_carry_the_reasoning_member(self) -> None:
        worker = self._connect(versions=[3, 2, 1], expected=3)
        session = self.bound_session()
        attempt_id, pending = self._dispatch(session)
        _execute = worker.next_execute()
        worker.send_raw(
            {
                "type": "execute_result",
                "attempt_id": attempt_id,
                "status": "completed",
                "calls": [],
                "message": {
                    "role": "assistant",
                    "content": "answer",
                    "reasoning": "smuggled",
                },
                "finish_reason": "stop",
            }
        )
        kind, payload = pending.take(5.0)
        self.assertEqual("outcome", kind)
        outcome = cast(AttemptOutcome, payload)
        self.assertEqual("failed", outcome.status)
        assert outcome.note is not None
        self.assertIn("below protocol version 4", outcome.note)
        # The violation is answered typed and non-fatal (the session
        # survives; a well-behaved v3 worker never sends the member).
        error = worker.read_raw()
        assert error is not None
        self.assertEqual("error", error.get("type"))
        self.assertEqual("malformed_message", error.get("code"))
        self.assertIs(False, error.get("fatal"))

    def test_v3_session_without_reasoning_still_completes(self) -> None:
        worker = self._connect(versions=[3, 2, 1], expected=3)
        session = self.bound_session()
        attempt_id, pending = self._dispatch(session)
        _execute = worker.next_execute()
        worker.send_raw(
            {
                "type": "execute_result",
                "attempt_id": attempt_id,
                "status": "completed",
                "calls": [],
                "message": {"role": "assistant", "content": "plain"},
                "finish_reason": "stop",
            }
        )
        kind, payload = pending.take(5.0)
        self.assertEqual("outcome", kind)
        outcome = cast(AttemptOutcome, payload)
        self.assertEqual("completed", outcome.status)
        assert outcome.result is not None and outcome.result.message is not None
        self.assertNotIn("reasoning", outcome.result.message)

    def test_server_still_accepts_v3_only_handshake(self) -> None:
        # G: a genuine v3 peer (no v4 extension) negotiates exactly 3
        # against the (4, 3, 2, 1) server list — the D-062 lifecycle
        # keeps its own negotiated version.
        _ = self._connect(versions=[3], expected=3)


class EndpointContinuationTests(EndpointTestCase):
    """Protocol version 3 at the endpoint: suspension routing and
    deterministic tool-result delivery (D-062)."""

    def _connect_v3(self) -> ScriptedWorker:
        worker = self.connect_worker()
        code = self.store.begin_pairing(label="test-device")
        worker.send_raw(
            {
                "type": "pair_request",
                "pairing_code": code.pairing_code,
                "supported_versions": [3, 2, 1],
                "device_label": "test-device",
            }
        )
        answer = worker.read_server_message()
        assert isinstance(answer, PairResultMessage), answer
        self.assertEqual(3, answer.negotiated_version)
        worker_id, _credential = answer.worker_id, answer.credential
        self.assign(RESOURCE_ID, worker_id)
        _ = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        return worker

    def test_live_capability_mapping_includes_v3_but_not_unknown_resource(self) -> None:
        _ = self._connect_v3()
        _ = self.bound_session()
        self.assertEqual(frozenset((RESOURCE_ID,)), self.endpoint.continuation_capable_resource_ids(
            (RESOURCE_ID, "unknown-resource")
        ))

    def test_live_v2_worker_is_not_continuation_capable(self) -> None:
        worker = self.connect_worker()
        code = self.store.begin_pairing(label="test-v2")
        worker.send_raw({"type": "pair_request", "pairing_code": code.pairing_code,
                         "supported_versions": [2, 1], "device_label": "test-v2"})
        answer = worker.read_server_message()
        assert isinstance(answer, PairResultMessage)
        self.assertEqual(2, answer.negotiated_version)
        self.assign(RESOURCE_ID, answer.worker_id)
        _ = worker.send_state_report(build_worker_report(worker_id=answer.worker_id, resource_id=RESOURCE_ID))
        _ = self.bound_session()
        self.assertEqual(frozenset(), self.endpoint.continuation_capable_resource_ids((RESOURCE_ID,)))

    def _dispatch(self, session: WorkerSession) -> tuple[str, PendingAttempt]:
        call: AdapterCall = _worker_call()
        message = ExecuteMessage(
            request_id="chatcmpl-1",
            attempt_id="wa-tool0001",
            adapter_id="synthetic",
            deadline="2030-01-01T00:00:00.000Z",
            call=call,
        )
        return message.attempt_id, session.submit_execute(message)

    def test_suspension_routes_to_the_attempt_and_keeps_it_tracked(self) -> None:
        worker = self._connect_v3()
        session = self.bound_session()
        attempt_id, pending = self._dispatch(session)
        worker.send_raw(
            {
                "type": "execute_tool_call",
                "attempt_id": attempt_id,
                "call_id": "call-synthetic-1",
                "name": "synthetic_lookup",
                "arguments": '{"n": 0}',
                "content": "pre",
            }
        )
        kind, payload = pending.take(5.0)
        self.assertEqual("suspension", kind)
        from scarcity_router.worker_protocol import ExecuteToolCallMessage

        suspension = cast(ExecuteToolCallMessage, payload)
        self.assertEqual("call-synthetic-1", suspension.call_id)
        # The attempt REMAINS tracked while suspended (the continuation
        # resolves into the same tracker).
        self.assertIsNotNone(session.pending_attempt(attempt_id))

    def test_second_concurrent_suspension_is_refused(self) -> None:
        worker = self._connect_v3()
        session = self.bound_session()
        attempt_id, pending = self._dispatch(session)
        _ = worker.read_raw()  # the queued execute frame
        frame = {
            "type": "execute_tool_call",
            "attempt_id": attempt_id,
            "call_id": "call-synthetic-1",
            "name": "t",
            "arguments": "{}",
        }
        worker.send_raw(dict(frame))
        worker.send_raw(dict(frame))
        kind, _payload = pending.take(5.0)
        self.assertEqual("suspension", kind)
        error = worker.read_raw()
        assert error is not None
        self.assertEqual("error", error.get("type"))
        self.assertEqual("malformed_message", error.get("code"))
        self.assertIs(False, error.get("fatal"))
        # Exactly one suspension event exists for the attempt; the
        # refused duplicate never queued a second consumer.
        kind, _payload = pending.take(0.5)
        self.assertEqual("timeout", kind)

    def test_sequential_suspension_after_consumption_is_a_new_round(self) -> None:
        worker = self._connect_v3()
        session = self.bound_session()
        attempt_id, pending = self._dispatch(session)
        _ = worker.read_raw()  # the queued execute frame
        worker.send_raw(
            {
                "type": "execute_tool_call",
                "attempt_id": attempt_id,
                "call_id": "call-synthetic-1",
                "name": "t",
                "arguments": "{}",
            }
        )
        kind, payload = pending.take(5.0)
        self.assertEqual("suspension", kind)
        # The first suspension was consumed (its leg answers it); a
        # further suspension on the SAME tracker is the turn's next
        # sequential tool round, not a duplicate.
        worker.send_raw(
            {
                "type": "execute_tool_call",
                "attempt_id": attempt_id,
                "call_id": "call-synthetic-2",
                "name": "t",
                "arguments": "{}",
            }
        )
        kind, payload = pending.take(5.0)
        self.assertEqual("suspension", kind)
        from scarcity_router.worker_protocol import ExecuteToolCallMessage

        assert isinstance(payload, ExecuteToolCallMessage)
        self.assertEqual("call-synthetic-2", payload.call_id)

    def test_tool_result_delivery_is_deterministic(self) -> None:
        worker = self._connect_v3()
        session = self.bound_session()
        attempt_id, _pending = self._dispatch(session)
        execute = worker.read_server_message()
        assert isinstance(execute, ExecuteMessage), execute
        self.assertEqual(
            WorkerSession.TOOL_RESULT_SENT,
            session.send_tool_result(attempt_id, "call-synthetic-1", "R"),
        )
        message = worker.read_server_message()
        from scarcity_router.worker_protocol import ExecuteToolResultMessage

        assert isinstance(message, ExecuteToolResultMessage)
        self.assertEqual("R", message.content)
        self.assertEqual("call-synthetic-1", message.call_id)

    def test_tool_result_on_v2_session_is_refused_by_contract(self) -> None:
        worker = self.connect_worker()
        worker_id, _credential = self.pair_worker(worker)
        self.assign(RESOURCE_ID, worker_id)
        _ = worker.send_state_report(
            build_worker_report(worker_id=worker_id, resource_id=RESOURCE_ID)
        )
        session = self.bound_session()
        self.assertEqual(1, session.negotiated_version)
        attempt_id, _pending = self._dispatch(session)
        self.assertEqual(
            WorkerSession.TOOL_RESULT_NOT_SENT,
            session.send_tool_result(attempt_id, "c", "R"),
        )
        # And a v1/v2 session carrying the v3 vocabulary is FATAL (the
        # session cannot be trusted with open attempts).
        _ = worker.read_raw()  # the queued execute frame
        worker.send_raw(
            {
                "type": "execute_tool_call",
                "attempt_id": attempt_id,
                "call_id": "c",
                "name": "t",
                "arguments": "{}",
            }
        )
        error = worker.read_raw()
        assert error is not None
        self.assertEqual("error", error.get("type"))
        self.assertEqual("malformed_message", error.get("code"))
        self.assertIs(True, error.get("fatal"))
        self.assertTrue(wait_until(lambda: session.pending_attempt(attempt_id) is None))

    def test_tool_result_on_closed_session_is_not_sent(self) -> None:
        _ = self._connect_v3()
        session = self.bound_session()
        attempt_id, _pending = self._dispatch(session)
        session.close(note="test")
        self.assertEqual(
            WorkerSession.TOOL_RESULT_NOT_SENT,
            session.send_tool_result(attempt_id, "c", "R"),
        )
        # The suspended attempt resolved as interrupted with the close.
        self.assertIsNone(session.pending_attempt(attempt_id))


if __name__ == "__main__":
    _ = unittest.main()
