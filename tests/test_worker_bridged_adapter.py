"""Worker-bridged adapter tests (M05): honest dispatch over the protocol.

Includes the end-to-end coordinator integration: a GatewayApplication
(the M03 coordinator with real routing) dispatching a pinned request
through :class:`WorkerBridgedAdapter` over the real endpoint to a
scripted worker. Disconnect ambiguity, cancellation propagation,
timeout and no-duplicate-dispatch semantics are all covered.
"""

from __future__ import annotations

import sys
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from unittest.mock import patch
from collections.abc import Callable
from pathlib import Path
from typing import cast, override

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tests.gateway_fixtures import (  # noqa: E402
    T_NOW as GATEWAY_T_NOW,
    build_cells,
    build_registry,
    make_application,
    audit_records,
)
from tests.worker_fixtures import (  # noqa: E402
    MemoryTransport,
    MutableClock,
    ScriptedWorker,
    build_worker_report,
)
from scarcity_router.gateway_adapters import (  # noqa: E402
    AdapterAmbiguousError,
    AdapterCall,
    AdapterMessage,
    AdapterPermanentError,
    AdapterReasoningHistoryUnsupported,
    AdapterResult,
    AdapterStreamChunk,
    AdapterTimeoutError,
    ClientDisconnectedError,
    ExecutionContext,
    SuspensionHandle,
    ToolSuspension,
)
from scarcity_router.gateway_coordinator import GatewayApplication  # noqa: E402
from scarcity_router.gateway_openai import ChatCompletionRequest  # noqa: E402
from scarcity_router.gateway_contracts import GatewayError  # noqa: E402
from scarcity_router.gateway_adapters import CompletionOutcome as CompletionOutcomeContract  # noqa: E402
from scarcity_router.resource_state import ResourceIdentity  # noqa: E402
from scarcity_router.selection_types import ModelIdentity  # noqa: E402
from scarcity_router.worker_bridged_adapter import (
    NowFactory,
    WorkerBridgedAdapter,
)
from scarcity_router.worker_endpoint import (
    AttemptOutcome,
    PendingAttempt,
    WorkerEndpoint,
    WorkerDispatchError,
)
from scarcity_router.worker_identity_store import WorkerIdentityStore  # noqa: E402
from scarcity_router.worker_protocol import (  # noqa: E402
    ExecuteChunkMessage,
    ExecuteToolCallMessage,
    PairResultMessage,
    StateReportAckMessage,
    ExecuteResultMessage,
    message_to_dict,
)

RESOURCE_ID = "openai-worker"
ADAPTER_ID = "synthetic"


class AdapterWorld:
    """Endpoint + bound scripted worker + the adapter under test."""

    _tmp: tempfile.TemporaryDirectory[str]
    clock: MutableClock
    store: WorkerIdentityStore
    endpoint: WorkerEndpoint
    workers: list[ScriptedWorker]
    worker: ScriptedWorker

    def __init__(self) -> None:
        tmp = tempfile.TemporaryDirectory[str]()
        self._tmp = tmp
        self.clock = MutableClock()
        self.store = WorkerIdentityStore(
            f"{tmp.name}/identity/identities.db", clock=self.clock
        )
        # Administrator-simulated ownership (configuration is the only
        # source; the world assigns each bound device explicitly).
        self.owners: dict[str, str | None] = {}
        self.endpoint = WorkerEndpoint(
            identity_store=self.store,
            registry=build_registry(with_worker=True),
            configured_owner=self.owners.get,
            heartbeat_interval_seconds=15,
        )
        self.workers = []
        self.worker = self._connect_and_bind()

    def close(self) -> None:
        self.endpoint.close_all_sessions(note="world teardown")
        for worker in self.workers:
            worker.transport.close()
        self.store.close()
        self._tmp.cleanup()

    def _connect_and_bind(self) -> ScriptedWorker:
        worker_side, server_side = MemoryTransport.pair()
        session = self.endpoint.attach_transport(server_side)
        thread = threading.Thread(target=session.run, daemon=True)
        thread.start()
        scripted = ScriptedWorker(worker_side)
        self.workers.append(scripted)
        code = self.store.begin_pairing(label="adapter-test")
        answer = scripted.send_pair(code.pairing_code)
        assert isinstance(answer, PairResultMessage), answer
        # The administrator binds this device to the world's resource
        # before its report (configuration is the only ownership source).
        self.owners[RESOURCE_ID] = answer.worker_id
        report_answer = scripted.send_state_report(
            build_worker_report(
                worker_id=answer.worker_id,
                resource_id=RESOURCE_ID,
                provider="openai",
                model="gpt-5.6-luna",
                entitlement="subscription_included",
                reported_at=GATEWAY_T_NOW,
            )
        )
        assert isinstance(report_answer, StateReportAckMessage), report_answer
        return scripted

    def reconnect(self) -> ScriptedWorker:
        """A replacement bound worker connection (network restart)."""
        return self._connect_and_bind()

    def make_adapter(
        self,
        *,
        now: NowFactory | None = None,
        poll_seconds: float = 0.05,
    ) -> WorkerBridgedAdapter:
        return WorkerBridgedAdapter(
            self.endpoint,
            resource_adapter_map={RESOURCE_ID: ADAPTER_ID},
            now=now,
            poll_seconds=poll_seconds,
        )


def make_context(
    *,
    request_id: str = "chatcmpl-test1",
    deadline: str = "2030-01-01T00:00:00.000Z",
    emit: Callable[[AdapterStreamChunk], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> ExecutionContext:
    return ExecutionContext(
        request_id=request_id,
        deadline=deadline,
        cancel_event=cancel_event if cancel_event is not None else threading.Event(),
        emit_chunk=emit,
    )


def make_call(*, stream: bool = False) -> AdapterCall:
    return AdapterCall(
        resource=ResourceIdentity(
            resource_id=RESOURCE_ID,
            channel="worker_bridged",
            provider="openai",
            model="gpt-5.6-luna",
            entitlement="subscription_included",
        ),
        model=ModelIdentity(provider="openai", model="gpt-5.6-luna", variant="max"),
        messages=(),
        stream=stream,
    )


def dispatch_in_thread(
    adapter: WorkerBridgedAdapter, context: ExecutionContext
) -> tuple[threading.Thread, dict[str, object]]:
    """Run adapter.execute on a daemon thread; capture outcome or error."""
    captured: dict[str, object] = {}

    def run() -> None:
        try:
            captured["result"] = adapter.execute(make_call(), context)
        except BaseException as exc:  # noqa: BLE001 - captured on purpose
            captured["error"] = exc

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, captured


class DispatchRun:
    """Lazy handle over a background dispatch: read AFTER join."""

    def __init__(
        self, thread: threading.Thread, captured: dict[str, object]
    ) -> None:
        self.thread: threading.Thread = thread
        self._captured: dict[str, object] = captured

    def join(self, timeout: float) -> None:
        self.thread.join(timeout=timeout)

    @property
    def alive(self) -> bool:
        return self.thread.is_alive()

    @property
    def result(self) -> AdapterResult | None:
        outcome = self._captured.get("result")
        return cast("AdapterResult | None", outcome)

    @property
    def error(self) -> BaseException | None:
        failure = self._captured.get("error")
        return cast("BaseException | None", failure)


def run_dispatch(
    adapter: WorkerBridgedAdapter, context: ExecutionContext
) -> DispatchRun:
    thread, captured = dispatch_in_thread(adapter, context)
    return DispatchRun(thread, captured)


class AdapterHappyPathTests(unittest.TestCase):
    world: AdapterWorld

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.world = cast("AdapterWorld", object())

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)

    def test_continuation_binding_survives_benign_rebuild_but_fences_owner_and_adapter(self) -> None:
        original = self.world.make_adapter().continuation_binding(RESOURCE_ID)
        self.assertIsNotNone(original)
        self.assertEqual(self.world.make_adapter().continuation_binding(RESOURCE_ID), original)
        changed_adapter = WorkerBridgedAdapter(
            self.world.endpoint, resource_adapter_map={RESOURCE_ID: "replacement"},
        )
        self.assertNotEqual(changed_adapter.continuation_binding(RESOURCE_ID), original)
        self.world.owners[RESOURCE_ID] = "replacement-owner"
        self.assertNotEqual(self.world.make_adapter().continuation_binding(RESOURCE_ID), original)
        self.world.owners[RESOURCE_ID] = None
        self.assertIsNone(self.world.make_adapter().continuation_binding(RESOURCE_ID))

    def test_execute_streams_chunks_and_completes_with_usage(self) -> None:
        adapter = self.world.make_adapter()
        chunks: list[str] = []

        def emit(chunk: AdapterStreamChunk) -> None:
            if chunk.text is not None:
                chunks.append(chunk.text)

        run = run_dispatch(adapter, make_context(emit=emit))
        execute = self.world.worker.next_execute()
        self.world.worker.complete(execute)
        run.join(10)
        self.assertFalse(run.alive)
        result = run.result
        assert result is not None
        self.assertEqual("completed", result.status)
        assert result.message is not None
        self.assertEqual("worker reply", result.message.content)
        self.assertEqual("stop", result.finish_reason)
        reported = result.calls[0].provider_reported_usage
        assert reported is not None
        self.assertEqual((5, 7), (reported.prompt_tokens, reported.completion_tokens))
        self.assertEqual(["work", "er reply"], chunks)

    def _connect_v4_worker(self) -> ScriptedWorker:
        """A worker bound to the world's resource over a negotiated
        protocol version 4 session (the harness default pairs at v1)."""
        worker_side, server_side = MemoryTransport.pair()
        session = self.world.endpoint.attach_transport(server_side)
        thread = threading.Thread(target=session.run, daemon=True)
        thread.start()
        _ = session  # the daemon session thread runs for the test's life
        scripted = ScriptedWorker(worker_side)
        self.world.workers.append(scripted)
        code = self.world.store.begin_pairing(label="adapter-test-v4")
        scripted.send_raw(
            {
                "type": "pair_request",
                "pairing_code": code.pairing_code,
                "supported_versions": [4, 3, 2, 1],
                "device_label": "adapter-test-v4",
            }
        )
        answer = scripted.read_server_message()
        assert isinstance(answer, PairResultMessage), answer
        self.assertEqual(4, answer.negotiated_version)
        self.world.owners[RESOURCE_ID] = answer.worker_id
        report_answer = scripted.send_state_report(
            build_worker_report(
                worker_id=answer.worker_id,
                resource_id=RESOURCE_ID,
                provider="openai",
                model="gpt-5.6-luna",
                entitlement="subscription_included",
                reported_at=GATEWAY_T_NOW,
            )
        )
        assert isinstance(report_answer, StateReportAckMessage), report_answer
        return scripted

    def test_v4_reasoning_chunk_and_message_reach_the_adapter(self) -> None:
        """Combined D-064 x protocol v4: a reasoning_delta chunk crosses
        the worker protocol and is re-emitted as the distinct normalized
        kind (never a text delta), and the result message's reasoning
        member survives to the coordinator — streamed and whole-message
        reasoning over ONE negotiated-v4 session."""
        worker = self._connect_v4_worker()
        adapter = self.world.make_adapter()
        kinds: list[str] = []

        def emit(chunk: AdapterStreamChunk) -> None:
            kinds.append(chunk.kind)

        run = run_dispatch(adapter, make_context(emit=emit))
        execute = worker.next_execute()
        worker.send_chunk(
            execute.attempt_id, {"kind": "reasoning_delta", "text": "thin"}
        )
        worker.send_chunk(
            execute.attempt_id, {"kind": "reasoning_delta", "text": "king"}
        )
        worker.send_chunk(
            execute.attempt_id, {"kind": "text_delta", "text": "reply"}
        )
        worker_result = ExecuteResultMessage(
            attempt_id=execute.attempt_id,
            status="completed",
            calls=(),
            message=message_to_dict(
                AdapterMessage(
                    role="assistant",
                    content="reply",
                    reasoning="thinking",
                )
            ),
            finish_reason="stop",
        )
        worker._writer.write_message(worker_result.to_payload())  # pyright: ignore[reportPrivateUsage] - fixture write end
        run.join(10)
        self.assertFalse(run.alive)
        if run.error is not None:
            self.fail(f"dispatch failed: {run.error!r}")
        result = run.result
        assert result is not None
        self.assertEqual("completed", result.status)
        assert result.message is not None
        self.assertEqual("thinking", result.message.reasoning)
        self.assertEqual("reply", result.message.content)
        # Reasoning arrives as its own kind, in order, before the text.
        self.assertEqual(
            ["reasoning_delta", "reasoning_delta", "text_delta"], kinds
        )

    def test_worker_failure_is_a_permanent_error(self) -> None:
        adapter = self.world.make_adapter()
        run = run_dispatch(adapter, make_context())
        execute = self.world.worker.next_execute()
        self.world.worker.fail(execute, "synthetic refusal")
        run.join(10)
        self.assertFalse(run.alive)
        self.assertIsInstance(run.error, AdapterPermanentError)

class AdapterDispatchRejectionTests(unittest.TestCase):
    world: AdapterWorld

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.world = cast("AdapterWorld", object())

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)

    def test_missing_adapter_configuration_is_permanent_before_dispatch(self) -> None:
        adapter = WorkerBridgedAdapter(self.world.endpoint, resource_adapter_map={})
        with self.assertRaises(AdapterPermanentError):
            _ = adapter.execute(make_call(), make_context())
        # Nothing was ever sent to the worker.
        self.assertEqual(0, self.world.worker.received_execute_count)

    def test_unsupported_worker_history_is_typed_before_dispatch(self) -> None:
        adapter = WorkerBridgedAdapter(self.world.endpoint, resource_adapter_map={RESOURCE_ID: ADAPTER_ID})
        failure = WorkerDispatchError("reasoning_history_unsupported", "private detail")
        for stream in (False, True):
            with self.subTest(stream=stream), patch.object(
                self.world.endpoint, "submit_execute_for_resource", side_effect=failure
            ), self.assertRaises(AdapterReasoningHistoryUnsupported) as caught:
                _ = adapter.execute(make_call(stream=stream), make_context())
            self.assertNotIn("private detail", str(caught.exception))
        self.assertEqual(0, self.world.worker.received_execute_count)

    def test_codex_bindings_refuse_reasoning_before_dispatch(self) -> None:
        for adapter_id in ("codex", "codex:source-1"):
            for stream in (False, True):
                with self.subTest(adapter_id=adapter_id, stream=stream):
                    adapter = WorkerBridgedAdapter(
                        self.world.endpoint, resource_adapter_map={RESOURCE_ID: adapter_id}
                    )
                    call = replace(make_call(stream=stream), messages=(
                        AdapterMessage(role="assistant", content="answer", reasoning="PRIVATE"),
                    ))
                    with patch.object(self.world.endpoint, "submit_execute_for_resource") as submit:
                        with self.assertRaises(AdapterReasoningHistoryUnsupported) as caught:
                            _ = adapter.execute(call, make_context())
                    submit.assert_not_called()
                    self.assertNotIn("PRIVATE", str(caught.exception))

    def test_worker_offline_is_permanent_before_dispatch(self) -> None:
        # A fresh endpoint with no connected worker: resource_unbound.
        endpoint = WorkerEndpoint(
            identity_store=self.world.store,
            registry=build_registry(with_worker=True),
            configured_owner=lambda _resource_id: None,
            heartbeat_interval_seconds=15,
        )
        adapter = WorkerBridgedAdapter(
            endpoint, resource_adapter_map={RESOURCE_ID: ADAPTER_ID}
        )
        with self.assertRaises(AdapterPermanentError):
            _ = adapter.execute(make_call(), make_context())


class AdapterAmbiguityTests(unittest.TestCase):
    world: AdapterWorld

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.world = cast("AdapterWorld", object())

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)

    def test_disconnect_during_execution_is_ambiguous(self) -> None:
        adapter = self.world.make_adapter()
        run = run_dispatch(adapter, make_context())
        _ = self.world.worker.next_execute()
        # The network dies after the execute was delivered.
        self.world.worker.transport.close()
        run.join(10)
        self.assertFalse(run.alive)
        self.assertIsInstance(run.error, AdapterAmbiguousError)

    def test_no_duplicate_dispatch_on_reconnect(self) -> None:
        adapter = self.world.make_adapter()
        run = run_dispatch(adapter, make_context())
        execute = self.world.worker.next_execute()
        self.world.worker.transport.close()
        run.join(10)
        self.assertIsInstance(run.error, AdapterAmbiguousError)
        # A replacement connection reports the interrupted attempt; the
        # server must NOT send the execute again.
        replacement = self.world.reconnect()
        replacement.start_reader()
        replacement.send_interrupted(execute.attempt_id)
        self.assertTrue(
            wait_until(
                lambda: len(self.world.endpoint.interrupted_attempt_log()) >= 1
            )
        )
        self.assertEqual(1, len(self.world.endpoint.interrupted_attempt_log()))
        # One execute, total, across both connections.
        total = (
            self.world.worker.received_execute_count
            + replacement.received_execute_count
        )
        self.assertEqual(1, total)

    def test_deadline_exceeded_is_a_timeout(self) -> None:
        eval_clock = MutableClock()
        adapter = self.world.make_adapter(now=eval_clock, poll_seconds=0.01)
        context = make_context(deadline="2026-09-20T12:00:30.000Z")
        run = run_dispatch(adapter, context)
        _ = self.world.worker.next_execute()
        # The coordinator's clock moves past the admission deadline.
        eval_clock.advance(seconds=120)
        run.join(10)
        self.assertFalse(run.alive)
        self.assertIsInstance(run.error, AdapterTimeoutError)


class AdapterCancellationTests(unittest.TestCase):
    world: AdapterWorld

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.world = cast("AdapterWorld", object())

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)

    def test_cancellation_propagates_and_reports_cancelled(self) -> None:
        adapter = self.world.make_adapter()
        cancel_event = threading.Event()
        context = make_context(cancel_event=cancel_event)
        worker = self.world.worker
        worker.start_reader()
        thread, captured = dispatch_in_thread(adapter, context)
        execute = worker.next_execute()
        # The client disconnects: the coordinator sets the cancel event.
        cancel_event.set()
        # The cancel notice reaches the worker...
        self.assertTrue(self.world.worker.wait_for_cancel())
        self.assertEqual([execute.attempt_id], self.world.worker.cancels)
        # ...and the worker reports the cancelled outcome honestly.
        worker.send_raw({
            "type": "execute_result",
            "attempt_id": execute.attempt_id,
            "status": "cancelled",
            "calls": [],
        })
        thread.join(timeout=5)
        self.assertFalse(thread.is_alive())
        outcome = captured.get("result")
        assert isinstance(outcome, AdapterResult)
        self.assertEqual("cancelled", outcome.status)


class AdapterSuspensionBoundTests(unittest.TestCase):
    """D-062 review round 3: a failed continuation admission (full
    gateway table) must cancel the backend AND release the adapter's
    local suspension slot — no slow leak of the bounded table."""

    world: AdapterWorld

    def __init__(self, method_name: str = "runTest") -> None:
        self.world = cast("AdapterWorld", object())
        super().__init__(method_name)

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)

    def test_failed_admit_releases_the_local_suspension_slot(self) -> None:
        from tests.worker_fixtures import MemoryTransport
        from scarcity_router.resource_state import WorkerStateReport

        # A v3 worker session (the world's default pairs at v1, and v3
        # frames are fatal there by contract).
        worker_side, server_side = MemoryTransport.pair()
        session = self.world.endpoint.attach_transport(server_side)
        thread = threading.Thread(target=session.run, daemon=True)
        thread.start()
        from tests.worker_fixtures import build_worker_report
        from scarcity_router.worker_protocol import FrameReader, FrameWriter
        reader = FrameReader(worker_side)
        writer = FrameWriter(worker_side)
        code = self.world.store.begin_pairing(label="v3-adapter-test")
        writer.write_message(
            {
                "type": "pair_request",
                "pairing_code": code.pairing_code,
                "supported_versions": [3, 2, 1],
                "device_label": "v3-adapter-test",
            }
        )
        answer = reader.read_message()
        assert answer is not None and answer.get("type") == "pair_result", answer
        worker_id = cast("str", answer["worker_id"])
        self.world.owners[RESOURCE_ID] = worker_id
        writer.write_message(
            {
                "type": "state_report",
                "report": build_worker_report(
                    worker_id=worker_id,
                    resource_id=RESOURCE_ID,
                    provider="openai",
                    model="gpt-5.6-luna",
                    entitlement="subscription_included",
                    reported_at="2026-09-15T12:00:00.000Z",
                ),
            }
        )
        ack = reader.read_message()
        assert ack is not None and ack.get("type") == "state_report_ack", ack

        adapter = self.world.make_adapter()
        # A registrar that always refuses (the gateway table is full).
        context = ExecutionContext(
            request_id="chatcmpl-bound1",
            deadline="2030-01-01T00:00:00.000Z",
            register_continuation=lambda handle, arguments: False,
        )
        run = run_dispatch(adapter, context)
        execute_frame = reader.read_message()
        assert execute_frame is not None
        assert execute_frame.get("type") == "execute", execute_frame
        attempt_id = cast("str", execute_frame["attempt_id"])
        writer.write_message(
            {
                "type": "execute_tool_call",
                "attempt_id": attempt_id,
                "call_id": "call-synthetic-1",
                "name": "t",
                "arguments": "{}",
            }
        )
        run.join(10)
        self.assertFalse(run.alive)
        self.assertIsInstance(run.error, AdapterPermanentError)
        # The local suspension table is EMPTY: the failed admit released
        # the handle, so future suspensions are not starved.
        with adapter._suspended_lock:  # pyright: ignore[reportPrivateUsage]
            self.assertEqual({}, adapter._suspended)  # pyright: ignore[reportPrivateUsage]
        # And the worker was told to cancel the suspended backend.
        cancel = reader.read_message()
        assert cancel is not None and cancel.get("type") == "cancel", cancel
        self.assertEqual(attempt_id, cancel.get("attempt_id"))
        _ = WorkerStateReport


class CoordinatorIntegrationTests(unittest.TestCase):
    """GatewayApplication -> WorkerBridgedAdapter -> endpoint -> worker."""

    world: AdapterWorld
    adapter: WorkerBridgedAdapter
    application: GatewayApplication

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.world = cast("AdapterWorld", object())
        self.adapter = cast("WorkerBridgedAdapter", object())
        self.application = cast("GatewayApplication", object())

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)
        self.adapter = self.world.make_adapter()
        self.application = make_application(
            registry=build_registry(with_worker=True),
            cells=build_cells(include_worker=True),
            adapters=[self.adapter],
        )

    def _pinned_request(self) -> ChatCompletionRequest:
        from tests.gateway_fixtures import parse_chat_request

        request: ChatCompletionRequest = parse_chat_request({
            "model": f"sr-pin:{RESOURCE_ID}/openai/gpt-5.6-luna/max",
            "messages": [{"role": "user", "content": "hello"}],
        })
        return request

    def test_codex_reasoning_rejection_reaches_client_without_dispatch(self) -> None:
        for adapter_id in ("codex", "codex:source-1"):
            for stream in (False, True):
                with self.subTest(adapter_id=adapter_id, stream=stream):
                    adapter = WorkerBridgedAdapter(
                        self.world.endpoint, resource_adapter_map={RESOURCE_ID: adapter_id}
                    )
                    application = make_application(
                        registry=build_registry(with_worker=True),
                        cells=build_cells(include_worker=True), adapters=[adapter],
                    )
                    request = replace(self._pinned_request(), stream=stream, messages=(
                        AdapterMessage(role="assistant", content="answer", reasoning="PRIVATE"),
                    ))
                    with patch.object(self.world.endpoint, "submit_execute_for_resource") as submit:
                        with self.assertRaises(GatewayError) as caught:
                            _ = application.execute(client_id="client-a", request=request)
                    submit.assert_not_called()
                    self.assertEqual("reasoning_history_unsupported", caught.exception.code)
                    self.assertEqual(400, caught.exception.http_status)
                    self.assertNotIn("PRIVATE", str(caught.exception))

    def test_pinned_request_completes_through_the_worker(self) -> None:
        request = self._pinned_request()
        captured: dict[str, object] = {}

        def run() -> None:
            captured["outcome"] = self.application.execute(
                client_id="client-a",
                request=request,  # type: ignore[arg-type]
            )

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        execute = self.world.worker.next_execute()
        self.world.worker.complete(execute, stream=False)
        thread.join(timeout=15)
        self.assertFalse(thread.is_alive())
        outcome = captured["outcome"]
        assert isinstance(outcome, CompletionOutcomeContract)
        self.assertEqual("worker reply", outcome.message.content)
        self.assertEqual("stop", outcome.finish_reason)
        self.assertIsNotNone(outcome.usage.provider_reported_usage)

    def test_worker_disconnect_is_ambiguous_and_never_retried(self) -> None:
        request = self._pinned_request()
        errors: list[GatewayError] = []

        def run() -> None:
            try:
                _ = self.application.execute(
                    client_id="client-a",
                    request=request,  # type: ignore[arg-type]
                )
            except GatewayError as exc:
                errors.append(exc)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        _ = self.world.worker.next_execute()
        self.world.worker.transport.close()
        thread.join(timeout=15)
        self.assertFalse(thread.is_alive())
        self.assertEqual(1, len(errors))
        self.assertEqual("ambiguous_execution_state", errors[0].code)
        # The audit trail records the ambiguous outcome exactly once.
        records = [r for r in audit_records(self.application) if r.selected_target]
        self.assertEqual(1, len(records))
        self.assertEqual("failed_ambiguous", records[0].result_status)
        # Exactly one execute was ever dispatched.
        self.assertEqual(1, self.world.worker.received_execute_count)

    def test_worker_rejection_is_backend_failure(self) -> None:
        request = self._pinned_request()
        errors: list[GatewayError] = []

        def run() -> None:
            try:
                _ = self.application.execute(
                    client_id="client-a",
                    request=request,  # type: ignore[arg-type]
                )
            except GatewayError as exc:
                errors.append(exc)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        execute = self.world.worker.next_execute()
        self.world.worker.fail(execute, "synthetic refusal")
        thread.join(timeout=15)
        self.assertEqual("backend_failure", errors[0].code)

    def test_client_disconnect_propagates_to_worker(self) -> None:
        from tests.gateway_fixtures import parse_chat_request

        request = parse_chat_request({
            "model": f"sr-pin:{RESOURCE_ID}/openai/gpt-5.6-luna/max",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        })
        errors: list[BaseException] = []

        def emit(_chunk: AdapterStreamChunk) -> None:
            raise ClientDisconnectedError()

        def run() -> None:
            try:
                _ = self.application.execute(
                    client_id="client-a",
                    request=request,  # type: ignore[arg-type]
                    emit_chunk=emit,
                )
            except BaseException as exc:  # noqa: BLE001 - captured
                errors.append(exc)

        self.world.worker.start_reader()
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        execute = self.world.worker.next_execute()
        # The worker streams its first chunk; the HTTP boundary then sees
        # the client is gone, which sets the cancel event through the
        # coordinator's emitter.
        self.world.worker.send_chunk(
            execute.attempt_id, {"kind": "text_delta", "text": "hel"}
        )
        self.assertTrue(self.world.worker.wait_for_cancel())
        self.assertEqual([execute.attempt_id], self.world.worker.cancels)
        self.world.worker.transport.close()
        thread.join(timeout=10)
        self.assertTrue(
            any(isinstance(e, ClientDisconnectedError) for e in errors),
            f"expected client disconnect, got {errors}",
        )


def wait_until(predicate: Callable[[], bool], timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return predicate()


class _CancelSpyAdapter(WorkerBridgedAdapter):
    """#225 seam: records best-effort cancel notices instead of sending
    them, so a test can assert exactly whether the worker was told."""

    recorded_cancels: list[tuple[str, str]]

    def __init__(self, endpoint: WorkerEndpoint) -> None:
        super().__init__(endpoint, resource_adapter_map={RESOURCE_ID: ADAPTER_ID})
        self.recorded_cancels = []

    @override
    def _send_cancel_best_effort(self, attempt_id: str, resource_id: str) -> None:
        self.recorded_cancels.append((attempt_id, resource_id))

    def seed_suspension(self, handle: SuspensionHandle) -> None:
        with self._suspended_lock:
            self._suspended[handle.continuation_token] = handle


class _SeamCancelAdapter(_CancelSpyAdapter):
    """Public seam over the protected wait loops: the public dispatch
    loop cannot reach the #225 windows deterministically (the
    top-of-loop check consumes any cancel set outside take()), so the
    deterministic coverage drives the loops directly."""

    def await_outcome(
        self,
        *,
        call: AdapterCall,
        context: ExecutionContext,
        pending: PendingAttempt,
        resource_id: str,
    ) -> AdapterResult:
        return self._await_outcome(
            call=call, context=context, pending=pending, resource_id=resource_id
        )

    def await_resume(
        self,
        handle: SuspensionHandle,
        pending: PendingAttempt,
        context: ExecutionContext,
    ) -> AdapterResult | ToolSuspension:
        return self._await_resume(handle, pending, context)


class _CancelDuringTakePending(PendingAttempt):
    """#225 path-1 seam: the cancel event is set while take() blocks and
    a chunk lands in that SAME take() call, so the top-of-loop check
    never runs. The public dispatch loop cannot reach this window
    deterministically (any cancel set outside take() is consumed by the
    top-of-loop check), hence the scripted pending object."""

    _seam_cancel_event: threading.Event
    _seam_chunk: ExecuteChunkMessage
    take_calls: int

    def __init__(
        self, cancel_event: threading.Event, chunk: ExecuteChunkMessage
    ) -> None:
        super().__init__("attempt-seam-cancel-chunk")
        self._seam_cancel_event = cancel_event
        self._seam_chunk = chunk
        self.take_calls = 0

    @override
    def take(
        self, timeout_seconds: float
    ) -> tuple[str, ExecuteChunkMessage | ExecuteToolCallMessage | AttemptOutcome | None]:
        self.take_calls += 1
        if self.take_calls == 1:
            return "timeout", None
        self._seam_cancel_event.set()
        return "chunk", self._seam_chunk


class _SuspensionPending(PendingAttempt):
    """#225 path-3 seam: one queued suspension whose streamed emission
    meets a disconnected client."""

    _seam_suspension: ExecuteToolCallMessage

    def __init__(self, suspension: ExecuteToolCallMessage) -> None:
        super().__init__(suspension.attempt_id)
        self._seam_suspension = suspension

    @override
    def take(
        self, timeout_seconds: float
    ) -> tuple[str, ExecuteChunkMessage | ExecuteToolCallMessage | AttemptOutcome | None]:
        return "suspension", self._seam_suspension


class AdapterUncoveredCancellationTests(unittest.TestCase):
    """#225 (successor of excluded #165): deterministic coverage for the
    cancellation paths outside the proven established-stream path. Every
    case asserts the worker is told to stop exactly once and the honest
    outcome is preserved."""

    world: AdapterWorld

    def __init__(self, method_name: str = "runTest") -> None:
        super().__init__(method_name)
        self.world = cast("AdapterWorld", object())

    @override
    def setUp(self) -> None:
        self.world = AdapterWorld()
        self.addCleanup(self.world.close)

    def test_chunk_after_in_take_cancel_sends_cancel_before_cancelled_return(self) -> None:
        adapter = _SeamCancelAdapter(self.world.endpoint)
        cancel_event = threading.Event()
        context = make_context(cancel_event=cancel_event)
        chunk = ExecuteChunkMessage(
            attempt_id="attempt-seam-cancel-chunk",
            chunk={"kind": "text_delta", "text": "late"},
        )
        result = adapter.await_outcome(
            call=make_call(),
            context=context,
            pending=_CancelDuringTakePending(cancel_event, chunk),
            resource_id=RESOURCE_ID,
        )
        self.assertEqual("cancelled", result.status)
        self.assertEqual(
            [("attempt-seam-cancel-chunk", RESOURCE_ID)], adapter.recorded_cancels
        )

    def test_resume_chunk_after_in_take_cancel_sends_cancel_and_drops_handle(self) -> None:
        adapter = _SeamCancelAdapter(self.world.endpoint)
        handle = SuspensionHandle(
            continuation_token="srct-seam-resume",
            attempt_id="attempt-seam-resume",
            resource_id=RESOURCE_ID,
            call_id="call-seam-1",
            tool_name="lookup",
        )
        adapter.seed_suspension(handle)
        cancel_event = threading.Event()
        context = make_context(cancel_event=cancel_event)
        chunk = ExecuteChunkMessage(
            attempt_id="attempt-seam-resume",
            chunk={"kind": "text_delta", "text": "late"},
        )
        result = adapter.await_resume(
            handle, _CancelDuringTakePending(cancel_event, chunk), context
        )
        assert isinstance(result, AdapterResult)
        self.assertEqual("cancelled", result.status)
        self.assertEqual(
            [("attempt-seam-resume", RESOURCE_ID)], adapter.recorded_cancels
        )
        self.assertIsNone(adapter.suspension_handle("srct-seam-resume"))

    def test_initial_suspension_emission_disconnect_sends_cancel(self) -> None:
        adapter = _SeamCancelAdapter(self.world.endpoint)

        def emit(_chunk: AdapterStreamChunk) -> None:
            raise ClientDisconnectedError()

        context = ExecutionContext(
            request_id="chatcmpl-seam-suspension",
            deadline="2030-01-01T00:00:00.000Z",
            emit_chunk=emit,
            register_continuation=lambda handle, arguments: True,
        )
        suspension = ExecuteToolCallMessage(
            attempt_id="attempt-seam-suspension",
            call_id="call-seam-2",
            name="lookup",
            arguments="{}",
        )
        with self.assertRaises(ClientDisconnectedError):
            _ = adapter.await_outcome(
                call=make_call(),
                context=context,
                pending=_SuspensionPending(suspension),
                resource_id=RESOURCE_ID,
            )
        self.assertEqual(
            [("attempt-seam-suspension", RESOURCE_ID)], adapter.recorded_cancels
        )

    def test_sequential_suspension_emission_disconnect_sends_cancel(self) -> None:
        adapter = _SeamCancelAdapter(self.world.endpoint)
        handle = SuspensionHandle(
            continuation_token="srct-seam-seq",
            attempt_id="attempt-seam-seq",
            resource_id=RESOURCE_ID,
            call_id="call-seam-3",
            tool_name="lookup",
        )
        adapter.seed_suspension(handle)

        def emit(_chunk: AdapterStreamChunk) -> None:
            raise ClientDisconnectedError()

        context = ExecutionContext(
            request_id="chatcmpl-seam-seq",
            deadline="2030-01-01T00:00:00.000Z",
            emit_chunk=emit,
            register_continuation=lambda handle, arguments: True,
        )
        suspension = ExecuteToolCallMessage(
            attempt_id="attempt-seam-seq",
            call_id="call-seam-4",
            name="lookup",
            arguments="{}",
        )
        with self.assertRaises(ClientDisconnectedError):
            _ = adapter.await_resume(handle, _SuspensionPending(suspension), context)
        self.assertEqual(
            [("attempt-seam-seq", RESOURCE_ID)], adapter.recorded_cancels
        )


_ = PendingAttempt

if __name__ == "__main__":
    _ = unittest.main()
