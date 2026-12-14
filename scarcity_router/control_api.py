"""The authenticated control API and administration plane (M09, issue #94).

One server component serves all four surfaces (D-041): the OpenAI-
compatible execution surface (M03), the authenticated control API (this
module), the lightweight web UI (:mod:`scarcity_router.server_ui`) and
the M05 worker-protocol endpoint. This module owns the control
plane that the execution server dispatches to:

- **Machine-interface control endpoints** ``GET /v1/status``,
  ``POST /v1/select``, ``POST /v1/simulate`` — the exact logical contract
  and paths the M08 remote bridge client
  (:mod:`scarcity_router.remote`) calls, authenticated with the D-044
  inference-client identity (``Authorization: Bearer <client key>``).
  Parsing and envelopes come from the shared
  :mod:`scarcity_router.machine_api` and application behavior from
  :func:`scarcity_router.selection_app.select_from_inputs` /
  ``simulate_from_inputs`` — no selector logic exists here.
- **Administration services and endpoints** — first-run administrator
  onboarding (no default credential exists, D-044), session
  login/logout, provider endpoint and credential administration,
  resource configuration with enable/disable, routing-profile aliases
  (validated against the task-profile catalog, D-042), client key
  issuance/revocation (SHA-256 hash storage, constant-time comparison
  through :class:`~scarcity_router.gateway_contracts.ClientKeyDirectory`),
  worker pairing administration (delegated to the ONE pairing system,
  M05's :class:`~scarcity_router.worker_identity_store.WorkerAdminService`
  and :class:`~scarcity_router.worker_endpoint.WorkerEndpoint`), the
  M04-backed execution-adapter composition
  (:mod:`scarcity_router.server_composition`), diagnostics, and a
  secret-free configuration export.

Security posture (D-044): three separate identity classes (administrator
sessions, inference client keys, worker per-device credentials) never
collapsed; no bearer secret ever appears in a URL; client keys never
authorize administration and administrator sessions never authorize the
machine-interface endpoints; mutations require an authenticated
administrator session plus a per-session CSRF token. Worker pairing
redemption is NOT an HTTP endpoint: the pairing code is redeemed inside
the M05 worker protocol's verified-TLS handshake (the trust bootstrap is
the protocol handshake itself), while code ISSUANCE stays here. Every
response is ``Cache-Control: no-store`` and every error message is a
safe structural message.
"""

from __future__ import annotations

import copy
import hashlib
import hmac
import json
import math
import secrets
import sqlite3
import threading
import time
from dataclasses import asdict, dataclass, replace
from functools import wraps
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from pathlib import Path
from typing import TYPE_CHECKING, Concatenate, ParamSpec, TypeVar, cast
from urllib.parse import parse_qsl

_MI_VERIFY_PATH = "/v1/mi/verify-projection"

if TYPE_CHECKING:
    from .mi_server_config import MIServer

from .diagnostics import (
    DiagnosticsReport,
    ServerDiagnosticsInputs,
    collect_server_diagnostics,
)
from .control_errors import (
    ADMIN_PREFIX,
    CONTROL_PREFIX,
    CSRF_FORM_FIELD,
    CSRF_HEADER_NAME,
    LIVENESS_PATH,
    ROOT_PATH,
    SESSION_COOKIE_NAME,
    ControlHTTPError,
    MACHINE_SELECT_PATH,
    MACHINE_SIMULATE_PATH,
    MACHINE_STATUS_PATH,
)
from .errors import ApplicationInputError, CapacityValidationError, RouteContractValidationError
from .gateway_adapters import AdapterRegistry
from .gateway_audit import AuditRecord, BoundedAuditTrail, ExecutedTarget
from .gateway_contracts import (
    EXECUTION_SURFACE_VERSION,
    ClientKeyDirectory,
    GatewayError,
    GatewayLimits,
    hash_client_key,
)
from .gateway_coordinator import GatewayApplication, RoutingAliasTable, execution_assurances
from .gateway_continuation import ContinuationRegistry
from .gateway_server import GATEWAY_ORIGIN_HEADER, GatewayRequestHandler
from .gateway_validation import v_safe_id
from .machine_api import (
    parse_selection_document,
    parse_simulation_document,
    ParsedSelectionInputs,
    selection_envelope,
    simulation_envelope,
    status_envelope,
)
from .capacity import CapacityDiagnostic, CapacitySnapshot
from .eligibility import ExecutionEligibility
from .execution_assurance import ExecutionAssurance
from .execution_sources import PLAN_LANE_VARIANT, RETIRE_AFTER_MISSES, SourceRegistry, add_configured_resources
from .model_inventory import AUTH_UNPROBEABLE_KINDS, ModelInventoryReport, is_source_resource_id
from .observer_contract import is_execution_request_id, is_route_decision_id, project_route_decision, project_snapshot
from .resource_state import (
    RESOURCE_STATE_SCHEMA_VERSION,
    QuotaFact,
    ResourceHealth,
    ResourceIdentity,
    ResourceRegistration,
    ResourceRegistry,
    RegistrySnapshot,
    ResourceStateSnapshot,
    WorkerStateReport,
)
from .selection_types import REASONING_EFFORTS
from .routing_core import (
    RouteDecision,
    AdministratorConstraints,
    ClientAuthorization,
    ClientRoutingProfile,
    RequestBinding,
    RouteRequest,
    public_route_document,
    route_request,
    observer_candidate_is_visible,
    administrator_resource_refusals,
)
from .selection_types import ModelCatalog, ModelIdentity
from .config import resolve_default_selector_policy
from .selector import SelectorPolicy, neutral_selector_policy
from .simulation import CapacityPercentageOverride, SimulationResult
from .selection_app import (
    DEFAULT_CATALOG_PATH,
    DEFAULT_MODEL_POLICY_PATH,
    load_configured_artifacts,
    load_strict_json,
    resolve_requirement,
    simulate_from_inputs,
)
from .server_composition import (
    attested_strata_effort,
    build_adapter_registry,
    build_compatibility_cells,
    validate_execution_configuration,
)
from .server_config import (
    AuditRetention,
    ProviderEndpointConfig,
    SourceConfig,
    ResourceConfig,
    ServerConfigError,
    ServerConfiguration,
)
from .server_store import ServerStore, ServerStoreError
from .providers.openai_http_adapter import (
    HealthProbeResult,
    OpenAICompatibleHttpAdapter,
)
from .status import StatusCollectors, collect_status
from .worker_endpoint import WorkerEndpoint
from .worker_identity_store import (
    WorkerAdminService,
    WorkerIdentityError,
    WorkerIdentityStore,
    default_worker_store_path,
)

#: The injected web-UI dispatcher (see ``scarcity_router.server_ui``).
UiDispatcher = Callable[
    ["ControlPlane", str, str, GatewayRequestHandler], bool
]

_MAX_CONTROL_BODY_BYTES = 1_048_576
_MAX_KEY_LENGTH = 4096
_MIN_PASSWORD_LENGTH = 12
_MAX_PASSWORD_LENGTH = 128
_DEFAULT_PBKDF2_ITERATIONS = 240_000

_CLIENT_KEY_PREFIX = "sk-sr-"


# ── Credential primitives ─────────────────────────────────────────────────────


def format_utc(moment: datetime) -> str:
    """Canonical UTC instant in the repository's wire form."""
    return (
        moment.astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def hash_admin_password(password: str, *, iterations: int) -> tuple[str, str, int]:
    """PBKDF2-HMAC-SHA256 verifier for the administrator password.

    Returns ``(salt_hex, hash_hex, iterations)``; only the verifier is
    ever stored, with a fresh per-instance random salt every time.
    """
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return salt.hex(), digest.hex(), iterations


def verify_admin_password(
    password: str,
    *,
    salt_hex: str,
    expected_hash_hex: str,
    iterations: int,
) -> bool:
    """Constant-time administrator password verification."""
    try:
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hash_hex)
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(digest, expected)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """The only stored representation of a session/worker token or code."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_client_key() -> str:
    """A fresh inference-client API key (returned exactly once)."""
    return _CLIENT_KEY_PREFIX + secrets.token_urlsafe(24)


def validate_admin_password(password: object) -> str:
    """First-run password policy: bounded length, no trimming ambiguity."""
    if not isinstance(password, str):
        raise ControlHTTPError.invalid_request("password must be a string")
    if len(password) < _MIN_PASSWORD_LENGTH or len(password) > _MAX_PASSWORD_LENGTH:
        raise ControlHTTPError.invalid_request(
            f"password must be between {_MIN_PASSWORD_LENGTH} "
            + f"and {_MAX_PASSWORD_LENGTH} characters"
        )
    if password.strip() != password:
        raise ControlHTTPError.invalid_request(
            "password must not start or end with whitespace"
        )
    return password


def _derive_csrf(session_token: str) -> str:
    """The per-session CSRF token derived from the session token itself.

    Only the CSRF hash is stored; the value is recomputed from the session
    cookie for rendering and comparison, so no second bearer secret is
    persisted anywhere.
    """
    return hmac.new(
        hash_token(session_token).encode("utf-8"), b"csrf", hashlib.sha256
    ).hexdigest()


# ── Durable audit sink ────────────────────────────────────────────────────────


class DurableAuditSink:
    """Audit sink that fans records into memory and the durable store.

    The in-memory :class:`BoundedAuditTrail` keeps the M03 behavior; the
    durable copy gives usage accounting and the audit trail their D-041
    persistence with the configuration's bounded retention. Records are
    the D-043 metadata set only — no prompt/response content is
    representable in an :class:`AuditRecord`.
    """

    _store: ServerStore
    _retention: AuditRetention
    _trail: BoundedAuditTrail

    def __init__(self, store: ServerStore, retention: AuditRetention) -> None:
        self._store = store
        self._retention = retention
        self._trail = BoundedAuditTrail(
            max_records=retention.max_records,
            max_age_seconds=retention.max_age_seconds,
        )

    @property
    def trail(self) -> BoundedAuditTrail:
        return self._trail

    def update_retention(self, retention: AuditRetention) -> None:
        self._retention = retention

    def append(self, record: AuditRecord) -> None:
        self._trail.append(record)
        self._store.append_audit_record(
            payload=record.to_dict(),
            recorded_at=record.ended_at,
            max_records=self._retention.max_records,
            max_age_seconds=self._retention.max_age_seconds,
        )


# ── The control plane ─────────────────────────────────────────────────────────

GenerationTester = Callable[[ResourceConfig], dict[str, object]]

_P = ParamSpec("_P")
_R = TypeVar("_R")


def _state_locked(
    method: Callable[Concatenate[ControlPlane, _P], _R],
) -> Callable[Concatenate[ControlPlane, _P], _R]:
    @wraps(method)
    def locked(self: ControlPlane, *args: _P.args, **kwargs: _P.kwargs) -> _R:
        with self._state_lock:  # pyright: ignore[reportPrivateUsage] - shared control-plane serialization
            return method(self, *args, **kwargs)
    return locked


def _producer_write(
    method: Callable[Concatenate[ControlPlane, _P], _R],
) -> Callable[Concatenate[ControlPlane, _P], _R]:
    @wraps(method)
    def locked(self: ControlPlane, *args: _P.args, **kwargs: _P.kwargs) -> _R:
        with self._state_lock:  # pyright: ignore[reportPrivateUsage]
            outer = self._publication_depth == 0  # pyright: ignore[reportPrivateUsage]
            if outer and self._producer_ready:  # pyright: ignore[reportPrivateUsage]
                self._publish_if_available()  # pyright: ignore[reportPrivateUsage]
            self._publication_depth += 1  # pyright: ignore[reportPrivateUsage]
            try:
                result = method(self, *args, **kwargs)
            except Exception:
                if outer and self._producer_ready:  # pyright: ignore[reportPrivateUsage]
                    self._publish_if_available()  # pyright: ignore[reportPrivateUsage]
                raise
            finally:
                self._publication_depth -= 1  # pyright: ignore[reportPrivateUsage]
            if outer and self._producer_ready:  # pyright: ignore[reportPrivateUsage]
                self._publish_if_available()  # pyright: ignore[reportPrivateUsage]
            return result
    return locked


@dataclass(frozen=True)
class ProducerCursor:
    epoch: str
    sequence: int
    provenance: str
    schema_version: int = 1


@dataclass(frozen=True)
class ProducerEvent:
    cursor: ProducerCursor
    payload: str


@dataclass(frozen=True)
class ProducerEventSnapshot:
    cursor: ProducerCursor
    payload: str


@dataclass(frozen=True)
class ProducerReplay:
    cursor: ProducerCursor
    events: tuple[ProducerEvent, ...]
    resync: ProducerEventSnapshot | None
    reason: str | None
    provenance_current: bool


@dataclass(frozen=True)
class ProducerResource:
    """Internal resource facts; availability is not an admission decision."""

    identity: ResourceIdentity
    origin: str
    enabled: bool
    worker_connected: bool | None
    observed_at: str | None
    freshness: str
    health: str | None
    quota_facts: tuple[QuotaFact, ...]
    availability: str

    @property
    def resource_id(self) -> str:
        return self.identity.resource_id


@dataclass(frozen=True)
class ProducerDiscovery:
    source_id: str
    model: str
    state: str
    reason: str | None
    observed_at: str | None
    lifecycle: str | None


@dataclass(frozen=True)
class ProducerSource:
    source_id: str
    worker_connected: bool
    inventory_observed_at: str | None
    inventory_freshness: str
    authentication: str


@dataclass(frozen=True)
class ProducerSnapshot:
    """In-process projection only; no durable cursor or network contract."""

    generated_at: str
    resources: tuple[ProducerResource, ...]
    sources: tuple[ProducerSource, ...]
    discoveries: tuple[ProducerDiscovery, ...]


@dataclass(frozen=True)
class ObserverVisibilitySnapshot:
    source_client_active: bool
    catalog: ModelCatalog
    registry_snapshot: RegistrySnapshot
    admin_constraints: AdministratorConstraints
    client_authorization: ClientAuthorization
    execution_assurances: tuple[ExecutionAssurance, ...]
    assessed_at: datetime
    resource_epoch: int


def _source_registration_incarnation_document(registration: ResourceRegistration) -> dict[str, object]:
    capabilities = registration.capabilities.to_dict()
    _ = capabilities.pop("context_evidence_valid_until", None)
    _ = capabilities.pop("context_evidence_verified_at", None)
    return {
        "identity": registration.identity.to_dict(),
        "freshness_ttl_seconds": registration.freshness_ttl_seconds,
        "poll_interval_seconds": registration.poll_interval_seconds,
        "capabilities": capabilities,
        "cost": None if registration.cost is None else registration.cost.to_dict(),
    }


def _source_registration_incarnation_fingerprint(registration: ResourceRegistration) -> str:
    document = _source_registration_incarnation_document(registration)
    rendered = json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(rendered.encode("utf-8")).hexdigest()


class ControlPlane:
    """The administration and control surface of one server component."""

    _store: ServerStore
    _catalog_path: Path
    _model_policy_path: Path
    _collectors: StatusCollectors | None
    _clock: Callable[[], datetime]
    _adapters: AdapterRegistry
    _own_origins: tuple[str, ...]
    _tls: bool
    _pbkdf2_iterations: int
    _version: str | None
    _observations: dict[str, ResourceStateSnapshot]
    _state_lock: threading.RLock
    _application_generation: int
    _producer_ready: bool
    _publication_depth: int
    _producer_epoch: str
    _producer_sequence: int
    _producer_payload: str
    _producer_semantic: str
    _producer_faulted: bool
    _producer_condition: threading.Condition
    _request_state: threading.local
    _config: ServerConfiguration
    _sink: DurableAuditSink
    _application: GatewayApplication | None
    _ui_dispatcher: UiDispatcher | None
    _generation_tester: GenerationTester | None
    _registry_clock: Callable[[], str]
    _worker_identity_store: WorkerIdentityStore
    _owns_worker_store: bool
    _worker_admin: WorkerAdminService
    _worker_endpoint: WorkerEndpoint

    def __init__(
        self,
        *,
        store: ServerStore,
        catalog_path: Path = DEFAULT_CATALOG_PATH,
        model_policy_path: Path = DEFAULT_MODEL_POLICY_PATH,
        collectors: StatusCollectors | None = None,
        clock: Callable[[], datetime] | None = None,
        adapters: AdapterRegistry | None = None,
        own_origins: tuple[str, ...] = (),
        tls: bool = False,
        pbkdf2_iterations: int = _DEFAULT_PBKDF2_ITERATIONS,
        generation_tester: GenerationTester | None = None,
        ui_dispatcher: UiDispatcher | None = None,
        version: str | None = None,
        worker_identity_store: WorkerIdentityStore | None = None,
        mi_server: MIServer | None = None,
        mi_config_path: Path | None = None,
    ) -> None:
        self._state_lock = threading.RLock()
        self._observer_proof_lock: threading.Lock = threading.Lock()
        self._observer_proofs: set[str] = set()
        self._producer_condition = threading.Condition(self._state_lock)
        self._application_generation = 0
        self._producer_ready = False
        self._publication_depth = 0
        self._producer_epoch = ""
        self._producer_sequence = 0
        self._producer_payload = ""
        self._producer_semantic = ""
        self._producer_faulted = False
        self._ui_dispatcher = ui_dispatcher
        self._store = store
        self._mi_server: MIServer | None = mi_server
        self._mi_config_path: Path | None = mi_config_path
        self._catalog_path = catalog_path
        self._model_policy_path = model_policy_path
        self._collectors = collectors
        self._clock = clock if clock is not None else _default_clock
        self._adapters = adapters if adapters is not None else AdapterRegistry()
        self._own_origins = own_origins
        self._tls = tls
        self._pbkdf2_iterations = pbkdf2_iterations
        self._generation_tester = generation_tester
        self._version = version
        self._observations = {}
        # Per-request scratch state (each HTTP request runs on its own
        # thread); the form body is read at most once per request.
        self._request_state = threading.local()
        self._registry_clock = lambda: format_utc(
            datetime.now(timezone.utc)
        )
        # ONE pairing system (M05): the control plane owns the worker
        # identity store (its own permissioned database beside the server
        # store) and the worker endpoint; the administration endpoints
        # below delegate to them. An injected store lets deployments place
        # it explicitly; the default is the canonical server-data location.
        if worker_identity_store is not None:
            self._worker_identity_store = worker_identity_store
            self._owns_worker_store = False
        else:
            self._worker_identity_store = WorkerIdentityStore(
                default_worker_store_path(store.path.parent),
                clock=self._clock,
            )
            self._owns_worker_store = True
        self._worker_admin = WorkerAdminService(self._worker_identity_store)
        # Ownership resolver: a live read over the CURRENT configuration
        # document. The resolver is re-read on every call, so each
        # configuration change (add/remove/enable/unassign) is
        # authoritative immediately — no pushed-copy staleness window.
        # Server-side state for discovered, administrator-granted resources.
        self._source_registry: SourceRegistry = SourceRegistry()
        self._worker_endpoint = WorkerEndpoint(
            identity_store=self._worker_identity_store,
            registry=self,
            configured_owner=self._configured_worker_owner,
        )
        self._worker_endpoint.publication_lock = self._state_lock
        self._worker_endpoint.connection_changed = self._producer_connection_changed
        # D-062 (#137): the ONE client-tool continuation registry, owned
        # beside the worker endpoint so application rebuilds (which
        # recreate adapters and the coordinator) never orphan a pending
        # continuation.
        self._continuations: ContinuationRegistry = ContinuationRegistry()
        self._worker_endpoint.inventory_sink = self._apply_source_inventory
        self._worker_endpoint.atomic_report_sink = self.apply_combined_worker_report
        self._worker_endpoint.is_registered = self._registry_is_registered
        self._worker_endpoint.is_source_bound = self._registry_is_source_bound
        self._worker_endpoint.is_source_bound_source = (
            self._registry_is_source_bound_source
        )
        document = store.load_configuration_document()
        self._config = (
            ServerConfiguration.from_document(document)
            if document is not None
            else ServerConfiguration.neutral()
        )
        self._sink = DurableAuditSink(store, self._config.audit_retention)
        self._application = None
        self._rebuild_application()
        self._producer_epoch, self._producer_sequence = self._store.start_producer_epoch()
        self._producer_payload, self._producer_semantic = self._producer_document()
        self._producer_ready = True

    # ── Server-facing dispatch contract (see gateway_server) ─────────────

    @property
    def store(self) -> ServerStore:
        return self._store

    @property
    def configuration(self) -> ServerConfiguration:
        return self._config

    def admin_configured(self) -> bool:
        return self._store.admin_identity() is not None

    @_state_locked
    def current_application(self) -> GatewayApplication:
        application = self._application
        if application is None:  # pragma: no cover - construction invariant
            raise RuntimeError("control plane has no application")
        return application

    @_state_locked
    def current_application_with_observer_resource_epoch(
        self, client_id: str,
    ) -> tuple[GatewayApplication, int | None]:
        application = self._application
        if application is None:  # pragma: no cover - construction invariant
            raise RuntimeError("control plane has no application")
        try:
            generation = self._store.capture_observer_resource_generation(client_id)
        except (sqlite3.Error, ServerStoreError):
            generation = None
        return application, generation

    def activate_startup_mi(self, mi_server: MIServer) -> None:
        """Install the committed MI server before either listener serves requests."""
        self._mi_server = mi_server
        self._rebuild_application()

    @property
    def worker_endpoint(self) -> WorkerEndpoint:
        """The M05 worker-protocol endpoint of this process (composition)."""
        return self._worker_endpoint

    @property
    def worker_admin(self) -> WorkerAdminService:
        """The M05 administration seam over the one identity store."""
        return self._worker_admin

    def close_worker_store(self) -> None:
        """Close the worker identity store when this plane created it."""
        if self._owns_worker_store:
            self._worker_identity_store.close()

    def _configured_worker_owner(self, resource_id: str) -> str | None:
        """The configured owner of one resource, or ``None``.

        The ONLY ownership source: the live administrator configuration.
        Unknown, disabled, non-worker-bridged, or unassigned resources
        have no owner — nothing is reportable or executable (D-049
        amendment).
        """
        resource = self._config.resource_by_id(resource_id)
        if resource is not None:
            if not resource.enabled:
                return None
            if resource.registration.identity.channel != "worker_bridged":
                return None
            return resource.worker_id
        # D-053: source-derived resources are owned by their source's
        # configured worker — the administrator granted ownership at
        # source granularity; the report only supplies the inventory.
        # A pure configuration read: authoritative on the FIRST report,
        # before any derived state exists.
        if is_source_resource_id(resource_id):
            source = self._config.source_by_id(
                resource_id.partition(":")[0]
            )
            if source is not None:
                return source.worker_id
        return None

    def _registry_is_registered(self, resource_id: str) -> bool:
        return self.current_application().registry.is_registered(resource_id)

    def _registry_is_source_bound(self, resource_id: str, worker_id: str) -> bool:
        if not is_source_resource_id(resource_id):
            return False
        source = self._config.source_by_id(resource_id.partition(":")[0])
        return source is not None and source.worker_id == worker_id

    def _registry_is_source_bound_source(self, source_id: str, worker_id: str) -> bool:
        source = self._config.source_by_id(source_id)
        return source is not None and source.worker_id == worker_id

    @_producer_write
    def _apply_source_inventory(
        self, inventory: ModelInventoryReport, *, pending_observer_invalidations: set[str] | None = None,
        pending_scoped_invalidations: set[str] | None = None,
    ) -> None:
        """The endpoint's validated inventory sink (D-053).

        Applies the discovery document to the source registry (adopt /
        retire decisions) and rebuilds the routing artifacts so the
        derived registrations, adapter bindings, compatibility cells and
        catalog view all change atomically with the configuration.
        """
        for source_inventory in inventory.sources:
            source = self._config.source_by_id(source_inventory.source_id)
            if source is None or source.worker_id != inventory.worker_id or source.kind != source_inventory.kind:
                raise ValueError("source inventory no longer belongs to this worker")
        self._source_registry.sync_configuration(self._config.sources)
        prior_registrations = {registration.identity.resource_id: registration
                               for registration in self._source_registry.derived_registrations()}
        _ = self._source_registry.apply_inventory(inventory)
        current_registrations = {registration.identity.resource_id: registration
                                 for registration in self._source_registry.derived_registrations()}
        changed_derived = {resource_id for resource_id in (prior_registrations.keys() | current_registrations.keys())
                           if (_source_registration_incarnation_document(prior_registrations[resource_id])
                               if resource_id in prior_registrations else None)
                            != (_source_registration_incarnation_document(current_registrations[resource_id])
                                if resource_id in current_registrations else None)}
        authenticated_sources = {source.source_id for source in inventory.sources if source.auth_state == "authenticated"}
        scoped_invalidated = {
            resource_id for resource_id, prior in prior_registrations.items()
            if resource_id.partition(":")[0] in authenticated_sources
            and (resource_id not in current_registrations
                 or current_registrations[resource_id].identity != prior.identity)
        }
        if pending_scoped_invalidations is not None:
            pending_scoped_invalidations.update(scoped_invalidated)
        else:
            updated = self._reconcile_scoped_source_misses(self._config, (inventory,))
            updated = self._without_scoped_resources(updated, scoped_invalidated)
            if updated != self._config:
                self._save_config(updated)
        reported_source_ids = {source.source_id for source in inventory.sources}
        retained_incarnations = self._store.observer_source_resource_incarnations(
            tuple(sorted(reported_source_ids))
        )
        invalidated = set(changed_derived)
        for resource_id, retained_fingerprints in retained_incarnations.items():
            if resource_id.partition(":")[0] not in reported_source_ids:
                continue
            current = current_registrations.get(resource_id)
            current_fingerprints: frozenset[str] = (
                frozenset() if current is None
                else frozenset({_source_registration_incarnation_fingerprint(current)})
            )
            if current is None or retained_fingerprints != current_fingerprints:
                invalidated.add(resource_id)
            elif resource_id not in prior_registrations:
                invalidated.discard(resource_id)
        unauthenticated_sources = {
            source.source_id for source in inventory.sources
            if source.auth_state != "authenticated"
        }
        # ZCode's honest unverified state does not revoke unchanged route
        # history, but it must not carry forward an older health observation.
        history_invalidated_sources = {
            source.source_id for source in inventory.sources
            if source.auth_state != "authenticated" and not (
                source.kind in AUTH_UNPROBEABLE_KINDS and source.auth_state == "unverified"
            )
        }
        if unauthenticated_sources:
            observation_ids = {
                rid
                for rid in self._observations
                if rid.partition(":")[0] in unauthenticated_sources
            }
            for resource_id in sorted(observation_ids):
                _ = self._observations.pop(resource_id, None)
            invalidated.update(
                rid for rid in observation_ids
                if rid.partition(":")[0] in history_invalidated_sources
            )
            invalidated.update(
                rid for rid in prior_registrations
                if rid.partition(":")[0] in history_invalidated_sources
            )
            invalidated.update(
                rid for rid in retained_incarnations
                if rid.partition(":")[0] in history_invalidated_sources
            )
        if invalidated:
            if pending_observer_invalidations is None:
                self._store.invalidate_observer_routes_for_resources(tuple(sorted(invalidated)))
            else:
                pending_observer_invalidations.update(invalidated)
        self._rebuild_application()

    def apply_worker_report(self, report: WorkerStateReport) -> None:
        _ = self.apply_combined_worker_report(report, ())

    @_producer_write
    def _apply_worker_report(self, report: WorkerStateReport) -> None:
        """The M05 endpoint's report sink (the one normalization path).

        Reports are applied atomically through the live registry (M01
        fail-closed semantics: an unregistered or future-dated entry
        changes nothing) and recorded so configuration rebuilds re-apply
        them — worker-reported state never silently evaporates because an
        administrator edited another resource.
        """
        for snapshot in report.resources:
            if self._configured_worker_owner(snapshot.identity.resource_id) != report.worker_id:
                raise ValueError("resource no longer belongs to this worker")
        registry = self.current_application().registry
        registry.apply_worker_report(report)
        for snapshot in report.resources:
            self._observations[snapshot.identity.resource_id] = snapshot

    def apply_combined_worker_report(
        self, report: WorkerStateReport, inventories: tuple[ModelInventoryReport, ...],
    ) -> WorkerStateReport:
        """Publish inventory and observations as one failure-atomic state cut."""
        with self._state_lock:
            self._publish_producer_change()
            old_sources = self._source_registry
            old_config = self._config
            old_observations = self._observations
            old_application = self._application
            old_adapters = self._adapters
            old_generation = self._application_generation
            self._source_registry = copy.deepcopy(old_sources) if inventories else old_sources
            self._observations = dict(old_observations)
            self._publication_depth += 1
            pending_observer_invalidations: set[str] = set()
            pending_scoped_invalidations: set[str] = set()
            try:
                source_ids: set[str] = set()
                for inventory in inventories:
                    for source_inventory in inventory.sources:
                        if source_inventory.source_id in source_ids:
                            raise ValueError("duplicate source inventory")
                        source_ids.add(source_inventory.source_id)
                        source = self._config.source_by_id(source_inventory.source_id)
                        prefix = {"codex_subscription": "codex", "zcode_subscription": "zcode"}
                        if (source is None or source.kind not in prefix
                                or source_inventory.adapter_id != f"{prefix[source.kind]}:{source.source_id}"):
                            raise ValueError("source inventory adapter does not match configuration")
                for snapshot in report.resources:
                    if self._configured_worker_owner(snapshot.identity.resource_id) != report.worker_id:
                        raise ValueError("resource no longer belongs to this worker")
                for inventory in inventories:
                    if inventory.worker_id != report.worker_id:
                        raise ValueError("inventory worker does not match report")
                    self._apply_source_inventory(inventory,
                        pending_observer_invalidations=pending_observer_invalidations,
                        pending_scoped_invalidations=pending_scoped_invalidations)
                if not inventories:
                    assert old_application is not None
                    staged = copy.copy(old_application)
                    staged.registry = copy.deepcopy(old_application.registry)
                    self._application = staged
                unauthenticated = {
                    source.source_id for inventory in inventories for source in inventory.sources
                    if source.auth_state != "authenticated" and not (
                        source.kind in AUTH_UNPROBEABLE_KINDS and source.auth_state == "unverified"
                    )
                }
                applied = tuple(
                    snapshot for snapshot in report.resources
                    if not (is_source_resource_id(snapshot.identity.resource_id)
                            and (snapshot.identity.resource_id.partition(":")[0] in unauthenticated
                                 or not self.current_application().registry.is_registered(snapshot.identity.resource_id)))
                )
                accepted = WorkerStateReport(
                    schema_version=report.schema_version, worker_id=report.worker_id,
                    reported_at=report.reported_at, resources=applied,
                )
                self._apply_worker_report(accepted)
                updated_config = self._reconcile_scoped_source_misses(self._config, inventories)
                updated_config = self._without_scoped_resources(updated_config, pending_scoped_invalidations)
                if updated_config != self._config:
                    before_scoped = {resource.resource_id for grant in self._config.client_authorizations.values()
                                     for resource in (grant.allowed_resources or ())}
                    after_scoped = {resource.resource_id for grant in updated_config.client_authorizations.values()
                                    for resource in (grant.allowed_resources or ())}
                    pending_observer_invalidations.update(before_scoped - after_scoped)
                    self._config = updated_config
                    self._rebuild_application()
                self._publish_producer_change(
                    observer_resource_ids=tuple(sorted(pending_observer_invalidations)),
                    configuration_document=(self._config.to_document() if self._config != old_config else None),
                )
                return accepted
            except Exception:
                self._source_registry = old_sources
                self._config = old_config
                self._observations = old_observations
                self._application = old_application
                self._adapters = old_adapters
                self._application_generation = old_generation
                raise
            finally:
                self._publication_depth -= 1

    @_state_locked
    def producer_snapshot(self) -> ProducerSnapshot:
        """Capture configuration, inventory and registered observations together.

        Worker connectivity is sampled from the endpoint while those inputs
        are held stable. Discovery is retained inventory, not proof that its
        worker is still connected or that the inventory is complete or fresh.
        """
        registry = self.current_application().registry.registry_snapshot()
        connected = set(self._worker_endpoint.connected_worker_ids())
        configured = {item.registration.identity.resource_id: item for item in self._config.resources}
        resources: list[ProducerResource] = []
        for entry in registry.entries:
            resource_id = entry.identity.resource_id
            config = configured.get(resource_id)
            worker_id = config.worker_id if config is not None else self._source_registry.owner_of(resource_id)
            worker_connected = (worker_id in connected) if worker_id is not None else None
            observation = entry.observation
            health = None if observation is None else observation.health.status
            availability = "unknown"
            if worker_connected is False or (
                entry.freshness == "fresh"
                and health in ("unavailable", "auth_required", "unsupported")
            ):
                availability = "unavailable"
            resources.append(ProducerResource(
                identity=entry.identity,
                origin="configured" if config is not None else "source",
                enabled=True,
                worker_connected=worker_connected,
                observed_at=None if observation is None else observation.observed_at,
                freshness=entry.freshness,
                health=health,
                quota_facts=() if observation is None else observation.quota_facts,
                availability=availability,
            ))
        for resource_id, config in configured.items():
            if not config.enabled:
                resources.append(ProducerResource(
                    identity=config.registration.identity, origin="configured", enabled=False,
                    worker_connected=(config.worker_id in connected) if config.worker_id is not None else None,
                    observed_at=None, freshness="not_evaluated", health=None,
                    quota_facts=(), availability="disabled",
                ))
        discoveries: dict[tuple[str, str], ProducerDiscovery] = {}
        sources: list[ProducerSource] = []
        for source in self._source_registry.source_view():
            source_id = cast(str, source["source_id"])
            observed_at = cast("str | None", source["observed_at"])
            sources.append(ProducerSource(
                source_id=source_id,
                worker_connected=cast(str, source["worker_id"]) in connected,
                inventory_observed_at=observed_at,
                inventory_freshness="unknown" if observed_at is not None else "never_observed",
                authentication=cast(str, source["source_authenticated"]),
            ))
            for model in cast("list[dict[str, object]]", source["models"]):
                discovery = ProducerDiscovery(
                    source_id=source_id, model=cast(str, model["slug"]),
                    state=cast(str, model["state"]), reason=cast("str | None", model["reason"]),
                    observed_at=observed_at, lifecycle=None,
                )
                discoveries[(source_id, discovery.model)] = discovery
        for source_id, model, lifecycle in self._source_registry.retained_model_lifecycle():
            key = (source_id, model)
            existing = discoveries.get(key)
            discoveries[key] = (
                replace(existing, lifecycle=lifecycle) if existing is not None else
                ProducerDiscovery(source_id=source_id, model=model, state="not_in_latest_inventory",
                                  reason=None, observed_at=None, lifecycle=lifecycle)
            )
        return ProducerSnapshot(
            generated_at=registry.generated_at,
            resources=tuple(sorted(resources, key=lambda item: item.resource_id)),
            sources=tuple(sources),
            discoveries=tuple(discoveries[key] for key in sorted(discoveries)),
        )

    def _producer_document(self) -> tuple[str, str]:
        """Return full provenance and a timestamp-independent change key."""
        snapshot = self.producer_snapshot()
        resources = [cast("dict[str, object]", asdict(item)) for item in snapshot.resources]
        sources = [cast("dict[str, object]", asdict(item)) for item in snapshot.sources]
        discoveries = [cast("dict[str, object]", asdict(item)) for item in snapshot.discoveries]
        document = {
            "schema_version": 1, "mode": "execution_gateway", "resources": resources,
            "sources": sources, "discoveries": discoveries,
        }
        payload = json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False)
        for resource in resources:
            _ = resource.pop("observed_at")
        for source in sources:
            _ = source.pop("inventory_observed_at")
        for discovery in discoveries:
            _ = discovery.pop("observed_at")
        semantic = json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return payload, semantic

    def _producer_cursor(self, sequence: int, payload: str) -> ProducerCursor:
        return ProducerCursor(self._producer_epoch, sequence, hashlib.sha256(payload.encode("utf-8")).hexdigest())

    def _publish_producer_change(
        self, *, observer_resource_ids: tuple[str, ...] = (),
        configuration_document: Mapping[str, object] | None = None,
    ) -> None:
        if self._producer_faulted:
            raise ServerStoreError("producer requires restart after publication failure")
        try:
            self._store.check_producer_position(self._producer_epoch, self._producer_sequence)
            payload, semantic = self._producer_document()
            if semantic != self._producer_semantic or configuration_document is not None:
                if configuration_document is not None:
                    sequence = self._store.append_producer_event(
                        self._producer_epoch, payload, observer_resource_ids=observer_resource_ids,
                        configuration_document=configuration_document,
                        configuration_updated_at=format_utc(self._clock()),
                    )
                elif observer_resource_ids:
                    sequence = self._store.append_producer_event(
                        self._producer_epoch, payload, observer_resource_ids=observer_resource_ids,
                    )
                else:
                    sequence = self._store.append_producer_event(self._producer_epoch, payload)
                self._producer_sequence = sequence
                self._producer_semantic = semantic
                self._producer_condition.notify_all()
            elif observer_resource_ids:
                self._store.invalidate_observer_routes_for_resources(observer_resource_ids)
            self._producer_payload = payload
        except Exception:
            self._producer_faulted = True
            self._producer_condition.notify_all()
            raise

    def _publish_if_available(self) -> None:
        """A journal fault fences the producer, never operational authority."""
        if not self._producer_faulted:
            try:
                self._publish_producer_change()
            except Exception:
                # Producer reads fail closed until restart; mutations must still
                # enforce revocation and other operational security changes.
                pass

    def _producer_connection_changed(self) -> None:
        if self._producer_ready:
            try:
                self._publish_producer_change()
            except Exception:
                # The journal stays fail-closed; worker cleanup must still run.
                pass

    @_state_locked
    def producer_event_snapshot(self) -> ProducerEventSnapshot:
        """Return a semantic snapshot and durable high-water from one cut."""
        self._publish_producer_change()
        return ProducerEventSnapshot(
            self._producer_cursor(self._producer_sequence, self._producer_payload), self._producer_payload,
        )

    @_state_locked
    def producer_replay(self, cursor: ProducerCursor) -> ProducerReplay:
        """Replay retained changes or provide an explicit resynchronization cut."""
        if (type(cursor.provenance) is not str or len(cursor.provenance) != 64
                or any(ch not in "0123456789abcdef" for ch in cursor.provenance)):
            raise ServerStoreError("invalid producer cursor")
        self._publish_producer_change()
        if type(cursor.schema_version) is not int or cursor.schema_version != 1:
            current = self._producer_cursor(self._producer_sequence, self._producer_payload)
            return ProducerReplay(current, (), ProducerEventSnapshot(current, self._producer_payload), "schema_mismatch", True)
        high, rows, reason = self._store.read_producer_events(
            cursor.epoch, cursor.sequence, owner_epoch=self._producer_epoch,
            owner_sequence=self._producer_sequence,
        )
        current = self._producer_cursor(high, self._producer_payload)
        if reason is not None:
            return ProducerReplay(current, (), ProducerEventSnapshot(current, self._producer_payload), reason, True)
        replay_cursor = self._producer_cursor(rows[-1][0], rows[-1][1]) if rows else cursor
        return ProducerReplay(
            replay_cursor,
            tuple(ProducerEvent(self._producer_cursor(sequence, payload), payload)
                  for sequence, payload in rows),
            None, None, replay_cursor.provenance == current.provenance,
        )

    def _next_producer_expiry(self) -> float | None:
        registry = self.current_application().registry.registry_snapshot()
        now = datetime.fromisoformat(registry.generated_at.replace("Z", "+00:00"))
        deadlines: list[datetime] = []
        for entry in registry.entries:
            observation = entry.observation
            if observation is None or entry.freshness != "fresh":
                continue
            observed = datetime.fromisoformat(observation.observed_at.replace("Z", "+00:00"))
            deadlines.append(observed + timedelta(seconds=entry.freshness_ttl_seconds, milliseconds=1))
            for fact in observation.quota_facts:
                if fact.window.resets_at is not None:
                    reset = datetime.fromisoformat(fact.window.resets_at.replace("Z", "+00:00"))
                    if reset > now:
                        deadlines.append(reset)
        return max(0.001, (min(deadlines) - now).total_seconds()) if deadlines else None

    def wait_for_producer_events(self, cursor: ProducerCursor, *, timeout_seconds: float) -> ProducerReplay:
        """Wait in the caller for a change, resync, freshness boundary or timeout."""
        if (isinstance(timeout_seconds, bool) or not math.isfinite(timeout_seconds)
                or not 0 <= timeout_seconds <= 60):
            raise ValueError("producer wait timeout must be between 0 and 60 seconds")
        deadline = time.monotonic() + timeout_seconds
        with self._producer_condition:
            while True:
                replay = self.producer_replay(cursor)
                if replay.events or replay.resync is not None:
                    return replay
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return replay
                expiration = self._next_producer_expiry()
                # A boundary can pass between replay and deadline calculation.
                replay = self.producer_replay(cursor)
                if replay.events or replay.resync is not None:
                    return replay
                _ = self._producer_condition.wait(timeout=remaining if expiration is None else min(remaining, expiration))

    def handles(self, method: str, path: str) -> bool:
        _ = method
        if path == LIVENESS_PATH:
            return True
        if path in (MACHINE_STATUS_PATH, MACHINE_SELECT_PATH, MACHINE_SIMULATE_PATH, _MI_VERIFY_PATH):
            return True
        if path == "/observer/v1" or path.startswith("/observer/v1/"):
            return True
        if path == ROOT_PATH or path.startswith(ADMIN_PREFIX):
            return True
        return path.startswith(CONTROL_PREFIX)

    def handle(self, method: str, path: str, handler: GatewayRequestHandler) -> None:
        """Dispatch one request; every failure is a safe response."""
        self._request_state.form = None
        try:
            self._check_router_loop_marker(handler)
            if path == LIVENESS_PATH:
                # Liveness only, exactly like the frozen loopback adapter's
                # /healthz (D-028, GET-only): no collector, no store, no
                # auth data — the one unauthenticated path, so container
                # health probes work without credentials (M10, issue #95).
                if method != "GET":
                    raise ControlHTTPError.method_not_allowed()
                self._send_json(handler, 200, {"status": "ok"})
                return
            if path in (MACHINE_STATUS_PATH, MACHINE_SELECT_PATH, MACHINE_SIMULATE_PATH, _MI_VERIFY_PATH):
                self._route_machine(method, path, handler)
                return
            if path == "/observer/v1" or path.startswith("/observer/v1/"):
                self._route_observer(method, path, handler)
                return
            if path.startswith(CONTROL_PREFIX):
                self._route_control(method, path, handler)
                return
            if path == ROOT_PATH or path.startswith(ADMIN_PREFIX):
                dispatcher = self._ui_dispatcher
                if dispatcher is not None and dispatcher(self, method, path, handler):
                    return
            raise ControlHTTPError.not_found("unknown request URL")
        except ControlHTTPError as exc:
            self._send_error(handler, exc)
        except ServerConfigError as exc:
            # Fail-closed configuration validation is a client-classifiable
            # administrator error with a safe structural message.
            self._send_error(handler, ControlHTTPError.invalid_request(str(exc)))
        except ServerStoreError:
            self._send_internal_error(handler)
        except Exception:
            self._send_internal_error(handler)

    def _check_router_loop_marker(self, handler: GatewayRequestHandler) -> None:
        if handler.headers.get(GATEWAY_ORIGIN_HEADER) is not None:
            raise ControlHTTPError(
                400,
                "router_loop_detected",
                "refusing gateway-originated traffic: a Scarcity Router "
                + "endpoint must not serve as another router's backend",
            )

    # ── HTTP plumbing ────────────────────────────────────────────────────

    def _send_json(
        self,
        handler: GatewayRequestHandler,
        status: int,
        payload: Mapping[str, object],
        *,
        cookies: tuple[str, ...] = (),
    ) -> None:
        import json

        encoded = json.dumps(
            payload, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode("utf-8")
        try:
            handler.send_response(status)
            handler.send_header("Content-Type", "application/json; charset=utf-8")
            handler.send_header("Content-Length", str(len(encoded)))
            handler.send_header("Cache-Control", "no-store")
            handler.send_header("X-Content-Type-Options", "nosniff")
            for cookie in cookies:
                handler.send_header("Set-Cookie", cookie)
            handler.end_headers()
            _ = handler.wfile.write(encoded)
        except OSError:
            handler.close_connection = True

    def send_html(
        self,
        handler: GatewayRequestHandler,
        status: int,
        html: str,
        *,
        cookies: tuple[str, ...] = (),
    ) -> None:
        encoded = html.encode("utf-8")
        try:
            handler.send_response(status)
            handler.send_header("Content-Type", "text/html; charset=utf-8")
            handler.send_header("Content-Length", str(len(encoded)))
            handler.send_header("Cache-Control", "no-store")
            handler.send_header("X-Content-Type-Options", "nosniff")
            handler.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
            )
            # no-referrer nulls Origin on ordinary HTML form POSTs (Fetch).
            handler.send_header("Referrer-Policy", "same-origin")
            for cookie in cookies:
                handler.send_header("Set-Cookie", cookie)
            handler.end_headers()
            _ = handler.wfile.write(encoded)
        except OSError:
            handler.close_connection = True

    def send_redirect(self, handler: GatewayRequestHandler, location: str) -> None:
        try:
            handler.send_response(HTTPStatus.SEE_OTHER.value)
            handler.send_header("Location", location)
            handler.send_header("Content-Length", "0")
            handler.send_header("Cache-Control", "no-store")
            handler.end_headers()
        except OSError:
            handler.close_connection = True

    def _send_error(self, handler: GatewayRequestHandler, exc: ControlHTTPError) -> None:
        self._send_json(
            handler, exc.status, {"error": {"code": exc.code, "message": exc.message}}
        )

    def _send_internal_error(self, handler: GatewayRequestHandler) -> None:
        self._send_json(
            handler,
            HTTPStatus.INTERNAL_SERVER_ERROR,
            {"error": {"code": "internal_error", "message": "internal server error"}},
        )

    def _read_body(self, handler: GatewayRequestHandler, *, limit: int = _MAX_CONTROL_BODY_BYTES) -> bytes:
        if handler.headers.get_all("Transfer-Encoding"):
            handler.close_connection = True
            raise ControlHTTPError.invalid_request("transfer-encoding is not supported")
        lengths = handler.headers.get_all("Content-Length")
        if lengths is None or len(lengths) != 1:
            handler.close_connection = True
            raise ControlHTTPError.invalid_request(
                "exactly one content-length header is required"
            )
        raw = lengths[0].strip(" \t")
        if not raw or any(character not in "0123456789" for character in raw):
            handler.close_connection = True
            raise ControlHTTPError.invalid_request(
                "content-length must be a decimal integer"
            )
        length = int(raw) if len(raw) <= 10 else limit + 1
        if length > limit:
            handler.close_connection = True
            raise ControlHTTPError.invalid_request("request body is too large")
        chunks: list[bytes] = []
        remaining = length
        while remaining > 0:
            chunk = handler.rfile.read(remaining)
            if not chunk:
                handler.close_connection = True
                raise ControlHTTPError.invalid_request("incomplete request body")
            chunks.append(chunk)
            remaining -= len(chunk)
        handler.request_body_consumed = True
        return b"".join(chunks)

    def _require_json_body(self, handler: GatewayRequestHandler, *, limit: int = _MAX_CONTROL_BODY_BYTES) -> dict[str, object]:
        content_type = (handler.headers.get("Content-Type") or "").split(";")[0]
        if content_type.strip().lower() != "application/json":
            raise ControlHTTPError.invalid_request(
                "content-type application/json is required"
            )
        body = self._read_body(handler, limit=limit)
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            raise ControlHTTPError.invalid_request(
                "request body is not valid UTF-8"
            ) from None
        try:
            document = load_strict_json(text, label="request body")
        except ValueError:
            raise ControlHTTPError.invalid_request(
                "request body is not valid JSON"
            ) from None
        if not isinstance(document, dict):
            raise ControlHTTPError.invalid_request("request body must be a JSON object")
        return cast("dict[str, object]", document)

    def read_form(self, handler: GatewayRequestHandler) -> dict[str, str]:
        """Parse a form-encoded body (the web UI's only input channel).

        The body is read exactly once per request and cached: the CSRF
        check and the form handlers share the same parsed value, so the
        socket is never read twice.
        """
        cached = cast(
            "dict[str, str] | None", getattr(self._request_state, "form", None)
        )
        if cached is not None:
            return cached
        content_type = (handler.headers.get("Content-Type") or "").split(";")[0]
        if content_type.strip().lower() != "application/x-www-form-urlencoded":
            raise ControlHTTPError.invalid_request(
                "content-type application/x-www-form-urlencoded is required"
            )
        body = self._read_body(handler)
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            raise ControlHTTPError.invalid_request(
                "request body is not valid UTF-8"
            ) from None
        pairs = parse_qsl(text, keep_blank_values=True, strict_parsing=False)
        form = dict(pairs)
        if len(pairs) != len(form) and handler.path.partition('?')[0] == '/admin/clients/cleanup':
            raise ControlHTTPError.invalid_request("duplicate cleanup field")
        self._request_state.form = form
        return form

    # ── Administrator session helpers ────────────────────────────────────

    def session_token(self, handler: GatewayRequestHandler) -> str | None:
        header = handler.headers.get("Cookie")
        if not header:
            return None
        cookie = SimpleCookie()
        try:
            cookie.load(header)
        except Exception:
            return None
        morsel = cookie.get(SESSION_COOKIE_NAME)
        if morsel is None:
            return None
        token: str | None = morsel.value
        if not token or len(token) > _MAX_KEY_LENGTH:
            return None
        return token

    def require_admin_session(
        self, handler: GatewayRequestHandler, *, mutating: bool
    ) -> str:
        """Authenticate the administrator session; enforce CSRF on mutations."""
        token = self.session_token(handler)
        if token is None:
            raise ControlHTTPError.unauthenticated("administrator session required")
        session_hash = hash_token(token)
        stored_csrf_hash = self._store.session_csrf_hash(
            session_hash, now=format_utc(self._clock())
        )
        if stored_csrf_hash is None:
            raise ControlHTTPError.unauthenticated("administrator session expired")
        if mutating:
            presented = self._presented_csrf(handler)
            if presented is None:
                raise ControlHTTPError.forbidden("CSRF token required")
            if not hmac.compare_digest(
                hash_token(presented), stored_csrf_hash
            ):
                raise ControlHTTPError.forbidden("invalid CSRF token")
        return token

    def csrf_token_for(self, handler: GatewayRequestHandler) -> str | None:
        """The session's CSRF value for form rendering, or ``None``."""
        return self.csrf_token_for_cookie(self.session_token(handler))

    def csrf_token_for_cookie(self, cookie_value: str | None) -> str | None:
        """Same as :meth:`csrf_token_for` for an already-read cookie value."""
        if cookie_value is None:
            return None
        if self._store.session_csrf_hash(
            hash_token(cookie_value), now=format_utc(self._clock())
        ) is None:
            return None
        return _derive_csrf(cookie_value)

    def _presented_csrf(self, handler: GatewayRequestHandler) -> str | None:
        header_values = handler.headers.get_all(CSRF_HEADER_NAME)
        if header_values is not None and len(header_values) == 1:
            value = header_values[0]
            if value:
                return value
        content_type = (handler.headers.get("Content-Type") or "").split(";")[0]
        if content_type.strip().lower() == "application/x-www-form-urlencoded":
            form = self.read_form(handler)
            value = form.get(CSRF_FORM_FIELD)
            if value:
                return value
        return None

    def _create_admin_session(self) -> str:
        """Create one session; returns the ``Set-Cookie`` header value."""
        token = new_session_token()
        now = self._clock()
        expires = now + timedelta(seconds=self._config.session_ttl_seconds)
        self._store.create_session(
            session_hash=hash_token(token),
            csrf_hash=hash_token(_derive_csrf(token)),
            created_at=format_utc(now),
            expires_at=format_utc(expires),
        )
        cookie = (
            f"{SESSION_COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Strict; "
            + f"Max-Age={self._config.session_ttl_seconds}"
        )
        if self._tls:
            cookie += "; Secure"
        return cookie

    def _clear_session_cookie(self) -> str:
        cookie = (
            f"{SESSION_COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"
        )
        if self._tls:
            cookie += "; Secure"
        return cookie

    def _authenticate_client(self, handler: GatewayRequestHandler) -> str:
        """Bearer-key authentication for the machine-interface endpoints."""
        directory = self.current_application().client_key_directory
        if directory is None:
            raise ControlHTTPError.unauthenticated("authentication is unavailable")
        values = handler.headers.get_all("Authorization")
        if values is None or len(values) != 1:
            raise ControlHTTPError.unauthenticated("missing API key")
        header = values[0].strip()
        scheme, _, key = header.partition(" ")
        if scheme.lower() != "bearer" or not key:
            raise ControlHTTPError.unauthenticated("invalid API key")
        key = key.strip()
        if not key or len(key) > _MAX_KEY_LENGTH:
            raise ControlHTTPError.unauthenticated("invalid API key")
        client_id = directory.authenticate(key)
        if client_id is None:
            raise ControlHTTPError.unauthenticated("invalid API key")
        return client_id

    @_state_locked
    def retain_observer_route(
        self, client_id: str, result: Mapping[str, object], decision: RouteDecision,
        resource_generation: int | None,
    ) -> None:
        """Index completed HTTP route decisions without changing the route response."""
        try:
            projection = project_route_decision(result["route"], gate_exclusions=decision.observer_gate_exclusions,
                                                candidate_identities=decision.observer_candidate_identities,
                                                selector_refusals=decision.observer_selector_refusals,
                                                mi_blocked=decision.observer_mi_blocked,
                                                mi_blocked_resources=decision.observer_mi_blocked_resources,
                                                identity_refusals=decision.observer_identity_refusals,
                                                gate_token_refusals=decision.observer_gate_token_refusals,
                                                visible_resources=decision.observer_visible_resources,
                                                selector_resources=decision.observer_selector_resources,
                                                include_provenance=True,
                                                output_floor_from_cap=decision.observer_output_floor_from_cap,
                                                token_refusals=decision.observer_token_refusals)
            decision_id = cast(str, projection["decision_id"])
            # Retain use independently of whether a proof could be retained.
            participated = decision.mi_participated
            reference = result.get("mi_utilization") if participated else None
            cut = decision.mi_use.cut if participated and decision.mi_use is not None else None
            projection["mi_participated"] = participated
            projection["_mi_visibility_bindings"] = [
                {"resource_id": resource_id, "identity": identity.to_dict()}
                for resource_id, identity in decision.observer_mi_resource_bindings
            ] if participated else []
            if decision.target is not None:
                projection["_visibility_resource_ids"] = [decision.target.resource.resource_id]
            source_ids = projection.get("_visibility_resource_ids")
            if not isinstance(source_ids, list):
                return
            source_items = cast(list[object], source_ids)
            if not all(isinstance(item, str) for item in source_items):
                return
            resource_ids = tuple(item for item in source_items if isinstance(item, str))
            bound_resource_ids = set(resource_ids)
            mi_bindings = projection.get("_mi_visibility_bindings")
            if isinstance(mi_bindings, list):
                for item in cast(list[object], mi_bindings):
                    if isinstance(item, dict):
                        resource_id = cast(dict[str, object], item).get("resource_id")
                        if isinstance(resource_id, str):
                            bound_resource_ids.add(resource_id)
            source_resource_ids = {
                resource_id for resource_id in bound_resource_ids if is_source_resource_id(resource_id)
            }
            if source_resource_ids:
                source_registrations = {
                    registration.identity.resource_id: registration
                    for registration in self._source_registry.derived_registrations()
                }
                projection["_source_resource_incarnations"] = [
                    {"resource_id": resource_id,
                     "fingerprint": (_source_registration_incarnation_fingerprint(source_registrations[resource_id])
                                     if resource_id in source_registrations else None),
                     "model": (source_registrations[resource_id].identity.model
                               if resource_id in source_registrations else None),
                     "variant": (source_registrations[resource_id].identity.variant
                                 if resource_id in source_registrations else None)}
                    for resource_id in sorted(source_resource_ids)
                ]
            # Equal projections and cuts are equivalent even across receipt IDs.
            provenance = {"receipt": reference is not None, "cut": asdict(cut.reference) if cut is not None else None}
            equivalence = json.dumps([projection, provenance], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            projection["mi_utilization"] = reference
            payload = json.dumps(projection, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            self._store.retain_observer_route(client_id, decision_id, payload, equivalence=equivalence,
                                              resource_ids=resource_ids, resource_generation=resource_generation)
        except (ValueError, KeyError, IndexError, sqlite3.Error):
            # An optional diagnostic index cannot change the routing outcome.
            return

    def _route_observer(self, method: str, path: str, handler: GatewayRequestHandler) -> None:
        """Authenticate each bounded observer read against current store state."""
        # A failed authentication or method check must not leave an unread
        # request body available as a subsequent HTTP/1.1 request.
        handler.close_connection = True
        values = handler.headers.get_all("Authorization")
        if values is None or len(values) != 1:
            raise ControlHTTPError.unauthenticated("missing observer key")
        scheme, _, key = values[0].strip().partition(" ")
        key = key.strip()
        if scheme.lower() != "bearer" or not key or len(key) > _MAX_KEY_LENGTH:
            raise ControlHTTPError.unauthenticated("invalid observer key")
        directory = ClientKeyDirectory(self._store.active_client_key_hashes(
            role="observer", exclude_execution_only=path != "/observer/v1/execution",
        ))
        observer_id = directory.authenticate(key)
        if observer_id is None:
            raise ControlHTTPError.unauthenticated("invalid observer key")
        if "?" in handler.path:
            raise ControlHTTPError.invalid_request("observer requests do not accept query parameters")
        if path == "/observer/v1/execution":
            if method != "POST":
                raise ControlHTTPError.method_not_allowed()
            document = self._require_json_body(handler, limit=256)
            request_id = document.get("request_id")
            if set(document) != {"request_id"} or not is_execution_request_id(request_id):
                raise ControlHTTPError.invalid_request("exact inference response request_id is required")
            identifier = cast(str, request_id)
            try:
                target = ExecutedTarget.from_dict(self._store.get_observer_execution(
                    observer_id, identifier, now=format_utc(self._clock()),
                    max_age_seconds=self._config.audit_retention.max_age_seconds,
                ))
            except ValueError:
                raise ControlHTTPError.not_found("completed execution unavailable") from None
            self._send_json(handler, HTTPStatus.OK, {
                "schema_version": 1, "request_id": identifier,
                "executed_target": {"resource_id": target.resource_id, "provider": target.provider,
                                    "model": target.model, "variant": target.variant},
            })
            return
        if path == "/observer/v1/decision":
            if method != "POST":
                raise ControlHTTPError.method_not_allowed()
            document = self._require_json_body(handler, limit=256)
            decision_id = document.get("decision_id")
            if set(document) != {"decision_id"} or not is_route_decision_id(decision_id):
                raise ControlHTTPError.invalid_request("exact route decision_id is required")
            identifier = cast(str, decision_id)
            retained = self._store.get_observer_route(observer_id, identifier)
            if retained is None:
                raise ControlHTTPError.not_found("route decision unavailable")
            source_client_id, payload, retained_epoch = retained
            visibility_before = self._observer_visibility_snapshot(source_client_id)
            if visibility_before is None or visibility_before.resource_epoch != retained_epoch:
                raise ControlHTTPError.not_found("route decision unavailable")
            if self._store.get_observer_route(observer_id, identifier) != retained:
                raise ControlHTTPError.not_found("route decision unavailable")
            result = cast(dict[str, object], json.loads(payload))
            visibility_resource_ids = result.pop("_visibility_resource_ids", None)
            mi_visibility_bindings = result.pop("_mi_visibility_bindings", None)
            _ = result.pop("_source_resource_incarnations", None)
            refused_identity: ModelIdentity | None = None
            refused_resources: tuple[str, ...] = ()
            if result.get("outcome") == "rejected" and result.get("model") is not None:
                try:
                    refused_identity = ModelIdentity.from_dict(result["model"])
                    resource_items = cast(list[object], visibility_resource_ids) if isinstance(visibility_resource_ids, list) else []
                    refused_resources = tuple(item for item in resource_items if isinstance(item, str))
                    visible = (len(refused_resources) == len(resource_items)
                               and self._observer_candidate_visible_in_snapshot(
                                   visibility_before, refused_identity, refused_resources,
                               ))
                except (ValueError, TypeError):
                    visible = False
                if not visible:
                    refused_identity = None
                    refused_resources = ()
                    result["model"] = None
                    result["reason"] = {"code": "no_eligible_target"}
            participated = result.pop("mi_participated", None)
            reference = result.pop("mi_utilization", None)
            if participated is False:
                result["mi_evidence"] = {"status": "not_used"}
            elif participated is not True or reference is None:
                result["mi_evidence"] = {"status": "unverifiable"}
            elif not self._observer_mi_bindings_visible_in_snapshot(visibility_before, mi_visibility_bindings):
                result["mi_evidence"] = {"status": "unverifiable"}
            else:
                with self._observer_proof_lock:
                    if observer_id in self._observer_proofs or len(self._observer_proofs) >= 2:
                        raise ControlHTTPError(503, "observer_proof_busy", "observer proof verification is busy; retry later")
                    self._observer_proofs.add(observer_id)
                try:
                    from .mi_server_config import verify_route_publication

                    proof = verify_route_publication(self._store, identifier, reference)
                    result["mi_evidence"] = (proof if proof.get("status") == "verified"
                                             else {"status": "unverifiable"})
                except (ImportError, sqlite3.Error):
                    result["mi_evidence"] = {"status": "unverifiable"}
                finally:
                    with self._observer_proof_lock:
                        self._observer_proofs.remove(observer_id)
            visibility_after = self._observer_visibility_snapshot(source_client_id)
            retained_after = self._store.get_observer_route(observer_id, identifier)
            if (visibility_after is None or retained_after != retained
                    or visibility_after.resource_epoch != visibility_before.resource_epoch):
                raise ControlHTTPError.not_found("route decision unavailable")
            if refused_identity is not None and not self._observer_candidate_visible_in_snapshot(
                visibility_after, refused_identity, refused_resources,
            ):
                result["model"] = None
                result["reason"] = {"code": "no_eligible_target"}
            evidence = result.get("mi_evidence")
            if (participated is True and reference is not None and isinstance(evidence, dict)
                    and cast(dict[str, object], evidence).get("status") == "verified"
                    and not self._observer_mi_bindings_visible_in_snapshot(visibility_after, mi_visibility_bindings)):
                result["mi_evidence"] = {"status": "unverifiable"}
            self._send_json(handler, HTTPStatus.OK, result)
            return
        if path == "/observer/v1/snapshot":
            if method != "GET":
                raise ControlHTTPError.method_not_allowed()
            lengths = handler.headers.get_all("Content-Length") or []
            if handler.headers.get_all("Transfer-Encoding") or len(lengths) > 1 or any(
                value.strip() != "0" for value in lengths
            ):
                handler.close_connection = True
                raise ControlHTTPError.invalid_request("snapshot requests do not accept a body")
            try:
                snapshot = self.producer_event_snapshot()
            except ServerStoreError:
                raise ControlHTTPError(503, "observer_unavailable", "observer state temporarily unavailable") from None
            self._send_json(handler, 200, {"schema_version": 1, "cursor": asdict(snapshot.cursor),
                                           "snapshot": project_snapshot(snapshot.payload)})
            return
        if path == "/observer/v1/replay":
            if method != "POST":
                raise ControlHTTPError.method_not_allowed()
            document = self._require_json_body(handler)
            raw = document.get("cursor")
            if set(document) != {"cursor"} or not isinstance(raw, dict):
                raise ControlHTTPError.invalid_request("cursor object is required")
            cursor_data = cast("dict[str, object]", raw)
            if set(cursor_data) != {"epoch", "sequence", "provenance", "schema_version"}:
                raise ControlHTTPError.invalid_request("invalid cursor")
            epoch, sequence = cursor_data["epoch"], cursor_data["sequence"]
            provenance, version = cursor_data["provenance"], cursor_data["schema_version"]
            if (not isinstance(epoch, str) or len(epoch) != 32 or any(ch not in "0123456789abcdef" for ch in epoch)
                    or type(sequence) is not int or sequence < 0 or sequence > 2**63 - 1
                    or not isinstance(provenance, str) or len(provenance) != 64
                    or any(ch not in "0123456789abcdef" for ch in provenance)
                    or type(version) is not int or version < 1 or version > 2**31 - 1):
                raise ControlHTTPError.invalid_request("invalid cursor")
            try:
                replay = self.producer_replay(ProducerCursor(epoch, sequence, provenance, version))
            except ServerStoreError:
                raise ControlHTTPError(503, "observer_unavailable", "observer state temporarily unavailable") from None
            resync = replay.resync
            self._send_json(handler, 200, {
                "schema_version": 1, "cursor": asdict(replay.cursor),
                "events": [{"cursor": asdict(event.cursor), "snapshot": project_snapshot(event.payload)}
                           for event in replay.events],
                "resync": None if resync is None else {"cursor": asdict(resync.cursor),
                                                         "snapshot": project_snapshot(resync.payload)},
                "resync_reason": replay.reason, "provenance_current": replay.provenance_current,
            })
            return
        raise ControlHTTPError.not_found("unknown observer URL")

    @_state_locked
    def _observer_visibility_snapshot(self, source_client_id: str) -> ObserverVisibilitySnapshot | None:
        try:
            application = self._application
            if application is None:
                return None
            directory = application.client_key_directory
            now = self._clock()
            registry_snapshot = application.registry.registry_snapshot(now=format_utc(now))
            client_grant = (application.client_authorizations or {}).get(source_client_id, ClientAuthorization())
            assurances = execution_assurances(registry_snapshot.entries, application.adapters,
                                              client_grant.strict_no_payg)
            return ObserverVisibilitySnapshot(
                source_client_active=(directory is not None and source_client_id in directory.client_ids),
                catalog=application.catalog, registry_snapshot=registry_snapshot,
                admin_constraints=application.admin_constraints, client_authorization=client_grant,
                execution_assurances=assurances, assessed_at=now,
                resource_epoch=self._store.current_observer_resource_epoch(),
            )
        except Exception:
            # A local visibility-check failure must suppress details, not leak them.
            return None

    @staticmethod
    def _observer_candidate_visible_in_snapshot(
        snapshot: ObserverVisibilitySnapshot | None, identity: ModelIdentity, resource_ids: tuple[str, ...],
    ) -> bool:
        return snapshot is not None and snapshot.source_client_active and observer_candidate_is_visible(
            identity, resource_ids, catalog=snapshot.catalog, registry_snapshot=snapshot.registry_snapshot,
            admin_constraints=snapshot.admin_constraints, client_authorization=snapshot.client_authorization,
            execution_assurances=snapshot.execution_assurances, assessed_at=snapshot.assessed_at,
        )

    @classmethod
    def _observer_mi_bindings_visible_in_snapshot(cls, snapshot: ObserverVisibilitySnapshot | None,
                                                   value: object) -> bool:
        if snapshot is None or not snapshot.source_client_active or not isinstance(value, list) or not value:
            return False
        for item in cast(list[object], value):
            if type(item) is not dict:
                return False
            binding = cast(dict[str, object], item)
            resource_id = binding.get("resource_id")
            if not isinstance(resource_id, str):
                return False
            try:
                identity = ModelIdentity.from_dict(binding.get("identity"))
            except (ValueError, TypeError):
                return False
            if not cls._observer_candidate_visible_in_snapshot(snapshot, identity, (resource_id,)):
                return False
        return True

    # ── Machine-interface control endpoints (M08 parity) ─────────────────

    def _route_machine(
        self, method: str, path: str, handler: GatewayRequestHandler
    ) -> None:
        client_id = self._authenticate_client(handler)
        if path == MACHINE_STATUS_PATH:
            if method != "GET":
                raise ControlHTTPError.method_not_allowed()
            observation = collect_status(collectors=self._collectors, clock=self._clock)
            self._send_json(
                handler,
                HTTPStatus.OK,
                status_envelope(observation.snapshots, observation.eligibility),
            )
            return
        if method != "POST":
            raise ControlHTTPError.method_not_allowed()
        document = self._require_json_body(handler)
        if path == _MI_VERIFY_PATH:
            if set(document) != {"projection", "route", "decision", "mi_utilization"}:
                raise ControlHTTPError.invalid_request("invalid verification request")
            projection_value = document["projection"]
            if not isinstance(projection_value, dict):
                raise ControlHTTPError.invalid_request("invalid verification request")
            projection = cast(dict[str, object], projection_value)
            if (set(projection) != {"schema_version", "request_id"}
                    or type(projection["schema_version"]) is not int or projection["schema_version"] != 1
                    or not isinstance(projection["request_id"], str)):
                raise ControlHTTPError.invalid_request("invalid verification request")
            route_value = document["route"]
            route = cast(dict[str, object], route_value) if isinstance(route_value, dict) else {}
            valid = ("selection" in route and json.dumps(route["selection"], sort_keys=True, separators=(",", ":"), allow_nan=False)
                     == json.dumps(document["decision"], sort_keys=True, separators=(",", ":"), allow_nan=False)
                     and self._mi_server is not None and self._mi_server.verify_projection(
                         client_id, projection["request_id"], route, document["mi_utilization"]))
            self._send_json(handler, HTTPStatus.OK, {"schema_version": 1, "valid": valid})
            return
        catalog, profiles, policy_version = load_configured_artifacts(
            self._catalog_path, self._model_policy_path
        )
        try:
            if path == MACHINE_SELECT_PATH:
                parsed = parse_selection_document(document)
                if parsed.replenishment_states:
                    raise ControlHTTPError.invalid_request(
                        "provider-only replenishment observations cannot be associated with an exact source"
                    )
                if parsed.profile_id is not None and not profiles.definitions:
                    raise ControlHTTPError.invalid_request(
                        "legacy task profiles are unsupported; provide an explicit requirement"
                    )
                route_input = self._machine_route_request(parsed, client_id)
                routed = route_request(route_input)
                public_route = public_route_document(routed, route_input)
                mi_reference = self._mi_server.retain(routed.mi_use) if self._mi_server is not None and routed.mi_use is not None else None
                envelope = selection_envelope(routed.selection)
                _ = envelope.pop("mi_receipt", None)
                envelope["decision"] = public_route["selection"]
                envelope["route"] = public_route
                if mi_reference is not None:
                    envelope["mi_utilization"] = mi_reference
                    assert self._mi_server is not None and routed.mi_use is not None
                    envelope["mi_projection"] = self._mi_server.retain_projection(routed.mi_use, public_route, client_id)
                self._send_json(handler, HTTPStatus.OK, envelope)
                return
            parsed, overrides = parse_simulation_document(document)
            if parsed.replenishment_states or overrides.replenishment_states:
                raise ControlHTTPError.invalid_request(
                    "provider-only replenishment observations cannot be associated with an exact source"
                )
            if parsed.profile_id is not None and not profiles.definitions:
                raise ControlHTTPError.invalid_request(
                    "legacy task profiles are unsupported; provide an explicit requirement"
                )
            if self.current_application().catalog.entries or self._mi_server is not None:
                route_input = self._machine_route_request(parsed, client_id)
                baseline = route_request(route_input)
                baseline_public = public_route_document(baseline, route_input)
                simulated_at = overrides.evaluated_at or route_input.evaluated_at
                simulated_registry = self._simulate_source_capacity(
                    route_input, route_input.registry_snapshot, overrides.capacity_percentages, baseline_public
                )
                if simulated_at != route_input.evaluated_at:
                    scratch = ResourceRegistry()
                    for entry in simulated_registry.entries:
                        scratch.register(ResourceRegistration(
                            identity=entry.identity, freshness_ttl_seconds=entry.freshness_ttl_seconds,
                            poll_interval_seconds=entry.poll_interval_seconds,
                            capabilities=entry.capabilities, cost=entry.cost,
                        ))
                        if entry.observation is not None:
                            scratch.apply_snapshot(entry.observation)
                    simulated_registry = replace(
                        scratch.registry_snapshot(now=format_utc(simulated_at)),
                        revision=route_input.registry_snapshot.revision,
                    )
                changed_input = replace(
                    route_input,
                    evaluated_at=simulated_at,
                    mi_admission=(replace(route_input.mi_admission, evaluated_at=simulated_at)
                                  if route_input.mi_admission is not None else None),
                    registry_snapshot=simulated_registry,
                    policy=overrides.selector_policy or route_input.policy,
                    replenishment_states=(overrides.replenishment_states
                                          if overrides.replenishment_states is not None
                                          else route_input.replenishment_states),
                )
                simulated = route_request(changed_input)
                mi_references: dict[str, object] | None = None
                if self._mi_server is not None:
                    assert baseline.mi_use is not None and simulated.mi_use is not None
                    mi_references = {"baseline": self._mi_server.retain(baseline.mi_use),
                                     "simulated": self._mi_server.retain(simulated.mi_use)}
                result = SimulationResult(baseline.selection, simulated.selection, overrides)
                envelope = simulation_envelope(result)
                result_document = cast("dict[str, object]", envelope["result"])
                simulated_public = public_route_document(simulated, changed_input)
                result_document["baseline"] = baseline_public["selection"]
                result_document["simulated"] = simulated_public["selection"]
                envelope["routes"] = {"baseline": baseline_public, "simulated": simulated_public}
                if mi_references is not None:
                    envelope["mi_utilization"] = mi_references
                self._send_json(handler, HTTPStatus.OK, envelope)
                return
            result = simulate_from_inputs(
                catalog=catalog,
                profiles=profiles,
                profile_policy_version=policy_version,
                profile_id=parsed.profile_id,
                requirement=parsed.requirement,
                tightening=parsed.tightening,
                policy=(
                    parsed.policy
                    if parsed.policy is not None
                    else self._default_policy()
                ),
                replenishment_states=parsed.replenishment_states,
                overrides=overrides,
                collectors=self._collectors,
                clock=self._clock,
            )
            _ = client_id
            self._send_json(handler, HTTPStatus.OK, simulation_envelope(result))
        except (ApplicationInputError, CapacityValidationError):
            raise ControlHTTPError.invalid_request() from None

    def _machine_route_request(self, parsed: ParsedSelectionInputs, client_id: str) -> RouteRequest:
        application = self.current_application()
        requirement, _profile_id = resolve_requirement(
            profiles=application.profiles, profile_id=parsed.profile_id,
            explicit_requirement=parsed.requirement, tightening=parsed.tightening,
        )
        evaluated_at = self._clock()
        snapshot = application.registry.registry_snapshot(now=format_utc(evaluated_at))
        grants = application.client_authorizations
        grant = ClientAuthorization() if grants is None else grants.get(client_id, ClientAuthorization())
        continuation_capable: frozenset[str] | None = None
        if application.continuation_capability_source is not None:
            try:
                continuation_capable = application.continuation_capability_source()
            except Exception:  # noqa: BLE001 - missing live capability must fail closed
                continuation_capable = None
        return RouteRequest(
            catalog=application.catalog, profiles=application.profiles,
            registry_snapshot=snapshot, policy=parsed.policy or self._default_policy(),
            evaluated_at=evaluated_at, capacity_snapshots=(),
            eligibility_reports=(),
            replenishment_states=parsed.replenishment_states,
            compatibility_cells=application.compatibility_cells,
            admin_constraints=application.admin_constraints,
            client_authorization=grant, task_requirement=requirement,
            request=RequestBinding(),
            continuation_capable_resource_ids=continuation_capable,
            execution_assurances=execution_assurances(snapshot.entries, application.adapters, grant.strict_no_payg),
            mi_admission=self._mi_server.admission(evaluated_at) if self._mi_server is not None else None,
            ollama_bindings=tuple((entry.identity.resource_id, facts) for entry in snapshot.entries
                                  if (facts := application.adapters.ollama_binding(entry.identity)) is not None),
            available_adapter_resource_ids=frozenset(
                entry.identity.resource_id for entry in snapshot.entries
                if application.adapters.supports_resource(entry.identity)
            ),
        )

    @staticmethod
    def _simulate_source_capacity(
        request: RouteRequest, snapshot: RegistrySnapshot,
        overrides: tuple[CapacityPercentageOverride, ...], visible_route: dict[str, object],
    ) -> RegistrySnapshot:
        """Override one already-observed authorized resource window, never host telemetry."""
        if not overrides:
            return snapshot
        visible: set[str] = set()
        target = visible_route.get("target")
        if isinstance(target, dict):
            resource = cast("dict[str, object]", target).get("resource")
            if isinstance(resource, dict) and isinstance(cast("dict[str, object]", resource).get("resource_id"), str):
                visible.add(cast(str, cast("dict[str, object]", resource)["resource_id"]))
        for member in ("target_alternatives", "target_exclusions"):
            items = visible_route.get(member, [])
            if not isinstance(items, list):
                continue
            for raw in cast("list[object]", items):
                if not isinstance(raw, dict):
                    continue
                item = cast("dict[str, object]", raw)
                resource = item.get("resource")
                resource_id = (cast("dict[str, object]", resource).get("resource_id")
                               if isinstance(resource, dict) else item.get("resource_id"))
                if isinstance(resource_id, str) and resource_id != "restricted":
                    visible.add(resource_id)
        bindings = {(resource_id, scope.provider, scope.scope_id)
                    for entry in request.catalog.entries
                    for resource_id, scopes in entry.resource_capacity_bindings for scope in scopes}
        entries = list(snapshot.entries)
        changed: set[tuple[str, int]] = set()
        for override in overrides:
            matches: list[tuple[int, int]] = []
            for index, entry in enumerate(entries):
                observation = entry.observation
                if (entry.identity.resource_id not in visible or entry.freshness != "fresh" or observation is None
                        or observation.health.status != "ok" or
                        (entry.identity.resource_id, override.provider, override.scope_id) not in bindings):
                    continue
                for fact_index, fact in enumerate(observation.quota_facts):
                    window = fact.window
                    if (fact.observation_class == "provider_telemetry" and window.scope_id == override.scope_id
                            and window.resource == override.resource and window.kind == override.kind
                            and (override.window_id is None or window.window_id == override.window_id)):
                        matches.append((index, fact_index))
            if len(matches) != 1:
                raise ControlHTTPError.invalid_request("capacity override must identify exactly one authorized resource window")
            index, fact_index = matches[0]
            entry = entries[index]
            observation = entry.observation
            assert observation is not None
            fact = observation.quota_facts[fact_index]
            if (fact.window.used_percent is None or fact.window.remaining_percent is None
                    or (entry.identity.resource_id, fact_index) in changed):
                raise ControlHTTPError.invalid_request("capacity override requires one known, not previously overridden window")
            changed.add((entry.identity.resource_id, fact_index))
            facts = list(observation.quota_facts)
            facts[fact_index] = replace(fact, window=replace(
                fact.window, remaining_percent=override.remaining_percent,
                used_percent=100 - override.remaining_percent,
            ))
            entries[index] = replace(entry, observation=replace(observation, quota_facts=tuple(facts)))
        return replace(snapshot, entries=tuple(entries))

    def _default_policy(self) -> SelectorPolicy:
        """The D-036 server default policy, else the documented neutral."""
        policy = resolve_default_selector_policy()
        return policy if policy is not None else neutral_selector_policy()

    # ── Control endpoint routing ─────────────────────────────────────────

    def _route_control(
        self, method: str, path: str, handler: GatewayRequestHandler
    ) -> None:
        parts = [part for part in path[len(CONTROL_PREFIX) :].split("/") if part]
        # Bootstrap requires a separately provisioned first-run claim;
        # everything else needs a session. Worker pairing redemption is not
        # an HTTP endpoint at all: the M05 worker protocol's TLS handshake
        # is the redemption path.
        if parts == ["bootstrap", "admin"] and method == "POST":
            document = self._require_json_body(handler)
            self.service_bootstrap_admin(
                password=document.get("password"), confirm=document.get("confirm"),
                claim=document.get("claim"),
            )
            cookie = self._create_admin_session()
            self._send_json(
                handler,
                HTTPStatus.OK,
                {"status": "ok", "administrator": "configured"},
                cookies=(cookie,),
            )
            return
        if parts == ["session"] and method == "POST":
            document = self._require_json_body(handler)
            self.service_login(document)
            cookie = self._create_admin_session()
            self._send_json(
                handler, HTTPStatus.OK, {"status": "ok"}, cookies=(cookie,)
            )
            return
        mutating = method in ("POST", "PUT", "DELETE", "PATCH")
        token = self.require_admin_session(handler, mutating=mutating)
        if parts == ["mi", "reload"] and method == "POST":
            if self._mi_server is None or self._mi_config_path is None:
                raise ControlHTTPError.not_found()
            document = self._require_json_body(handler)
            if document:
                raise ControlHTTPError.invalid_request()
            try:
                self._mi_server.reload(self._mi_config_path)
            except (ValueError, ServerStoreError):
                raise ControlHTTPError.invalid_request("MI publication reload rejected; previous state retained") from None
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if parts == ["session"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"csrf_token": _derive_csrf(token)})
            return
        if parts == ["session"] and method == "DELETE":
            self._store.delete_session(hash_token(token))
            self._send_json(
                handler,
                HTTPStatus.OK,
                {"status": "ok"},
                cookies=(self._clear_session_cookie(),),
            )
            return
        if parts == ["state"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, self._state_document())
            return
        if parts == ["providers"]:
            if method == "GET":
                self._send_json(
                    handler, HTTPStatus.OK, {"providers": self._providers_view()}
                )
                return
            if method == "POST":
                document = self._require_json_body(handler)
                provider_id = self.service_add_provider(document)
                self._send_json(
                    handler, HTTPStatus.OK, {"status": "ok", "provider_id": provider_id}
                )
                return
        if len(parts) == 2 and parts[0] == "providers" and method == "DELETE":
            self.service_remove_provider(parts[1])
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if parts == ["resources"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"resources": self._resources_view()})
            return
        if parts == ["resources"] and method == "POST":
            document = self._require_json_body(handler)
            resource_id = self.service_add_resource(document)
            self._send_json(
                handler, HTTPStatus.OK, {"status": "ok", "resource_id": resource_id}
            )
            return
        if len(parts) == 2 and parts[0] == "resources" and method == "DELETE":
            self.service_remove_resource(parts[1])
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if parts == ["sources"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"sources": self.sources_view()})
            return
        if parts == ["sources"] and method == "POST":
            document = self._require_json_body(handler)
            source_id = self.service_add_source(document)
            self._send_json(
                handler, HTTPStatus.OK, {"status": "ok", "source_id": source_id}
            )
            return
        if len(parts) == 2 and parts[0] == "sources" and method == "DELETE":
            self.service_remove_source(parts[1])
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if len(parts) == 3 and parts[0] == "sources" and parts[2] == "model-policy" and method == "POST":
            document = self._require_json_body(handler)
            self.service_set_source_model_policy(parts[1], document)
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if len(parts) == 3 and parts[0] == "resources":
            resource_id = parts[1]
            if parts[2] == "enabled" and method == "POST":
                document = self._require_json_body(handler)
                enabled = document.get("enabled")
                if not isinstance(enabled, bool):
                    raise ControlHTTPError.invalid_request("enabled must be a boolean")
                self.service_set_resource_enabled(resource_id, enabled)
                self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
                return
            if parts[2] == "connection-test" and method == "POST":
                _ = self._require_json_body(handler)
                document = self._connection_test_document(resource_id)
                self._send_json(handler, HTTPStatus.OK, document)
                return
            if parts[2] == "generation-test" and method == "POST":
                document = self._require_json_body(handler)
                if document.get("confirm") is not True:
                    raise ControlHTTPError.invalid_request(
                        "a generation test consumes real inference quota and "
                        + "requires {\"confirm\": true}"
                    )
                self._send_json(
                    handler, HTTPStatus.OK, self._run_generation_test(resource_id)
                )
                return
        if parts == ["aliases"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"aliases": self._aliases_view()})
            return
        if len(parts) == 2 and parts[0] == "aliases":
            if method == "PUT":
                document = self._require_json_body(handler)
                self.service_put_alias(parts[1], document)
                self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
                return
            if method == "DELETE":
                self.service_delete_alias(parts[1])
                self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
                return
        if parts == ["clients"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"clients": self._clients_view()})
            return
        if parts == ["client-routes"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"routes": self.client_routes_view()})
            return
        if parts == ["clients", "cleanup"] and method == "POST":
            removed = self.service_cleanup_clients(self._require_json_body(handler))
            self._send_json(handler, HTTPStatus.OK, {"removed": removed})
            return
        if parts == ["clients"] and method == "POST":
            document = self._require_json_body(handler)
            self._send_json(handler, HTTPStatus.OK, self.service_issue_client_key(document))
            return
        if len(parts) == 2 and parts[0] == "clients" and method == "DELETE":
            self.service_revoke_client_key(parts[1])
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if parts == ["workers"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, {"workers": self._workers_view()})
            return
        if parts == ["workers", "pairing-codes"] and method == "POST":
            document = self._require_json_body(handler)
            self._send_json(handler, HTTPStatus.OK, self.service_initiate_pairing(document))
            return
        if (
            len(parts) == 3
            and parts[0] == "workers"
            and parts[2] == "rotate"
            and method == "POST"
        ):
            self._send_json(
                handler,
                HTTPStatus.OK,
                self.service_rotate_worker_credential(parts[1]),
            )
            return
        if len(parts) == 2 and parts[0] == "workers" and method == "DELETE":
            self.service_revoke_worker(parts[1])
            self._send_json(handler, HTTPStatus.OK, {"status": "ok"})
            return
        if parts == ["diagnostics"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, self.build_diagnostics().to_dict())
            return
        if parts == ["export"] and method == "GET":
            self._send_json(handler, HTTPStatus.OK, self.export_document())
            return
        raise ControlHTTPError.not_found("unknown control endpoint")

    # ── Administration services (shared by the JSON API and the web UI) ──

    def service_bootstrap_admin(self, *, password: object, confirm: object, claim: object) -> None:
        """First-run administrator setup; fails once an identity exists."""
        if self.admin_configured():
            raise ControlHTTPError.conflict(
                "an administrator credential is already configured; log in instead"
            )
        checked = validate_admin_password(password)
        if confirm is not True:
            raise ControlHTTPError.invalid_request(
                "administrator setup requires \"confirm\": true"
            )
        if not isinstance(claim, str) or not 1 <= len(claim) <= 128:
            raise ControlHTTPError.unauthenticated("invalid or expired administrator claim")
        salt_hex, hash_hex, iterations = hash_admin_password(
            checked, iterations=self._pbkdf2_iterations
        )
        consumed = self._store.consume_admin_claim(
            token_hash=hash_token(claim),
            password_salt_hex=salt_hex,
            password_hash_hex=hash_hex,
            pbkdf2_iterations=iterations,
            at=format_utc(self._clock()),
        )
        if not consumed:
            raise ControlHTTPError.unauthenticated("invalid or expired administrator claim")

    def service_login(self, document: Mapping[str, object]) -> None:
        """Verify the administrator password; raises 401 on mismatch."""
        identity = self._store.admin_identity()
        if identity is None:
            raise ControlHTTPError.conflict(
                "no administrator credential exists; complete onboarding first"
            )
        password = document.get("password")
        if not isinstance(password, str) or not verify_admin_password(
            password,
            salt_hex=identity.password_salt_hex,
            expected_hash_hex=identity.password_hash_hex,
            iterations=identity.pbkdf2_iterations,
        ):
            raise ControlHTTPError.unauthenticated("invalid credentials")

    def service_logout(self, token: str) -> None:
        self._store.delete_session(hash_token(token))

    @_state_locked
    def service_add_provider(self, document: Mapping[str, object]) -> str:
        try:
            provider = ProviderEndpointConfig.from_dict(
                {
                    key: value
                    for key, value in document.items()
                    if key in ("provider_id", "adapter_id", "base_url", "label")
                }
            )
        except (ValueError, ServerConfigError) as exc:
            raise ControlHTTPError.invalid_request(str(exc)) from None
        if self._config.provider_by_id(provider.provider_id) is not None:
            raise ControlHTTPError.conflict(
                f"provider {provider.provider_id!r} already exists"
            )
        secret = document.get("secret")
        if secret is not None and provider.adapter_id == "strata-local":
            raise ControlHTTPError.invalid_request("strata-local does not accept a provider credential")
        if secret is not None:
            if not isinstance(secret, str) or not secret:
                raise ControlHTTPError.invalid_request(
                    "secret must be a non-empty string"
                )
            if len(secret) > 4096:
                raise ControlHTTPError.invalid_request("secret is too long")
        if secret is not None:
            self._store.set_provider_secret(
                provider_id=provider.provider_id,
                secret=secret,
                at=format_utc(self._clock()),
            )
        try:
            self._save_config(
                self._updated(providers=self._config.providers + (provider,))
            )
        except (ServerConfigError, ServerStoreError):
            raise
        except ValueError as exc:
            raise ControlHTTPError.invalid_request(str(exc)) from None
        return provider.provider_id

    @_state_locked
    def service_remove_provider(self, provider_id: str) -> None:
        if self._config.provider_by_id(provider_id) is None:
            raise ControlHTTPError.not_found("unknown provider")
        resources = tuple(
            (
                _with_endpoint(resource, None)
                if resource.endpoint_id == provider_id
                else resource
            )
            for resource in self._config.resources
        )
        _ = self._store.delete_provider_secret(provider_id=provider_id)
        self._save_config(
            self._updated(
                providers=_without(self._config.providers, provider_id),
                resources=resources,
            )
        )

    @_state_locked
    def service_add_resource(self, document: Mapping[str, object]) -> str:
        try:
            resource = ResourceConfig.from_dict(document)
        except (ValueError, ServerConfigError) as exc:
            raise ControlHTTPError.invalid_request(str(exc)) from None
        resource_id = resource.registration.identity.resource_id
        if self._config.resource_by_id(resource_id) is not None:
            raise ControlHTTPError.conflict(f"resource {resource_id!r} already exists")
        if resource.endpoint_id is not None and (
            self._config.provider_by_id(resource.endpoint_id) is None
        ):
            raise ControlHTTPError.invalid_request(
                "resource references an unknown provider endpoint"
            )
        if resource.worker_id is not None:
            worker = self._worker_identity_store.get_identity(resource.worker_id)
            if worker is None:
                raise ControlHTTPError.invalid_request(
                    "resource references an unknown worker; pair the worker "
                    + "first (workers page)"
                )
            if worker.status != "active":
                raise ControlHTTPError.invalid_request(
                    "resource references a revoked worker"
                )
        try:
            self._save_config(
                self._updated(resources=self._config.resources + (resource,))
            )
        except (ServerConfigError, ServerStoreError):
            raise
        except ValueError as exc:
            # Composition failures (including the compatibility matrix's
            # typed conflicting-evidence CompositionError) are
            # client-classifiable administrator errors with a safe
            # remediation-bearing message — never a bare 500.
            raise ControlHTTPError.invalid_request(str(exc)) from None
        return resource_id

    @_state_locked
    def service_add_source(self, document: Mapping[str, object]) -> str:
        """Add one execution source (D-053). No model slugs here."""
        try:
            source = SourceConfig.from_dict(document)
        except (ValueError, ServerConfigError):
            raise ControlHTTPError.invalid_request("invalid source configuration") from None
        if self._config.source_by_id(source.source_id) is not None:
            raise ControlHTTPError.conflict(
                f"source {source.source_id!r} already exists"
            )
        worker = self._worker_identity_store.get_identity(source.worker_id)
        if worker is None:
            raise ControlHTTPError.invalid_request(
                "source references an unknown worker; pair the worker "
                + "first (workers page)"
            )
        if worker.status != "active":
            raise ControlHTTPError.invalid_request(
                "source references a revoked worker"
            )
        per_worker = sum(
            1
            for existing in self._config.sources
            if existing.worker_id == source.worker_id
        )
        if per_worker >= 8:
            # The worker protocol carries at most 8 inventory documents per
            # state report; a 9th source would make every report malformed.
            raise ControlHTTPError.invalid_request(
                "this worker already serves the maximum of 8 sources"
            )
        try:
            self._save_config(self._updated(sources=self._config.sources + (source,)))
        except (ServerConfigError, ServerStoreError):
            raise
        except ValueError as exc:
            raise ControlHTTPError.invalid_request(str(exc)) from None
        return source.source_id

    @_state_locked
    def service_remove_source(self, source_id: str) -> None:
        if self._config.source_by_id(source_id) is None:
            raise ControlHTTPError.not_found("unknown source")
        sources = tuple(
            source for source in self._config.sources if source.source_id != source_id
        )
        self._save_config(self._updated(sources=sources))

    @_state_locked
    def service_set_source_model_policy(
        self, source_id: str, document: Mapping[str, object]
    ) -> None:
        """Replace a source's grant with explicitly named model identities."""
        source = self._config.source_by_id(source_id)
        if source is None:
            raise ControlHTTPError.not_found("unknown source")
        raw = document.get("allowed_models")
        if (not {"allowed_models"} <= set(document)
                or set(document) - {"allowed_models", "capacity_scope_ids", "context_evidence", "auto_adopt"}
                or not isinstance(raw, list)):
            raise ControlHTTPError.invalid_request(
                "provide allowed_models as an array of exact discovered model IDs"
            )
        raw_models = cast("list[object]", raw)
        if len(raw_models) > 64 or not all(isinstance(value, str) for value in raw_models):
            raise ControlHTTPError.invalid_request(
                "allowed_models must contain at most 64 model IDs"
            )
        updated = source.to_dict()
        _ = updated.pop("allowed_tracks", None)
        updated["allowed_models"] = raw_models
        if "auto_adopt" in document:
            if not isinstance(document["auto_adopt"], bool):
                raise ControlHTTPError.invalid_request("auto_adopt must be a boolean")
            updated["auto_adopt"] = document["auto_adopt"]
        if "capacity_scope_ids" in document:
            scope_values = document["capacity_scope_ids"]
            if not isinstance(scope_values, list):
                raise ControlHTTPError.invalid_request("capacity_scope_ids must be an array")
            updated["capacity_scope_ids"] = cast("list[object]", scope_values)
        if "context_evidence" in document:
            evidence_values = document["context_evidence"]
            if not isinstance(evidence_values, list):
                raise ControlHTTPError.invalid_request("context_evidence must be an array")
            updated["context_evidence"] = cast("list[object]", evidence_values)
        try:
            replacement = SourceConfig.from_dict(updated)
            self._save_config(self._updated(sources=tuple(
                replacement if item.source_id == source_id else item
                for item in self._config.sources
            )))
        except (ValueError, ServerConfigError):
            raise ControlHTTPError.invalid_request(
                "invalid source policy; use unique model IDs, sorted scopes, "
                + "and valid exact-model context evidence"
            ) from None

    def sources_view(self) -> list[dict[str, object]]:
        """The read-only source view (D-053 point 10): no raw payloads."""
        views = {view["source_id"]: view for view in self._source_registry.source_view()}
        connected_workers = {state.worker_id for state in self._worker_endpoint.worker_connection_state() if state.connected}
        out: list[dict[str, object]] = []
        for source in self._config.sources:
            live = views.get(source.source_id, {})
            out.append(
                {
                    "source_id": source.source_id,
                    "label": source.label or source.source_id,
                    "kind": source.kind,
                    "worker_id": source.worker_id,
                    "auto_adopt": source.auto_adopt,
                    "allowed_models": list(source.allowed_models),
                    "capacity_scope_ids": list(source.capacity_scope_ids),
                    "context_evidence": [item.to_dict() for item in source.context_evidence],
                    "legacy_track_policy": bool(source.allowed_tracks),
                    "connected": source.worker_id in connected_workers,
                    "source_authenticated": live.get(
                        "source_authenticated", "unverified"
                    ),
                    "runtime_name": live.get("runtime_name"),
                    "runtime_version": live.get("runtime_version"),
                    "runtime_version_exact": bool(live.get("runtime_version_exact")),
                    "detected_models": live.get("models", []),
                    "routable": live.get("routable", 0),
                    "restricted": live.get("restricted", 0),
                    "discovered": live.get("discovered", 0),
                    "errors": live.get("errors", 0),
                    "errors_reported": live.get("errors_reported", False),
                    "retired": live.get("retired", []),
                    "observed_at": live.get("observed_at"),
                    # The worker-side actions are printed, never derived
                    # by the user: the ONE login command, the service
                    # install command (the normal deployment, issue
                    # #138), and the foreground run command (debugging).
                    # All three are required for their step — logging in
                    # alone never materializes models, and a foreground
                    # run next to an installed service fails closed on
                    # the state-directory lock.
                    "login_command": (
                        "scarcity-router-worker codex-login --source "
                        + source.source_id
                    ),
                    "install_command": (
                        "scarcity-router-worker service install --codex-source "
                        + source.source_id
                    ),
                    "run_command": (
                        "scarcity-router-worker run --codex-source "
                        + source.source_id
                    ),
                }
            )
        return out

    @_state_locked
    def service_remove_resource(self, resource_id: str) -> None:
        if self._config.resource_by_id(resource_id) is None:
            raise ControlHTTPError.not_found("unknown resource")
        resources = tuple(
            resource
            for resource in self._config.resources
            if resource.registration.identity.resource_id != resource_id
        )
        self._save_config(self._updated(resources=resources))

    @_state_locked
    def service_set_resource_enabled(self, resource_id: str, enabled: bool) -> None:
        if self._config.resource_by_id(resource_id) is None:
            raise ControlHTTPError.not_found("unknown resource")
        resources = tuple(
            (
                resource
                if resource.registration.identity.resource_id != resource_id
                else _with_enabled(resource, enabled)
            )
            for resource in self._config.resources
        )
        try:
            self._save_config(self._updated(resources=resources))
        except (ServerConfigError, ServerStoreError):
            raise
        except ValueError as exc:
            # Same classification as service_add_resource: a configuration
            # the composition cannot build (e.g. conflicting matrix
            # evidence re-enabled by this change) is a client-classifiable
            # administrator error, and the stored configuration keeps the
            # previously composed state.
            raise ControlHTTPError.invalid_request(str(exc)) from None

    @_state_locked
    def service_put_alias(self, alias: str, document: Mapping[str, object]) -> None:
        try:
            _ = v_safe_id(alias, "alias")
        except ValueError:
            raise ControlHTTPError.invalid_request("unsafe alias identifier") from None
        try:
            profile = ClientRoutingProfile.from_dict(dict(document))
        except (ValueError, ServerConfigError) as exc:
            raise ControlHTTPError.invalid_request(str(exc)) from None
        _, catalog_profiles, _version = load_configured_artifacts(
            self._catalog_path, self._model_policy_path
        )
        known = {definition.profile_id for definition in catalog_profiles.definitions}
        if profile.profile_id not in known:
            raise ControlHTTPError.invalid_request(
                "legacy profile aliases are unsupported; use explicit requirements and an exact model"
            )
        aliases = dict(self._config.aliases)
        aliases[alias] = profile
        self._save_config(self._updated(aliases=aliases))

    @_state_locked
    def service_delete_alias(self, alias: str) -> None:
        if alias not in self._config.aliases:
            raise ControlHTTPError.not_found("unknown alias")
        aliases = {
            name: profile
            for name, profile in self._config.aliases.items()
            if name != alias
        }
        self._save_config(self._updated(aliases=aliases))

    @_state_locked
    def service_issue_client_key(self, document: Mapping[str, object]) -> dict[str, object]:
        role = document.get("role", "inference")
        if role not in ("inference", "observer"):
            raise ControlHTTPError.invalid_request("role must be inference or observer")
        if role == "observer" and document.get("authorization") is not None:
            raise ControlHTTPError.invalid_request("observer keys cannot have inference authorization")
        resource_id = document.get("route_resource_id")
        expected_resource: ResourceIdentity | None = None
        if resource_id is None and any(key in document for key in ("route_resource_id", "expected_resource", "route_revision")):
            raise ControlHTTPError.invalid_request("route selection requires route_resource_id")
        if resource_id is not None:
            if role != "inference" or document.get("authorization") is not None:
                raise ControlHTTPError.invalid_request("route selection requires an inference key without an advanced grant")
            if not isinstance(resource_id, str) or not resource_id:
                raise ControlHTTPError.invalid_request("route_resource_id must identify a resource")
            try:
                expected_resource = ResourceIdentity.from_dict(document.get("expected_resource"))
            except (ValueError, CapacityValidationError):
                raise ControlHTTPError.invalid_request("expected_resource must be a current route identity") from None
            if expected_resource.resource_id != resource_id:
                raise ControlHTTPError.invalid_request("selected route does not match expected_resource")
            if not isinstance(document.get("route_revision"), str):
                raise ControlHTTPError.invalid_request("route_revision is required; refresh the route preview")
        observed_client = document.get("observe_route_client_id")
        if "observe_route_client_id" in document and (
            role != "observer" or not isinstance(observed_client, str)
            or observed_client not in self._store.active_client_key_hashes()
        ):
            raise ControlHTTPError.invalid_request("route observation requires an active inference client ID and observer role")
        execution_client = document.get("observe_execution_client_id")
        if "observe_execution_client_id" in document and (
            role != "observer" or "observe_route_client_id" in document or not isinstance(execution_client, str)
            or execution_client not in self._store.active_client_key_hashes()
        ):
            raise ControlHTTPError.invalid_request("execution-only observation requires an active inference client ID and no route grant")
        label = document.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ControlHTTPError.invalid_request("label is required")
        label = label.strip()
        if len(label) > 200:
            raise ControlHTTPError.invalid_request("label is too long")
        client_id = document.get("client_id")
        if client_id is None:
            client_id = f"client-{secrets.token_hex(4)}"
        if not isinstance(client_id, str):
            raise ControlHTTPError.invalid_request("client_id must be a string")
        try:
            _ = v_safe_id(client_id, "client_id")
        except ValueError:
            raise ControlHTTPError.invalid_request("unsafe client_id") from None
        if self._store.client_reserved(client_id):
            raise ControlHTTPError.conflict(f"client id {client_id!r} already exists")
        authorization = document.get("authorization")
        if resource_id is not None:
            application = self.current_application()
            snapshot = application.registry.registry_snapshot()
            matches = [entry for entry in snapshot.entries if entry.identity.resource_id == resource_id]
            if len(matches) != 1 or matches[0].identity != expected_resource:
                raise ControlHTTPError.invalid_request("selected resource is unavailable; refresh and select a current route")
            if document.get("route_revision") != self._client_route_revision(self._config, resource_id):
                raise ControlHTTPError.invalid_request("selected route changed; refresh the route preview")
            if administrator_resource_refusals(matches[0], application.admin_constraints):
                raise ControlHTTPError.invalid_request("selected resource is restricted by administrator policy")
            if not application.adapters.supports_resource(matches[0].identity):
                raise ControlHTTPError.invalid_request("selected resource has no configured execution adapter")
            authorization = ClientAuthorization(allowed_resources=(matches[0].identity,)).to_dict()
        if authorization is not None:
            try:
                grant = ClientAuthorization.from_dict(authorization)
            except RouteContractValidationError:
                raise ControlHTTPError.invalid_request(
                    "authorization must be a valid client grant; inference_only must be a boolean; strict_no_payg must be a boolean"
                ) from None
            except (ValueError, ServerConfigError) as exc:
                raise ControlHTTPError.invalid_request(str(exc)) from None
            authorizations = dict(self._config.client_authorizations)
            authorizations[client_id] = grant
            self._save_config(self._updated(client_authorizations=authorizations))
        key = new_client_key()
        self._store.add_client_key(
            client_id=client_id,
            key_hash=hash_client_key(key),
            label=label,
            created_at=format_utc(self._clock()),
            role=cast(str, role),
            observe_route_client_id=cast(str | None, observed_client),
            observe_execution_client_id=cast(str | None, execution_client),
        )
        self._rebuild_application()
        return {
            "status": "ok",
            "client_id": client_id,
            "api_key": key,
            **({"observe_route_client_id": observed_client} if role == "observer" else {}),
            **({"observe_execution_client_id": execution_client} if execution_client is not None else {}),
            "note": (
                "store this API key now; it is shown once and only its "
                + "SHA-256 hash is kept"
            ),
        }

    @_state_locked
    def service_cleanup_clients(self, document: Mapping[str, object]) -> int:
        selected = document.get("client_ids")
        if set(document) != {"client_ids", "confirm"} or document.get("confirm") is not True:
            raise ControlHTTPError.invalid_request("Confirm permanent removal of the selected revoked keys.")
        try:
            if not isinstance(selected, list) or not 1 <= len(cast(list[object], selected)) <= 100:
                raise ValueError
            ids = tuple(v_safe_id(item, "client_id") for item in cast(list[object], selected))
            if len(set(ids)) != len(ids):
                raise ValueError
        except ValueError:
            raise ControlHTTPError.invalid_request("Select 1 to 100 distinct revoked keys.") from None
        try:
            removed = self._store.cleanup_revoked_clients(ids, format_utc(self._clock()))
        except sqlite3.IntegrityError:
            raise ControlHTTPError.conflict(
                "Nothing removed. Remove linked observers first or include them after revocation."
            ) from None
        except (sqlite3.Error, ServerStoreError):
            raise ControlHTTPError(500, "store_error", "Cleanup failed. Refresh the key list before retrying.") from None
        if not removed:
            raise ControlHTTPError.conflict("Nothing removed. Refresh and select only revoked keys.")
        return len(ids)

    @_state_locked
    def service_revoke_client_key(self, client_id: str) -> None:
        application = self.current_application()
        directory = application.client_key_directory
        if directory is not None and client_id in directory.client_ids:
            directory = ClientKeyDirectory({
                other: directory.hash_for(other) for other in directory.client_ids if other != client_id
            })
        if not self._store.revoke_client_key(
            client_id=client_id, revoked_at=format_utc(self._clock())
        ):
            raise ControlHTTPError.not_found("unknown client id")
        # Publish the restriction under the state lock before any fallible rebuild.
        application.client_key_directory = directory
        self._rebuild_application()

    def service_initiate_pairing(self, document: Mapping[str, object]) -> dict[str, object]:
        """Issue one pairing code through the ONE pairing system (M05).

        The code is redeemed inside the worker protocol's verified-TLS
        handshake, which is also when the worker's per-device identity
        (``worker_id`` + credential) is created — so this response names
        no worker id; the workers view shows the device once it has
        paired.
        """
        label = document.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ControlHTTPError.invalid_request("label is required")
        try:
            pairing = self._worker_admin.begin_pairing(label=label.strip())
        except WorkerIdentityError as exc:
            if exc.code == "pairing_unavailable":
                raise ControlHTTPError.conflict(exc.message) from None
            raise ControlHTTPError.invalid_request(exc.message) from None
        except ValueError as exc:
            # The store's bounded-label validation: a client-classifiable
            # administrator error, never a bare 500.
            raise ControlHTTPError.invalid_request(str(exc)) from None
        expires_at = format_utc(
            datetime.fromisoformat(pairing.expires_at[:-1] + "+00:00")
        )
        return {
            "status": "ok",
            "pairing_code": pairing.pairing_code,
            "expires_at": expires_at,
            "note": (
                "enter this one-time code on the worker device together with "
                + "the server's worker-protocol URL; the worker pairs over "
                + "the verified-TLS protocol handshake and receives its "
                + "per-device credential there"
            ),
        }

    def service_rotate_worker_credential(self, worker_id: str) -> dict[str, object]:
        """Rotate one worker's per-device credential (shown once, here)."""
        try:
            credential = self._worker_admin.rotate_worker_credential(worker_id)
        except (WorkerIdentityError, ValueError):
            # ValueError: the store rejected the id as malformed (unknown
            # or malformed worker ids are both a plain 404, never a 500).
            raise ControlHTTPError.not_found("unknown worker") from None
        return {
            "status": "ok",
            "worker_id": worker_id,
            "worker_credential": credential,
            "note": (
                "deliver this new credential to the device now; it is shown "
                + "once and only its salted hash is kept"
            ),
        }

    def service_revoke_worker(self, worker_id: str) -> None:
        """Revoke via the M05 endpoint: identity revoked, sessions closed."""
        try:
            self._worker_endpoint.revoke_worker(worker_id)
        except (WorkerIdentityError, ValueError):
            # ValueError: the store rejected the id as malformed (same
            # mapping as rotation — a plain 404, never a 500).
            raise ControlHTTPError.not_found("unknown worker") from None

    def _worker_referenced(self, worker_id: str) -> bool:
        return any(item.worker_id == worker_id for item in self._config.sources) or any(
            item.worker_id == worker_id for item in self._config.resources
        )

    @_state_locked
    def service_delete_worker(self, worker_id: str) -> None:
        worker = self._worker_identity_store.get_identity(worker_id)
        if worker is None:
            raise ControlHTTPError.not_found("unknown worker")
        if worker.status != "revoked":
            raise ControlHTTPError.conflict("Revoke this worker before deleting it.")
        if self._worker_referenced(worker_id):
            raise ControlHTTPError.conflict("Remove this worker's source and resource references before deleting it.")
        try:
            self._worker_identity_store.delete_revoked(worker_id)
        except (WorkerIdentityError, ValueError):
            raise ControlHTTPError.conflict("Worker must exist and be revoked before deletion.") from None

    # ── Views ────────────────────────────────────────────────────────────

    def _state_document(self) -> dict[str, object]:
        store_records = self._store.list_client_keys()
        active = sum(1 for record in store_records if record.revoked_at is None)
        return {
            "admin_configured": self.admin_configured(),
            "providers": len(self._config.providers),
            "resources_enabled": sum(
                1 for resource in self._config.resources if resource.enabled
            ),
            "resources_disabled": sum(
                1 for resource in self._config.resources if not resource.enabled
            ),
            "aliases": len(self._config.aliases),
            "client_keys_active": active,
            "client_keys_revoked": len(store_records) - active,
            "workers": len(self._worker_admin.list_workers()),
            "adapters_ready": list(self._adapters.registered_channels()),
            "versions": self._versions(),
            "quota_safety": "control and diagnostic reads never consume inference quota",
        }

    def _versions(self) -> dict[str, object]:
        from . import get_version

        return {
            "scarcity_router": self._version if self._version else get_version(),
            "server_store_schema": self._store.schema_version(),
            "execution_surface": EXECUTION_SURFACE_VERSION,
        }

    def _providers_view(self) -> list[dict[str, object]]:
        return [
            {
                "provider_id": provider.provider_id,
                "adapter_id": provider.adapter_id,
                "base_url": provider.base_url,
                "label": provider.label,
                "credential_configured": self._store.has_provider_secret(
                    provider.provider_id
                ),
            }
            for provider in self._config.providers
        ]

    def _resources_view(self) -> list[dict[str, object]]:
        ladders = {
            ladder.resource_id: ladder for ladder in self.build_diagnostics().resources
        }
        view: list[dict[str, object]] = []
        for resource in self._config.resources:
            resource_id = resource.registration.identity.resource_id
            ladder = ladders.get(resource_id)
            view.append(
                {
                    "resource_id": resource_id,
                    "identity": resource.registration.identity.to_dict(),
                    "enabled": resource.enabled,
                    "endpoint_id": resource.endpoint_id,
                    "worker_id": resource.worker_id,
                    "freshness_ttl_seconds": resource.registration.freshness_ttl_seconds,
                    "ladder": ladder.to_dict() if ladder is not None else None,
                }
            )
        return view

    def _aliases_view(self) -> list[dict[str, object]]:
        return [
            {
                "alias": alias,
                "profile_id": profile.profile_id,
                "allowed_providers": (
                    list(profile.allowed_providers)
                    if profile.allowed_providers is not None
                    else None
                ),
            }
            for alias, profile in sorted(self._config.aliases.items())
        ]

    def _clients_view(self) -> list[dict[str, object]]:
        return [
            {
                "client_id": record.client_id,
                "label": record.label,
                "created_at": record.created_at,
                "revoked_at": record.revoked_at,
                "role": record.role,
                **({"observe_route_client_id": record.observe_route_client_id} if record.role == "observer" else {}),
                **({"observe_execution_client_id": record.observe_execution_client_id}
                   if record.observe_execution_client_id is not None else {}),
                "authorization": (
                    self._config.client_authorizations[record.client_id].to_dict()
                    if record.role == "inference" and record.client_id in self._config.client_authorizations
                    else None
                ),
            }
            for record in self._store.list_client_keys()
        ]

    def _workers_view(self) -> list[dict[str, object]]:
        """The M05 pairing store's state plus the endpoint's live state.

        ``status``/``created_at``/``credential_rotated_at`` come from the
        ONE pairing system (M05's identity store); ``connected`` and
        ``last_connected_at`` come from the worker endpoint's real
        session table and authentication liveness stamps — never from a
        second connection bookkeeping.
        """
        endpoint_state = {
            state.worker_id: state
            for state in self._worker_endpoint.worker_connection_state()
        }
        view: list[dict[str, object]] = []
        for record in self._worker_admin.list_workers():
            state = endpoint_state.get(record.worker_id)
            view.append(
                {
                    "worker_id": record.worker_id,
                    "label": record.label,
                    "status": record.status,
                    "can_delete": record.status == "revoked" and not self._worker_referenced(record.worker_id),
                    "created_at": record.created_at,
                    "credential_rotated_at": record.credential_rotated_at,
                    "connected": state.connected if state is not None else False,
                    "last_connected_at": (
                        state.last_connected_at if state is not None else None
                    ),
                }
            )
        return view

    # ── Public accessors used by the web UI ──────────────────────────────

    @property
    def is_tls(self) -> bool:
        return self._tls

    def create_session_cookie(self) -> str:
        return self._create_admin_session()

    def clear_session_cookie(self) -> str:
        return self._clear_session_cookie()

    def state_document(self) -> dict[str, object]:
        return self._state_document()

    def providers_view(self) -> list[dict[str, object]]:
        return self._providers_view()

    def resources_view(self) -> list[dict[str, object]]:
        return self._resources_view()

    def limits_view(self) -> dict[str, int]:
        return self._config.limits.to_dict()

    def aliases_view(self) -> list[dict[str, object]]:
        return self._aliases_view()

    def clients_view(self) -> list[dict[str, object]]:
        return self._clients_view()

    @_state_locked
    def client_routes_view(self) -> list[dict[str, object]]:
        application = self.current_application()
        return [
            {"identity": entry.identity.to_dict(), "route_revision": self._client_route_revision(
                self._config, entry.identity.resource_id
            ), "adapter_configured": application.adapters.supports_resource(entry.identity), "administrator_refusals": list(
                administrator_resource_refusals(entry, application.admin_constraints)
            )}
            for entry in application.registry.registry_snapshot().entries
        ]

    @staticmethod
    def _without_scoped_resources(config: ServerConfiguration, resource_ids: set[str]) -> ServerConfiguration:
        if not resource_ids:
            return config
        authorizations = dict(config.client_authorizations)
        for client_id, grant in authorizations.items():
            if grant.allowed_resources is None:
                continue
            retained = tuple(identity for identity in grant.allowed_resources if identity.resource_id not in resource_ids)
            if retained != grant.allowed_resources:
                authorizations[client_id] = replace(grant, allowed_resources=retained)
        return config if authorizations == config.client_authorizations else replace(
            config, client_authorizations=authorizations,
            scoped_source_misses={key: value for key, value in config.scoped_source_misses.items() if key not in resource_ids},
        )

    def _reconcile_scoped_source_misses(
        self, config: ServerConfiguration, inventories: tuple[ModelInventoryReport, ...],
    ) -> ServerConfiguration:
        """Retain authenticated miss counts only for identities in scoped grants."""
        tracked: dict[str, set[ResourceIdentity]] = {}
        for grant in config.client_authorizations.values():
            for identity in grant.allowed_resources or ():
                if identity.channel == "worker_bridged" and is_source_resource_id(identity.resource_id):
                    tracked.setdefault(identity.resource_id, set()).add(identity)
        misses = dict(config.scoped_source_misses)
        invalidated: set[str] = set()
        for inventory in inventories:
            for source in inventory.sources:
                if source.auth_state != "authenticated" or not self._source_registry.accepts_source_inventory(
                    inventory.worker_id, source
                ):
                    continue
                models = {model.slug: model for model in source.models}
                for resource_id, identities in tracked.items():
                    if resource_id.partition(":")[0] != source.source_id:
                        continue
                    if any(identity.model not in models for identity in identities):
                        count = misses.get(resource_id, 0) + 1
                        if count >= RETIRE_AFTER_MISSES:
                            invalidated.add(resource_id)
                            _ = misses.pop(resource_id, None)
                        else:
                            misses[resource_id] = count
                        continue
                    _ = misses.pop(resource_id, None)
                    for identity in identities:
                        efforts = models[identity.model].reasoning_efforts
                        if (identity.variant is not None and any(effort in REASONING_EFFORTS for effort in efforts)
                                and identity.variant not in efforts):
                            invalidated.add(resource_id)
                            break
        updated = self._without_scoped_resources(config, invalidated)
        misses = {key: value for key, value in misses.items() if key not in invalidated}
        return updated if misses == updated.scoped_source_misses else replace(updated, scoped_source_misses=misses)

    @staticmethod
    def _client_route_binding(
        config: ServerConfiguration, resource_id: str, identity: ResourceIdentity | None = None,
    ) -> object:
        resource = config.resource_by_id(resource_id)
        if resource is not None:
            provider = config.provider_by_id(resource.endpoint_id) if resource.endpoint_id else None
            endpoint = None if provider is None else {"adapter_id": provider.adapter_id, "base_url": provider.base_url}
            return {"identity": resource.registration.identity.to_dict(), "endpoint_id": resource.endpoint_id,
                    "worker_id": resource.worker_id, "local_adapter_id": resource.local_adapter_id, "endpoint": endpoint}
        for source in config.sources:
            if resource_id.startswith(source.source_id + ":"):
                if identity is not None:
                    variant = PLAN_LANE_VARIANT if identity.variant is None else identity.variant
                    source = replace(
                        source,
                        allowed_models=tuple(model for model in source.allowed_models if model == identity.model),
                        context_evidence=tuple(
                            item for item in source.context_evidence
                            if item.model == identity.model and item.variant == variant
                        ),
                    )
                return source.to_dict()
        return None

    def _client_route_revision(self, config: ServerConfiguration, resource_id: str) -> str | None:
        binding = self._client_route_binding(config, resource_id)
        if binding is None:
            return None
        encoded = json.dumps(
            {"binding": binding, "lifecycle_epoch": self._store.current_observer_resource_epoch()},
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def workers_view(self) -> list[dict[str, object]]:
        return self._workers_view()

    def connection_test_document(self, resource_id: str) -> dict[str, object]:
        return self._connection_test_document(resource_id)

    def known_profile_ids(self) -> tuple[str, ...]:
        """Return configured profile IDs; legacy global profiles are unavailable."""
        _, profiles, _version = load_configured_artifacts(
            self._catalog_path, self._model_policy_path
        )
        return tuple(
            sorted({definition.profile_id for definition in profiles.definitions})
        )

    @_state_locked
    def import_client_key_hash(
        self,
        *,
        client_id: str,
        key_hash: str,
        label: str,
        created_at: str,
    ) -> bool:
        """One-time migration seam (``--import-client-keys``).

        Copies one pre-hashed client key into the store; existing ids are
        kept (``False``) so an import can never overwrite store state.
        """
        if self._store.client_reserved(client_id, key_hash):
            return False
        self._store.add_client_key(
            client_id=client_id,
            key_hash=key_hash,
            label=label,
            created_at=created_at,
        )
        self._rebuild_application()
        return True

    # ── Connection and generation tests ──────────────────────────────────

    def _connection_test_document(self, resource_id: str) -> dict[str, object]:
        """The quota-free connection test over real seam data.

        Configuration checks come from the store and the ONE pairing
        system; when an M04 provider binding exists and its preset
        evidences a health endpoint, the test additionally probes it
        through the adapter's read-only ``probe_health`` (never an
        inference request, never quota). Anything not wired here stays
        honestly absent from the checks rather than reported fake-green.
        """
        with self._state_lock:
            resource = self._config.resource_by_id(resource_id)
            generation = self._application_generation
            probe_adapter = self._adapters.resolve("server_direct_http")
        if resource is None:
            raise ControlHTTPError.not_found("unknown resource")
        checks: list[dict[str, object]] = []
        identity = resource.registration.identity

        def record(name: str, passed: bool, detail: str, remediation: str) -> None:
            checks.append(
                {
                    "check": name,
                    "passed": passed,
                    "detail": detail,
                    "remediation": None if passed else remediation,
                }
            )

        record(
            "enabled",
            resource.enabled,
            "resource is enabled" if resource.enabled else "resource is disabled",
            "enable the resource before testing",
        )
        probed = False
        if identity.channel in ("worker_bridged", "local_app_adapter"):
            worker = (
                self._worker_identity_store.get_identity(resource.worker_id)
                if resource.worker_id is not None
                else None
            )
            paired = worker is not None and worker.status == "active"
            record(
                "worker_paired",
                paired,
                "an active worker identity is bound"
                if paired
                else "no active worker identity is bound",
                "pair a worker and bind it to this resource",
            )
            connected = resource.worker_id is not None and any(
                state.worker_id == resource.worker_id
                for state in self._worker_endpoint.worker_connection_state()
                if state.connected
            )
            record(
                "worker_connected",
                connected,
                "the bound worker is connected"
                if connected
                else "the bound worker is not connected",
                "start the worker runtime; it connects out to this server "
                + "(worker-protocol listener)",
            )
        else:
            bound = resource.endpoint_id is not None
            record(
                "endpoint_bound",
                bound,
                "a provider endpoint is bound" if bound else "no endpoint is bound",
                "add a provider endpoint and bind it to this resource",
            )
            credential_required = True
            if bound and resource.endpoint_id is not None:
                provider = self._config.provider_by_id(resource.endpoint_id)
                from .providers.openai_http_presets import preset_by_id

                preset = (
                    preset_by_id(provider.adapter_id)
                    if provider is not None
                    else None
                )
                if preset is not None:
                    credential_required = preset.policy.requires_credential
            stored = (
                resource.endpoint_id is not None
                and self._store.has_provider_secret(resource.endpoint_id)
            )
            if credential_required or stored:
                record(
                    "credential_present",
                    stored,
                    "a credential is stored for the endpoint"
                    if stored
                    else "no credential is stored for the endpoint",
                    "set the provider credential through the providers page",
                )
            if bound and identity.channel == "server_direct_http":
                probed, probe_result = self._probe_provider_health(resource, record, probe_adapter)
                self._record_probe_observation(resource, probe_result, generation)
        passed = all(bool(check["passed"]) for check in checks)
        return {
            "resource_id": resource_id,
            "result": "passed" if passed else "failed",
            "checks": checks,
            "quota_consumed": False,
            "note": (
                "quota-free test over the configured seams (the M05 worker "
                + "endpoint or the M04 adapter's read-only health probe); "
                + "never an inference request"
                if probed
                else (
                    "quota-free test; no readiness probe ran for this "
                    + "resource (no adapter is composed for its channel), "
                    + "so no provider request was made"
                    if identity.channel == "server_direct_http"
                    and resource.endpoint_id is not None
                    else (
                        "configuration-level test only: no provider request "
                        + "was made and no inference quota was consumed"
                    )
                )
            ),
        }

    def _probe_provider_health(
        self,
        resource: ResourceConfig,
        record: Callable[[str, bool, str, str], None],
        adapter: object,
    ) -> tuple[bool, "HealthProbeResult | None"]:
        """Run the M04 adapter's quota-free readiness probe when possible.

        Returns ``(ran, result)``: a probe actually ran (its check is
        appended and the outcome is recorded as an observation by the
        caller) versus the states where nothing was probed — unbound,
        no adapter composed for the channel. Those stay honestly absent
        from the check list rather than reported fake-green.
        """
        if not isinstance(adapter, OpenAICompatibleHttpAdapter):
            return False, None
        result = adapter.probe_health(
            resource.registration.identity.resource_id
        )
        if result.status == "unsupported_preset":
            return False, None
        if result.status == "refused":
            record(
                "provider_health",
                False,
                result.note or "no provider binding is configured",
                "bind a provider endpoint (with the M04 preset) to this "
                + "resource",
            )
            return True, result
        passed = result.status == "ok"
        record(
            "provider_health",
            passed,
            result.note or f"health probe status: {result.status}",
            "verify the endpoint's origin, credential and reachability",
        )
        return True, result

    def _run_generation_test(self, resource_id: str) -> dict[str, object]:
        resource = self._config.resource_by_id(resource_id)
        if resource is None:
            raise ControlHTTPError.not_found("unknown resource")
        if self._generation_tester is None:
            raise ControlHTTPError.conflict(
                "no execution adapter can serve a generation test for this "
                + "resource yet; configure the resource's execution adapter "
                + "(generic HTTP adapter or worker transport) first"
            )
        return self._generation_tester(resource)

    # ── Diagnostics and export ───────────────────────────────────────────

    def build_diagnostics(self) -> DiagnosticsReport:
        """The shared diagnostics report (UI page and control JSON)."""
        from . import get_version

        active_keys = [
            record
            for record in self._store.list_client_keys()
            if record.revoked_at is None
        ]
        connection_state = {
            state.worker_id: state
            for state in self._worker_endpoint.worker_connection_state()
        }
        return collect_server_diagnostics(
            ServerDiagnosticsInputs(
                configuration=self._config,
                registry_snapshot=(
                    self.current_application().registry.registry_snapshot()
                ),
                constraints=self._config.admin_constraints,
                paired_worker_ids=frozenset(
                    record.worker_id
                    for record in self._worker_admin.list_workers()
                    if record.status == "active"
                ),
                channels_with_adapters=frozenset(self._adapters.registered_channels()),
                endpoints_with_credentials=frozenset(
                    provider.provider_id
                    for provider in self._config.providers
                    if self._store.has_provider_secret(provider.provider_id)
                ),
                pairings=tuple(
                    {
                        "worker_id": record.worker_id,
                        "label": record.label,
                        "status": record.status,
                        "connected": (
                            connection_state[record.worker_id].connected
                            if record.worker_id in connection_state
                            else False
                        ),
                        "last_connected_at": (
                            connection_state[record.worker_id].last_connected_at
                            if record.worker_id in connection_state
                            else None
                        ),
                    }
                    for record in self._worker_admin.list_workers()
                ),
                store_schema_version=self._store.schema_version(),
                store_error=None,
                admin_configured=self.admin_configured(),
                active_client_keys=len(active_keys),
                revoked_client_keys=len(self._store.list_client_keys())
                - len(active_keys),
                now=self._clock(),
                version=self._version if self._version else get_version(),
                provider_endpoints=self._config.providers,
            )
        )

    def export_document(self) -> dict[str, object]:
        """The secret-free configuration export (single source of truth).

        The configuration document never contains secrets, so the export
        is safe by construction: provider credentials live only in the
        store's dedicated table and are referenced by provider id; client
        keys and worker tokens exist only as hashes and are not exported.
        """
        return {
            "schema_version": 1,
            "generated_at": format_utc(self._clock()),
            "configuration": self._config.to_document(),
            "versions": self._versions(),
            "secret_policy": (
                "this export never contains provider credentials, client "
                + "keys or worker tokens"
            ),
        }

    # ── Configuration persistence and application rebuild ────────────────

    def _updated(
        self,
        *,
        providers: tuple[ProviderEndpointConfig, ...] | None = None,
        resources: tuple[ResourceConfig, ...] | None = None,
        sources: tuple[SourceConfig, ...] | None = None,
        aliases: Mapping[str, ClientRoutingProfile] | None = None,
        client_authorizations: Mapping[str, ClientAuthorization] | None = None,
        admin_constraints: AdministratorConstraints | None = None,
        limits: GatewayLimits | None = None,
        audit_retention: AuditRetention | None = None,
        pairing_code_ttl_seconds: int | None = None,
        session_ttl_seconds: int | None = None,
    ) -> ServerConfiguration:
        """One configuration record with the given fields replaced."""
        grants = self._config.client_authorizations if client_authorizations is None else client_authorizations
        scoped_ids = {resource.resource_id for grant in grants.values() for resource in (grant.allowed_resources or ())
                      if resource.channel == "worker_bridged"}
        return ServerConfiguration(
            providers=(
                self._config.providers if providers is None else providers
            ),
            resources=(
                self._config.resources if resources is None else resources
            ),
            sources=(self._config.sources if sources is None else sources),
            aliases=self._config.aliases if aliases is None else aliases,
            client_authorizations=grants,
            scoped_source_misses={key: value for key, value in self._config.scoped_source_misses.items() if key in scoped_ids},
            admin_constraints=(
                self._config.admin_constraints
                if admin_constraints is None
                else admin_constraints
            ),
            limits=self._config.limits if limits is None else limits,
            audit_retention=(
                self._config.audit_retention
                if audit_retention is None
                else audit_retention
            ),
            pairing_code_ttl_seconds=(
                self._config.pairing_code_ttl_seconds
                if pairing_code_ttl_seconds is None
                else pairing_code_ttl_seconds
            ),
            session_ttl_seconds=(
                self._config.session_ttl_seconds
                if session_ttl_seconds is None
                else session_ttl_seconds
            ),
        )

    @_producer_write
    def _save_config(self, config: ServerConfiguration) -> None:
        """Validate, apply, then persist one configuration version.

        Every check runs BEFORE any state mutation so a configuration the
        composition cannot build (unknown preset, unparseable origin,
        unknown worker, conflicting compatibility evidence for one frozen
        D-043 key) is rejected as a client-classifiable error, never
        reaches the durable store and never half-applies in memory: what
        passed composition here will pass again on restart, and the
        previously composed application keeps serving untouched.
        """
        config.validate_no_router_loop(self._own_origins)
        validate_execution_configuration(
            config,
            worker_id_exists=self._worker_id_exists,
        )
        # The compatibility matrix is composed from the candidate
        # configuration ahead of the rebuild: its typed
        # CompositionError (conflicting evidence for one D-043 key)
        # must abort the save before self._config changes, or a
        # rejected configuration would poison every later save.
        _ = build_compatibility_cells(
            config, provider_secret_reader=self._store.get_provider_secret
        )
        previous_config = self._config
        scoped = dict(config.client_authorizations)
        for client_id, grant in scoped.items():
            if grant.allowed_resources is None:
                continue
            retained = tuple(
                identity for identity in grant.allowed_resources
                if self._client_route_binding(previous_config, identity.resource_id, identity) is not None
                and self._client_route_binding(previous_config, identity.resource_id, identity)
                == self._client_route_binding(config, identity.resource_id, identity)
            )
            if retained != grant.allowed_resources:
                scoped[client_id] = replace(grant, allowed_resources=retained)
        if scoped != config.client_authorizations:
            scoped_ids = {resource.resource_id for grant in scoped.values() for resource in (grant.allowed_resources or ())
                          if resource.channel == "worker_bridged"}
            config = replace(config, client_authorizations=scoped,
                             scoped_source_misses={key: value for key, value in config.scoped_source_misses.items()
                                                   if key in scoped_ids})
        misses = dict(config.scoped_source_misses)
        for grant in config.client_authorizations.values():
            for identity in grant.allowed_resources or ():
                if identity.channel != "worker_bridged":
                    continue
                count = self._source_registry.authenticated_miss_count(identity.resource_id.partition(":")[0], identity.model)
                if count > misses.get(identity.resource_id, 0):
                    misses[identity.resource_id] = count
        if misses != config.scoped_source_misses:
            config = replace(config, scoped_source_misses=misses)
        source_wide_invalidations: set[str] = set()
        allowed_model_changes: dict[str, set[str]] = {}
        removed_model_changes: dict[str, set[str]] = {}
        context_evidence_changes: dict[str, set[tuple[str, str]]] = {}
        for previous in previous_config.sources:
            current = config.source_by_id(previous.source_id)
            if current is None:
                source_wide_invalidations.add(previous.source_id)
                continue
            material_rebind = (
                current.kind != previous.kind or current.worker_id != previous.worker_id
                or current.entitlement != previous.entitlement
                or current.quota_pool_id != previous.quota_pool_id
                or current.auto_adopt != previous.auto_adopt
                or current.allowed_tracks != previous.allowed_tracks
                or current.capacity_scope_ids != previous.capacity_scope_ids
            )
            if material_rebind:
                source_wide_invalidations.add(previous.source_id)
                continue
            changed_models = set(previous.allowed_models) ^ set(current.allowed_models)
            if changed_models:
                allowed_model_changes[previous.source_id] = changed_models
            removed_models = set(previous.allowed_models) - set(current.allowed_models)
            if removed_models:
                removed_model_changes[previous.source_id] = removed_models
            previous_evidence = {(item.model, item.variant): item for item in previous.context_evidence}
            current_evidence = {(item.model, item.variant): item for item in current.context_evidence}
            changed_evidence = {
                key for key in previous_evidence.keys() | current_evidence.keys()
                if previous_evidence.get(key) != current_evidence.get(key)
            }
            if changed_evidence:
                context_evidence_changes[previous.source_id] = changed_evidence
        policy_source_ids = set(allowed_model_changes) | set(context_evidence_changes)
        retained_policy_models = self._store.observer_source_resource_models(
            tuple(sorted(policy_source_ids))
        )
        source_policy_resource_ids: set[str] = set()
        source_policy_observation_clear_resource_ids: set[str] = set()
        models_by_resource: dict[str, set[tuple[str, str | None]]] = {}
        for resource_id, model_variants in retained_policy_models.items():
            if model_variants is None:
                source_wide_invalidations.add(resource_id.partition(":")[0])
            else:
                models_by_resource.setdefault(resource_id, set()).update(model_variants)
        for registration in self._source_registry.derived_registrations():
            if is_source_resource_id(registration.identity.resource_id):
                models_by_resource.setdefault(registration.identity.resource_id, set()).add(
                    (registration.identity.model, registration.identity.variant)
                )
        for resource_id, observation in self._observations.items():
            if is_source_resource_id(resource_id):
                models_by_resource.setdefault(resource_id, set()).add(
                    (observation.identity.model, observation.identity.variant)
                )
        for resource_id, model_variants in models_by_resource.items():
            source_id = resource_id.partition(":")[0]
            allowed_models = allowed_model_changes.get(source_id, set())
            removed_models = removed_model_changes.get(source_id, set())
            changed_evidence = context_evidence_changes.get(source_id, set())
            for model, variant in model_variants:
                evidence_variant = PLAN_LANE_VARIANT if variant is None else variant
                if model in allowed_models or (model, evidence_variant) in changed_evidence:
                    source_policy_resource_ids.add(resource_id)
                if model in removed_models:
                    source_policy_observation_clear_resource_ids.add(resource_id)
        changed_sources = set(source_wide_invalidations)
        source_ids_to_invalidate = set(source_wide_invalidations)
        source_ids_to_invalidate.update(
            source.source_id for source in config.sources
            if previous_config.source_by_id(source.source_id) is None
        )
        changed_resources = {
            previous.registration.identity.resource_id for previous in previous_config.resources
            if (current := config.resource_by_id(previous.registration.identity.resource_id)) is None
            or not current.enabled or current.worker_id != previous.worker_id
            or current.registration.identity != previous.registration.identity
            or current.endpoint_id != previous.endpoint_id
            or current.local_adapter_id != previous.local_adapter_id
            or (previous.endpoint_id is not None and
                previous_config.provider_by_id(previous.endpoint_id) != config.provider_by_id(previous.endpoint_id))
        }
        previous_resources = {item.registration.identity.resource_id: item for item in previous_config.resources}
        current_resources = {item.registration.identity.resource_id: item for item in config.resources}
        resource_ids = previous_resources.keys() | current_resources.keys()
        resource_incarnations = {resource_id for resource_id in resource_ids
            if previous_resources.get(resource_id) != current_resources.get(resource_id)}
        resource_incarnations.update(
            previous.registration.identity.resource_id for previous in previous_config.resources
            if previous.endpoint_id is not None
            and previous_config.provider_by_id(previous.endpoint_id) != config.provider_by_id(previous.endpoint_id)
        )
        observer_resource_ids = set(resource_incarnations) | source_policy_resource_ids
        if source_wide_invalidations:
            for registration in self._source_registry.derived_registrations():
                resource_id = registration.identity.resource_id
                if (is_source_resource_id(resource_id)
                        and resource_id.partition(":")[0] in source_wide_invalidations):
                    observer_resource_ids.add(resource_id)
        changed_resources.update(source_policy_observation_clear_resource_ids)

        previous_source_registry = self._source_registry
        previous_observations = self._observations
        previous_application = self._application
        previous_adapters = self._adapters
        previous_generation = self._application_generation
        self._source_registry = copy.deepcopy(previous_source_registry)
        self._observations = dict(previous_observations)
        try:
            for resource_id in tuple(self._observations):
                if resource_id in changed_resources or (
                    is_source_resource_id(resource_id) and resource_id.partition(":")[0] in changed_sources
                ):
                    _ = self._observations.pop(resource_id, None)
            self._config = config
            self._rebuild_application()
            self._store.save_configuration_document(
                config.to_document(),
                at=format_utc(self._clock()),
                observer_resource_ids=tuple(sorted(observer_resource_ids)),
                observer_source_ids=tuple(sorted(source_ids_to_invalidate)),
                advance_observer_epoch=config != previous_config,
            )
            self._sink.update_retention(config.audit_retention)
        except Exception:
            self._config = previous_config
            self._source_registry = previous_source_registry
            self._observations = previous_observations
            self._application = previous_application
            self._adapters = previous_adapters
            self._application_generation = previous_generation
            self._sink.update_retention(previous_config.audit_retention)
            raise

    def _worker_id_exists(self, worker_id: str) -> bool:
        """Whether the M05 pairing store knows this worker device."""
        return self._worker_identity_store.get_identity(worker_id) is not None

    @_producer_write
    def _rebuild_application(self) -> None:
        """Rebuild the GatewayApplication from the current configuration.

        This is the seam between administrator configuration and the M03
        coordinator: routing artifacts load through the shared application
        loader, enabled resources are (re-)registered, observations for
        still-registered resources are re-applied, both authorization
        layers plus the client-key directory come from the authoritative
        configuration, and the execution adapters AND the compatibility
        matrix are composed from that same configuration through
        :mod:`scarcity_router.server_composition` (M04 HTTP adapter from
        provider endpoints plus store-held credentials, with each bound
        resource's evidenced preset cells; M05 worker-bridged adapter
        from resource→worker bindings, with the reviewed M06 Codex
        evidence cells keyed to each Codex resource's physical model). No
        selection or routing logic exists here.
        """
        catalog, profiles, profile_policy_version = load_configured_artifacts(
            self._catalog_path, self._model_policy_path
        )
        # D-053: source-derived state participates like configured
        # registrations — the derived set is recomputed from the latest
        # inventories with explicit administrator grants.
        self._source_registry.sync_configuration(self._config.sources)
        catalog = self._source_registry.derived_catalog_entries(catalog)
        catalog = add_configured_resources(catalog, self._config.enabled_registrations(), attested_efforts={
            resource.registration.identity.resource_id: effort
            for resource in self._config.resources
            if resource.enabled and resource.endpoint_id is not None
            and (effort := attested_strata_effort(resource, self._config.provider_by_id(resource.endpoint_id))) is not None
        })
        derived_registrations = self._source_registry.derived_registrations()
        derived_ids = {registration.identity.resource_id for registration in derived_registrations}
        for resource_id in tuple(self._observations):
            if is_source_resource_id(resource_id) and resource_id not in derived_ids:
                _ = self._observations.pop(resource_id, None)
        registry = ResourceRegistry(clock=self._registry_clock)
        for registration in self._config.enabled_registrations():
            resource_id = registration.identity.resource_id
            registry.register(registration)
            observation = self._observations.get(resource_id)
            if observation is not None:
                registry.apply_snapshot(observation)
        for registration in derived_registrations:
            resource_id = registration.identity.resource_id
            registry.register(registration)
            observation = self._observations.get(resource_id)
            if observation is not None:
                registry.apply_snapshot(observation)
        directory = ClientKeyDirectory(self._store.active_client_key_hashes())
        policy = self._default_policy()
        self._adapters = build_adapter_registry(
            self._config,
            provider_secret_reader=self._store.get_provider_secret,
            worker_endpoint=self._worker_endpoint,
            source_registry=self._source_registry,
        )
        self._application = GatewayApplication(
            catalog=catalog,
            replaced_application=self._application,
            profiles=profiles,
            profile_policy_version=profile_policy_version,
            policy=policy,
            registry=registry,
            capacity_source=self._capacity_source,
            compatibility_cells=build_compatibility_cells(
                self._config,
                provider_secret_reader=self._store.get_provider_secret,
                source_registry=self._source_registry,
            ),
            admin_constraints=self._config.admin_constraints,
            aliases=RoutingAliasTable(dict(self._config.aliases)),
            adapters=self._adapters,
            audit=self._sink,
            limits=self._config.limits,
            client_key_directory=directory,
            client_authorizations=self._config.client_authorizations,
            authority_source=self._current_execution_authority,
            application_source=self.current_application,
            clock=self._clock,
            continuations=self._continuations,
            continuation_capability_source=self._continuation_capable_resources,
            mi_server=self._mi_server,
        )
        self._application_generation += 1

    def _current_execution_authority(
        self, client_id: str,
    ) -> tuple[ResourceRegistry, AdministratorConstraints, ClientAuthorization, AdapterRegistry]:
        # Read one published application, not a mixture of rebuilding config
        # and an admitted request's old registry/adapters. No reranking occurs.
        application = self.current_application()
        directory = application.client_key_directory
        if directory is None or client_id not in directory.client_ids:
            raise GatewayError.permission(
                "the inference client's authority has been revoked", code="unauthorized_target",
            )
        grants = application.client_authorizations
        grant = ClientAuthorization() if grants is None else grants.get(client_id, ClientAuthorization())
        return application.registry, application.admin_constraints, grant, application.adapters

    def _continuation_capable_resources(self) -> frozenset[str]:
        """The D-062 live worker-continuation capability fact (review
        round 2, finding 3): the worker_bridged resource ids of the
        CURRENT registry whose owning worker session has negotiated
        protocol version 3. Computed fresh per request through the
        endpoint's dispatch-authorization path; never cached, never a
        matrix mutation."""
        application = self.current_application()
        snapshot = application.registry.registry_snapshot()
        resource_ids = [
            entry.identity.resource_id
            for entry in snapshot.entries
            if entry.identity.channel == "worker_bridged"
        ]
        return self._worker_endpoint.continuation_capable_resource_ids(
            resource_ids
        )

    def expire_continuations(self) -> tuple[str, ...]:
        """The D-062 continuation reaper tick (the liveness loop calls it):
        expire due continuations and cancel their worker-side turns."""
        return self._continuations.expire_due(
            datetime.now(timezone.utc)
        )

    @staticmethod
    def _capacity_source(
        now: str,
    ) -> tuple[tuple[CapacitySnapshot, ...], tuple[ExecutionEligibility, ...]]:
        """Honest empty execution-state source until real collection lands.

        The M03 deployment default: the execution-side registry reports
        what the administrator configured and nothing more; execution
        adapters (M04/M05) supply real observations later. The
        recommendation-side collectors are a separate, independent seam.
        """
        _ = now
        return ((), ())

    # ── Observation seam (collectors / M05 transport) ────────────────────

    @_producer_write
    def apply_resource_observation(self, snapshot: ResourceStateSnapshot) -> None:
        """Record one normalized observation (collector or M05 transport).

        The observation is retained across configuration rebuilds and
        applied to the live registry. Observations can never redefine a
        resource: the registry fails closed on unregistered or mismatched
        identities.
        """
        self.current_application().registry.apply_snapshot(snapshot)
        self._observations[snapshot.identity.resource_id] = snapshot

    # ── Server-direct readiness observations (M01 refresh seam) ──────────

    #: Probe outcome → resource-health status. ``refused`` and
    #: ``unsupported_preset`` map to nothing: nothing was observed, and
    #: the resource stays honestly unobserved.
    _PROBE_OUTCOME_TO_HEALTH: Mapping[str, str] = {
        "ok": "ok",
        "auth_rejected": "auth_required",
        "unreachable": "unavailable",
        "schema_drift": "schema_changed",
    }

    @_state_locked
    def _record_probe_observation(
        self,
        resource: ResourceConfig,
        result: "HealthProbeResult | None",
        generation: int,
    ) -> None:
        """Record one readiness probe as the resource's observation.

        The M01 contract deliberately carries no background refresh: the
        registry exposes ``refresh_due`` and the server's request loop
        (and the connection test) observe due resources through this
        seam. Non-``ok`` outcomes are recorded honestly — an endpoint
        that rejects the credential, answers 404 on the documented path
        or cannot be reached is EXACTLY the state the acceptance ladder
        and execution admission must see. A probe that could not run
        changes nothing.
        """
        if result is None or generation != self._application_generation:
            return
        health_status = self._PROBE_OUTCOME_TO_HEALTH.get(result.status)
        if health_status is None:
            return
        try:
            self.apply_resource_observation(
                ResourceStateSnapshot(
                    schema_version=RESOURCE_STATE_SCHEMA_VERSION,
                    identity=resource.registration.identity,
                    observed_at=format_utc(self._clock()),
                    health=_health_from_probe(health_status),
                )
            )
        except Exception:
            # An unusable probe outcome (store/config race) must never
            # break the surface that ran it; the resource simply stays
            # at its previous observation state.
            return

    def prepare_execution_admission(self) -> None:
        """Observe due server-direct resources before execution admission.

        Called by the execution server's request loop (the M01
        ``refresh_due`` contract): every enabled, bound, composed
        ``server_direct_http`` resource whose polling cadence says it is
        due is probed once through the M04 adapter's quota-free readiness
        probe and the outcome is recorded as its observation. A resource
        that was never observed therefore becomes observable on the
        documented first-run path instead of being permanently
        ``target_unavailable``. Never runs an inference request and never
        raises: probing problems degrade to the previous observation
        state.
        """
        try:
            with self._state_lock:
                registry = self.current_application().registry
                now = format_utc(self._clock())
                due = registry.refresh_due(now=now)
                adapter = self._adapters.resolve("server_direct_http")
                generation = self._application_generation
                resources = tuple(self._config.resource_by_id(resource_id) for resource_id in due)
        except Exception:
            return
        if not isinstance(adapter, OpenAICompatibleHttpAdapter):
            return
        for resource in resources:
            if (
                resource is None
                or not resource.enabled
                or resource.registration.identity.channel != "server_direct_http"
            ):
                continue
            try:
                result = adapter.probe_health(resource.registration.identity.resource_id)
            except Exception:
                continue
            self._record_probe_observation(resource, result, generation)


#: Non-``ok`` resource-health statuses require their status-level
#: diagnostic code (the capacity v3 mapping); probe-derived observations
#: carry exactly that one diagnostic.
_PROBE_HEALTH_REQUIRED_DIAGNOSTIC: Mapping[str, str] = {
    "unavailable": "source_unavailable",
    "auth_required": "auth_required",
    "schema_changed": "schema_changed",
}


def _health_from_probe(health_status: str) -> ResourceHealth:
    required = _PROBE_HEALTH_REQUIRED_DIAGNOSTIC.get(health_status)
    diagnostics = (
        (CapacityDiagnostic(code=required),) if required is not None else ()
    )
    return ResourceHealth(status=health_status, diagnostics=diagnostics)


# ── Small configuration-record helpers ────────────────────────────────────────

def _with_enabled(resource: ResourceConfig, enabled: bool) -> ResourceConfig:
    return replace(resource, registration=_registration_copy(resource.registration), enabled=enabled)


def _with_endpoint(resource: ResourceConfig, endpoint_id: str | None) -> ResourceConfig:
    return replace(
        resource,
        registration=_registration_copy(resource.registration),
        endpoint_id=endpoint_id,
        strata_reasoning_build=None,
    )


def _registration_copy(
    registration: ResourceRegistration,
) -> ResourceRegistration:
    from .resource_state import ExecutionCapabilities, ResourceCost, ResourceIdentity

    return ResourceRegistration(
        identity=ResourceIdentity(
            resource_id=registration.identity.resource_id,
            channel=registration.identity.channel,
            provider=registration.identity.provider,
            model=registration.identity.model,
            entitlement=registration.identity.entitlement,
            variant=registration.identity.variant,
            quota_pool_ids=registration.identity.quota_pool_ids,
        ),
        freshness_ttl_seconds=registration.freshness_ttl_seconds,
        poll_interval_seconds=registration.poll_interval_seconds,
        # Serializer round-trip, not a field list: every ExecutionCapabilities
        # fact — current and FUTURE additive ones — survives administrator
        # mutations (enable/disable, endpoint reassignment), because
        # ``to_dict`` serializes every set fact and ``from_dict`` validates
        # against the class's own full option shape.
        capabilities=ExecutionCapabilities.from_dict(
            registration.capabilities.to_dict()
        ),
        cost=(
            ResourceCost(
                observation_class=registration.cost.observation_class,
                input_micro_usd_per_mtoken=(
                    registration.cost.input_micro_usd_per_mtoken
                ),
                output_micro_usd_per_mtoken=(
                    registration.cost.output_micro_usd_per_mtoken
                ),
            )
            if registration.cost is not None
            else None
        ),
    )


def _without(
    providers: tuple[ProviderEndpointConfig, ...], provider_id: str
) -> tuple[ProviderEndpointConfig, ...]:
    return tuple(
        provider for provider in providers if provider.provider_id != provider_id
    )


def _default_clock() -> datetime:
    return datetime.now(timezone.utc)


__all__ = [
    "ADMIN_PREFIX",
    "CONTROL_PREFIX",
    "CSRF_FORM_FIELD",
    "CSRF_HEADER_NAME",
    "ControlHTTPError",
    "ControlPlane",
    "DurableAuditSink",
    "MACHINE_SELECT_PATH",
    "MACHINE_SIMULATE_PATH",
    "MACHINE_STATUS_PATH",
    "SESSION_COOKIE_NAME",
    "format_utc",
    "hash_admin_password",
    "hash_token",
    "new_client_key",
    "new_session_token",
    "validate_admin_password",
    "verify_admin_password",
]
