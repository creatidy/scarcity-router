"""Codex worker-local execution adapter tests (M06, issue #91 Stage 2).

Deterministic and CI-safe: the adapter's subprocess seam is replaced with a
spawner that launches the scripted fake App Server
(``tests/codex_fake_appserver.py``); no test executes a real Codex binary,
contacts any account or consumes any quota. Every recorded expectation is
synthetic. The numbered comments map each test to the required coverage
areas of the Stage 2 implementation.
"""

from __future__ import annotations

import json
import os
import signal
import stat
import subprocess
import sys
import threading
import time
import unittest
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast, override
from unittest.mock import Mock, patch

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tests.worker_fixtures import T_NOW  # noqa: E402

from scarcity_router.gateway_adapters import (  # noqa: E402
    AdapterCall,
    AdapterMessage,
    AdapterStreamChunk,
    AdapterToolCall,
)
from scarcity_router.gateway_coordinator import GatewayApplication  # noqa: E402
from tests.gateway_fixtures import ScriptedAdapter  # noqa: E402
from scarcity_router.resource_state import ResourceIdentity  # noqa: E402
from scarcity_router.selection_types import ModelIdentity  # noqa: E402
from scarcity_router.worker_client import (  # noqa: E402
    WorkerConfigError,
    build_registry,
    build_parser,
)
from scarcity_router.worker_codex_adapter import (  # noqa: E402
    CODEX_ADAPTER_ID,
    CONTROLLED_CONFIG_NAME,
    MAX_MODEL_PAGES,
    CodexLocalAdapter,
    CodexProcess,
    CodexSession,
    CodexSpawnSpec,
    check_sandbox_availability,
    default_codex_spawner,
    discover_codex_binary,
    map_conversation,
    parse_model_listing,
    parse_token_usage,
    probe_codex_version,
    safe_error_note,
    terminate_codex_process,
    validate_structured_schema,
    verify_model_and_effort,
    source_resource_id,
)
from scarcity_router.worker_local_adapters import (  # noqa: E402
    AdapterNotAllowedError,
    LocalAdapterRegistry,
    run_allowlisted,
)

FAKE = Path(__file__).resolve().parent / "codex_fake_appserver.py"
# The pinned-binary validation requires an executable regular file.
_ = os.chmod(FAKE, 0o755)

SLUG = "gpt-5.6-sol"
EFFORT = "high"


def _canonical(moment: datetime) -> str:
    return (
        moment.astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def _future_deadline(seconds: float = 30.0) -> str:
    return _canonical(datetime.now(timezone.utc) + timedelta(seconds=seconds))


def _scenario(**kwargs: object) -> dict[str, object]:
    """A typed scenario literal (dict[str, object] despite str values)."""
    return kwargs


#: The ONLY protocol methods the adapter may ever put on the wire (the
#: documented stable surface it implements; `initialized` rides as the
#: handshake notification, the rest are client requests).
ADAPTER_ALLOWED_WIRE_METHODS: frozenset[str] = frozenset(
    {
        "initialize",
        "initialized",
        "account/read",
        "model/list",
        "thread/start",
        "thread/inject_items",
        "turn/start",
        "turn/interrupt",
    }
)

#: Forbidden surfaces that must NEVER appear on the wire in any form
#: (docs/security.md local-adapter rules; issue #91 Stage 2).
FORBIDDEN_WIRE_METHODS: tuple[str, ...] = (
    "thread/shellCommand",
    "thread/resume",
    "thread/fork",
    "thread/read",
    "thread/list",
    "thread/compact/start",
    "process/start",
    "process/write",
    "process/resize",
    "process/terminate",
    "fs/readFile",
    "fs/writeFile",
    "fs/readDirectory",
    "fs/watch",
    "item/tool/call",
    "config/value/write",
    "config/batchWrite",
    "config/read",
    "marketplace/add",
    "marketplace/remove",
    "skills/config/write",
    "externalAgentConfig/import",
    "account/login/start",
    "account/logout",
    "account/rateLimits/read",
    "account/usage/read",
    "account/rateLimitResetCredit/consume",
    "command/exec",
    "windowsSandbox/setupStart",
    "experimentalFeature/list",
)


def _resource(resource_id: str = "codex-local") -> ResourceIdentity:
    """The configured resource identity: the PHYSICAL model (D-042).

    ``codex`` is the execution surface (the adapter id), never a model —
    the resource carries the physical slug the worker's ``--codex-model``
    names, exactly as ``worker_client.build_registry`` builds it.
    """
    return ResourceIdentity(
        resource_id=resource_id,
        channel="worker_bridged",
        provider="openai",
        model=SLUG,
        entitlement="subscription_included",
    )


def _call(
    *,
    stream: bool = False,
    messages: tuple[AdapterMessage, ...] | None = None,
    response_format: dict[str, object] | None = None,
    reasoning_effort: str | None = None,
    tools: tuple[dict[str, object], ...] = (),
    tool_choice: object = None,
    resource: ResourceIdentity | None = None,
    model: ModelIdentity | None = None,
) -> AdapterCall:
    return AdapterCall(
        resource=resource if resource is not None else _resource(),
        model=(
            model
            if model is not None
            else ModelIdentity(provider="openai", model=SLUG, variant="high")
        ),
        messages=messages
        if messages is not None
        else (AdapterMessage(role="user", content="hi"),),
        stream=stream,
        response_format=response_format,
        reasoning_effort=reasoning_effort,
        tools=tools,
        tool_choice=tool_choice,
    )


def _default_scenario() -> dict[str, object]:
    return {
        "init": "ok",
        "account": "chatgpt",
        "turn": {
            "deltas": ["Hel", "lo"],
            "usage": {"last": {"inputTokens": 11, "outputTokens": 7}},
            "status": "completed",
        },
    }


class FakeCodexSpawner:
    """The injected process seam: launches the scripted fake binary."""

    def __init__(
        self,
        scenario: dict[str, object] | None = None,
        *,
        version: str = "0.155.1",
        trace_path: str | None = None,
    ) -> None:
        self.scenario: dict[str, object] = (
            scenario if scenario is not None else _default_scenario()
        )
        self.version: str = version
        self.trace_path: str | None = trace_path
        self.specs: list[CodexSpawnSpec] = []
        self.app_server_specs: list[CodexSpawnSpec] = []
        self.processes: list["subprocess.Popen[bytes]"] = []

    def __call__(self, spec: CodexSpawnSpec) -> "subprocess.Popen[bytes]":
        self.specs.append(spec)
        if list(spec.argv[1:2]) == ["--version"]:
            argv = [sys.executable, str(FAKE), "--version", self.version]
        else:
            self.app_server_specs.append(spec)
            argv = [
                sys.executable,
                str(FAKE),
                "--app-server",
                json.dumps(self.scenario),
            ]
        env = dict(spec.env)
        if self.trace_path:
            env["SR_FAKE_TRACE"] = self.trace_path
        proc = subprocess.Popen(  # noqa: S603 - test-controlled fixed argv
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            cwd=spec.cwd,
            start_new_session=True,
        )
        self.processes.append(proc)
        return proc

    def reap_all(self) -> None:
        for proc in self.processes:
            if proc.poll() is None:
                proc.kill()
            _ = proc.wait(timeout=5)
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except (OSError, ValueError):
                        pass
        self.processes.clear()

    def all_reaped(self) -> bool:
        return all(proc.poll() is not None for proc in self.processes)


def _bwrap_lookup(name: str) -> str | None:
    if name == "bwrap":
        return "/usr/bin/bwrap"
    return None


class Harness:
    """One test case's adapter + spawner + trace + temp state directory."""

    def __init__(
        self,
        scenario: dict[str, object] | None = None,
        *,
        version: str = "0.155.1",
        pinned: bool = True,
        path_lookup: Callable[[str], str | None] | None = None,
        discovery_roots: tuple[Path, ...] | None = (),
        **adapter_kwargs: float,
    ) -> None:
        self.tmp: TemporaryDirectory[str] = TemporaryDirectory()
        self.state_dir: Path = Path(self.tmp.name)
        self.trace_path: str = str(self.state_dir / "trace.jsonl")
        self.spawner: FakeCodexSpawner = FakeCodexSpawner(
            scenario, version=version, trace_path=self.trace_path
        )
        lookup = path_lookup if path_lookup is not None else _bwrap_lookup
        self.adapter: CodexLocalAdapter = CodexLocalAdapter(
            resource=_resource(),
            state_dir=self.state_dir,
            pinned_binary=FAKE if pinned else None,
            discovery_roots=discovery_roots,
            path_lookup=lookup,
            spawner=self.spawner,
            platform_name="linux",
            platform_release="6.x-generic",
            **adapter_kwargs,  # pyright: ignore[reportArgumentType] - typed keyword helper
        )

    def cleanup(self) -> None:
        self.spawner.reap_all()
        self.tmp.cleanup()

    def trace(self) -> list[dict[str, object]]:
        path = Path(self.trace_path)
        if not path.exists():
            return []
        records: list[dict[str, object]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(cast("dict[str, object]", json.loads(line)))
        return records

    def trace_methods(self) -> list[str]:
        return [
            cast("str", record["method"])
            for record in self.trace()
            if record.get("event") == "request"
        ]

    def trace_request(self, method: str) -> dict[str, object] | None:
        for record in self.trace():
            if record.get("event") == "request" and record.get("method") == method:
                return cast("dict[str, object]", record.get("params") or {})
        return None


class CodexAdapterHarness(unittest.TestCase):
    _harnesses: list[Harness]

    def __init__(self, method_name: str = "runTest") -> None:
        self._harnesses = []
        super().__init__(method_name)

    @override
    def setUp(self) -> None:
        self._harnesses = []

    @override
    def tearDown(self) -> None:
        for harness in self._harnesses:
            harness.cleanup()

    def _harness(
        self,
        scenario: dict[str, object] | None = None,
        *,
        version: str = "0.155.1",
        pinned: bool = True,
        path_lookup: Callable[[str], str | None] | None = None,
        discovery_roots: tuple[Path, ...] | None = (),
        **adapter_kwargs: object,
    ) -> Harness:
        harness = Harness(
            scenario,
            version=version,
            pinned=pinned,
            path_lookup=path_lookup,
            discovery_roots=discovery_roots,
            **adapter_kwargs,  # pyright: ignore[reportArgumentType] - typed keyword helper
        )
        self._harnesses.append(harness)
        return harness


class CodexAdapterTests(CodexAdapterHarness):
    # ── (2) version contract ───────────────────────────────────────────

    def test_supported_version_completes(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)

    def test_old_version_fails_closed_without_session(self) -> None:
        harness = self._harness(version="0.115.0")
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertEqual("version_unsupported", result.calls[0].note)
        self.assertEqual([], harness.spawner.app_server_specs)

    def test_unparseable_version_fails_closed(self) -> None:
        harness = self._harness(version="not-a-version")
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertEqual("version_unparseable", result.calls[0].note)

    def test_version_probe_requires_codex_cli_prefix(self) -> None:
        harness = self._harness(version="banana")
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("version_unparseable", result.calls[0].note)

    # ── (3)+(4) controlled home + isolation posture ────────────────────

    def test_controlled_home_created_with_minimal_config(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        home = harness.state_dir / "codex" / "codex-home"
        self.assertTrue(home.is_dir())
        mode = stat.S_IMODE(home.stat().st_mode)
        self.assertEqual(0o700, mode)
        config = home / CONTROLLED_CONFIG_NAME
        self.assertTrue(config.is_file())
        content = config.read_text(encoding="utf-8")
        self.assertNotIn("mcp_servers", content)
        # The scratch working directory is cleaned up after the call.
        scratch_root = harness.state_dir / "codex" / "scratch"
        self.assertEqual([], list(scratch_root.iterdir()))

    def test_isolation_spec_is_adapter_owned(self) -> None:
        harness = self._harness()
        _ = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual(1, len(harness.spawner.app_server_specs))
        spec = harness.spawner.app_server_specs[0]
        self.assertEqual((str(FAKE), "app-server"), spec.argv)
        # Minimal env only: no worker environment inheritance.
        self.assertEqual(
            {"PATH", "HOME", "CODEX_HOME"}, set(spec.env.keys()) - {"SR_FAKE_TRACE"}
        )
        home = harness.state_dir / "codex" / "codex-home"
        self.assertEqual(str(home), spec.env["CODEX_HOME"])
        self.assertTrue(spec.cwd.startswith(str(harness.state_dir / "codex" / "scratch")))

    def test_isolation_parameters_in_protocol_requests(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(reasoning_effort=EFFORT),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        thread_params = harness.trace_request("thread/start")
        assert thread_params is not None
        self.assertEqual(True, thread_params.get("ephemeral"))
        self.assertEqual("never", thread_params.get("approvalPolicy"))
        self.assertEqual("workspace-write", thread_params.get("sandbox"))
        turn_params = harness.trace_request("turn/start")
        assert turn_params is not None
        policy = cast("dict[str, object]", turn_params["sandboxPolicy"])
        self.assertEqual("workspaceWrite", policy.get("type"))
        self.assertEqual(False, policy.get("networkAccess"))
        self.assertEqual([turn_params.get("cwd")], policy.get("writableRoots"))
        # The dangerous mode is never sent anywhere.
        rendered = json.dumps(harness.trace())
        self.assertNotIn("dangerFullAccess", rendered)
        self.assertNotIn("dynamicTools", rendered)

    # ── (1) discovery paths ────────────────────────────────────────────

    def test_discovery_prefers_the_pinned_binary(self) -> None:
        harness = self._harness(pinned=True, path_lookup=_bwrap_lookup)
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        spec = harness.spawner.app_server_specs[0]
        self.assertEqual(str(FAKE), spec.argv[0])

    def test_discovery_falls_back_to_path_lookup(self) -> None:
        def lookup(name: str) -> str | None:
            if name == "codex":
                return str(FAKE)
            if name == "bwrap":
                return "/usr/bin/bwrap"
            return None

        harness = self._harness(pinned=False, path_lookup=lookup)
        binary, reason = discover_codex_binary(
            pinned_binary=None, discovery_roots=(), path_lookup=lookup
        )
        self.assertIsNone(reason)
        assert binary is not None
        self.assertEqual("path", binary.source)
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)

    def test_discovery_supports_the_extension_layout(self) -> None:
        from scarcity_router.providers.openai_codex_acquisition import (
            platform_directory,
        )

        platform_dir = platform_directory()
        if platform_dir is None:  # pragma: no cover - platform dependent
            self.skipTest("no evidenced platform directory on this host")
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / ".vscode" / "extensions"
            ext = root / "openai.chatgpt-9.0.0-linux-x64"
            platform_bin = ext / "bin" / platform_dir
            platform_bin.mkdir(parents=True)
            binary = platform_bin / "codex"
            _ = binary.write_bytes(b"#!/bin/sh\nexit 0\n")
            _ = os.chmod(binary, 0o755)
            _ = (platform_bin / "codex-package.json").write_text(
                json.dumps(
                    {"layoutVersion": 1, "variant": "codex", "version": "0.155.1"}
                ),
                encoding="utf-8",
            )

            def lookup(name: str) -> str | None:
                if name == "bwrap":
                    return "/usr/bin/bwrap"
                return None

            harness = self._harness(
                pinned=False, path_lookup=lookup, discovery_roots=(root,)
            )
            result = harness.adapter.invoke(
                _call(),
                cancel_event=threading.Event(),
                deadline=_future_deadline(),
                emit=lambda chunk: None,
            )
            self.assertEqual("completed", result.status)

    def test_missing_installation_is_ineligible(self) -> None:
        harness = self._harness(
            pinned=False,
            path_lookup=lambda name: (
                "/usr/bin/bwrap" if name == "bwrap" else None
            ),
        )
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("source_unavailable", result.calls[0].note)

    def test_pinned_path_must_be_a_regular_non_symlink_executable(self) -> None:
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "real-codex"
            _ = target.write_bytes(b"#!/bin/sh\nexit 0\n")
            _ = os.chmod(target, 0o755)
            link = Path(tmp) / "linked-codex"
            os.symlink(target, link)
            binary, reason = discover_codex_binary(
                pinned_binary=link, discovery_roots=(), path_lookup=lambda name: None
            )
            self.assertIsNone(binary)
            self.assertEqual("pinned_binary_invalid", reason)
            binary, reason = discover_codex_binary(
                pinned_binary=target, discovery_roots=(), path_lookup=lambda name: None
            )
            self.assertIsNone(reason)
            assert binary is not None
            self.assertEqual("pinned", binary.source)

    # ── (5) auth diagnostics ───────────────────────────────────────────

    def test_missing_auth_is_ineligible_with_login_remediation(self) -> None:
        harness = self._harness(_scenario(account="none", turn={"status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertIn("auth_missing", result.calls[0].note)
        self.assertIn("codex login", result.calls[0].note)

    def test_api_key_auth_is_not_eligible_for_execution(self) -> None:
        harness = self._harness(_scenario(account="apikey", turn={"status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertIn("auth_payg_unsupported", result.calls[0].note)
        # Remediation is the official login, never token copying.
        self.assertIn("codex login", result.calls[0].note)

    def test_account_read_protocol_error_fails_closed_read_only(self) -> None:
        # The collector-only D-018 refresh is deliberately NOT extended to
        # the execution adapter: on the -32603 shape the adapter fails
        # closed to auth_unverified with the official sign-in remediation,
        # and NO refreshToken request ever appears on the wire (read-only
        # against the provider, both on dispatch and on the snapshot probe).
        for scenario in (
            _scenario(account="internal-error", turn={"status": "completed"}),
            _scenario(account="refresh-still-error", turn={"status": "completed"}),
        ):
            harness = self._harness(scenario)
            result = harness.adapter.invoke(
                _call(),
                cancel_event=threading.Event(),
                deadline=_future_deadline(),
                emit=lambda chunk: None,
            )
            self.assertEqual("failed", result.status)
            assert result.calls[0].note is not None
            self.assertIn("auth_unverified", result.calls[0].note)
            self.assertIn("codex login", result.calls[0].note)
            account_reads = [
                record
                for record in harness.trace()
                if record.get("event") == "request"
                and record.get("method") == "account/read"
            ]
            # Exactly ONE read-only account/read: no refresh, no retry.
            self.assertEqual(1, len(account_reads))
            for record in account_reads:
                params = cast(
                    "dict[str, object]", record.get("params") or {}
                )
                self.assertIsNone(params.get("refreshToken"))
            self.assertEqual(
                1, len(harness.spawner.app_server_specs)
            )

    def test_snapshot_auth_probe_is_read_only(self) -> None:
        # The periodic snapshot path walks the same gates and must likewise
        # never mutate provider state.
        harness = self._harness(
            _scenario(account="internal-error", turn={"status": "completed"})
        )
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual("unknown", snapshots[0].health.status)
        self.assertEqual(
            "telemetry_unknown", snapshots[0].health.diagnostics[0].code
        )
        account_reads = [
            record
            for record in harness.trace()
            if record.get("event") == "request"
            and record.get("method") == "account/read"
        ]
        self.assertEqual(1, len(account_reads))
        for record in account_reads:
            params = cast("dict[str, object]", record.get("params") or {})
            self.assertIsNone(params.get("refreshToken"))

    # ── codex 0.155 explicit-params contract (issue #118) ──────────────

    def test_account_read_and_first_model_list_page_carry_empty_params(self) -> None:
        # Live evidence 2026-09-24 (issue #118): codex-cli 0.155 rejects an
        # ABSENT params member on `account/read` / `model/list` with JSON-RPC
        # -32600, so the pre-repair adapter (params omitted) degraded every
        # probe to `auth_unverified`/unknown health. The wire must carry the
        # explicit empty object. Asserted against the RAW trace records —
        # `trace_request`'s `or {}` would mask absent-vs-empty.
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        account_reads = [
            record
            for record in harness.trace()
            if record.get("event") == "request"
            and record.get("method") == "account/read"
        ]
        self.assertEqual(1, len(account_reads))
        self.assertEqual({}, account_reads[0].get("params"))
        model_lists = [
            record
            for record in harness.trace()
            if record.get("event") == "request"
            and record.get("method") == "model/list"
        ]
        self.assertEqual(1, len(model_lists))
        self.assertEqual({}, model_lists[0].get("params"))

    def test_model_list_later_pages_carry_cursor_params_object(self) -> None:
        # The first page carries the explicit empty object; every later
        # page carries `{"cursor": ...}` — method-specific evidenced
        # shapes, never a global params-forcing rule.
        harness = self._harness(_scenario(modelCursorLoop=True))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertEqual("model_listing_budget_exceeded", result.calls[0].note)
        model_lists = [
            record
            for record in harness.trace()
            if record.get("event") == "request"
            and record.get("method") == "model/list"
        ]
        self.assertEqual(MAX_MODEL_PAGES, len(model_lists))
        self.assertEqual({}, model_lists[0].get("params"))
        for page_record in model_lists[1:]:
            self.assertEqual(
                {"cursor": "synthetic-next-page"}, page_record.get("params")
            )
        account_reads = [
            record
            for record in harness.trace()
            if record.get("event") == "request"
            and record.get("method") == "account/read"
        ]
        self.assertEqual(1, len(account_reads))
        self.assertEqual({}, account_reads[0].get("params"))

    def test_fake_runtime_rejects_absent_params_with_32600(self) -> None:
        # The discriminating half of the repair: the fake App Server mirrors
        # the real codex-cli 0.155 behavior and answers an ABSENT params
        # member on these methods with -32600 — so a regression back to the
        # omitted-params wire shape fails every auth/model test above
        # instead of passing silently.
        scenario = json.dumps(_default_scenario())
        proc = subprocess.Popen(  # noqa: S603 - test-controlled fixed argv
            [sys.executable, str(FAKE), "--app-server", scenario],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=None,
        )
        try:
            assert proc.stdin is not None and proc.stdout is not None
            for method in ("account/read", "model/list"):
                line = json.dumps({"id": 1, "method": method}) + "\n"
                _ = proc.stdin.write(line.encode("utf-8"))
                proc.stdin.flush()
                response = cast(
                    "dict[str, object]",
                    json.loads(cast("bytes", proc.stdout.readline()).decode("utf-8")),
                )
                self.assertEqual(1, response.get("id"))
                error = response.get("error")
                assert isinstance(error, dict)
                self.assertEqual(-32600, cast("dict[str, object]", error).get("code"))
            # And the explicit empty object is accepted again (the repair's
            # exact wire shape).
            line = json.dumps({"id": 2, "method": "account/read", "params": {}}) + "\n"
            _ = proc.stdin.write(line.encode("utf-8"))
            proc.stdin.flush()
            response = cast(
                "dict[str, object]",
                json.loads(cast("bytes", proc.stdout.readline()).decode("utf-8")),
            )
            self.assertEqual(2, response.get("id"))
            self.assertNotIn("error", response)
        finally:
            if proc.poll() is None:
                proc.kill()
            _ = proc.wait(timeout=5)
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except (OSError, ValueError):
                        pass

    # ── (6)+(19) model/effort binding ──────────────────────────────────

    def test_pinned_model_and_effort_are_sent_exactly(self) -> None:
        # Daybreak blocker 7: the selected variant IS the effort — a
        # matching explicit effort is dispatched exactly as requested.
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(reasoning_effort="high"),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        params = harness.trace_request("turn/start")
        assert params is not None
        self.assertEqual(SLUG, params.get("model"))
        self.assertEqual("high", params.get("effort"))

    def test_unconfigured_legacy_effort_is_not_inferred_from_variant(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        params = harness.trace_request("turn/start")
        assert params is not None
        self.assertIsNone(params.get("effort"))

    def test_conflicting_effort_is_rejected_before_the_turn(self) -> None:
        # Source inventory is an actual native binding, unlike opaque catalog text.
        harness = self._harness()
        adapter = CodexLocalAdapter(
            source_id="synthetic-source", state_dir=harness.state_dir,
            pinned_binary=FAKE, spawner=harness.spawner, path_lookup=_bwrap_lookup,
            platform_name="linux", platform_release="6.x-generic",
        )
        _ = adapter.observe_inventory()
        resource = replace(_resource(),
                           resource_id=source_resource_id("synthetic-source", SLUG, "high"),
                           variant="high")
        result = adapter.invoke(
            _call(reasoning_effort="low", resource=resource),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertEqual("effort_conflicts_with_pin", result.calls[0].note)
        params = harness.trace_request("turn/start")
        self.assertIsNone(params)

    def test_prerelease_upgrade_invalidates_exact_runtime_context_evidence(self) -> None:
        from scarcity_router.execution_sources import SourceRegistry
        from scarcity_router.model_inventory import ModelInventoryReport
        from scarcity_router.server_config import SourceConfig, SourceContextEvidence

        harness = self._harness(version="0.154.0-alpha.6.2")
        adapter = CodexLocalAdapter(
            source_id="synthetic-source", state_dir=harness.state_dir, pinned_binary=FAKE,
            spawner=harness.spawner, path_lookup=_bwrap_lookup, platform_name="linux", platform_release="6.x-generic",
        )
        registry = SourceRegistry()
        registry.sync_configuration((SourceConfig(
            "synthetic-source", "codex_subscription", "Synthetic", "worker-1", allowed_models=(SLUG,),
            context_evidence=(SourceContextEvidence(SLUG, "high", "0.154.0-alpha.6.2", 4096,
                "local:synthetic-prerelease", "2026-12-01T00:00:00.000Z", "2026-10-01T00:00:00.000Z"),),
        ),))
        first = adapter.observe_inventory()
        self.assertEqual("0.154.0-alpha.6.2", first.runtime_version)
        _ = registry.apply_inventory(ModelInventoryReport(worker_id="worker-1", sources=(first,)))
        high = next(item for item in registry.derived_registrations() if item.identity.variant == "high")
        self.assertEqual(4096, high.capabilities.context_limit_tokens)
        from scarcity_router.gateway_audit import ExecutedTarget
        audited = ExecutedTarget(
            resource_id=high.identity.resource_id, provider="openai", model=SLUG, variant="high",
            context_evidence_ref=high.capabilities.context_evidence_ref,
            context_evidence_runtime_version=high.capabilities.context_evidence_runtime_version,
            context_evidence_verified_at=high.capabilities.context_evidence_verified_at,
            context_evidence_valid_until=high.capabilities.context_evidence_valid_until,
            context_limit_tokens=high.capabilities.context_limit_tokens,
        )
        self.assertEqual(audited, ExecutedTarget.from_dict(audited.to_dict()))
        self.assertEqual("0.154.0-alpha.6.2", audited.context_evidence_runtime_version)
        harness.spawner.version = "0.154.0-alpha.6.3"
        second = adapter.observe_inventory()
        self.assertEqual("0.154.0-alpha.6.3", second.runtime_version)
        _ = registry.apply_inventory(ModelInventoryReport(worker_id="worker-1", sources=(second,)))
        high = next(item for item in registry.derived_registrations() if item.identity.variant == "high")
        self.assertIsNone(high.capabilities.context_limit_tokens)
        harness.spawner.version = "0.154.0-alpha.6.3 SYNTHETIC-SECRET"
        ambiguous = adapter.observe_inventory()
        self.assertEqual("", ambiguous.runtime_version)
        self.assertNotIn("SYNTHETIC-SECRET", json.dumps(ambiguous.to_dict()))
        _ = registry.apply_inventory(ModelInventoryReport(worker_id="worker-1", sources=(ambiguous,)))
        high = next(item for item in registry.derived_registrations() if item.identity.variant == "high")
        self.assertIsNone(high.capabilities.context_limit_tokens)

    def _gateway_world(
        self, effort: str | None, *, include_low: bool = False,
    ) -> tuple[GatewayApplication, ScriptedAdapter]:
        from scarcity_router.resource_state import ResourceRegistration, ResourceRegistry
        from scarcity_router.selection_types import ModelCatalog
        from tests.gateway_fixtures import (
            T_OBS, build_aliases, build_catalog, build_cells, build_registry, make_application,
        )
        identity = ModelIdentity(provider="openai", model=SLUG, variant="opaque-high")
        base = build_catalog().entries[0]
        entry = replace(base, identity=identity, reasoning_effort=effort,
                        hard_properties=replace(base.hard_properties,
                            supports_reasoning_mode=True if effort is not None else None))
        entries = (entry,)
        if include_low:
            entry = replace(entry, capabilities=replace(entry.capabilities, reasoning=replace(
                entry.capabilities.reasoning, rating=4,
                rationale="synthetic high-effort calibration",
            )))
            entries = (entry,)
            low = replace(entry,
                          identity=replace(identity, variant="opaque-low"), reasoning_effort="low",
                          capabilities=replace(entry.capabilities, reasoning=replace(
                              entry.capabilities.reasoning, rating=2,
                              rationale="synthetic low-effort calibration",
                          )))
            entries = (*entries, low)
        template = build_registry().registry_snapshot().entries[0]
        assert template.observation is not None
        registry = ResourceRegistry(clock=lambda: T_OBS)
        registry.register(ResourceRegistration(
            identity=_resource(), freshness_ttl_seconds=300, capabilities=template.capabilities,
        ))
        _ = registry.apply_snapshot(replace(template.observation, identity=_resource()))
        producer = ScriptedAdapter(channel="worker_bridged")
        application = make_application(registry=registry, adapters=(producer,), catalog=ModelCatalog(
            catalog_version=1, updated_on="2026-09-15", entries=entries,
        ), aliases=build_aliases({}), cells=tuple(
            replace(cell, model=SLUG) for cell in build_cells(include_worker=True)
            if cell.channel == "worker_bridged"
        ))
        return application, producer

    def test_gateway_opaque_identity_and_configured_effort_reach_real_codex_consumer(self) -> None:
        from tests.gateway_fixtures import CLIENT_ID, parse_chat_request
        for effort in ("high", None):
            with self.subTest(effort=effort):
                harness = self._harness()
                identity = ModelIdentity(provider="openai", model=SLUG, variant="opaque-high")
                application, producer = self._gateway_world(effort)
                for model in (SLUG, f"sr-pin:codex-local/openai/{SLUG}/opaque-high"):
                    _ = application.execute(client_id=CLIENT_ID, request=parse_chat_request({
                        "model": model, "messages": [{"role": "user", "content": "hi"}],
                    }))
                    call = producer.dispatches[-1]
                    self.assertEqual(call.model, identity)
                    self.assertEqual(call.reasoning_effort, effort)
                    result = harness.adapter.invoke(
                        call, cancel_event=threading.Event(), deadline=_future_deadline(),
                        emit=lambda chunk: None,
                    )
                    self.assertEqual(result.status, "completed")
                    params = harness.trace_request("turn/start")
                    assert params is not None
                    self.assertEqual(params.get("model"), SLUG)
                    self.assertEqual(params.get("effort"), effort)

    def test_native_alias_conflict_preserves_calibrated_profile_minima_before_turn(self) -> None:
        from scarcity_router.gateway_contracts import GatewayError
        from scarcity_router.routing_core import ClientRoutingProfile
        from scarcity_router.selection_types import (
            CapabilityMinima, HardConstraints, TaskProfileCatalog, TaskProfileDefinition, TaskRequirement,
        )
        from tests.gateway_fixtures import CLIENT_ID, audit_records, build_aliases, parse_chat_request

        harness = self._harness()
        application, producer = self._gateway_world("high", include_low=True)
        application.profiles = TaskProfileCatalog(definitions=(TaskProfileDefinition(
            profile_id="careful-quality", requirement=TaskRequirement(
                task_level="L2", capability_minima=CapabilityMinima(reasoning=4),
                hard_constraints=HardConstraints(),
            ),
        ),))
        application.aliases = build_aliases({"careful": ClientRoutingProfile(
            profile_id="careful-quality",
        )})
        with self.assertRaises(GatewayError) as caught:
            _ = application.execute(client_id=CLIENT_ID, request=parse_chat_request({
                "model": "careful", "reasoning_effort": "low",
                "messages": [{"role": "user", "content": "hi"}],
            }))
        self.assertEqual(caught.exception.code, "effort_conflicts_with_target")
        self.assertEqual(producer.dispatch_count, 0)
        audit = audit_records(application)[-1]
        assert audit.selected_target is not None
        self.assertEqual(audit.selected_target.variant, "opaque-high")
        self.assertIsNone(audit.executed_target)
        self.assertIsNone(harness.trace_request("turn/start"))
        _ = application.execute(client_id=CLIENT_ID, request=parse_chat_request({
            "model": "careful", "reasoning_effort": "high",
            "messages": [{"role": "user", "content": "hi"}],
        }))
        call = producer.dispatches[-1]
        self.assertEqual(call.model.variant, "opaque-high")
        self.assertEqual(call.reasoning_effort, "high")
        result = harness.adapter.invoke(call, cancel_event=threading.Event(),
            deadline=_future_deadline(), emit=lambda chunk: None)
        self.assertEqual(result.status, "completed")
        params = harness.trace_request("turn/start")
        assert params is not None
        self.assertEqual(params.get("effort"), "high")

    def test_unlisted_model_is_rejected_before_execution(self) -> None:
        # The runtime's own model/list is the exact-binding authority for
        # the CONFIGURED slug: the resource's physical model is selected,
        # but THIS runtime's listing does not carry it — rejected before
        # any thread/turn (the model/list handshake precedes as designed).
        harness = self._harness(
            _scenario(
                init="ok",
                account="chatgpt",
                models=[
                    {
                        "id": "gpt-5.6-other",
                        "model": "gpt-5.6-other",
                        "supportedReasoningEfforts": ["high"],
                    }
                ],
            )
        )
        self._harnesses.append(harness)
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("model_not_listed", result.calls[0].note)
        self.assertIsNone(harness.trace_request("turn/start"))

    def test_selected_model_outside_the_resource_is_rejected_before_spawn(self) -> None:
        """D-042 invariant: the resource represents ONE physical model.

        A selected identity outside it (here ``gpt-5.6-luna`` while the
        configured resource is ``gpt-5.6-sol``) is a typed rejection
        BEFORE anything runs — no thread, no turn, and no app-server
        process spawn at all. No substitution, no silent mapping.
        """
        harness = self._harness()
        self._harnesses.append(harness)
        result = harness.adapter.invoke(
            _call(
                model=ModelIdentity(
                    provider="openai", model="gpt-5.6-luna", variant="high"
                )
            ),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("model_not_served", result.calls[0].note)
        # Nothing was spawned and nothing was sent: the mismatch is a
        # configuration-shape failure, not a runtime discovery problem.
        self.assertEqual([], harness.spawner.specs)
        self.assertEqual([], harness.trace_methods())

    def test_selected_provider_outside_the_resource_is_rejected_before_spawn(
        self,
    ) -> None:
        harness = self._harness()
        self._harnesses.append(harness)
        result = harness.adapter.invoke(
            _call(
                model=ModelIdentity(provider="zai", model=SLUG, variant="high")
            ),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("model_not_served", result.calls[0].note)
        self.assertEqual([], harness.spawner.specs)

    def test_unsupported_effort_is_rejected_before_execution(self) -> None:
        harness = self._harness()
        # The selected variant IS the effort (xhigh), so the pin/effort
        # binding passes; the RUNTIME LISTING then rejects xhigh — the
        # listing remains the effort authority for bound efforts.
        result = harness.adapter.invoke(
            _call(
                reasoning_effort="xhigh",
                model=ModelIdentity(
                    provider="openai", model=SLUG, variant="xhigh"
                ),
            ),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("effort_not_supported", result.calls[0].note)
        self.assertIsNone(harness.trace_request("turn/start"))

    # ── (7) role/history mapping ───────────────────────────────────────

    def test_role_and_history_mapping_preserves_structure(self) -> None:
        harness = self._harness()
        messages = (
            AdapterMessage(role="system", content="be brief"),
            AdapterMessage(role="developer", content="use tools wisely"),
            AdapterMessage(role="user", content="first question"),
            AdapterMessage(role="assistant", content="first answer"),
            AdapterMessage(role="user", content="second question"),
        )
        result = harness.adapter.invoke(
            _call(messages=messages),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        thread_params = harness.trace_request("thread/start")
        assert thread_params is not None
        self.assertEqual("be brief", thread_params.get("baseInstructions"))
        self.assertEqual("use tools wisely", thread_params.get("developerInstructions"))
        inject = harness.trace_request("thread/inject_items")
        assert inject is not None
        items = cast("list[dict[str, object]]", inject["items"])
        self.assertEqual(2, len(items))
        self.assertEqual("user", items[0]["role"])
        content = cast("list[dict[str, object]]", items[0]["content"])
        self.assertEqual(
            ({"type": "input_text", "text": "first question"},),
            tuple(content),
        )
        self.assertEqual("assistant", items[1]["role"])
        turn_params = harness.trace_request("turn/start")
        assert turn_params is not None
        turn_input = cast("list[dict[str, object]]", turn_params["input"])
        self.assertEqual("second question", turn_input[0]["text"])

    def test_conversation_not_ending_with_user_message_is_rejected(self) -> None:
        harness = self._harness()
        messages = (
            AdapterMessage(role="user", content="hi"),
            AdapterMessage(role="assistant", content="hello"),
        )
        result = harness.adapter.invoke(
            _call(messages=messages),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual(
            "conversation_must_end_with_user_message", result.calls[0].note
        )
        self.assertEqual([], harness.spawner.specs)

    # ── (8) structured output ──────────────────────────────────────────

    def test_json_schema_maps_to_output_schema(self) -> None:
        harness = self._harness()
        schema = {"type": "object", "properties": {"answer": {"type": "string"}}}
        result = harness.adapter.invoke(
            _call(
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "answer", "schema": schema},
                }
            ),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        params = harness.trace_request("turn/start")
        assert params is not None
        self.assertEqual(schema, params.get("outputSchema"))

    def test_schema_less_json_object_is_rejected_not_dropped(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(response_format={"type": "json_object"}),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual(
            "response_format_json_object_unsupported", result.calls[0].note
        )
        self.assertEqual([], harness.spawner.specs)

    # ── (9) tool-bearing requests rejected before execution ────────────

    def test_tool_calls_are_rejected_before_any_execution(self) -> None:
        harness = self._harness()
        messages = (
            AdapterMessage(
                role="assistant",
                content=None,
                tool_calls=(
                    AdapterToolCall(id="c1", name="lookup", arguments="{}"),
                ),
            ),
            AdapterMessage(role="user", content="go"),
        )
        result = harness.adapter.invoke(
            _call(messages=messages),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("tool_messages_unsupported", result.calls[0].note)
        # Nothing was spawned at all: not even the version probe.
        self.assertEqual([], harness.spawner.specs)

    def test_explicit_tools_are_rejected_before_any_execution(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(tools=({"type": "function", "function": {"name": "f"}},)),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        # D-062: without a v3 continuation channel the tool path fails
        # closed BEFORE any execution — the tools are never silently
        # dropped and the stable surface is never experimentalized.
        self.assertEqual("failed", result.status)
        self.assertEqual("tool_bridge_protocol_unsupported", result.calls[0].note)
        self.assertEqual([], harness.spawner.specs)

    def test_max_output_tokens_is_rejected_before_any_execution(self) -> None:
        # No output-token control exists on the app-server turn contract
        # (re-evidenced 2026-09-28, issue #136): refuse-not-drop, with the
        # #136 typed reason, before anything executes. The composed path
        # normalizes/binds-rejects earlier; this is the adapter backstop.
        harness = self._harness()
        call = AdapterCall(
            resource=_resource(),
            model=ModelIdentity(provider="openai", model=SLUG, variant="codex"),
            messages=(AdapterMessage(role="user", content="hi"),),
            max_output_tokens=1024,
        )
        result = harness.adapter.invoke(
            call,
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("output_limit_unenforceable", result.calls[0].note)
        self.assertEqual([], harness.spawner.specs)

    def test_generation_params_are_rejected_before_any_execution(self) -> None:
        harness = self._harness()
        call = AdapterCall(
            resource=_resource(),
            model=ModelIdentity(provider="openai", model=SLUG, variant="codex"),
            messages=(AdapterMessage(role="user", content="hi"),),
            generation_params={"temperature": 0.5},
        )
        result = harness.adapter.invoke(
            call,
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("request_parameters_unsupported", result.calls[0].note)
        self.assertEqual([], harness.spawner.specs)

    def test_wire_methods_stay_within_the_stable_allowlist(self) -> None:
        # Across a completed call AND a cancellation (which adds the
        # interrupt), the observed wire surface is exactly the allowlisted
        # stable methods, and no forbidden method name ever appears.
        observed: set[str] = set()
        happy = self._harness()
        # A two-turn conversation exercises thread/inject_items too, so the
        # final equality below covers the ENTIRE allowlist.
        _ = happy.adapter.invoke(
            _call(
                reasoning_effort="high",
                messages=(
                    AdapterMessage(role="system", content="be brief"),
                    AdapterMessage(role="user", content="first"),
                    AdapterMessage(role="assistant", content="first answer"),
                    AdapterMessage(role="user", content="second"),
                ),
            ),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        observed.update(happy.trace_methods())
        cancelled = self._harness()
        stop = threading.Event()

        def emit(chunk: AdapterStreamChunk) -> None:
            if chunk.kind == "text_delta":
                stop.set()

        _ = cancelled.adapter.invoke(
            _call(stream=True),
            cancel_event=stop,
            deadline=_future_deadline(30.0),
            emit=emit,
        )
        observed.update(cancelled.trace_methods())
        self.assertEqual(
            frozenset(),
            observed - ADAPTER_ALLOWED_WIRE_METHODS,
            msg=f"unexpected wire methods: {sorted(observed)}",
        )
        for forbidden in FORBIDDEN_WIRE_METHODS:
            self.assertNotIn(forbidden, observed)
        # The two runs exercise the COMPLETE allowlist (the two-turn
        # conversation covers thread/inject_items; the cancellation covers
        # turn/interrupt), so the subset assertion above is load-bearing:
        # any new wire method the adapter starts sending fails here.
        self.assertEqual(ADAPTER_ALLOWED_WIRE_METHODS, observed)

    def test_model_listing_pagination_budget_fails_closed_explicitly(self) -> None:
        harness = self._harness(_scenario(modelCursorLoop=True))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        # The explicit budget reason, never a generic model_not_listed.
        self.assertEqual(
            "model_listing_budget_exceeded", result.calls[0].note
        )
        self.assertIsNone(harness.trace_request("turn/start"))
        model_lists = [
            record
            for record in harness.trace()
            if record.get("event") == "request"
            and record.get("method") == "model/list"
        ]
        self.assertEqual(10, len(model_lists))

    # ── (10) streaming ─────────────────────────────────────────────────

    def test_streaming_emits_deltas_then_final_message(self) -> None:
        harness = self._harness()
        emitted: list[str] = []
        result = harness.adapter.invoke(
            _call(stream=True),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: emitted.append(chunk.text or ""),
        )
        self.assertEqual("completed", result.status)
        self.assertEqual(["Hel", "lo"], emitted)
        assert result.message is not None
        self.assertEqual("Hello", result.message.content)
        self.assertEqual("stop", result.finish_reason)

    def test_non_streaming_call_never_emits(self) -> None:
        harness = self._harness()
        emitted: list[AdapterStreamChunk] = []
        result = harness.adapter.invoke(
            _call(stream=False),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=emitted.append,
        )
        self.assertEqual("completed", result.status)
        self.assertEqual([], emitted)

    # ── (11)+(12) protocol drift and bounded unknown events ────────────

    def test_malformed_line_fails_closed(self) -> None:
        harness = self._harness(
            _scenario(turn={"malformedFirst": True, "status": "completed"}),
        )
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("protocol_malformed", result.calls[0].note)

    def test_deeply_nested_event_fails_closed(self) -> None:
        harness = self._harness(_scenario(turn={"deepNested": True, "status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("protocol_malformed", result.calls[0].note)

    def test_duplicate_keys_fail_closed(self) -> None:
        harness = self._harness(_scenario(turn={"duplicateKeys": True, "status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("protocol_malformed", result.calls[0].note)

    def test_oversized_line_fails_closed(self) -> None:
        harness = self._harness(_scenario(turn={"oversizedLine": True, "status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("protocol_budget_exceeded", result.calls[0].note)

    def test_unknown_notifications_are_ignored_and_bounded(self) -> None:
        harness = self._harness(
            _scenario(turn={"unknownNotifications": 5, "status": "completed"})
        )
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)

    def test_unknown_notification_budget_expires_fail_closed(self) -> None:
        harness = self._harness(
            _scenario(turn={"unknownNotifications": 2000, "status": "completed"})
        )
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(60.0),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("notification_budget_exceeded", result.calls[0].note)

    def test_unknown_turn_status_fails_closed(self) -> None:
        harness = self._harness(_scenario(turn={"status": "bogus"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("turn_status_unrecognized", result.calls[0].note)

    # ── (13) usage mapping ─────────────────────────────────────────────

    def test_provider_reported_usage_is_carried_honestly(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        usage = result.calls[0].provider_reported_usage
        assert usage is not None
        self.assertEqual((11, 7), (usage.prompt_tokens, usage.completion_tokens))

    def test_absent_usage_stays_absent(self) -> None:
        harness = self._harness(_scenario(turn={"status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        self.assertIsNone(result.calls[0].provider_reported_usage)

    def test_failed_turn_maps_to_safe_note_from_documented_vocabulary(self) -> None:
        harness = self._harness(
            _scenario(turn={"status": "failed", "errorInfo": "usageLimitExceeded"}),
        )
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        assert result.calls[0].note is not None
        self.assertIn("usage limit exceeded", result.calls[0].note)
        # The free-text error body never reaches the note.
        self.assertNotIn("SYNTHETIC free text", result.calls[0].note)

    # ── (14) cancellation ──────────────────────────────────────────────

    def test_cancellation_before_start_never_spawns(self) -> None:
        harness = self._harness()
        cancel = threading.Event()
        cancel.set()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=cancel,
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("cancelled", result.status)
        self.assertEqual([], harness.spawner.specs)

    def test_mid_turn_cancellation_interrupts_and_reports_cancelled(self) -> None:
        harness = self._harness()
        cancel = threading.Event()

        def emit(chunk: AdapterStreamChunk) -> None:
            if chunk.kind == "text_delta":
                cancel.set()

        result = harness.adapter.invoke(
            _call(stream=True),
            cancel_event=cancel,
            deadline=_future_deadline(30.0),
            emit=emit,
        )
        self.assertEqual("cancelled", result.status)
        interrupt = harness.trace_request("turn/interrupt")
        assert interrupt is not None
        self.assertEqual("thr-synthetic-1", interrupt.get("threadId"))
        self.assertEqual("turn-synthetic-1", interrupt.get("turnId"))

    def test_approval_requests_are_cancelled_never_accepted(self) -> None:
        harness = self._harness(_scenario(turn={"approval": True, "status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(60.0),
            emit=lambda chunk: None,
        )
        # cancel denies AND interrupts the turn (protocol semantics), so a
        # compliant adapter can never report a completed result here.
        self.assertEqual("cancelled", result.status)
        approvals = [
            record
            for record in harness.trace()
            if record.get("event") == "approval"
        ]
        self.assertEqual(1, len(approvals))
        self.assertEqual("cancel", approvals[0].get("decision"))

    # ── (15) startup timeout and execution deadline ────────────────────

    def test_startup_timeout_fails_closed_bounded(self) -> None:
        harness = self._harness(_scenario(behavior="stall"), startup_timeout=0.5)
        started = datetime.now(timezone.utc)
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(30.0),
            emit=lambda chunk: None,
        )
        elapsed = (datetime.now(timezone.utc) - started).total_seconds()
        self.assertEqual("failed", result.status)
        self.assertEqual("protocol_timeout", result.calls[0].note)
        self.assertLess(elapsed, 15.0)

    def test_execution_deadline_interrupts_and_reports_cancelled(self) -> None:
        harness = self._harness(
            _scenario(turn={"pauseBeforeCompleted": 30.0, "status": "completed"})
        )
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(1.0),
            emit=lambda chunk: None,
        )
        self.assertEqual("cancelled", result.status)
        assert result.calls[0].note is not None
        self.assertIn("deadline", result.calls[0].note)
        self.assertIsNotNone(harness.trace_request("turn/interrupt"))

    def test_already_past_deadline_never_spawns(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_canonical(datetime.now(timezone.utc) - timedelta(seconds=1)),
            emit=lambda chunk: None,
        )
        self.assertEqual("cancelled", result.status)
        self.assertEqual([], harness.spawner.specs)

    # ── (16)+(17) process loss before/after start ──────────────────────

    def test_process_exit_before_turn_is_a_definitive_failure(self) -> None:
        harness = self._harness(_scenario(behavior="exit-after-init"))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("codex_process_lost", result.calls[0].note)
        self.assertEqual(1, len(harness.spawner.app_server_specs))

    def test_process_loss_after_turn_start_is_ambiguous(self) -> None:
        harness = self._harness(_scenario(turn={"deltas": ["par"], "exitMidTurn": True}))
        result = harness.adapter.invoke(
            _call(stream=True),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        observation = result.calls[0]
        self.assertEqual("unknown", observation.status)
        assert observation.note is not None
        self.assertIn("unknown", observation.note)

    # ── (18) no retry / single invocation ──────────────────────────────

    def test_every_outcome_uses_exactly_one_codex_invocation(self) -> None:
        scenarios = (
            _default_scenario(),
            _scenario(behavior="exit-after-init"),
            _scenario(turn={"status": "failed", "errorInfo": "sandboxError"}),
            _scenario(account="apikey"),
        )
        for scenario in scenarios:
            harness = self._harness(scenario)
            _ = harness.adapter.invoke(
                _call(),
                cancel_event=threading.Event(),
                deadline=_future_deadline(),
                emit=lambda chunk: None,
            )
            self.assertEqual(
                1, len(harness.spawner.app_server_specs), msg=str(scenario)[:60]
            )

    # ── (21) bounded stderr handling ───────────────────────────────────

    def test_stderr_is_drained_beyond_the_counting_cap_and_never_forwarded(self) -> None:
        harness = self._harness(_scenario(turn={"stderrSpam": True, "status": "completed"}))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        # A full stderr pipe must not prevent the later terminal event or
        # leak any of its contents into the result.
        self.assertEqual("completed", result.status)
        self.assertIsNone(result.calls[0].note)
        assert result.message is not None
        assert result.message.content is not None
        self.assertNotIn("SYNTHETIC-STDERR", result.message.content)

    # ── (22)+(23) allowlist and resource ownership ─────────────────────

    def test_allowlist_miss_never_invokes_the_adapter(self) -> None:
        harness = self._harness()
        registry = LocalAdapterRegistry()
        registry.register(harness.adapter)
        with self.assertRaises(AdapterNotAllowedError):
            _ = run_allowlisted(
                registry,
                adapter_id="ollama",
                call=_call(),
                cancel_event=threading.Event(),
                deadline=_future_deadline(),
                emit=lambda chunk: None,
            )
        self.assertEqual([], harness.spawner.specs)

    def test_adapter_serves_only_its_configured_resource(self) -> None:
        harness = self._harness()
        self.assertEqual(("codex-local",), harness.adapter.resource_ids)
        result = harness.adapter.invoke(
            _call(resource=_resource(resource_id="other-resource")),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("resource_not_served", result.calls[0].note)
        self.assertEqual([], harness.spawner.specs)

    # ── (24) clean shutdown, no orphans ────────────────────────────────

    def test_process_is_reaped_after_every_outcome(self) -> None:
        scenarios = (
            _default_scenario(),
            _scenario(behavior="exit-after-init"),
            _scenario(turn={"pauseBeforeCompleted": 30.0, "status": "completed"}),
        )
        for scenario in scenarios:
            harness = self._harness(scenario)
            _ = harness.adapter.invoke(
                _call(),
                cancel_event=threading.Event(),
                deadline=_future_deadline(3.0),
                emit=lambda chunk: None,
            )
            self.assertTrue(
                harness.spawner.all_reaped(), msg="child not reaped"
            )

    def test_default_spawner_terminates_and_reaps(self) -> None:
        spec = CodexSpawnSpec(
            argv=(sys.executable, "-c", "import time; time.sleep(60)"),
            env={"PATH": os.environ.get("PATH", "")},
            cwd=os.getcwd(),
        )
        proc = default_codex_spawner(spec)
        popen = cast("subprocess.Popen[bytes]", cast("object", proc))
        try:
            self.assertIsNone(popen.poll())
        finally:
            reaped = terminate_codex_process(proc)
        self.assertTrue(reaped)
        self.assertIsNotNone(popen.poll())
        for stream in (popen.stdin, popen.stdout, popen.stderr):
            if stream is not None:
                stream.close()

    def test_session_closes_stderr_while_an_inherited_writer_is_still_open(self) -> None:
        read_fd, write_fd = os.pipe()
        with os.fdopen(read_fd, "rb") as stderr, TemporaryDirectory() as tmp:
            with (Path(tmp) / "stdout").open("w+b") as stdout:
                process = Mock(stdin=None, stdout=stdout, stderr=stderr, wait=Mock(return_value=0))
                session = CodexSession(cast(CodexProcess, process), stderr_cap_bytes=1)
                session.start()
                finished: list[bool] = []
                closer = threading.Thread(target=lambda: finished.append(session.close()), daemon=True)
                try:
                    _ = os.write(write_fd, b"synthetic")
                    cutoff = time.monotonic() + 2
                    while session.stderr_bytes_seen != 1 and time.monotonic() < cutoff:
                        time.sleep(0.005)
                    self.assertEqual(1, session.stderr_bytes_seen)
                    closer.start()
                    closer.join(timeout=2)
                    self.assertEqual([True], finished)
                    self.assertTrue(stderr.closed)
                finally:
                    os.close(write_fd)
                    if closer.ident is not None:
                        closer.join(timeout=2)
                    else:
                        _ = session.close()

    @unittest.skipUnless(hasattr(os, "waitid"), "requires a waitable POSIX process group")
    def test_owned_group_cleanup_precedes_reap_of_an_exited_leader(self) -> None:
        operations = Mock()
        peek, group_signal, reap, terminate = Mock(return_value=object()), Mock(), Mock(), Mock()
        operations.attach_mock(peek, "peek")
        operations.attach_mock(group_signal, "group_signal")
        operations.attach_mock(reap, "reap")
        process = Mock(stdin=None, pid=123, wait=reap, terminate=terminate)
        with (patch.object(os, "getpgid", return_value=123),
              patch.object(os, "waitid", peek),
              patch.object(os, "killpg", group_signal)):
            self.assertTrue(terminate_codex_process(cast(CodexProcess, process)))
        self.assertEqual([
            ("peek", (os.P_PID, 123, os.WEXITED | os.WNOHANG | os.WNOWAIT), {}),
            ("group_signal", (123, signal.SIGKILL), {}),
            ("reap", (), {"timeout": 2.0}),
        ], operations.mock_calls)
        terminate.assert_not_called()

    def test_unadopted_controlled_home_fails_closed(self) -> None:
        harness = self._harness(_scenario(init="mismatch-home"))
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("failed", result.status)
        self.assertEqual(
            "controlled_home_not_adopted", result.calls[0].note
        )

    def test_version_probe_unit(self) -> None:
        with TemporaryDirectory() as tmp:
            good = Path(tmp) / "codex-good"
            _ = good.write_bytes(b"#!/bin/sh\nexit 0\n")
            _ = os.chmod(good, 0o755)
            spawner = FakeCodexSpawner(version="0.155.1")
            version, reason = probe_codex_version(good, spawner=spawner)
            self.assertIsNone(reason)
            self.assertEqual((0, 155, 1), version)
            spawner.reap_all()
            spawner = FakeCodexSpawner(version="0.115.0")
            version, reason = probe_codex_version(good, spawner=spawner)
            self.assertIsNone(version)
            self.assertEqual("version_unsupported", reason)
            spawner.reap_all()
            spawner = FakeCodexSpawner(version="banana")
            version, reason = probe_codex_version(good, spawner=spawner)
            self.assertIsNone(version)
            self.assertEqual("version_unparseable", reason)
            spawner.reap_all()

    def test_version_probe_finishes_when_stdout_writer_stays_open(self) -> None:
        read_fd, write_fd = os.pipe()
        with os.fdopen(read_fd, "rb") as stdout:
            proc = Mock(stdin=None, stdout=stdout, stderr=None)
            result: list[tuple[tuple[int, int, int] | None, str | None]] = []
            probe = threading.Thread(target=lambda: result.append(probe_codex_version(
                FAKE, spawner=lambda _: cast(CodexProcess, proc), timeout=0.05,
            )), daemon=True)
            try:
                _ = os.write(write_fd, b"codex-cli 0.155.1\n")
                with patch("scarcity_router.worker_codex_adapter.terminate_codex_process", return_value=True) as cleanup:
                    probe.start()
                    probe.join(timeout=2)
                    self.assertEqual([(None, "version_probe_failed")], result)
                    cleanup.assert_called_once_with(proc)
            finally:
                os.close(write_fd)
                if probe.ident is not None:
                    probe.join(timeout=2)

    @unittest.skipUnless(hasattr(os, "waitid"), "requires a waitable POSIX child")
    def test_version_probe_requires_child_exit_after_pipe_eof(self) -> None:
        read_fd, write_fd = os.pipe()
        with os.fdopen(read_fd, "rb") as stdout, os.fdopen(write_fd, "wb") as writer:
            _ = writer.write(b"codex-cli 0.155.1\n")
            writer.close()
            proc = Mock(stdin=None, stdout=stdout, stderr=None, pid=123)
            with (patch.object(os, "waitid", return_value=None) as observe,
                  patch("scarcity_router.worker_codex_adapter.terminate_codex_process", return_value=True) as cleanup):
                result = probe_codex_version(FAKE, spawner=lambda _: cast(CodexProcess, proc), timeout=0.1)
            self.assertEqual((None, "version_probe_failed"), result)
            observe.assert_called_with(os.P_PID, 123, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            cleanup.assert_called_once_with(proc)
            self.assertTrue(stdout.closed)

    # ── resource snapshots ─────────────────────────────────────────────

    def test_snapshot_ok_when_every_gate_passes(self) -> None:
        harness = self._harness()
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual(1, len(snapshots))
        self.assertEqual("ok", snapshots[0].health.status)
        self.assertEqual("openai", snapshots[0].identity.provider)
        self.assertEqual((), snapshots[0].quota_facts)

    def test_snapshot_unavailable_when_no_binary_exists(self) -> None:
        harness = self._harness(
            pinned=False,
            path_lookup=lambda name: (
                "/usr/bin/bwrap" if name == "bwrap" else None
            ),
        )
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual("unavailable", snapshots[0].health.status)
        self.assertEqual(
            "source_unavailable", snapshots[0].health.diagnostics[0].code
        )

    def test_snapshot_unavailable_when_version_unsupported(self) -> None:
        harness = self._harness(version="0.100.0")
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual("unsupported", snapshots[0].health.status)
        self.assertEqual(
            "unsupported_source", snapshots[0].health.diagnostics[0].code
        )

    def test_snapshot_auth_required_when_auth_is_api_key(self) -> None:
        # account.type is a STRUCTURED verdict (unlike the conflated
        # rate-limits error surface), so auth_required is honestly reachable.
        harness = self._harness(_scenario(account="apikey", turn={"status": "completed"}))
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual("auth_required", snapshots[0].health.status)
        self.assertEqual(
            "auth_required", snapshots[0].health.diagnostics[0].code
        )

    def test_snapshot_unsupported_when_sandbox_prerequisite_missing(self) -> None:
        harness = self._harness(path_lookup=lambda name: None)
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual("unsupported", snapshots[0].health.status)
        self.assertEqual(
            "unsupported_source", snapshots[0].health.diagnostics[0].code
        )

    def test_snapshot_unknown_when_auth_unverifiable(self) -> None:
        harness = self._harness(
            _scenario(account="refresh-still-error", turn={"status": "completed"})
        )
        snapshots = harness.adapter.resource_snapshots(T_NOW)
        self.assertEqual("unknown", snapshots[0].health.status)
        self.assertEqual(
            "telemetry_unknown", snapshots[0].health.diagnostics[0].code
        )


class UnitTests(unittest.TestCase):
    """Focused unit coverage of the pure mapping helpers."""

    def test_sandbox_verdicts_are_honest(self) -> None:
        self.assertIsNone(
            check_sandbox_availability(
                platform_name="linux",
                release="6.x-generic",
                path_lookup=_bwrap_lookup,
            )
        )
        self.assertEqual(
            "sandbox_prerequisite_missing",
            check_sandbox_availability(
                platform_name="linux", release="6.x-generic", path_lookup=lambda n: None
            ),
        )
        self.assertEqual(
            "wsl1_unsupported",
            check_sandbox_availability(
                platform_name="linux",
                release="4.4.0-Microsoft",
                path_lookup=_bwrap_lookup,
            ),
        )
        self.assertIsNone(
            check_sandbox_availability(
                platform_name="linux",
                release="5.15.167.4-microsoft-standard-WSL2",
                path_lookup=_bwrap_lookup,
            )
        )
        self.assertEqual(
            "platform_not_evidenced",
            check_sandbox_availability(
                platform_name="win32", release="", path_lookup=_bwrap_lookup
            ),
        )
        self.assertEqual(
            "platform_not_evidenced",
            check_sandbox_availability(
                platform_name="darwin", release="", path_lookup=_bwrap_lookup
            ),
        )

    def test_map_conversation_units(self) -> None:
        mapped = map_conversation(
            (
                AdapterMessage(role="system", content="s1"),
                AdapterMessage(role="system", content="s2"),
                AdapterMessage(role="user", content="u1"),
                AdapterMessage(role="assistant", content="a1"),
                AdapterMessage(role="user", content="u2"),
            )
        )
        self.assertEqual("s1\n\ns2", mapped.base_instructions)
        self.assertIsNone(mapped.developer_instructions)
        self.assertEqual(2, len(mapped.history_items))
        self.assertEqual("u2", mapped.turn_input)

    def test_map_conversation_refuses_reasoning_history(self) -> None:
        with self.assertRaises(Exception) as caught:
            _ = map_conversation((
                AdapterMessage(role="assistant", content="answer", reasoning="private"),
                AdapterMessage(role="user", content="next"),
            ))
        self.assertEqual("reasoning_history_unsupported", str(caught.exception))

    def test_structured_schema_bounds(self) -> None:
        schema = {"type": "object"}
        self.assertEqual(
            schema,
            validate_structured_schema(
                {"type": "json_schema", "json_schema": {"name": "n", "schema": schema}}
            ),
        )
        self.assertIsNone(validate_structured_schema({"type": "text"}))
        self.assertIsNone(validate_structured_schema(None))
        with self.assertRaises(Exception) as caught:
            _ = validate_structured_schema(
                {"type": "json_schema", "json_schema": {"schema": "not-object"}}
            )
        self.assertEqual("response_format_invalid", str(caught.exception))
        deep: dict[str, object] = {"leaf": 1}
        for _ in range(40):
            deep = {"n": deep}
        with self.assertRaises(Exception) as caught_deep:
            _ = validate_structured_schema(
                {"type": "json_schema", "json_schema": {"schema": deep}}
            )
        self.assertEqual("response_format_too_deep", str(caught_deep.exception))

    def test_parse_model_listing_and_verification(self) -> None:
        models = parse_model_listing(
            cast(
                "object",
                {
                "data": [
                    {
                        "id": "a",
                        "model": "a",
                        "supportedReasoningEfforts": [
                            {"reasoningEffort": "low"},
                            {"reasoningEffort": "high"},
                        ],
                    },
                    {"id": "b", "model": "b", "supportedReasoningEfforts": []},
                ]
                },
            )
        )
        self.assertEqual(("low", "high"), models["a"])
        self.assertIsNone(verify_model_and_effort(models, "a", "high"))
        self.assertEqual("model_not_listed", verify_model_and_effort(models, "z", None))
        self.assertEqual(
            "effort_not_supported", verify_model_and_effort(models, "b", "high")
        )
        with self.assertRaises(Exception) as caught_model:
            _ = parse_model_listing({"data": [{"model": 3}]})
        self.assertEqual("model_list_malformed", str(caught_model.exception))

    def test_parse_token_usage_honesty(self) -> None:
        usage = parse_token_usage(
            {
                "last": {"inputTokens": 5, "outputTokens": 3},
                "total": {"inputTokens": 50, "outputTokens": 30},
            }
        )
        assert usage is not None
        self.assertEqual((5, 3), (usage.prompt_tokens, usage.completion_tokens))
        self.assertIsNone(parse_token_usage({"last": None, "total": None}))
        self.assertIsNone(parse_token_usage({"total": {"inputTokens": -1}}))
        self.assertIsNone(parse_token_usage("junk"))

    def test_safe_error_note_uses_only_documented_vocabulary(self) -> None:
        self.assertEqual(
            "the codex turn failed: usage limit exceeded",
            safe_error_note(
                {"codexErrorInfo": "usageLimitExceeded", "message": "SYNTHETIC"}
            ),
        )
        self.assertEqual(
            "the codex turn failed: backend connection failed",
            safe_error_note({"codexErrorInfo": {"httpConnectionFailed": {}}}),
        )
        self.assertEqual(
            "the codex turn failed", safe_error_note({"codexErrorInfo": "mystery"})
        )
        self.assertEqual("the codex turn failed", safe_error_note("junk"))

    def test_result_never_completed_after_confirmed_cancellation(self) -> None:
        # The event loop checks cancellation again before reporting a
        # completed turn; a cancel racing the completed notification yields
        # the cancelled result.
        harness = Harness(_default_scenario())
        try:
            cancel = threading.Event()

            def emit(_chunk: AdapterStreamChunk) -> None:
                cancel.set()

            result = harness.adapter.invoke(
                _call(stream=True),
                cancel_event=cancel,
                deadline=_future_deadline(),
                emit=emit,
            )
            self.assertEqual("cancelled", result.status)
        finally:
            harness.cleanup()


class WorkerWiringTests(unittest.TestCase):
    """The M05 worker CLI composes the codex adapter from its own flags."""

    def test_allow_codex_registers_the_codex_adapter(self) -> None:
        with TemporaryDirectory() as tmp:
            registry = build_registry(
                {
                    "allow_codex": True,
                    "resource": "codex-res",
                    "codex_model": "gpt-5.6-sol",
                },
                state_dir=tmp,
            )
            assert registry is not None
            adapter = registry.resolve(CODEX_ADAPTER_ID)
            assert adapter is not None
            self.assertEqual(("codex-res",), adapter.resource_ids)

    def test_both_adapters_register_alongside(self) -> None:
        with TemporaryDirectory() as tmp:
            registry = build_registry(
                {
                    "allow_ollama": True,
                    "resource": "ollama-res",
                    "allow_codex": True,
                    "codex_resource": "codex-res",
                    "codex_model": "gpt-5.6-sol",
                },
                state_dir=tmp,
            )
            assert registry is not None
            self.assertEqual(("codex", "ollama"), registry.adapter_ids())

    def test_codex_only_accepts_the_shared_resource_flag(self) -> None:
        with TemporaryDirectory() as tmp:
            registry = build_registry(
                {
                    "allow_codex": True,
                    "resource": "shared-res",
                    "codex_model": "gpt-5.6-sol",
                },
                state_dir=tmp,
            )
            assert registry is not None
            adapter = registry.resolve(CODEX_ADAPTER_ID)
            assert adapter is not None
            self.assertEqual(("shared-res",), adapter.resource_ids)

    def test_missing_resource_fails_closed(self) -> None:
        with self.assertRaises(WorkerConfigError):
            _ = build_registry(
                {"allow_codex": True, "codex_model": "gpt-5.6-sol"}, state_dir="."
            )
        with self.assertRaises(WorkerConfigError):
            _ = build_registry(
                {
                    "allow_ollama": True,
                    "resource": "a",
                    "allow_codex": True,
                    "codex_model": "gpt-5.6-sol",
                },
                state_dir=".",
            )

    def test_missing_codex_model_fails_closed(self) -> None:
        """D-042: the physical model slug is REQUIRED configuration.

        ``codex`` is the execution surface; the resource identity must
        name a physical model, and the worker never guesses one from the
        installed runtime, the account state or model/list's default.
        """
        with self.assertRaises(WorkerConfigError):
            _ = build_registry(
                {"allow_codex": True, "resource": "codex-res"}, state_dir="."
            )
        with self.assertRaises(WorkerConfigError):
            _ = build_registry(
                {"allow_codex": True, "resource": "codex-res", "codex_model": ""},
                state_dir=".",
            )

    def test_codex_model_becomes_the_resource_identity(self) -> None:
        """The configured slug IS the resource's physical model identity."""
        with TemporaryDirectory() as tmp:
            registry = build_registry(
                {
                    "allow_codex": True,
                    "resource": "codex-res",
                    "codex_model": "gpt-5.6-sol",
                },
                state_dir=tmp,
            )
            assert registry is not None
            adapter = registry.resolve(CODEX_ADAPTER_ID)
            assert adapter is not None
            assert isinstance(adapter, CodexLocalAdapter)
            identity = adapter.resource
            self.assertEqual("openai", identity.provider)
            self.assertEqual("gpt-5.6-sol", identity.model)
            self.assertEqual("subscription_included", identity.entitlement)
            self.assertEqual("worker_bridged", identity.channel)
            self.assertIsNone(identity.variant)

    def test_codex_model_is_validated_as_a_safe_id(self) -> None:
        with TemporaryDirectory() as tmp:
            with self.assertRaises(WorkerConfigError):
                _ = build_registry(
                    {
                        "allow_codex": True,
                        "resource": "codex-res",
                        "codex_model": "../escape",
                    },
                    state_dir=tmp,
                )
            with self.assertRaises(WorkerConfigError):
                _ = build_registry(
                    {
                        "allow_codex": True,
                        "resource": "codex-res",
                        "codex_model": "GPT-5.6-SOL",
                    },
                    state_dir=tmp,
                )

    def test_flags_parse(self) -> None:
        arguments = cast(
            "dict[str, object]",
            vars(
                build_parser().parse_args(
                    [
                        "run",
                        "--allow-codex",
                        "--resource",
                        "res-1",
                        "--codex-model",
                        "gpt-5.6-sol",
                        "--codex-bin",
                        "/usr/local/bin/codex",
                    ]
                )
            ),
        )
        self.assertTrue(arguments["allow_codex"])
        self.assertEqual("gpt-5.6-sol", arguments["codex_model"])
        self.assertEqual("/usr/local/bin/codex", arguments["codex_bin"])
        self.assertFalse(bool(arguments.get("allow_ollama")))


# ── D-062: the client-tool bridge (suspended turn, harness result) ───────────


class _ScriptedBridge:
    """A deterministic :class:`ToolBridgeChannel` for adapter tests."""

    def __init__(self, results: list[str] | None = None) -> None:
        self.results: list[str] = (
            list(results) if results is not None else ["TOOL-RESULT"]
        )
        self.seen: list[tuple[str, str, str, str | None]] = []
        self.calls_made: int = 0

    def suspend(
        self,
        call_id: str,
        name: str,
        arguments: str,
        content: str | None,
    ) -> str:
        self.calls_made += 1
        self.seen.append((call_id, name, arguments, content))
        if self.results:
            return self.results.pop(0)
        raise AssertionError("the bridge ran out of scripted results")


class _BlockingBridge:
    """Suspends until the harness's cancel event fires (cancel path).

    ``arm()`` starts a watchdog that sets the cancel event once the
    adapter actually suspended (deterministically interrupting the
    pending wait).
    """

    def __init__(self, cancel_event: threading.Event) -> None:
        self._cancel_event: threading.Event = cancel_event
        self.seen: list[tuple[str, str, str, str | None]] = []

    def arm(self) -> None:
        def fire() -> None:
            while not self.seen:
                _ = self._cancel_event.wait(timeout=0.02)
            self._cancel_event.set()

        threading.Thread(target=fire, daemon=True).start()

    def suspend(
        self,
        call_id: str,
        name: str,
        arguments: str,
        content: str | None,
    ) -> str:
        self.seen.append((call_id, name, arguments, content))
        while not self._cancel_event.wait(timeout=0.02):
            pass
        from scarcity_router.worker_local_adapters import ToolBridgeCancelled

        raise ToolBridgeCancelled("cancelled while pending")


_TOOL_DECLARATION: tuple[dict[str, object], ...] = (
    {
        "type": "function",
        "function": {
            "name": "synthetic_lookup",
            "description": "synthetic",
            "parameters": {"type": "object", "properties": {}},
        },
    },
)


def _tool_scenario(**turn_extra: object) -> dict[str, object]:
    turn: dict[str, object] = {
        "dynamicTool": "synthetic_lookup",
        "deltas": ["Checking "],
        "postDeltas": ["Done."],
        "usage": {"last": {"inputTokens": 11, "outputTokens": 7}},
        "status": "completed",
    }
    turn.update(turn_extra)
    return {"init": "ok", "account": "chatgpt", "turn": turn}


class CodexToolBridgeTests(CodexAdapterHarness):
    """The D-062 suspension round trip at the adapter edge (fake server)."""

    def test_suspension_relays_and_answers_with_the_owner_mapping(self) -> None:
        """D-062 pt 6 (OWNER DECISION): the full round trip — the
        harness result is answered onto the ORIGINAL callId as
        ``success: true`` with the verbatim text as one inputText item,
        and the SAME turn continues to its terminal answer."""
        harness = self._harness(_tool_scenario())
        bridge = _ScriptedBridge()
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=bridge,
        )
        self.assertEqual("completed", result.status)
        assert result.message is not None
        # The resumed turn's message carries only post-suspension text;
        # the pre-tool text left with the suspension content.
        self.assertEqual("Done.", result.message.content)
        self.assertEqual(
            [("call-synthetic-1", "synthetic_lookup", '{"n": 0}', "Checking ")],
            bridge.seen,
        )
        # The evidenced wire behavior, pinned from the trace: the
        # experimental capability opted in for THIS session only, the
        # verbatim dynamicTools declaration, and the harness result
        # answered onto the ORIGINAL callId with the owner-approved
        # mapping shape.
        inits = [
            record
            for record in harness.trace()
            if record.get("event") == "initialize"
        ]
        self.assertEqual(1, len(inits))
        self.assertIs(True, inits[0]["experimentalApi"])
        thread_params = harness.trace_request("thread/start")
        assert thread_params is not None
        declared = cast("list[dict[str, object]]", thread_params["dynamicTools"])
        self.assertEqual(
            {
                "name": "synthetic_lookup",
                "description": "synthetic",
                "parameters": {"type": "object", "properties": {}},
            },
            declared[0],
        )
        answers = [
            record
            for record in harness.trace()
            if record.get("event") == "tool_call_answer"
        ]
        self.assertEqual(1, len(answers))
        self.assertEqual("call-synthetic-1", answers[0]["callId"])
        self.assertEqual(
            {
                "success": True,
                "contentItems": [
                    {"type": "inputText", "text": "TOOL-RESULT"},
                ],
            },
            cast("dict[str, object]", answers[0]["result"]),
        )

    def test_error_like_result_text_is_forwarded_verbatim(self) -> None:
        """The compatibility rule never inspects content: text that
        LOOKS like a failure is forwarded verbatim under the SAME
        mapping and success=false is never inferred."""
        harness = self._harness(_tool_scenario())
        bridge = _ScriptedBridge(results=["ERROR: lookup failed"])
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=bridge,
        )
        self.assertEqual("completed", result.status)
        assert result.message is not None
        self.assertEqual("Done.", result.message.content)
        answers = [
            record
            for record in harness.trace()
            if record.get("event") == "tool_call_answer"
        ]
        self.assertEqual(1, len(answers))
        self.assertEqual(
            {
                "success": True,
                "contentItems": [
                    {"type": "inputText", "text": "ERROR: lookup failed"},
                ],
            },
            cast("dict[str, object]", answers[0]["result"]),
        )

    def test_two_sequential_tool_rounds_on_one_turn(self) -> None:
        harness = self._harness(_tool_scenario(dynamicToolRounds=2))
        bridge = _ScriptedBridge(results=["R1", "R2"])
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=bridge,
        )
        self.assertEqual("completed", result.status)
        assert result.message is not None
        self.assertEqual("Done.", result.message.content)
        self.assertEqual(
            ["call-synthetic-1", "call-synthetic-2"],
            [call_id for call_id, _n, _a, _c in bridge.seen],
        )
        answers = [
            record
            for record in harness.trace()
            if record.get("event") == "tool_call_answer"
        ]
        texts: list[object] = []
        for answer in answers:
            result_map = cast("dict[str, object]", answer["result"])
            items = cast("list[dict[str, object]]", result_map["contentItems"])
            texts.append(items[0]["text"])
        self.assertEqual(["R1", "R2"], texts)

    def test_malformed_tool_arguments_fail_closed(self) -> None:
        harness = self._harness(
            _tool_scenario(dynamicToolMalformed="arguments-not-object")
        )
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=_ScriptedBridge(),
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("tool_call_malformed", result.calls[0].note)

    def test_undeclared_tool_request_fails_closed(self) -> None:
        harness = self._harness(_tool_scenario(dynamicToolMalformed="undeclared-tool"))
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=_ScriptedBridge(),
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("tool_call_undeclared", result.calls[0].note)

    def test_cancel_while_suspended_interrupts_and_reports_cancelled(self) -> None:
        harness = self._harness(_tool_scenario())
        cancel_event = threading.Event()
        bridge = _BlockingBridge(cancel_event)
        bridge.arm()
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=cancel_event,
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=bridge,
        )
        self.assertEqual("cancelled", result.status)
        # The pending backend turn was interrupted, never completed
        # (the result status is the contract; notifications are not
        # part of the trace vocabulary).
        self.assertIn("turn/interrupt", harness.trace_methods())
        # The suspension was published exactly once and never answered:
        answers = [
            record
            for record in harness.trace()
            if record.get("event") == "tool_call_answer"
        ]
        self.assertEqual([], answers)

    def test_runtime_without_the_experimental_gate_refuses_the_bridge(self) -> None:
        harness = self._harness(
            _tool_scenario(), version="0.155.1"
        )
        # A broken gate: the fake ignores the capability opt-in, so the
        # thread/start refusal maps to the typed pre-inference rejection.
        harness.spawner.scenario["experimentalGate"] = "broken"
        result = harness.adapter.invoke(
            _call(tools=_TOOL_DECLARATION),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=_ScriptedBridge(),
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("dynamic_tools_runtime_refused", result.calls[0].note)
        self.assertNotIn("turn/start", harness.trace_methods())

    def test_forced_tool_choice_is_rejected_before_execution(self) -> None:
        # The dynamic-tool surface has no evidenced enforcement for
        # named/required choice: refuse-not-drop BEFORE any process.
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(
                tools=_TOOL_DECLARATION,
                tool_choice={"type": "function", "function": {"name": "synthetic_lookup"}},
            ),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
            tool_bridge=_ScriptedBridge(),
        )
        self.assertEqual("failed", result.status)
        self.assertEqual("tool_choice_unsupported", result.calls[0].note)
        self.assertEqual([], harness.spawner.specs)

    def test_stable_surface_never_opts_into_the_experimental_api(self) -> None:
        harness = self._harness()
        result = harness.adapter.invoke(
            _call(),
            cancel_event=threading.Event(),
            deadline=_future_deadline(),
            emit=lambda chunk: None,
        )
        self.assertEqual("completed", result.status)
        inits = [
            record
            for record in harness.trace()
            if record.get("event") == "initialize"
        ]
        self.assertEqual(1, len(inits))
        self.assertIs(False, inits[0]["experimentalApi"])
        thread_params = harness.trace_request("thread/start")
        assert thread_params is not None
        self.assertNotIn("dynamicTools", thread_params)


if __name__ == "__main__":
    _ = unittest.main()
