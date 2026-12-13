"""Route-decision contract for authorized executable targets (M02, D-042).

Pure, provider-independent, standard-library only. Issue #87 (M02) under the
A0 execution-gateway architecture (D-040 through D-045). No filesystem,
network, environment, subprocess or clock access: callers supply the model
catalog, the profile catalog, the M01 registry snapshot, the capacity v3
snapshots, the typed authorization/profile/request layers, the typed
compatibility cells, the D-039 eligibility reports and one timezone-aware
evaluation instant, and every function is deterministic over its arguments.

This module layers executable-target selection ON TOP of the SINGLE scoring
system of the existing balanced selector — never a second selector. It works
in three steps:

1. **Requirement binding (precedence, D-042).** The frozen authorization
   precedence is
   ``administrator constraints > client authorization > request
   requirements > configured routing profile > explicitly selected
   target/model > optimization preferences``. The administrator and client
   layers intersect into one effective authorization (each layer may only
   narrow; client request content never writes any authorization field).
   The configured routing profile resolves through the existing
   :class:`~scarcity_router.selection_types.TaskProfileCatalog` (aliases
   are bindings, not a second scoring system), and the request's structural
   requirements (tools present, structured output, streaming, reasoning
   controls, context/output sizes) merge into it monotonically through
   :func:`scarcity_router.selector.tighten_requirement` — a request can
   tighten the profile requirement but never loosen it. Explicit
   model/variant/target selections are pins: they narrow the candidate set
   and are honored or explicitly failed, never silently replaced. The
   optimization-preference layer remains exactly the caller's
   :class:`~scarcity_router.selector.SelectorPolicy` (preference order,
   short-window floor, unknown-capacity mode, reservations, schedules).

2. **Model selection.** :func:`scarcity_router.selector.select_model` runs
   UNMODIFIED over the narrowed catalog view with the merged requirement,
   the caller's capacity snapshots, replenishment states, D-039 eligibility
   reports and selector policy, preserving the frozen D-027/D-032/D-037
   ranking semantics exactly (identical inputs and evaluation time produce
   identical decisions; quota state never raises capability ratings). The
   narrowed view keeps the catalog's version provenance; identities removed
   by target narrowing are reported as ``unroutable_identities``.

3. **Target binding.** Registry resources bind to catalog identities by
   exact ``(provider, model)`` plus the variant rule (a resource without a
   variant qualifier binds every calibrated variant of the model; a
   variant-qualified resource binds only the exact variant). Only
   identities with at least one authorized, available and compatible
   resource are routable. Every registered resource that fails a gate gets
   a typed exclusion record, with the frozen stage order
   ``binding -> authorization -> availability -> compatibility`` (the
   first failing stage wins and later stages never run merely to populate
   fields; all of that stage's reason codes are reported).

Typed input contracts (all construction-validated, deterministic
``from_dict``/``to_dict``, exact serialized shapes):

- :class:`AdministratorConstraints` and :class:`ClientAuthorization`: the
  allowed providers/channels/entitlements, blocked resource ids and the
  spending limit. Administrator-configured identities, profiles and limits
  are never sourced from client request content.
- :class:`SpendingLimit`: a per-Mtoken micro-USD ceiling. It gates only
  entitlements with a marginal monetary spend (``payg_metered``,
  ``prepaid_credits``); subscription, promotional and local/ungated
  surfaces have no marginal spend. A metered surface without a cost record
  is ``spend_limit_unverifiable`` (fail closed), never free.
- :class:`ClientRoutingProfile`: the administrator-configured binding of
  this client/request to an existing profile id, with an optional
  provider narrowing. The profile requirement is the monotone base; the
  request may only tighten it.
- :class:`RequestBinding`: the request-derived structural requirements and
  the explicit pins (profile alias, pinned executable target, explicit
  model/variant). Pins are honored or explicitly failed.
- :class:`PinnedTarget`: the EXACT executable-target reference a client
  pins for admission — ``resource_id`` plus the exact
  :class:`ModelIdentity` (provider, model, variant) the prior decision
  selected, with ``decision_id`` as audit provenance only. Built from a
  route decision's selected target with ``from_route_target`` /
  ``from_route_target_dict``, so no target dimension is ever supplied
  from outside the decision; admission verifies the pinned identity is
  still bound by the named resource and rejects explicitly
  (``pinned_model_not_bound``) rather than substituting another variant.
- :class:`CompatibilityCell`: the typed representation of one OpenAI
  compatibility-matrix cell (D-043) keyed by
  ``(channel, provider, model, variant, feature)`` with a frozen
  ``PASS``/``PARTIAL``/``UNSUPPORTED``/``UNKNOWN`` value, the adapter and
  its version, and a dated evidence reference. ``UNKNOWN``, ``UNSUPPORTED``
  and a missing cell fail closed. The matrix is the routing core's feature
  authority; the numeric context ceiling comes from the M01 registration's
  ``ExecutionCapabilities.context_limit_tokens`` (fail closed when
  unknown), because that is where a number — not a support fact — lives.
  The M01 boolean capability facts are not independently gating here: the
  evidenced matrix subsumes them.

Output contracts (serialize-only ``to_dict``, mirroring
:class:`~scarcity_router.selector.SelectionDecision` discipline):

- :class:`RouteTarget`: one executable target separating the five D-042
  dimensions — physical model/variant (:class:`ModelIdentity`), execution
  channel/surface and the executable-target reference (``resource_id``),
  entitlement, confirmed quota pools, and the client routing profile —
  plus the promotion provenance that contributed a target-level
  preference.
- :class:`RouteDecision`: the decision with a deterministic ``decision_id``
  (SHA-256 over the canonical serialized decision content, so identical
  inputs and evaluation time produce the identical identifier), the
  embedded model-level :class:`~scarcity_router.selector.SelectionDecision`
  as provenance, target alternatives, target exclusions, unroutable
  identities and expired-promotion provenance. No raw provider payloads,
  credentials or account identifiers are representable.
- :class:`AdmissionDecision`: the recommendation-to-execution binding
  (D-042): :func:`admit_pinned_target` evaluates exactly one pinned target
  through the gates only — authorization, limits, availability,
  compatibility — and never re-runs competitive ranking. The pinned exact
  :class:`ModelIdentity` is verified against the identities the resource
  currently binds; a no-longer-bound identity is an explicit typed
  rejection, never a substitution. A recommendation is not a reservation:
  admission re-checks current inputs and may reject explicitly.

Promotions are observations, never proof that an execution qualifies: an
active, scope-matching promotion contributes a target-level routing
preference (ordered ahead within the same model identity, like the D-035
happy-hour preference group) and an expired one never contributes — it is
reported under ``expired_promotions`` so the "why did the preference
disappear?" question answers itself from the decision alone.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from typing import TYPE_CHECKING, ClassVar, TypeVar, cast

if TYPE_CHECKING:
    from .mi_consumer import MIAdmission, MIUse

from .capacity import CapacitySnapshot
from .eligibility import ExecutionEligibility
from .errors import CapacityValidationError, RouteContractValidationError
from .runtime_version import validate_runtime_version
from .execution_assurance import ExecutionAssurance, NON_PAID_REFUSAL_CODES
from .policy import ReplenishmentState
from .resource_state import (
    ENTITLEMENT_CLASSES,
    EXECUTION_CHANNELS,
    FRESHNESS_STATES,
    RESOURCE_HEALTH_STATUSES,
    PromotionObservation,
    RegistrySnapshot,
    ResourceIdentity,
    ResourceRegistryEntry,
    route_output_check,
)
from .selector import (
    CandidateEvaluation,
    SelectionDecision,
    SelectorPolicy,
    assemble_evaluations,
    candidate_ranking_key,
    canonical_instant,
    evaluate_capability_sufficiency,
    evaluate_hard_constraints,
    select_model,
    tighten_requirement,
)
from .selection_types import (
    CapabilityMinima,
    EvidenceRef,
    HardConstraints,
    ModelCatalog,
    ModelCatalogEntry,
    ModelIdentity,
    ModelRef,
    TaskProfileCatalog,
    TaskRequirement,
)

# ── Frozen value sets ─────────────────────────────────────────────────────────

ROUTE_DECISION_SCHEMA_VERSION = 1

# Route-level decision status.
ROUTE_STATUS_SELECTED = "selected"
ROUTE_STATUS_NO_SOLUTION = "no_solution"
ROUTE_STATUSES: frozenset[str] = frozenset({
    ROUTE_STATUS_SELECTED,
    ROUTE_STATUS_NO_SOLUTION,
})

# Target-level gate stages; the tuple order is the frozen evaluation order
# (first failing stage wins). A resource with no calibrated catalog binding
# is furthest from runnable; compatibility is the last gate before a target
# qualifies.
ROUTE_EXCLUSION_STAGES: tuple[str, ...] = (
    "binding",
    "authorization",
    "availability",
    "compatibility",
    "capacity",
    "policy",
)

# Closed target-exclusion reason vocabulary, grouped by stage. Dimension and
# backend details never enter reason-code strings; structured detail fields
# carry them.
TARGET_EXCLUSION_REASON_CODES: frozenset[str] = frozenset({
    # binding
    "capability_unassessed",
    "reasoning_effort_unverified",
    # authorization
    "unauthorized_provider",
    "unauthorized_channel",
    "unauthorized_entitlement",
    "resource_blocked",
    "spend_limit_exceeded",
    "spend_limit_unverifiable",
    # availability
    "resource_stale",
    "resource_never_observed",
    "resource_unhealthy",
    "execution_ineligible",
    "worker_continuation_unavailable",
    "adapter_unavailable",
    # compatibility
    "compatibility_unsupported",
    "compatibility_unknown",
    "context_limit_unknown",
    "context_limit_insufficient",
    "output_limit_unknown",
    "output_limit_insufficient",
    "output_limit_unenforceable",
    "capacity_unavailable",
    "capacity_unknown_blocked",
    "policy_blocked",
    "reservation_blocked",
    "reservation_unknown",
}) | NON_PAID_REFUSAL_CODES

_STAGE_REASONS: dict[str, frozenset[str]] = {
    "binding": frozenset({"capability_unassessed", "reasoning_effort_unverified"}),
    "authorization": frozenset({
        "unauthorized_provider",
        "unauthorized_channel",
        "unauthorized_entitlement",
        "resource_blocked",
        "spend_limit_exceeded",
        "spend_limit_unverifiable",
    }) | NON_PAID_REFUSAL_CODES,
    "availability": frozenset({
        "resource_stale",
        "resource_never_observed",
        "resource_unhealthy",
        "execution_ineligible",
        # D-062 (review round 2, finding 3): the owning worker's live
        # session cannot carry the client-tool continuation.
        "worker_continuation_unavailable",
        "adapter_unavailable",
    }),
    "compatibility": frozenset({
        "compatibility_unsupported",
        "compatibility_unknown",
        "context_limit_unknown",
        "context_limit_insufficient",
        "output_limit_unknown",
        "output_limit_insufficient",
        "output_limit_unenforceable",
    }),
    "capacity": frozenset({"capacity_unavailable", "capacity_unknown_blocked"}),
    "policy": frozenset({"policy_blocked", "reservation_blocked", "reservation_unknown"}),
}

# Route-level decision reason codes. Model-level selection reasons live in
# the embedded ``SelectionDecision``; these describe the route layer only.
ROUTE_REASON_CODES: frozenset[str] = frozenset({
    "route_selected",
    "no_eligible_target",
    "pinned_request_failed",
    "pin_target_not_found",
    "pin_model_not_found",
})

# Admission-only decision reason codes (recommendation-to-execution binding).
ADMISSION_REASON_CODES: frozenset[str] = frozenset({
    "admission_approved",
    "admission_rejected",
    "pin_target_not_found",
    "pinned_model_not_bound",
    "pinned_request_failed",
    "hard_constraint_failed",
    "capability_failed",
    "reasoning_effort_unverified",
    "capacity_failed",
    "policy_failed",
})

# Entitlement classes with a marginal monetary spend: the only ones a
# spending limit gates. Subscription-included, promotional and local/ungated
# surfaces have no marginal per-token monetary cost; ``unknown`` fails
# closed when a limit is configured.
METERED_ENTITLEMENTS: frozenset[str] = frozenset({
    "payg_metered",
    "prepaid_credits",
})

# D-043 OpenAI compatibility-matrix feature vocabulary (safe-id renderings
# of the frozen dimension list) and cell values.
COMPAT_FEATURES: tuple[str, ...] = (
    "roles_history",
    "streaming",
    "tool_calls",
    "tool_results",
    "structured_output",
    "reasoning_controls",
    "context_limits",
    "error_semantics",
    "usage_reporting",
    "cancellation",
)

COMPAT_CELL_VALUES: frozenset[str] = frozenset({
    "PASS",
    "PARTIAL",
    "UNSUPPORTED",
    "UNKNOWN",
})

# The request feature -> compatibility-matrix feature mapping (fixed order).
_REQUEST_FEATURE_MAP: tuple[tuple[Callable[[RequestBinding], bool], str], ...] = (
    (lambda request: request.requires_tool_calls, "tool_calls"),
    (lambda request: request.requires_structured_output, "structured_output"),
    (lambda request: request.requires_streaming, "streaming"),
    (lambda request: request.requires_reasoning_controls, "reasoning_controls"),
)

# ── Validators (single source of truth for the route-contract rules) ──────────

_SAFE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,63}$")

_CANONICAL_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")

_T = TypeVar("_T")


def _v_str(value: object, fld: str) -> str:
    if not isinstance(value, str):
        raise RouteContractValidationError(
            f"{fld}: expected str, got {type(value).__name__}"
        )
    return value


def _v_safe_id(value: object, fld: str) -> str:
    s = _v_str(value, fld)
    if not _SAFE_ID_RE.match(s):
        raise RouteContractValidationError(
            f"{fld}: unsafe identifier {s!r}; "
            + "must match [a-z0-9][a-z0-9._:-]{0,63} (lowercase, max 64 chars)"
        )
    return s


def _v_enum(value: object, allowed: frozenset[str], fld: str) -> str:
    s = _v_str(value, fld)
    if s not in allowed:
        raise RouteContractValidationError(
            f"{fld}: value {s!r} not in allowed set {sorted(allowed)}"
        )
    return s


def _v_bool(value: object, fld: str) -> bool:
    if not isinstance(value, bool):
        raise RouteContractValidationError(
            f"{fld}: expected bool, got {type(value).__name__} ({value!r})"
        )
    return value


def _v_int(value: object, fld: str, *, lo: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise RouteContractValidationError(
            f"{fld}: expected int, got {type(value).__name__} ({value!r})"
        )
    if lo is not None and value < lo:
        raise RouteContractValidationError(f"{fld}: value {value} < {lo}")
    return value


def _v_opt_int(value: object | None, fld: str, *, lo: int | None = None) -> int | None:
    return None if value is None else _v_int(value, fld, lo=lo)


def _v_text(value: object, fld: str, *, max_len: int) -> str:
    """Non-empty bounded text without control characters or padding."""
    s = _v_str(value, fld)
    if not s:
        raise RouteContractValidationError(f"{fld}: must be non-empty")
    if len(s) > max_len:
        raise RouteContractValidationError(f"{fld}: exceeds maximum length {max_len}")
    if any(unicodedata.category(ch) == "Cc" for ch in s):
        raise RouteContractValidationError(f"{fld}: control characters are not allowed")
    if s != s.strip():
        raise RouteContractValidationError(
            f"{fld}: leading/trailing whitespace is not allowed"
        )
    return s


def _v_aware_datetime(value: object, fld: str) -> datetime:
    """A timezone-aware ``datetime`` instant; naive local times are invalid."""
    if not isinstance(value, datetime):
        raise RouteContractValidationError(
            f"{fld}: expected datetime, got {type(value).__name__}"
        )
    if value.tzinfo is None or value.utcoffset() is None:
        raise RouteContractValidationError(
            f"{fld}: expected a timezone-aware datetime, got a naive datetime"
        )
    return value


def _v_instance_of(value: object, cls: type[_T], label: str) -> _T:
    if not isinstance(value, cls):
        raise RouteContractValidationError(
            f"{label}: expected a {cls.__name__}, got {type(value).__name__}"
        )
    return value


def _v_tuple_of(value: object, item_type: type[_T], label: str) -> tuple[_T, ...]:
    if not isinstance(value, tuple):
        raise RouteContractValidationError(
            f"{label}: expected tuple, got {type(value).__name__}"
        )
    for item in cast("tuple[object, ...]", value):
        _ = _v_instance_of(item, item_type, label)
    return cast("tuple[_T, ...]", value)


def _v_sorted_safe_ids(
    value: object,
    fld: str,
    *,
    allowed: frozenset[str] | None = None,
) -> tuple[str, ...]:
    """A deterministically sorted, duplicate-free tuple of safe ids."""
    if not isinstance(value, tuple):
        raise RouteContractValidationError(
            f"{fld}: expected tuple, got {type(value).__name__}"
        )
    ids = tuple(_v_safe_id(item, fld) for item in cast("tuple[object, ...]", value))
    if len(set(ids)) != len(ids):
        raise RouteContractValidationError(f"{fld}: duplicate values are not permitted")
    if list(ids) != sorted(ids):
        raise RouteContractValidationError(f"{fld}: must be deterministically sorted")
    if allowed is not None:
        for item in ids:
            if item not in allowed:
                raise RouteContractValidationError(
                    f"{fld}: value {item!r} not in allowed set {sorted(allowed)}"
                )
    return ids


def _as_str_object_mapping(value: object) -> Mapping[str, object] | None:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return None


def _v_exact_shape(
    obj: object,
    required: tuple[str, ...],
    optional: tuple[str, ...],
    label: str,
) -> Mapping[str, object]:
    """Validate the serialized shape of one record and narrow it to a mapping."""
    m = _as_str_object_mapping(obj)
    if m is None:
        raise RouteContractValidationError(
            f"{label}: expected a dict-like mapping, got {type(obj).__name__}"
        )
    allowed = frozenset(required) | frozenset(optional)
    extra = set(m.keys()) - allowed
    if extra:
        raise RouteContractValidationError(f"{label}: unknown keys {sorted(extra)}")
    missing = [key for key in required if key not in m]
    if missing:
        raise RouteContractValidationError(
            f"{label}: missing required keys {sorted(missing)}"
        )
    return m


def _optional_present(d: Mapping[str, object], key: str) -> bool:
    """True when an optional serialized key carries a non-null value."""
    return d.get(key) is not None


def _id_list_field(
    value: object,
    fld: str,
    *,
    allowed: frozenset[str] | None = None,
) -> tuple[str, ...]:
    """Convert one serialized safe-id list into the stored canonical tuple."""
    if not isinstance(value, list):
        raise RouteContractValidationError(
            f"{fld}: expected list, got {type(value).__name__}"
        )
    return _v_sorted_safe_ids(tuple(cast("list[str]", value)), fld, allowed=allowed)


def _parse_canonical_ts(value: str, fld: str) -> datetime:
    """Parse one canonical UTC millisecond timestamp into an aware datetime."""
    if not _CANONICAL_TS_RE.match(value):
        raise RouteContractValidationError(
            f"{fld}: non-canonical timestamp {value!r}; "
            + "expected YYYY-MM-DDTHH:MM:SS.sssZ"
        )
    parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    return parsed.astimezone(timezone.utc)


def _identity_key(identity: ModelIdentity) -> tuple[str, str, str]:
    return (identity.provider, identity.model, identity.variant)


# ── Authorization layer inputs ────────────────────────────────────────────────


@dataclass(frozen=True)
class SpendingLimit:
    """One spending ceiling in fixed-point micro-USD per million tokens.

    The routing core compares the resource's configured ``ResourceCost``
    prices against this ceiling; it never estimates a request's token
    count. A limit of ``0`` permits only surfaces with no known positive
    price (or no marginal monetary spend at all).
    """

    micro_usd_per_mtoken_max: int

    _REQUIRED: ClassVar[tuple[str, ...]] = ("micro_usd_per_mtoken_max",)
    _OPTIONAL: ClassVar[tuple[str, ...]] = ()

    def __post_init__(self) -> None:
        _ = _v_int(
            self.micro_usd_per_mtoken_max,
            "spending_limit.micro_usd_per_mtoken_max",
            lo=0,
        )

    @classmethod
    def from_dict(cls, d: object) -> "SpendingLimit":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "spending_limit")
        return cls(
            micro_usd_per_mtoken_max=_v_int(
                dd["micro_usd_per_mtoken_max"],
                "spending_limit.micro_usd_per_mtoken_max",
                lo=0,
            )
        )

    def to_dict(self) -> dict[str, object]:
        return {"micro_usd_per_mtoken_max": self.micro_usd_per_mtoken_max}


@dataclass(frozen=True)
class AdministratorConstraints:
    """The administrator's routing constraints (strongest D-042 layer).

    Every ``allowed_*`` tuple narrows the permitted space; ``None`` means
    that dimension is unrestricted at this layer. ``blocked_resource_ids``
    refuses named registry resources outright. ``spend_limit`` caps the
    marginal monetary spend per request. These constraints are
    administrator configuration: nothing in a client request can write
    them, and a client layer can only narrow them further.
    """

    allowed_providers: tuple[str, ...] | None = None
    allowed_channels: tuple[str, ...] | None = None
    allowed_entitlements: tuple[str, ...] | None = None
    blocked_resource_ids: tuple[str, ...] = ()
    spend_limit: SpendingLimit | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = ()
    _OPTIONAL: ClassVar[tuple[str, ...]] = (
        "allowed_providers",
        "allowed_channels",
        "allowed_entitlements",
        "blocked_resource_ids",
        "spend_limit",
    )

    def __post_init__(self) -> None:
        if self.allowed_providers is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_providers, "administrator_constraints.allowed_providers"
            )
        if self.allowed_channels is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_channels,
                "administrator_constraints.allowed_channels",
                allowed=EXECUTION_CHANNELS,
            )
        if self.allowed_entitlements is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_entitlements,
                "administrator_constraints.allowed_entitlements",
                allowed=ENTITLEMENT_CLASSES,
            )
        _ = _v_sorted_safe_ids(
            self.blocked_resource_ids, "administrator_constraints.blocked_resource_ids"
        )
        if self.spend_limit is not None:
            _ = _v_instance_of(
                self.spend_limit,
                SpendingLimit,
                "administrator_constraints.spend_limit",
            )

    @classmethod
    def from_dict(cls, d: object) -> "AdministratorConstraints":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "administrator_constraints")
        return cls(
            allowed_providers=(
                None
                if not _optional_present(dd, "allowed_providers")
                else _id_list_field(
                    dd["allowed_providers"],
                    "administrator_constraints.allowed_providers",
                )
            ),
            allowed_channels=(
                None
                if not _optional_present(dd, "allowed_channels")
                else _id_list_field(
                    dd["allowed_channels"],
                    "administrator_constraints.allowed_channels",
                    allowed=EXECUTION_CHANNELS,
                )
            ),
            allowed_entitlements=(
                None
                if not _optional_present(dd, "allowed_entitlements")
                else _id_list_field(
                    dd["allowed_entitlements"],
                    "administrator_constraints.allowed_entitlements",
                    allowed=ENTITLEMENT_CLASSES,
                )
            ),
            blocked_resource_ids=(
                ()
                if not _optional_present(dd, "blocked_resource_ids")
                else _id_list_field(
                    dd["blocked_resource_ids"],
                    "administrator_constraints.blocked_resource_ids",
                )
            ),
            spend_limit=(
                None
                if not _optional_present(dd, "spend_limit")
                else SpendingLimit.from_dict(dd["spend_limit"])
            ),
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {}
        if self.allowed_providers is not None:
            out["allowed_providers"] = list(self.allowed_providers)
        if self.allowed_channels is not None:
            out["allowed_channels"] = list(self.allowed_channels)
        if self.allowed_entitlements is not None:
            out["allowed_entitlements"] = list(self.allowed_entitlements)
        if self.blocked_resource_ids:
            out["blocked_resource_ids"] = list(self.blocked_resource_ids)
        if self.spend_limit is not None:
            out["spend_limit"] = self.spend_limit.to_dict()
        return out


@dataclass(frozen=True)
class ClientAuthorization:
    """One client identity's administrator-issued authorization grant.

    A strictly weaker layer than :class:`AdministratorConstraints`
    (D-042): the effective authorization is the
    intersection of both layers, so a client grant can only narrow what the
    administrator allows and can never expand authorization, provider
    access or spending limits. Issued by the administrator per client
    identity; never sourced from client request content.

    ``inference_only`` narrows to the evidenced server-direct HTTP path:
    Router transports inference/client-tool semantics, not a native coding
    agent or workspace. Native worker paths remain unsupported for this grant,
    including scratch-confined Codex; absence of client tools is not evidence
    that native tools are disabled. This is not a provider-side effects or
    physical-model/billing guarantee. Existing grants retain their semantics.
    """

    allowed_providers: tuple[str, ...] | None = None
    allowed_channels: tuple[str, ...] | None = None
    allowed_entitlements: tuple[str, ...] | None = None
    blocked_resource_ids: tuple[str, ...] = ()
    spend_limit: SpendingLimit | None = None
    inference_only: bool = False
    strict_no_payg: bool = False
    allowed_resources: tuple[ResourceIdentity, ...] | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = ()
    _OPTIONAL: ClassVar[tuple[str, ...]] = (
        "allowed_providers",
        "allowed_channels",
        "allowed_entitlements",
        "blocked_resource_ids",
        "spend_limit",
        "inference_only",
        "strict_no_payg",
        "allowed_resources",
    )

    def __post_init__(self) -> None:
        _ = _v_bool(self.inference_only, "client_authorization.inference_only")
        _ = _v_bool(self.strict_no_payg, "client_authorization.strict_no_payg")
        if self.allowed_resources is not None:
            if self.allowed_resources.__class__ is not tuple:
                raise RouteContractValidationError("client_authorization.allowed_resources must be a tuple")
            ids: set[str] = set()
            for resource in self.allowed_resources:
                _ = _v_instance_of(resource, ResourceIdentity, "client_authorization.allowed_resources")
                if resource.resource_id in ids:
                    raise RouteContractValidationError("client_authorization.allowed_resources has duplicate resource IDs")
                ids.add(resource.resource_id)
        if self.allowed_providers is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_providers, "client_authorization.allowed_providers"
            )
        if self.allowed_channels is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_channels,
                "client_authorization.allowed_channels",
                allowed=EXECUTION_CHANNELS,
            )
        if self.allowed_entitlements is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_entitlements,
                "client_authorization.allowed_entitlements",
                allowed=ENTITLEMENT_CLASSES,
            )
        _ = _v_sorted_safe_ids(
            self.blocked_resource_ids, "client_authorization.blocked_resource_ids"
        )
        if self.spend_limit is not None:
            _ = _v_instance_of(
                self.spend_limit, SpendingLimit, "client_authorization.spend_limit"
            )

    @classmethod
    def from_dict(cls, d: object) -> "ClientAuthorization":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "client_authorization")
        resources = dd.get("allowed_resources")
        if "allowed_resources" in dd and not isinstance(resources, list):
            raise RouteContractValidationError("client_authorization.allowed_resources must be a list")
        try:
            allowed_resources = None if resources is None else tuple(
                ResourceIdentity.from_dict(item) for item in cast("list[object]", resources)
            )
        except CapacityValidationError:
            raise RouteContractValidationError("client_authorization.allowed_resources contains an invalid identity") from None
        return cls(
            allowed_providers=(
                None
                if not _optional_present(dd, "allowed_providers")
                else _id_list_field(
                    dd["allowed_providers"], "client_authorization.allowed_providers"
                )
            ),
            allowed_channels=(
                None
                if not _optional_present(dd, "allowed_channels")
                else _id_list_field(
                    dd["allowed_channels"],
                    "client_authorization.allowed_channels",
                    allowed=EXECUTION_CHANNELS,
                )
            ),
            allowed_entitlements=(
                None
                if not _optional_present(dd, "allowed_entitlements")
                else _id_list_field(
                    dd["allowed_entitlements"],
                    "client_authorization.allowed_entitlements",
                    allowed=ENTITLEMENT_CLASSES,
                )
            ),
            blocked_resource_ids=(
                ()
                if not _optional_present(dd, "blocked_resource_ids")
                else _id_list_field(
                    dd["blocked_resource_ids"],
                    "client_authorization.blocked_resource_ids",
                )
            ),
            spend_limit=(
                None
                if not _optional_present(dd, "spend_limit")
                else SpendingLimit.from_dict(dd["spend_limit"])
            ),
            inference_only=_v_bool(dd.get("inference_only", False), "client_authorization.inference_only"),
            strict_no_payg=_v_bool(dd.get("strict_no_payg", False), "client_authorization.strict_no_payg"),
            allowed_resources=allowed_resources,
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {}
        if self.allowed_providers is not None:
            out["allowed_providers"] = list(self.allowed_providers)
        if self.allowed_channels is not None:
            out["allowed_channels"] = list(self.allowed_channels)
        if self.allowed_entitlements is not None:
            out["allowed_entitlements"] = list(self.allowed_entitlements)
        if self.blocked_resource_ids:
            out["blocked_resource_ids"] = list(self.blocked_resource_ids)
        if self.spend_limit is not None:
            out["spend_limit"] = self.spend_limit.to_dict()
        if self.inference_only:
            out["inference_only"] = True
        if self.strict_no_payg:
            out["strict_no_payg"] = True
        if self.allowed_resources is not None:
            out["allowed_resources"] = [resource.to_dict() for resource in self.allowed_resources]
        return out


@dataclass(frozen=True)
class ClientRoutingProfile:
    """The administrator-configured routing profile for this request.

    The ``model`` field of an OpenAI-compatible client may carry an
    administrator-defined alias; this record is the resolved configured
    binding of that alias (or of the client identity) to an EXISTING
    profile id in the caller's :class:`TaskProfileCatalog` — never a second
    simplified scoring system (D-042). The optional provider narrowing is
    administrator-configured per-profile authorization narrowing: it
    constrains the explicitly selected target/model layer below it.
    """

    profile_id: str
    allowed_providers: tuple[str, ...] | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = ("profile_id",)
    _OPTIONAL: ClassVar[tuple[str, ...]] = ("allowed_providers",)

    def __post_init__(self) -> None:
        _ = _v_safe_id(self.profile_id, "client_routing_profile.profile_id")
        if self.allowed_providers is not None:
            _ = _v_sorted_safe_ids(
                self.allowed_providers, "client_routing_profile.allowed_providers"
            )

    @classmethod
    def from_dict(cls, d: object) -> "ClientRoutingProfile":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "client_routing_profile")
        return cls(
            profile_id=_v_safe_id(
                dd["profile_id"], "client_routing_profile.profile_id"
            ),
            allowed_providers=(
                None
                if not _optional_present(dd, "allowed_providers")
                else _id_list_field(
                    dd["allowed_providers"],
                    "client_routing_profile.allowed_providers",
                )
            ),
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {"profile_id": self.profile_id}
        if self.allowed_providers is not None:
            out["allowed_providers"] = list(self.allowed_providers)
        return out


# ── Request binding and explicit pins ────────────────────────────────────────


@dataclass(frozen=True)
class PinnedTarget:
    """One pinned executable-target reference (recommendation binding).

    The reference is EXACT: ``resource_id`` names the registry resource and
    ``model`` is the exact calibrated :class:`ModelIdentity` (provider,
    model, variant) the prior decision selected for it. A resource without
    a variant qualifier may bind several calibrated variants, so a
    reference without the exact identity is not sufficient to identify the
    target — such a pin is a construction-time validation error, never
    guessed or repaired. The exact pin for a route decision's selected
    target is built with :meth:`from_route_target` (typed) or
    :meth:`from_route_target_dict` (over the serialized selected-target
    data), so no target dimension is ever supplied from outside the
    decision. ``decision_id``, when supplied, is the prior recommendation's
    decision id carried for audit provenance only: a recommendation is not
    a reservation, so admission re-checks current inputs and never trusts
    the prior decision's validity.
    """

    resource_id: str
    model: ModelIdentity
    decision_id: str | None = None
    reasoning_effort: str | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = ("resource_id", "model")
    _OPTIONAL: ClassVar[tuple[str, ...]] = ("decision_id", "reasoning_effort")

    def __post_init__(self) -> None:
        _ = _v_safe_id(self.resource_id, "pinned_target.resource_id")
        _ = _v_instance_of(self.model, ModelIdentity, "pinned_target.model")
        if self.decision_id is not None:
            _ = _v_safe_id(self.decision_id, "pinned_target.decision_id")
        if self.reasoning_effort is not None:
            _ = _v_safe_id(self.reasoning_effort, "pinned_target.reasoning_effort")

    @classmethod
    def from_dict(cls, d: object) -> "PinnedTarget":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "pinned_target")
        return cls(
            resource_id=_v_safe_id(dd["resource_id"], "pinned_target.resource_id"),
            model=ModelIdentity.from_dict(dd["model"]),
            decision_id=(
                None
                if not _optional_present(dd, "decision_id")
                else _v_safe_id(dd["decision_id"], "pinned_target.decision_id")
            ),
            reasoning_effort=(None if not _optional_present(dd, "reasoning_effort")
                              else _v_safe_id(dd["reasoning_effort"], "pinned_target.reasoning_effort")),
        )

    @classmethod
    def from_route_target(
        cls, target: RouteTarget, *, decision_id: str | None = None
    ) -> "PinnedTarget":
        """The exact pin for a route decision's selected (or alternative) target.

        Pure and deterministic: the pin carries the target's own
        ``resource_id`` and exact :class:`ModelIdentity` and nothing else,
        so a decision's selected target converts into a valid pin without
        the caller supplying any target dimension from outside the
        decision. ``decision_id`` is carried as audit provenance only.
        """
        _ = _v_instance_of(target, RouteTarget, "pinned_target.from_route_target")
        return cls(
            resource_id=target.resource.resource_id,
            model=target.model,
            decision_id=decision_id,
            reasoning_effort=target.evidenced_reasoning_effort,
        )

    @classmethod
    def from_route_target_dict(
        cls, d: object, *, decision_id: str | None = None
    ) -> "PinnedTarget":
        """The exact pin from one serialized route target (``to_dict`` shape).

        Accepts exactly the serialized shape :meth:`RouteTarget.to_dict`
        emits — the shape embedded in a serialized :class:`RouteDecision` —
        reads only the executable-target reference and the exact model
        identity, and validates them with the same construction rules. Pure
        and deterministic.
        """
        dd = _v_exact_shape(
            d,
            ("resource", "model", "quota_pools"),
            (
                "routing_profile",
                "promotion_sources",
                "shares_quota_pool_with_selected",
                "context_evidence",
                "reasoning_effort",
            ),
            "route_target",
        )
        resource = _as_str_object_mapping(dd["resource"])
        if resource is None:
            raise RouteContractValidationError(
                "route_target.resource: expected a dict-like mapping, got "
                + f"{type(dd['resource']).__name__}"
            )
        return cls(
            resource_id=_v_safe_id(
                resource.get("resource_id"), "route_target.resource.resource_id"
            ),
            model=ModelIdentity.from_dict(dd["model"]),
            decision_id=decision_id,
            reasoning_effort=(None if not _optional_present(dd, "reasoning_effort")
                              else _v_safe_id(dd["reasoning_effort"], "route_target.reasoning_effort")),
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "resource_id": self.resource_id,
            "model": self.model.to_dict(),
        }
        if self.decision_id is not None:
            out["decision_id"] = self.decision_id
        if self.reasoning_effort is not None:
            out["reasoning_effort"] = self.reasoning_effort
        return out


def _request_bool_field(d: Mapping[str, object], key: str) -> bool:
    """Read an optional strict-boolean serialized field (absent = False).

    An explicitly present null is malformed, never "not required": a hard
    requirement must not be silently relaxed by malformed external input.
    """
    if key not in d:
        return False
    return _v_bool(d[key], f"request_binding.{key}")


@dataclass(frozen=True)
class RequestBinding:
    """The request-derived requirements and explicit pins (D-042 layers 3/5).

    The structural fields are compatibility requirements derived from
    request structure — never rankings and never an LLM request classifier:
    ``requires_tool_calls`` (tools present), ``requires_structured_output``,
    ``requires_streaming`` and ``requires_reasoning_controls`` gate the
    matching compatibility-matrix features (and ``requires_tool_calls``/
    ``requires_reasoning_controls`` tighten the merged task requirement's
    hard constraints), while the context/output sizes become hard-constraint
    minima in the merged requirement.

    The pin fields are the explicitly-selected-target layer: they narrow
    the candidate set and are honored or explicitly failed, never silently
    replaced. ``profile_alias`` and ``explicit_model`` are two readings of
    the same client ``model`` field and are mutually exclusive.
    ``explicit_variant`` is the effort pin (catalog variants identify the
    configured effort, D-032).
    """

    requires_tool_calls: bool = False
    requires_structured_output: bool = False
    requires_streaming: bool = False
    requires_reasoning_controls: bool = False
    minimum_input_context_tokens: int | None = None
    maximum_output_tokens: int | None = None
    profile_alias: str | None = None
    explicit_model: ModelRef | None = None
    explicit_variant: str | None = None
    pinned_target: PinnedTarget | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = ()
    _OPTIONAL: ClassVar[tuple[str, ...]] = (
        "requires_tool_calls",
        "requires_structured_output",
        "requires_streaming",
        "requires_reasoning_controls",
        "minimum_input_context_tokens",
        "maximum_output_tokens",
        "profile_alias",
        "explicit_model",
        "explicit_variant",
        "pinned_target",
    )

    def __post_init__(self) -> None:
        _ = _v_bool(self.requires_tool_calls, "request_binding.requires_tool_calls")
        _ = _v_bool(
            self.requires_structured_output,
            "request_binding.requires_structured_output",
        )
        _ = _v_bool(self.requires_streaming, "request_binding.requires_streaming")
        _ = _v_bool(
            self.requires_reasoning_controls,
            "request_binding.requires_reasoning_controls",
        )
        _ = _v_opt_int(
            self.minimum_input_context_tokens,
            "request_binding.minimum_input_context_tokens",
            lo=1,
        )
        _ = _v_opt_int(
            self.maximum_output_tokens,
            "request_binding.maximum_output_tokens",
            lo=1,
        )
        if self.profile_alias is not None:
            _ = _v_safe_id(self.profile_alias, "request_binding.profile_alias")
        if self.explicit_model is not None:
            _ = _v_instance_of(
                self.explicit_model, ModelRef, "request_binding.explicit_model"
            )
        if self.explicit_variant is not None:
            _ = _v_safe_id(self.explicit_variant, "request_binding.explicit_variant")
        if self.pinned_target is not None:
            _ = _v_instance_of(
                self.pinned_target, PinnedTarget, "request_binding.pinned_target"
            )
        if self.profile_alias is not None and self.explicit_model is not None:
            raise RouteContractValidationError(
                "request_binding: profile_alias and explicit_model are two "
                + "readings of the same client model field and are mutually "
                + "exclusive"
            )

    @classmethod
    def from_dict(cls, d: object) -> "RequestBinding":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "request_binding")
        explicit_model: ModelRef | None = None
        if _optional_present(dd, "explicit_model"):
            explicit_model = ModelRef.from_dict(dd["explicit_model"])
        pinned_target: PinnedTarget | None = None
        if _optional_present(dd, "pinned_target"):
            pinned_target = PinnedTarget.from_dict(dd["pinned_target"])
        return cls(
            requires_tool_calls=_request_bool_field(dd, "requires_tool_calls"),
            requires_structured_output=_request_bool_field(
                dd, "requires_structured_output"
            ),
            requires_streaming=_request_bool_field(dd, "requires_streaming"),
            requires_reasoning_controls=_request_bool_field(
                dd, "requires_reasoning_controls"
            ),
            minimum_input_context_tokens=_v_opt_int(
                dd.get("minimum_input_context_tokens"),
                "request_binding.minimum_input_context_tokens",
                lo=1,
            ),
            maximum_output_tokens=_v_opt_int(
                dd.get("maximum_output_tokens"),
                "request_binding.maximum_output_tokens",
                lo=1,
            ),
            profile_alias=(
                None
                if not _optional_present(dd, "profile_alias")
                else _v_safe_id(dd["profile_alias"], "request_binding.profile_alias")
            ),
            explicit_model=explicit_model,
            explicit_variant=(
                None
                if not _optional_present(dd, "explicit_variant")
                else _v_safe_id(
                    dd["explicit_variant"], "request_binding.explicit_variant"
                )
            ),
            pinned_target=pinned_target,
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {}
        if self.requires_tool_calls:
            out["requires_tool_calls"] = True
        if self.requires_structured_output:
            out["requires_structured_output"] = True
        if self.requires_streaming:
            out["requires_streaming"] = True
        if self.requires_reasoning_controls:
            out["requires_reasoning_controls"] = True
        if self.minimum_input_context_tokens is not None:
            out["minimum_input_context_tokens"] = self.minimum_input_context_tokens
        if self.maximum_output_tokens is not None:
            out["maximum_output_tokens"] = self.maximum_output_tokens
        if self.profile_alias is not None:
            out["profile_alias"] = self.profile_alias
        if self.explicit_model is not None:
            out["explicit_model"] = self.explicit_model.to_dict()
        if self.explicit_variant is not None:
            out["explicit_variant"] = self.explicit_variant
        if self.pinned_target is not None:
            out["pinned_target"] = self.pinned_target.to_dict()
        return out


# ── OpenAI compatibility-matrix cell representation (D-043) ──────────────────


@dataclass(frozen=True)
class CompatibilityCell:
    """One typed OpenAI compatibility-matrix cell (D-043 representation).

    Keyed by ``(channel, provider, model, variant, feature)`` — the
    execution surface and physical backend, with the adapter and its
    version and a dated evidence reference exactly as the frozen matrix
    requires. ``variant`` ``None`` is a backend-level cell that applies to
    every calibrated variant of the model for variant-qualified resources;
    a variant-qualified cell applies only to that variant and takes
    precedence over a backend-level cell. Values are the frozen
    ``PASS``/``PARTIAL``/``UNSUPPORTED``/``UNKNOWN`` tokens; the routing
    core serves a request feature only on ``PASS`` or ``PARTIAL`` and fails
    closed on everything else, including a missing cell. M02 defines this
    representation; the per-backend cell VALUES are evidence that
    M03/M04/M06/M07 supply later.
    """

    channel: str
    provider: str
    model: str
    feature: str
    value: str
    adapter: str
    adapter_version: str
    evidence: EvidenceRef
    variant: str | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = (
        "channel",
        "provider",
        "model",
        "feature",
        "value",
        "adapter",
        "adapter_version",
        "evidence",
    )
    _OPTIONAL: ClassVar[tuple[str, ...]] = ("variant",)

    def __post_init__(self) -> None:
        _ = _v_enum(self.channel, EXECUTION_CHANNELS, "compatibility_cell.channel")
        _ = _v_safe_id(self.provider, "compatibility_cell.provider")
        _ = _v_safe_id(self.model, "compatibility_cell.model")
        _ = _v_enum(
            self.feature, frozenset(COMPAT_FEATURES), "compatibility_cell.feature"
        )
        _ = _v_enum(self.value, COMPAT_CELL_VALUES, "compatibility_cell.value")
        _ = _v_safe_id(self.adapter, "compatibility_cell.adapter")
        _ = _v_text(
            self.adapter_version, "compatibility_cell.adapter_version", max_len=128
        )
        _ = _v_instance_of(self.evidence, EvidenceRef, "compatibility_cell.evidence")
        if self.variant is not None:
            _ = _v_safe_id(self.variant, "compatibility_cell.variant")

    @classmethod
    def from_dict(cls, d: object) -> "CompatibilityCell":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "compatibility_cell")
        return cls(
            channel=_v_enum(
                dd["channel"], EXECUTION_CHANNELS, "compatibility_cell.channel"
            ),
            provider=_v_safe_id(dd["provider"], "compatibility_cell.provider"),
            model=_v_safe_id(dd["model"], "compatibility_cell.model"),
            feature=_v_enum(
                dd["feature"], frozenset(COMPAT_FEATURES), "compatibility_cell.feature"
            ),
            value=_v_enum(dd["value"], COMPAT_CELL_VALUES, "compatibility_cell.value"),
            adapter=_v_safe_id(dd["adapter"], "compatibility_cell.adapter"),
            adapter_version=_v_text(
                dd["adapter_version"],
                "compatibility_cell.adapter_version",
                max_len=128,
            ),
            evidence=EvidenceRef.from_dict(dd["evidence"]),
            variant=(
                None
                if not _optional_present(dd, "variant")
                else _v_safe_id(dd["variant"], "compatibility_cell.variant")
            ),
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "channel": self.channel,
            "provider": self.provider,
            "model": self.model,
            "feature": self.feature,
            "value": self.value,
            "adapter": self.adapter,
            "adapter_version": self.adapter_version,
            "evidence": self.evidence.to_dict(),
        }
        if self.variant is not None:
            out["variant"] = self.variant
        return out


# ── Effective authorization (pure intersection of the grant layers) ──────────


@dataclass(frozen=True)
class _EffectiveAuthorization:
    """The narrowed authorization space after all grant layers (internal)."""

    allowed_providers: frozenset[str] | None
    allowed_channels: frozenset[str] | None
    allowed_entitlements: frozenset[str] | None
    blocked_resource_ids: frozenset[str]
    spend_limit: SpendingLimit | None
    strict_no_payg: bool
    allowed_resources: frozenset[ResourceIdentity] | None


def _intersect_optional(
    a: tuple[str, ...] | None, b: tuple[str, ...] | None
) -> frozenset[str] | None:
    """Intersection of two optional allow-sets; ``None`` = unrestricted."""
    if a is None:
        return None if b is None else frozenset(b)
    if b is None:
        return frozenset(a)
    return frozenset(a) & frozenset(b)


def _effective_authorization(
    admin: AdministratorConstraints,
    client: ClientAuthorization,
    profile: ClientRoutingProfile | None,
) -> _EffectiveAuthorization:
    """Intersect administrator, client and profile-provider narrowing.

    Each layer may only narrow: the allowed sets intersect and the blocked
    sets and spending limits take the most restrictive combination. A
    client grant broader than the administrator's changes nothing.
    """
    allowed_providers = _intersect_optional(
        admin.allowed_providers, client.allowed_providers
    )
    if profile is not None and profile.allowed_providers is not None:
        allowed_providers = (
            frozenset(profile.allowed_providers)
            if allowed_providers is None
            else allowed_providers & frozenset(profile.allowed_providers)
        )
    limits = [
        limit
        for limit in (admin.spend_limit, client.spend_limit)
        if limit is not None
    ]
    spend_limit = (
        min(limits, key=lambda limit: limit.micro_usd_per_mtoken_max)
        if limits
        else None
    )
    allowed_channels = _intersect_optional(admin.allowed_channels, client.allowed_channels)
    if client.inference_only:
        # Only this current transport has no Router-owned native agent/workspace.
        # Unknown/future channels cannot acquire that authority by omission.
        inference_channels = frozenset({"server_direct_http"})
        allowed_channels = (
            inference_channels if allowed_channels is None
            else allowed_channels & inference_channels
        )
    return _EffectiveAuthorization(
        allowed_providers=allowed_providers,
        allowed_channels=allowed_channels,
        allowed_entitlements=_intersect_optional(
            admin.allowed_entitlements, client.allowed_entitlements
        ),
        blocked_resource_ids=frozenset(admin.blocked_resource_ids)
        | frozenset(client.blocked_resource_ids),
        spend_limit=spend_limit,
        strict_no_payg=client.strict_no_payg,
        allowed_resources=None if client.allowed_resources is None else frozenset(client.allowed_resources),
    )


# ── Internal per-resource gate evaluation ────────────────────────────────────


@dataclass(frozen=True)
class _ResourceGate:
    """The gate outcome for one registry resource (internal).

    ``qualified`` resources may serve their bound identities; excluded
    resources carry the first failing stage, all of that stage's reason
    codes and the structured detail fields that explain them.
    """

    entry: ResourceRegistryEntry
    bound_identities: tuple[ModelIdentity, ...]
    qualified: bool
    stage: str | None = None
    reason_codes: tuple[str, ...] = ()
    health_status: str | None = None
    compatibility_feature: str | None = None
    compatibility_value: str | None = None
    eligibility: ExecutionEligibility | None = None
    promotion_sources: tuple[str, ...] = ()
    token_refusals: tuple[tuple[str, str, int, int], ...] = ()


def _bind_identities(
    entry: ResourceRegistryEntry, catalog: ModelCatalog
) -> tuple[ModelIdentity, ...]:
    """Catalog identities this resource can physically execute.

    Exact ``(provider, model)`` match; a resource without a variant
    qualifier binds every calibrated variant of the model, a
    variant-qualified resource binds only the exact variant.
    """
    identity = entry.identity
    return tuple(
        catalog_entry.identity
        for catalog_entry in catalog.entries
        if catalog_entry.identity.provider == identity.provider
        and catalog_entry.identity.model == identity.model
        and (
            identity.variant is None
            or identity.variant == catalog_entry.identity.variant
        )
        and (
            catalog.catalog_version is not None or identity.variant is not None
            or catalog_entry.identity.variant == "unconfigured"
            or (catalog_entry.capacity_binding_resources is not None
                and identity.resource_id in catalog_entry.capacity_binding_resources)
        )
    )


def _lookup_cell(
    cells: tuple[CompatibilityCell, ...],
    identity: ResourceIdentity,
    feature: str,
) -> CompatibilityCell | None:
    """The current matrix cell for one resource and feature, or ``None``.

    A variant-qualified cell takes precedence over a backend-level cell for
    a variant-qualified resource; a variant-specific cell never applies to
    a resource that carries no variant qualifier (the granularities
    disagree — fail closed as unknown).
    """
    identity_variant = identity.variant
    specific: CompatibilityCell | None = None
    backend: CompatibilityCell | None = None
    for cell in cells:
        if (
            cell.channel == identity.channel
            and cell.provider == identity.provider
            and cell.model == identity.model
            and cell.feature == feature
        ):
            if cell.variant is None:
                backend = cell
            elif identity_variant is not None and cell.variant == identity_variant:
                specific = cell
    return specific if specific is not None else backend


def _spend_limit_codes(
    entry: ResourceRegistryEntry, limit: SpendingLimit
) -> tuple[str, ...]:
    """Spending-limit reason codes for one resource (fail closed).

    Only entitlements with a marginal monetary spend are gated: a
    subscription, promotional or local/ungated surface has no marginal
    per-token monetary cost, so a configured limit cannot exclude it. A
    metered surface without a cost record is unverifiable (never free), and
    any known price above the ceiling exceeds the limit.
    """
    identity = entry.identity
    if identity.entitlement not in METERED_ENTITLEMENTS:
        if identity.entitlement == "unknown":
            return ("spend_limit_unverifiable",)
        return ()
    cost = entry.cost
    if cost is None:
        return ("spend_limit_unverifiable",)
    prices = [
        price
        for price in (
            cost.input_micro_usd_per_mtoken,
            cost.output_micro_usd_per_mtoken,
        )
        if price is not None
    ]
    if not prices:
        return ("spend_limit_unverifiable",)
    if any(price > limit.micro_usd_per_mtoken_max for price in prices):
        return ("spend_limit_exceeded",)
    return ()


def _authorization_failure_codes(
    entry: ResourceRegistryEntry, effective: _EffectiveAuthorization, *,
    execution_assurances: tuple[ExecutionAssurance, ...] = (), assessed_at: datetime | None = None,
) -> tuple[str, ...]:
    """All authorization-stage reason codes for one resource, in fixed order."""
    identity = entry.identity
    codes: list[str] = []
    if (
        effective.allowed_providers is not None
        and identity.provider not in effective.allowed_providers
    ):
        codes.append("unauthorized_provider")
    if (
        effective.allowed_channels is not None
        and identity.channel not in effective.allowed_channels
    ):
        codes.append("unauthorized_channel")
    if (
        effective.allowed_entitlements is not None
        and identity.entitlement not in effective.allowed_entitlements
    ):
        codes.append("unauthorized_entitlement")
    if (identity.resource_id in effective.blocked_resource_ids
            or (effective.allowed_resources is not None and identity not in effective.allowed_resources)):
        codes.append("resource_blocked")
    if effective.spend_limit is not None:
        codes.extend(_spend_limit_codes(entry, effective.spend_limit))
    if effective.strict_no_payg:
        if identity.entitlement in METERED_ENTITLEMENTS:
            codes.append("no_payg_access_mode_forbidden")
        elif identity.entitlement == "unknown":
            codes.append("no_payg_path_unverified")
        else:
            matches = tuple(item for item in execution_assurances if item.current_scope.resource == identity)
            if len(matches) != 1 or assessed_at is None:
                codes.append("no_payg_evidence_unavailable")
            else:
                codes.extend(matches[0].refusal_codes(identity, assessed_at, max_age_seconds=entry.freshness_ttl_seconds))
    return tuple(codes)


def observer_candidate_is_visible(
    identity: ModelIdentity,
    resource_ids: tuple[str, ...],
    *,
    catalog: ModelCatalog,
    registry_snapshot: RegistrySnapshot,
    admin_constraints: AdministratorConstraints,
    client_authorization: ClientAuthorization,
    execution_assurances: tuple[ExecutionAssurance, ...],
    assessed_at: datetime,
) -> bool:
    """Recheck local registration, model binding and current authorization before revealing a refusal."""
    resources = frozenset(resource_ids)
    if not resources:
        return False
    effective = _effective_authorization(admin_constraints, client_authorization, None)
    return any(
        entry.identity.resource_id in resources
        and identity in _bind_identities(entry, catalog)
        and not _authorization_failure_codes(entry, effective, execution_assurances=execution_assurances,
                                             assessed_at=assessed_at)
        for entry in registry_snapshot.entries
    )


def administrator_resource_refusals(
    entry: ResourceRegistryEntry, admin_constraints: AdministratorConstraints,
) -> tuple[str, ...]:
    """Explain whether a resource is permitted by current administrator policy."""
    return _authorization_failure_codes(
        entry, _effective_authorization(admin_constraints, ClientAuthorization(), None)
    )


def availability_failure_codes(
    entry: ResourceRegistryEntry,
    eligibility_reports: tuple[ExecutionEligibility, ...],
) -> tuple[str, ...]:
    """Availability-stage reason codes (empty when fully available).

    Fail closed on every non-fresh, non-``ok`` or execution-ineligible
    state: ``never_observed`` is an honest unknown (never healthy),
    staleness never rewrites the observed health, and a D-039 report that
    is not ``eligible`` blocks the provider's resources. Absence of a
    report means the eligibility stage never applies — never "eligible" by
    default (D-039, preserved verbatim).
    """
    codes: list[str] = []
    if entry.freshness == "never_observed":
        codes.append("resource_never_observed")
    elif entry.freshness == "stale":
        codes.append("resource_stale")
    observation = entry.observation
    if observation is not None and observation.health.status != "ok":
        codes.append("resource_unhealthy")
    report = next(
        (r for r in eligibility_reports if r.provider == entry.identity.provider),
        None,
    )
    if report is not None and report.state != "eligible":
        codes.append("execution_ineligible")
    return tuple(codes)


def _compatibility_failure(
    entry: ResourceRegistryEntry,
    request: RequestBinding,
    cells: tuple[CompatibilityCell, ...],
    requirement: TaskRequirement,
    hard_output_tokens: int | None,
    variant_resolved: bool,
    configured_reasoning_required: bool = False,
    output_checks: list[tuple[str, str | None, int, int | None, bool]] | None = None,
) -> tuple[tuple[str, ...], str | None, str | None]:
    """Compatibility-stage failure codes plus the first failing feature.

    Requested features must have a ``PASS`` or ``PARTIAL`` matrix cell;
    ``UNSUPPORTED``, ``UNKNOWN`` and a missing cell fail closed with the
    distinguishing code. The numeric context ceiling is the M01
    registration's ``context_limit_tokens``: unknown fails closed when a
    context minimum is required, and a known ceiling below the requirement
    is insufficient. The output dimension applies the SAME pre-ranking
    discipline through the shared :func:`route_output_code` rule (D-058):
    a route whose evidenced output capability cannot satisfy the request's
    output semantics is INELIGIBLE before ranking — a correctness
    requirement, so a request never routes to a weaker route when another
    route serving the exact same identity can satisfy it. Returns the
    sorted-duplicate-free code tuple in fixed evaluation order together
    with the first failing matrix feature and its cell value (``None``
    when the failure is a numeric ceiling or the cell is missing).
    """
    codes: list[str] = []
    first_feature: str | None = None
    first_value: str | None = None
    for flag_getter, feature in _REQUEST_FEATURE_MAP:
        if not (flag_getter(request) or (
            feature == "reasoning_controls" and configured_reasoning_required
        )):
            continue
        cell = _lookup_cell(cells, entry.identity, feature)
        if cell is None:
            code, value = "compatibility_unknown", None
        elif cell.value == "UNKNOWN":
            code, value = "compatibility_unknown", cell.value
        elif cell.value == "UNSUPPORTED":
            code, value = "compatibility_unsupported", cell.value
        else:
            continue
        codes.append(code)
        if first_feature is None:
            first_feature = feature
            first_value = value
    minimum_context = requirement.hard_constraints.minimum_input_context_tokens
    if minimum_context is not None:
        context_limit = entry.capabilities.context_limit_tokens
        if context_limit is None:
            codes.append("context_limit_unknown")
        elif context_limit < minimum_context:
            codes.append("context_limit_insufficient")
    for constraint, demand, enforce in (
        ("minimum_output_tokens", requirement.hard_constraints.minimum_output_tokens, False),
        ("maximum_output_tokens", request.maximum_output_tokens, True),
    ):
        if demand is not None:
            code, ceiling, used_hard_limit = route_output_check(
                entry.capabilities, hard_output_tokens=hard_output_tokens, requested_output_tokens=demand,
                variant_resolved=variant_resolved, enforce_limit=enforce,
            )
            if code is not None:
                codes.append(code)
            if output_checks is not None:
                output_checks.append((constraint, code, demand, ceiling, used_hard_limit))
    # The docstring promises a sorted, duplicate-free code tuple: two
    # required features can fail with the SAME code (e.g. two missing
    # cells both yield compatibility_unknown), and TargetExclusion's
    # strict reason-code grammar rejects duplicates.
    return tuple(sorted(set(codes))), first_feature, first_value


def _parse_promotion_bounds(
    promotion: PromotionObservation,
) -> tuple[datetime | None, datetime | None]:
    valid_from = (
        None
        if promotion.valid_from is None
        else _parse_canonical_ts(promotion.valid_from, "promotion.valid_from")
    )
    valid_until = (
        None
        if promotion.valid_until is None
        else _parse_canonical_ts(promotion.valid_until, "promotion.valid_until")
    )
    return valid_from, valid_until


def _promotion_matches(
    promotion: PromotionObservation, entry: ResourceRegistryEntry
) -> bool:
    """Whether a promotion's evidenced scopes match one resource.

    Every present scope must match; a scope that is absent is unknown and
    never means "applies everywhere" (M01). A ``plan`` scope cannot be
    verified against a resource at all (resource identity carries no plan),
    so a promotion carrying one never contributes a preference — fail
    closed, exactly like every other unverifiable fact.
    """
    if promotion.plan is not None:
        return False
    identity = entry.identity
    if promotion.channel is not None and promotion.channel != identity.channel:
        return False
    if promotion.provider is not None and promotion.provider != identity.provider:
        return False
    if promotion.model is not None and promotion.model != identity.model:
        return False
    return True


def _promotion_preference(
    entry: ResourceRegistryEntry, evaluated_at: datetime
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Active contributing promotion sources and expired relevant sources.

    A promotion contributes a target-level routing preference only while
    its validity period covers the evaluation instant and its evidenced
    scopes match the resource. An expired promotion whose scopes WOULD
    match is reported separately (the "why did the preference disappear?"
    provenance) and never contributes. A promotion is never proof that an
    execution qualifies for it (D-039 gating remains the proof path).
    """
    observation = entry.observation
    if observation is None or not observation.promotions:
        return (), ()
    active: set[str] = set()
    expired: set[str] = set()
    for promotion in observation.promotions:
        if not _promotion_matches(promotion, entry):
            continue
        valid_from, valid_until = _parse_promotion_bounds(promotion)
        if valid_until is not None and valid_until < evaluated_at:
            expired.add(promotion.source)
            continue
        if valid_from is not None and valid_from > evaluated_at:
            continue
        active.add(promotion.source)
    return tuple(sorted(active)), tuple(sorted(expired))


def _request_output_context(
    request: RequestBinding,
    entry: ResourceRegistryEntry,
    catalog: ModelCatalog,
) -> tuple[int | None, bool]:
    """The exact-variant hard output fact for one candidate route.

    The executing variant is resolved whenever the request names it
    exactly — a pinned request carries the variant in its target identity,
    a logical request resolves the effort variant before admission (D-055)
    — and the returned hard output is THAT calibrated variant's own
    ``hard_properties.output_tokens`` (D-058: never a sibling variant's
    calibration, never a minimum across variants). For profile-alias
    requests the variant is resolved later by the selector, so the hard
    fact is reported unresolved (``variant_resolved=False``); the
    selector's per-entry ``evaluate_hard_constraints`` still gates each
    exact variant's hard properties there.
    A logical model narrowed to same-effort configurations may leave variant
    choice to the core; a variant-qualified resource still supplies its exact
    catalog output fact. An unqualified multi-variant resource stays unresolved.
    """
    effective_variant = request.explicit_variant
    if effective_variant is None and request.pinned_target is not None:
        effective_variant = request.pinned_target.model.variant
    if (
        effective_variant is None
        and request.explicit_model is not None
        and request.explicit_model.provider == entry.identity.provider
        and request.explicit_model.model == entry.identity.model
    ):
        # Same-effort logical configurations still use each qualified resource's
        # exact calibration, never a sibling variant's output ceiling.
        effective_variant = entry.identity.variant
    if effective_variant is None:
        return None, False
    identity = entry.identity
    for catalog_entry in catalog.entries:
        if (
            catalog_entry.identity.provider == identity.provider
            and catalog_entry.identity.model == identity.model
            and catalog_entry.identity.variant == effective_variant
        ):
            return catalog_entry.hard_properties.output_tokens, True
    return None, True


def _evaluate_resource(
    entry: ResourceRegistryEntry,
    catalog: ModelCatalog,
    effective: _EffectiveAuthorization,
    request: RequestBinding,
    cells: tuple[CompatibilityCell, ...],
    requirement: TaskRequirement,
    eligibility_reports: tuple[ExecutionEligibility, ...],
    evaluated_at: datetime,
    continuation_capable_resource_ids: frozenset[str] | None = None,
    configured_reasoning_required: bool = False,
    execution_assurances: tuple[ExecutionAssurance, ...] = (),
    require_catalog_effort: bool = False,
    available_adapter_resource_ids: frozenset[str] | None = None,
    mi_blocked: frozenset[ModelIdentity] | None = None,
    mi_effort_required: frozenset[ModelIdentity] | None = None,
    on_mi_check: Callable[[ResourceIdentity, tuple[ModelIdentity, ...], bool], None] | None = None,
    on_identity_refusal: Callable[[ResourceIdentity, ModelIdentity, str, str | None], None] | None = None,
    mi_baseline: ModelCatalog | None = None,
    pinned_body_effort: str | None = None,
) -> _ResourceGate:
    """Run the frozen gate pipeline for one resource.

    Stage order: ``binding -> authorization -> availability ->
    compatibility``; the first failing stage wins and later stages never
    run merely to populate fields. Promotion preference is evaluated for
    every resource regardless of the gate outcome so expired preferences
    stay explainable.
    """
    if not entry.capabilities.context_evidence_is_current(canonical_instant(evaluated_at)):
        entry = replace(entry, capabilities=replace(
            entry.capabilities, context_limit_tokens=None,
            context_evidence_ref=None, context_evidence_valid_until=None,
            context_evidence_verified_at=None,
            context_evidence_runtime_version=None,
            total_context_window_tokens=None,
        ))
    bound = _bind_identities(entry, catalog)
    promotion_sources, _ = _promotion_preference(entry, evaluated_at)
    if not bound:
        return _ResourceGate(
            entry=entry,
            bound_identities=(),
            qualified=False,
            stage="binding",
            reason_codes=("capability_unassessed",),
            promotion_sources=promotion_sources,
        )
    authorization_codes = _authorization_failure_codes(entry, effective, execution_assurances=execution_assurances,
                                                       assessed_at=evaluated_at)
    if authorization_codes:
        return _ResourceGate(
            entry=entry,
            bound_identities=bound,
            qualified=False,
            stage="authorization",
            reason_codes=authorization_codes,
            promotion_sources=promotion_sources,
        )
    if pinned_body_effort is not None and request.pinned_target is not None:
        pin = request.pinned_target
        evidence = next((fact for fact in catalog.entries if fact.identity == pin.model), None)
        if (evidence is None or evidence.reasoning_effort != pinned_body_effort
                or pin.resource_id not in (evidence.capacity_binding_resources or ())):
            return _ResourceGate(entry=entry, bound_identities=bound, qualified=False, stage="binding",
                                 reason_codes=("reasoning_effort_unverified",), promotion_sources=promotion_sources)
    mi_usable = tuple(identity for identity in bound if identity not in (mi_blocked or ()))
    if on_mi_check is not None and mi_usable != bound:
        on_mi_check(entry.identity, tuple(identity for identity in bound if identity not in mi_usable), True)
    if not mi_usable:
        return _ResourceGate(
            entry=entry, bound_identities=bound, qualified=False,
            stage="authorization", reason_codes=("resource_blocked",),
            promotion_sources=promotion_sources,
        )
    bound = mi_usable
    availability_codes = list(availability_failure_codes(entry, eligibility_reports))
    if available_adapter_resource_ids is not None and entry.identity.resource_id not in available_adapter_resource_ids:
        availability_codes.append("adapter_unavailable")
    if request.requires_tool_calls and entry.identity.channel == "worker_bridged":
        # D-062 (review round 2, finding 3): the client-tool round trip
        # needs the owning worker's LIVE protocol-v3 negotiation. This is
        # an availability fact of the specific resource, checked BEFORE
        # ranking — a v2 worker is never selected for a tool-bearing
        # request when a v3 worker serves the same identity, and a
        # missing live fact fails closed. Static matrix cells stay
        # untouched.
        if (
            continuation_capable_resource_ids is None
            or entry.identity.resource_id not in continuation_capable_resource_ids
        ):
            availability_codes.append("worker_continuation_unavailable")
    availability_codes = tuple(sorted(availability_codes))
    if availability_codes:
        report = next(
            (
                r
                for r in eligibility_reports
                if r.provider == entry.identity.provider and r.state != "eligible"
            ),
            None,
        )
        return _ResourceGate(
            entry=entry,
            bound_identities=bound,
            qualified=False,
            stage="availability",
            reason_codes=availability_codes,
            health_status=(
                None if entry.observation is None else entry.observation.health.status
            ),
            eligibility=report,
            promotion_sources=promotion_sources,
        )
    output_context = _request_output_context(request, entry, catalog)
    if (catalog.catalog_version is None and entry.identity.provider == "strata"
            and (request.requires_reasoning_controls or requirement.hard_constraints.requires_reasoning_mode is True)
            and not any(fact.identity in bound and fact.reasoning_effort is not None
                        and entry.identity.resource_id in (fact.capacity_binding_resources or ())
                        for fact in catalog.entries)):
        return _ResourceGate(entry=entry, bound_identities=bound, qualified=False, stage="compatibility",
                             reason_codes=("compatibility_unknown",), promotion_sources=promotion_sources)
    output_checks: list[tuple[str, str | None, int, int | None, bool]] = []
    compatibility_codes, first_feature, first_value = _compatibility_failure(
        entry,
        request,
        cells,
        requirement,
        *output_context,
        configured_reasoning_required=configured_reasoning_required,
        output_checks=output_checks,
    )
    if mi_baseline is not None and on_mi_check is not None:
        old_limit, _ = _request_output_context(request, entry, mi_baseline)
        new_limit, resolved = output_context
        if (resolved and new_limit is not None and old_limit is not None and new_limit < old_limit
                and any(check[4] for check in output_checks)):
            variant = request.pinned_target.model.variant if request.pinned_target is not None else request.explicit_variant or entry.identity.variant
            on_mi_check(entry.identity, tuple(item for item in bound if item.variant == variant), False)
    if compatibility_codes:
        token_refusals = [(code, constraint, required, actual) for constraint, code, required, actual, _ in output_checks
                          if code == "output_limit_insufficient" and actual is not None]
        minimum_context = requirement.hard_constraints.minimum_input_context_tokens
        context_limit = entry.capabilities.context_limit_tokens
        if "context_limit_insufficient" in compatibility_codes and minimum_context is not None and context_limit is not None:
            token_refusals.append(("context_limit_insufficient", "minimum_input_context_tokens", minimum_context, context_limit))
        return _ResourceGate(
            entry=entry,
            bound_identities=bound,
            qualified=False,
            stage="compatibility",
            reason_codes=compatibility_codes,
            compatibility_feature=first_feature,
            compatibility_value=first_value,
            promotion_sources=promotion_sources,
            token_refusals=tuple(token_refusals),
        )
    if require_catalog_effort or any(identity in (mi_effort_required or ()) for identity in bound):
        usable: list[ModelIdentity] = []
        effort_failure: tuple[tuple[str, ...], str | None, str | None] | None = None
        for identity in bound:
            candidate = next(item for item in catalog.entries if item.identity == identity)
            failure = _compatibility_failure(
                entry, request, cells, requirement, *_request_output_context(request, entry, catalog),
                configured_reasoning_required=configured_reasoning_required or (
                    candidate.reasoning_effort is not None
                    and (catalog.catalog_version is not None or (candidate.capacity_binding_resources is not None
                         and entry.identity.resource_id in candidate.capacity_binding_resources))
                    and (require_catalog_effort or identity in (mi_effort_required or ()))
                ),
            )
            if not failure[0]:
                usable.append(identity)
            else:
                if on_identity_refusal is not None:
                    on_identity_refusal(entry.identity, identity, failure[0][0], failure[1])
                if effort_failure is None:
                    effort_failure = failure
        if not usable:
            assert effort_failure is not None
            return _ResourceGate(entry=entry, bound_identities=bound, qualified=False,
                stage="compatibility", reason_codes=effort_failure[0],
                compatibility_feature=effort_failure[1], compatibility_value=effort_failure[2],
                promotion_sources=promotion_sources)
        bound = tuple(usable)
    return _ResourceGate(
        entry=entry,
        bound_identities=bound,
        qualified=True,
        promotion_sources=promotion_sources,
    )


# ── Output contracts ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class RouteTarget:
    """One authorized executable target (the five D-042 dimensions).

    ``resource`` carries the execution channel/surface, the physical
    backend model and the entitlement; ``resource.resource_id`` is the
    executable-target reference a client pins to execute this choice.
    ``model`` is the calibrated catalog identity (physical model/variant)
    the target executes. Together the pair identifies the target exactly:
    ``PinnedTarget.from_route_target`` (or ``from_route_target_dict`` over
    the serialized target) converts it into the pin admission re-checks,
    so no target dimension is ever reconstructed from outside the
    decision. ``quota_pools`` are the resource's CONFIRMED
    shared pools (D-042): pools exist only from explicit confirmed
    ``quota_pool_ids``, never inferred. ``routing_profile`` is the client
    routing profile under which the decision was made.
    ``shares_quota_pool_with_selected`` is ``True`` only on target
    alternatives whose confirmed pools intersect the selected target's —
    they draw one budget and are never independent fallback capacity
    (there is no automatic failover).
    """

    resource: ResourceIdentity
    model: ModelIdentity
    quota_pools: tuple[str, ...] = ()
    routing_profile: str | None = None
    promotion_sources: tuple[str, ...] = ()
    shares_quota_pool_with_selected: bool = False
    context_evidence_ref: str | None = None
    context_evidence_valid_until: str | None = None
    context_evidence_verified_at: str | None = None
    context_evidence_runtime_version: str | None = None
    context_limit_tokens: int | None = None
    evidenced_reasoning_effort: str | None = None

    def __post_init__(self) -> None:
        _ = _v_instance_of(self.resource, ResourceIdentity, "route_target.resource")
        _ = _v_instance_of(self.model, ModelIdentity, "route_target.model")
        _ = _v_sorted_safe_ids(self.quota_pools, "route_target.quota_pools")
        if self.routing_profile is not None:
            _ = _v_safe_id(self.routing_profile, "route_target.routing_profile")
        _ = _v_sorted_safe_ids(
            self.promotion_sources, "route_target.promotion_sources"
        )
        _ = _v_bool(
            self.shares_quota_pool_with_selected,
            "route_target.shares_quota_pool_with_selected",
        )
        if self.context_evidence_ref is not None:
            _ = _v_safe_id(self.context_evidence_ref, "route_target.context_evidence_ref")
            if self.context_evidence_valid_until is None or self.context_evidence_verified_at is None or self.context_evidence_runtime_version is None or self.context_limit_tokens is None:
                raise RouteContractValidationError("route_target: incomplete context evidence")
            try:
                _ = validate_runtime_version(self.context_evidence_runtime_version)
            except ValueError:
                raise RouteContractValidationError("route_target: invalid runtime version") from None
            _ = _parse_canonical_ts(self.context_evidence_valid_until, "route_target.context_evidence_valid_until")
            _ = _parse_canonical_ts(self.context_evidence_verified_at, "route_target.context_evidence_verified_at")
            if self.context_evidence_verified_at >= self.context_evidence_valid_until:
                raise RouteContractValidationError("route_target: invalid context evidence interval")
            _ = _v_int(self.context_limit_tokens, "route_target.context_limit_tokens", lo=1)
        elif self.context_evidence_valid_until is not None or self.context_evidence_verified_at is not None or self.context_evidence_runtime_version is not None or self.context_limit_tokens is not None:
            raise RouteContractValidationError("route_target: incomplete context evidence")
        if self.evidenced_reasoning_effort is not None:
            _ = _v_safe_id(self.evidenced_reasoning_effort, "route_target.reasoning_effort")

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "resource": self.resource.to_dict(),
            "model": self.model.to_dict(),
            "quota_pools": list(self.quota_pools),
        }
        if self.routing_profile is not None:
            out["routing_profile"] = self.routing_profile
        if self.promotion_sources:
            out["promotion_sources"] = list(self.promotion_sources)
        if self.shares_quota_pool_with_selected:
            out["shares_quota_pool_with_selected"] = True
        if self.context_evidence_ref is not None:
            out["context_evidence"] = {
                "kind": "administrator_attested", "reference": self.context_evidence_ref,
                "valid_until": self.context_evidence_valid_until, "input_tokens": self.context_limit_tokens,
                "verified_at": self.context_evidence_verified_at,
                "runtime_version": self.context_evidence_runtime_version,
            }
        if self.evidenced_reasoning_effort is not None:
            out["reasoning_effort"] = self.evidenced_reasoning_effort
        return out


@dataclass(frozen=True)
class TargetExclusion:
    """One typed per-resource exclusion record (first failing stage wins).

    ``stage`` is from the closed ``ROUTE_EXCLUSION_STAGES`` vocabulary and
    ``reason_codes`` carries at least one primary code for that stage plus
    any additional codes of the same stage, sorted. The structured detail
    fields carry the failing state honestly (health status, freshness,
    compatibility feature/value, the paired D-039 report) without ever
    embedding raw provider payloads or account identifiers.
    """

    resource_id: str
    stage: str
    reason_codes: tuple[str, ...]
    channel: str | None = None
    provider: str | None = None
    model: str | None = None
    variant: str | None = None
    health_status: str | None = None
    freshness: str | None = None
    compatibility_feature: str | None = None
    compatibility_value: str | None = None
    execution_eligibility: ExecutionEligibility | None = None

    _REQUIRED: ClassVar[tuple[str, ...]] = ("resource_id", "stage", "reason_codes")
    _OPTIONAL: ClassVar[tuple[str, ...]] = (
        "channel",
        "provider",
        "model",
        "variant",
        "health_status",
        "freshness",
        "compatibility_feature",
        "compatibility_value",
        "execution_eligibility",
    )

    def __post_init__(self) -> None:
        _ = _v_safe_id(self.resource_id, "target_exclusion.resource_id")
        stage = _v_enum(
            self.stage, frozenset(ROUTE_EXCLUSION_STAGES), "target_exclusion.stage"
        )
        codes = _v_sorted_safe_ids(self.reason_codes, "target_exclusion.reason_codes")
        if not codes:
            raise RouteContractValidationError(
                "target_exclusion: an excluded resource requires at least one "
                + "reason code"
            )
        object.__setattr__(self, "reason_codes", codes)
        stage_reasons = _STAGE_REASONS[stage]
        if not stage_reasons & set(codes):
            raise RouteContractValidationError(
                "target_exclusion: reason codes "
                + f"{list(codes)} carry no primary code for stage {stage!r}"
            )
        if self.channel is not None:
            _ = _v_enum(self.channel, EXECUTION_CHANNELS, "target_exclusion.channel")
        if self.provider is not None:
            _ = _v_safe_id(self.provider, "target_exclusion.provider")
        if self.model is not None:
            _ = _v_safe_id(self.model, "target_exclusion.model")
        if self.variant is not None:
            _ = _v_safe_id(self.variant, "target_exclusion.variant")
        if self.health_status is not None:
            _ = _v_enum(
                self.health_status,
                RESOURCE_HEALTH_STATUSES,
                "target_exclusion.health_status",
            )
        if self.freshness is not None:
            _ = _v_enum(
                self.freshness, FRESHNESS_STATES, "target_exclusion.freshness"
            )
        if self.compatibility_feature is not None:
            _ = _v_enum(
                self.compatibility_feature,
                frozenset(COMPAT_FEATURES),
                "target_exclusion.compatibility_feature",
            )
            if stage != "compatibility":
                raise RouteContractValidationError(
                    "target_exclusion: compatibility_feature is carried only "
                    + "on compatibility-stage exclusions"
                )
        if self.compatibility_value is not None:
            _ = _v_enum(
                self.compatibility_value,
                COMPAT_CELL_VALUES,
                "target_exclusion.compatibility_value",
            )
        if self.execution_eligibility is not None:
            _ = _v_instance_of(
                self.execution_eligibility,
                ExecutionEligibility,
                "target_exclusion.execution_eligibility",
            )
            if stage != "availability":
                raise RouteContractValidationError(
                    "target_exclusion: execution_eligibility is carried only "
                    + "on availability-stage exclusions"
                )

    @classmethod
    def from_dict(cls, d: object) -> "TargetExclusion":
        dd = _v_exact_shape(d, cls._REQUIRED, cls._OPTIONAL, "target_exclusion")
        raw_codes = dd["reason_codes"]
        if not isinstance(raw_codes, list):
            raise RouteContractValidationError(
                f"target_exclusion.reason_codes: expected list, got "
                + f"{type(raw_codes).__name__}"
            )
        eligibility: ExecutionEligibility | None = None
        if _optional_present(dd, "execution_eligibility"):
            eligibility = ExecutionEligibility.from_dict(dd["execution_eligibility"])
        return cls(
            resource_id=_v_safe_id(dd["resource_id"], "target_exclusion.resource_id"),
            stage=_v_enum(
                dd["stage"],
                frozenset(ROUTE_EXCLUSION_STAGES),
                "target_exclusion.stage",
            ),
            reason_codes=tuple(cast("list[str]", raw_codes)),
            channel=(
                None
                if not _optional_present(dd, "channel")
                else _v_enum(
                    dd["channel"], EXECUTION_CHANNELS, "target_exclusion.channel"
                )
            ),
            provider=(
                None
                if not _optional_present(dd, "provider")
                else _v_safe_id(dd["provider"], "target_exclusion.provider")
            ),
            model=(
                None
                if not _optional_present(dd, "model")
                else _v_safe_id(dd["model"], "target_exclusion.model")
            ),
            variant=(
                None if not _optional_present(dd, "variant")
                else _v_safe_id(dd["variant"], "target_exclusion.variant")
            ),
            health_status=(
                None
                if not _optional_present(dd, "health_status")
                else _v_enum(
                    dd["health_status"],
                    RESOURCE_HEALTH_STATUSES,
                    "target_exclusion.health_status",
                )
            ),
            freshness=(
                None
                if not _optional_present(dd, "freshness")
                else _v_enum(
                    dd["freshness"], FRESHNESS_STATES, "target_exclusion.freshness"
                )
            ),
            compatibility_feature=(
                None
                if not _optional_present(dd, "compatibility_feature")
                else _v_enum(
                    dd["compatibility_feature"],
                    frozenset(COMPAT_FEATURES),
                    "target_exclusion.compatibility_feature",
                )
            ),
            compatibility_value=(
                None
                if not _optional_present(dd, "compatibility_value")
                else _v_enum(
                    dd["compatibility_value"],
                    COMPAT_CELL_VALUES,
                    "target_exclusion.compatibility_value",
                )
            ),
            execution_eligibility=eligibility,
        )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "resource_id": self.resource_id,
            "stage": self.stage,
            "reason_codes": list(self.reason_codes),
        }
        if self.channel is not None:
            out["channel"] = self.channel
        if self.provider is not None:
            out["provider"] = self.provider
        if self.model is not None:
            out["model"] = self.model
        if self.variant is not None:
            out["variant"] = self.variant
        if self.health_status is not None:
            out["health_status"] = self.health_status
        if self.freshness is not None:
            out["freshness"] = self.freshness
        if self.compatibility_feature is not None:
            out["compatibility_feature"] = self.compatibility_feature
        if self.compatibility_value is not None:
            out["compatibility_value"] = self.compatibility_value
        if self.execution_eligibility is not None:
            out["execution_eligibility"] = self.execution_eligibility.to_dict()
        return out


def _derive_decision_id(content: Mapping[str, object]) -> str:
    """Derive the deterministic decision id from serialized decision content.

    SHA-256 over the canonical JSON rendering (sorted keys, compact
    separators) of the decision content EXCLUDING the decision id itself,
    prefixed ``rd-``. Identical inputs and evaluation time therefore
    produce the identical identifier, and any content difference — however
    small — produces a different one.
    """
    rendered = json.dumps(content, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(rendered.encode("utf-8")).hexdigest()
    return f"rd-{digest[:32]}"


@dataclass(frozen=True)
class RouteDecision:
    """The structured deterministic route decision (D-042).

    ``selection`` embeds the complete model-level
    :class:`~scarcity_router.selector.SelectionDecision` — evaluated
    instant, resolved requirement, catalog/policy versions, profile
    provenance, ranked candidates, model-level exclusions, closest
    candidates and degraded state — so nothing about the underlying
    balanced decision is hidden. The route layer adds the executable
    target (five D-042 dimensions), its target-level alternatives, the
    per-resource exclusion records, the identities removed by target
    narrowing and the expired-promotion provenance.

    ``decision_id`` is derived deterministically from the serialized
    decision content (excluding the id itself) when omitted — the
    recommended path, which makes the id content-addressed; an explicitly
    supplied value must be a valid safe identifier and is preserved
    verbatim. Like the selector's output contracts this record serializes
    with ``to_dict`` only — deserialization of decisions is not an input
    boundary.
    """

    status: str
    selection: SelectionDecision
    registry_revision: int
    registry_generated_at: str
    target: RouteTarget | None = None
    target_alternatives: tuple[RouteTarget, ...] = ()
    unroutable_identities: tuple[ModelIdentity, ...] = ()
    target_exclusions: tuple[TargetExclusion, ...] = ()
    expired_promotions: tuple[str, ...] = ()
    pinned: bool = False
    reason_codes: tuple[str, ...] = ()
    decision_id: str | None = None
    schema_version: int = ROUTE_DECISION_SCHEMA_VERSION
    mi_use: MIUse | None = None
    ollama_mi_applied: bool = False
    mi_participated: bool = field(default=False, compare=False, repr=False)
    observer_gate_exclusions: tuple[tuple[str, ModelIdentity], ...] = field(default=(), compare=False, repr=False)
    observer_token_refusals: tuple[tuple[str, str, str, int, int], ...] = field(default=(), compare=False, repr=False)
    observer_candidate_identities: frozenset[ModelIdentity] | None = field(default=None, compare=False, repr=False)
    observer_mi_blocked: frozenset[ModelIdentity] = field(default=frozenset(), compare=False, repr=False)
    observer_mi_blocked_resources: tuple[tuple[str, ModelIdentity], ...] = field(default=(), compare=False, repr=False)
    observer_mi_resource_bindings: tuple[tuple[str, ModelIdentity], ...] = field(default=(), compare=False, repr=False)
    observer_output_floor_from_cap: bool = field(default=False, compare=False, repr=False)
    observer_identity_refusals: tuple[tuple[str, ModelIdentity, str, str], ...] = field(default=(), compare=False, repr=False)
    observer_gate_token_refusals: tuple[tuple[str, ModelIdentity, str, str, int, int], ...] = field(default=(), compare=False, repr=False)
    observer_visible_resources: tuple[tuple[str, ModelIdentity], ...] = field(default=(), compare=False, repr=False)
    observer_selector_resources: tuple[tuple[str, ModelIdentity], ...] = field(default=(), compare=False, repr=False)
    observer_selector_refusals: tuple[tuple[str, ModelIdentity, str, str], ...] = field(default=(), compare=False, repr=False)

    def __post_init__(self) -> None:
        _ = _v_int(
            self.schema_version,
            "route_decision.schema_version",
            lo=ROUTE_DECISION_SCHEMA_VERSION,
        )
        if self.schema_version not in (1, 2):
            raise RouteContractValidationError(
                f"route_decision.schema_version: expected int "
                + f"1 or 2, got {self.schema_version!r}"
            )
        _ = _v_enum(self.status, ROUTE_STATUSES, "route_decision.status")
        _ = _v_instance_of(
            self.selection, SelectionDecision, "route_decision.selection"
        )
        expected_schema = 2 if self.selection.catalog_version is None else 1
        if self.schema_version != expected_schema:
            raise RouteContractValidationError(
                "route_decision.schema_version does not match selection provenance"
            )
        _ = _v_int(self.registry_revision, "route_decision.registry_revision", lo=0)
        _ = _v_text(
            self.registry_generated_at,
            "route_decision.registry_generated_at",
            max_len=64,
        )
        _ = _parse_canonical_ts(
            self.registry_generated_at, "route_decision.registry_generated_at"
        )
        if self.target is not None:
            _ = _v_instance_of(self.target, RouteTarget, "route_decision.target")
        _ = _v_tuple_of(
            self.target_alternatives,
            RouteTarget,
            "route_decision.target_alternatives",
        )
        _ = _v_tuple_of(
            self.unroutable_identities,
            ModelIdentity,
            "route_decision.unroutable_identities",
        )
        seen_keys = {_identity_key(identity) for identity in self.unroutable_identities}
        if len(seen_keys) != len(self.unroutable_identities):
            raise RouteContractValidationError(
                "route_decision.unroutable_identities: duplicate identities "
                + "are not permitted"
            )
        _ = _v_tuple_of(
            self.target_exclusions, TargetExclusion, "route_decision.target_exclusions"
        )
        _ = _v_sorted_safe_ids(
            self.expired_promotions, "route_decision.expired_promotions"
        )
        _ = _v_bool(self.pinned, "route_decision.pinned")
        codes = _v_sorted_safe_ids(
            self.reason_codes, "route_decision.reason_codes", allowed=ROUTE_REASON_CODES
        )
        object.__setattr__(self, "reason_codes", codes)
        if self.status == ROUTE_STATUS_SELECTED:
            if self.target is None:
                raise RouteContractValidationError(
                    "route_decision: a selected decision requires a target"
                )
            if self.target.shares_quota_pool_with_selected:
                raise RouteContractValidationError(
                    "route_decision: the selected target never shares a pool "
                    + "with itself"
                )
            if set(codes) != {"route_selected"}:
                raise RouteContractValidationError(
                    "route_decision: a selected decision carries exactly the "
                    + "'route_selected' reason code"
                )
        else:
            if self.target is not None or self.target_alternatives:
                raise RouteContractValidationError(
                    "route_decision: a no-solution result has no target"
                )
            if "no_eligible_target" not in codes:
                raise RouteContractValidationError(
                    "route_decision: a no-solution result requires the "
                    + "'no_eligible_target' reason code"
                )
            if self.pinned and "pinned_request_failed" not in codes:
                raise RouteContractValidationError(
                    "route_decision: a failed pinned request carries the "
                    + "'pinned_request_failed' reason code"
                )
        if self.decision_id is None:
            object.__setattr__(
                self, "decision_id", _derive_decision_id(self._content_dict())
            )
        else:
            _ = _v_safe_id(self.decision_id, "route_decision.decision_id")

    def _content_dict(self) -> dict[str, object]:
        """The deterministic serialized content EXCLUDING the decision id."""
        return {
            "schema_version": self.schema_version,
            "status": self.status,
            "selection": self.selection.to_dict(),
            "registry_revision": self.registry_revision,
            "registry_generated_at": self.registry_generated_at,
            "target": self.target.to_dict() if self.target is not None else None,
            "target_alternatives": [t.to_dict() for t in self.target_alternatives],
            "unroutable_identities": [
                identity.to_dict() for identity in self.unroutable_identities
            ],
            "target_exclusions": [e.to_dict() for e in self.target_exclusions],
            "expired_promotions": list(self.expired_promotions),
            "pinned": self.pinned,
            "reason_codes": list(self.reason_codes),
        }

    def to_dict(self) -> dict[str, object]:
        decision_id = self.decision_id
        if decision_id is None:  # pragma: no cover - __post_init__ derives it
            raise RouteContractValidationError(
                "route_decision: decision_id was not derived"
            )
        out = self._content_dict()
        out["decision_id"] = decision_id
        return out


@dataclass(frozen=True)
class AdmissionDecision:
    """The admission-only outcome for one pinned target (D-042 binding).

    ``admit_pinned_target`` performs exactly the admission gates —
    authorization, limits, availability, compatibility — for the one named
    resource and never re-runs competitive ranking. ``approved`` carries
    the target's five-dimension facts at the PINNED exact model identity —
    the identity is verified against the identities the resource currently
    binds and is never substituted; a rejection carries the typed exclusion
    (the ``pin_target_not_found`` code when the reference names no
    registered resource, or ``pinned_model_not_bound`` when the pinned
    exact model identity is no longer bound). ``bound_decision_id`` echoes
    the prior recommendation's decision id for audit provenance; it is
    never a reservation and never trusted as a validity proof.
    """

    resource_id: str
    approved: bool
    reason_codes: tuple[str, ...]
    target: RouteTarget | None = None
    exclusion: TargetExclusion | None = None
    bound_decision_id: str | None = None
    mi_use: MIUse | None = None
    ollama_mi_applied: bool = False
    mi_request_scope_mismatch: bool = False

    def __post_init__(self) -> None:
        _ = _v_safe_id(self.resource_id, "admission_decision.resource_id")
        _ = _v_bool(self.approved, "admission_decision.approved")
        _ = _v_bool(self.ollama_mi_applied, "admission_decision.ollama_mi_applied")
        _ = _v_bool(self.mi_request_scope_mismatch, "admission_decision.mi_request_scope_mismatch")
        codes = _v_sorted_safe_ids(
            self.reason_codes,
            "admission_decision.reason_codes",
            allowed=ADMISSION_REASON_CODES | TARGET_EXCLUSION_REASON_CODES,
        )
        if not codes:
            raise RouteContractValidationError(
                "admission_decision: reason codes are required"
            )
        object.__setattr__(self, "reason_codes", codes)
        if self.approved:
            if self.target is None:
                raise RouteContractValidationError(
                    "admission_decision: an approval carries its target"
                )
            if self.exclusion is not None:
                raise RouteContractValidationError(
                    "admission_decision: an approval carries no exclusion"
                )
            if "admission_approved" not in codes:
                raise RouteContractValidationError(
                    "admission_decision: an approval requires the "
                    + "'admission_approved' reason code"
                )
        else:
            if self.target is not None:
                raise RouteContractValidationError(
                    "admission_decision: a rejection carries no target"
                )
            if "admission_rejected" not in codes:
                raise RouteContractValidationError(
                    "admission_decision: a rejection requires the "
                    + "'admission_rejected' reason code"
                )
        if self.exclusion is not None:
            _ = _v_instance_of(
                self.exclusion, TargetExclusion, "admission_decision.exclusion"
            )
        if self.bound_decision_id is not None:
            _ = _v_safe_id(
                self.bound_decision_id, "admission_decision.bound_decision_id"
            )

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {
            "resource_id": self.resource_id,
            "approved": self.approved,
            "reason_codes": list(self.reason_codes),
        }
        if self.target is not None:
            out["target"] = self.target.to_dict()
        if self.exclusion is not None:
            out["exclusion"] = self.exclusion.to_dict()
        if self.bound_decision_id is not None:
            out["bound_decision_id"] = self.bound_decision_id
        return out


# ── The typed request bundle ─────────────────────────────────────────────────


@dataclass(frozen=True)
class RouteRequest:
    """Every observation and layer one route decision consumes.

    Pure and construction-validated: the caller supplies the catalog and
    profile artifacts (typed), the M01 registry snapshot, the capacity v3
    snapshots, the D-039 eligibility reports, the typed compatibility
    cells, both authorization layers, the configured routing profile, the
    request binding and one timezone-aware evaluation instant. Nothing is
    read from the filesystem, the environment, the network or a clock.

    Cross-input invariants enforced at construction: the evaluation instant
    must not precede the registry snapshot's ``generated_at`` (a decision
    before its own state snapshot is incoherent and fails closed), a
    ``profile_alias`` requires the configured routing profile, eligibility
    reports admit at most one per provider (D-039) and compatibility cells
    admit at most one per ``(channel, provider, model, variant, feature)``
    key (the caller supplies the current matrix, never an ambiguous
    history). Report and cell collections are stored in their canonical
    sorted order, so caller input order never affects the decision.
    """

    catalog: ModelCatalog
    profiles: TaskProfileCatalog
    registry_snapshot: RegistrySnapshot
    policy: SelectorPolicy
    evaluated_at: datetime
    capacity_snapshots: tuple[CapacitySnapshot, ...] = ()
    replenishment_states: tuple[ReplenishmentState, ...] = ()
    eligibility_reports: tuple[ExecutionEligibility, ...] = ()
    compatibility_cells: tuple[CompatibilityCell, ...] = ()
    admin_constraints: AdministratorConstraints = field(
        default_factory=AdministratorConstraints
    )
    client_authorization: ClientAuthorization = field(
        default_factory=ClientAuthorization
    )
    routing_profile: ClientRoutingProfile | None = None
    request: RequestBinding = field(default_factory=RequestBinding)
    profile_policy_version: int | None = None
    require_catalog_effort: bool = False
    requested_reasoning_effort: str | None = None
    available_adapter_resource_ids: frozenset[str] | None = None
    #: D-062 (review round 2, finding 3): the LIVE worker-continuation
    #: capability of ``worker_bridged`` resources — the resource ids whose
    #: owning worker session has negotiated protocol version 3 right now.
    #: ``None`` means no live fact source is configured: tool-bearing
    #: requests then fail closed on every ``worker_bridged`` candidate
    #: (availability stage, ``worker_continuation_unavailable``). Ordinary
    #: non-tool requests are unaffected, and static matrix cells are not
    #: mutated — this is per-resource live capability, never a backend
    #: matrix change.
    continuation_capable_resource_ids: frozenset[str] | None = None
    #: Internal competitive candidate intersection; gate observations stay whole.
    #: No public recommendation or gateway request field is added.
    candidate_identities: tuple[ModelIdentity, ...] | None = None
    #: Explicit interpreted requirements narrow this same routing/admission
    #: pipeline. Omission preserves generic clients; this is not a wire field.
    task_requirement: TaskRequirement | None = None
    #: Internal Router-owned control reception; never client/config/worker proof.
    execution_assurances: tuple[ExecutionAssurance, ...] = ()
    #: Explicit Router-owned immutable MI input; never client or worker proof.
    mi_admission: MIAdmission | None = None
    mi_blocked: frozenset[ModelIdentity] = frozenset()
    mi_channels: tuple[tuple[ModelIdentity, str | None], ...] = ()
    mi_resources: tuple[tuple[ModelIdentity, frozenset[str]], ...] = ()
    ollama_bindings: tuple[tuple[str, tuple[str, ...]], ...] = ()
    ollama_request_options_supported: bool = True
    mi_request_scope_mismatch_resource_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        _ = _v_instance_of(self.catalog, ModelCatalog, "route_request.catalog")
        if self.mi_admission is not None:
            from .mi_consumer import MIAdmission

            _ = _v_instance_of(self.mi_admission, MIAdmission, "route_request.mi_admission")
        if type(self.mi_blocked) is not frozenset:
            raise RouteContractValidationError("route_request.mi_blocked: expected frozenset")
        if type(self.mi_request_scope_mismatch_resource_ids) is not frozenset:
            raise RouteContractValidationError("route_request.mi_request_scope_mismatch_resource_ids: expected frozenset")
        for resource_id in self.mi_request_scope_mismatch_resource_ids:
            _ = _v_safe_id(resource_id, "route_request.mi_request_scope_mismatch_resource_ids.resource_id")
        for identity in self.mi_blocked:
            _ = _v_instance_of(identity, ModelIdentity, "route_request.mi_blocked.identity")
        if type(self.mi_channels) is not tuple:
            raise RouteContractValidationError("route_request.mi_channels: expected tuple")
        for association in self.mi_channels:
            if type(association) is not tuple or len(association) != 2:
                raise RouteContractValidationError("route_request.mi_channels: expected identity/channel pair")
            _ = _v_instance_of(association[0], ModelIdentity, "route_request.mi_channels.identity")
            if association[1] is not None:
                _ = _v_safe_id(association[1], "route_request.mi_channels.channel")
        _ = _v_bool(self.require_catalog_effort, "route_request.require_catalog_effort")
        if self.requested_reasoning_effort is not None:
            _ = _v_safe_id(self.requested_reasoning_effort, "route_request.requested_reasoning_effort")
        _ = _v_bool(self.ollama_request_options_supported, "route_request.ollama_request_options_supported")
        for assurance in self.execution_assurances:
            _ = _v_instance_of(assurance, ExecutionAssurance, "route_request.execution_assurances")
        if self.task_requirement is not None:
            _ = _v_instance_of(self.task_requirement, TaskRequirement, "route_request.task_requirement")
        if self.candidate_identities is not None:
            identities = _v_tuple_of(
                self.candidate_identities, ModelIdentity, "route_request.candidate_identities"
            )
            keys = {_identity_key(identity) for identity in identities}
            if len(keys) != len(identities) or not keys.issubset(
                {_identity_key(entry.identity) for entry in self.catalog.entries}
            ):
                raise RouteContractValidationError(
                    "route_request.candidate_identities: expected unique calibrated identities"
                )
        _ = _v_instance_of(self.profiles, TaskProfileCatalog, "route_request.profiles")
        _ = _v_instance_of(
            self.registry_snapshot, RegistrySnapshot, "route_request.registry_snapshot"
        )
        _ = _v_instance_of(self.policy, SelectorPolicy, "route_request.policy")
        _ = _v_aware_datetime(self.evaluated_at, "route_request.evaluated_at")
        _ = _v_tuple_of(
            self.capacity_snapshots,
            CapacitySnapshot,
            "route_request.capacity_snapshots",
        )
        _ = _v_tuple_of(
            self.replenishment_states,
            ReplenishmentState,
            "route_request.replenishment_states",
        )
        if self.catalog.catalog_version is None and self.replenishment_states:
            raise RouteContractValidationError(
                "runtime routing cannot associate provider-only replenishment observations with an exact resource"
            )
        reports = _v_tuple_of(
            self.eligibility_reports,
            ExecutionEligibility,
            "route_request.eligibility_reports",
        )
        seen_providers: set[str] = set()
        for report in reports:
            if report.provider in seen_providers:
                raise RouteContractValidationError(
                    "route_request.eligibility_reports: duplicate eligibility "
                    + f"report for provider {report.provider!r}; at most one "
                    + "report per provider is permitted"
                )
            seen_providers.add(report.provider)
        object.__setattr__(
            self,
            "eligibility_reports",
            tuple(sorted(reports, key=lambda report: report.provider)),
        )
        cells = _v_tuple_of(
            self.compatibility_cells,
            CompatibilityCell,
            "route_request.compatibility_cells",
        )
        seen_cells: set[tuple[str, str, str, str | None, str]] = set()
        for cell in cells:
            key = (cell.channel, cell.provider, cell.model, cell.variant, cell.feature)
            if key in seen_cells:
                raise RouteContractValidationError(
                    "route_request.compatibility_cells: duplicate cell for "
                    + f"{key}; at most one current cell per key is permitted"
                )
            seen_cells.add(key)
        object.__setattr__(
            self,
            "compatibility_cells",
            tuple(
                sorted(
                    cells,
                    key=lambda cell: (
                        cell.channel,
                        cell.provider,
                        cell.model,
                        cell.variant or "",
                        cell.feature,
                    ),
                )
            ),
        )
        _ = _v_instance_of(
            self.admin_constraints,
            AdministratorConstraints,
            "route_request.admin_constraints",
        )
        _ = _v_instance_of(
            self.client_authorization,
            ClientAuthorization,
            "route_request.client_authorization",
        )
        if self.routing_profile is not None:
            _ = _v_instance_of(
                self.routing_profile,
                ClientRoutingProfile,
                "route_request.routing_profile",
            )
        _ = _v_instance_of(self.request, RequestBinding, "route_request.request")
        if self.request.profile_alias is not None and self.routing_profile is None:
            raise RouteContractValidationError(
                "route_request: a profile_alias requires the configured "
                + "routing profile that resolves it"
            )
        if self.profile_policy_version is not None:
            _ = _v_int(
                self.profile_policy_version,
                "route_request.profile_policy_version",
                lo=1,
            )
        generated_at = _parse_canonical_ts(
            self.registry_snapshot.generated_at,
            "route_request.registry_snapshot.generated_at",
        )
        if self.evaluated_at < generated_at:
            raise RouteContractValidationError(
                "route_request: evaluated_at "
                + f"{canonical_instant(self.evaluated_at)} precedes the "
                + "registry snapshot's generated_at "
                + f"{self.registry_snapshot.generated_at!r}; a decision is "
                + "never evaluated before its own state snapshot"
            )
        if self.task_requirement is not None:
            # Structural context is an independent demand, not an explicit
            # attempt to weaken the supplied/profile requirement floor.
            context_floor = max(
                self.request.minimum_input_context_tokens or 0,
                self.task_requirement.hard_constraints.minimum_input_context_tokens or 0,
            )
            if self.routing_profile is not None:
                context_floor = max(context_floor, self.profiles.resolve(
                    self.routing_profile.profile_id
                ).hard_constraints.minimum_input_context_tokens or 0)
            if context_floor:
                context_binding = self.request.to_dict()
                context_binding["minimum_input_context_tokens"] = context_floor
                object.__setattr__(self, "request", RequestBinding.from_dict(context_binding))
            resolved, _profile = _resolve_requirement(self)
            hard = resolved.hard_constraints
            if hard.requires_vision:
                raise RouteContractValidationError(
                    "task_requirement.requires_vision: no evidenced channel contract"
                )
            binding = self.request.to_dict()
            binding["requires_tool_calls"] = self.request.requires_tool_calls or hard.requires_tool_use
            binding["requires_reasoning_controls"] = self.request.requires_reasoning_controls or hard.requires_reasoning_mode
            context = max(self.request.minimum_input_context_tokens or 0, hard.minimum_input_context_tokens or 0)
            if context:
                binding["minimum_input_context_tokens"] = context
            if hard.minimum_output_tokens is not None:
                if self.request.maximum_output_tokens is not None and self.request.maximum_output_tokens < hard.minimum_output_tokens:
                    raise RouteContractValidationError(
                        "task_requirement.minimum_output_tokens contradicts the requested output ceiling"
                    )
            object.__setattr__(self, "request", RequestBinding.from_dict(binding))


# ── Requirement resolution (precedence layers 3 and 4) ───────────────────────


def _resolve_requirement(
    request: RouteRequest,
) -> tuple[TaskRequirement, str | None]:
    """Resolve the merged task requirement and the profile provenance.

    The configured routing profile resolves through the existing
    ``TaskProfileCatalog.resolve`` (an unknown profile raises the
    resolver's existing typed error — never a fallback) and supplies the
    monotone base. The request's structural constraints merge through
    ``tighten_requirement`` — the request may tighten but never loosen the
    profile. Unprofiled requests resolve to the minimal honest requirement
    (``L0``, no fabricated minima) plus their structural constraints.
    """
    profile = request.routing_profile
    if profile is not None:
        base = request.profiles.resolve(profile.profile_id)
        profile_id: str | None = profile.profile_id
    else:
        base = TaskRequirement(
            task_level="L0",
            capability_minima=CapabilityMinima(),
            hard_constraints=HardConstraints(),
        )
        profile_id = None
    if request.task_requirement is not None:
        base = (
            tighten_requirement(base, request.task_requirement)
            if profile is not None else request.task_requirement
        )
    structural = TaskRequirement(
        task_level=base.task_level,
        capability_minima=CapabilityMinima(),
        hard_constraints=HardConstraints(
            requires_tool_use=request.request.requires_tool_calls,
            requires_reasoning_mode=request.request.requires_reasoning_controls,
            minimum_input_context_tokens=request.request.minimum_input_context_tokens,
            minimum_output_tokens=request.request.maximum_output_tokens,
        ),
    )
    return tighten_requirement(base, structural), profile_id


# ── Route decision assembly ──────────────────────────────────────────────────


def _route_target(
    gate: _ResourceGate,
    identity: ModelIdentity,
    routing_profile: str | None,
    shares_with_selected: bool,
    evidenced_reasoning_effort: str | None = None,
) -> RouteTarget:
    resource = gate.entry.identity
    return RouteTarget(
        resource=resource,
        model=identity,
        quota_pools=resource.quota_pool_ids,
        routing_profile=routing_profile,
        promotion_sources=gate.promotion_sources,
        shares_quota_pool_with_selected=shares_with_selected,
        context_evidence_ref=gate.entry.capabilities.context_evidence_ref,
        context_evidence_valid_until=gate.entry.capabilities.context_evidence_valid_until,
        context_evidence_verified_at=gate.entry.capabilities.context_evidence_verified_at,
        context_evidence_runtime_version=gate.entry.capabilities.context_evidence_runtime_version,
        context_limit_tokens=(gate.entry.capabilities.context_limit_tokens
                              if gate.entry.capabilities.context_evidence_ref is not None else None),
        evidenced_reasoning_effort=evidenced_reasoning_effort,
    )


def _target_exclusion(gate: _ResourceGate) -> TargetExclusion:
    entry = gate.entry
    identity = entry.identity
    return TargetExclusion(
        resource_id=identity.resource_id,
        stage=cast(str, gate.stage),
        reason_codes=gate.reason_codes,
        channel=identity.channel,
        provider=identity.provider,
        model=identity.model,
        health_status=gate.health_status,
        freshness=entry.freshness,
        compatibility_feature=gate.compatibility_feature,
        compatibility_value=gate.compatibility_value,
        execution_eligibility=gate.eligibility,
    )


def _order_key(gate: _ResourceGate) -> tuple[int, str]:
    """Target ordering within one model identity: promotion preference first.

    A target preferred by an active promotion ranks ahead of one that is
    not (a routing preference only — never an eligibility bypass); the
    stable registry identifier is the deterministic tie-break. No other
    preference exists at the target level and no hidden penalty is added.
    """
    preference = 0 if gate.promotion_sources else 1
    return (preference, gate.entry.identity.resource_id)


def _narrowed_catalog(
    request: RouteRequest, routable_keys: set[tuple[str, str, str]],
    gates: Sequence[_ResourceGate],
) -> ModelCatalog:
    """The narrowed catalog view: the same versioned artifact, fewer entries.

    The catalog versions are preserved so the embedded selection's
    provenance stays exact; identities removed by target narrowing are
    reported as ``unroutable_identities`` on the route decision. An empty
    view is valid and yields the selector's explicit no-solution result.
    """
    if request.candidate_identities is not None:
        routable_keys = routable_keys & {
            _identity_key(identity) for identity in request.candidate_identities
        }
    entries: list[ModelCatalogEntry] = []
    for entry in request.catalog.entries:
        key = _identity_key(entry.identity)
        if key not in routable_keys:
            continue
        if request.catalog.catalog_version is None:
            matching_gates = [
                gate for gate in gates
                if gate.qualified and any(_identity_key(item) == key for item in gate.bound_identities)
                and (request.request.pinned_target is None
                     or gate.entry.identity.resource_id == request.request.pinned_target.resource_id)
            ]
            capabilities = [gate.entry.capabilities for gate in matching_gates]
            inputs = [cap.context_limit_tokens for cap in capabilities]
            outputs = [cap.output_limit_tokens for cap in capabilities]
            tools = [cap.tool_calls for cap in capabilities]
            input_bound = min(cast(list[int], inputs)) if inputs and all(v is not None for v in inputs) else None
            output_bound = min(cast(list[int], outputs)) if outputs and all(v is not None for v in outputs) else None
            hard = entry.hard_properties
            tool_support = (
                False if hard.supports_tool_use is False or any(value is False for value in tools)
                else True if request.request.requires_tool_calls and matching_gates
                else True if tools and all(value is True for value in tools)
                else hard.supports_tool_use
            )
            if hard.input_context_tokens is not None and input_bound is not None:
                input_bound = min(hard.input_context_tokens, input_bound)
            if hard.output_tokens is not None and output_bound is not None:
                output_bound = min(hard.output_tokens, output_bound)
            entry = replace(entry, hard_properties=replace(
                hard,
                supports_tool_use=tool_support,
                input_context_tokens=input_bound if input_bound is not None else hard.input_context_tokens,
                output_tokens=output_bound if output_bound is not None else hard.output_tokens,
            ))
            if (len(matching_gates) == 1 and entry.reasoning_effort is not None
                    and (entry.capacity_binding_resources is None
                         or matching_gates[0].entry.identity.resource_id not in entry.capacity_binding_resources)):
                # Discovery on one source is not an effort attestation for a
                # separately configured execution resource.
                entry = replace(entry, reasoning_effort=None, hard_properties=replace(
                    entry.hard_properties, supports_reasoning_mode=None,
                ))
            if len(matching_gates) == 1:
                entry = replace(entry, capacity_bindings=dict(entry.resource_capacity_bindings).get(
                    matching_gates[0].entry.identity.resource_id
                ))
            elif entry.capacity_bindings is not None and (
                entry.capacity_binding_resources is None or any(
                    gate.entry.identity.resource_id not in entry.capacity_binding_resources
                    for gate in matching_gates
                )
            ):
                entry = replace(entry, capacity_bindings=None)
        entries.append(entry)
    return ModelCatalog(
        catalog_version=request.catalog.catalog_version,
        updated_on=request.catalog.updated_on,
        entries=tuple(sorted(entries, key=lambda entry: _identity_key(entry.identity))),
    )


def _run_selection(
    request: RouteRequest,
    catalog: ModelCatalog,
    requirement: TaskRequirement,
    profile_id: str | None,
    *, resource_snapshots: tuple[CapacitySnapshot, ...] | None = None,
) -> SelectionDecision:
    """Run the UNMODIFIED balanced selector over the narrowed catalog view."""
    return select_model(
        catalog=catalog,
        requirement=requirement,
        policy=request.policy,
        snapshots=request.capacity_snapshots if resource_snapshots is None else resource_snapshots,
        evaluated_at=request.evaluated_at,
        replenishment_states=request.replenishment_states,
        eligibility_reports=request.eligibility_reports if resource_snapshots is None else (),
        profile_id=profile_id,
        profile_policy_version=(
            request.profile_policy_version
            if request.routing_profile is not None
            else None
        ),
        policy_blocked_identities=request.mi_blocked,
    )


def _resource_snapshots(gate: _ResourceGate, catalog_entry: ModelCatalogEntry) -> tuple[CapacitySnapshot, ...]:
    """Project only the selected resource's own explicitly bound telemetry."""
    observation = gate.entry.observation
    if observation is None or catalog_entry.capacity_bindings is None:
        return ()
    scopes = {item.scope_id for item in catalog_entry.capacity_bindings}
    windows = tuple(fact.window for fact in observation.quota_facts
                    if fact.observation_class == "provider_telemetry" and fact.window.scope_id in scopes)
    return (CapacitySnapshot(
        schema_version=3, provider=gate.entry.identity.provider, source="resource-observation",
        retrieved_at=observation.observed_at, status=observation.health.status,
        windows=windows, diagnostics=observation.health.diagnostics,
    ),)


def _expired_promotion_sources(
    gates: list[_ResourceGate], evaluated_at: datetime
) -> tuple[str, ...]:
    """The sorted unique expired promotion sources across all resources."""
    sources: set[str] = set()
    for gate in gates:
        _, expired = _promotion_preference(gate.entry, evaluated_at)
        sources.update(expired)
    return tuple(sorted(sources))


def _no_solution_decision(
    request: RouteRequest,
    selection: SelectionDecision,
    target_exclusions: tuple[TargetExclusion, ...],
    unroutable_keys: tuple[tuple[str, str, str], ...],
    expired_promotions: tuple[str, ...],
    reason_codes: tuple[str, ...],
    pinned: bool,
) -> RouteDecision:
    """Assemble the explicit no-solution route decision.

    A no-solution result is a legitimate, fully explained outcome: the
    embedded selection carries the model-level exclusions and closest
    candidates, the target exclusions carry every failed resource gate,
    and the route reason codes carry the pin state. Requirements are never
    relaxed and no candidate is silently substituted.
    """
    return RouteDecision(
        schema_version=2 if request.catalog.catalog_version is None else 1,
        status=ROUTE_STATUS_NO_SOLUTION,
        selection=selection,
        registry_revision=request.registry_snapshot.revision,
        registry_generated_at=request.registry_snapshot.generated_at,
        unroutable_identities=tuple(
            ModelIdentity(provider=key[0], model=key[1], variant=key[2])
            for key in unroutable_keys
        ),
        target_exclusions=target_exclusions,
        expired_promotions=expired_promotions,
        pinned=pinned,
        reason_codes=reason_codes,
    )


def executable_quality_requirement(request: RouteRequest) -> TaskRequirement:
    """Retain genuine quality floors, not the demand derived from a generation cap."""
    quality = replace(request, request=replace(request.request, maximum_output_tokens=None))
    return _resolve_requirement(quality)[0]


def public_route_document(decision: RouteDecision, request: RouteRequest) -> dict[str, object]:
    """Project through effective authorization independently of first failing gate."""
    effective = _effective_authorization(request.admin_constraints, request.client_authorization, request.routing_profile)
    visible = tuple(entry for entry in request.registry_snapshot.entries if not _authorization_failure_codes(
        entry, effective, execution_assurances=request.execution_assurances, assessed_at=request.evaluated_at))
    visible_ids = {entry.identity.resource_id for entry in visible}
    visible_identities = tuple(
        identity
        for entry in visible
        for identity in _bind_identities(entry, request.catalog)
    )
    visible_keys = {_identity_key(identity) for identity in visible_identities}
    document = decision.to_dict()
    document["unroutable_identities"] = [
        identity.to_dict() for identity in decision.unroutable_identities
        if _identity_key(identity) in visible_keys
    ]
    selection = decision.selection.to_dict()
    selection["preference_order"] = [
        identity.to_dict() for identity in decision.selection.preference_order
        if _identity_key(identity) in visible_keys
    ]
    for field, rules, expired_rule_ids in (
        ("expired_happy_hour_rules", request.policy.resource_policy.happy_hours, decision.selection.expired_happy_hour_rules),
        ("expired_blackout_rules", request.policy.resource_policy.blackouts, decision.selection.expired_blackout_rules),
    ):
        if field in selection:
            visible_rule_ids = {
                rule.rule_id for rule in rules
                if any(rule.target.matches(identity) for identity in visible_identities)
            }
            selection[field] = [rule_id for rule_id in expired_rule_ids if rule_id in visible_rule_ids]
    document["selection"] = selection
    document["target_exclusions"] = [
        exclusion.to_dict() if exclusion.resource_id in visible_ids else
        {"resource_id": "restricted", "stage": exclusion.stage, "reason_codes": list(exclusion.reason_codes)}
        for exclusion in decision.target_exclusions
    ]
    expired: set[str] = set()
    for entry in visible:
        expired.update(_promotion_preference(entry, request.evaluated_at)[1])
    document["expired_promotions"] = sorted(expired)
    return document


def _mi_resource_blocks(request: RouteRequest, identity: ResourceIdentity) -> frozenset[ModelIdentity]:
    return request.mi_blocked | frozenset(
        candidate for candidate, channel in request.mi_channels if channel != identity.channel
    ) | frozenset(
        candidate for candidate, resource_ids in request.mi_resources if identity.resource_id not in resource_ids
    )


def _mi_inputs(
    request: RouteRequest, pin: PinnedTarget | None = None, *, discovery_entry: ResourceRegistryEntry | None = None,
) -> tuple[RouteRequest, ModelCatalog, dict[str, object]]:
    """Freeze the original authoritative inputs before the existing pure gates."""
    mi = request.mi_admission
    assert mi is not None
    cut, bindings = mi.captured
    # Admission narrows across candidates. A discovery row must not inherit
    # either its attestation or its bootstrap limits from another resource.
    entries = request.registry_snapshot.entries if discovery_entry is None else (discovery_entry,)
    execution_bindings = dict(request.ollama_bindings)
    resource_constraints = list(request.mi_resources)
    comparisons: list[dict[str, object]] = []
    shape_mismatch_candidates: dict[ModelIdentity, set[str]] = {}
    requirement, _profile_id = _resolve_requirement(request)
    plain_chat = request.ollama_request_options_supported and not (
        requirement.hard_constraints.requires_reasoning_mode or requirement.hard_constraints.requires_tool_use
        or request.request.requires_structured_output
    )
    for binding in bindings:
        if cut is None or not binding.needs_ollama_context:
            continue
        matched: set[str] = set()
        for entry in entries:
            if binding.identity not in _bind_identities(entry, request.catalog):
                continue
            resource_id = entry.identity.resource_id
            reference = binding.ollama_comparison_reference(
                entry, request.evaluated_at, execution_bindings.get(resource_id), request.request.maximum_output_tokens,
                request.request.requires_streaming,
            ) if plain_chat else None
            comparisons.append({"identity": binding.identity.to_dict(), "resource_id": resource_id,
                                "observed_reference": reference})
            if reference is not None and reference == entry.capabilities.context_evidence_ref:
                matched.add(resource_id)
            elif (plain_chat
                  and binding.ollama_request_shape_mismatch(
                      entry, request.evaluated_at, execution_bindings.get(resource_id),
                      request.request.maximum_output_tokens, request.request.requires_streaming,
                  )
                  and binding.identity not in request.mi_blocked
                  and all(channel == entry.identity.channel for identity, channel in request.mi_channels
                          if identity == binding.identity)
                  and all(resource_id in ids for identity, ids in request.mi_resources
                          if identity == binding.identity)):
                shape_mismatch_candidates.setdefault(binding.identity, set()).add(resource_id)
        resource_constraints.append((binding.identity, frozenset(matched)))
    resources = tuple(resource_constraints)
    request = replace(request, mi_resources=resources)
    local_catalog = request.catalog
    if local_catalog.catalog_version is None:
        effective = _effective_authorization(
            request.admin_constraints, request.client_authorization, request.routing_profile
        )
        gates = tuple(
            _evaluate_resource(
                entry, request.catalog, effective, request.request,
                request.compatibility_cells, requirement,
                () if request.catalog.catalog_version is None else request.eligibility_reports,
                request.evaluated_at, request.continuation_capable_resource_ids,
                execution_assurances=request.execution_assurances,
                available_adapter_resource_ids=request.available_adapter_resource_ids,
                mi_blocked=_mi_resource_blocks(request, entry.identity),
                mi_effort_required=frozenset(identity for identity, _channel in request.mi_channels),
            )
            for entry in entries
        )
        local_catalog = _narrowed_catalog(
            request, {_identity_key(entry.identity) for entry in request.catalog.entries}, gates
        )
    scope_mismatch_resources: set[str] = set()
    if shape_mismatch_candidates and discovery_entry is None:
        # Validate publication freshness and claim usability under its attested
        # request scope for error classification only. Never route on this probe.
        probe_entries: list[ModelCatalogEntry] = []
        registry_entries = {entry.identity.resource_id: entry for entry in request.registry_snapshot.entries}
        for catalog_entry in request.catalog.entries:
            resource_ids = shape_mismatch_candidates.get(catalog_entry.identity)
            if not resource_ids:
                probe_entries.append(catalog_entry)
                continue
            ceilings = [registry_entries[resource_id].capabilities.context_limit_tokens
                        for resource_id in resource_ids
                        if resource_id in registry_entries
                        and registry_entries[resource_id].capabilities.context_limit_tokens is not None]
            if not ceilings:
                probe_entries.append(catalog_entry)
                continue
            known = [catalog_entry.hard_properties.input_context_tokens, *ceilings]
            context_limit = min(value for value in known if value is not None)
            probe_entries.append(replace(
                catalog_entry,
                hard_properties=replace(catalog_entry.hard_properties, input_context_tokens=context_limit),
            ))
        probe_catalog = replace(request.catalog, entries=tuple(probe_entries))
        _, shape_blocked = mi.prepare(
            probe_catalog, request.evaluated_at,
            ollama_context=frozenset(shape_mismatch_candidates),
        )
        for identity, resource_ids in shape_mismatch_candidates.items():
            if identity not in shape_blocked:
                scope_mismatch_resources.update(resource_ids)
    declared_absent = {entry.identity for entry in request.catalog.entries if entry.reasoning_effort is None}
    catalog, blocked = mi.prepare(local_catalog, request.evaluated_at, ollama_context=frozenset(
        identity for identity, resource_ids in resources if resource_ids and identity in declared_absent
    ))
    admitted_channels = (
        tuple((binding.identity, binding.subject.channel) for binding in mi.captured[1])
        if cut is not None else ()
    )
    prepared = replace(request, catalog=catalog, mi_admission=None, mi_blocked=request.mi_blocked | blocked,
        mi_request_scope_mismatch_resource_ids=frozenset(scope_mismatch_resources),
        mi_channels=(*request.mi_channels, *admitted_channels))
    if discovery_entry is not None:
        return prepared, local_catalog, {}
    context: dict[str, object] = {
        "mode": "runtime-inventory-admission/2" if request.catalog.catalog_version is None else "d082-admission/1",
        "operation": "admit" if pin is not None else "route",
        "admission_reference": asdict(mi.expected),
        "evaluated_at": request.evaluated_at.isoformat(),
        **({"selection_input": request.catalog.to_dict()} if request.catalog.catalog_version is None
           else {"bootstrap_catalog": request.catalog.to_dict()}),
        "evaluated_catalog": catalog.to_dict(),
        "profiles": request.profiles.to_dict(), "profile_policy_version": request.profile_policy_version,
        "registry": request.registry_snapshot.to_dict(), "policy": request.policy.to_dict(),
        "capacity": [item.to_dict() for item in request.capacity_snapshots],
        "replenishment": [item.to_dict() for item in request.replenishment_states],
        "eligibility": [item.to_dict() for item in request.eligibility_reports],
        "compatibility": [item.to_dict() for item in request.compatibility_cells],
        "administrator": request.admin_constraints.to_dict(), "client": request.client_authorization.to_dict(),
        "routing_profile": request.routing_profile.to_dict() if request.routing_profile is not None else None,
        "request": request.request.to_dict(), "pin": pin.to_dict() if pin is not None else None,
        "task_requirement": request.task_requirement.to_dict() if request.task_requirement is not None else None,
        "require_catalog_effort": request.require_catalog_effort,
        "available_adapters": sorted(request.available_adapter_resource_ids) if request.available_adapter_resource_ids is not None else None,
        "continuations": sorted(request.continuation_capable_resource_ids) if request.continuation_capable_resource_ids is not None else None,
        "candidate_identities": [item.to_dict() for item in request.candidate_identities] if request.candidate_identities is not None else None,
        "assurances": [asdict(item) for item in request.execution_assurances],
        "bindings": [asdict(binding) for binding in mi.captured[1]],
        "blocked": [item.to_dict() for item in sorted(request.mi_blocked | blocked, key=_identity_key)],
        "channel_constraints": [{"identity": identity.to_dict(), "channel": channel} for identity, channel in request.mi_channels],
        **({"ollama_output_limit": request.request.maximum_output_tokens,
            "ollama_stream": request.request.requires_streaming,
            "ollama_request_options_supported": request.ollama_request_options_supported,
            "ollama_binding_comparisons": comparisons,
            "ollama_resource_constraints": [
            {"identity": identity.to_dict(), "resource_ids": sorted(resource_ids)}
            for identity, resource_ids in resources
        ],
            "ollama_request_scope_mismatch_resource_ids": sorted(scope_mismatch_resources),
        } if resources else {}),
    }
    return prepared, local_catalog, context


def _ollama_mi_applied(request: RouteRequest, target: RouteTarget | None) -> bool:
    return target is not None and target.model not in request.mi_blocked and any(
        identity == target.model and target.resource.resource_id in resources
        for identity, resources in request.mi_resources
    )


def route_request(request: RouteRequest) -> RouteDecision:
    """The authoritative deterministic route decision for executable targets.

    Pipeline: resolve the merged requirement (profile base, request
    tightening) -> evaluate every registered resource through the frozen
    gate pipeline -> narrow the catalog view to identities with at least
    one qualified resource (pins narrow further, honored or explicitly
    failed) -> run the UNMODIFIED balanced selector over the narrowed view
    -> bind the selected identity to its qualified resources. Deterministic
    over the request's inputs and evaluation instant: identical inputs
    produce identical decisions and identical ``decision_id`` values.
    """
    if request.mi_admission is not None:
        from .mi_consumer import bind_use, canonical

        effective_request, baseline, context = _mi_inputs(request)
        decision = _route_request(effective_request, mi_baseline=baseline, before_mi_request=request)
        ollama_mi_applied = _ollama_mi_applied(effective_request, decision.target)
        context["route_mi_participated"] = decision.mi_participated
        return replace(decision, ollama_mi_applied=ollama_mi_applied,
                       mi_use=bind_use(decision.to_dict(), request.mi_admission.captured, at=request.evaluated_at, context=canonical(context)))
    return _route_request(request)


def _route_request(request: RouteRequest, *, mi_baseline: ModelCatalog | None = None,
                   before_mi_request: RouteRequest | None = None) -> RouteDecision:
    requirement, profile_id = _resolve_requirement(request)
    before_mi = {entry.identity: entry.hard_properties for entry in mi_baseline.entries} if mi_baseline is not None else {}
    mi_participated = False
    pin = request.request.pinned_target
    pin_model = request.request.explicit_model
    pin_variant = request.request.explicit_variant
    hard = requirement.hard_constraints
    has_required_identity = any(value is not None for value in (hard.required_provider, hard.required_model, hard.required_variant))

    mi_exclusions: set[tuple[str, ModelIdentity]] = set()
    mi_blocked: set[ModelIdentity] = set()
    mi_blocked_resources: set[tuple[str, ModelIdentity]] = set()
    mi_participation_bindings: set[tuple[str, ModelIdentity]] = set()
    identity_refusals: set[tuple[str, ModelIdentity, str, str]] = set()

    def matches_required_identity(identity: ModelIdentity) -> bool:
        return ((hard.required_provider is None or identity.provider == hard.required_provider)
                and (hard.required_model is None or (identity.provider, identity.model)
                     == (hard.required_model.provider, hard.required_model.model))
                and (hard.required_variant is None or identity.variant == hard.required_variant))

    def route_identity_matches(identity: ModelIdentity) -> bool:
        return ((pin is None or identity == pin.model)
                and (pin_model is None or (identity.provider, identity.model) == (pin_model.provider, pin_model.model))
                and (pin_variant is None or identity.variant == pin_variant)
                and matches_required_identity(identity)
                and (request.candidate_identities is None or identity in request.candidate_identities))

    def relevant(resource: ResourceIdentity, identity: ModelIdentity) -> bool:
        return (pin is None or pin.resource_id == resource.resource_id) and route_identity_matches(identity)

    def observe_mi_check(resource: ResourceIdentity, identities: tuple[ModelIdentity, ...], blocked: bool) -> None:
        nonlocal mi_participated
        if before_mi_request is None:
            return
        previous = _mi_resource_blocks(before_mi_request, resource)
        matching = tuple(identity for identity in identities if identity not in previous and relevant(resource, identity))
        mi_exclusions.update((resource.resource_id, identity) for identity in matching)
        mi_participation_bindings.update((resource.resource_id, identity) for identity in matching)
        # Called only after this resource passed the originating client's authorization gate.
        if blocked:
            mi_blocked.update(matching)
            mi_blocked_resources.update((resource.resource_id, identity) for identity in matching)
        mi_participated = bool(mi_exclusions)

    def observe_identity_refusal(resource: ResourceIdentity, identity: ModelIdentity, reason: str, feature: str | None) -> None:
        if ((pin is not None or pin_model is not None or has_required_identity)
                and relevant(resource, identity)):
            if feature == "reasoning_controls" and reason == "compatibility_unknown":
                identity_refusals.add((resource.resource_id, identity, "binding", "reasoning_effort_unverified"))
            else:
                identity_refusals.add((resource.resource_id, identity, "compatibility", reason))

    def checked_mi_limit(entry: ModelCatalogEntry, evaluation: CandidateEvaluation,
                         resource: ResourceRegistryEntry | None = None) -> bool:
        before = before_mi.get(entry.identity)
        if (before is None or not matches_required_identity(entry.identity)
                or evaluation.exclusion_stage in ("execution", "policy_blackout")):
            return False
        if resource is not None:
            source_ids = ((resource.identity.resource_id,)
                          if relevant(resource.identity, entry.identity) else ())
        else:
            mapped_ids = {resource_id for identity, resources in request.mi_resources
                          if identity == entry.identity for resource_id in resources}
            source_ids = tuple(gate.entry.identity.resource_id for gate in gates
                               if gate.entry.identity.resource_id in mapped_ids
                               and relevant(gate.entry.identity, entry.identity))
        if not source_ids:
            return False
        local = resource.capabilities if resource is not None else None
        for demand, effective, original, ceiling in (
            (requirement.hard_constraints.minimum_input_context_tokens, entry.hard_properties.input_context_tokens,
             before.input_context_tokens, local.context_limit_tokens if local is not None else None),
            (requirement.hard_constraints.minimum_output_tokens, entry.hard_properties.output_tokens,
             before.output_tokens, local.output_limit_tokens if local is not None else None),
        ):
            if (demand is not None and effective is not None and original is not None
                    and effective < original and (ceiling is None or effective < ceiling)):
                mi_participation_bindings.update((resource_id, entry.identity) for resource_id in source_ids)
                return True
        return False

    effective = _effective_authorization(
        request.admin_constraints,
        request.client_authorization,
        request.routing_profile,
    )
    gates = sorted(
        (
            _evaluate_resource(
                entry,
                request.catalog,
                effective,
                request.request,
                request.compatibility_cells,
                requirement,
                () if request.catalog.catalog_version is None else request.eligibility_reports,
                request.evaluated_at,
                request.continuation_capable_resource_ids,
                configured_reasoning_required=request.candidate_identities is not None and any(
                    candidate.identity in request.candidate_identities
                    and candidate.identity.provider == entry.identity.provider
                    and candidate.identity.model == entry.identity.model
                    and (entry.identity.variant is None
                         or candidate.identity.variant == entry.identity.variant)
                    and (entry.identity.variant is not None or (
                        entry.identity.channel == "worker_bridged"
                        and (cell := _lookup_cell(
                            request.compatibility_cells, entry.identity, "reasoning_controls"
                        )) is not None
                        and cell.value in ("PASS", "PARTIAL")
                    ))
                    and candidate.reasoning_effort is not None
                    and (request.catalog.catalog_version is not None or (candidate.capacity_binding_resources is not None
                         and entry.identity.resource_id in candidate.capacity_binding_resources))
                    for candidate in request.catalog.entries
                ),
                execution_assurances=request.execution_assurances,
                require_catalog_effort=request.require_catalog_effort,
                available_adapter_resource_ids=request.available_adapter_resource_ids,
                mi_blocked=_mi_resource_blocks(request, entry.identity),
                mi_effort_required=frozenset(identity for identity, _channel in request.mi_channels),
                on_mi_check=observe_mi_check if before_mi_request is not None else None,
                on_identity_refusal=observe_identity_refusal,
                mi_baseline=mi_baseline,
            )
            for entry in request.registry_snapshot.entries
        ),
        key=lambda gate: gate.entry.identity.resource_id,
    )

    qualified_by_identity: dict[tuple[str, str, str], list[_ResourceGate]] = {}
    for gate in gates:
        if not gate.qualified:
            continue
        for identity in gate.bound_identities:
            qualified_by_identity.setdefault(_identity_key(identity), []).append(gate)

    has_pin = pin is not None or pin_model is not None or pin_variant is not None

    codes_extra: set[str] = set()
    routable_keys: set[tuple[str, str, str]] = set(qualified_by_identity)
    pinned_gate: _ResourceGate | None = None
    if pin is not None:
        pinned_gate = next(
            (
                gate
                for gate in gates
                if gate.entry.identity.resource_id == pin.resource_id
            ),
            None,
        )
        if pinned_gate is None:
            codes_extra.update({"pinned_request_failed", "pin_target_not_found"})
            routable_keys = set()
        elif not pinned_gate.qualified:
            codes_extra.add("pinned_request_failed")
            routable_keys = set()
        else:
            routable_keys = {
                _identity_key(identity)
                for identity in pinned_gate.bound_identities
                if _identity_key(identity) == _identity_key(pin.model)
            }

    if pin_model is not None or pin_variant is not None:
        pinned_keys = {
            key
            for key in routable_keys
            if (
                pin_model is None
                or (key[0], key[1]) == (pin_model.provider, pin_model.model)
            )
            and (pin_variant is None or key[2] == pin_variant)
        }
        if not pinned_keys:
            codes_extra.add("pinned_request_failed")
            if pin_model is not None and not any(
                (entry.identity.provider, entry.identity.model)
                == (pin_model.provider, pin_model.model)
                for entry in request.catalog.entries
            ):
                codes_extra.add("pin_model_not_found")
            routable_keys = set()
        else:
            routable_keys = pinned_keys

    eligible_gates: dict[tuple[str, str, str], list[_ResourceGate]] = {}
    resource_exclusions: list[TargetExclusion] = []
    effort_exclusions: list[tuple[str, ModelIdentity]] = []
    scoped_evaluations: list[CandidateEvaluation] = []
    selector_sources: set[tuple[str, ModelIdentity]] = set()
    selector_refusals: set[tuple[str, ModelIdentity, str, str]] = set()
    if request.catalog.catalog_version is None:
        entries_by_key = {_identity_key(entry.identity): entry for entry in request.catalog.entries}
        selected_entries: list[ModelCatalogEntry] = []
        for key in sorted(routable_keys):
            model_entry = entries_by_key[key]
            one_model = replace(request, catalog=ModelCatalog(None, None, (model_entry,)))
            candidates: list[tuple[tuple[object, ...], _ResourceGate, ModelCatalogEntry]] = []
            fallback: ModelCatalogEntry | None = None
            fallback_evaluation: CandidateEvaluation | None = None
            fallback_gate: _ResourceGate | None = None
            evaluations_by_resource: dict[str, CandidateEvaluation] = {}
            for gate in qualified_by_identity[key]:
                if pinned_gate is not None and gate.entry.identity.resource_id != pinned_gate.entry.identity.resource_id:
                    continue
                local = _narrowed_catalog(one_model, {key}, (gate,))
                if not local.entries:
                    continue
                entry = local.entries[0]
                pin_effort = request.request.pinned_target.reasoning_effort if request.request.pinned_target is not None else None
                # Reasoning evidence on this dynamic identity is not evidence
                # for a sibling resource that advertises the same variant.
                required_effort = pin_effort or (
                    request.requested_reasoning_effort if model_entry.reasoning_effort is not None else None
                )
                if required_effort is not None and entry.reasoning_effort != required_effort:
                    effort_exclusions.append((gate.entry.identity.resource_id, entry.identity))
                    resource_exclusions.append(TargetExclusion(
                        resource_id=gate.entry.identity.resource_id, stage="binding",
                        reason_codes=("reasoning_effort_unverified",), channel=gate.entry.identity.channel,
                        provider=entry.identity.provider, model=entry.identity.model, variant=entry.identity.variant,
                    ))
                    continue
                fallback = entry if fallback is None else fallback
                evaluated = _run_selection(request, local, requirement, profile_id,
                                           resource_snapshots=_resource_snapshots(gate, entry))
                for refusal in evaluated.excluded:
                    if (refusal.exclusion_stage is not None
                            and relevant(gate.entry.identity, refusal.identity)):
                        selector_refusals.update((gate.entry.identity.resource_id, refusal.identity,
                                                  refusal.exclusion_stage, code)
                                                 for code in refusal.reason_codes)
                evaluation = evaluated.selected or (evaluated.excluded[0] if evaluated.excluded else None)
                if evaluation is not None and checked_mi_limit(entry, evaluation, gate.entry):
                    mi_participated = True
                if evaluated.selected is not None:
                    evaluations_by_resource[gate.entry.identity.resource_id] = evaluated.selected
                    rank = candidate_ranking_key(evaluated.selected, request.policy.preference_order,
                                                 reasoning_effort=entry.reasoning_effort)
                    candidates.append(((rank, _order_key(gate)), gate, entry))
                elif evaluated.excluded:
                    rejected = evaluated.excluded[0]
                    if fallback_evaluation is None:
                        fallback_evaluation = rejected
                        fallback_gate = gate
                    stage = ("capacity" if rejected.exclusion_stage == "capacity" else
                             "policy" if rejected.exclusion_stage in ("policy_blackout", "reservation") else None)
                    if stage is not None:
                        codes = tuple(sorted(set(rejected.reason_codes) & _STAGE_REASONS[stage]))
                        if codes:
                            resource_exclusions.append(TargetExclusion(
                                resource_id=gate.entry.identity.resource_id, stage=stage,
                                reason_codes=codes, channel=gate.entry.identity.channel,
                                provider=entry.identity.provider, model=entry.identity.model,
                                variant=entry.identity.variant,
                            ))
            if candidates:
                candidates.sort(key=lambda item: item[0])
                chosen = candidates[0]
                selected_entries.append(chosen[2])
                eligible_gates[key] = [item[1] for item in candidates]
                scoped_evaluations.append(evaluations_by_resource[chosen[1].entry.identity.resource_id])
                selector_sources.add((chosen[1].entry.identity.resource_id, chosen[2].identity))
            elif fallback is not None:
                selected_entries.append(fallback)
                if fallback_evaluation is None or fallback_gate is None:
                    raise RouteContractValidationError("resource evaluation omitted its candidate")
                scoped_evaluations.append(fallback_evaluation)
                selector_sources.add((fallback_gate.entry.identity.resource_id, fallback.identity))
        narrowed = ModelCatalog(None, None, tuple(selected_entries))
        selection = assemble_evaluations(
            catalog=narrowed, requirement=requirement, policy=request.policy,
            evaluated_at=request.evaluated_at, evaluations=tuple(scoped_evaluations),
            profile_id=profile_id,
            profile_policy_version=request.profile_policy_version if request.routing_profile is not None else None,
        )
    else:
        narrowed = _narrowed_catalog(request, routable_keys, gates)
        selection = _run_selection(request, narrowed, requirement, profile_id)
        selector_sources.update(
            (gate.entry.identity.resource_id, identity)
            for gate in gates if gate.qualified
            for identity in gate.bound_identities
            if _identity_key(identity) in routable_keys and relevant(gate.entry.identity, identity)
        )
        if before_mi and not mi_participated:
            entries = {entry.identity: entry for entry in narrowed.entries}
            evaluations = (*selection.alternatives, *selection.excluded)
            if selection.selected is not None:
                evaluations = (*evaluations, selection.selected)
            for item in evaluations:
                if checked_mi_limit(entries[item.identity], item):
                    mi_participated = True
    target_exclusions = tuple(sorted(
        (*(_target_exclusion(gate) for gate in gates if not gate.qualified), *resource_exclusions),
        key=lambda item: (item.resource_id, item.model or "", item.variant or "", item.stage),
    ))
    all_keys = {_identity_key(entry.identity) for entry in request.catalog.entries}
    unroutable_keys = tuple(sorted(all_keys - routable_keys))
    expired_promotions = _expired_promotion_sources(gates, request.evaluated_at)
    observer_gate_token_refusals = tuple(
        (gate.entry.identity.resource_id, identity, code,
         "maximum_output_tokens" if constraint == "minimum_output_tokens"
         and request.request.maximum_output_tokens == required else constraint, required, actual)
        for gate in gates if not gate.qualified and gate.stage == "compatibility"
        for identity in gate.bound_identities
        for code, constraint, required, actual in gate.token_refusals
        if relevant(gate.entry.identity, identity)
    )
    observer_visible_resources = tuple(sorted(
        ({(gate.entry.identity.resource_id, identity)
          for gate in gates if gate.stage != "authorization"
          for identity in gate.bound_identities if relevant(gate.entry.identity, identity)}
         | mi_exclusions
         | {(resource_id, identity) for resource_id, identity, _stage, _code in identity_refusals}
         | {(resource_id, identity) for resource_id, identity, _code, _constraint, _required, _actual
            in observer_gate_token_refusals}),
        key=lambda item: (item[0], item[1].provider, item[1].model, item[1].variant)))

    if selection.selected is None:
        if has_pin:
            codes_extra.add("pinned_request_failed")
        return replace(_no_solution_decision(
            request=request,
            selection=selection,
            target_exclusions=target_exclusions,
            unroutable_keys=unroutable_keys,
            expired_promotions=expired_promotions,
            reason_codes=tuple(sorted({"no_eligible_target"} | codes_extra)),
            pinned=has_pin,
        ), mi_participated=mi_participated, observer_mi_blocked=frozenset(mi_blocked),
            observer_identity_refusals=tuple(identity_refusals),
            observer_mi_blocked_resources=tuple(sorted(mi_blocked_resources,
                key=lambda item: (item[0], item[1].provider, item[1].model, item[1].variant))),
            observer_mi_resource_bindings=tuple(sorted(mi_participation_bindings,
                key=lambda item: (item[0], item[1].provider, item[1].model, item[1].variant))),
            observer_gate_token_refusals=observer_gate_token_refusals,
            observer_visible_resources=observer_visible_resources,
            observer_selector_resources=tuple(sorted(selector_sources,
                key=lambda item: (item[0], item[1].provider, item[1].model, item[1].variant))),
            observer_selector_refusals=tuple(sorted(selector_refusals,
                key=lambda item: (item[0], item[1].provider, item[1].model, item[1].variant, item[2], item[3]))),
            observer_output_floor_from_cap=(request.request.maximum_output_tokens is not None
                and request.request.maximum_output_tokens == hard.minimum_output_tokens),
            observer_candidate_identities=(frozenset(
                entry.identity for entry in request.catalog.entries if route_identity_matches(entry.identity)
            ) if (pin is not None or pin_model is not None or pin_variant is not None
                  or has_required_identity or request.candidate_identities is not None) else None),
            observer_token_refusals=tuple(
             (gate.entry.identity.resource_id, code, constraint, required, actual)
             for gate in gates for code, constraint, required, actual in gate.token_refusals
          ), observer_gate_exclusions=(*effort_exclusions, *(
              (gate.entry.identity.resource_id, identity)
              for gate in gates if not gate.qualified
              for identity in gate.bound_identities
              if gate.stage != "authorization" and relevant(gate.entry.identity, identity)
          ), *(
              (exclusion.resource_id, identity)
              for exclusion in resource_exclusions
              for gate in gates if gate.entry.identity.resource_id == exclusion.resource_id
              and gate.stage != "authorization"
              for identity in gate.bound_identities
              if identity.provider == exclusion.provider and identity.model == exclusion.model
              and relevant(gate.entry.identity, identity)
          )))

    selected_identity = selection.selected.identity
    selected_gates = (
        eligible_gates[_identity_key(selected_identity)]
        if request.catalog.catalog_version is None
        else sorted(qualified_by_identity[_identity_key(selected_identity)], key=_order_key)
    )
    def target_effort(gate: _ResourceGate) -> str | None:
        if request.catalog.catalog_version is not None:
            return None
        scoped = _narrowed_catalog(request, {_identity_key(selected_identity)}, (gate,))
        return scoped.entries[0].reasoning_effort if scoped.entries else None

    if pinned_gate is not None:
        # A pinned target is honored exactly: the pinned resource is the
        # target and there are no alternatives — never a competitive pick
        # among surfaces for the pinned model.
        pinned_resource_id = pinned_gate.entry.identity.resource_id
        selected_gate = next(
            (
                gate
                for gate in selected_gates
                if gate.entry.identity.resource_id == pinned_resource_id
            ),
            None,
        )
        if selected_gate is None:  # pragma: no cover - pin narrowing guarantees it
            raise RouteContractValidationError(
                "route_request: the qualified pinned target vanished from "
                + "its own bound identity's candidate set"
            )
        target_alternatives: tuple[RouteTarget, ...] = ()
    else:
        selected_gate = selected_gates[0]
        selected_pools = set(selected_gate.entry.identity.quota_pool_ids)
        target_alternatives = tuple(
            _route_target(
                gate,
                selected_identity,
                profile_id,
                shares_with_selected=bool(
                    set(gate.entry.identity.quota_pool_ids) & selected_pools
                ),
                evidenced_reasoning_effort=target_effort(gate),
            )
            for gate in selected_gates[1:]
        )
    target = _route_target(selected_gate, selected_identity, profile_id, False, target_effort(selected_gate))
    return RouteDecision(
        schema_version=2 if request.catalog.catalog_version is None else 1,
        status=ROUTE_STATUS_SELECTED,
        selection=selection,
        registry_revision=request.registry_snapshot.revision,
        registry_generated_at=request.registry_snapshot.generated_at,
        target=target,
        target_alternatives=target_alternatives,
        unroutable_identities=tuple(
            ModelIdentity(provider=key[0], model=key[1], variant=key[2])
            for key in unroutable_keys
        ),
        target_exclusions=target_exclusions,
        expired_promotions=expired_promotions,
        pinned=has_pin,
        reason_codes=("route_selected",),
        mi_participated=mi_participated,
        observer_mi_resource_bindings=tuple(sorted(mi_participation_bindings,
            key=lambda item: (item[0], item[1].provider, item[1].model, item[1].variant))),
    )


# ── Recommendation-to-execution binding (admission only) ─────────────────────


def admit_pinned_target(
    request: RouteRequest,
    *,
    pinned_target: PinnedTarget,
) -> AdmissionDecision:
    """Admit one pinned executable target — admission only, never re-ranking.

    The recommendation-to-execution binding of D-042: a client that first
    used ``select`` pins the decision's exact executable-target reference
    (built with :meth:`PinnedTarget.from_route_target` or
    :meth:`PinnedTarget.from_route_target_dict`, optionally carrying the
    prior ``decision_id`` for audit provenance); the gateway runs admission
    — authorization, limits, availability, compatibility — and dispatches.
    This function never re-runs competitive ranking, so no unexpected
    second routing decision can occur: the named resource is evaluated
    alone against the current inputs, and a resource that is not the
    ranking winner is still approved when it passes every gate. A
    recommendation is not a reservation: admission re-checks current state
    and may reject explicitly.

    The pinned reference is EXACT: the pinned :class:`ModelIdentity`
    (provider, model, variant) is verified against the identities the
    named resource currently binds, and the approved target carries that
    exact model variant. A pin whose identity is no longer bound — for
    example after the variant qualifier changed or the calibration lost a
    variant — is rejected explicitly with ``pinned_model_not_bound``; it
    is never substituted with another bound variant, never repaired, and
    never re-ranked. An incomplete pin (a missing model identity) cannot
    reach this function: :class:`PinnedTarget` validation rejects it at
    construction.
    """
    if request.mi_admission is not None:
        from .mi_consumer import bind_use, canonical

        effective_request, _baseline, context = _mi_inputs(request, pinned_target)
        decision = admit_pinned_target(effective_request, pinned_target=pinned_target)
        return replace(decision, ollama_mi_applied=_ollama_mi_applied(effective_request, decision.target),
                       mi_request_scope_mismatch=(
                           pinned_target.resource_id in effective_request.mi_request_scope_mismatch_resource_ids
                       ),
                        mi_use=bind_use(decision.to_dict(), request.mi_admission.captured, at=request.evaluated_at, context=canonical(context)))
    _ = _v_instance_of(
        pinned_target, PinnedTarget, "admit_pinned_target.pinned_target"
    )
    resource_id = pinned_target.resource_id
    decision_id = pinned_target.decision_id
    requirement, profile_id = _resolve_requirement(request)
    requested_pin = request.request.pinned_target
    requested_model = request.request.explicit_model
    if (
        (requested_pin is not None and (
            requested_pin.resource_id != resource_id or requested_pin.model != pinned_target.model
        ))
        or (requested_model is not None and (
            requested_model.provider != pinned_target.model.provider
            or requested_model.model != pinned_target.model.model
        ))
        or (request.request.explicit_variant is not None
            and request.request.explicit_variant != pinned_target.model.variant)
    ):
        return AdmissionDecision(
            resource_id=resource_id, approved=False,
            reason_codes=("admission_rejected", "pinned_request_failed"), bound_decision_id=decision_id,
        )
    # Exact admission already knows the executing variant, including its hard
    # output allowance. Preserve all request intersections checked above.
    admission_request = request.request.to_dict()
    admission_request["pinned_target"] = pinned_target.to_dict()
    admission_request["explicit_variant"] = pinned_target.model.variant
    admission_binding = RequestBinding.from_dict(admission_request)
    effective = _effective_authorization(
        request.admin_constraints,
        request.client_authorization,
        request.routing_profile,
    )
    entry = next(
        (
            registry_entry
            for registry_entry in request.registry_snapshot.entries
            if registry_entry.identity.resource_id == resource_id
        ),
        None,
    )
    if entry is None:
        return AdmissionDecision(
            resource_id=resource_id,
            approved=False,
            reason_codes=("admission_rejected", "pin_target_not_found"),
            bound_decision_id=decision_id,
        )
    gate = _evaluate_resource(
        entry,
        request.catalog,
        effective,
        admission_binding,
        request.compatibility_cells,
        requirement,
        () if request.catalog.catalog_version is None else request.eligibility_reports,
        request.evaluated_at,
        request.continuation_capable_resource_ids,
        execution_assurances=request.execution_assurances,
        available_adapter_resource_ids=request.available_adapter_resource_ids,
        mi_blocked=_mi_resource_blocks(request, entry.identity),
        mi_effort_required=frozenset(identity for identity, _channel in request.mi_channels),
        pinned_body_effort=request.requested_reasoning_effort if request.catalog.catalog_version is None else None,
    )
    if not gate.qualified or not gate.bound_identities:
        return AdmissionDecision(
            resource_id=resource_id,
            approved=False,
            reason_codes=tuple(sorted(("admission_rejected", *gate.reason_codes))),
            exclusion=_target_exclusion(gate),
            bound_decision_id=decision_id,
        )
    bound_keys = {_identity_key(bound) for bound in gate.bound_identities}
    if _identity_key(pinned_target.model) not in bound_keys:
        return AdmissionDecision(
            resource_id=resource_id,
            approved=False,
            reason_codes=("admission_rejected", "pinned_model_not_bound"),
            bound_decision_id=decision_id,
        )
    admitted_catalog = _narrowed_catalog(request, {_identity_key(pinned_target.model)}, (gate,))
    if not admitted_catalog.entries:
        return AdmissionDecision(
            resource_id=resource_id, approved=False,
            reason_codes=("admission_rejected", "pinned_model_not_bound"), bound_decision_id=decision_id,
        )
    catalog_entry = admitted_catalog.entries[0]
    if (pinned_target.reasoning_effort is not None
            and catalog_entry.reasoning_effort != pinned_target.reasoning_effort):
        return AdmissionDecision(
            resource_id=resource_id, approved=False,
            reason_codes=("admission_rejected", "reasoning_effort_unverified"), bound_decision_id=decision_id,
        )
    # Reuse the selector's authoritative per-candidate predicates, not ranking
    # or a substitute identity. A resource gate alone is not model sufficiency.
    if evaluate_hard_constraints(requirement.hard_constraints, catalog_entry):
        return AdmissionDecision(
            resource_id=resource_id, approved=False,
            reason_codes=("admission_rejected", "hard_constraint_failed"), bound_decision_id=decision_id,
        )
    if evaluate_capability_sufficiency(requirement.capability_minima, catalog_entry.capabilities):
        return AdmissionDecision(
            resource_id=resource_id, approved=False,
            reason_codes=("admission_rejected", "capability_failed"), bound_decision_id=decision_id,
        )
    if request.catalog.catalog_version is None:
        checked = _run_selection(request, admitted_catalog, requirement, profile_id,
                                 resource_snapshots=_resource_snapshots(gate, catalog_entry))
        if checked.selected is None:
            stage = checked.excluded[0].exclusion_stage if checked.excluded else None
            code = "capacity_failed" if stage == "capacity" else "policy_failed"
            return AdmissionDecision(
                resource_id=resource_id, approved=False,
                reason_codes=tuple(sorted(("admission_rejected", code))),
                bound_decision_id=decision_id,
            )
    return AdmissionDecision(
        resource_id=resource_id,
        approved=True,
        reason_codes=("admission_approved",),
        target=_route_target(gate, pinned_target.model, profile_id, False,
                             catalog_entry.reasoning_effort if request.catalog.catalog_version is None else None),
        bound_decision_id=decision_id,
    )


__all__ = [
    "ADMISSION_REASON_CODES",
    "COMPAT_CELL_VALUES",
    "COMPAT_FEATURES",
    "METERED_ENTITLEMENTS",
    "ROUTE_DECISION_SCHEMA_VERSION",
    "ROUTE_EXCLUSION_STAGES",
    "ROUTE_REASON_CODES",
    "ROUTE_STATUSES",
    "ROUTE_STATUS_NO_SOLUTION",
    "ROUTE_STATUS_SELECTED",
    "TARGET_EXCLUSION_REASON_CODES",
    "AdministratorConstraints",
    "AdmissionDecision",
    "ClientAuthorization",
    "ClientRoutingProfile",
    "CompatibilityCell",
    "PinnedTarget",
    "RequestBinding",
    "RouteDecision",
    "RouteRequest",
    "RouteTarget",
    "SpendingLimit",
    "TargetExclusion",
    "admit_pinned_target",
    "route_request",
]
