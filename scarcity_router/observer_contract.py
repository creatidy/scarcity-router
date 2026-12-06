"""Versioned, allowlisted projection of internal producer snapshots.

The journal is an internal store, not an HTTP representation. All current and
historical snapshots pass through this same projection before exposure.
"""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from .selection_types import ModelIdentity

_NULLABLE = frozenset({
    "worker_connected", "observed_at", "inventory_observed_at", "health", "variant", "reason", "lifecycle",
    "duration_seconds", "used_percent", "remaining_percent", "resets_at",
})
_ENUMS = {
    "origin": {"configured", "source"},
    "freshness": {"fresh", "stale", "never_observed", "not_evaluated"},
    "inventory_freshness": {"unknown", "never_observed"},
    "health": {"ok", "unavailable", "auth_required", "schema_changed", "unsupported", "unknown"},
    "availability": {"unknown", "unavailable", "disabled"},
    "state": {"routable", "discovered", "retired", "not_in_latest_inventory"},
    "reason": {"model_not_allowed", "legacy_track_policy", "adoption_disabled", "awaiting_inventory_refresh",
               "plan_lane_unverified", "source_not_authenticated", "effort_not_reported"},
    "lifecycle": {"retained_missing", "retired"},
    "observation_class": {"direct_observation", "provider_telemetry", "estimate", "local_limit", "unknown"},
}


def is_route_decision_id(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"rd-[0-9a-f]{32}", value) is not None


def is_execution_request_id(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"(?:chatcmpl|resp)-[0-9a-f]{32}", value) is not None


def project_route_decision(route: object, *, gate_exclusions: tuple[tuple[str, ModelIdentity], ...] = (),
                           candidate_identities: frozenset[ModelIdentity] | None = None,
                           selector_refusals: tuple[tuple[str, ModelIdentity, str, str], ...] = (),
                           mi_blocked: frozenset[ModelIdentity] | None = None,
                           mi_blocked_resources: tuple[tuple[str, ModelIdentity], ...] = (),
                           identity_refusals: tuple[tuple[str, ModelIdentity, str, str], ...] = (),
                           gate_token_refusals: tuple[tuple[str, ModelIdentity, str, str, int, int], ...] = (),
                           visible_resources: tuple[tuple[str, ModelIdentity], ...] = (),
                           selector_resources: tuple[tuple[str, ModelIdentity], ...] | None = None,
                           include_provenance: bool = False,
                           output_floor_from_cap: bool = False,
                           token_refusals: tuple[tuple[str, str, str, int, int], ...] = ()) -> dict[str, object]:
    """Project from the originating client's authorization-filtered route."""
    document = _object(route)
    decision_id = document["decision_id"]
    if not is_route_decision_id(decision_id):
        raise ValueError("invalid route decision identity")
    target = document["target"]
    model: object = None
    reason: dict[str, object] = {"code": "selected"}
    visibility_resource_ids: set[str] = set()

    def projected_response() -> dict[str, object]:
        response = {"schema_version": 1, "decision_id": decision_id,
                    "outcome": "selected" if target is not None else "rejected", "model": model, "reason": reason}
        if include_provenance:
            response["_visibility_resource_ids"] = sorted(visibility_resource_ids)
        return response

    if target is not None:
        model = _fields(_object(target)["model"], ("provider", "model", "variant"))
    else:
        reason = {"code": "no_solution"}
        selection = _object(document["selection"])
        closest_values = [_object(item) for item in _list(selection["closest_candidates"])]
        excluded_values = [_object(item) for item in _list(selection["excluded"])]
        all_selector_candidates = (*closest_values, *excluded_values)
        allowed = [identity.to_dict() for identity in candidate_identities] if candidate_identities is not None else None
        if allowed is not None:
            all_selector_candidates = tuple(candidate for candidate in all_selector_candidates
                                            if candidate.get("identity") in allowed)
            closest_values = [candidate for candidate in closest_values if candidate.get("identity") in allowed]
            excluded_values = [candidate for candidate in excluded_values if candidate.get("identity") in allowed]
        candidate_values = [_object(item) for item in closest_values] if closest_values else excluded_values
        candidates = candidate_values
        candidate_keys = {key for candidate in all_selector_candidates
                          if (key := _model_key(candidate.get("identity"))) is not None}
        candidate_keys.update((identity.provider, identity.model, identity.variant)
                              for _resource_id, identity, _stage, _code in selector_refusals)
        candidate_keys.update((identity.provider, identity.model, identity.variant)
                              for _resource_id, identity, _stage, _code in identity_refusals)
        candidate_keys.update((identity.provider, identity.model, identity.variant)
                              for _resource_id, identity, _code, _constraint, _required, _actual in gate_token_refusals)
        if mi_blocked is not None:
            candidate_keys.update((identity.provider, identity.model, identity.variant) for identity in mi_blocked)
        exclusions = [_object(item) for item in _list(document.get("target_exclusions", []))]
        for resource_id, identity in gate_exclusions:
            if any(exclusion.get("resource_id") == resource_id
                   and exclusion.get("provider") == identity.provider
                   and exclusion.get("model") == identity.model for exclusion in exclusions):
                candidate_keys.add((identity.provider, identity.model, identity.variant))
        if len(candidate_keys) > 1:
            codes = _list(document.get("reason_codes", []))
            code = next((candidate for candidate in (
                "pin_target_not_found", "pin_model_not_found", "pinned_request_failed", "no_eligible_target"
            ) if candidate in codes), "no_solution")
            model, reason = None, {"code": code}
            return projected_response()
        if candidates:
            candidate = candidates[0]
            model = _fields(candidate["identity"], ("provider", "model", "variant"))
            sources = visible_resources if selector_resources is None else selector_resources
            visibility_resource_ids.update(resource_id for resource_id, identity in sources
                                           if identity.to_dict() == model)
            reason = {"code": _list(candidate["reason_codes"])[0], "stage": candidate["exclusion_stage"]}
            failures = _list(candidate.get("hard_constraint_failures", []))
            if failures:
                failure = _object(failures[0])
                constraint = failure["constraint"]
                reason.update({"constraint": "maximum_output_tokens"
                               if output_floor_from_cap and constraint == "minimum_output_tokens" else constraint,
                               "reason": failure["reason"]})
                if failure["constraint"] in ("minimum_input_context_tokens", "minimum_output_tokens"):
                    for field in ("required_value", "actual_value"):
                        value = failure.get(field)
                        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,18}", value):
                            reason[field] = value
        else:
            gate_token_candidates = {
                (identity, code, constraint, required, actual)
                for _resource_id, identity, code, constraint, required, actual in gate_token_refusals
            }
            codes = _list(document.get("reason_codes", []))
            # Resource exclusions are registry-wide, not scoped to this route.
            for code in ("pin_target_not_found", "pin_model_not_found", "pinned_request_failed", "no_eligible_target"):
                if code in codes:
                    reason = {"code": code}
                    break
            if len(identity_refusals) == 1:
                _resource_id, identity, stage, code = identity_refusals[0]
                model, reason = identity.to_dict(), {"code": code, "stage": stage}
                visibility_resource_ids.add(_resource_id)
            elif gate_token_candidates:
                per_resource: dict[str, set[tuple[ModelIdentity, str, str, int, int]]] = {}
                for resource_id, identity, code, constraint, required, actual in gate_token_refusals:
                    per_resource.setdefault(resource_id, set()).add((identity, code, constraint, required, actual))
                chosen: dict[str, tuple[ModelIdentity, str, str, int, int]] = {}
                priority = {"minimum_input_context_tokens": 0, "maximum_output_tokens": 1,
                            "minimum_output_tokens": 2}
                for resource_id, checks in per_resource.items():
                    if checks:
                        chosen[resource_id] = min(checks, key=lambda check: priority.get(check[2], 3))
                diagnoses = set(chosen.values())
                if len(diagnoses) != 1:
                    return projected_response()
                identity, code, constraint, required, actual = next(iter(diagnoses))
                model = identity.to_dict()
                reason = {"code": code, "stage": "compatibility", "constraint": constraint,
                          "reason": "insufficient", "required_value": str(required), "actual_value": str(actual)}
                visibility_resource_ids.update(resource_id for resource_id, diagnosis in chosen.items()
                                               if diagnosis == (identity, code, constraint, required, actual))
            elif mi_blocked is not None and len(mi_blocked) == 1:
                model = next(iter(mi_blocked)).to_dict()
                reason = {"code": "resource_blocked", "stage": "authorization"}
                visibility_resource_ids.update(resource_id for resource_id, identity in mi_blocked_resources
                                               if identity in mi_blocked)
            elif gate_exclusions:
                # Only use exclusions the route matched to the requested model
                # and the public projection independently confirmed visible.
                exclusions = [_object(item) for item in _list(document.get("target_exclusions", []))]
                refusals: dict[tuple[str, str], tuple[str, int, int]] = {}
                for resource_id, code, constraint, required, actual in token_refusals:
                    key = (resource_id, code)
                    previous = refusals.get(key)
                    # The execution cap also raises the merged output floor.
                    # Explain the stronger check, preferring the cap on a tie.
                    if previous is None or required > previous[1] or (
                        required == previous[1] and constraint == "maximum_output_tokens"
                    ):
                        refusals[key] = (constraint, required, actual)
                matches = {(resource_id, identity, stage, code,
                            refusals.get((resource_id, code)) if stage == "compatibility" else None)
                           for resource_id, identity in gate_exclusions for exclusion in exclusions
                           if exclusion.get("resource_id") == resource_id and exclusion.get("provider") == identity.provider
                           and exclusion.get("model") == identity.model
                           for stage, code in [(cast(str, exclusion["stage"]), cast(str, _list(exclusion["reason_codes"])[0]))]}
                if len(matches) == 1:
                    resource_id, identity, stage, code, numbers = next(iter(matches))
                    model, reason = identity.to_dict(), {"code": code, "stage": stage}
                    visibility_resource_ids.add(resource_id)
                    if numbers is not None:
                        constraint, required, actual = numbers
                        reason.update({"constraint": constraint, "reason": "insufficient",
                                       "required_value": str(required), "actual_value": str(actual)})
    if target is None and include_provenance and model is not None:
        def normalized_stage(value: object) -> object:
            return "policy" if value in ("reservation", "policy_blackout") else value

        exclusions = [_object(item) for item in _list(document.get("target_exclusions", []))]
        for resource_id, identity in gate_exclusions:
            if identity.to_dict() != model or resource_id in visibility_resource_ids:
                continue
            for exclusion in exclusions:
                if (exclusion.get("resource_id") == resource_id
                        and exclusion.get("provider") == identity.provider
                        and exclusion.get("model") == identity.model):
                    stage = exclusion.get("stage")
                    codes = _list(exclusion.get("reason_codes", []))
                    if (normalized_stage(stage) != normalized_stage(reason.get("stage"))
                            or reason.get("code") not in codes):
                        model, reason = None, {"code": "no_eligible_target"}
                        visibility_resource_ids.clear()
                        break
            if model is None:
                break
        if model is not None:
            mi_conflict = False
            for resource_id, identity in mi_blocked_resources:
                if identity.to_dict() != model:
                    continue
                resource_diagnoses = [(stage, code) for refused_resource, refused_identity, stage, code
                                      in selector_refusals
                                      if refused_resource == resource_id and refused_identity == identity]
                if resource_diagnoses:
                    if not any(normalized_stage(stage) == normalized_stage(reason.get("stage"))
                               and code == reason.get("code") for stage, code in resource_diagnoses):
                        mi_conflict = True
                        break
                elif (reason.get("code") != "resource_blocked"
                      or reason.get("stage") != "authorization"):
                    mi_conflict = True
                    break
            if mi_conflict:
                model, reason = None, {"code": "no_eligible_target"}
                visibility_resource_ids.clear()
        if model is not None:
            for resource_id, identity, stage, code in selector_refusals:
                if (identity.to_dict() == model and resource_id not in visibility_resource_ids
                        and (normalized_stage(stage) != normalized_stage(reason.get("stage"))
                             or code != reason.get("code"))):
                    model, reason = None, {"code": "no_eligible_target"}
                    visibility_resource_ids.clear()
                    break
    return projected_response()


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("invalid producer document")
    result = cast("dict[object, object]", value)
    if not all(isinstance(key, str) for key in result):
        raise ValueError("invalid producer document")
    return cast("dict[str, object]", result)


def _model_key(value: object) -> tuple[str, str, str] | None:
    try:
        identity = _object(value)
    except ValueError:
        return None
    provider, model, variant = identity.get("provider"), identity.get("model"), identity.get("variant")
    if all(isinstance(item, str) for item in (provider, model, variant)):
        return cast(str, provider), cast(str, model), cast(str, variant)
    return None


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("invalid producer document")
    return cast("list[object]", value)


def _fields(value: object, names: tuple[str, ...]) -> dict[str, object]:
    data = _object(value)
    result: dict[str, object] = {}
    for name in names:
        if name not in data:
            raise ValueError("invalid producer document")
        item = data[name]
        if item is None and name not in _NULLABLE:
            raise ValueError("invalid producer document")
        if item is not None:
            if name in ("enabled", "worker_connected"):
                valid = type(item) is bool
            elif name in ("duration_seconds", "used_percent", "remaining_percent"):
                valid = type(item) is int and (item > 0 if name == "duration_seconds" else 0 <= item <= 100)
            elif name in ("observed_at", "inventory_observed_at", "resets_at"):
                valid = isinstance(item, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z", item) is not None
            else:
                valid = isinstance(item, str) and re.fullmatch(r"[a-z0-9][a-z0-9._:-]{0,63}", item) is not None
                if valid and name in _ENUMS:
                    valid = item in _ENUMS[name]
            if not valid:
                raise ValueError("invalid producer document")
        result[name] = item
    return result


def project_snapshot(payload: str) -> dict[str, object]:
    """Project only approved v1 facts; never pass journal objects through."""
    try:
        document = _object(cast(object, json.loads(payload)))
        if type(document.get("schema_version")) is not int or document.get("schema_version") != 1 or document.get("mode") != "execution_gateway":
            raise ValueError("unsupported producer schema")
        resources: list[dict[str, object]] = []
        for raw in _list(document.get("resources")):
            item = _object(raw)
            resource = _fields(item, ("origin", "enabled", "worker_connected", "observed_at", "freshness", "health", "availability"))
            resource["identity"] = _fields(item.get("identity"), ("resource_id", "channel", "provider", "model", "variant", "entitlement"))
            quotas: list[dict[str, object]] = []
            for raw_quota in _list(item.get("quota_facts")):
                quota = _object(raw_quota)
                projected = _fields(quota, ("observation_class",))
                projected["window"] = _fields(quota.get("window"), (
                    "resource", "kind", "duration_seconds", "used_percent", "remaining_percent", "resets_at",
                ))
                quotas.append(projected)
            resource["quota_facts"] = quotas
            resources.append(resource)
        sources = [_fields(item, ("source_id", "worker_connected", "inventory_observed_at", "inventory_freshness"))
                   for item in _list(document.get("sources"))]
        discoveries = [_fields(item, ("source_id", "model", "state", "reason", "observed_at", "lifecycle"))
                       for item in _list(document.get("discoveries"))]
        return {"schema_version": 1, "mode": "execution_gateway", "resources": resources,
                "sources": sources, "discoveries": discoveries}
    except (ValueError, TypeError, json.JSONDecodeError):
        raise ValueError("invalid producer document") from None
