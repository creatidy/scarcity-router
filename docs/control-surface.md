# Control surface, web UX and diagnostics (server component)

This document is the authoritative contract for the M09 administration
surface of the execution-gateway server component (issue #94). It covers
the authenticated control API, the lightweight web UI, the durable store,
the shared diagnostics logic and the `doctor` command. Nothing here
changes selection, routing, capacity or provider semantics; the frozen
machine-interface v1 surfaces ([`docs/machine-interfaces.md`](machine-interfaces.md))
and the OpenAI-compatible execution surface v1
([`docs/execution-surface.md`](execution-surface.md)) are untouched
contracts served by the same one server process (D-041).

- **Status:** Versioned contract, implemented ("control surface v1").
  Server-internal shapes (store schema, admin error payloads, UI HTML)
  evolve additively; the machine-interface control endpoints reuse the
  frozen machine-interface v1 envelopes exactly (D-045 parity rule).
- **Implementation:** `scarcity_router/control_api.py` (control plane),
  `scarcity_router/control_errors.py` (shared error/vocabulary module),
  `scarcity_router/server_ui.py` (web UI), `scarcity_router/server_store.py`
  (durable store), `scarcity_router/server_config.py` (configuration
  model), `scarcity_router/server_composition.py` (configuration →
  execution-adapter composition), `scarcity_router/diagnostics.py`
  (shared diagnostics), `scarcity_router/control_server.py` (composition
  entry point: `python -m scarcity_router.control_server`). The M03
  execution server (`scarcity_router/gateway_server.py`) accepts an
  optional control-plane attachment and dispatches the paths this
  surface owns; the M05 worker-protocol endpoint is owned by the same
  control plane (one pairing system, `worker_identity_store.py` +
  `worker_endpoint.py`), with its listener enabled by the administrator
  through `--worker-listen-port` (off by default).

## Creatidy Consumers and Mode Boundaries

This composed server serves execution, control, administration and machine
surfaces; the separate local recommendation REST process cannot execute.
Authenticated `/v1/select` currently returns a catalog/model recommendation,
not a client-grant-aware executable resource binding. Source/resource state
views and exact gateway admission are implemented reuse seams, not a public
Kernel executable-selection contract (#174).

For a Kernel/harness inference client, the administrator issues a client key
with `"authorization": {"inference_only": true}` via existing
`POST /control/clients`, or sets that client's grant in `client_authorizations`.
The Clients UI's existing authorization JSON accepts the same field. The flag
is a strict boolean and narrows authorization to `server_direct_http`; it does
not expand the administrator/provider/entitlement/spend restrictions. No OpenAI
request parameter, client name or metadata selects this policy. Native worker
routes, including Codex scratch and the legacy ZCode editing lane, remain
unsupported for this grant. An exact pin cannot bypass it.

Omission/false retains existing grants and serialization. This additive
administrator shape changes neither frozen recommendation v1 nor worker v4:
no inference-only request is sent to a downlevel worker. Older server readers
reject the unknown grant field rather than silently remove the restriction;
do not downlevel a configuration containing it. Upgrade the server before
issuing the restricted key. Existing legacy keys/worker flags are unchanged,
not automatically relabeled or migrated. See D-073 and the authority matrix in
`architecture.md`; replacement/retirement acceptance remains separately gated.

For route-scoped client access, the Clients page lists current registered
resources with model, channel, entitlement and administrator-policy refusals.
Choose a permitted resource before issuing the key; choosing All routes is an
explicit unrestricted or advanced-JSON path. The equivalent administrator API
reads `GET /control/client-routes`, then sends the selected `identity` as
`expected_resource`, its `resource_id` as `route_resource_id`, and its
`route_revision` in `POST /control/clients` with a label. A stale identity or
binding, incomplete structured selection, mixed advanced grant or administrator refusal is
rejected before key issuance. The grant permits only that exact resource identity
and intersects with existing administrator constraints. It does not assert that a
local or subscription entitlement is independently verified non-paid execution;
`strict_no_payg` has its separate evidence requirements.

Route previews include a durable lifecycle generation. After a configuration or
resource-lifecycle change, refresh the preview before issuing a key, even if the
displayed fields appear unchanged. This may also require refreshing after an
unrelated configuration change; it never broadens an existing grant.

For source-backed scoped grants, the configuration retains only the bounded
authenticated-miss counts needed to preserve retirement decisions across
restarts. These counts apply solely to identities already in scoped grants; they
are not an inventory or evidence of current availability. Three consecutive
authenticated missing-model reports retire the scope; unverified reports do not
count, while an authenticated report with the unchanged model resets the count.
Removing an advertised effort from a still-present model invalidates that exact
effort scope when the source adopts the remaining supported efforts.

Removing or materially rebinding a selected resource, its endpoint, or its source
permanently removes it from the scoped grant; a replacement requires a new key.
Disabling and re-enabling an unchanged resource does not broaden the grant. An
empty stored `allowed_resources` list authorizes no resources, while omission
preserves legacy unrestricted behavior. Older readers reject the additive grant
and lifecycle fields, so do not downlevel a server with scoped keys. The one-time key display,
hashed storage and revocation behavior remain unchanged.

Console/CLI consume Router-owned authorized state and forward commands to
Router; they must not read its SQLite state, carry a copied inventory/ranker
or bypass administrator/inference-client/worker boundaries. Reuse/link this
admin UI rather than reproducing its privileged views (#226 owns the
remaining admin rendering; producer state is #183 under D-083).

Existing polling/state/export/audit and worker reconnect do not prove a
Console event contract. #183 owns evidence and any missing producer support
for freshness, correlation, deduplication, reconnect, history-gap detection,
resynchronization and meaningful-change notifications, including the
producer-state correctness integrated from excluded #140 (D-083); #185 owns
compatible artifact/version transitions. No new transport/API is accepted
here except the narrowly authorized observer identity and HTTP contract in
D-086, which supersedes D-083's prior authorization gate for that scope only.
An internal `ControlPlane.producer_snapshot()` now combines configured and
source-derived registrations, disabled resources, retained discoveries and
evaluated observation freshness under the control-plane publication lock.
Retained inventory misses and bounded retirement state are represented without
inventing their occurrence times. Worker ownership is rechecked at publication;
observations are discarded when a configured resource is removed, disabled,
reassigned, changes identity or changes its backing endpoint. In-flight readiness
probes cannot publish after an application rebuild.
It samples actual worker connectivity separately from inventory, and does not
equate a healthy observation with admission. Source inventory freshness remains
unknown unless never observed.

The internal producer event seam supplies a version-1 execution-gateway mode
and resource snapshot and a durable
`(epoch, sequence)` high-water from the same serialized cut. Events contain
complete snapshots with observation and inventory timestamps. Equivalent
refreshes do not produce events or wake waiters. The cursor also carries a
snapshot-provenance digest: replay returns retained semantic events even if
timestamps have since changed, and explicitly reports `provenance_current=false`
when replay's timestamps are only last-known observations. A consumer needing
exact current provenance can request a snapshot; the digest is a consistency
token, not a durable event identity. Freshness boundaries are evaluated on producer
access, mutation and a waiting consumer's deadline, without a polling daemon.
Worker connection/disconnection, configuration, inventory and report changes
participate in the same publication lock. A composed worker report stages its
inventories and observations together, then commits one event; rejection or a
failed journal write rolls back its in-memory state. A journal write failure
fences producer reads until restart rather than returning an untrustworthy
cursor; operational configuration changes and security revocations continue.

The protected server store retains at most 256 events and 16 MiB total, with a
4 MiB per-event bound. Event sequence is independent of audit and registry
revisions. Expired cursors, missing sequences, future cursors and incompatible
epochs return a resynchronization snapshot and an explicit reason
(`cursor_expired`, `history_gap`, `cursor_future`, `cursor_before_epoch`,
`epoch_mismatch` or `schema_mismatch`). Malformed cursors
are rejected. Every server start opens
a new epoch: old event identities remain historical records, but a consumer
resynchronizes rather than treating prior-epoch ephemeral observations as live.
Configuration is reconstructed after restart; discovery, observations and
worker connectivity are not reconstructed from event history. A single active
producer owns an epoch; superseded producer objects remain fenced. The composed
server acquires exclusive data-directory ownership before opening the store or
constructing a producer. A duplicate start, even on a different port or through
a directory alias, refuses without advancing the active epoch or journal.
Normal shutdown and process death release ownership automatically; a legitimate
restart still creates a new epoch. The local `--issue-bootstrap-claim` operation
does not acquire server ownership and remains usable while the server runs.
D-086 authorizes
the narrowly scoped observer HTTP contract below; downstream Console/CLI
integration and installed/browser acceptance remain open.

### Read-only observer connections

In the existing administrator UI, open **Client API keys**, enter a connection
label under **Create a read-only connection**, and create the key. Copy it once
to trusted server-side Console or CLI configuration; it is never shown again.
If lost, issue a replacement. If exposed or no longer needed, revoke it in the
same list. Key creation configures access; it does not verify that a consumer
is connected. Never put the key in a URL, browser localStorage or frontend code.

An observer sends its key as `Authorization: Bearer <key>` over the existing
approved transport. `GET /observer/v1/snapshot` returns the v1 safe snapshot
and cursor. `POST /observer/v1/replay` accepts `{"cursor": <cursor>}` and
returns allowlisted events, or an explicit `resync_reason` and snapshot. The
POST is a bounded read and does not trigger provider collection or inference.
The complete cursor is opaque to clients and belongs in the request body, not
a URL. `provenance_current: false` means historical event timestamps may be
older than the latest observation; request a new snapshot when exact current
provenance is needed. A historical event is not proof of current availability.
Every request rechecks the key; revoked keys cannot read or replay.

The observer projection excludes credentials, prompts, raw provider/account
payloads, private audit information, quota-pool identifiers and source auth
details. Its field allowlist is identical for current snapshots and replay.
Only the existing listener and transport rules apply; no CORS, stream or new
listener is introduced. Administrator, inference, observer and worker scopes
remain separate. The observer key is not an inference key and vice versa.
Store migration 6 marks all existing client keys as inference keys; older
servers cannot safely read the newer schema. Upgrade the server before issuing
observer keys and do not downlevel the store.
Request audit/trace export is diagnostics, not a settlement ledger. CLI
status UX (#182) is independent of Console delivery and retains JSON/pipe/
CI/unknown/no-color behavior.

#### Look up one retained routing decision

An administrator can issue a **new** key through `POST /control/clients` with
`{"label":"Route diagnostics","role":"observer","observe_route_client_id":"<inference-client-id>"}`.
The named inference client must be active. This authorizes historical access
to that client's retained routing projections only; it does not grant access
to other clients or change existing keys. Revoke the observer key to stop its
reads or revoke the source inference client to stop all reads of its decisions.
For refusal projections, Router rechecks the candidate's current local model
binding and source-client/administrator authorization. If visibility cannot be
established, it returns a generic refusal without candidate details.
The administrator-only issuance response and client list show
`observe_route_client_id` for observers (`null` for snapshot-only keys).
Lookups that have already started can finish. Credentials and private request
inputs are not included in the projection.

Send `POST /observer/v1/decision` with the observer bearer and a JSON body
`{"decision_id":"<exact route.decision_id>"}` (256-byte maximum). The ID comes
from an authenticated `POST /v1/route` response and is not an access token.
The response contains `schema_version: 1`, `decision_id`, `outcome` (`selected`
or `rejected`), `model` (provider/model/variant, or null), a structured `reason`
and `mi_evidence`. On refusal, Router reports one retained closest/excluded
candidate from the route's evaluated candidates or an unambiguous, authorized
and visible gate refusal for the requested model, pin, or profile alias.
Otherwise it reports a route-level reason with no model.
Only input and output token checks expose required and actual values, as
decimal strings when retained. The response has no
execution pin, source IDs, raw receipts, prompts or completions. No listing,
rerouting, provider queries or inference occurs on lookup.
If one resource fails multiple checks, input-context refusal is reported
before output-cap or output-floor refusal; conflicting resource-level values
remain generic.

`mi_evidence.status` is `verified` only when the retained utilization proves
the publication supplied a tighter limit checked against a candidate's requested
token minimum or excluded a relevant candidate at an MI admission gate.
Only then is `publication` returned (`format_version`,
`payload_schema`, `sha256`). `not_used` reflects the recorded decision and
does not require a proof slot. `unverifiable` indicates that use was not
recorded or that the evidence needed to prove it is missing or invalid. Before
returning a verified publication, Router rechecks the source resource binding
and current client/administrator authorization; restricted evidence is
`unverifiable` without its publication reference, not `not_used`.
Changing the active publication does not relabel past decisions.
Receipt verification allows one concurrent proof per observer and two in total.
If busy, lookup returns `503` (`observer_proof_busy`) without a verification claim.

Store migration 7 introduced the empty index and migration 8 adds resource-incarnation
guards; there is no backfill. Router captures completed `/v1/route` decisions only
while at least one active observer grant names the client. A later grant for that
client can read still-retained records. If resource configuration changes while a
route is running, its observer record is conservatively not retained. Removing or
materially rebinding a source resource invalidates decision records tied to its
previous incarnation.
The index holds up to 1,024 decisions across opted-in clients, at most 4 KiB per
record, evicting the oldest by insertion order. Retention is best effort; a
missing, evicted, ambiguous, or out-of-scope ID returns the same `404`. Invalid
or revoked observer credentials return `401`. Snapshot/replay and the separate
originating-client MI verification endpoint are unchanged.

#### Confirm one completed inference

Issue a new observer key with `POST /control/clients` and
`{"label":"Execution diagnostics","role":"observer","observe_execution_client_id":"<inference-client-id>"}`.
Only an active inference client can be named. This key is execution-only and
cannot authenticate to snapshot, replay, or decision endpoints. Use a separate
key for those operations; combining the execution and route grants at issuance
is rejected. Existing observer keys do not gain execution access. Store migration 9 adds the
explicit grant and an index on the existing bounded audit trail.

Console sends `POST /observer/v1/execution` with its observer bearer and
`{"request_id":"<inference response id>"}` (256-byte maximum). The calling
integration forwards the `chatcmpl-…` ID from the Chat Completions response or
SSE chunks. Responses IDs are out of scope and return `400`. No route
decision ID, database access, or administrator credential is needed. A CLI
that does not surface the wire ID needs client-side capture or an integration
that can read the response; the observer cannot discover a request by guessing
its timestamp, model or most recent execution.

The response contains only `schema_version: 1`, `request_id`, and
`executed_target: {resource_id, provider, model, variant}`. It reports the
historical Router dispatch of a completed Chat Completions execution, not the
current binding, an assessment of answer quality, or an attestation of model
weights. Missing, ambiguous, expired,
incomplete and out-of-scope requests return `404`; invalid observer credentials
return `401`. Revoking either key prevents new reads. The lookup inherits audit
retention (including its age check at read time) and never routes, calls a
provider, or returns prompts, outputs, usage or the private audit record.

## Opt-In Strict Non-Paid Client Grants

The administrator explicitly creates a client with
`"authorization": {"strict_no_payg": true}` through the existing Clients
authorization JSON / `POST /control/clients`, or its trusted server configuration.
This does not change any old grant, source class, entitlement enum, alias, price
or quota. Omission/false preserves old serialization/behavior; request model/
metadata cannot override the grant or provide `verified` evidence. All existing
stronger restrictions, including D-039 and `inference_only`, remain independent.

Strict execution requires current source/control evidence for the complete
authorized path, not a subscription label, rate, available quota or account
authentication. No shipped production adapter presently proves that whole-path
property; enabling strict mode is therefore an honest typed refusal for those
sources, not a promise of usable/free execution. Errors identify missing,
unknown/mixed/incomplete, mismatched, future/stale/expired proof or a forbidden
metered mode. Recovery is a supported reviewed control implementation and
current independently accepted source evidence, not silent disabling/fallback,
model-call probes, extra credentials or provider billing/overflow actions.

The internal evidence producer/receiver is not a public endpoint or configurable
verification flag; clients, capability JSON and ordinary worker messages cannot
attest a positive. The optional local source-call receipt producer reports
configured rate/allowance, supported controls, reported/estimated/missing visible
usage, unknown helper/settlement/task totals and local-versus-provider reservation.
The scope is Router admission/observations, not billing or Kernel task-budget
acceptance. Positive fixed-backend synthetic receipts are not production proof.

This is an additive administrator grant shape: upgrade the server before issuing
the strict key. Older readers reject the unknown flag rather than remove its
restriction; do not downgrade a configuration containing it. Frozen OpenAI,
worker, usage, audit and recommendation-v1 fields/operations are unchanged.
New `no_payg_*` typed refusal vocabulary is additive: older consumers must refuse
unknown rejection, not reinterpret it as permission. D-076's scope and any
separate live/billing reception remain explicit; #199/D-063 retirement is untouched.

## One server, four surfaces (D-041)

One server process terminates all public surfaces; there is no separate
administration service:

| Surface | Paths | Identity class |
| --- | --- | --- |
| OpenAI-compatible execution (M03) | `GET /v1/models`, `POST /v1/chat/completions` | inference client (bearer key) |
| Machine-interface control (M08 parity) | `GET /v1/status`, `POST /v1/select`, `POST /v1/simulate` | inference client (bearer key) |
| Liveness (M10; D-028 semantics) | `GET /healthz` | none (liveness only, no data) |
| Control API (this document) | `/control/**` | administrator session (+ CSRF on mutations) |
| Web UI (this document) | `/`, `/admin/**` | administrator session (cookie) |
| Worker endpoint (M05, optional listener) | worker transport (own protocol, not HTTP) | worker (per-device credential) |

The identity classes are separate and never collapsed (D-044): an
inference-client key authorizes nothing under `/control/**` or `/admin/**`
(the UI redirects unauthenticated browsers to the login page; the JSON
API answers `401`), and an administrator session authorizes nothing under
`/v1/**`. Worker pairing redemption is not an HTTP endpoint at all: the
administrator ISSUES the one-time code here, and the code is redeemed
inside the M05 worker protocol's verified-TLS handshake (the D-044 trust
bootstrap is the protocol handshake itself).

The one unauthenticated path is `GET /healthz` (M10, issue #95): the
machine-interface v1 liveness path served with exactly its frozen D-028
semantics — `{"status": "ok"}`, no collector, no store read, no auth
data — so container orchestrators and service managers have an honest
liveness probe. D-045 records that the machine-interface v1 and
execution-surface path sets are disjoint and may share one listener;
liveness reveals nothing beyond "the process is serving".

## First-run state and administrator onboarding

A fresh deployment has NO administrator credential and NO client keys:
every inference request is explicitly unauthenticated (fail closed) and
every web path redirects to forced onboarding. Listener access alone does
not confer first-administrator authority. On the server host, as the OS user
that owns the server data directory, run the following in the same Python
environment as the server (use its actual data directory if non-default):

```sh
python -m scarcity_router.control_server --data-dir /path/to/server-data --issue-bootstrap-claim
```

For the repository's Compose example, run from the repository root while the
service is running, in a private terminal. The command explicitly targets the
same `/data` volume as the running server:

```sh
docker compose -f examples/docker-compose.yml exec scarcity-router python -m scarcity_router.control_server --data-dir /data --issue-bootstrap-claim
```

This local administrative operation prints a random claim once to standard
output, not to server logs or a URL. Run it in a private terminal; do not place
its output in logs, shell history, tickets or other shared channels. It expires
after 15 minutes. On `/admin/onboarding`, enter the claim and a new password;
for the JSON path, send `claim`, `password` and `confirm: true` in the request
body to `POST /control/bootstrap/admin`. Use loopback HTTP only locally, or
verified TLS for remote access. Browser onboarding requires a same-origin POST.

The protected store contains only a hash and expiry, never the claim itself.
Issuing another claim locally invalidates the prior one, allowing recovery from
loss or expiration before an administrator exists. Restart does not extend its
expiry. Claim consumption and first identity insertion commit together; a failed
transaction consumes neither. An already configured administrator cannot be
replaced by issuing or replaying a claim. If the identity committed but the
session response was lost, log in with the chosen password; there is no
unauthenticated reset. Back up and protect the server data directory: OS-level
write access to it is administrative authority.

Onboarding is refused with `409` once an administrator exists; an invalid,
expired or already consumed claim otherwise receives `401`. There is no default
password; the password (minimum 12 characters, explicit confirmation) is
stored only as a PBKDF2-HMAC-SHA256 verifier with a fresh per-instance salt.
Login issues a
random session token (stored only as a SHA-256 hash, fixed-lifetime) in
an `HttpOnly; SameSite=Strict` cookie (`Secure` on TLS); logout deletes
it. Mutations require the per-session CSRF token (derived from the
session token, stored only as a hash) via the `X-Scarcity-CSRF` header or
the `csrf` form field.

## Control API

Machine-interface control endpoints return exactly the frozen
machine-interface v1 envelopes (`{"schema_version": 1, ...}`) and the
closed `invalid_request`/`internal_error` error vocabulary; requests are
parsed with the shared `machine_api` parsers and executed through
`select_from_inputs`/`simulate_from_inputs`. They are therefore
wire-compatible with the M08 remote bridge client
(`scarcity_router.remote`) by construction, and remote operation remains
explicit-failure with no silent local fallback.

### Machine administrator sessions

1. Send `POST /control/session` with JSON `{"password":"<administrator password>"}`
   to the trusted Router over verified HTTPS. On `200 {"status":"ok"}`, retain
   the session cookie in a private, in-memory cookie jar for that origin only.
2. With that cookie, `GET /control/session` returns `200 {"csrf_token":"<opaque value>"}`
   with `Cache-Control: no-store`. This does not renew the session. Do not log
   credentials, cookies, tokens or issued keys, or forward them across redirects.
3. Use the same cookie for `GET /control/client-routes`. For `POST /control/clients`,
   send both the cookie and one `X-Scarcity-CSRF` header containing `csrf_token`.
   Include `label`, `route_resource_id`, `expected_resource` (the selected route's
   `identity`) and `route_revision` from the preview. Never fall back to an
   unscoped request if preview or issuance fails.
4. Send `DELETE /control/session` with the cookie and CSRF header to log out.
   Discard both values on logout or `401` (missing, expired or revoked session).
   Missing or mismatched CSRF on an authenticated JSON mutation yields `403`.
   Stop on failure; obtain a fresh session and preview before trying again.

### Administration endpoints

Administration endpoints (all under `/control/`, administrator session
required, CSRF on mutations):

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/control/bootstrap/admin` | POST | first-run administrator setup (409 afterwards) |
| `/control/session` | POST / GET / DELETE | login / read current session CSRF token / logout |
| `/control/state` | GET | server state summary (counts, versions, quota-safety note) |
| `/control/providers` | GET / POST | list / add provider endpoints (credential stored once, never returned) |
| `/control/providers/{id}` | DELETE | remove endpoint, its credential and unbind its resources |
| `/control/resources` | GET / POST | list (with ladder) / add execution resources |
| `/control/resources/{id}` | DELETE | remove a resource |
| `/control/resources/{id}/enabled` | POST | enable/disable (configuration kept, registry updated) |
| `/control/resources/{id}/connection-test` | POST | quota-free test over real seam data (configuration, worker connection state, the M04 readiness probe); the probe outcome is recorded as the resource's observation; never an inference request |
| `/control/resources/{id}/generation-test` | POST | real generation probe; requires `{"confirm": true}` AND a configured tester |
| `/control/sources/{id}/model-policy` | POST | administrator replaces exact `allowed_models` and may set `capacity_scope_ids` and time-bounded exact-model `context_evidence`; clears inactive legacy `allowed_tracks` after explicit grant |

| `/control/aliases` | GET | list routing aliases |
| `/control/aliases/{alias}` | PUT / DELETE | bind/unbind an alias to an EXISTING task profile (D-042) |
| `/control/clients` | GET / POST | list clients / issue a key (plaintext returned exactly once) |
| `/control/client-routes` | GET | preview registered resource identities, route revisions and administrator refusals for scoped issuance |
| `/control/clients/{id}` | DELETE | revoke a key (effective immediately, no redeployment) |
| `/control/clients/cleanup` | POST | permanently remove selected revoked records (see below) |
| `/control/workers` | GET | list worker devices (M05 pairing store) with real connection state |
| `/control/workers/pairing-codes` | POST | issue a one-time pairing code (shown once; redeemed over the M05 protocol handshake) |
| `/control/workers/{id}` | DELETE | revoke a worker identity (closes its live sessions) |
| `/control/workers/{id}/rotate` | POST | rotate the per-device credential (shown once) |
| `/control/diagnostics` | GET | the shared diagnostics report (below) |
| `/control/export` | GET | secret-free configuration export |

The Sources page exposes these actions without requiring direct API calls.
Source counters classify each model in the latest inventory once: routable,
restricted by local adoption policy (disabled adoption, legacy track policy,
or absence from the model allowlist), or discovered/unclassified. These
restrictions do not assert vendor access. Retired models are separate. The
producer does not report per-model error counts: the existing numeric `errors`
field is retained for compatibility and `errors_reported: false` explicitly
means its value is not a measurement. The UI displays "not reported".
Model permission and context attestation are separate explicit actions. Revoking
a model leaves its attestation dormant rather than deleting user state; the page
can remove a dormant attestation explicitly. Existing legacy track policy stays
inactive until the administrator confirms replacement with exact grants. Scope
bindings apply only to telemetry reported by that source's worker, never a
server-local account that happens to have the same provider name.

Client keys are stored only as SHA-256 hashes and compared in constant
time through the M03 `ClientKeyDirectory`; issuing a key returns the
plaintext exactly once and never persists it. Worker pairing codes and
per-device credentials follow a hash-only discipline too — in the M05
worker identity store (salted, peppered SHA-256), which is the ONE
pairing system; the server store keeps no worker pairing state.

### Removing revoked keys

In **Client keys**, check Remove beside each revoked entry, confirm permanent
removal and submit. Alternatively, POST `{"client_ids":["test-a","test-b"],"confirm":true}`
to `/control/clients/cleanup` with the administrator session and CSRF header.
Success returns `{"removed":2}`. Select 1 to 100 distinct IDs (400 otherwise).
An active, missing or already removed ID rejects the entire selection (409).
Refresh before retrying. Remove linked observers first or revoke and include
them with their source; cleanup never revokes or silently changes another key.

This permanently removes the key rows, including labels and authentication
hashes, not a secure wipe of disk or backups. Store schema 10 retains IDs,
revocation and removal times and a SHA-256 fingerprint of each hash to prevent
ID reuse and re-import. Existing authorization configuration, audit records
and receipts remain subject to their normal policies. Already admitted work
may finish under its original ID. Issue a new key with a fresh ID if needed.

## Adapter composition (configuration is the only source)

Execution adapters exist only as the M09 configuration composes them
(`scarcity_router/server_composition.py`): the M04 generic
OpenAI-compatible HTTP adapter is built from each `server_direct_http`
resource's bound provider endpoint (evidence-backed preset via
`adapter_id`, exact origin via `base_url`, credential read through the
store's dispatch-only reader — never from request content), and the M05
worker-bridged adapter from each `worker_bridged` resource's
worker binding plus its declared worker-local adapter id. A
configuration that names an unknown preset, an unparseable origin or an
unknown worker fails closed at save time with a remediation; a resource
whose credential is missing stays honestly unbound (diagnostics report
a remediation, dispatch refuses definitively). The default deployment
composes NOTHING — no adapters, no worker listener — exactly as M03
shipped.

Server-direct availability follows the M01 refresh contract (D-050):
there is no background poller. The execution ingress asks the registry
which resources are due (`refresh_due`) and probes each due
`server_direct_http` resource through the M04 adapter's quota-free
readiness probe (documented health endpoint where evidenced, otherwise a
GET on the preset's documented endpoint path), recording the outcome as
the resource's observation. Server-direct registrations carry a default
300 s polling cadence unless the administrator sets one; the
connection test records its probe result the same way, so the
diagnostics remediation is a real action. A resource that was never
observed stays honestly `available: false` on the acceptance ladder and
is refused with `target_unavailable` at admission. Probes run
synchronously in the request path under the adapter's deadline, so a
resource whose origin drops packets (rather than refusing) can stall
one execution request by up to that deadline once per polling cadence;
a refused or dead origin resolves immediately and is recorded
`unavailable`.

## Durable store (D-041/D-044)

One embedded SQLite-class single-file store
(`server-state.sqlite3` in the server data directory,
`$(XDG_DATA_HOME or ~/.local/share)/scarcity-router/server/` by default;
directory `0o700`, file forced `0o600`) holds: the authoritative
configuration document, the administrator verifier, administrator
sessions, client key hashes, provider credentials (the sole bounded D-044
exception) and the bounded D-043 audit trail. Worker pairing state is
NOT in this store: the M05 worker identity store (`workers.sqlite3`
beside it) is the one pairing system, and the superseded M09-side
`worker_pairings` tables were dropped by the explicit schema version 2
migration (unrelated data untouched; see D-049). Writes are
transactional with `synchronous=FULL` (crash leaves the previous or the
new state, never a partial one). The schema is server-internal and
versioned (`schema_migrations`); migrations are explicit, ordered,
applied in one transaction each, idempotent on reopen, and a future store
version fails closed. No prompt or response content is ever stored.

The configuration document (`server_config.py`) is the SINGLE source of
truth: typed, fail-closed parsing (unknown keys, unsafe ids, wrong
versions rejected), validated on every write (including D-044
router-loop refusal of a router's own origin as a provider endpoint),
persisted in exactly one place, and secret-free by construction —
provider credentials live only in the dedicated store table and are
referenced by provider id, so export and diagnostics need no filtering
to be safe.

## Web UI

Server-rendered standard-library HTML with one inline stylesheet — no
frontend framework, no client-side build, no JavaScript requirement, no
new dependency (D-013 evidence: every flow is a form plus a table;
nothing justifies a framework). Flows in the issue's priority order:
forced first-run onboarding; provider endpoints and credentials
(evidence-backed preset ids); resources with enable/disable, the
acceptance ladder and the quota-free connection test; routing aliases;
client key issuance (one-time reveal) and revocation; worker pairing
administration over the M05 pairing store (one-time code reveal,
listing with real connection state, revocation, credential rotation
with one-time reveal); diagnostics; copyable client configuration
(base URL, alias names, key-referral — never a key itself). All dynamic
values are HTML-escaped; responses carry `Cache-Control: no-store`,
`X-Content-Type-Options: nosniff`, a `default-src 'none'` CSP and
`Referrer-Policy: same-origin` (D-087). Unlike `no-referrer`, this preserves
the actual `Origin` on same-origin HTML form POSTs, so onboarding's exact
non-null origin check works in ordinary browsers. Cross-origin requests send
no `Referer`; same-origin requests may include the source URL's path and
query. Claims, passwords, CSRF tokens and revealed credentials remain in
POST bodies, HTML bodies or protected cookies, never URLs. Exact origin
verification, CSRF checks, claim expiry/one-time use and session security
are unchanged; `Origin: null` is still forbidden for onboarding.

## Diagnostics and `doctor`

One shared implementation (`scarcity_router/diagnostics.py`) serves both
the `/control/diagnostics` endpoint and the additive
`scarcity-router doctor [--json] [--server-data-dir DIR]` CLI command
(realizing the long-deferred D-016 doctor concept). Diagnostics read
stored state only — no collector call, no adapter dispatch and no
inference request is ever made; the report says so explicitly. (The
separate connection-test endpoint above is the quota-free path that may
probe a configured provider's evidenced health endpoint.) Worker rows
show the M05 pairing store's state plus the live worker endpoint's real
connection state (connected now, last authentication stamp); an offline
`doctor` run honestly reports no connection claim.

Every configured resource is reported through the closed acceptance
ladder of issue #94 — `detected`, `authenticated`,
`protocol_compatible`, `available`, `eligible`, `promotion_confirmed` —
computed only from server-held facts (configuration, store presence
flags, registry observations, administrator constraints, paired
workers, registered adapter channels). The first unmet stage carries a
concrete remediation step. `promotion_confirmed` means a recorded
promotion observation covers the evaluation instant; it stays an
observation-level state and is never execution proof (D-039/D-042).
Errors are actionable where possible ("no stored credential: set the
provider credential through the providers page") and reports never
contain credentials, key material or hashes, tokens, prompt/response
content or raw provider payloads. A real generation test exists only as
the separately-confirmed control endpoint above.

## Versioning

The control surface's own shapes are versioned additively (`schema_version`
fields on the configuration document, diagnostics report and export);
the machine-interface control endpoints never drift from frozen
machine-interface v1. Store schema and configuration document versions
are server-internal and migrate explicitly.
