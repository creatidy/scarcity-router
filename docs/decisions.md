# Decision log

This file records durable cross-cutting choices and unresolved decisions. Topic
details remain in their authoritative documents; entries here explain why a
direction was chosen. Dates use UTC.

## Accepted decisions

## Current Security-Review Timing (D-081, 2026-10-25)

D-081 supersedes prospective per-PR Daybreak requirements in D-053 point 9 and
related decisions below (including D-069/D-069A, D-070, D-073, D-076 through
D-080), issue criteria and command/rule mirrors for Scarcity Router only. Ordinary
independent correctness/security review remains mandatory; material security and
data-integrity findings block merge. Daybreak is a final comprehensive frozen-RC
production-release gate, not a PR merge or implementation prerequisite. Earlier
allocations, manual-path requirements and review outcomes remain historical,
not new handoffs; they confer no reused ordinals or generic identity exception.
PR #209 remains owner-paused with its unresolved SQLite transition race.

## Current D-069A And #212 Amendment (2026-10-20)

This amendment supersedes conflicting later historical status in D-069A and D-077
below. D-069A was integrated through #212/PR #213 at
`121ee3fe33b74dc38b2401d22e7aa6df1b124bc9`; it did not authorize its own bootstrap
exception. All #1-20 for #212 are consumed; #20 approval applies only to
`1dcb4a08d9d57d02ed67bf8e7f7d15275c5b3ecf`. Cleanup
`cddcac0d7a475c32eb2d8ad942b4f004c1ea1256` was separately accepted, and #212 was
closed after the canonical merge. No #20 reuse, #21 or transfer.

For #210/PR #211 only, the original native owner source permits maximum11 after
fresh exact source and canonical scope verification. Nine previous outcomes remain
unchanged; #10 is ordinary, #11 is owner-manual security only after #10 passes, and
#12 is prohibited. D-069's default ten remains everywhere else. The native source is
Kilo session `ses_edcee3d47ffedWKe8vBjTUNCG7`, user part
`prt_1408235dd001UMJyvip9N29CFM`, native time1792083637749, full text SHA-256
`3cfe86b95cf3faa7728c90137222966b226a687c24046bfad92d3283c362913b`. The canonical
source correction is recorded at #210 comments #18082/#18085. The old #17258/file-copy
hash omitted two constraints; it is not equal to the complete source. This source
preserves both the pre-bootstrap prohibition and conditional future admission.

The original Router owner-manual Codex observability decision is recorded by native
part `prt_13ca21f3c001W5Szn0yCzs3E89`, native time1792018620227, full text SHA-256
`88587ec09f71a4f4cf74456d35fc93f0cea0560b413fdaa08db8d43f1b845319`; its exact P2
excerpt and canonical attestation are at #210 comment #18085. Only this Router
owner-manual security path may record `RUNTIME_UNOBSERVABLE`, and only when the
official Codex path does not independently expose backend identity. Official
binary/version/provenance, requested-model dispatch, native session/turn/input/output,
context/tool audit, exact refs, structured APPROVE and no blockers remain mandatory.
Never infer `RUNTIME_VERIFIED` from configuration, UI or self-report. Mismatch or
unauthorized substitution is FAIL; any other evidence gap keeps the gate open. No
automatic Daybreak, skipped review, generic identity weakening or cross-delivery
transfer. No raw transcript, persistent receipt hierarchy or deleted local file is
required or recreated.

### D-001 — Recommend, do not proxy

- **Status:** Superseded in part by D-040 (2026-09-19)
- **Date:** 2026-09-01
- **Decision:** The service returns a model recommendation, alternatives and an
  explanation. It does not receive prompts, proxy model traffic, execute work or
  automatically dispatch fallbacks.
- **Reason:** This directly solves quota allocation while sharply reducing
  security exposure and integration coupling.
- **Supersession note (2026-09-19):** The recommendation-only product remains
  the default standalone mode with unchanged semantics. D-040 adds the optional
  execution gateway, which may receive prompts and execute/proxy model traffic
  when explicitly deployed and authorized. Every D-001 obligation that remains
  true for recommendation-only mode — no prompt receipt, no model-traffic
  proxying, no autonomous fallback execution, no orchestrator replacement —
  continues to govern that mode and the recommendation surfaces.

### D-002 — Four independent inputs

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** Capability, task requirement, runtime capacity and user policy
  remain separate domain concepts.
- **Reason:** Quota changes scarcity, not model quality; static mappings cannot
  represent changing subscription headroom.

### D-003 — Normalize at provider edges

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** Small read-only provider adapters emit a shared capacity model.
  Provider parsing is forbidden in the selector and public interfaces.
- **Reason:** Provider drift is expected; it must degrade one adapter rather
  than destabilize the core.

### D-004 — Consider every relevant quota window

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** Effective headroom uses the most constrained relevant validated
  window, never the most optimistic one. Unknown semantics remain explicit.
- **Reason:** A 98%-remaining five-hour window can coexist with only 2% weekly
  remaining.

### D-005 — Continuous scarcity with reservations

- **Status:** Accepted concept; parameters to validate in M2
- **Date:** 2026-09-01
- **Decision:** Use a continuous scarcity penalty, initially proposed as
  `(1-r)^2`, while presentation labels and reservation thresholds remain
  configurable. A reserved model remains eligible for sufficiently high-level
  work.
- **Reason:** Avoid discontinuous routing at arbitrary percentage boundaries and
  preserve premium capacity without declaring it unavailable.

### D-006 — Multidimensional capability, narrow catalog

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** Capability uses domain dimensions plus hard properties; no
  global model tier. The initial catalog covers only the five real model
  families/configurations in scope and carries provenance/confidence.
- **Reason:** Suitability is domain-specific and ratings are curated judgments,
  not quota measurements or universal scientific rankings.

### D-007 — CLI, REST and MCP share one core

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** CLI is first; REST becomes the generic machine contract; MCP is
  a thin adapter, preferably stdio locally. Business logic remains in one core.
- **Reason:** Clients vary, while selection semantics must not.

### D-008 — Initial providers and roadmap order

- **Status:** Superseded by D-017 (2026-09-05)
- **Date:** 2026-09-01
- **Decision:** The superseded v0.1 scope explored OpenAI/Codex, Z.ai Coding
  Plan and local Ollama. Claude was to be evaluated next only after a
  security/maintenance review.
- **Reason:** Solve the owner's workflow before pursuing provider breadth.

### D-009 — Security defaults

- **Status:** Accepted; extended by D-044 (2026-09-19)
- **Date:** 2026-09-01
- **Decision:** Reuse existing local authentication read-only, never expose
  credentials, validate HTTPS and exact hosts before Authorization, and bind
  REST to `127.0.0.1` by default.
- **Reason:** Subscription credentials are the principal sensitive asset.
- **Extension note (2026-09-19):** All D-009 defaults remain in force for every
  recommendation-only surface and collector. D-044 is the explicit security
  decision required for the execution-gateway server component's new network
  exposure, credential storage and listener defaults.

### D-010 — Licensing

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** License the project under Apache License 2.0. Preserve notices
  for any substantially adapted third-party MIT code.
- **Reason:** Permissive commercial integration plus an explicit patent grant.
  MPL-2.0 remains an alternative only after a deliberate policy change; AGPL is
  not the default.

### D-011 — Repository hosting

- **Status:** Accepted (revised in place 2026-09-07, replacing the initial
  2026-09-01 hosting choice)
- **Date:** 2026-09-07
- **Decision:** Forgejo is canonical.

  Canonical repository:
  https://forgejo.creatidy.com/BioMedical-IT/scarcity-router

  GitHub:
  https://github.com/creatidy/scarcity-router

  GitHub is an automatic secondary mirror.

  Issues, PRs, reviews, agent workflow and branch integration are canonical
  on Forgejo.

  develop is the integration branch.

  main is outside ordinary agent PR flow.
- **Reason:** Forgejo provides the more effective day-to-day development
  workflow for the owner, while GitHub remains valuable as a public/read-only
  mirror and for integrations that only support GitHub.

### D-012 — Name remains provisional

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** `Scarcity Router`/`model-broker` is a working label only. Perform a
  GitHub, package registry, domain and general collision search before release.
- **Reason:** Implementation value precedes branding; the final name should be
  memorable and searchable rather than another generic router name.

### D-013 — Likely stack is guidance, not architecture

- **Status:** Accepted
- **Date:** 2026-09-01
- **Decision:** Python 3.12+, `uv`, `pytest`, typed models, a small CLI/HTTP layer
  and official MCP SDK are the likely stack. Each dependency still needs to
  justify itself at implementation time.
- **Reason:** The work is modest I/O, schemas and deterministic policy; a large
  framework chain would weaken the intended stable control point.

### D-014 — Portable model policy artifact

- **Status:** Accepted
- **Date:** 2026-09-03
- **Decision:** Keep the canonical portable model policy as machine-readable
  [`model-policy.json`](../model-policy.json) at the repository root. It records
  non-exclusive descriptive model classes, capability vocabulary, task-profile
  relationships and dated owner workflow exemplars.
- **Reason:** Other repositories can consume one stable JSON artifact without
  parsing Markdown, while the selector still evaluates explicit capability
  minima, hard constraints, runtime capacity and scarcity/reservation policy
  independently.
- **Boundary:** Classes are not rankings and do not participate directly in
  eligibility. `translation_multilingual` is a first-class capability
  dimension; a dedicated orchestration/long-context quality dimension remains
  deferred. Numeric ratings and profile minima remain an M2 calibration task.

### D-015 — Bounded multi-agent orchestration

- **Status:** Accepted; repository command delivery defaults superseded by D-069
- **Date:** 2026-09-05
- **Observed failure:** An unbounded review/fix feedback loop allowed an
  independent reviewer and implementation worker to keep expanding the work.
- **Why dangerous:** It consumes unbounded time, expands scope, grows
  complexity, invalidates moving-head reviews and lets a reviewer optimize
  correctness without an explicit cost function.
- **Decision:** Every multi-agent or orchestrated task must declare an explicit
  execution budget, review limits, frozen scope/threat model and stop
  conditions before workers start. The default lifecycle is implementation,
  independent review, at most one remediation, narrowly scoped final
  verification and a human merge gate. Findings are `MERGE_BLOCKER` or
  `DEFER`; only blockers can trigger remediation. Worker and reviewer retries
  are independently bounded at one by default, and a retry only recovers a
  stalled or interrupted session rather than restarting the task or review.
- **Escalation:** Exhaustion of either retry budget, stalled progress after its
  retry budget or a complexity-budget breach stops orchestration and escalates
  to a human.
  Workers, reviewers and orchestrators never merge automatically.
- **Supersession:** D-069 replaces only repository issue-delivery review/merge
  defaults with the owner-authorized Model Intelligence command workflow. The
  portable model artifact and general non-delivery defaults remain unchanged.

### D-016 — Provisional module status surface

- **Status:** Superseded by D-017 (2026-09-05)
- **Date:** 2026-09-05
- **Decision:** The historical three-provider status experiment used
  `uv run python -m scarcity_router status`, one caller-created observation
  timestamp and safe human/JSON output. It is retained only as context for the
  superseding two-provider status surface.
- **Reason:** This provides one useful local read-only status surface without
  choosing package metadata or a final executable name under U-008 and without
  adding a CLI, provider or configuration framework.
- **Boundary:** This was not REST, MCP, selection, caching or model execution.
- **M1 audit:** A separate `doctor` command is not an M1 blocker now that
  supported discovery/configuration validation and normalized diagnostics are
  visible through `status`. A richer doctor surface is deferred unless normal
  use demonstrates a concrete diagnostic gap.

### D-017 — Local Ollama support removed

- **Status:** Superseded by D-040 (2026-09-19)
- **Date:** 2026-09-05
- **Supersedes:** D-008's three-provider scope, D-016's three-provider status
  surface, the local-runtime portion of U-002, U-003's three-provider
  timestamp boundary, and U-005's local inspection/transport decisions.
- **Decision:** Remove Ollama and local-model support from Scarcity Router
  completely. The initial supported environment is OpenAI subscription capacity
  plus Z.ai Coding Plan subscription capacity. There is no supported mechanism
  to discover, query, configure, select or recommend a local model.
- **Reason:** The owner's workflow demonstrated unacceptable local runtime
  operational instability and system interference. Maintaining that provider
  class added complexity without sufficient practical value.
- **Contract effect:** Schema v2 removes `LocalRuntime`,
  `CapacitySnapshot.local_runtime`, their serialization and their diagnostics.
  The status application contains exactly the `openai` and `zai` collectors and
  requires no local-model configuration.
- **M1 effect:** M1 remains **NOT YET PASS**. The remaining blocker is usable
  current OpenAI subscription-capacity windows in the owner's supported
  environment. Any future restoration requires a new explicit product decision.
- **Supersession note (2026-09-19):** D-040 is that explicit product decision:
  Ollama and local inference return as *execution resources* of the optional
  execution gateway (server-direct HTTP when network-accessible, worker-bridged
  when localhost-only). The D-017 removal rationale — local-runtime operational
  instability and system interference — remains a design input for the
  gateway's isolation, health handling and honest unknown states; it is not
  evidence against restoration, and it never re-enters the *recommendation*
  collector set on its own.

### D-018 — Bounded provider-managed OpenAI auth recovery

- **Status:** Accepted (owner-approved product/security decision, 2026-09-05)
- **Date:** 2026-09-05
- **Observed failure:** The installed Codex app-server answers
  `account/rateLimits/read` with its JSON-RPC internal error `-32603` when the
  provider-managed auth token it holds is stale, while account metadata stays
  visible. A single official `account/read` request with
  `{"refreshToken": true}` (the installed protocol generation's documented
  managed-auth refresh) restored live quota reads (see
  `docs/poc-evidence.md`, 2026-09-05).
- **Decision:** The OpenAI collector may request one provider-managed
  authentication refresh as a bounded recovery mechanism, exactly when:
  - `initialize` succeeded;
  - the request phase is exactly `account/rateLimits/read`;
  - the matching response is a structurally valid JSON-RPC error whose
    numeric code is exactly `-32603` (error message text is never read);
  and the sequence is exactly: one `account/read` with `refreshToken: true`
  (new request id), then one `account/rateLimits/read` retry (new request id),
  inside the same bounded app-server session and deadline. No loops, no
  backoff, no retry framework.
- **Security boundary:** The token remains entirely provider-managed. Scarcity
  Router never receives, reads, copies, serializes, logs or stores a token;
  the refresh response's account payload is consumed only as protocol framing
  and never interpreted or retained. No login, logout, account change, browser
  inspection, direct auth endpoint or custom credential storage is introduced.
- **Recovery oracle:** A successful `account/read(refreshToken=true)` response
  is not proof that the token renewed (the installed response shape does not
  expose the refresh outcome); the successful subsequent rate-limits retry is
  the only proof of effective recovery. If the refresh request or the retry
  returns a protocol error, the collector fails closed to the existing safe
  `unknown`/`telemetry_unknown` snapshot. The initial rate-limits read remains
  non-mutating, so healthy status calls never refresh.
- **Amendment (2026-09-20, issue #101 audit):** the `auth_required` snapshot
  status and the `telemetry_auth_required` eligibility reason are deliberately
  left UNREACHABLE on this surface. Source audit of pinned codex 0.154.0
  (`codex-rs/app-server/src/error_code.rs`,
  `request_processors/account_processor.rs`): every `account/rateLimits/read`
  backend failure — expired-token 401 and outage alike — is flattened into
  the generic internal error `-32603` with the cause only in the free-text
  message; the JSON-RPC `data` member is always absent; the `account/read`
  refresh outcome is discarded by its handler and never surfaces as an
  error. A failed bounded refresh/retry therefore does not prove an
  authentication condition, and free-text error parsing is forbidden by the
  security contract. Mislabeling a backend outage as auth-required would send
  operators into pointless device-auth re-logins. The vocabulary becomes
  reachable only if a future codex generation exposes a bounded, structured,
  non-secret auth-failure signal (for example typed error data or a dedicated
  error code).
- **Boundary:** This is an explicit narrow exception to the previous purely
  read-only M1 collector wording (D-003/D-009 wording and the security doc's
  collector-mutation invariant are amended accordingly). Scarcity Router is
  not a credential manager; it triggers the official managed-auth flow of the
  provider's own installed app-server and inspects nothing.

### D-019 — Codex response-generation compatibility and window coverage

- **Status:** Accepted; amended 2026-09-05 by the post-review remediation
  below
- **Date:** 2026-09-05
- **Supersedes:** U-010's window-coverage clause ("a main snapshot missing
  either expected window kind never reports `ok`") and U-011's rule that the
  `ordinaryUsageAllowed` permission member governs every live response.
- **Decision:**
  - **Two generations.** The adapter explicitly supports both evidenced
    response generations: the current upstream generation whose envelope
    carries `ordinaryUsageAllowed` (explicit `true` required for ordinary
    usage; `false`/null blocked), and the installed supported generation
    (`codex-cli 0.151.0-alpha.7.2`) whose envelope predates the member. For
    the legacy generation the permission member is never manufactured;
    permission is evaluated from the evidenced legacy blocker contract:
    explicit `spendControlReached == true` blocks, any validated non-null
    `rateLimitReachedType` blocks, and an exhausted `individualLimit`
    (`remainingPercent == 0`) blocks. A non-null `rateLimitUpsell` blocks in
    either generation.
  - **Window coverage is evidence-based.** A provider may legitimately omit
    a quota window. A validated, unblocked main snapshot with at least one
    window whose percentage pair is usable is healthy even when the other
    expected window kind is absent. The absent window is simply absent —
    never synthesized, never guessed at. A snapshot with no window anywhere
    remains insufficient evidence (`unknown`), as does a snapshot whose
    windows all lack usable pairs. Duplicate known periods and malformed
    windows still fail closed.
- **Reason:** Live post-refresh responses from the installed binary (see
  `docs/poc-evidence.md`, 2026-09-05) carry additional limit buckets and may
  supply one main window; the previous structural coverage rule turned honest
  provider evidence into fabricated ignorance.
- **Boundary:** Adapter-edge semantics under the frozen v2 contract. No new
  v2 fields or diagnostics; additional-bucket semantics are unchanged.
- **Amendment (2026-09-05, single post-review remediation):** the original
  wording kept the U-010 coupling that turned validated-but-unrepresented
  supplemental state into withheld quota pairs. That interpretation was
  incorrect and is corrected under the explicit principle:

  > Provider telemetry that v2 does not yet expose must not invalidate
  > independently validated quota facts that v2 can represent.

  Specifically: a valid `CreditsSnapshot` is validated-but-unrepresented
  supplemental availability telemetry (Codex evaluates credit availability
  alongside, never instead of, the quota percentages) and neither blocks nor
  withholds pairs; a present non-exhausted `individualLimit`
  (`remainingPercent > 0`) is an independently represented spend-control
  state that does not invalidate ordinary quota percentages, while
  `remainingPercent == 0` remains an explicit blocker; the mere presence of
  additional `rateLimitsByLimitId` buckets — the provider's explicit
  multi-bucket view — is real capacity evidence that neither degrades the
  snapshot nor erases main pairs (their windows keep the safe
  `<limitId>:<slot>` identities, and explicit blockers inside a bucket stay
  conservative); and missing/null `spendControlReached` means that one
  optional blocker signal is unavailable — it does not erase otherwise
  validated percentage pairs in the main snapshot or in any bucket.
  `status` describes the quality of the provider observation, not a scarcity
  score; M2 will own candidate-to-bucket applicability while M1 owns honest
  observation. Validation strictness is unchanged: malformed credits,
  spend-control limits, buckets and unknown structured fields still fail
  closed, no supplemental values are exposed, and the schema stays v2.

### D-020 — M2 selector inputs and capacity applicability

- **Status:** Accepted
- **Date:** 2026-09-05
- **Decision:** M2 freezes the selector input contracts before any selector
  implementation:
  - **TaskRequirement** has exactly four parts: task level (`L0`–`L5`, not a
    capability score and never a source of capability minima), explicit
    per-dimension capability minima, typed hard constraints and single-place
    profile expansion (shape frozen in `docs/capability-model.md`).
  - **Capability ratings** use the frozen ordinal scale `1..5` with missing or
    unknown represented separately (`UNKNOWN_CAPABILITY`); `0 = unknown` is
    forbidden. Dimensions are never averaged. Whether unknown capability may
    proceed is explicit policy, never silent.
  - **Hard constraints** use the frozen nine-member vocabulary
    (`minimum_input_context_tokens`, `minimum_output_tokens`,
    `requires_tool_use`, `requires_vision`, `requires_reasoning_mode`,
    `required_provider`, `required_model`, `required_variant`,
    `privacy_constraint`). Contradictions fail validation; there is no
    local/cloud constraint after D-017 and no free-form constraint framework.
  - **Model catalog entries** carry stable provider/model/variant identity
    separate from display names, quota buckets, provider aliases and model
    class; supported hard properties; context/output allowances;
    per-dimension ratings with provenance (source, source version/date,
    assessment date, confidence, rationale); an explicit reviewable
    human-override record; and capacity bindings. The initial catalog covers
    only GPT-5.6 Luna, GPT-5.6 Sol, GLM-5.3 and GLM-5.3-Flash.
  - **Capacity applicability.** M2 requires a provider-independent
    `capacity scope` concept: `(provider, scope_id)` identifies one
    normalized capacity scope, and a catalog model binds to one or more
    scopes whose consumption all participate in capacity/scarcity
    evaluation. No optimistic single-scope selection.
  - **Schema consequence.** The v2 `window_id` is diagnostic and cannot
    legally serve as a semantic scope identifier, so the first M2
    implementation prerequisite (slice M2a) is a new normalized
    capacity-contract version adding an explicit semantic capacity-scope
    identifier (expected direction: `CapacityWindow.scope_id`, safe string or
    explicitly absent/unknown). Selector implementation must not begin before
    it exists.
  - **Scarcity aggregation invariants** are frozen in
    `docs/selection-policy.md`: only applicable scopes participate, all
    relevant windows within an applicable scope participate, the most
    restrictive result governs under `balanced`, and unknown applicability is
    explicit. The penalty formula and label thresholds remain deliberately
    unfrozen until scenario calibration (U-007).
- **Reason:** M1 proved a provider may expose multiple independent or shared
  capacity buckets (`rateLimitsByLimitId`), and consumers must not infer
  semantics from diagnostic `window_id` strings. Applicability must be
  explicit normalized data, never guessed from identifiers.
- **Boundary:** This decision freezes contract shapes and sequencing only.
  It populates no ratings, implements no schema v3, changes no production
  capacity class and adds no selector code. Exact ratings and profile minima
  remain U-006/M2c; scarcity parameters remain U-007.

### D-021 — M2 evidence, policy and replenishment precedence

- **Status:** Accepted
- **Date:** 2026-09-05
- **Decision:**
  - **Deterministic precedence.** (1) Explicit configured user policy is
    hard: a configured blackout excludes a candidate for eligibility even
    when provider quota is healthy, reports `policy_blocked` (never
    `unavailable`) and never rewrites provider telemetry. (2) Successful
    direct normalized account capacity is authoritative for current quota; a
    public status page never rewrites its percentages. (3) A provider-native
    failure/high-traffic state tied to the supported access path may degrade
    or exclude a candidate under explicit policy and never changes model
    capability. (4) Official public service health is advisory: a green page
    never fabricates quota and a red page does not automatically overwrite a
    successful direct account observation; at most it contributes advisory
    degraded confidence unless a later explicit policy says otherwise.
    (5) External performance evidence such as Artificial Analysis influences
    curated catalog assessment only — never live quota, never a blackout
    bypass, never a live routing oracle.
  - **Artificial Analysis boundary.** AA is offline/periodic catalog
    evidence: not runtime capacity, not automatic truth, never called during
    `select()`. A future cached snapshot must carry stable model ID, stable
    creator ID, source/API version, retrieval time, metric identity/version,
    attribution and the human-curated mapping into capability evidence, with
    the API key kept server-side and outside the repository and agent
    prompts. Responses are not stored merely because they are available;
    only fields used by an explicit catalog assessment are retained.
  - **Replenishment.** Reset credits are replenishment opportunities, not
    current capacity. They never enter quota percentages, never pretend quota
    is restored and are never consumed by the broker. The selector input is a
    minimal safe `ReplenishmentState` (`provider`, `kind`, `available_count`,
    `details_known`, optional safely derivable `earliest_expiry`,
    `retrieved_at`). Provider free-text titles/descriptions are not exposed,
    and opaque credit IDs are not required for selection unless a later use
    case proves they are needed.
- **Reason:** M1 established that supplemental provider state must not
  invalidate or impersonate validated quota facts (D-019); selection applies
  the same discipline across policy, telemetry and external evidence classes.
- **Boundary:** Conceptual contracts and precedence only; no AA client, no
  health collector and no replenishment code in the planning change.

### D-022 — Bounded compound recommendation contract

- **Status:** Accepted; amended 2026-09-06 by the post-review remediation
  below
- **Date:** 2026-09-05
- **Decision:** If M2 later recommends more than one model call, the
  recommendation must carry a conceptual `ExecutionBudget` whose numeric
  domain is frozen per field:
  - `max_total_model_calls`: integer `>= 1`;
  - `max_legs`: integer `>= 1`;
  - `max_review_rounds`: integer `>= 0`;
  - `max_remediation_rounds`: integer `>= 0`;
  - `max_retries_per_leg`: integer `>= 0`;
  - `max_wall_clock_minutes`: integer `>= 1`.

  Every value is finite and subject to an implementation-defined, documented
  upper bound; there is no unlimited sentinel, no infinity, no
  `null = unlimited` and no omitted field = unlimited. A compound
  recommendation without a complete valid execution budget is invalid.
  Budget maxima are permissions — hard upper bounds — not requirements:
  zero is a legal value meaning the operation is not permitted by this
  recommendation, never unknown, missing, unlimited or invalid, and a
  prohibited phase is never encoded by an artificial budget of `1`
  (`max_review_rounds = 1` permits a review round up to once; it is not a
  workaround for an unrepresentable zero). Initial structural expectations
  with illustrative budgets: `single` is one solver leg — one call, one leg,
  zero review/remediation/retry maxima, wall clock `>= 1`; `cascade` is a
  first solver plus at most one escalation leg, where the escalation leg is
  a leg, not a review round (two calls, two legs, zero review/remediation
  maxima); `critique` is one solver, one independent critic, at most one
  remediation and at most one narrow final verification when explicitly
  recommended, with positive review/remediation maxima permitted and zero
  legal wherever the plan omits a phase. “Review/fix until clean” is never
  recommended. Expected consumption is aggregated over every planned leg;
  when exact token cost is unknown it is not invented — call counts and
  applicable capacity-scope accounting remain explicit. Scarcity Router
  recommends this envelope; execution and enforcement remain the external
  orchestrator's responsibility.
- **Reason:** This mirrors repository multi-agent governance (D-015) at the
  product boundary, informed by HydraFusion's Copilot CLI Research Preview
  patterns (bounded workflows, independent critique, complete resource
  accounting, explicit escalation, no open-ended review/fix cycle) without
  runtime coupling or imitation of its product surface (see
  `docs/competitive-landscape.md`).
- **Boundary:** Contract freeze only. No archetype or budget implementation
  belongs to the planning change, and compound recommendations remain an
  optional later M2 addition, not a blocker for single-model selection.
- **Amendment (2026-09-06, single post-review remediation):** the original
  wording required every budget value to be a “finite positive bounded
  integer where applicable”, which contradicted the same contract's need to
  express zero reviews, zero remediation rounds and zero retries. Zero is a
  meaningful hard upper bound — the operation is not permitted by this
  recommendation — not unknown, missing, unlimited or invalid. The numeric
  domain is now frozen per field as above: the review, remediation and
  retry maxima have minimum `0`; the call, leg and wall-clock maxima have
  minimum `1`. No other D-022 term changed.

### D-023 — Capacity contract v3 semantic scopes

- **Status:** Accepted
- **Date:** 2026-09-06
- **Supersedes:** the "planned M2a extension" aspect of D-020 only — the
  expected minimal scope direction is now the accepted v3 contract shape.
  D-020's other selector-input freezes are unchanged, and D-020's planning-time
  history is preserved as written.
- **Decision:** The normalized capacity contract is **v3**
  (`docs/capacity-model.md`). The only change from v2 is the addition of
  `CapacityWindow.scope_id`, and this field is the final M2a shape:
  - an optional, safe, provider-local semantic scope identifier
    (`scope_id: str | None`, top-level normalized window data, never inside
    `provider_metadata`);
  - `None` — serialized as an omitted field — means scope applicability is
    unknown; no magic sentinel string exists;
  - `(snapshot.provider, window.scope_id)` identifies one semantic capacity
    scope; the `scope_id` itself is never provider-prefixed;
  - `scope_id` is opaque exact-match identity: consumers may compare it for
    equality but must never split, parse, or infer model/provider/window
    semantics from its spelling; the diagnostic `provider_metadata.window_id`
    keeps its existing shape and remains non-semantic, and consumer/core code
    never derives one identifier from the other;
  - provider mappings: OpenAI windows carry the validated `limitId` —
    `"codex"` for the main `rateLimits` snapshot and the exact mirror, the
    validated map key for each additional `rateLimitsByLimitId` bucket —
    independent of period semantics; `limitName` and `normalModelSlug` are
    validated metadata and never become scope identity. Z.ai windows of
    evidenced known limit types (`TOKENS_LIMIT`, `TIME_LIMIT`) carry the
    adapter-owned `coding_plan` scope, including a known type whose
    `(unit, number)` period is unrecognized; a structurally valid but
    unevidenced provider type keeps `scope_id = None` because applicability
    for that type is not evidenced, and raw type text never becomes a scope;
  - no model-to-scope bindings, no catalog production types, no ratings and
    no selector exist in M2a; binding catalog models to scope identities is
    the M2b slice;
  - version strictness: the production capacity model accepts and constructs
    only `schema_version = 3`; serialized v2 snapshots fail closed exactly
    like any other wrong version, with no compatibility shim and no silent
    upgrade.
- **Reason:** D-020 requires explicit normalized scope applicability before
  any selector implementation and forbids deriving it from the diagnostic
  `window_id`. M1 live evidence (multi-bucket `rateLimitsByLimitId`) shows
  multiple windows — including equal periods — must coexist under distinct
  scopes, and Z.ai's unknown future limit types must not be guessed into an
  evidenced scope.
- **Boundary:** Contract change plus provider scope emission only. Every v2
  invariant is preserved (percentage pairs, canonical UTC timestamps, fixed
  durations, status/diagnostic allowlists, strict provider metadata,
  fail-closed serialized shapes, deterministic serialization). Live
  structural acceptance (2026-09-06) observed both providers at
  `schema_version = 3` / `ok` with per-window semantic scopes and distinct
  additional scopes; only structural facts (window counts, distinct scope
  counts, presence of the public `codex` main scope) were recorded — never
  personal quota values or non-public bucket identifiers. No model prompt was
  issued.

### D-024 — M2b task and model catalog core contracts

- **Status:** Accepted
- **Date:** 2026-09-06
- **Decision:** M2b adds the provider-independent core types for the future
  selector in `scarcity_router/selection_types.py` — frozen dataclasses with
  construction-time validation, `from_dict()`/`to_dict()`, exact serialized
  shapes, deterministic output, round-trip invariants and a dedicated error
  family (`SelectionContractValidationError`, deliberately separate from
  `CapacityValidationError`). The module is pure: standard library only, no
  filesystem, network or environment access, no capacity/provider/status
  changes and no `model-policy.json` loading at runtime.
  - **TaskRequirement stored shape.** A resolved `TaskRequirement` stores
    exactly three parts: `task_level` (validated `L0`–`L5` vocabulary, never a
    capability score and never a source of minima), `capability_minima` and
    `hard_constraints`.
  - **Profile expansion is a construction pathway, not a fourth serialized
    field.** M2c will define the calibrated profile definitions and the single
    authoritative expansion mechanism. M2b deliberately implements no
    profile resolver, because no numeric profile minima are accepted yet
    (`model-policy.json` records `numeric_minima_status =
    deferred_to_m2_calibration` and is unchanged by M2b).
  - **Typed identity.** `ModelRef` replaces the stringly qualified
    required-model form; `ModelIdentity` (`provider`, `model`, `variant`) is
    the stable catalog identity, separate from display names, quota buckets,
    provider aliases and capacity scopes; `CapacityScopeRef` is the exact
    `(provider, scope_id)` identity of the v3 capacity contract (D-023) and
    carries no window kind, no window id and no model data. Identifiers use
    the capacity safe-ID grammar; supported model providers are exactly
    `openai` and `zai` — adding one is an explicit contract/catalog change.
  - **Capability minima.** `CapabilityMinima` is the fixed six-dimension
    object: `None` = no minimum for this task, `1..5` = required minimum.
    Zero, out-of-range values, bools, non-integers and unknown dimensions are
    invalid. Minima are never averaged; no sufficiency scoring exists yet.
  - **Hard constraints.** The frozen nine-member vocabulary with strict typed
    validation (positive token minima, strict booleans, safe
    variant/privacy identifiers) and a validated
    `required_provider` ↔ `required_model.provider` contradiction rule:
    contradictions are validation errors, never heuristically resolved.
    `False` means "not required", never "must not support";
    `privacy_constraint` is a safe opaque policy identifier with no values or
    matching logic yet. Serialization is compact (`None` and false
    `requires_*` are omitted).
  - **Capability provenance.** A known rating (`1..5`) requires complete
    provenance: at least one `EvidenceRef`, a coarse `low|medium|high`
    confidence (no float scores), an assessment date (`YYYY-MM-DD`) and a
    non-empty rationale; a naked rating is invalid. **Unknown catalog
    capability is `rating: null`** — serialized explicitly, never `0`, never
    an omitted dimension — and an unknown assessment serializes exactly
    `{"rating": null}`; partial provenance on an unknown rating is not
    representable. All six dimensions are required in every serialized
    capability vector, so "well-formed unknown" is distinguishable from a
    missing schema dimension; extra dimensions are rejected.
  - **Human overrides.** `HumanOverride` (rating, decided_on, rationale; no
    account identity) **preserves the source rating and evidence**: the
    curated assessment is never mutated or replaced, both source and override
    remain serialized/reviewable, and `effective_rating` is only a derived
    view. An override requires an existing known base rating; original human
    judgment belongs in ordinary evidence (M2c), not the override field.
  - **Capacity bindings.** `ModelCatalogEntry.capacity_bindings`:
    `None` = model-to-scope applicability is **unknown** and must never be
    read as "consumes no subscription quota"; a non-empty tuple of
    `CapacityScopeRef` = known applicability. **The empty binding set is
    invalid** and must never serve as an optimistic "unmetered" state. A
    known binding is the exact `(provider, scope_id)` pair; bindings must be
    unique, serialize deterministically and use the model's own provider —
    **cross-provider bindings are unsupported in the initial contract**
    (no evidenced use case; requires an explicit future decision). M2b
    defines the binding contract only; no real model is bound to a scope yet.
  - **Catalog container.** `ModelCatalog` (`catalog_version >= 1`, UTC
    `updated_on` date, entries) enforces unique model identities, admits an
    empty catalog (the contract precedes the population) and serializes
    entries sorted by `(provider, model, variant)`, independent of insertion
    order. No production `model-catalog.json` artifact is created by M2b.
- **Reason:** D-020 froze the selector input contracts conceptually; M2b
  turns them into validated values so later slices can only construct
  well-formed requirements, assessments and catalog entries. Provenance and
  explicit unknown states are enforced at construction because a numeric
  rating must never exist without reviewable evidence, and unknown capability
  or unknown applicability must never silently degrade into zero, false or
  "unmetered".
- **Boundary:** Types, validation and deterministic serialization only.
  M2b adds no actual catalog entries, no capability numeric ratings, no
  profile numeric minima, no profile resolver, no sufficiency function, no
  candidate filtering, no scarcity, no reservations, no selection and no
  provider/runtime changes. Populating reviewed ratings, minima and capacity
  bindings for Luna, Sol, GLM-5.3 and GLM-5.3-Flash is the M2c slice (U-006).

### D-025 — Initial capability and task-profile calibration

- **Status:** Accepted
- **Date:** 2026-09-06
- **Resolves:** U-006. U-007 (scarcity parameters) remains open for M2d.
- **Decision:** M2c populates the first accepted content for the frozen
  M2b contracts (D-024), curated by the owner's accepted workflow-role
  calibration and verified against one bounded external evidence pass
  (2026-09-06):
  - **Four-model scope.** The catalog artifact `model-catalog.json`
    (`catalog_version = 1`, `updated_on = 2026-09-06`) contains exactly four
    routing identities: `openai/gpt-5.6-luna/max`, `openai/gpt-5.6-sol/high`,
    `zai/glm-5.3/max` and `zai/glm-5.3-flash/max`. Reasoning effort is part
    of the variant identity, never merged into the model name, and model
    classes are never identities. Catalog expansion is a future explicit
    decision.
  - **Capability calibration.** The accepted rating matrix (frozen 1..5
    scale, routing suitability in the owner's workflow) is: Luna
    4/4/3/5/5/4; Sol 5/5/5/5/5/5; GLM-5.3 5/5/4/4/5/4; GLM-5.3-Flash
    4/4/3/4/5/4 (dimension order: reasoning, coding,
    scientific_methodological, writing_editorial, tool_use,
    translation_multilingual). Sol's broad 5s are intentional — scarcity
    policy owns preservation of premium capacity, not artificially lowered
    capability. Every known rating carries at least one `EvidenceRef`, a
    coarse confidence, `assessed_on = 2026-09-06` and a rationale; ratings
    are not averaged, not percentile scores and never derived mechanically
    from one benchmark.
  - **No HumanOverride for initial curation.** These are the original
    curated ratings; `human_override` is absent everywhere. The owner's
    role judgment is recorded as ordinary owner-observation evidence
    (`accepted_workflow_role_calibration_2026-09-06`, containing no
    personal quota values or account identity).
  - **Evidence hierarchy.** (1) first-party OpenAI model documentation;
    (2) first-party Z.ai/ZCode model documentation; (3) Artificial Analysis
    as independent comparative evidence only; (4) owner observation for
    workflow-specific judgment. AA evidence is never mapped mechanically
    onto the internal scale and is never a live routing oracle (D-021).
    EvidenceRef identifiers record canonical source URLs; the evidence pass
    was a single bounded pass over first-party OpenAI, first-party Z.ai/ZCode
    and Artificial Analysis documentation pages only, with no benchmark
    archaeology and no recursive research.
  - **Hard properties.** Luna/Sol: input context 1,050,000, output 128,000,
    tools/vision/reasoning mode all known true. GLM-5.3: input 1,000,000,
    output 128,000, tools true, reasoning mode true and vision **known
    false** — an evidenced negative fact from the first-party GLM-5.3 model
    guide (`https://docs.z.ai/guides/llm/glm-5.3`), which states GLM-5.3
    currently supports **text-only inputs** for GLM Coding Plan users; it is
    not inferred from Flash being multimodal, and a known negative serializes
    explicitly (`"supports_vision": false`), never as an omitted unknown.
    GLM-5.3-Flash: input 1,000,000, output 128,000, tools/vision/reasoning
    mode known true — always-on thinking with recommended
    `reasoning_effort: max` is first-party documented
    (`https://docs.z.ai/guides/vlm/glm-5.3-flash`). Both GLM output
    allowances are explicit first-party model/Coding Plan documentation
    (128K maximum output), not copied from a local ZCode UI setting and not
    carried over from an older GLM generation. No `model_version`
    string is invented; `model_version_date` records evidenced dates
    (GPT-5.6 family GA 2026-07-09 after the 2026-06-26 Sol preview; GLM-5.3
    announcement 2026-08-14, with Z.ai's release-notes entry labeled
    2026-08-18; GLM-5.3-Flash 2026-08-26).
  - **Capacity bindings.** Each OpenAI entry binds to exactly
    `openai/codex`; each Z.ai entry binds to exactly `zai/coding_plan`
    (M2a v3 scope identities). No entry keeps unknown applicability
    (`capacity_bindings = None`) and no entry has an empty binding set.
    Absence of an additional OpenAI binding is deliberate: the additional
    live bucket observed in M1 may be a provider-specific reserve/alternate
    route, and no evidence shows Luna or Sol necessarily consumes it. No
    private/non-public live scope identifier is recorded, and no binding is
    inferred from `window_id`, `limitName` or `normalModelSlug`.
  - **Calibrated task profiles.** All eight formal profile IDs keep their
    descriptive entries and gain exactly one selector-facing numeric
    definition, `calibrated_requirement`, in `model-policy.json`
    (`schema_version` stays 1; `policy_version` 3 → 4;
    `numeric_minima_included = true`;
    `numeric_minima_status = calibrated_m2c`): mechanical L0
    (tool_use ≥ 2, writing_editorial ≥ 2); routine_coding L1
    (reasoning ≥ 2, coding ≥ 3, tool_use ≥ 3, requires_tool_use);
    deep_coding L3 (reasoning ≥ 4, coding ≥ 5, tool_use ≥ 4,
    requires_tool_use + requires_reasoning_mode); scientific_review L4
    (reasoning ≥ 4, scientific_methodological ≥ 5, writing_editorial ≥ 4,
    requires_reasoning_mode); editorial L2 (reasoning ≥ 3,
    writing_editorial ≥ 5); general_reasoning L2 (reasoning ≥ 4,
    writing_editorial ≥ 3); orchestration L3 (reasoning ≥ 4,
    writing_editorial ≥ 5, tool_use ≥ 5, requires_tool_use +
    requires_reasoning_mode); translation L4 (writing_editorial ≥ 4,
    translation_multilingual ≥ 5) — deliberately L4 because the initial
    profile means publication-quality translation, not casual translation.
  - **Profile expansion mechanism.** `TaskProfileDefinition` (safe profile
    ID + typed stored requirement; no model/provider/class affinity fields)
    and `TaskProfileCatalog` (unique IDs, deterministic serialization,
    exact lookup) live in `scarcity_router/selection_types.py` next to the
    M2b types. `resolve(profile_id)` is the only production profile
    resolver: a pure expansion returning the calibrated stored
    `TaskRequirement` — no capability inference, no model lookup, no
    scarcity, no filesystem access (the caller provides typed data) and no
    merge with explicit task inputs, which belongs to later selector input
    assembly.
  - **Capability-only scenario expectations.** Tests prove the calibration
    expresses the intended routing distinctions: mechanical,
    routine_coding and general_reasoning admit all four models;
    deep_coding admits Sol and GLM-5.3 (GLM-5.3 substitutes for Sol on
    deep technical work); scientific_review and translation admit only
    Sol; editorial and orchestration admit Luna and Sol (Luna is a viable
    orchestration/editorial model); Flash stays a real professional-
    capability model rather than an L0 toy. These are capability-only
    expectations, not selector decisions; no scarcity or select logic
    exists in M2c.
- **Reason:** M2b built validated contracts but deliberately populated no
  values; routing quality depends on curated, provenance-bearing content
  that a human can review and change deliberately. The calibration encodes
  the owner's accepted role structure — Sol as protected specialist, GLM-5.3
  as technical peer to Sol, Luna as orchestration/editorial workhorse,
  Flash as capable execution generalist — while keeping capability strictly
  separate from scarcity.
- **Boundary:** Catalog/policy content, the two profile core types and
  calibration tests only. No scarcity penalty, labels, reservations,
  capacity aggregation, provider health, replenishment, AA client, selector,
  ranking, simulation, REST/MCP, new providers or additional models. No
  changes to `capacity.py`, provider adapters or `status.py`.

### D-026 — Scarcity and resource-policy primitives

- **Status:** Accepted
- **Date:** 2026-09-06
- **Resolves:** U-007. Finalizes the M2 parameters of D-005; D-005's history
  is preserved as written.
- **Decision:** M2d implements the frozen scarcity and resource-policy
  primitives in `scarcity_router/scarcity.py` and `scarcity_router/policy.py`
  — pure, standard-library-only modules with no filesystem, network,
  environment, subprocess, clock or provider access; callers supply every
  observation and every timezone-aware evaluation instant explicitly. M2d
  does not choose a model, rank candidates or implement `select`.
  - **Continuous penalty accepted.** The D-005 proposal `(1-r)^2` is accepted
    exactly, in integer form: `penalty_units = (100 - remaining_percent)^2`
    on scale `SCARCITY_PENALTY_SCALE = 10000` (normalized penalty =
    `penalty_units / 10000`). Ranking uses the integer units, never floats.
    The penalty contains no linear or logarithmic term, no reset proximity,
    no provider price, no capability score, no model prestige and no
    provider preference; it answers only "how constrained is this applicable
    current subscription capacity".
  - **Explanatory labels frozen** (explanation only, never ranking input):
    `remaining >= 80 → plentiful`, `>= 50 → normal`, `>= 20 → scarce`,
    `>= 1 → critical`, `== 0 → unavailable`; `unknown` is never produced
    from a number and represents insufficient trustworthy capacity
    information. Two candidates labelled `scarce` may still have different
    penalties.
  - **Applicability.** Only explicit catalog `capacity_bindings` participate;
    a binding is the exact `CapacityScopeRef` `(provider, scope_id)`.
    Applicability is never inferred from `window_id`, `limitName`,
    `normalModelSlug`, model names or provider aliases.
    `capacity_bindings = None` is unknown applicability and yields an
    unknown assessment — never a guessed scope. At most one
    `CapacitySnapshot` per provider is accepted per assessment; duplicates
    fail typed validation.
  - **Aggregation.** Every window of every bound scope carrying a usable
    percentage pair participates, including provider-normalized `time`
    windows and unknown-kind windows — the resource is never reinterpreted.
    The most restrictive governs: `aggregate_penalty_units = max(window
    penalties)`, equivalently `effective_remaining_percent = min(remaining
    values)`; the label comes from the effective remaining, never an
    average. Unrelated scopes never participate even at 0%. Governing-window
    evidence is explanation-only (scope, resource, kind, remaining, optional
    diagnostic `window_id`; never parsed) and ties are broken by a stable
    canonical key over normalized fields (`provider, scope_id, resource,
    kind, window_id-or-empty`), independent of input order.
  - **Explicit exhaustion versus telemetry unknown.** Any known applicable
    window at `remaining_percent == 0` makes current capacity explicitly
    exhausted: `state = unavailable`, penalty `10000`, effective remaining
    `0` — even when another bound scope is unknown. Otherwise the
    assessment is `unknown` (no numeric penalty, no effective remaining, no
    governing evidence — unknown is incomparable to numeric scarcity, with
    no sentinel such as 0, 10000 or -1) whenever any bound scope cannot be
    completely assessed: missing provider snapshot, unknown binding, a
    snapshot whose status is not `ok`, no matching window for a bound scope,
    or an applicable window without a percentage pair. A non-`ok` snapshot
    status (`unavailable`, `auth_required`, `unsupported`, `schema_changed`,
    `unknown`) means telemetry is not trustworthy; it never means quota
    remaining is 0 and never produces `unavailable` scarcity. No
    staleness-age threshold exists in M2d: acquisition is synchronous and
    fresh-on-demand, and any future caching requires an explicit later
    decision.
  - **Unknown-capacity policy.** Exactly two modes: `degraded` (an
    unknown-capacity candidate may remain conditionally usable with
    `degraded = true`, no numeric penalty; a known sufficient candidate must
    rank ahead) and `strict` (unknown capacity is blocked). Known
    `unavailable` is blocked in both modes; known nonzero capacity is
    eligible in both, subject to other policy.
  - **Reservations target capacity scopes.** A `ReservationRule` targets a
    `CapacityScopeRef`, never a model name: Luna and Sol share
    `openai/codex` and GLM-5.3 and GLM-5.3-Flash share `zai/coding_plan`,
    so a model-specific reservation would incorrectly imply independent
    quota. `resource` must be a known normalized resource (`tokens`/`time`),
    `kind` a known window kind (`five_hour`/`weekly`), the threshold an
    integer 1..100 and `minimum_task_level` one of `L0`–`L5`. The trigger
    boundary is strict: trigger iff `remaining_percent < when_remaining_below`
    (remaining 20 at threshold 20 does not trigger; 19 does). When
    triggered, use is blocked below the minimum task level and permitted at
    or above it. A reservation never creates capacity and cannot override
    explicit exhaustion. If the target window cannot be identified or lacks
    usable percentage evidence, the reservation evaluation is explicitly
    unknown, never silently not-triggered.
  - **Blackouts.** `WeeklyBlackoutRule`s are user policy with a required
    supported-provider target (optional exact model; optional exact variant
    requiring its model; exact-identity matching, no wildcards), an IANA
    time zone validated through the standard-library `zoneinfo`, a
    duplicate-free weekday list (`mon`–`sun`, canonically ordered), strict
    24-hour `HH:MM` local times and half-open `[start, end)` semantics:
    exactly at start is blocked, exactly at end is not; `start == end` is
    invalid, never a 24-hour blackout; cross-midnight intervals block from
    start on each configured weekday through end on the following day.
    Evaluation converts a caller-supplied timezone-aware instant into the
    configured zone. A matching blackout is a hard `policy_blocked`
    exclusion that never rewrites capacity status, percentages, scarcity or
    capability. No vendor peak/off-peak schedule is hard-coded.
  - **Replenishment.** The D-021 `ReplenishmentState` is implemented
    (`provider`, safe normalized `kind`, `available_count >= 0`, strict
    `details_known`, canonical UTC `earliest_expiry` only when present,
    canonical UTC `retrieved_at`; a zero count forbids expiry; expiry
    requires known details and a positive count; no provider free-text,
    credit IDs, titles, descriptions or account identity) with visibility
    modes `ignore` (no policy effect), `advisory` (expose availability
    without recovery) and `recoverable` (`available_count > 0` exposes
    `recoverable = true` and `human_action_required = true`). Replenishment
    is never current capacity: it never changes a `ScarcityAssessment`,
    never restores eligibility and is never consumed or redeemed by the
    broker — no reset-consume call, redemption endpoint or provider
    credential mutation exists.
  - **UserPolicy container.** `policy_version >= 1`, the unknown-capacity
    and replenishment modes, reservations and blackouts, with rule IDs
    unique across the whole policy and deterministic canonical
    serialization (rule tuples sorted by `rule_id`). No ranking modes
    (`quality-first`, `conserve-openai`, `conserve-zai`), no candidate
    ordering and no `select` exist in M2d.
- **Reason:** U-007 required scenario-validated scarcity parameters before
  M2 acceptance. The accepted integer quadratic penalty, frozen label
  boundaries, most-restrictive aggregation and explicit unknown behavior
  make future ranking deterministic and prevent optimistic window
  selection, while scope-targeted reservations correctly express the
  M2c-evidenced shared scopes (`openai/codex` for Luna/Sol, `zai/coding_plan`
  for GLM-5.3/GLM-5.3-Flash).
- **Boundary:** Pure primitives, contracts and tests only. No selector, no
  ranking, no capability filtering, no provider/capacity/status changes, no
  catalog or policy artifact changes, no reset consumption, no provider
  acquisition changes and no REST/MCP. The next implementation slice is M2e
  (deterministic selector, explanation and simulation).
- **Amendment (2026-09-06, single post-review remediation):** the original
  implementation deviated from D-026's intended semantics in three narrow
  ways; this remediation conforms the code to the decision above without
  changing any of its fundamental choices. (1) A scarcity result's
  `applicable_scopes` always names the candidate's applicable capacity
  scopes — empty only when `capacity_bindings is None` — so known bindings
  are preserved on unknown telemetry (missing snapshot, non-`ok` status,
  missing scope window, percentage-unknown window): the failure is in the
  telemetry, never in the applicability. (2) Numeric
  `ScarcityAssessment` states enforce their own contract at construction
  (typed governing-window evidence before attribute access, non-empty
  applicable scopes, the governing scope belonging to the applicable
  scopes, and a fully `known` state carrying no reason codes while
  `unavailable` may combine `capacity_exhausted` with incompleteness codes,
  preserving exhaustion-dominates-unknown). (3)
  `WeeklyBlackoutRule.blocks_at` validates its own instant — a naive
  datetime is a contract error on every public path, never a host-local
  interpretation. (4) Replenishment visibility is not availability: a
  visible `ReplenishmentDecision` with `available_count == 0` carries no
  reason codes in any mode; only a positive count earns
  `replenishment_available` (and, under `recoverable`, the recoverable
  codes). No new decision number is created; D-026 remains the governing
  M2d decision.

### D-027 — Deterministic balanced selector and simulation

- **Status:** Accepted
- **Date:** 2026-09-06
- **Decision:** M2e implements the first useful recommendation path in the
  pure modules `scarcity_router/selector.py` and
  `scarcity_router/simulation.py`, composed by the application layer
  `scarcity_router/selection_app.py` and the top-level CLI dispatcher
  `scarcity_router/cli.py` (`select`, `simulate`; the existing `status`
  behavior and the direct `status.main` entry point are preserved).
  - **Authoritative selector pipeline.** Per candidate, in order: blackout
    evaluation (single caller-supplied timezone-aware instant) → hard
    constraints → capability sufficiency → scarcity assessment and the M2d
    unknown-capacity policy (contracts unchanged) → replenishment
    visibility → applicable reservations → eligible for ranking. Later
    stages are not run after a hard/capability failure merely to populate
    fields. Candidate evaluation always proceeds in canonical
    `(provider, model, variant)` order, so catalog, snapshot and input
    ordering never affect the result.
  - **Hard-property unknown fails hard requirements.** Tri-state semantics
    are preserved: a `None` candidate property fails a required feature as
    `unknown` and is never read as `False`; an explicit `False` fails as
    `unsupported`; a `False` requirement is a no-op, never "must not
    support". Numeric allowances fail as `unknown` or `insufficient`.
    Identity constraints (`required_provider`, `required_model`,
    `required_variant`) match exactly on typed identity, never display
    names. `privacy_constraint` is an exact required privacy tag: unknown
    tags fail as `privacy_unknown`, a known tag set without the required
    tag fails as `privacy_unsatisfied`; no privacy hierarchy and no
    cloud/local behavior is invented. All four current catalog entries have
    unfrozen privacy characteristics, so a current privacy constraint
    honestly produces no eligible model.
  - **Requirement tightening.** `tighten_requirement` merges an explicit
    `TaskRequirement` into a calibrated profile requirement monotonically:
    a lower explicit task level, capability minimum or numeric hard minimum
    is a validation error, never a silent `max()`; booleans combine with OR
    (`False` cannot loosen `True`); identity/privacy constraints must agree
    exactly or be newly supplied; final construction still validates
    provider/model contradictions. `--tighten` is only permitted with the
    profile path, never with an explicit requirement.
  - **Capability sufficiency and margin.** Sufficiency and margin use
    `CapabilityAssessment.effective_rating`, so a valid `HumanOverride`
    participates without mutating catalog values (original rating and
    evidence stay serialized). Unknown capability on a required dimension
    fails — the strict initial policy; no unknown-capability policy mode
    exists. Dimensions are never averaged and never compensate each other.
    The frozen `balanced` capability margin is
    `SUM(effective_rating - required_minimum)` over required dimensions
    only; unrequired dimensions do not participate; all contributions are
    nonnegative because the candidate already passed sufficiency; a
    requirement with no minima yields margin 0. No weights, no task-level
    bonus, no confidence multiplier, no benchmark score, no hard-property
    margin.
  - **Exact `balanced` ranking order.** (1) known nonzero capacity before
    unknown/degraded capacity — unknown has no numeric sentinel and is
    incomparable to a known percentage, even a critical one; (2) integer
    scarcity penalty among known-capacity candidates only; (3) capability
    margin, lower wins; (4) explicit `SelectorPolicy.preference_order`
    (listed before unlisted, then index) — a late tie-break that cannot
    override capability, hard constraints, blackout, capacity knowledge
    class, scarcity or reservations and is never inferred from classes,
    profiles, providers, catalog order or display names; (5) stable
    `(provider, model, variant)` identity.
  - **`SelectorPolicy`.** A selector-level wrapper distinct from the frozen
    M2d `UserPolicy`: exactly the `balanced` mode in this slice (no
    quality-first, no conserve-openai, no conserve-zai, no hidden provider
    penalties, no invented quality score), the `UserPolicy` resource
    policy, and the explicit preference order. The documented neutral
    default application policy is `balanced` / `degraded` /
    `advisory` with no reservations, no blackouts and no preferences — it
    is not a checked-in personal quota policy.
  - **Reservations and blackouts.** Reservations are scope-based: only
    rules whose `CapacityScopeRef` is one of the candidate's known
    capacity bindings apply; unknown bindings are never guessed into a
    reservation match (the candidate is governed by the unknown-capacity
    policy). An applicable reservation whose trigger state cannot be
    determined fails closed (`reservation_unknown`), never silently
    untriggered. A matching blackout is a hard `policy_blocked` exclusion
    that never rewrites telemetry.
  - **Replenishment.** Replenishment never changes current eligibility: a
    candidate explicitly exhausted (`unavailable`) stays excluded; it is
    surfaced in `recoverable_candidates` when the policy's visibility mode
    reports `recoverable` with `human_action_required`. Reset credits are
    visible only when a normalized `ReplenishmentState` is supplied as
    selector input; **no live reset-credit acquisition is implemented in
    M2e** — the OpenAI provider parser and acquisition files are untouched,
    and first-party `rateLimitResetCredits` wiring remains a separate M2
    closeout question after selector acceptance.
  - **Structured outputs.** `CandidateEvaluation` (identity, eligibility,
    degraded flag, one primary exclusion stage from the closed vocabulary
    `policy_blackout`/`hard_constraint`/`capability`/`capacity`/
    `reservation`, structured hard/capability failures, margin, blackout,
    scarcity, unknown-capacity, reservation and replenishment records,
    normalized reason codes) and `SelectionDecision` (evaluated instant,
    resolved requirement, catalog version/date, profile and policy
    versions, selected candidate, ordered alternatives, excluded candidates,
    closest candidates, recoverable candidates, degraded flag, reason
    codes). No raw provider payloads, credentials, account identifiers or
    benchmark dumps are representable. A valid no-solution result carries
    `no_eligible_candidate`, no alternatives, and closest candidates chosen
    by stage progress only (a later stage is closer), ordered by stable
    identity and capped at 3 — no second quality score. Requirements are
    never relaxed and no fallback bypasses capability. The reason
    vocabulary (`selected_balanced`, `no_eligible_candidate`,
    `selected_degraded_capacity`, `policy_blocked`, `hard_constraint_failed`,
    `capability_failed`, `capacity_unavailable`, `capacity_unknown_blocked`,
    `reservation_blocked`, `reservation_unknown`,
    `replenishment_recoverable`) never encodes dimensions or model names;
    details live in structured failure records.
  - **Simulation.** `simulate_selection` runs the baseline and the
    simulated decision through the SAME `select_model` core — no copied
    pipeline and no simulation-specific selector. `CapacityPercentageOverride`
    targets exactly one existing window of an `ok` snapshot that already
    carries a known percentage pair (zero or multiple matches fail typed
    validation; an ambiguous match requires an exact, never-parsed
    `window_id`), changes only the percentage pair, and never creates
    windows or snapshots or fabricates known telemetry from unknown.
    `SimulationOverrides` may also replace the selector policy, replace the
    replenishment observations (`None` retains, `[]` simulates none,
    non-empty replaces) and move the simulated evaluated instant
    (timezone-aware). Baseline inputs are never mutated.
  - **CLI.** `select` and `simulate` load the repository artifacts
    (`model-catalog.json`, `model-policy.json` — only
    `task_profiles[].id` and `.calibrated_requirement` feed selection, with
    `policy_version` retained for provenance) and user-supplied JSON files
    through strict parsing (duplicate keys, NaN/Infinity and malformed JSON
    fail safely). One invocation obtains ONE timezone-aware instant and
    passes it both to blackout evaluation and, through a fixed clock, to
    the existing `collect_status` so both provider snapshots share it. No
    model prompt, completion request or inference call is issued; capacity
    collection reuses the telemetry path and may exercise the bounded
    provider-managed auth recovery already accepted in D-018. A valid
    no-solution result exits 0; non-zero exit is reserved for invalid
    input/config/application failure — shell exit status is never a second
    selection contract. Default artifact paths are the repository-root
    files of the current source tree; U-008 remains unresolved and this is
    not the final installed-package resource layout.
- **Reason:** M2a–M2d provided validated inputs and primitives; M2e combines
  them into the deterministic least-scarce-sufficient recommendation the
  product exists for, with every frozen rule testable and every unknown
  state honest. The exact ranking order and margin formula make the
  "choose the least scarce model that is capable enough" rule auditable.
- **Boundary:** Deterministic selection, explanation and simulation only.
  No new models or ratings, no new task profiles, no ranking modes beyond
  `balanced`, no reset-credit acquisition or redemption, no runtime failure
  feedback, no quality-first/conserve modes, no REST/MCP/dashboard, no
  history or audit stores, no prompt proxying and no model execution. M2 is
  **not** PASS: M2 exit requires separate post-merge live acceptance in the
  owner's real workflow.
- **Amendment (2026-09-06, single post-review remediation):** the selection
  algorithm is unchanged; three explanation/provenance gaps are closed.
  (1) Per-candidate replenishment output preserves the complete normalized
  `ReplenishmentState` provenance (`provider`, `kind`, `available_count`,
  `details_known`, `earliest_expiry`, `retrieved_at`) next to its
  `ReplenishmentDecision` through the `ReplenishmentEvaluation` wrapper,
  and selector and simulation replenishment sets are canonicalized by
  `(provider, kind)` — output/provenance determinism only; availability,
  expiry and retrieval time never gain ranking semantics, and eligibility
  semantics are unchanged. (2) `SelectionDecision` preserves the exact
  `SelectorPolicy.preference_order` as decision provenance: ordered (never
  sorted), unique identities, serialized as an explicit list (empty list
  when absent). (3) Human `--explain` surfaces governing capacity evidence
  (provider/scope, resource, kind, remaining, diagnostic window id when
  present — never parsed) for the selected, alternative and
  capacity-excluded candidates where it exists, full reservation decisions
  (including triggered-but-permitted ones) for eligible candidates while
  continuing to render excluded candidates' decisions, and the applied
  preference order. No new decision number is created; D-027 remains the
  governing M2e decision.

### D-028 — M3 machine-interface contract (REST and MCP)

- **Status:** Accepted; non-goals amended by D-045 (2026-09-19)
- **Date:** 2026-09-06
- **Decision:** M3a freezes the machine-interface semantics for REST and MCP
  in [`docs/machine-interfaces.md`](machine-interfaces.md) — the
  authoritative M3 interface contract — before either transport is
  implemented. The contract record:
  - **Thin adapters over one core.** CLI, REST and MCP are transport
    adapters over the SAME application/core (D-007 unchanged). They parse
    transport input, call the application/core and serialize existing typed
    results; they never own selection, scarcity, provider parsing,
    simulation or policy semantics. No REST selector, MCP selector,
    REST-only simulation or MCP-only fallback logic may be created.
  - **REST surface.** Exactly `GET /healthz`, `GET /v1/status`,
    `POST /v1/select`, `POST /v1/simulate`. `/v1/status` returns the
    existing CapacitySnapshot v3 documents in the frozen envelope
    `{"schema_version": 1, "snapshots": [...]}`; `/v1/select` and
    `/v1/simulate` use typed JSON mirroring the application inputs
    (profile XOR explicit requirement, tightening only with the profile)
    and return the existing `SelectionDecision`/`SimulationResult`
    serializations inside the same envelope. Reason codes are never
    translated, provenance is never removed and results are never reduced
    to a model identifier. The earlier roadmap ideas `/v1/providers` and
    `/v1/providers/{provider}` are deferred: `/v1/status` already returns
    the full two-provider snapshot set and per-provider filtering is a
    trivial client-side operation.
  - **Frozen request parsing and field semantics.** REST request bodies are
    parsed with the application's deterministic strictness: duplicate JSON
    object keys and `NaN`/`Infinity`/`-Infinity` constants are
    `invalid_request` (HTTP 400), never framework-default lenient parsing.
    Missing and explicit-`null` field semantics are frozen for
    `/v1/select` and `/v1/simulate`: `profile_id`, `requirement` and
    `tightening` — missing or `null` = absent; `selector_policy` — missing
    or `null` = the neutral policy; `replenishment_states` — missing or
    `[]` = no observations and explicit `null` = `invalid_request` (the
    field is an array at this boundary; the baseline-replacement tri-state
    exists only in the nested simulation `overrides`, which keeps the
    existing `SimulationOverrides` semantics: missing/`null` = retain
    baseline, `[]` = none, non-empty = full replacement). Exactly one
    effective requirement source is required — effective `profile_id` XOR
    effective `requirement`; both or neither is `invalid_request`. An
    unknown `profile_id` is `invalid_request` (HTTP 400), not an internal
    error and not a no-solution. MCP freezes the **logical** structured
    error payloads (`invalid_request`, `internal_error`) that M3c must
    preserve through the eventual SDK's tool-error mechanism; a valid
    no-solution remains a successful tool result and never uses the error
    shape; no additional codes are invented.
  - **MCP surface.** Exactly three tools — `scarcity_status`,
    `scarcity_select`, `scarcity_simulate` — over the stdio transport,
    structurally mirroring the REST request bodies and returning the same
    machine-structured payloads. No per-provider tools, no internal helper
    tools, no reset redemption, no MCP-specific shorthand.
  - **MCP calls the application directly.** The MCP adapter invokes the
    application layer in-process; it does not require or invoke the local
    REST server (`MCP → REST → application` is rejected: fewer runtime
    dependencies, no server lifecycle requirement for MCP clients, the same
    Python core is available in-process and parity is easier to test
    directly).
  - **No-solution is HTTP success.** A valid no-solution result
    (`selected = null`, `no_eligible_candidate`) is HTTP 200 — never 404,
    409, 422 or 500. Invalid client requests (malformed JSON, unknown keys,
    schema-invalid inputs, exclusivity violations, invalid overrides) are
    HTTP 400 with the frozen safe envelope
    `{"error": {"code": "invalid_request", "message": "..."}}`; HTTP 400 is
    chosen over 422 because the CLI already treats invalid input as one
    failure class and no repository evidence justifies a second validation
    status. Application/internal failures are HTTP 500 with the code
    `internal_error`. The error vocabulary is closed (`invalid_request`,
    `internal_error`); messages are safe structural messages only — no
    traceback, raw provider payload, credential or local credential path.
  - **Provider degradation remains domain data.** Provider operational
    states (`unavailable`, `auth_required`, `unsupported`,
    `schema_changed`, `unknown`, exhausted windows) stay normalized data in
    successful responses; ordinary telemetry degradation is never mapped to
    an HTTP transport error, and a degraded provider during select is
    handled by the existing unknown/degraded policy, never HTTP 503.
  - **Loopback-only default REST binding; no initial REST auth.** The
    default bind is `127.0.0.1`; there is no `0.0.0.0` default, no LAN
    exposure default and no remote multi-user assumption. M3 REST is a
    local machine interface, not an internet-facing service, which is the
    only reason no authentication layer is acceptable in M3; OAuth, API
    keys, sessions, reverse-proxy auth and TLS termination are excluded,
    and any non-loopback exposure requires an explicit future security
    decision. REST and MCP never accept provider credentials from clients,
    never return credentials, never accept arbitrary provider endpoints and
    never proxy prompts (D-001, D-009 unchanged).
  - **D-018 recovery semantics are inherited.** `status`/`select`/
    `simulate` may trigger the existing capacity collectors, so they may
    exercise the bounded provider-managed authentication recovery already
    accepted in D-018. The frozen wording is: selection issues no model
    prompt and does not intentionally consume inference quota; capacity
    collection uses the existing telemetry path and may exercise the
    bounded provider-managed authentication recovery already accepted in
    D-018. The operations are never called absolutely side-effect-free; they
    never execute model inference, consume reset credits, redeem
    replenishment, write provider configuration or dispatch selected
    models.
  - **No model execution.** No interface executes models, proxies prompts or
    dispatches fallbacks (D-001 unchanged).
  - **Versioning boundary.** Capacity contract version
    (`CapacitySnapshot.schema_version = 3`), machine-interface version (the
    `/v1/` path prefix and outer envelope `schema_version = 1`), catalog
    version and policy version are separate concepts, never collapsed. The
    machine-interface contract includes both its envelope and the
    serialized domain documents exposed inside it (`CapacitySnapshot`,
    `TaskRequirement`, `SelectorPolicy`, `ReplenishmentState`,
    `SelectionDecision`, `SimulationResult`, `SimulationOverrides`).
    Within v1, additive backwards-compatible domain fields may flow through
    v1 when existing clients remain valid; an incompatible removal, rename,
    type change or semantic change in **any** exposed nested domain
    contract is an incompatible machine-interface change requiring either a
    compatibility serializer preserving the v1 wire contract or a new
    machine-interface major version; changing only a domain's internal
    version number does not by itself require a machine-interface bump when
    the v1-visible wire shape stays backwards compatible. Existing domain
    serialization is reused, never forked; M3a creates no compatibility
    serializers. MCP tool names stay simple and unversioned;
    tool documentation states they expose machine-interface contract v1.
  - **Interface parity requirement.** Equivalent logical inputs must
    produce equivalent core results through CLI, REST and MCP. Transport
    wrapping may differ; the business result must not. For deterministic
    injected inputs, unwrapped REST/MCP results equal the direct
    application/core results (typed/domain equality, not byte equality),
    and CLI JSON remains semantically equivalent to the same core result.
    M3 closeout must prove `direct application == CLI JSON == REST == MCP`
    for representative deterministic scenarios.
  - **U-008 disposition for M3.** `scarcity_router` remains the stable
    Python module/package identity for M3; the final branded
    package/executable name is not frozen yet. REST/MCP development entry
    points stay module-based (for example `python -m
    scarcity_router.server`, `python -m scarcity_router.mcp`) until
    packaging proves necessary. No package publishing or release
    infrastructure is created in M3a. U-008 remains open only for final
    release-time branding (collision search pending).
  - **Dependency choice deferred.** M3a adds no dependency and does not
    edit `pyproject.toml`. The REST implementation should prefer the
    smallest justified framework and MCP should use the official MCP Python
    SDK if it materially reduces protocol risk, but each dependency must be
    justified in its own M3b/M3c implementation issue (D-013 unchanged).
    FastAPI is not frozen merely because earlier roadmap prose mentioned
    it.
  - **No caching/database/history in M3.** REST is a single local process
    with no daemon manager, background cache, database, persistent history
    or scheduler; each request may collect current telemetry through the
    existing application path. MCP's stdio lifecycle is owned by the MCP
    client. No request caching is invented in M3.
  - **Concurrency unchanged.** One request maps to one application
    invocation using the existing deterministic synchronous provider
    collection; no parallel provider collection semantics are introduced.
    If concurrent transport requests create lifecycle/resource concerns,
    the implementation must serialize or bound them explicitly — an M3
    implementation concern, not an M2 redesign.
  - **No M3 implementation in this decision.** M3a froze contracts and
    documentation only; M3b (REST) and M3c (MCP + parity tests) are
    separate issues that start only after M3a is merged into `develop`.
- **Reason:** M2 accepted the CLI semantics through live use; M3 adds
  machine interfaces whose transport code must not invent or diverge from
  that accepted behavior. Freezing envelopes, error classes, security
  boundaries and parity before implementation keeps the transports thin,
  makes parity testable and prevents framework-chosen semantics.
- **Boundary:** Documentation and contracts only. No REST/MCP runtime, no
  dependency change, no product source change, no selection semantic
  change, no provider change, no model execution and no M3b/M3c work.
- **Amendment (2026-09-06, single post-review remediation):** the contract
  choices and frozen surface are unchanged; three review blockers are
  closed in `docs/machine-interfaces.md` and this record, and the record's
  date was corrected to the UTC convention (the reviewed head was created
  2026-09-06T23:11:16Z). (1) The versioning rule is unambiguous: the
  machine-interface contract includes the envelope AND the serialized
  domain documents exposed inside it, so an incompatible nested-domain
  change (in any exposed contract among `CapacitySnapshot`,
  `TaskRequirement`, `SelectorPolicy`, `ReplenishmentState`,
  `SelectionDecision`, `SimulationResult`, `SimulationOverrides`) is an
  incompatible machine-interface change requiring a compatibility
  serializer preserving the v1 wire contract or a new machine-interface
  major version; a domain-internal version bump alone does not force either
  when the v1-visible wire shape stays backwards compatible. (2) Request
  parsing and field semantics are frozen: duplicate JSON keys and
  `NaN`/`Infinity`/`-Infinity` constants are `invalid_request`; exact
  missing/`null` semantics for select/simulate inputs, including
  `replenishment_states: null` = `invalid_request` at the select boundary,
  the exactly-one-effective-requirement-source rule and unknown
  `profile_id` = `invalid_request`; the nested simulation override
  tri-state is preserved and not conflated; MCP freezes the logical
  `invalid_request`/`internal_error` error payloads M3c must preserve.
  (3) The design scenarios gained the matching invalid-request and MCP
  error cases. No new decision number is created; D-028 remains the
  governing M3a decision.

### D-029 — Project-wide LLM operating policy and assignment separation

- **Status:** Accepted
- **Date:** 2026-09-07
- **Decision:** Adopt [`docs/llm-operating-policy.md`](llm-operating-policy.md)
  as the authoritative human-readable multi-model operating policy and keep
  its compact durable facts in `model-policy.json` policy version 5.
  - Stable capability archetypes and stable workflow role names are
    independent from specific model assignments.
  - Current model assignments are dated, revisable descriptive metadata. They
    do not establish selector eligibility, capability ratings or capacity
    bindings.
  - GPT-6 Astra at low reasoning effort is the preferred reference for
    scientific/methodological review, semantic figure review and deep technical
    reasoning. No Astra
    capacity scope, provider telemetry, model slug, hard property or
    capability rating is accepted by this decision.
  - GPT-5.6 Sol High is the primary translation specialist and an authorized
    alternate scientific reviewer or second opinion; Luna remains the
    orchestration/editorial reference, Flash remains the routine execution
    generalist and GLM-5.3 remains the deep technical reasoner.
  - Reasoning effort is an explicit routing concern. Lowest sufficient effort
    is the governing principle, and importance or size alone does not trigger
    escalation. Dynamic reasoning-effort optimization is not implemented in
    the selector.
  - Consequential review is independent; evidence preparation is separate from
    scientific/methodological adjudication; large work uses early durable
    checkpoints; repository and artifact state outranks session UI state;
    runtime identity uses explicit attestation states; completed work is not
    repeated without material source change or a concrete regression.
  - Finite retries, bounded convergence, the immutable reviewed head, phase
    serialization and the existing stricter one-initial-review,
    one-remediation and one-narrow-final-verification policy remain in force.
    D-069 subsequently supersedes those round counts for repository command
    delivery only, preserving independent review, frozen objects and scope.
- **Reason:** The owner's updated operating model requires durable separation
  between role guidance and selector data, deliberate effort selection,
  independent judgment, evidence adjudication, incremental durable work and
  honest execution provenance without changing accepted M2 selector behavior.
- **Boundary:** `model-catalog.json`, selector semantics, task-profile numeric
  minima, provider adapters, capacity parsing, runtime attestation code,
  model execution and M3b/M3c remain unchanged. Astra selector onboarding is a
  separate evidence-first follow-up. The generic principle that local
  inference may be used when stable and sufficient is overridden for this
  project by D-017: local inference remains unsupported.

### D-030 — M3b local REST implementation

- **Status:** Accepted; boundary note added by D-044/D-045 (2026-09-19)
- **Date:** 2026-09-07
- **Decision:** M3b implements the frozen D-028 REST v1 surface as a thin,
  loopback-only adapter in `scarcity_router/server.py`, using the Python
  standard library only:
  - **Implementation choice.** `http.server.HTTPServer` +
    `BaseHTTPRequestHandler`; no FastAPI/Starlette/Flask/aiohttp/Uvicorn and
    no other runtime dependency is added (`pyproject.toml` and `uv.lock`
    unchanged). Exactly four local endpoints do not justify framework
    machinery, strict JSON semantics are controlled explicitly by reusing
    `selection_app.load_strict_json`, and the deliberate synchronous
    application semantics stay synchronous.
  - **Serialized request handling.** `HTTPServer` is single-threaded, so
    requests are serialized by construction: one request, one application
    invocation, the existing deterministic synchronous provider collection.
    This satisfies the D-028 concurrency requirement without locks around
    selector internals. A 60-second socket read timeout bounds a stalled
    client; it does not bound provider collection.
  - **Loopback-only fixed binding.** The bind address is the constant
    `127.0.0.1` and is not configurable; there is no `--host`/`--bind`
    option and no `0.0.0.0` path. The only runtime flag is `--port`
    (default 8765). The public runtime entry point stays module-based under
    U-008: `python -m scarcity_router.server`.
  - **Request-body rules.** Maximum body size is frozen at
    `MAX_REQUEST_BODY_BYTES = 1_048_576` (1 MiB). POST requires exactly one
    valid decimal `Content-Length`; malformed, negative, duplicate or
    missing Content-Length and any `Transfer-Encoding` (no chunked request
    bodies) are rejected with HTTP 400 `invalid_request`. Content-Type must
    be `application/json` with an optional `charset=utf-8` parameter only;
    bodies are decoded as strict UTF-8. Duplicate JSON object keys and
    `NaN`/`Infinity`/`-Infinity` fail through the existing strict parser.
    An oversized declared body is drained with a bounded best-effort read
    (never stored or logged) so the client can read the 400 before the
    connection closes.
  - **Typed in-memory application seam.** `selection_app` gains
    `select_from_inputs` and `simulate_from_inputs`, which take typed
    in-memory inputs (profile id XOR explicit `TaskRequirement`, optional
    tightening, optional `SelectorPolicy` defaulting to the neutral policy,
    a replenishment-state tuple, the loaded catalog/profile artifacts,
    collectors and clock), resolve the requirement through the existing
    authoritative `resolve_requirement`, apply tightening exactly once,
    obtain ONE aware instant and call the existing `select_model` /
    `simulate_selection` cores. The file-based CLI runners `run_select` /
    `run_simulate` delegate to the same seam after loading their JSON
    files; the REST adapter contains no selection, requirement-resolution
    or capacity logic and uses no temp files, subprocesses or CLI
    invocation. The future M3c MCP adapter calls the same seam directly.
    `/v1/status` and CLI status share `canonical_snapshot_documents` so no
    interface keeps its own snapshot serialization.
  - **Typed client-input error boundary.** `ApplicationInputError` (in
    `errors.py`, deriving from `SelectionContractError`) marks
    client-controlled failures — strict JSON failures, request-shape
    failures, `from_dict` failures for `TaskRequirement`,
    `SelectorPolicy`, `ReplenishmentState` and `SimulationOverrides`, the
    requirement-source XOR violations (including the previously
    argparse-enforced both-present case, now enforced in
    `resolve_requirement` itself), unknown profile ids and invalid
    tightenings. The REST adapter maps it to HTTP 400 `invalid_request` by
    type, never by matching exception message text; everything else is
    HTTP 500 `internal_error` with the fixed message "internal server
    error" (no paths, tracebacks or exception details). The CLI's single
    invalid-input failure class is unchanged because the new type derives
    from `SelectionContractError`.
  - **Security and runtime scope.** No authentication, no TLS, no
    non-loopback exposure, no daemonization, no PID files, no cache,
    database or history. Request logging is suppressed entirely
    (`log_message` is a no-op), so no request body, credential, provider
    payload or traceback is ever logged; framework HTML error pages are
    replaced with body-less status responses so request material is never
    reflected. `/healthz` touches no collector, artifact or application
    component. No model execution, prompt proxy or dispatch exists.
  - **Routing.** Unknown paths (including any query or fragment suffix,
    which are not part of v1) return 404; a known path with an unsupported
    method (`HEAD`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`, and each route's
    non-listed methods) returns 405 with an `Allow` header — never the
    framework-default 501. No new domain error codes are invented for
    routing responses.
- **Reason:** M3a deliberately deferred the implementation choice to M3b.
  A standard-library single-threaded server is the smallest implementation
  that satisfies the frozen contract: it adds zero dependencies while
  U-008 packaging remains narrow, makes the strict parsing explicit rather
  than framework-chosen, and provides serialization by construction.
- **Boundary:** REST transport only. No selection/scarcity/provider
  semantic change (the requirement-source XOR now enforced in
  `resolve_requirement` was previously enforced only by the CLI's
  mutually exclusive argparse group), no catalog/rating/policy change, no
  MCP implementation (M3c still pending), no auth/TLS/non-loopback option,
  no dependency change.
- **Boundary note (2026-09-19, D-044/D-045):** This decision governs the
  loopback REST v1 adapter only, and it is preserved verbatim for that adapter.
  The execution-gateway server component is a separate, authenticated,
  TLS-terminated surface set defined by D-044 and D-045 — it is never created
  by relaxing this adapter's fixed `127.0.0.1` binding, auth-free posture or
  frozen endpoint set.
- **Amendment (2026-09-07, single remediation):** Semantic failures while
  applying an otherwise schema-valid simulation override use the narrow
  `SimulationOverrideApplicationError` type and become the existing
  `invalid_request` / HTTP 400 class at the application boundary; unrelated
  selection, catalog, collector and internal failures remain HTTP 500.
  Every request also requires exactly one exact loopback `Host` value (the
  bare address or the actual bound port) before route dispatch, closing the
  DNS-rebinding gap in the no-auth loopback boundary. Content-Length decimal
  magnitudes are compared with the 1 MiB limit before integer conversion, so
  pathological digit strings fail safely as HTTP 400 without being echoed or
   logged. M3b references use D-030; D-029 remains the operating-policy
decision.

### D-031 — M3c stdio MCP implementation

- **Status:** Accepted; boundary note added by D-044/D-045 (2026-09-19)
- **Date:** 2026-09-07
- **Decision:** M3c implements the frozen machine-interface v1 MCP surface as
  a thin, local stdio adapter:
  - **Official SDK.** Adopt the official MCP Python SDK stable v2 line,
    package constraint `mcp>=2,<3`, resolved to `mcp` 2.1.1 in `uv.lock`.
    The dependency is placed in the existing development dependency group for
    the current module-based runtime. No `[project]` table, final package
    branding or `mcp[cli]` extra is introduced; installable-package runtime
    metadata remains a U-008 release/packaging concern.
  - **Low-level server.** Use `mcp.server.lowlevel.Server` with the official
    `mcp.server.stdio.stdio_server` transport. The low-level API gives M3c
    exact control over tool names, `structured_content` and `is_error` instead
    of delegating logical result/error shaping to a high-level wrapper.
  - **Surface and lifecycle.** Expose exactly `scarcity_status`,
    `scarcity_select` and `scarcity_simulate`, with no resources, prompts,
    sampling, elicitation, subscriptions, execution tools or version suffixes.
    Stdio is the only transport; the MCP client owns the process lifecycle.
    No HTTP, SSE, Streamable HTTP, auth layer or network listener is added.
  - **Application boundary.** MCP calls the shared transport-neutral
    `ApplicationDependencies` record and the typed
    `select_from_inputs`/`simulate_from_inputs` application seam in-process.
    `machine_api.py` owns the shared logical request parsing and v1 envelopes
    used by REST and MCP. MCP never imports or starts the REST runtime, invokes
    the CLI, uses temp files or duplicates selector/scarcity/provider logic.
  - **Results and errors.** Successful tools return the exact REST logical
    envelopes as `structured_content`, plus one deterministic text block with
    the same JSON. Logical `invalid_request` and `internal_error` payloads set
    `is_error = true`; valid no-solution and degraded-provider results remain
    successful domain data. Internal messages are fixed and safe.
  - **Verification.** Fixture-based tests use synthetic collectors and a
    fixed clock to prove direct/CLI/REST/MCP parity for status, select and
    simulation, cover the logical error matrix and assert no secret/error
    detail leakage. Official in-memory Client tests and a real stdio subprocess
    discovery smoke verify the transport lifecycle without live collection.
  - **Scope.** No model execution, prompt proxying, automatic dispatch,
    provider/catalog/policy/ranking change, new provider, auth input, provider
    endpoint or catalog-path input is permitted. M3 closeout and live
    acceptance are tracked separately; this decision does not by itself mark
    M3 PASS.
  - **Raw MCP parser boundary (narrow D-028 amendment).** MCP transport
    framing and JSON-RPC decoding are owned by the official MCP SDK.
    Scarcity Router's `invalid_request` logical contract begins at the
    tool-argument object delivered by that SDK. All application-level argument
    semantics remain identical to REST. Raw JSON-RPC framing failures,
    including duplicate-name/non-standard-number behavior that occurs before
    the tool handler, follow official SDK/protocol transport behavior and are
    not reimplemented by Scarcity Router.
- **Evidence:** A bounded ephemeral probe of installed MCP SDK 2.1.1 APIs
  verified `mcp.server.lowlevel.Server`, `stdio_server`, the `Tool` and
  `CallToolResult` structured fields, the official in-memory Client and the
  official stdio subprocess Client. The same SDK JSON decoder accepted a
  duplicate object name with last-value normalization and carried `NaN`,
  `Infinity` and `-Infinity` in untyped tool arguments as floats; duplicate
  evidence is therefore unavailable to the handler. Malformed JSON syntax and
  malformed JSON-RPC shape were rejected by the decoder before the tool
  handler. Typed Scarcity Router parsing remains strict for fields it owns.
- **Reason:** The official SDK preserves protocol interoperability and owns
  stdio framing, while the low-level API preserves exact M3 logical result and
  error envelopes. Avoiding custom protocol parsing prevents a second MCP
  implementation and honestly records the unavoidable raw-transport boundary;
  sharing `machine_api.py` and the application seam keeps CLI, REST and MCP
  semantics identical.
- **Boundary:** This is an MCP transport and machine-boundary decision only.
  It does not change `load_strict_json`, selector ranking, scarcity formulas,
  capacity schema, provider adapters, model catalog, model policy, ratings,
  reasoning effort, OpenAI/Z.ai acquisition, Astra onboarding or live M3
  closeout. The REST strict duplicate/non-finite JSON contract remains
  unchanged.
- **Closeout evidence (2026-09-07):** Live CLI, REST and MCP acceptance passed
  without changing any provider, capacity, selector, catalog, policy or
  machine-interface semantics. Sanitized evidence is recorded in
  [`docs/m3-acceptance.md`](m3-acceptance.md); this milestone acceptance does
  not create a new decision number.
- **Boundary note (2026-09-19, D-044/D-045):** This decision governs the local
  stdio MCP adapter only, and it is preserved verbatim for that adapter. The
  optional remote bridge (M08) is a configured client mode against the
  authenticated server component; it is never created by adding a network
  listener, authentication surface or execution capability to this stdio
  adapter. MCP remains recommendation/control only under the execution-gateway
  program (D-040).

### D-032 - Reasoning-effort-aware model configurations

- **Status:** Accepted by explicit owner/architect assignment, issue #57
- **Date:** 2026-09-08
- **Supersedes:** D-027's ranking order only by inserting effort after capability
  margin; D-025's four-entry catalog scope by adding three calibrated
  configurations; D-029's implementation-status claim that effort-aware
  selection is not implemented. Historical M2/M3 acceptance remains unchanged.
- **Contract:** Catalog v2 adds explicit `ModelCatalogEntry.reasoning_effort`:
  `none < low < medium < high < xhigh < max`. Null/absent is no configured
  value (not applicable or support unknown), not the real string setting
  `"none"`. Construction and deserialization reject unknown values, require
  effort when reasoning support is true, and require null/absent when support
  is false or unknown. No provider-specific validation or inference from
  display names, model names or variants is permitted.
- **Identity:** `ModelIdentity(provider, model, variant)` is unchanged. Variant
  remains an opaque stable configuration identifier, never parsed for effort.
  The current catalog deliberately uses readable effort spellings as variants;
  only the explicit catalog field supplies semantics.
- **Calibration:** Capabilities belong to an invocation configuration. No
  automatic cloning across efforts is allowed. Preserve all accepted Luna Max,
  Sol High and GLM vectors and explicitly encode their max/high/max/max effort.
  Add exactly Luna Medium `(3,4,3,5,5,4)`, Terra Medium `(4,5,4,4,5,4)` and
  Sol Medium `(5,5,4,5,5,4)` in reasoning/coding/scientific/writing/tool/translation
  order. These initial effort-specific judgments use medium confidence and
  dated owner calibration evidence, not invented benchmark precision.
- **Evidence:** The architect supplied accepted official facts using existing
  source identifiers `https://openai.com/index/gpt-5-6/` (2026-07-09 launch)
  and `https://developers.openai.com/api/docs/models`. Luna is cost-sensitive,
  Terra balanced intelligence/cost, Sol flagship complex-professional work;
  family coding, professional, science/health and long-context evidence places
  Terra between Luna and Sol. All three support the six normalized efforts,
  with Medium the API default; Sol remains very strong at Medium. This task
  accepts the supplied evidence, not a newly performed benchmark or web audit.
  Developer-source dates of 2026-09-08 record this supplied evidence review.
  `accepted_reasoning_effort_calibration_2026-09-08_issue_57_D-032` identifies
  the owner-approved vectors and rationing direction in issue #57 and this
  decision. Terra's evidenced properties are 1,050,000 input tokens, 128,000
  output tokens, tools/vision/reasoning true and `openai/codex` applicability.
- **Ranking:** After unchanged eligibility and reservation gates, compare
  known capacity before degraded unknown, scarcity penalty, capability margin,
  lowest reasoning effort, explicit preference, then stable identity. Unknown
  or non-applicable effort uses an explicit typed comparison state after known
  effort, with no numeric intensity or magic sentinel. It never ranks cheaper
  than `none`. No effort can rescue a capability failure or override scarcity
  or capability margin. Unrequired capability dimensions still do not count.
- **Capacity:** Model capability, reasoning intensity and subscription capacity
  scarcity are independent. All five OpenAI configurations share the observed
  `openai/codex` assessment. No effort-specific quota bucket, fake percentage,
  penalty multiplier or API-price cost is invented. Capacity v3, collectors,
  matching, scarcity formula, reservations and replenishment are unchanged.
- **Versioning and migration:** Catalog version becomes 2, updated 2026-09-08.
  External catalog authors must explicitly calibrate/encode effort for
  reasoning-capable entries; legacy absent effort is not inferred from v1
  variant strings. Null/absent remains valid for false/unknown reasoning
  support. There is no automatic legacy catalog conversion. Model-policy schema
  remains v1; compatible policy content advances to policy_version 6 because
  `reasoning_effort_policy.selector_support` changed from `not_implemented` to
  `calibrated_configurations`; task profiles, calibrated minima, workflow
  assignments and other policy semantics remain unchanged.
- **Machine compatibility:** CLI JSON, SelectionDecision/CandidateEvaluation
  field sets, REST paths and v1 envelopes, MCP tools/input schemas and errors
  remain unchanged. Selection exposes the configured identity variant;
  reconstruct effort ordering with the decision's versioned catalog and
  structured margin/scarcity evaluations. No new prose-only explanation
  subsystem or explicit public effort field is added; that is future v2 work.
- **Boundary:** No other effort configurations are calibrated; API defaults
  never auto-populate entries. Astra remains deferred to independent issue #49.
  No M4, execution, model dispatch, local inference or new architecture.
  One implementation session, no internal reviewer loop; a human freezes the
  PR head for one independent external review and remains the merge gate.

### D-033 - GPT-6 Astra Low selector onboarding evidence gate

- **Status:** Unresolved onboarding; evidence-only disposition under the explicit
  owner/architect gate for [issue #49](https://forgejo.creatidy.com/BioMedical-IT/scarcity-router/issues/49).
- **Date:** 2026-09-09
- **Outcome:** `ASTRA_ONBOARDING_READY = NO`;
  `ONBOARDING_REQUIRES_PLAN_APPLICABILITY_EXTENSION`;
  `STOP_AND_ESCALATE_TO_HUMAN`. No Astra entry or routing change is authorized.
- **Prerequisites and current-state reconciliation:** Clean starting worktree;
  base `d76b4a09ffa4365ea22b3121086b8198a197eaef` contains merged PR #58 and
  required ancestor `f503107ca9d82bdd34239af8f9a4261f6282c70c`. D-032 is
  implemented: catalog v2 has seven configurations and policy v6. The original
  #49 four-candidate premise is historical, not current. `AGENTS.md`'s claim
  that M3 is next and the roadmap's pending-integration wording for D-032 are
  stale status descriptions: D-031 closeout and merged #58 establish M3 PASS
  and D-032 integration. This record explicitly reconciles those status
  conflicts; no historical acceptance, D-032 semantics or milestone is reopened.
- **Identity and effort:** Supplied architect-reviewed identity is GPT-6 Astra,
  release 2026-09-03, `openai` / `gpt-6-astra` / `low`, with explicit
  `reasoning_effort = low`. Official model documentation corroborates model ID
  and `low|medium|high|xhigh|max`; Astra does not support `none`. The global
  vocabulary remains unchanged, and variant is never parsed for effort.
- **Hard-property evidence:** Official model documentation confirms text/image
  input, text output, 128,000 output tokens and tool/vision/reasoning support.
  It lists a 1,050,000-token context window **and** maximum input of 922,000.
  The assignment supplied `input_context_tokens = 1_050_000`; the existing
  contract describes an input allowance. That mapping is unresolved, not
  silently accepted or substituted. Human reconciliation of total context
  versus supported input allowance is required before a catalog entry.
- **Calibration:** Preserve the architect-approved conditional vector
  `(5,5,5,5,5,4)` in reasoning/coding/scientific/writing/tool/translation order,
  with medium effort-specific confidence and rationale in
  [model-calibration.md](model-calibration.md#astra-low-evidence-gate-issue-49).
  No numeric Astra calibration is installed in the active catalog. Low is not
  low capability; comparative evidence does not establish universal dominance.
- **Capacity decision:** Shared Work/Codex allowance and its normalized main
  `openai/codex` scope are evidenced, but completeness of a codex-only Astra
  binding is not. Official guidance distinguishes Pro $100/$200 and Business
  Premium (full existing allowance) from Plus/Business Standard (limited Astra
  usage within that allowance). The current static bindings and informational
  plan cannot enforce plan/seat/access conditions. One sanitized status read
  observed OpenAI `ok`, main `codex` and one additional scope; that observation
  does not identify any Astra-specific constraint. No private scope is named
  or assigned. See the A-E matrix in
  [capacity-model.md](capacity-model.md#astra-onboarding-gate-issue-49).
- **Alternatives and evidence needed:** Keep Astra outside the catalog now.
  Generic onboarding requires authoritative model-to-scope applicability for
  every constraining limit across supported plans, safe normalized telemetry
  for those limits and evidenced access/seat semantics. A plan-applicability
  extension or an explicitly narrower support boundary requires human design
  approval; neither is implemented here. Existing multiple bindings may express
  an evidenced extra scope, but cannot infer its applicability. Whether future
  support needs new collector parsing remains unresolved; no collector change
  is required or made for this evidence-only result. Do not create another
  issue automatically; #49 remains the durable onboarding issue.
- **Marginal consumption:** Model, effort, task size and Fast mode can change
  allowance consumption. Public message ranges are not per-task coefficients.
  Scarcity remains observed remaining subscription capacity, not predicted
  marginal cost. No model multiplier, percentage deduction or API-price penalty
  is introduced; any future marginal-consumption design is deferred. Capability
  margin, effort ordering and profile minima remain D-032 unchanged.
- **Versioning and routing:** Catalog v2 and policy v6 (schema v1) are unchanged;
  capacity v3 and machine-interface v1 are unchanged. All eight current eligible
  sets and conditional future effects are recorded in model-calibration.md.
  Catalog v3 is not produced, and no Astra-specific tests or live selection
  acceptance are claimed.
- **Live and execution boundary:** One existing Kilo session; requested Astra
  Low, `RUNTIME_UNOBSERVABLE` because no independent generated-turn metadata
  verifies the complete model/effort assignment. No subagents, model switching,
  internal reviewer loop or deliberate model execution for quota research.
  Only one status observation, filtered before inspection, using existing
  collectors including the D-018 recovery boundary. No personal percentages,
  reset timestamps, raw responses or private identifiers retained. Budget is
  120 minutes with a bounded evidence pass; implementation stops at this gate.
  The docs-only PR remains open/unmerged for the human gate; M4 does not start.
- **Sources:** Official pages accessed 2026-09-09:
  [model](https://developers.openai.com/api/docs/models/gpt-6-astra.md),
  [usage guidance](https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-work-and-codex),
  [Work and Codex](https://help.openai.com/en/articles/20001275).
  Release date and independent benchmark comparisons are attributed to the
  architect-reviewed evidence supplied in the 2026-09-09 assignment, not a new
  benchmark run. This decision supersedes no accepted ranking or capacity rule.

### D-034 — Package Scarcity Router for local deployment

- **Status:** Accepted
- **Date:** 2026-09-09
- **Decision:** Package the application as the installable local
  distribution `scarcity-router` version `0.1.0` (issue #63), superseding the
  tooling-only no-`[project]` state of `pyproject.toml`.
  - **Build backend: Hatchling.** uv_build cannot include the
    root-authoritative `model-catalog.json` and `model-policy.json` in the
    wheel without committed in-package duplicates; Hatchling `force-include`
    maps the two single root copies into the wheel as
    `scarcity_router/model-catalog.json` /
    `scarcity_router/model-policy.json` at build time. No duplicate
    authoritative copies are committed; the sdist is a minimal allowlist
    (package, the two root artifacts, `pyproject.toml`, README, LICENSE)
    without tests, docs, tooling or local files.
  - **Metadata.** `requires-python = ">=3.12"`, Apache-2.0 (SPDX expression
    plus the LICENSE file), runtime dependency exactly `mcp>=2,<3` (the
    official SDK is now runtime metadata, not only a dev dependency), and
    the version read dynamically from the `scarcity_router.__version__`
    literal (`0.1.0`), the single committed source of truth.
    `get_version()` prefers installed distribution metadata and falls back
    to the deterministic source literal.
  - **Entry points.** Exactly the three console scripts `scarcity-router`
    (`cli:main`), `scarcity-router-mcp` (`mcp:main`) and
    `scarcity-router-server` (`server:main`); the `python -m
    scarcity_router`, `python -m scarcity_router.mcp` and `python -m
    scarcity_router.server` module forms remain supported. Parser help
    shows the invoked script name when run through a console script.
  - **Default artifact resolution.** `resolve_default_artifact` prefers the
    repository-root copies when running from a checkout and otherwise uses
    the packaged `importlib.resources` copies, depending only on module
    location — never on cwd or environment variables. Explicit
    `--catalog` / `--model-policy` overrides always bypass the defaults.
  - **Branding.** The MCP server advertises `version=get_version()`
    instead of the `"m3c"` milestone label; no other runtime surface
    changes.
  - **U-008 scope.** This resolves U-008 for local deployment naming
    (`scarcity-router`, hyphenated distribution matching the existing
    module identity `scarcity_router`). The release-time collision search
    and any publication to a public index remain open under U-008/U-009;
    nothing is published, tagged or merged by this decision.
- **Reason:** The owner needs a one-time local install with stable command
  names instead of checkout-relative module invocations, without changing
  selector, provider, REST/MCP, security or serialized contracts.
- **Boundary:** Packaging metadata, default resource resolution, entry
  points, version branding, tests, the `package-check` target and
  documentation only. No catalog/policy content or version change, no
  selection semantics change, no provider change, no REST/MCP schema
  change, no new network exposure, no credential handling change, and no
  publication.

### D-035 — Happy-hour quota-preference windows

- **Status:** Accepted
- **Date:** 2026-09-12
- **Issue:** BioMedical-IT/scarcity-router#69
- **Decision:** Add weekly happy-hour rules to the user resource policy as
  the preference-side counterpart of blackouts, driven by the owner's
  GLM-5.3-Flash usage campaign (owner-provided campaign text, 2026-09-03
  through 2026-09-20, daily 23:00-09:00 Asia/Singapore, zero quota via
  ZCode and doubled quota via other supported agents for GLM-5.3-Flash
  only).
  - **Contract.** `WeeklyHappyHourRule` mirrors `WeeklyBlackoutRule`
    exactly — exact `AvailabilityTarget` identity matching, explicit IANA
    time zone, duplicate-free canonical `mon`-`sun` weekday vocabulary,
    strict 24-hour `HH:MM` wall times, half-open `[start, end)` local
    intervals with cross-midnight support, `start == end` invalid — plus
    optional inclusive local calendar bounds `start_date`/`end_date`
    (`YYYY-MM-DD`, `start_date <= end_date`) because vendor campaigns are
    limited time; both absent means a standing recurring window. The
    schedule matcher is one shared implementation so both rule kinds can
    never drift apart at boundaries.
  - **Semantics.** During an active window, matching candidates form a
    preferred ranking group inserted after the capacity knowledge class
    and before the scarcity penalty: a preferred known-capacity candidate
    outranks a non-preferred one with healthier quota, because the
    targeted model's marginal quota cost inside the window is zero or
    discounted. The preference is ranking only and never an eligibility
    bypass: blackout, hard constraints, capability sufficiency,
    capacity exhaustion/unknown policy and reservations all still gate
    first; unknown-capacity candidates remain separated by the knowledge
    class; explicit exhaustion still excludes (campaign small print such
    as weekly caps is exactly why "free" never fabricates capacity); and
    telemetry, scarcity and capability are never rewritten. First
    matching rule in canonical `rule_id` order decides; blackout wins
    over an overlapping happy hour by stage order.
  - **Serialization compatibility.** `UserPolicy` gains the additive
    optional member `happy_hours`: documents without the key load
    unchanged with an empty tuple, and an empty tuple is never
    serialized, so pre-D-035 documents round-trip byte-identically. A
    document carrying `happy_hours` fails loudly on an older reader
    ("unknown keys") rather than being silently misread. Rule IDs remain
    unique across reservations, blackouts and happy hours. Machine
    envelopes and the `SelectionDecision` field set are unchanged; the
    per-candidate `happy_hour_decision` (present only when preferred)
    is additive inside the existing candidate payload. The decision also
    carries the additive optional member `expired_happy_hour_rules`
    (serialized only when non-empty): the rule ids whose weekly window
    would cover the evaluated instant but whose inclusive date bounds do
    not — the campaign-ended signal. It is explanation-only provenance,
    never a ranking or eligibility input, and `--explain` lists it under
    "Expired happy-hour rules"; the compact human output names the active
    preference with one `Happy hour:` line.
- **Alternatives considered:** treating a happy hour as an inverse
  blackout (hard-blocking non-targeted models) — rejected because it
  manufactures exclusions from pricing knowledge and can manufacture
  no-solution results; modeling zero-quota campaigns as capacity
  telemetry (penalty discounts or unknown rewriting) — rejected because
  quota economics must never mutate normalized capacity or capability;
  a ranked-only soft bonus below scarcity — rejected as too weak for the
  stated goal ("extremely preferable") and indistinguishable from the
  existing `preference_order` tie-break.
- **Boundary:** `scarcity_router/policy.py`, `selector.py`,
  `selection_app.py` explanation rendering, `examples/selector-policy.json`
  (campaign rule added), tests and docs. No catalog ratings change, no
  provider change, no REST/MCP schema-version change, no execution or
  gateway behavior.

### D-036 — Default user configuration location and provisioning

- **Status:** Accepted
- **Date:** 2026-09-12
- **Issue:** BioMedical-IT/scarcity-router#69
- **Decision:** The service has exactly one default configuration
  location, `$(XDG_CONFIG_HOME or ~/.config)/scarcity-router/`, holding
  the optional `selector-policy.json` user selector policy.
  - **Provisioning.** Every surface (CLI, MCP, REST process start)
    provisions the file from the audited `examples/selector-policy.json`
    when it is missing — `uv tool install` has no post-install hook, so
    first use is the effective installation step — and an existing file
    is never silently overwritten. The explicit
    `scarcity-router install-config [--force]` command provisions or
    replaces it on demand. Directory mode `0o700`, file mode `0o600`;
    the content is the checked-in example verbatim and never contains
    credentials, tokens or provider endpoints. An installed wheel
    packages the example as
    `scarcity_router/default-selector-policy.json` via the D-034
    force-include mechanism (no committed duplicate; the sdist gains
    `/examples/selector-policy.json` so wheels rebuild). The D-034
    package-check tripwire that forbids `examples/` wholesale gains
    exactly one allowlisted exception,
    `examples/selector-policy.json`, because that file is now a product
    provisioning source by this decision — the blanket rule still keeps
    every other example, test, doc and tooling artifact out of the
    distribution.
  - **Precedence.** CLI: explicit `--selector-policy FILE` wins, then
    the default config file, then the documented neutral policy, with
    `--neutral-policy` ignoring the config for one run. MCP/REST: a
    request that supplies `selector_policy` wins; a request that omits
    it runs under the server-configured default policy loaded at
    process start (`ApplicationDependencies.default_policy`), neutral
    when none resolves. This consciously refines the machine-interface
    wording "missing means the neutral policy" to "missing means the
    server default, else neutral"; envelope schemas, field sets and the
    missing-vs-null semantics are unchanged, and the decision documents
    which policy applied through its usual provenance fields.
  - **Failure behavior.** Provisioning or loading failures degrade to
    the neutral policy with one concise stderr warning and never block
    a selection; a config file that exists but fails to load directly
    (application loaders) is a loud configuration error, never a
    silent fall-through. The run that implicitly provisions the file
    announces it once on stderr
    (`note: provisioned default user config: <path>`); an existing file
    is never announced, `install-config` output is unchanged, and JSON
    stdout stays clean for piping.
- **Reason:** The owner does not want to hand-create policy files or add
  flags to the MCP command; one XDG location provisioned from the
  reviewed example gives every surface the same policy with zero wiring,
  while explicit overrides and the neutral escape hatch keep the
  previous opt-in behavior available.
- **Security note:** This is new product write access outside the
  package (previously none); it is bounded to one artifact, written with
  private permissions, content-audited, and recorded in
  `docs/security.md` ("Minimal filesystem access").
- **Boundary:** New `scarcity_router/config.py`, `cli.py` (install-config,
  `--neutral-policy`, default resolution), `mcp.py`/`server.py`
  (default-policy fallback), `selection_app.ApplicationDependencies`,
  packaging metadata, tests and docs. No selector semantics change, no
  provider change, no new network exposure, no credential handling
  change.

### D-037 — Role-split scarcity blend and the advisory short-window floor

- **Status:** Accepted
- **Date:** 2026-09-13
- **Issue:** BioMedical-IT/scarcity-router#71
- **Amends:** D-026 / U-007 (the cross-window most-restrictive aggregation
  rule only; the penalty function, label boundaries, reservation semantics
  and unknown-capacity policy are unchanged)
- **Decision:** Split every applicable capacity window into one of two
  frozen roles — a code-level mapping, never user configuration — and blend
  the two role aggregates into one scarcity penalty.
  - **Roles.** `kind: weekly` windows are *strategic* (long-horizon
    subscription health; exhaustion blocks for days). `kind: five_hour`
    windows and `resource: time` windows (the Z.ai `TIME_LIMIT`
    normalization) are *tactical* (whether work can happen right now;
    exhaustion self-heals in hours). Unknown-kind token windows are
    conservatively *strategic*, preserving the pre-D-037 most-restrictive
    outcome for exactly that shape; unknown-resource windows never carry a
    percentage pair and therefore never reach the blend.
  - **Blend.** Within each role the pre-existing most-restrictive rule
    governs: each role is represented by `min(remaining)` over its known
    applicable windows across all bound scopes. With `a` the tactical and
    `b` the strategic representative, and the owner's planning assumption
    that weekly quota equals five × five-hour quota (`WEEKLY_TO_FIVE_HOUR_RATIO
    = 5`, six total units):
    `units = a + 5*b`, `effective_remaining_percent = units // 6`
    (integer floor, 0..100). A role with no known windows defaults its slot
    to the other role's value, so a single-role candidate keeps exactly its
    own percentage (`only strategic b -> 6b//6 = b`; `only tactical a ->
    6a//6 = a`) — no capacity is invented for a missing bucket. The penalty
    and label remain the frozen pure functions of the blended effective:
    `penalty_units = (100 - effective)^2` on scale 10000,
    `label = scarcity_label(effective)`. Ranking compares the same integer
    units as before; the ranking-key order (knowledge class → happy-hour
    preference → penalty → capability margin → effort → preference order →
    identity) is unchanged.
  - **Evidence.** `ScarcityAssessment` gains the additive optional members
    `strategic_window` and `tactical_window` (`GoverningWindowEvidence`,
    serialized only when that role had a known window, role-consistent,
    never fabricated for a missing role). For a known assessment the
    governing window is the strategic representative when one exists, else
    the tactical one; the old invariant "governing remaining equals
    effective remaining" is replaced by blend consistency
    (`effective == blended(tactical, strategic)`), so a serialized known
    assessment without role evidence fails validation loudly on a new
    reader. As with D-035's additive members this is accepted because
    decision deserialization is not an input boundary in this slice: the
    REST/MCP/CLI surfaces render `to_dict` output and never ingest stored
    decisions. Exhaustion semantics are unchanged: any known applicable
    window at 0% — in either role — is `unavailable` (governing exhausted
    window, role members absent), and unknown/incomplete telemetry is
    still never read as a number.
  - **Advisory short-window floor.** `SelectorPolicy` gains the additive
    optional member `short_window_floor_percent` (integer 0..100; absent
    means the documented default 10, `0` disables). For an eligible
    candidate with known capacity whose tactical representative is below
    the floor, the selector sets the additive per-candidate advisory flag
    `short_window_below_floor` (serialized only when true; eligible
    candidates still carry no reason codes, so this is a flag, not a
    code). The flag never demotes, excludes or rewrites ranking — the
    answer to "the short window may not finish the task, consider another
    provider" is the warning plus the exact ranking order, not a hidden
    eligibility stage. `render_select_human` warns when the *selected*
    candidate is flagged, and `--explain` shows both role representatives.
- **Owner cases frozen by test:** tactical/strategic 80/20 → effective 30,
  penalty 4900; 20/80 → 70, 900; 5/95 → 80, 400 (preferred); 95/5 → 20,
  6400. A healthy short window still cannot hide a critical weekly one
  (weekly weight 5/6), and a drained short window no longer hides a
  healthy weekly one.
- **Alternatives considered:** configurable per-kind weights — rejected:
  new tuning knobs for no evidenced need and an averaging story that
  breaks explainability; reset-proximity penalty using `resets_at` —
  rejected: D-026 explicitly excludes reset proximity, `resets_at` is
  honestly unknown on several provider shapes, and the duration proxy in
  the role split achieves the intent with one frozen integer; lexicographic
  (weekly, then 5h) ordering without a blend — rejected: cannot express
  "5h=5/weekly=95 is strategically healthier than 5h=95/weekly=5" as a
  strength, only as a tie; floor-as-ranking-class (demoting below-floor
  candidates behind all feasible ones) — rejected by owner guidance: the
  5h=5%/weekly=95% candidate must *rank first* against 5h=95%/weekly=5%,
  so a short-window deficit must warn, not demote.
- **Boundary:** `scarcity_router/scarcity.py`, `selector.py`
  (`SelectorPolicy`, candidate evaluation flag), `selection_app.py`
  rendering, `scarcity_router/__init__.py` exports, tests and docs. No
  provider adapter changes (roles derive from already-normalized
  `resource`/`kind`), no catalog ratings change, no REST/MCP
  schema-version change, no execution or gateway behavior.

### D-038 — GLM-5.3 reasoning-effort identities and evaluation-only profiles

- **Status:** Accepted
- **Date:** 2026-09-15
- **Issue:** BioMedical-IT/scarcity-router#79
- **Related:** Infrastructure/creatidy-autonomy#11 (M3.1), D-032

Z.ai documents GLM-5.3 reasoning effort as a request parameter
(`reasoning_effort`: `low`/`high`/`max`, thinking forced enabled) on the same
chat-completions surface the Coding Plan exposes. Representing only the
default `max` identity made the routed variant unenforceable downstream: a
router decision carries `provider/model/variant`, but the catalog offered no
lower-effort identities to select.

Decision:

1. Catalog v3 adds `zai/glm-5.3` at `high` and `low` with conservative,
   separately evidenced ratings (medium/low confidence; Max ratings are not
   copied — see `docs/model-calibration.md`). No flash variants, no new
   providers.
2. Policy v7 adds the `evaluation_profiles` section. Evaluation profiles are
   a distinct profile class: they MUST declare `evaluation_only: true` and
   MUST pin the exact identity under evaluation in their hard constraints.
   They resolve only by explicit `profile_id` and therefore cannot silently
   affect ordinary routing, while formal `task_profiles` keep the
   no-provider/model-name invariant (D-025 acceptance unchanged).
3. The M3.1 calibration consumes those profiles from creatidy-autonomy
   through the frozen REST v1 `profile_id` path only.

- **Status update (2026-09-15, after the bounded calibration):** all six live
  runs (two per variant, frozen snapshot creatidy-autonomy@f9a7d16) returned
  structurally valid, evidence-correct results; the low effort found zero
  issues on a snapshot with five independently verified ones (twice), while
  high and max produced materially useful findings. Policy v8 therefore adds
  the calibrated production profile `repository_review` (L3, minima
  reasoning 4 + coding 4, `requires_reasoning_mode`) so bounded reviews
  cannot silently route to the low effort after catalog v3; the choice among
  qualifying identities stays with scarcity. The high-vs-max reliability
  question remains open at this sample size (2/2 valid for both) and no
  single-variant pin was introduced.

Alternatives considered: pinning the model inside formal task profiles
(rejected: violates the D-025 profile invariant); sending an explicit
`required_model` requirement from the client (rejected: provider/model
identity belongs to router configuration, not the task boundary); adding
OpenAI-equivalent effort aliasing (out of scope; no evidence).

### D-039 — Execution-eligibility contract and pre-routing provider exclusion

- **Status:** Accepted
- **Date:** 2026-09-16
- **Issue:** BioMedical-IT/scarcity-router#82
- **Related:** Infrastructure/creatidy-autonomy#15 (M4.1 owner policy
  change), Infrastructure/creatidy-onprem#16, D-019, D-018

M4.1 changes the owner's OpenAI policy: subscription-included allowance is
allowed for unattended execution; purchased-credit usage and API PAYG are
forbidden. First-party evidence re-verified 2026-09-16 (help.openai.com
articles 12642688 and 11369540): included usage is consumed first and usage
then draws from any credit balance, with no documented opt-out for draw-down;
auto-reload is a UI setting; a mid-task continuation can cross the
allowance/credit boundary and balances can go negative. Consequently the
D-019 "validated-but-unrepresented" outcome is no longer sufficient for
execution gating: a `credits.hasCredits=true` account still produces a
healthy `status="ok"` snapshot, so the selector would route to a billing
state the owner forbids, and callers would have to reject after selection
instead of routing to the next safe provider.

Decision:

1. New provider-generic `ExecutionEligibility` contract (own
   `schema_version = 1`, `scarcity_router/eligibility.py`), separate from
   CapacitySnapshot v3 and never collapsed with it. Closed state vocabulary:
   `eligible`, `allowance_unavailable`, `policy_blocked`, `unknown`. Closed
   reason-code vocabulary covering the forbidden credit state
   (`purchased_credits_present`), unestablishable mandatory account fields
   (`credits_state_unknown`, `ordinary_usage_unknown`,
   `spend_control_state_unknown`), allowance blockers/exhaustion
   (`ordinary_usage_not_allowed`, `spend_control_reached`,
   `rate_limit_reached`, `individual_limit_exhausted`, `upsell_present`,
   `included_window_exhausted`), and unreadable telemetry
   (`telemetry_unavailable`, `telemetry_auth_required`,
   `telemetry_unsupported`, `telemetry_invalid`). Unknown == unsafe: missing
   mandatory fields are never read as safe.
2. The Codex collector parses eligibility and the capacity snapshot from the
   SAME decoded `account/rateLimits/read` result in one app-server session
   (`OpenAICodexObservation`); expected operational failures pair a safe
   failure snapshot with a fail-closed `unknown` report. Auth mode is not
   classified here (the surface carries no auth-mode member); auth
   verification belongs to the execution side's own pre-call guard.
3. The selector gains a first-class `execution` exclusion stage, ordered
   first in `EXCLUSION_STAGES` (a provider whose subscription execution path
   may not start at all is furthest from runnable), with per-state primary
   reason codes `execution_policy_blocked`, `execution_allowance_unavailable`,
   `execution_unverified`. `select_model` takes `eligibility_reports`
   (at most one per provider); absence of a report for a provider means the
   stage never applies to it — never "eligible". Excluded candidates carry
   the paired report (`execution_eligibility`) as structured explanation.
4. `/v1/status` and `scarcity_status` expose the reports as an additive
   envelope field `eligibility` (present only when reports exist), which is
   an additive backwards-compatible machine-interface v1 domain change;
   CLI `status --json` keeps its released snapshot-array shape. Excluded
   candidates in `/v1/select` decisions carry the same data.
5. Discovery gains an explicit, validated `binary_path` override (env hook
   `SCARCITY_ROUTER_CODEX_BIN` at the application's default collector) for
   production's pinned standalone Codex install; VS Code extension discovery
   remains the default. A misconfigured path degrades to the same safe
   `unavailable` snapshot + `unknown` report, never an error surface.
   Shared membership/strictness helpers of the Codex parser were made
   module-public (`membership_valid`, `KNOWN_*_MEMBERS`) for the sibling
   parser; parser semantics are unchanged.

Alternatives considered: capacity-schema v4 with eligibility fields
(rejected: mixes capacity observation with execution/billing policy and
forces a major migration of a frozen contract for a provider-asymmetric
concept); caller-side gating on raw snapshots (rejected: the credits state is
not representable in v3 and the fallback-after-selection shape is exactly
what M4.1 forbids); a configurable per-provider eligibility policy
(rejected: fail-closed structural gating is not a user preference).

### D-040 — Two-mode product and the optional execution gateway

- **Status:** Accepted (owner-approved product decision, 2026-09-19)
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#85 (program map A0)
- **Supersedes:** D-001 (in part — see D-001's supersession note), D-017
- **Confidence:** High for the product boundary; module-level design carries
  normal implementation risk delegated to M01–M10 (#86–#95).
- **Decision:** Scarcity Router remains one independent Apache-2.0 OSS
  repository and gains an **optional execution gateway** alongside the
  existing **recommendation-only mode**:
  1. **Recommendation-only mode is the default standalone mode and is
     unchanged.** The CLI, loopback REST v1 and stdio MCP surfaces keep their
     frozen contracts, security boundaries and semantics. Installation and
     operation without the server component, a worker or Docker remain exactly
     what exists today (M10 guards this).
  2. **The optional execution gateway may receive prompts and execute/proxy
     model traffic** when explicitly deployed and authorized. This is the
     deliberate partial supersession of D-001. The gateway serves one
     OpenAI-compatible endpoint so that any OpenAI-SDK client (one
     `base_url`, one client API key, one model/profile identifier) can have
     requests served from the best available authorized resource — API
     providers, Ollama/local inference, or approved local Codex/ZCode
     adapters — under the existing least-scarce-capable discipline.
  3. **Ollama and local inference return as execution resources**
     (server-direct over HTTP when network-accessible, worker-bridged when
     localhost-only), superseding D-017's blanket removal. The D-017
     operational-instability rationale remains a design input for isolation,
     health handling and honest unknown states.
  4. **Not authorized by this decision:** autonomous coding/agent frameworks,
     arbitrary command execution on hosts, issue-to-PR orchestration,
     repository management, generic agent workflow frameworks, a general task
     scheduler, `scarcity run <task>`-style interfaces, reset-credit
     redemption or any benefit-consuming action (those remain information
     unless a separate explicit decision authorizes acting on them).
     Repositories and client-side tools remain controlled by the client; SSH
     is a way a user may reach a machine, not a router orchestration
     protocol. An execution mode with undefined or unbounded start time must
     not silently replace a synchronous HTTP request.
  5. **The goal is efficient use of heterogeneous AI access** —
     subscriptions, eligible promotions, metered APIs, prepaid APIs and
     local models/local GPU. The same model name must never be assumed to
     mean the same resource, entitlement, quota pool, cost model or
     promotional eligibility (D-042).
  6. Every existing invariant that remains true — security invariants,
     provider-edge discipline, quota-never-changes-capability, licensing —
     is unchanged. AGENTS.md, `docs/product.md`, `docs/security.md` and the
     README are rewritten to the two-mode boundary; history is preserved in
     this log.
- **Reason:** The owner's real workflow now includes serving OpenAI-compatible
  clients from heterogeneous subscription, API and local capacity. Proxying
  under explicit authorization with least-scarce-capable routing delivers
  that value without sacrificing the safe recommendation-only default for
  every existing user.
- **Alternatives considered:** a separate gateway product/repository
  (rejected: duplicates the routing core and the collector set, guarantees
  drift); silently extending machine-interface v1 with execution endpoints
  (rejected: breaks the frozen D-028 boundary and its clients); building the
  agent/orchestrator features clients sometimes ask for (rejected: explicit
  non-goal, scope creep with security exposure).
- **Boundary:** Product decision and documentation only (A0). No gateway,
  worker, adapter, UI or packaging implementation is authorized by this entry;
  implementation is delegated to M01–M10 under the A0 architecture (D-041
  through D-045).

### D-041 — Execution-gateway module architecture, server/worker responsibilities and durable state

- **Status:** Accepted
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#85 (A0); module issues #86–#95
- **Confidence:** Medium-high; module boundaries are frozen, internal module
  design belongs to each module issue.
- **Decision:** The execution gateway is specified as **logical module
  boundaries inside the existing Python package, not microservices**. The
  authoritative module map, responsibility boundaries, per-module input/output
  contracts and the existing-file-to-module mapping are
  [`docs/architecture.md`](architecture.md) (execution-gateway section). This
  decision freezes:
  1. **Responsibility separation.** Resource State/Registry/Collectors own
     observation (what exists, whether it is reachable, freshness, cost,
     pools — never routing). The Routing Core owns the pure deterministic
     decision (which executable target — never I/O, never provider parsing).
     The Execution Coordinator owns one execution's lifecycle (admission,
     concurrency reservation, dispatch, streaming, cancellation, usage
     accounting — never routing decisions, never provider parsing; providers
     are reached only through execution adapters). No module crosses another's
     boundary; the routing core stays import-clean of providers, network and
     subprocess exactly as today.
  2. **One server component, one native worker component.** Exactly one
     server process serves the OpenAI-compatible execution surface, the
     control API and the lightweight web UI (M09), and terminates the worker
     protocol. Exactly one native worker (Windows/Linux/WSL, M05) bridges
     localhost-only resources to the server through an outbound TLS/WSS
     connection. Module boundaries introduce **no** additional containers,
     databases or deployed services.
  3. **Server vs worker split.** The server holds server-side credentials
     (administrator configuration, provider API keys, client API keys, worker
     identities), aggregates state, makes routing decisions, coordinates
     execution and writes audit records. The worker holds only its per-device
     pairing identity and local allowlists; provider application credentials
     stay local to the worker host whenever possible (Codex auth remains
     provider-managed per D-018's boundary); the worker performs no routing
     decisions and enforces its local adapter allowlist even against server
     requests.
  4. **Durable state is minimal.** The server keeps one embedded durable
     store (SQLite-class single-file store inside its data directory) holding
     configuration state, identities, usage accounting and the bounded audit
     trail; no external database, cache or message-queue service is
     introduced. The store's schema is server-internal, not a public
     serialized contract; migrations are explicit and tested. In-memory
     operation remains valid for slices that need no durable state; the
     exact schema lands with the module that first needs it (M03/M09) under
     this requirement. Worker keeps only its identity file and local
     configuration.
  5. **U-003 assignment.** The deferred refresh/staleness policy is resolved
     by M01 (#86), scoped to the server's state store and its bounded
     polling/cache with explicit freshness semantics; the synchronous
     one-shot collection behavior of the local recommendation-only surfaces
     is unchanged.
  6. **Language and structure preserved.** The current implementation
     language, core code and package structure are kept; new gateway/worker
     modules sit beside the existing application layer. No new directory tree
     is imposed without evidence.
- **Reason:** The owner-approved extension must reuse the accepted routing
  core and collector discipline rather than fork them; logical boundaries
  inside one package keep a single deployable recommendation-only artifact
  while making each module independently implementable and reviewable.
- **Alternatives considered:** microservice decomposition per boundary
  (rejected: no demonstrated need, multiplies deployment and security
  surface); extending the existing collectors with routing knowledge
  (rejected: violates D-003/D-002 separation that has kept provider drift
  contained); a second selector for gateway requests (rejected: D-042 forbids
  a second scoring system).
- **Boundary:** Architecture and module contracts only. No runtime behavior
  is implemented or changed by this decision.

### D-042 — Route-decision contract, authorization precedence and the entitlement/quota-pool model

- **Status:** Accepted
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#85 (A0); implementation in M02 (#87)
  with M01 (#86) inputs
- **Confidence:** High for precedence and model semantics; field-level
  serialization is M02's to define under the A0 contract map.
- **Decision:** The routing core gains a **route-decision contract** for
  executable targets, defined in [`docs/architecture.md`](architecture.md)
  and reflected in [`docs/selection-policy.md`](selection-policy.md). This
  decision freezes:
  1. **Executable target, not model name.** A route decision identifies a
     concrete executable target that separates: the physical
     model/variant (`ModelIdentity`); the execution channel/surface
     (server-direct HTTP adapter, worker-bridged adapter, local CLI/app
     adapter); the entitlement in use (subscription-included, promotional,
     PAYG metered, prepaid credits, local/ungated); the quota pool(s) the
     entitlement draws from (confirmed shared pools referenced explicitly);
     and the client routing profile under which the decision was made. The
     same model name never implies any of these.
  2. **Entitlement and quota-pool semantics** (detailed in
     [`docs/capacity-model.md`](capacity-model.md)): every quota fact carries
     an observation class — `direct_observation`, `provider_telemetry`,
     `estimate`, `local_limit` or `unknown`; tokens reported by an adapter
     are never equated with subscription quota percentages; resources
     sharing one confirmed quota pool are never counted as independent
     capacity, and unconfirmed sharing is never assumed in either direction
     (the same subscription discovered through Desktop, CLI, Windows or WSL
     is not multiple pools, nor is one pool assumed without verification).
     A routing preference based on a promotion is distinct from proof that a
     specific execution qualifies for it (D-039 gating remains the proof
     path). Scarcity Router never assumes it observes all account usage
     happening outside the router.
  3. **Authorization precedence (frozen).**
     `administrator constraints > client authorization > request
     requirements > configured routing profile > explicitly selected
     target/model > optimization preferences`.
     Each layer may only narrow the space allowed by the layers above it; a
     client override may narrow permissions and must never expand
     authorization, provider access or spending limits. If the caller
     explicitly requests a concrete model/effort/target, it is pinned and
     **never silently replaced**: when a pinned target violates a stronger
     layer (unauthorized, incompatible or blocked), the request fails with
     an explicit error rather than being re-routed.
  4. **Profiles/aliases are bindings, not a second scoring system.**
     Administrator-defined profile aliases may occupy the `model` field of
     OpenAI-compatible clients, but each alias resolves to the existing
     task/profile requirement model (`model-policy.json` profiles and
     `TaskRequirement`). There is no second simplified scoring system and no
     mandatory LLM request classifier; capability constraints inferred from
     request structure (tools present, structured output requested) are
     compatibility requirements, not rankings.
  5. **Recommendation-to-execution binding.** A gateway-era route decision
     carries a `decision_id` and an executable-target reference for its
     selected candidate. A client that first used MCP `select` (or REST/CLI
     select) may pin that target reference in a subsequent gateway execution
     request; the gateway then runs **admission only** (authorization,
     limits, availability, compatibility) and never re-runs competitive
     ranking, so no unexpected second routing decision occurs. Frozen
     alongside: **a recommendation is not automatically a reservation, a
     capacity guarantee or an execution guarantee**; no capacity is reserved
     between select and execution unless a future explicit versioned
     decision adds reservations. D-022's bounded compound recommendation
     remains a contract, not an executor.
  6. **Existing semantics preserved.** Identical inputs and evaluation time
     still produce identical decisions (D-027/D-032/D-037); quota state
     never raises capability ratings; `/v1/select` and `simulate`
     semantics are preserved, and any extension flows through the additive
     machine-interface v1 rules (D-028).
- **Reason:** OpenAI-compatible clients supply almost no requirement
  information; correctness therefore depends on binding their three fields
  to the authoritative requirement/policy model and on separating the five
  target dimensions so quota, authorization and compatibility mistakes
  cannot hide inside a model string.
- **Alternatives considered:** routing on bare model names with
  provider-level entitlement lookup (rejected: the same name across
  channels/pools is exactly the failure mode the program exists to prevent);
  an LLM-based request classifier deriving requirements from prompt content
  (rejected: nondeterministic, prompt-inspecting, unnecessary); treating a
  recommendation as a reservation (rejected: no capacity guarantee can be
  made without provider-side reservations that do not exist).
- **Boundary:** Contract semantics only. No selector, policy or interface
  code changes here; M02 implements under this contract and M01 supplies the
  state inputs.

### D-043 — Execution contracts: ingress request, compatibility matrix, lifecycle, worker protocol and audit metadata

- **Status:** Accepted
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#85 (A0); implementation in M03 (#88),
  M04 (#89), M05 (#90), with matrix evidence from M06 (#91)/M07 (#92)
- **Confidence:** Medium-high; wire-level formats are module-owned, the
  semantic rules below are frozen.
- **Decision:** The execution surface's contracts are defined in
  [`docs/architecture.md`](architecture.md) and versioned per D-045. This
  decision freezes their semantic rules:
  1. **Request contract.** The minimum ingress is `GET /v1/models` and
     `POST /v1/chat/completions` with SSE streaming. Requests are validated
     for capability before any inference: unsupported capabilities are
     rejected before inference or routed only to a backend that actually
     supports and is authorized for them. The Responses API is a later
     explicit sub-scope with a documented supported subset; a fake
     `/v1/responses` that silently drops unsupported semantics is forbidden.
  2. **OpenAI compatibility matrix.** Compatibility is recorded per
     (adapter, adapter version, model/backend) across the dimensions:
     roles and conversation history, streaming, `tool_calls`, tool results,
     structured output, reasoning controls, context limits, error semantics,
     usage reporting and cancellation — each cell `PASS`, `PARTIAL`,
     `UNSUPPORTED` or `UNKNOWN` with dated evidence and tested version.
     `UNKNOWN` and `UNSUPPORTED` fail closed. An agentic CLI backend is not
     automatically an OpenAI-compatible backend; concatenating messages
     into a text prompt is not sufficient compatibility.
  3. **Execution lifecycle.** Admission → bounded concurrency reservation →
     dispatch → stream → completion/cancellation → usage accounting.
     Frozen rules: client disconnect/cancellation propagates to the selected
     backend where supported; the backend is never silently replaced after a
     response stream has started; retries after ambiguous execution state
     must not blindly duplicate inference consumption (exactly-once
     execution is not promised); one external request may cause multiple
     internal provider calls and usage/accounting represents this honestly.
     Client-supplied tools return to the CLIENT as `tool_calls`; the router
     never automatically executes client-provided tools as a local shell
     command, Codex MCP, ZCode MCP or any local tool.
  4. **Worker protocol.** One simple versioned message protocol over a
     single outbound TLS/WSS connection from worker to server: no inbound
     worker port, no manual worker-IP configuration, no routine certificate
     maintenance for ordinary users. Handshake performs protocol-version
     negotiation (incompatible versions fail safely), per-device
     authentication and heartbeat; message classes cover state reports,
     execute, stream chunks, cancellation and usage reports; reconnect is
     bounded with backoff and network loss must not automatically duplicate
     an already-started request. There is no generic `/shell`, `/ssh` or
     arbitrary-command message; the worker enforces its local adapter
     allowlist even if the server requests more.
  5. **Audit-metadata contract (minimal, frozen field set).** Each executed
     request records: request id, decision id, client/profile identity,
     routing-policy version, state snapshot identity/version, selected
     target, actually-executed target, adapter version, start/end time,
     result status, provider-reported usage, and estimated usage where
     applicable. The default audit trail contains **no prompt or response
     contents**; retention is bounded and administrator-configurable with a
     bounded non-zero default. Diagnostics remain redacted and allowlisted.
- **Reason:** These rules are the difference between an honest gateway and a
  silent-substitution proxy: capability truth per backend, explicit
  lifecycle limits, worker trust that never becomes remote code execution,
  and an audit trail that explains decisions without hoarding user content.
- **Alternatives considered:** optimistic capability normalization
  (rejected: fail-open compatibility is the classic silent-corruption
  failure of "OpenAI-compatible" backends); an inbound worker port with
  mTLS both ways (rejected: breaks NAT/VPN users, certificate maintenance);
  full prompt/response logging for debugging (rejected: privacy and
  retention burden; redacted diagnostics suffice).
- **Boundary:** Contract semantics only; M03/M04/M05 implement, M06/M07
  supply matrix evidence, M10 verifies end to end.

### D-044 — Security architecture of the execution-gateway server component

- **Status:** Accepted (explicit security decision required by D-009's
  extension rule and AGENTS.md for new network exposure, credential storage
  and write access); non-loopback transport rule amended in part by D-056
  (2026-09-27) — the explicit bounded same-host composed-listener
  local-transport tier only; worker transport and all cross-host traffic
  unchanged
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#85 (A0); distributed to M03 (#88)
  ingress, M04 (#89) outbound provider HTTP, M05 (#90) worker transport,
  M06 (#91)/M07 (#92) local runtime integrations, M09 (#94) administration,
  M10 (#95) E2E verification
- **Extends:** D-009; boundary notes added to D-030/D-031
- **Confidence:** High for the boundary rules; mechanism details (exact key
  formats, TLS library) are module-owned.
- **Decision:** The execution-gateway **server component** adds authenticated
  network surfaces with their own security decision; every
  recommendation-only surface keeps today's boundary unchanged. The complete
  threat model is [`docs/security.md`](security.md) (execution-gateway
  section). Frozen rules:
  1. **Three identity classes with separate credentials and permissions:**
     administrator, inference client, worker. No shared default password; no
     bearer secrets in URLs; issuance and revocation exist for each class;
     client API keys authorize inference, never administration.
  2. **Verified TLS everywhere; no `verify=false`.** The server's non-
     loopback listeners require TLS with verified certificates. Workers
     connect outbound over TLS/WSS and verify the server; the server never
     needs to reach a worker inbound. Plain-HTTP localhost exceptions are
     allowed only as explicit bounded administrator-configured origins
     (e.g. a loopback or LAN Ollama endpoint), never for
     credential-bearing requests to non-local origins.
  3. **Pairing/trust bootstrap is simple and explicit:** the administrator
     initiates pairing in the server UI, receives a short-lived one-time
     pairing code, enters it (plus the server URL) on the worker, and the
     worker receives a per-device credential with rotation and revocation.
     No manual IP allowlists, no shared fleet secret, no certificate
     signing ceremony for ordinary users.
  4. **Server-side credential storage is bounded and explicit:** provider
     endpoints and credentials come only from administrator configuration;
     OS-native secure storage is preferred where available and a
     permissioned file store (`0o600`, never world-readable) is the
     recorded fallback. This is the sole, explicit exception to the
     recommendation-mode "credentials are transient input" rule, and it
     exists only inside the server component's store. Credentials are never
     logged, never exported, never sourced from client request content, and
     never sent to non-configured origins.
  5. **Limits enforced at admission before dispatch:** request-body size,
     context/output size, concurrency, execution time and spending limits —
     administrator-configurable, with safe defaults.
  6. **Router-loop protection:** the router's own endpoint (and another
     router instance's endpoint) must not silently serve as a provider
     backend; configuring the server's own execution origin as a provider
     is refused, and ingress identifies gateway-originated traffic so
     chained routers fail loudly rather than loop.
  7. **SSRF and redirect discipline:** provider origins are fixed
     administrator configuration (no client-supplied URLs); credentials are
     bound to configured origins; `Authorization` is never forwarded across
     unsafe/cross-origin redirects (reject rather than follow).
  8. **Local-adapter isolation (M06/M07):** session, filesystem and tool
     isolation; no automatic access to user projects, arbitrary paths,
     shell, global MCP configuration, plugins, browser integrations or
     unrelated conversation history; a read-only sandbox alone is not
     presumed sufficient. No root/Administrator execution by default; no
     Docker socket mounting; no arbitrary repository mounting; no
     uncontrolled client-supplied subprocess flags or environment
     variables. Provider-managed credentials stay provider-managed
     (D-018 boundary unchanged).
  9. **Logging and audit:** no prompt/response logging by default; no
     secret logging; redacted diagnostics; the minimal audit metadata of
     D-043 with bounded retention; logs created by local runtimes on
     worker hosts are accounted for by the same hygiene rules.
  10. **Provider terms and subscription scope:** provider subscription and
      promotional terms are respected (U-009); several apps owned by one
      user must not automatically imply the right to share one personal
      subscription with multiple independent users — the server is scoped
      to one user's own resources, not a resale or multi-tenant quota
      pool.
- **Reason:** The gateway moves the product onto the model-request path and
  onto the LAN; that exposure is acceptable only with separate identities,
  verified TLS, explicit trust bootstrap, bounded credential storage and
  admission limits designed before implementation, not retrofitted.
- **Alternatives considered:** unauthenticated LAN deployment with a shared
  token (rejected: no revocation, no identity separation, breaks the
  spending-limit guarantee); mTLS for every client (rejected: ordinary
  OpenAI SDK clients cannot do client certificates; API keys are the client
  convention); storing credentials in environment variables or world-
  readable config (rejected: violates the existing storage discipline).
- **Boundary:** Security architecture only. Implementation and verification
  are distributed to the module issues above; M10's security acceptance
  scenarios are program blockers.

### D-045 — Machine-interface coexistence and the versioned OpenAI-compatible execution surface

- **Status:** Accepted
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#85 (A0); M03 (#88) implements,
  M08 (#93) guards
- **Amends:** D-028 (and the `docs/machine-interfaces.md` non-goals)
- **Confidence:** High.
- **Decision:** The existing machine-interface v1 and the new
  OpenAI-compatible execution surface are **separate contracts that never
  share a version**, and the frozen v1 surfaces are preserved:
  1. **Machine-interface v1 is untouched.** `GET /healthz`, `GET /v1/status`,
     `POST /v1/select`, `POST /v1/simulate` on the loopback REST adapter,
     the stdio MCP tools and the CLI keep their frozen semantics, paths,
     envelopes and loopback/unauthenticated boundary (D-028/D-030/D-031).
     Additive evolution continues only under the D-028
     backwards-compatibility rules.
  2. **The OpenAI-compatible execution surface is a new, separately
     versioned contract** ("execution surface v1"): `GET /v1/models` and
     `POST /v1/chat/completions` (plus SSE), served by the authenticated
     server component. Its `/v1/` prefix is the OpenAI client convention
     and is **not** machine-interface v1; the two path sets are disjoint
     (`/healthz`, `/v1/status`, `/v1/select`, `/v1/simulate` vs
     `/v1/models`, `/v1/chat/completions`), so one listener may serve both
     in server deployments without ambiguity, but the contracts, versions,
     error vocabularies and security boundaries remain separate documents.
     Execution-surface errors follow OpenAI-compatible client conventions;
     they never reuse or extend the closed `invalid_request`/
     `internal_error` machine-interface vocabulary.
  3. **The loopback REST v1 adapter is never the execution server.** The
     execution server is a distinct component with its own listener
     defaults, TLS and authentication (D-044); it is never produced by
     relaxing the frozen adapter's binding or endpoint set. In server
     deployments, machine-interface-style control operations (status/
     select/simulate equivalents and administration) are exposed through
     the server's authenticated control API with equivalent semantics
     under the M08 parity rules — same core, explicitly versioned.
  4. **The parity requirement extends, not forks.** The M08 guardrail suite
     keeps `direct == CLI == REST == MCP` green throughout the program and
     extends it to cover gateway-era additive fields; server-mode control
     responses remain semantically equal to local ones for equivalent
     state/policy. The optional remote bridge (M08) is explicit
     configuration with explicit failure — a configured remote server that
     fails is surfaced as an error, never silently degraded to local state.
  5. **Versioning discipline.** Execution-surface v1 evolves additively
     within its version; any incompatible change requires a new major
     version and an explicit migration decision, exactly like
     machine-interface v1. The worker protocol carries its own independent
     protocol version with negotiation (D-043).
- **Reason:** Existing users and the M08 parity suite depend on frozen v1
  semantics; OpenAI-compatible clients depend on standard OpenAI paths.
  Naming the two contracts separately and keeping their path sets disjoint
  satisfies both without compatibility serializers or silent semantic
  mixing.
- **Alternatives considered:** extending machine-interface v1 with
  `/v1/chat/completions` (rejected: an execution endpoint inside an
  unauthenticated loopback contract is a security contradiction and a
  semantic category error); versioning the execution surface as
  machine-interface v2 (rejected: implies a migration relationship that
  does not exist — the contracts serve different client populations);
  requiring a separate port or hostname for the execution surface
  (deferred to deployment choice, not contract: the contract separation is
  what is frozen here).
- **Boundary:** Contract-coexistence rules only; no endpoint is implemented
  by this decision.

### D-046 — CI and release-engineering foundation: development CI on Forgejo, public releases from stable main

- **Status:** Accepted
- **Date:** 2026-09-19
- **Issue:** BioMedical-IT/scarcity-router#97; consumed by M10 (#95), precedes
  M01–M09 implementation
- **Confidence:** High.
- **Decision:** CI and public release engineering are governed by one
  authority split and one trust boundary, detailed in
  [`docs/release-engineering.md`](release-engineering.md):
  1. **Forgejo is the only development-CI authority.** Forgejo Actions runs
     workflow `ci`, job `check` (the stable required-status-check name for
     `develop` branch protection) on every PR to `develop` and every push to
     `develop`. It executes the documented validation gate plus
     `make package-check` — the repository-authoritative build, inspection
     and isolated-install smoke — and keeps no separate test list. GitHub
     hosts exactly one workflow, the tag-driven public release pipeline; no
     duplicate development CI exists there.
  2. **The CI trust model is frozen:** pull-request code is untrusted; PR
     jobs run with `contents: read` only, receive no provider or publishing
     secrets, and get no privileged runner access (no Docker socket, host
     mounts, privileged containers or broad private-network reachability).
     Publishing never runs from pull-request events, and release authority
     is separate from development CI. Deterministic tests never require
     secrets.
  3. **Public releases originate only from stable `main` through deliberate
     human SemVer tags `vX.Y.Z`.** The release workflow fails closed unless
     the tag is valid SemVer, the package version equals the tag version
     (single source literal `__version__` in `scarcity_router/__init__.py`),
     the tagged commit is reachable from `main`, the artifacts are built from
     that exact commit in the same run, and the artifacts pass
     `make package-check` before publication. Versions are never bumped
     automatically and `develop` is never promoted automatically.
  4. **Publication uses short-lived identities only:** GitHub artifact
     attestations (Sigstore, OIDC) and PyPI Trusted Publishing; no long-lived
     PyPI token may be introduced. Every release carries `SHA256SUMS`.
     External configuration that cannot live in Git (PyPI trusted publisher,
     the protected `pypi` environment, the Forgejo runner boundary, and
     `develop` branch protection) is recorded as explicit owner actions,
     never claimed as configured.
  5. **Future artifact contracts are recorded, not faked:** the GHCR server
     image (`ghcr.io/creatidy/scarcity-router`; tags `X.Y.Z`, `X.Y`,
     `latest` = latest stable only; amd64 + arm64 when justified) and the
     Windows worker packages (`scarcity-worker-X.Y.Z-windows-x64.msix`/
     `.zip`; Windows runners; MSIX preferred subject to evidence; code
     signing for release quality) have frozen contracts and insertion points
     in the release workflow, but no artifacts, no placeholder binaries and
     no simulated publish jobs until a real supported artifact exists.
  6. **Linux/WSL Python installation after the first PyPI publication** is
     `uv tool install scarcity-router` with `pipx` as the conventional
     alternative; no custom apt/RPM/pacman repositories; a Homebrew tap is
     deferred; Python distribution stays distinct from native Linux-worker
     packaging.
- **Reason:** Untrusted development input must never equal release authority,
  and the release path must fail closed against every condition it cannot
  verify. Landing the foundation before #86–#95 implementation keeps CI/CD
  architecture out of the module issues, and the honest implemented/future
  artifact split continues the U-008/U-009 discipline against documented
  fiction.
- **Alternatives considered:** GitHub as a second development-CI authority
  (rejected: duplicate runs, configuration drift, wider attack surface);
  automatic releases from `develop` or automatic version bumps (rejected:
  `main` must stay stable and human-controlled); a long-lived PyPI API token
  (rejected: Trusted Publishing/OIDC is available); custom Linux package
  repositories (rejected: maintenance burden without a use case); bespoke
  artifact signing (rejected: attestations plus checksums satisfy the
  provenance need without new infrastructure).
- **Boundary:** Infrastructure and contracts only. No release is performed by
  the foundation; no runtime Scarcity Router behavior changes. The only
  tooling change is making `tools/package_check.py` read its expected version
  from the authoritative source literal so the same smoke check validates
  release builds of any version.

### D-047 — M07 closeout: no ZCode execution adapter; Stage 2 NO-GO

Historical closeout: its Stage-2 NO-GO was superseded by D-061 and the
implemented D-063 path. D-068 / U-014 now record the conflict between that
path's workspace authority and shared-system ownership; this does not erase
the original terms/interface evidence or silently remove the adapter.

- **Status:** Accepted (owner product decision)
- **Date:** 2026-09-20
- **Issue:** BioMedical-IT/scarcity-router#92 (M07); resolves U-013
- **Confidence:** High.
- **Decision:** M07 Stage 1 is complete — the dated feasibility evidence is
  [`docs/zcode-adapter-stage1-evidence.md`](zcode-adapter-stage1-evidence.md)
  (sources retrieved 2026-09-19; local runtime 3.14.0; no live inference
  probes) — and, after reviewing that evidence, the owner decided **NO-GO /
  cancelled for M07 Stage 2**: no ZCode execution adapter is planned.
  1. **No supported programmatic surface.** Stage 1 found no official,
     supported ZCode CLI, public execution API, SDK, headless execution
     surface or other stable programmatic trigger suitable for Scarcity
     Router (evidence doc sections 2, 8).
  2. **Undocumented internals are explicitly not an acceptable
     implementation path.** Integrating through the runtime's internal
     IPC/private mechanisms (the `desktop-attached-remote` Unix-socket path)
     or through unofficial wrappers is out of bounds for this Apache-2.0 OSS
     project; reverse engineering the IPC would also violate vendor terms.
  3. **Vendor terms.** Proxy-style automation of the ZCode runtime is not
     sufficiently supported by the vendor terms without explicit written
     authorization (terms effective 2026-06-15, re-verified 2026-09-19;
     evidence doc section 5).
  4. **Reopen condition.** M07 may be reconsidered only when ZCode ships an
     official supported programmatic interface (CLI, API, SDK or headless
     automation surface) — or another official supported integration surface
     becomes available — AND the applicable vendor terms permit the intended
     use. There is no repository-side polling or monitoring code; this
     trigger is evaluated from external vendor observation, and any reopening
     goes through a new superseding decision.
  5. **ZCode Desktop is not Z.ai API access.** This decision concerns only
     the ZCode desktop application as an execution backend. Z.ai Coding Plan
     execution remains part of the generic supported HTTP-provider path owned
     by M04 (#89) through the vendor-documented OpenAI-compatible endpoint —
     distinct resource and entitlement per D-042, terms suitability under
     U-009. The M07 NO-GO does not remove Z.ai HTTP/API support.
  6. **History preserved.** The Stage-1 evidence document, U-013's question
     list and answer provenance, and all prior decisions remain unchanged
     historical records; no milestone is renumbered.
- **Reason:** The Stage-1 bottom line was a research recommendation; this
  entry records the owner's subsequent product decision, which is
  authoritative. Wrapping an undocumented desktop runtime would couple a
  public repository to an unstable internal mechanism the vendor neither
  supports nor licenses for this use, while the supported
  subscription-backed Z.ai execution channel already exists through the M04
  generic adapter path.
- **Alternatives considered:** an experimental-only ZCode track under
  written vendor consent, full D-044 containment, exact version pinning and
  honest accounting (not taken: it still requires vendor authorization the
  owner has not obtained, and the evidence bottom line recommends against
  it); continuing through the unofficial `zcode-cli` wrapper (rejected:
  terms exposure, no redistribution rights, silent version drift); leaving
  #92 open (rejected: it would misrepresent cancelled Stage 2 as active
  implementation work).
- **Boundary:** Program closeout only — documentation, decision records and
  Forgejo issue state. No runtime behavior, no adapter code, no contract
  change; recommendation-only and execution-gateway contracts are untouched.

### D-048 — M09 implementation choices: control/UI stack, durable store format and administrator authentication

- **Status:** Accepted (implementation-level choices delegated by
  D-013/D-041/D-044; issue BioMedical-IT/scarcity-router#94)
- **Date:** 2026-09-20
- **Issue:** BioMedical-IT/scarcity-router#94 (M09)
- **Confidence:** High for the store and auth mechanisms; the minimal-UI
  decision is a deliberate D-013 non-choice, recorded with the evidence
  the issue required.
- **Decision:** M09 lands the server component's administration surface
  with these concrete choices (full contract:
  [`docs/control-surface.md`](control-surface.md)):
  1. **One server process, injected control plane.** The M03 execution
     server accepts an optional control-plane attachment
     (`GatewayControlSurface` protocol) and dispatches the control paths
     to it; the composition entry point is
     `python -m scarcity_router.control_server`. No second deployed
     administration service exists, and without an attached control plane
     the server behaves exactly as M03 defined it.
  2. **Web UI stack: none.** Server-rendered standard-library HTML with
     one inline stylesheet; no frontend framework, no client-side build,
     no JavaScript requirement, zero new runtime dependencies. Evidence
     (the D-013 justification the issue required): every administrator
     flow is one form plus one table over an authenticated JSON core;
     interactive richness (drag-drop, live charts, optimistic editing)
     appears in no flow; a framework would add a build toolchain, a
     shipping bundle and a CSP/script surface to a security-sensitive
     admin boundary for no demonstrated need. The stdlib `http.server`
     already serves the M03 surface, so the marginal cost of
     server-rendered pages is a few pure functions.
  3. **Durable store: stdlib `sqlite3` single file** (D-041's
     SQLite-class embedded store, no new dependency), one connection
     guarded by a lock, `synchronous=FULL` transactional writes,
     explicit `schema_migrations` table with ordered one-transaction
     migrations and fail-closed refusal of future versions, directory
     `0o700` / file `0o600` permissioned storage (the recorded D-044
     fallback; OS-native storage remains the preferred alternative where
     a deployment provides it). Administrator passwords are PBKDF2
     (HMAC-SHA256, per-instance salt) verifiers; session tokens, CSRF
     tokens, client keys, worker tokens and pairing codes are stored
     only as SHA-256 hashes with constant-time comparison; provider
     credentials are the sole plaintext values and live in one dedicated
     table read only by the dispatch seam — never by export, listing or
     diagnostics.
  4. **Single source of truth.** The store's configuration document is
     the only authoritative copy of administrator configuration; the
     secret-free export is a projection of that row. The M03-style
     client-keys FILE remains a valid headless input for the M03-only
     entry point, and `--import-client-keys` performs a one-time,
     never-overwriting migration of its hashes into the store.
  5. **Diagnostics are shared and offline.** One module produces the
     report for both the `/control/diagnostics` endpoint and the new
     additive `scarcity-router doctor` CLI command (realizing the
     deferred D-016 doctor concept); it reads stored state only — never
     a collector, adapter dispatch or inference request — reports each
     resource through the closed detected/authenticated/
     protocol-compatible/available/eligible/promotion-confirmed ladder
     with per-stage remediation, and redacts by construction.
- **Reason:** The issue's goal is install-and-operate without
  understanding internal topology or hand-editing files, under A0's
  security architecture; the smallest mechanism that satisfies each
  domain was chosen so the audit surface (one SQL file, no framework,
  no JS) stays reviewable by one person.
- **Alternatives considered:** a JavaScript frontend framework or
  htmX-style layer (rejected: no demonstrated need, D-013; adds a build
  and script surface to the admin boundary); JSON/flat-file
  configuration instead of SQLite (rejected: no transactional
  crash-safety, no bounded audit retention, concurrent admin/session
  writes need locking anyway); OS keyring as the primary credential
  store (deferred: correct D-044 preference where available, but no
  portable stdlib access exists; the permissioned file is the recorded
  fallback and the retrieval seam is injectable); admin bearer tokens in
  URL query for CLI convenience (rejected outright: D-044 forbids bearer
  secrets in URLs).
- **Boundary:** Implementation choices for issue #94 only. No selector,
  routing, provider or frozen-interface change; M10 owns packaging,
  installers and end-to-end acceptance.

### D-049 — Wave integration: ONE pairing system (M05 mechanics) and configuration-composed execution adapters

- **Status:** Accepted (M04/M05/M09 integration wave,
  `program/m04-m05-m09-parallel`; resolves the cross-workstream conflict
  the parallel merges created)
- **Date:** 2026-09-20
- **Issue:** the M04 x M05 x M09 integration wave (issues #89/#90/#94)
- **Confidence:** High — the conflict was structural (two independently
  built pairing systems), the reconciled design keeps every frozen
  contract intact, and the migration is explicit and tested.
- **Conflict:** M09 shipped an administration-facing worker-pairing
  surface (its own `worker_pairings` tables, pairing-code issuance AND
  an HTTP redemption endpoint) built on the assumption M05's transport
  would consume it later; M05, unable to see M09, built its own complete
  pairing system (code redemption inside the verified-TLS protocol
  handshake, `WorkerIdentityStore` + `WorkerAdminService` +
  `WorkerEndpoint`). The wave forbids two pairing systems; a choice was
  forced.
- **Decision:**
  1. **M05's mechanics are the sole pairing system.** M09's
     `/control/workers` endpoints and the workers UI page delegate to
     `WorkerAdminService`/`WorkerEndpoint` (issue, list, revoke,
     rotate). Redemption is ONLY the protocol handshake — the HTTP
     `/control/worker-pairing/redeem` endpoint is removed; admin code
     ISSUANCE stays in the control API/UI. Liveness display comes from
     the endpoint's real session table and authentication stamps, not
     from a second bookkeeping table.
  2. **The superseded M09 `worker_pairings` table is DROPPED by store
     schema version 2** (explicit, tested migration). No data conversion
     exists or is meaningful: that table held only M09-format code/token
     HASHES whose redemption path is retired, and M05 hashes with a
     per-store pepper salt that cannot reproduce them; pending codes and
     revoked rows carry no convertible state. Every unrelated table
     (configuration, administrator identity, sessions, client keys,
     provider secrets, audit) is untouched.
  3. **ONE Ollama translation.** M05's provisional worker-side
     translation is replaced by an adaptation of the shared M04
     translation core on the `ollama` preset's evidenced policy
     (`worker_local_translation.OpenAICompatibleLoopbackTranslation`);
     the M05 `LoopbackTranslation` protocol remains as the test seam.
  4. **Execution adapters are composed only from M09 administrator
     configuration** (`server_composition.py`): the M04 HTTP adapter
     from provider endpoints plus store-held credentials (dispatch-only
     reader), the M05 worker-bridged adapter from resource→worker
     bindings plus the declared worker-local adapter id; validation
     fail-closed (preset resolvable, origin parseable, worker known);
     the default deployment composes nothing. The composed server runs
     the optional M05 worker-protocol listener (off by default, TLS
     beyond loopback) with heartbeat liveness reaping. Resource→worker
     ownership comes only from M09 administrator configuration.
     Authenticated state reports establish observations/liveness but
     never execution ownership.
- **Reason:** D-041 assigns worker identity to the server's durable
  state and D-044 defines the pairing bootstrap as a one-time code
  redeemed over verified TLS — M05 implemented exactly that contract,
  while M09's HTTP redemption reduced the trust bootstrap to a
  bearer-style HTTP POST. Keeping M05's mechanics preserves the
  security design; keeping M09's admin surface (issuance, listing,
  revocation, rotation) preserves the operability M09 delivered. The
  migration drops only data whose consuming protocol no longer exists.
- **Alternatives considered:** keeping both systems (rejected outright:
  two pairing systems violate the wave's one-system requirement and
  would allow pairing-code redemption over plain HTTP); embedding M05's
  tables inside the M09 `ServerStore` (rejected: M05's store is a
  reviewed, permissioned, peppered unit shared with the standalone
  endpoint entrypoint; merging would touch its reviewed hash discipline
  for no functional gain); one-time conversion of M09 pairing rows into
  M05 identities (rejected: impossible without storing or cracking
  hashes — M09 rows hold unsalted SHA-256 of tokens whose presentation
  path is retired; re-pairing is a one-form operation); making the M09
  store schema absorb a version-less table ignore (rejected: fail-closed
  migration discipline requires an explicit version bump with a tested
  migration).
- **Boundary:** Integration of the three merged workstreams only. No
  selector, routing-core or coordinator change; frozen surfaces
  (`server.py`, `machine_api.py`, `mcp.py`) byte-identical; `cli.py`
  additive doctor behavior only re-pointed at the surviving pairing
  store; no M10 packaging work.

### D-050 — Server-direct availability observations: readiness probing wired to the M01 refresh contract

- **Status:** Accepted (v0.1.0 release-readiness program,
  `release/v0.1.0-readiness`; fixes the first-run execution blocker the
  program's audit found)
- **Date:** 2026-09-21
- **Issue:** release-readiness audit of `develop` @ `9d6192e` (Phase 4
  first-run acceptance; follow-through of the M01 (#86)/M03 (#88)
  availability design)
- **Confidence:** High — the composed server shipped with no production
  path that ever observes a `server_direct_http` resource, so every
  such resource was permanently `resource_never_observed` and every
  pinned execution failed `503 target_unavailable`; the M10 e2e masked
  this by injecting healthy observations through the test seam. The fix
  uses only seams and contracts that already existed (the M01
  `refresh_due` request-loop contract, the M04 adapter's quota-free
  readiness probe, `apply_resource_observation`) and is pinned by new
  no-injection e2e tests.
- **Decision:**
  1. **The request loop observes due server-direct resources.** Per the
     M01 contract ("there is no background refresh; the server's
     request loop calls `refresh_due`"), the composed server's execution
     ingress calls the control plane's `prepare_execution_admission`
     before admission: every enabled, bound, composed
     `server_direct_http` resource whose polling cadence is due is
     probed once through the M04 adapter's quota-free readiness probe,
     and the outcome is recorded through `apply_resource_observation`.
     No background poller thread exists.
  2. **Default polling cadence for server-direct registrations.** A
     registration without an explicit `poll_interval_seconds` gets
     300 s at the configuration boundary (server-side policy is
     authoritative per M01); an explicit administrator value always
     wins. Worker-reported resources are unaffected (the M05 transport
     observes them).
  3. **Reachability probing on the DOCUMENTED endpoint path.** Presets
     with an evidenced native health endpoint (Ollama: `GET /api/version`)
     keep probing it. Presets without one are probed with a GET on
     their documented chat endpoint path — no undocumented provider
     endpoint is invented and no inference quota is consumed. Any
     well-formed HTTP answer records health `ok` with the exact status
     in the probe note (availability is the fact being observed;
     capability, quota and usage facts are untouched); `401/403` record
     `auth_required`; `404/410` record `schema_changed` (the configured
     origin does not serve the documented path); transport/TLS/timeout
     failures record `unavailable`. Nothing observed (no binding, no
     composed adapter) leaves the resource honestly unobserved.
  4. **The connection test records its probe result** as the resource's
     observation, so the diagnostics remediation ("run the connection
     test to probe now") is a real action, and the acceptance ladder
     reflects what the probe saw.
  5. **Z.ai Coding Plan preset endpoint path corrected** to the
     documented base URL path (`/api/coding/paas/v4/chat/completions`):
     administrators configure a bare origin, so the preset path must
     carry the documented base path — the rule the OpenRouter preset
     already followed. The evidence reference (docs.z.ai devpack
     quick-start, retrieved 2026-09-20) is unchanged and now actually
     honored end to end.
- **Reason:** A release-blocking first-run defect: the documented
  onboarding flow (configure provider → configure resource → issue
  client key → execute) dead-ended in a permanent `503
  target_unavailable` with a remediation ("wait for its collection
  cadence or trigger a health check") that no action could satisfy.
  Recording observed reachability is honest telemetry — it fabricates
  no capacity and changes no capability rating — and it completes the
  designed-but-unwired M01 refresh seam instead of weakening the
  fail-closed availability gate.
- **Alternatives considered:** synthesizing "healthy" observations from
  configuration alone (rejected: fabricates health telemetry the server
  never observed — violates the fail-closed collector discipline);
  dropping the availability gate for pinned execution (rejected: a
  routing-semantics change forbidden at this stage and it hides real
  outages); probing provider-documented `GET /models` endpoints on API
  presets (rejected for now: adds provider-edge evidence obligations
  without unblocking the preset that has no documented models endpoint
  — the bare-endpoint GET achieves the same reachability fact uniformly);
  deriving observations from real executions (rejected: circular — the
  first execution is exactly what the never-observed gate blocks).
- **Boundary:** Availability-observation plumbing only. No routing-core,
  coordinator, contract-version or serialized-contract change; the
  frozen recommendation-only surfaces are untouched; worker-bridged
  observation (M05 reports) untouched; compatibility-matrix cells and
  their evidence untouched.

## Unresolved decisions

### U-001 — Codex binary discovery and compatibility

- Which installation sources and minimum versions are supported in M1?
- How is the selected binary made visible without exposing unrelated paths?
- Evidence needed: discovery experiments outside the tested VS Code extension.
- **Status:** Narrowly resolved for M1 (2026-09-03); residuals below
- **Decision:** Supported discovery is exactly the VS Code ChatGPT
  extension layout: non-symlink `openai.chatgpt-*` directories under
  `~/.vscode/extensions` or `~/.vscode-server/extensions` (the
  remote-server layout is the directly evidenced PoC environment), scanned
    read-only, ordered deterministically by extension version descending on
    Linux x86-64; Linux ARM64 and Darwin are unsupported until a working
    descriptor-bound execution
   strategy is evidenced. A
  candidate is usable only when its intermediate `bin/<platform>`
  directories and package/executable paths are non-symlink validated beneath
  the selected root, its `codex` file is regular and executable, and a
  duplicate-key-rejecting `codex-package.json` beside it
  validates `layoutVersion` 1 and `variant` `codex`. No installation maps
  to `unavailable`; an unusable installation maps to `unsupported`. There
  is no PATH search, no browser-profile inspection, no install/upgrade, no
  user-configuration mutation, and no generic binary-search framework.
- **Evidence:** 2026-09-03 reconnaissance recorded in
  `docs/poc-evidence.md` ("2026-09-03 M1 Codex collector reconnaissance"):
  the observed extension/package layout, `codex-cli 0.151.0-alpha.7.2`
  matching the PoC, JSONL framing facts, and the absence of a PATH `codex`.
- **Visibility:** the selected binary path, extension version and codex
  version are validated in-process but deliberately not surfaced: the v2
  capacity contract (U-002) has no field for them, and v2 diagnostics are a
  frozen allowlist. Reporting the selected binary/version safely is
  deferred to the M1 `doctor`/`status` work under a future decision.
- **Residuals:** (a) minimum/maximum codex version policy — no version gate
  is enforced. The package `layoutVersion` validates only the installation
  *filesystem layout* during discovery; it is **not** a protocol
  compatibility pin. The real protocol compatibility boundary is runtime
  validation: strict JSONL framing plus the deliberately validated
  `RateLimitSnapshot` shape (U-010), which fails closed to
  `schema_changed`/`unknown` on any drift; (b) other installation sources
  (npm `@openai/codex`, standalone binaries, other editors' extension
  roots) are unsupported until separately evidenced; (c) platform
   directories other than the directly evidenced Linux x86-64 directory are
   unsupported until descriptor-bound execution is evidenced; (d) OpenAI
   app-server failure
  wire shapes (auth required in particular) remain uncaptured, so protocol
  error responses normalize to `unknown` rather than a more specific
  status.

### U-002 — Exact first serialized capacity contract

- **Status:** Superseded by D-017 (2026-09-05)
- **Date:** 2026-09-02
- **Decision:** The superseded M1 adapters targeted an internal v1 capacity
  contract with provider-independent windows, safe diagnostics and no raw
  provider data. Its detailed historical shape is retained only in repository
  history; the current internal contract is v2 in `docs/capacity-model.md`.
- **Reason:** Two independent subscription adapters need the same provider-free
  semantics while Z.ai and Codex wire formats evolve independently.
- **Boundary:** This remains an internal adapter/core contract, not REST, MCP or
  CLI versioning. U-003 owns refresh and staleness policy; M2 owns scarcity and
  selection.

### U-003 — Refresh and staleness policy

- **Status:** Resolved (2026-09-19, issue #86 / M01, under D-041's
  assignment); the synchronous M1 decision below is unchanged
- **Decision (M1, 2026-09-05, unchanged):** Every `status` invocation performs a fresh sequential collection
  and establishes one canonical UTC millisecond `retrieved_at` immediately for
  that observation attempt. The same value is passed to OpenAI and Z.ai;
  provider observations are never independently timestamped.
- **Resolution (2026-09-19, issue #86):** The deferred retained-state and
  staleness remainder is implemented as explicit, bounded per-resource
  freshness in `scarcity_router/resource_state.py`, scoped to the server's
  in-memory resource registry (D-041):
  1. **Administrator policy is authoritative.** Every resource's
     administrator registration carries a required positive
     `freshness_ttl_seconds` and an optional `poll_interval_seconds`; that
     registration policy is the server's freshness/polling authority.
     Observation documents (including worker reports) carry only
     `observed_at` — no policy fields — so an accepted observation can
     never enlarge its own freshness window or change its polling cadence.
     The registry evaluates every observation against its registration's
     TTL, and configured capabilities/cost are registration-owned the same
     way: one canonical value per resource, no silent observation
     override.
  2. `classify_freshness` evaluates each observation against an explicit,
     injectable instant: fresh while its age is at most the registration
     TTL, stale strictly beyond. A future-dated observation is rejected at
     application time and fails closed at evaluation instead of being
     treated as fresh; producing server-comparable observation times (and
     any clock-skew tolerance protocol) is the reporting side's
     responsibility (M05). Registry reads expose exactly `fresh`, `stale`
     or `never_observed` per resource; staleness never rewrites an
     observation's own health status, and stale or unknown state is never
     read as usable, zero or full.
  3. Polling is bounded and pull-driven: a resource with a configured
     `poll_interval_seconds` is `refresh_due` when it has never been
     observed or its last observation is at least that old; the server's
     request loop (M03) decides when to act on it. No background threads,
     timers or daemons exist at this boundary.
  4. The registry is deliberately in-memory; the durable SQLite-class
     server store remains D-041/M03/M09 scope and no external cache,
     database or message-queue service is introduced.
  Alternatives considered: a background refresh daemon (rejected: hidden
  concurrency and nondeterministic behavior in a first version; the
  pull-driven contract gives M03 the same effect explicitly); one global
  fixed TTL (rejected: freshness policy is per-resource administrator
  configuration, and a global default would hide real per-surface
  differences such as local Ollama health versus provider telemetry);
  retention of freshness/polling policy on observation documents (rejected
  in review: it let a worker-reported observation redefine how long its
  own state is treated as fresh — policy belongs to the administrator
  registration alone); retaining snapshots durably now (rejected: no
  evidenced need before the M03/M09 server store exists, and persisted
  state would need its own explicit migration story).
- **Boundary:** This resolution is scoped to the server's resource-state
  registry. The recommendation-only surfaces keep their synchronous
  fresh-collection behavior (no cache, no TTL) exactly as the M1 decision
  above defines it.
- **Residual:** Concrete TTL/polling defaults for real deployments are
  administrator-configuration territory (M09) and should be validated
  against observed collector latency/reliability when the server ships
  (M03/M10).

### U-004 — Z.ai reset metadata and schema drift

- **Status:** Resolved (narrowed residual remains), 2026-09-01
- **Decision:** The reset-field mapping is fixed to `nextResetTime`, a
  13-digit epoch-**millisecond** value carried by every observed window. Window
  identity is the validated `(type, unit, number)` combination:
  `{(TOKENS_LIMIT,3,5): five-hour tokens, (TOKENS_LIMIT,6,1): weekly tokens}`.
  A `TIME_LIMIT` entry is a distinct non-token window and is not a tokens window.
  The future adapter reports any unlisted `(unit, number)` (or a `TOKENS_LIMIT`
  missing `unit`/`number`) as an **unknown** window with preserved raw fields,
  and never defaults a percentage to 0 or 100 — the unknown-window policy from
  `docs/capacity-model.md` governs selection. `percentage` is the **used**
  percentage (evidence-backed via the `TIME_LIMIT` counter triple).
- **Evidence:** 2026-09-01 M1 reconnaissance recorded in
  `docs/poc-evidence.md` ("2026-09-01 M1 reconnaissance") and the redacted
  fixtures in `tests/fixtures/zai-coding-plan/` (known, unknown-window,
  missing-weekly, degraded-values, schema-changed and auth-failed shapes).
- **Narrowed residual (not blocking M1 collector):** (a) confirm used-orientation
  with a second-snapshot check that `percentage` moves with consumption;
  (b) treat the `(unit, number)` mapping and `nextResetTime` cadence as
  provider-specific evidence, not permanent constants, and re-verify on schema
  change; (c) exact `TIME_LIMIT` counter semantics (`usage`/`currentValue`/
  `remaining`) are observed but only the used/remaining reading is relied on.

### U-005 — Local runtime inspection contract

- **Status:** Superseded by D-017 (2026-09-05)
- **Decision:** Earlier M1 work explored a read-only local runtime inspection
  contract and a bounded transport implementation. Those implementation and
  evidence decisions are historical only; no local runtime is a supported
  Scarcity Router input after D-017.

### U-006 — Initial capability ratings and profile thresholds

- No exact model scores are accepted yet.
- Evidence needed: documented benchmark/experience sources, dated model
  versions, confidence and owner review during M2.
- **Status:** RESOLVED by M2c / D-025 (2026-09-06). The four-model catalog
  (`model-catalog.json`) and the eight calibrated task profiles
  (`model-policy.json`, `calibrated_requirement`) are populated with
  provenance, confidence and rationale, and are pinned by calibration
  acceptance tests (`tests/test_model_calibration.py`) and documented in
  `docs/model-calibration.md`. Future rating changes follow D-025's update
  governance.

### U-007 — Scarcity parameters and policy boundaries

- Validate `(1-r)^2`, label thresholds, reservation boundary behavior and
  unknown ordering through scenario tests before M2 acceptance.
- Reset proximity is preserved but not included in the first formula.
- **Status:** RESOLVED by M2d / D-026 (2026-09-06); aggregation amended by
  D-037 (2026-09-13). The penalty function
  (`penalty_units = (100 - remaining_percent)^2` on integer scale 10000),
  the exact label boundaries, the most-restrictive multi-window/multi-scope
  aggregation, the reservation comparison semantics (strict `<` threshold,
  minimum task level, scope-targeted rules) and the unknown-capacity policy
  boundary (no numeric unknown penalty; `degraded`/`strict` modes) are now
  frozen and scenario-tested in `tests/test_scarcity.py` and
  `tests/test_resource_policy.py`. Profile minima were already resolved
  separately by D-025 (resolving U-006). D-037 narrows the aggregation to
  most-restrictive *within* each window role and blends the roles.

### U-008 — Package, CLI and final project name

- Decide only after a collision search and before publishing an installable M1.
- **Status:** Narrowly resolved for M3 by D-028 (2026-09-06):
  `scarcity_router` is the stable Python module/package identity, and
  REST/MCP development entry points remain module-based until packaging
  proves necessary. The final branded package/executable name remains
  unresolved until the release-time collision search.
- **Status update (2026-09-09, D-034):** resolved for local deployment —
  the distribution is `scarcity-router` `0.1.0` with the three console
  scripts. Open only for the public-index collision search and any
  publication naming.

### U-009 — Provider terms and public supportability

- Confirm that public distribution of each collector is compatible with current
  provider terms and maintenance expectations before release.

### U-010 — Codex rate-limit snapshot semantics under v2

- **Status:** Resolved, 2026-09-03 (updated twice same day after schema
  review against the exact tagged schema `rust-v0.151.0-alpha.7.2`)
- **Decision:** The OpenAI adapter validates the complete evidenced
  `GetAccountRateLimitsResponse` envelope and normalizes it under the
  existing v2 contract as follows:
  - **Envelope.** For input deserialization, the JSON Schema requires only the
     `rateLimits` member: missing is drift (`schema_changed`).
     `rateLimitsByLimitId` and `rateLimitResetCredits` are nullable optional
     members, so missing and explicit `null` are accepted input states. The
     tagged Rust serializer does not skip these `Option` fields and the
     TypeScript shape requires both keys; the normal tagged success processor
     emits the map. When the map is present, its exact `codex` mirror is
     required and must equal top-level `rateLimits`; a map without that mirror
     is drift. `rateLimits`
    is required to be the nine-member snapshot (`limitId`, `limitName`,
    `primary`, `secondary`, `credits`, `individualLimit`,
    `spendControlReached`, `planType`, `rateLimitReachedType`); snapshot
    members are option-typed, so missing and null both mean an absent
    state there. Additive scalar members are tolerated at every level;
    additive *structured* members under unknown keys fail closed to
    `schema_changed`.
    Tagged integer fields are width-checked: window `usedPercent` and
    spend-control `remainingPercent` are i32, while window durations/resets,
    reset-credit counts and reset-credit timestamps are i64; out-of-width
    values are schema drift.
  - **Typed states.** `credits` (evidenced `CreditsSnapshot`:
    required boolean `hasCredits`, required boolean `unlimited`, optional
    `balance` as string-or-null), `individualLimit` (evidenced
    `SpendControlLimitSnapshot`: four required fields with string `limit`/
    `used` and integer `remainingPercent`/`resetsAt`) and
    `rateLimitResetCredits` (integer `availableCount` plus optional typed
    `credits` rows requiring `id`, `resetType`, `status` and `grantedAt`, with
    optional nullable `expiresAt`, `title` and `description`) are type-validated: malformed shapes
    are `schema_changed`. Valid credits or individual-limit states have no v2
    representation: they degrade to `status: "unknown"` and withhold the
    percentage pairs (`percentage_unknown` per window); an individual limit
    with `remainingPercent == 0` is a backend blocker. A valid reset-credit
    summary is supplemental telemetry and does not block or withhold current
    quota pairs. Missing/null `spendControlReached` is unavailable and
    conservatively withholds pairs; the `limit` and `used`
    values are strings and are validated structurally only; they are never
    parsed or compared.
  - **Identity.** The main `limitId` must be exactly the evidenced quota
    identity `"codex"`; anything else is `schema_changed`, never healthy.
  - **Coverage.** The main snapshot missing either expected window kind
    (five-hour or weekly) degrades to `status: "unknown"` with validated
    partial windows preserved (`telemetry_unknown`); two slot windows
    sharing one known period are `schema_changed`. An absent window is
    never synthesized and never reported as healthy emptiness.
  - **Backend blockers.** Evidenced blocker classes never yield a healthy
    snapshot: a non-null `rateLimitReachedType` (the exact snake_case enum
    members, with camelCase and arbitrary strings rejected as drift);
    `spendControlReached == true`; an exhausted
    `individualLimit`; and, in any additional bucket, its own reached
    flag, spend-control blocker, exhausted individual limit, or a window
    at `usedPercent == 100`. Each degrades to `status: "unknown"` with
    `telemetry_unknown` and withholds the main percentage pairs. A
    present-but-unblocked additional bucket also degrades to `unknown`
    (v2 cannot represent capacity metered across buckets) while keeping
    the main windows' validated pairs. Known exhaustion of the main quota
    *without* any blocker stays `ok` with the `(100, 0)` pair.
  - **Additional buckets.** The exact success response mirrors the main
    snapshot under `rateLimitsByLimitId["codex"]`; that entry is accepted only
    when it validates consistently with top-level `rateLimits`. Every other
    entry validates as a full quota snapshot with the same membership and
    identity rules (the map key must equal the bucket's `limitId`, be safe to
    compose, and must not shadow `"codex"`). Every validated bucket window is
    emitted with a distinct safe `<limitId>:<slot>` identity; equal periods are
    not merged or discarded. Bucket window coverage is not enforced (a bucket
    may legitimately carry one window).
  - **Plan labels.** `plan` accepts every exact tagged `PlanType` member
    the v2 safe-ID grammar permits as-is (underscores included): `free`,
    `go`, `plus`, `pro`, `prolite`, `team`, `business`, `edu`, `edu_plus`,
    `edu_pro`, `enterprise`, `ent26`, `enterprise_cbp_automation`,
    `enterprise_cbp_usage_based`, `self_serve_business_prolite`,
    `self_serve_business_usage_based`, `unknown`. Values are preserved
    verbatim, never rewritten; a present nonmember is `schema_changed`, never
    silently omitted or leaked.
    `run` is not a member of the tagged enum and is not retained.
  - **Decoding.** JSONL decoding is ambiguity-safe: duplicate object keys
    at any depth, literal NaN/Infinity constants, non-finite exponent
    results such as `1e10000`, and adversarial deep nesting are all
   rejected as protocol drift (`schema_changed`), without broad exception
   swallowing; hybrid messages carrying `method` together with
   `result`/`error` are invalid drift, never silently ignored; the
   installation package file is decoded under the same strict rules.
  - **Request framing.** The generated client notification uses method
    `initialized`, omits `jsonrpc`, and the `account/rateLimits/read` request
    omits `params` because its generated `Option<()>` parameter is empty.
    Request IDs accept strings or signed i64 integers structurally; this
    collector matches only its own numeric IDs `1` and `2`.
    A matching initialize response requires string `userAgent`, `codexHome`,
    `platformFamily` and `platformOs`; response errors require signed i64
    integer `code` and string `message`, without retaining error text.
- **Evidence:** the 2026-09-01 PoC shape plus the 2026-09-03 reconnaissance
  in `docs/poc-evidence.md`, including read-only serde string-table
  inspection of the installed codex binary cross-checked against the
  review-confirmed generated schema for `rust-v0.151.0-alpha.7.2`; no live
  capture was possible (the read errored during reconnaissance), so the
  PoC shape remains the validated success mapping.
- **Boundary:** this is adapter-edge semantics under the frozen v2 contract;
  it adds no v2 fields or diagnostics and does not preempt U-003
  (freshness) or M2 (scarcity/selection).

### U-011 — Current Codex rate-limit response compatibility

- **Status:** Resolved, 2026-09-05 (live acceptance superseded by D-018 and
  D-019; the parser-semantics clauses below remain historical context for the
  current generation)
- **Supersedes:** U-010's previous-schema member set and its rule that a
  missing/null `spendControlReached` is always unusable. U-010's historical
  tagged-schema evidence remains intact above.
- **Previous evidence:** the installed supported binary is
  `codex-cli 0.151.0-alpha.7.2`; its generated v2 schema was inspected in
  temporary storage and contains the earlier nine-member snapshot without
  `ordinaryUsageAllowed`, `accountId`, `rateLimitUpsell` or `normalModelSlug`.
- **Current evidence:** upstream `openai/codex` commit
  `a7a4321593c77933c18f84ba9bd28eba095759d8`, including the current v2 JSON and
  TypeScript schemas, backend rate-limit client/types, app-server account
  processor, and TUI rate-limit recovery tests/handling.
- **Decision:**
  - recognize and validate `ordinaryUsageAllowed` as boolean-or-null;
    explicit `true` is required before ordinary quota percentages are usable;
    `false`, null and absence are blocked/insufficient evidence and withhold
    all percentage pairs;
  - when ordinary permission is explicitly true, missing/null
    `spendControlReached` is not itself a blocker, matching current upstream
    recovery handling. Explicit `true`, any non-null validated
    `rateLimitReachedType`, an exhausted `individualLimit`, valid but
    v2-unrepresentable credits, and additional-bucket blockers retain their
    existing conservative behavior;
  - recognize `rateLimitUpsell` as opaque backend presentation data. Its
    internal structure is not parsed, serialized, logged or exposed. Its
    non-null presence is treated as a blocker because current upstream recovery
    requires no upsell; this does not turn known data into generic schema drift;
  - recognize and validate `accountId` as string-or-null solely for protocol
    compatibility, never retaining or emitting its value. Recognize and
    validate `normalModelSlug` as string-or-null, but do not add it to v2;
  - keep additive unknown structured members fail-closed while retaining the
    existing safe tolerance for unknown scalar members. No v2 schema change is
    introduced.
- **Live result:** one safe live shape read and one post-fix acceptance retry
  both reached the installed app-server but received a protocol error before a
  quota result. The normalized OpenAI state remained
  `unknown`/`telemetry_unknown` with no windows. This decision records parser
  compatibility only; it does not claim live OpenAI acceptance or M1 completion.
- **Resolution (2026-09-05):** the protocol error was root-caused to stale
  provider-managed auth and is recovered by D-018's bounded refresh; the
  live responses observed after recovery are the legacy generation without
  `ordinaryUsageAllowed` and may supply fewer windows than the current
  schema, so D-019 now governs generation compatibility and window coverage
  for live input.
- **Evidence record:** the current schema distinction and sanitized live result
  are recorded in `docs/poc-evidence.md`; synthetic current-shape coverage is
  in `tests/fixtures/openai-codex-appserver/` and
  `tests/test_openai_codex_parser.py`.

### U-012 — Codex execution-adapter uncertainties (registered by A0)

- **Status:** Stage 1 evidence recorded (2026-09-19, M06 #91); per-bullet
  statuses below. Stage 2 implementation waits for A0 (#85) and M05 and must
  re-verify official documentation with date and tested version at
  implementation time, per the issue's own evidence rule.
- **Date:** 2026-09-19
- **Decision:** A0 deliberately does not guess the following; each is answered
  only by dated, versioned evidence in M06 Stage 1:
  - runtime discovery across Desktop-only, CLI and VS Code installations, and
    Windows versus WSL profile separation;
  - authentication prerequisites for unattended execution (the D-018 boundary
    — Scarcity Router never touches tokens — is not in question; whether the
    official app-server/CLI flows permit the execution path is);
  - model selection and reasoning/effort selection through the app-server;
  - quota scope of executed work relative to the D-039 eligibility contract;
  - conversation roles/history support, streaming, cancellation, tool-call
    behavior, structured output and usage reporting (compatibility-matrix
    cells for M03);
  - which app-server protocol fields are stable enough to depend on
    (generation-aware parsing per D-019/U-011 remains the containment).
- **Stage 1 answers (2026-09-19; full evidence, sources and confidence in
  `docs/codex-adapter-stage1-evidence.md`):**
  - *Runtime discovery / Windows vs WSL profiles* — **answered (narrowed)**.
    U-001's VS Code extension layout re-confirmed on a current installation
    (extension `26.908.40401`, `codex-cli 0.154.0-alpha.6.2`); official CLI
    install channels documented (installer, npm, brew); Windows-native vs
    WSL2 are separate profiles with separate default CODEX_HOME stores and
    distinct sandbox mechanisms (elevated/unelevated vs bubblewrap; WSL1
    unsupported since 0.115). Narrowed residual: driving the Desktop app's
    bundled binary externally is undocumented (UNKNOWN); PATH/CLI discovery
    is still unimplemented in the collector (U-001 residual (b);
    `SCARCITY_ROUTER_CODEX_BIN` covers pinned installs).
  - *Authentication prerequisites for unattended execution* — **answered**.
    Official flows: ChatGPT-managed (browser + device-code) with Codex-side
    automatic refresh and cached-credential reuse; API-key auth is
    usage-billed PAYG (policy-forbidden for execution under D-039/M4.1);
    enterprise Codex access tokens are Business/Enterprise only and are
    delivered via stdin (`codex login --with-access-token`);
    `chatgptAuthTokens` (host-supplied tokens) is experimental and excluded
    by D-018 (the router would become a token holder); the official
    `auth.json` copy fallback is excluded by issue policy. D-018's
    `account/read {"refreshToken": true}` is the documented managed-refresh
    mechanism; `account/read`'s `account.type`/`requiresOpenaiAuth` is the
    official pre-call auth-mode signal for the execution-side guard.
  - *Model and reasoning/effort selection* — **answered**. `model/list`
    (per-model `supportedReasoningEfforts`, `defaultReasoningEffort`),
    `thread/start {model}`, per-turn `turn/start {model, effort, summary}`;
    live handshake + `model/list` probe on `0.154.0-alpha.6.2`.
  - *Quota scope of executed work* — **answered**. ChatGPT-managed auth
    draws the ChatGPT plan quota (documented `account/rateLimits/read`
    envelope matches the U-010/U-011/D-019 validated mapping;
    `account/usage/read` requires ChatGPT-backed auth); API-key auth is
    PAYG. Quota-scope evidence only; promotional eligibility is never
    inferred and D-039 gating is unchanged.
  - *Roles/history, streaming, cancellation, tool calls, structured output,
    usage reporting* — **answered as draft matrix cells** (M03 input), with
    honest tested-version limits: handshake/model-list probed live; all
    turn-level cells are official-documentation evidence against the
    `rust-v0.155.1` schemas and stay subject to Stage 2 re-verification.
    Headlines: streaming PASS (stdio JSONL; WebSocket transport
    experimental/unsupported — excluded), cancellation PASS
    (`turn/interrupt`), structured output PASS (`turn/start.outputSchema`),
    tool results PASS (`toolOutput`), usage reporting PASS
    (`thread/tokenUsage/updated`, `account/usage/read`), roles/history
    PARTIAL (Responses-API item mapping; `baseInstructions`/
    `developerInstructions`), tool_calls PARTIAL only via the experimental
    dynamic-tools gate — UNSUPPORTED on the stable surface, so Stage 2 must
    choose explicitly.
  - *Stable vs experimental protocol fields* — **narrowed**. The app-server
    protocol now has an official stability contract: experimental
    methods/fields are gated behind `capabilities.experimentalApi` and the
    server rejects them (`<descriptor> requires experimentalApi
    capability`; machinery verified in `codex-rs/app-server-protocol/src/
    experimental_api.rs` at `rust-v0.155.1`); version-pinned
    `generate-ts`/`generate-json-schema` artifacts exist. The stable
    surface relevant to Stage 2 is enumerated in the evidence document.
    Residuals: the `codex app-server` subcommand still self-labels
    `[experimental]` in CLI help (0.154.0-alpha.6.2), the WebSocket
    transport is documented as experimental and unsupported, and
    generation-aware parsing per D-019/U-011 with fail-closed disable
    remains the containment.
- **Evidence needed:** official documentation
  (https://developers.openai.com/codex/app-server,
  https://developers.openai.com/codex/auth) re-verified with date and tested
  version at implementation time; local capability probes; only credentials
  authorized for this work.

### U-013 — ZCode execution feasibility uncertainties (registered by A0)

- **Status:** Resolved (2026-09-20) by the M07 Stage-1 evidence plus owner
  decision D-047; Stage 2 is NO-GO/cancelled (#92 closed). The question list
  and Stage-1 answers below are retained as provenance.
- **Date:** 2026-09-19
- **Decision:** A0 deliberately does not guess the following; each is answered
  only by dated evidence in M07 Stage 1:
  - whether an official, stable, headless ZCode execution path exists at all
    (unofficial wrappers are research evidence only, never proof of API
    support or redistribution rights);
  - vendor terms for subscription/idle-time usage through a third-party
    router (re-verify https://zcode.z.ai/en/terms with date);
  - runtime discovery, authentication, output format, cancellation, tool
    behavior, permissions and version stability;
  - actual usage/quota accounting, kept separate from promotional-eligibility
    questions (execution success never proves promotional eligibility);
  - isolation of session/filesystem/tools from unrelated conversation history
    and global plugins.
- **Evidence needed:** vendor documentation
  (https://zcode.z.ai/en/docs/welcome, /en/docs/idle-time-tasks, /en/docs/hooks,
  /en/terms, https://docs.z.ai/devpack/overview) re-verified with dates;
  prefer official documentation and local capability probes; no credentials
  beyond those authorized for this work.
- **Stage 1 evidence (M07, 2026-09-19):** recorded in
  [`docs/zcode-adapter-stage1-evidence.md`](zcode-adapter-stage1-evidence.md)
  (all sources retrieved 2026-09-19; local runtime 3.14.0; no live
  inference probes). Per-bullet status:
  - *official stable headless path* — **answered: NO.** The product is a
    desktop Electron ADE; install docs and the full sidebar document no
    CLI/headless/SDK surface; every unattended channel (Automations,
    idle-time tasks, Bot Channel, Remote Control/Development) is UI- or
    chat-driven with no external trigger API. The local
    `zcode-cli`/`zcode-server.cjs` runtime executes agents internally over
    undocumented Unix-socket IPC in `desktop-attached-remote` mode — an
    internal mechanism, not a supported interface (evidence doc sections
    2.4–2.6).
  - *vendor terms for subscription/idle-time use through a third-party
    router* — **narrowed, still open on consent.** Terms effective
    2026-06-15 re-verified 2026-09-19: account exclusivity (III.3), no
    lending/renting (III.4), and the prohibition on using ZCode as an
    "unauthorized proxy server" (IV.3) leave the gateway use case
    unresolved without explicit vendor consent; no redistribution right in
    the bundled runtime exists (evidence doc section 5).
  - *runtime discovery, authentication, output format, cancellation, tool
    behavior, permissions, version stability* — **answered for Stage 1.**
    Discovery signals and desktop-attached authentication documented;
    output format/cancellation UNKNOWN (no surface); `tool_calls`
    UNSUPPORTED (client tools must never execute locally, D-043); four
    permission modes mapped with auto-connect MCP and auto-enable plugin
    trust behavior; version churn high (eight releases 2026-08-20 through
    2026-09-19) — any future integration must pin 3.14.0 exactly and fail
    closed on drift (evidence doc sections 2, 3).
  - *usage/quota accounting vs promotional eligibility* — **answered as
    separated.** Account-level 5-hour/weekly/MCP pools are observable and
    already collected by the existing `zai_usage_endpoint` collector;
    per-session local records exist; idle-time runs are vendor-documented
    as free and non-consuming. Promotional eligibility (off-peak rates,
    reset cards, time-boxed promos) stays UNKNOWN for router-executed work
    per D-039 (evidence doc sections 2.12, 4).
  - *isolation of session/filesystem/tools from unrelated history and
    global plugins* — **answered: NOT met by the product.** Sessions
    inherit history; project MCP auto-connects without approval; plugins
    auto-enable with code-execution trust; D-044 isolation is achievable
    only via full external containment (dedicated OS identity, dedicated
    `HOME`, sanitized workspace) (evidence doc section 6).
  - **Bottom line (M07 Stage 1, 2026-09-19): NO-GO for a supported
    adapter; Stage 2 not recommended to start.** Experimental-only remains
    possible under written vendor consent, full D-044 containment, exact
    version pinning with fail-closed disable, honest account-level
    accounting, and no runtime redistribution. The supported
    subscription-backed execution channel is the GLM Coding Plan
    OpenAI/Anthropic-compatible API through M04 (distinct resource per
    D-042; terms under U-009), not a ZCode runtime wrapper.
- **Resolution (2026-09-20, D-047):** The owner accepted the Stage-1 bottom
  line as a product decision: Stage 1 is complete and Stage 2 is cancelled;
  no ZCode execution adapter is planned and #92 is closed as completed
  research. Reopening requires an official supported ZCode programmatic
  interface (or another official supported integration surface) AND
  applicable vendor terms permitting the intended use, recorded through a
  new superseding decision; no repository-side monitoring exists. The
  bullets above are historical question/answer provenance and are unchanged.

### D-051 — Compact first-run setup dialog for the packaged Windows worker

- **Status:** Accepted (issue #113; remediates the v0.1.0 first-launch
  release blocker observed on Windows 11)
- **Date:** 2026-09-22
- **Issue:** #113 — the standalone Windows ZIP (`scarcity-worker.exe`)
  told users to run `scarcity-router-worker pair`, a Python console
  script the ZIP does not contain; `docs/m10-acceptance.md` already
  claimed the Windows package "asks for pairing information in its
  first-run dialog", which was untrue.
- **Confidence:** High — the implementation reuses every existing seam
  (`WorkerRuntime.pair`, `WorkerLocalStore`, `WorkerOrigin`,
  `build_local_adapter_registry`, the tray restart machinery), adds one
  small stdlib GUI surface, and is discriminatingly tested on every
  platform.
- **Decision:**
  1. **One compact dialog, two modes — not a configuration
     application.** The packaged executable's no-arg launch routes
     unpaired workers into a first-run setup dialog (server origin +
     one-time code + optional "Enable local Ollama") and paired workers
     into the tray; the tray gains a "Worker settings..." action that
     reopens the SAME dialog without the pairing section. The dialog is
     stdlib `tkinter`, owned by the packaging tree
     (`packaging/windows/scarcity_worker_setup_view.py`) exactly like
     the pystray tray view — the library keeps its dependency set and
     the GUI-independent core (`scarcity_router.worker_setup`) is
     unit-tested everywhere. No Electron/Qt/web stack, no wizard, no
     second process, no configuration server.
  2. **One pairing system.** The dialog and the packaged `pair` CLI
     command both drive `worker_setup.pair_worker`, a thin orchestration
     over the existing `WorkerRuntime.pair` (protocol handshake +
     `WorkerLocalStore` persistence); the Python console script keeps
     driving `WorkerRuntime.pair` directly. The packaged `pair` command
     attaches the parent console best-effort so output is visible from
     PowerShell/cmd despite the windowed build. The pairing code is
     never persisted, logged or echoed in failure text.
  3. **Typed, versioned, non-secret local settings in the EXISTING
     store.** The settings document (`WorkerLocalSettings`: optional
     control-UI origin + optional loopback Ollama
     resource/host/port) persists as one strictly parsed JSON value in
     `WorkerLocalStore` (`local_settings` key; schema version 1; exact
     key set; bounded size; atomic SQLite write). Malformed documents
     fail closed into a recoverable settings state — never a guess,
     never a second pairing code. Precedence: explicit CLI `run` flags
     that select an adapter replace the stored selection for that
     process; otherwise the stored settings drive the registry, which
     is rebuilt through the existing `build_local_adapter_registry` on
     every (re)connect so a settings save takes effect via the tray's
     existing restart machinery.
  4. **The allowlist stays local (D-044).** The GUI can only describe a
     loopback Ollama endpoint; `worker_setup` refuses non-loopback hosts
     before anything is paired or persisted, and `LoopbackOllamaAdapter`
     re-validates at its own construction. The server can never expand
     the allowlist remotely; server-side setup (adding the
     `worker_bridged` resource) remains server-side.
  5. **Honest platform surface.** Windows-native Codex execution stays
     `platform_not_evidenced`: the dialog exposes no Codex section (its
     source contains no codex token, asserted by test), the settings
     schema rejects unknown fields, and the evidenced Linux/WSL Codex
     path remains CLI/config-driven and fail-closed. TLS discipline is
     unchanged (verified certificates; certificate-trust problems are
     actionable errors, never bypassed).
- **Reason:** The standalone product must be usable from a double-click
  with no Python, no repository and no manually created files, while
  worker-local adapter authority (D-044) requires a LOCAL configuration
  surface. The smallest professional mechanism that satisfies both is a
  single stdlib dialog over the existing stores; docs truth
  (m10-acceptance's first-run claim) is restored by making the claim
  true.
- **Alternatives considered:** Electron/Qt/web-UI configuration app
  (rejected: a new application and dependency surface for one dialog,
  contrary to the owner's explicit constraint); pystray-native dialogs
  (rejected: pystray has no form/dialog capability; would still need a
  GUI toolkit); a sidecar JSON file next to the store (rejected:
  `WorkerLocalStore.save_value` already gives atomic, bounded,
  validated single-row persistence — a second file adds a second
  durability story without migration need); exposing Windows Codex in
  the dialog behind a warning (rejected: advertising an unevidenced
  execution surface, however caveated, invites use before evidence);
  auto-deriving the control-UI origin only from ports (kept as the
  documented fallback — https://HOST:8787 — with the stored setting and
  the `--server-ui-url` flag as the explicit overrides).
- **Boundary:** The packaged Windows worker's first-run experience
  (issue #113) only. No selector, routing, protocol, frozen-interface
  or server-side change; the M05 worker protocol and the four console
  scripts are untouched.

### D-052 — Windows UI ownership model: one owner per event loop, async crossings

- **Status:** Accepted (issue #113; remediates the live Windows defect
  found during the PR #114 acceptance retest)
- **Date:** 2026-09-24
- **Issue:** #113 — on a live Windows 11 host, opening the tray's
  "Worker settings..." dialog left the settings window unresponsive,
  controls failing to transition, the window not reliably regaining
  foreground/focus, and the tray callback occupied: the dialog's
  tkinter mainloop ran synchronously inside the pystray menu callback,
  i.e. one toolkit's event loop was nested inside another toolkit's
  message loop. The tray's Win32 loop could not service ANY action
  (status, control UI, diagnostics, reconnect, quit) while the dialog
  was open, and Quit could not deterministically tear the process down.
- **Confidence:** High — the failure mechanism is the documented
  threading model of both toolkits (pystray invokes menu handlers on
  its message-loop thread; tkinter owns exactly the thread that runs
  its mainloop), and the replacement model is discriminatingly
  unit-tested on every platform (`tests/test_worker_first_run.py::
  TrayUiOwnershipTests`).
- **Decision:**
  1. **Every long-lived event loop has exactly one owner.** The
     Windows tray/Win32 message loop is owned by the packaging
     adapter's tray thread (pystray `Icon.run`); every tkinter dialog
     root is created, mainlooped and destroyed on ONE UI-owner thread
     driven by the library's `windows_tray.UiDispatcher`
     (`scarcity-router-ui`, started lazily, dialogs strictly serial);
     the worker runtime owns its session thread; the process main
     thread owns restart/quit coordination.
  2. **No toolkit event loop is ever run synchronously inside another
     toolkit's callback.** Tray menu handlers only marshal or signal:
     "Show worker status" and shell/browser/folder opens go to
     throwaway worker threads; "Worker settings..." posts the dialog
     task to the UI dispatcher and returns; "Reconnect / restart" and
     "Quit" set events. The first-run dialog runs on the UI-owner
     thread while the coordination thread waits on the result future —
     a plain sequential wait, not a nested loop.
  3. **One active settings window, enforced at post time.** A
     non-blocking settings slot is taken in the menu callback (tray
     thread) before posting; requests arriving while a dialog is
     active are dropped — a queued request would open a second window
     the moment the first closed.
  4. **Cross-component requests are asynchronous signals.** UI thread
     → session: the existing restart hook (threading events +
     cooperative runtime stop). UI thread → store: the store's own
     lock (atomic single-row writes) on the dialog's short-lived save
     worker. Tray → UI: dispatcher posts. Settings persistence keeps
     its single home in `WorkerLocalStore`; the session thread reads
     it only at (re)connect through the existing registry rebuild.
  5. **Deterministic teardown beats daemon-kill.** The dispatcher
     exposes a close signal; views implement the optional
     `arm_close_request` capability (the packaged tkinter view polls
     it via `after`) so Quit unwinds an open dialog, drains and joins
     the UI thread within a bounded timeout before `tray_main`
     returns. Quit with the dialog open discards the dialog (cancel
     semantics); in-flight store writes are atomic, so nothing is
     half-persisted.
- **Reason:** The pre-D-052 nesting was an accidental combination of
  toolkit callbacks: it blocked the tray message loop for the dialog's
  lifetime, broke Win32 focus/foreground behavior, made repeated menu
  actions race, and left process exit conditional on a user closing a
  window. The owner's acceptance requires the tray to remain a
  responsive control surface while the dialog is open.
- **Alternatives considered:** keep the nested dialog and only fix the
  observed field behavior (rejected: the unsafe event-loop ownership
  IS the defect; any local fix would leave the freeze/determinism
  hazards); run tkinter on the process main thread and pystray via
  `run_detached` (rejected: the two toolkits would still interleave on
  one thread and the tray loop would remain blocked by dialogs); a
  separate dialog process with IPC (rejected: a new process/IPC layer
  for one dialog, contrary to the packaging constraint); replacing
  pystray/tkinter with a single toolkit (rejected: a GUI migration is
  out of scope for the defect and would discard the D-051 compact
  dialog).
- **Boundary:** The packaged Windows worker's GUI threading only
  (issue #113). No selector, routing, protocol, frozen-interface,
  server-side or CLI change; the onboarding semantics, pairing path,
  store schema and persistence formats are untouched.

### D-053 — Dynamic execution sources: ExecutionSource, ModelInventory, track-floor adoption and multi-source workers

- **Status:** Accepted (program `program/dynamic-execution-sources`, umbrella
  issue #116; children #117–#123)
- **Date:** 2026-09-24
- **Base:** `develop` @ `98dd25a` (canonical Forgejo; the owner merged
  develop→main as PR #115 immediately before program start)
- **Confidence:** High for the contracts and invariants below; module-level
  mechanics (parser shapes, UI layouts) carry normal implementation risk and
  are covered by the program's discriminating tests.
- **Context:** Live controlled-Codex evidence (2026-09-24, `codex-cli
  0.155.0-alpha.16.3`): with explicit `{}` params the real runtime answers
  `account/read` (`account.type=chatgpt`) and `model/list` (advertising
  `gpt-6-luna`, `gpt-6-sol`, `gpt-6-astra`, `gpt-5.5`, `gpt-5.6-luna/sol/
  terra`, `gpt-daybreak-blue-latest`), while Scarcity Router's adapter omits
  the `params` member for argument-less methods and receives `JSON-RPC
  -32600` — the evidenced cause of `Codex snapshot health = unknown` on a
  logged-in home. Requiring a manual physical-model slug per resource
  (`gpt-5.6-sol`) ages badly: each provider generation would otherwise need
  manual reconfiguration.
- **Decision:**
  1. **ExecutionSource is a first-class administrator configuration.** One
     source = one configured, independently authenticated source of
     executable model capacity (`source_id`, `kind` — `codex_subscription`
     first, `label`, owning `worker_id`, `entitlement`, optional explicit
     `quota_pool_id`, adoption policy). The configuration document gains an
     additive `sources` domain (`CONFIG_SCHEMA_VERSION` 1 → 2; a v1 document
     remains valid and means zero sources). The user configures the SOURCE;
     the source discovers physical models; physical models remain the exact
     execution targets. The three concepts (source / physical model /
     derived resource) are never collapsed.
  2. **Codex request shapes are repaired method-specifically.** The adapter
     sends an explicit `params` object exactly where the evidenced runtime
     schema requires one — `account/read` → `{}`; `model/list` first page →
     `{}`; later pages → `{"cursor": "..."}` — and never globally forces
     `{}` onto every JSON-RPC method. Tests reject an absent `params`
     member for these methods with `-32600`. Reasoning-effort vocabulary is
     extended additively with `ultra` (runtime-reported on GPT-6 Sol/Astra);
     all existing vocabulary members are unchanged.
  3. **Discovery runs on the worker; inventory crosses the worker protocol
     as a typed, bounded document.** `WORKER_PROTOCOL_VERSION` 1 → 2 under
     the existing hello negotiation: at negotiated version 2 the state
     report carries an optional bounded `inventories` section (per source:
     `source_id`, `adapter_id`, `observed_at`, closed-vocabulary auth state,
     runtime name/version, per-model slug + runtime-reported reasoning
     efforts; bounded entries/pages; no credentials, no account metadata
     such as email or raw account ids, no raw provider payloads — only the
     normalized fields the router needs). A v1 peer pair behaves exactly as
     today (no inventories); a v2 worker against a v1 server negotiates 1
     and honestly reports nothing new. The runtime is authoritative for
     availability: no static duplication of currently available models or
     efforts.
  4. **Adapter KIND is separated from adapter INSTANCE.** The worker may
     run several instances of the `codex` adapter kind, one per enabled
     source: instance id `codex:<source_id>` (the legacy bare `codex` id
     remains the v1-compatible default instance). Each instance owns an
     isolated controlled CODEX home (`state_dir/codex-sources/<source_id>/`,
     `0o700`), its own auth probe, its own inventory and its own execution
     identity; no credential or home is ever shared between sources and no
     source can execute through another's home. The `LocalAdapterRegistry`
     duplicate-id rule is unchanged (ids differ by instance); the worker
     allowlist stays local authority (D-044/D-051). One native worker
     process serves any number of sources.
  5. **Tracks are stable capability families; adoption is conservative and
     floor-based.** A reviewed, versioned track registry
     (`model-tracks.json`) maps slug structure to tracks (`openai/luna`,
     `openai/sol`, `openai/astra`, restricted `daybreak`). A discovered
     model is DISCOVERED → CLASSIFIED (track known, naming structure safely
     parsed) → ROUTABLE only when: the track has an approved conservative
     capability FLOOR; the runtime reports the requested effort; the
     source/auth/health gates pass; and compatibility evidence permits the
     requested feature. Inheritance is ONLY the deliberately approved track
     floor — never a copy of an older generation's full ratings; stronger
     ratings arrive later through explicit, provenance-bearing catalog
     updates. Unclassified models stay discovered/not-routable; nothing is
     routed merely because the runtime lists it.
  6. **Derived exact resources.** The server materializes one exact,
     deterministic executable resource per adopted model per source
     (`resource_id = <source_id>:<slug>`, `worker_bridged`, exact slug and
     runtime-advertised efforts, entitlement from the source, quota pool =
     the source's pool — two independent accounts therefore default to two
     pools with unknown sharing, and the same physical model via two
     sources stays two targets, per D-042). Deterministic lifecycle: absent
     from an authenticated inventory → health `unavailable`
     (`model_absent_from_source`); absent from `RETIRE_AFTER_MISSES = 3`
     consecutive authenticated inventories → retired (deregistered; audit
     history and existing pins remain interpretable; reappearance
     re-materializes). No pinned request is ever rewritten. Derived
     registrations are in-memory derived state like every worker-reported
     observation (U-003/D-041): the source, not a second durable store, is
     their origin, and a restart re-derives them from the next inventory.
     D-049's "state reports never confer ownership" is reconciled
     explicitly: ownership remains administrator-granted at SOURCE
     granularity (the source names its worker); the report only supplies
     discovered inventory inside that grant, subject to adoption policy.
  7. **Routing and exact binding are untouched.** The routing core, its
     frozen gate order, pin/admission semantics (`admit_pinned_target`
     never re-ranks) and the D-043 audit field set are unchanged; selection
     consumes one catalog view whose derived entries carry the track floor
     with explicit `derived_from_track` provenance — no second scoring
     system. Discovery happens strictly BEFORE selection; execution remains
     exact (`source`, resource, provider, physical model, effort,
     entitlement, pool, worker, surface all fixed at dispatch; selected vs
     executed target stay equal in audit).
  8. **GPT-6 reconciliation.** `model-catalog.json` gains reviewed,
     provenance-bearing entries for `gpt-6-luna`, `gpt-6-sol`,
     `gpt-6-astra` (conservative ratings, dated 2026-09-24 evidence: the
     live controlled runtime inventory plus re-verified official
     documentation; this entry exercises D-033's evidence gate for Astra).
     GPT-5.6 entries remain while still available and useful; no mechanical
     rename. Default policy no longer requires obsolete GPT-5.6 manual
     configuration.
  9. **Daybreak Blue is a restricted track, not a routable family member.**
     `gpt-daybreak-blue-latest` classifies `security_review /
     restricted_access / defensive_security`: discovery never proves
     execution authorization; restricted models are visible in the source
     view but never materialized as routable resources and never silently
     substituted for any request. The durable security-review gate is a
     governance contract (Program Execution Mode): work classified
     `security_critical` requires an independent `gpt-daybreak-blue-latest`
     review; when access is unavailable the record states
     `SECURITY_REVIEW_UNAVAILABLE` and the gate stays open. Scarcity Router
     does not gain a multi-stage orchestration engine; the independent
     review lives outside the routing core, and this program's own gate is
     recorded in the program report.
  10. **UX is a mandatory review dimension with named fixes in this
      program:** friendly worker labels shown before opaque ids (ids stay
      available for audit); `worker authenticated` (pairing) distinguished
      from `provider/source authenticated` (provider login) everywhere the
      ladder is rendered; normal source setup never asks for a physical
      model slug (exact pins are an explicit ADVANCED mode); a read-only
      source view shows connected/auth state, detected models and
      routable/restricted/error counts without raw protocol structures;
      errors are actionable. Governance (AGENTS.md +
      `docs/llm-operating-policy.md`) makes every future review answer
      `UX impact: none` or assess the ten-point UX checklist, with a
      material UX regression being `CHANGES_REQUESTED`. Windows private-CA
      friction is recorded; TLS is not weakened and no certificate-ignore
      path is added.
  11. **Reliability envelope.** Discovery is bounded and deterministic per
      source (bounded timeout, pages — the existing `MAX_MODEL_PAGES`
      discipline —, inventory size and refresh cadence via the source's
      registration policy); a discovery failure isolates to its source
      (never the worker, other sources, the server or recommendation-only
      mode); failures back off with bounds, never loop unbounded, never
      hide a fallback.
- **Reason:** The product's recurring manual step — configuring exact
  physical slugs per resource — is the direct consequence of a
  resource-shaped configuration model. Naming the SOURCE and deriving
  exact resources from a typed runtime inventory removes the recurring
  work while strengthening, not weakening, the exact-binding discipline:
  every dispatch still names and executes one exact physical target, now
  guaranteed present in a fresh authenticated inventory.
- **Alternatives considered:** server-side discovery through a new
  provider API (rejected: the local runtime is the authoritative,
  already-authenticated availability surface, and server-side collection
  would duplicate provider credentials server-side against D-044's
  minimal-storage rule); auto-adopting "latest model always wins"
  (rejected: fabricates capability; violates quota-never-changes-
  capability's sibling principle that runtime listing never proves
  capability); writing derived resources into the administrator
  configuration document (rejected: the config document is
  administrator-owned; derived state would corrupt export/review
  semantics); a new inventory worker-protocol message family with its own
  ack (rejected: the state report already has the ack path and atomic
  application; version-2 fields are the smallest honest carrier); one
  worker process per source (rejected: multiplies pairing, transports and
  host footprint for what is an instance-addressing problem); collapsing
  source and resource into one entity with a wildcard model (rejected:
  destroys the exact-target contract D-042 freezes).
- **Reconciliation note (implementation, owner acceptance 2026-09-24):
  SSH-safe source login.** Precision hosts run over SSH, so the one
  explicit login per source uses the OFFICIAL CLI's device-auth mode —
  `codex login --device-auth`, verified against the installed binary
  (codex-cli 0.155.0-alpha.16.3 `login --help`; the flow prints
  https://auth.openai.com/codex/device plus a one-time code and polls —
  no localhost callback, no browser on the host). The capability is
  checked on the installed CLI at run time and there are NO fallbacks:
  never the browser/localhost login, never the legacy `codex` home,
  never `~/.codex`, and never any credential copy/import/inspection
  between homes. A CLI without the mode, or an incomplete login, fails
  closed with the source staying `auth_required`.
- **Reconciliation note (implementation, same review):** quota-pool
  membership is registration-owned policy, exactly like freshness/polling
  policy: the M01 observation check compares identities EXCLUDING
  `quota_pool_ids`, and the read model composes pools from the
  registration alone. A worker-reported observation therefore can never
  alter pool membership — including the default `pool-<source_id>`
  derivation and any administrator override — which is what makes the
  D-042 sharing rule enforceable on derived resources.
- **Boundary:** Program architecture decision for #116. Frozen v1 machine
  interfaces stay byte-compatible (additive `ultra` effort vocabulary
  only); the worker protocol moves to negotiated version 2 with v1 peers
  unaffected; D-049's ownership clause is amended only as stated in
  point 6, and the M01 identity-match note above narrows the
  observation/registration equality to the observation-relevant fields.

### D-054 — Max-only reasoning effort for light model families

- **Status:** Accepted (issue #126; branch `calibration/max-only-light-families`,
  stacked on open PR #124 / `program/dynamic-execution-sources` because the
  track registry and `execution_sources.py` it amends are D-053 artifacts not
  yet on `develop`)
- **Date:** 2026-09-26
- **Confidence:** High for the rule and its enforcement; the outcome deltas
  are deterministic selector runs, not live-traffic claims.
- **Context:** Owner investigation (2026-09-26) of the recommendation engine
  showed `gpt-5.6-luna/medium` winning the `editorial` profile in every
  capacity scenario and `routine_coding` whenever OpenAI capacity was
  proportionally lighter — a direct consequence of the frozen `balanced`
  minimal-capability-margin ranking over the D-032 medium-confidence
  effort-specific vector (reasoning 3, writing 5). The result contradicted
  the owner's accepted workflow roles (`EDITORIAL_AUTHOR` and
  `PROGRAM_ORCHESTRATOR` are Luna **Max**; role assignments are explicitly
  not selector-facing). The owner judged weak models suitable for max
  effort only and directed the estimation-mechanism change.
- **Decision:**
  1. **Light families are an explicit, owner-reviewed designation** — a new
     optional `effort_restriction: "max_only"` field on `ModelTrack`
     (`model-tracks.json`), never inferred from ratings, names or size.
     `openai/luna` is designated light. GLM Flash (`glm-5.3-flash`) is
     already max-only in the catalog (no zai track exists; ratified as-is).
     `sol`, `astra`, `daybreak` and the GLM-5.3 base family stay
     unrestricted — GLM-5.3 base must remain multi-effort because
     `m31-repo-review-low` is calibrated against `glm-5.3/low`.
  2. **Static catalog:** a light family carries `max`-effort entries only.
     Catalog v4 → v5: `gpt-5.6-luna/medium` is removed;
     `gpt-6-luna/high` is re-labelled `gpt-6-luna/max` with the capability
     vector unchanged (the ratings are the reviewed D-053 luna track floor,
     confidence low, carried at the family's single allowed effort —
     re-label over deletion, keeping GPT-6 Luna selector-visible).
  3. **Dynamic floor expansion:** `derived_catalog_entries` expands a
     `max_only` track at `max` only, and only when the runtime itself
     reports a `max` effort — never invented from other efforts.
  4. **Static conformance:** `validate_catalog_effort_restriction` fails
     closed when a light-family catalog entry carries a non-`max` effort;
     enforced on the gateway composition path and pinned by tests over the
     shipped artifacts.
  5. **Policy artifact:** `model-policy.json` `reasoning_effort_policy`
     records the rule (policy_version 8 → 9, schema stays v1).
  6. **No selector-engine changes.** Ranking order, minima evaluation and
     margin semantics are untouched; only the calibrated input set changes.
- **Alternatives considered:** (a) raise the `editorial` profile's
  reasoning minimum — rejected: it would silently narrow the profile for
  every model, not just light families; (b) `preference_order` entries for
  Luna Max — rejected: a ranking tie-break, not a rule, and invisible to
  floor expansion; (c) delete `gpt-6-luna` until direct evidence —
  rejected: removes an owner-visible model the track floor already
  conservatively covers; (d) wait for PR #124 to merge — rejected by the
  owner's direct go-ahead; the stacked PR makes the dependency explicit.
- **Verified outcome deltas** (deterministic selector runs, user policy,
  4 synthetic capacity scenarios × 9 profiles): `editorial` selects Luna
  Max in all scenarios (previously Luna Medium); `routine_coding` changes
  only in the OpenAI-lighter branch (Luna Medium → Luna Max); `mechanical`
  changes one runner-up in one scenario (re-labelled GPT-6 Luna loses the
  effort tie-break); all other profiles select identically.
- **Boundary:** Calibration and track-governance change only. No profile
  minima, no frozen interface, no ranking semantics, no GLM-5.3 base
  entry, and no zai track are changed. The D-032 historical record and the
  Astra evidence packet in `docs/model-calibration.md` are preserved as
  provenance; current-state tables move to the new section.

## Superseding a decision

Add a new numbered entry with its status, date, evidence and `Supersedes: D-nnn`.
Do not rewrite history or change an accepted decision silently.

### D-055 — Logical model resolution and adoption-aware discovery on the execution surface

- **Status:** Accepted (issue #134; child B of program #132, branch
  `compat/logical-model-resolution`, stacked on PR #142)
- **Date:** 2026-09-26
- **Confidence:** High for the contract; the representative-client
  evidence is the 2026-09-26 ZCode acceptance capture (program #132).
- **Context:** The first real representative-client test failed at the
  model field: a normal OpenAI-compatible client sends
  `"model": "gpt-5.6-luna"`, but the execution surface resolved only
  administrator routing aliases and exact `sr-pin:` references, so the
  discovered, routable physical model was answered `model_not_found`;
  `GET /v1/models` exposed aliases only. Requiring `sr-pin:` strings in
  ZCode is not acceptable product UX, and advertising nothing is not
  acceptable OpenAI-compatible discovery.
- **Decision:**
  1. **Resolution order** on the execution surface becomes: exact
     `sr-pin:` reference → administrator routing alias → logical model →
     `model_not_found`. A LOGICAL request names an adopted physical
     model by its bare id and resolves to the EXACT `(provider, model)`
     identity; the routing core's existing explicit-model/variant
     narrowing (never a second engine) constrains candidates to exactly
     that identity, and normal capacity/scarcity/authorization policy
     chooses among the resources providing it. No cross-model
     substitution exists for a logical request; no exact match fails
     explicitly.
  2. **Reasoning effort on a logical request is exact.** An explicitly
     requested effort is honored exactly; a variant the identity does
     not offer is the typed rejection `unsupported_reasoning_effort` —
     never a downgrade, never a reroute. An omitted effort uses the
     identity's single legal calibrated variant (a max-only family uses
     `max`, consistent with D-054) and is the typed rejection
     `reasoning_effort_required` when several variants exist — no effort
     is invented. A slug two providers carry is `ambiguous_logical_model`
     — never resolved by accidental precedence.
  3. **Discovery is adoption-aware and honest.** `GET /v1/models` lists
     configured aliases first, then exposed logical models: a catalog
     identity is exposed only when at least one registered resource
     binds it. An empty deployment exposes nothing (the honest-empty
     contract stands); a retired model disappears; a registered but
     currently unavailable model still appears and requests yield the
     explicit `no_eligible_target` outcome — never a misleading
     `model_not_found`. Restricted (`daybreak`) and unclassified models
     never have catalog entries here and are never exposed or resolvable.
  4. **Alias collisions are explicit.** Administrator aliases take
     precedence over logical ids; an alias shadowing a logical model
     produces exactly one models-list entry, flagged
     `logical_model_shadowed` in its metadata. Creation-time refusal is
     not relied upon (adoption can create a collision later); visibility
     plus deterministic precedence is the contract.
  5. **Additive `x_scarcity_router` model metadata** on every models-list
     entry: `kind` (`routing_alias` / `logical_model`), and for logical
     models `provider`, `reasoning_efforts` (calibrated variants),
     `effective_context_limit_tokens` — the intersection of the model's
     hard context and the bound channels' KNOWN context ceilings, `null`
     when the channel ceiling is UNKNOWN (never advertised as a number)
     — and `max_output_tokens` (the model's hard property; channel-level
     output capability arrives with the effective-limits work, #136).
  6. **Error vocabulary additions** (closed, additive):
     `unsupported_reasoning_effort`, `reasoning_effort_required`,
     `ambiguous_logical_model` (all 400 `invalid_request_error`).
- **Reconciliation with D-042:** D-042 froze model-field resolution to
  exactly two readings (alias, pin). This decision amends that contract
  additively with the third (logical) reading; the pin and alias paths
  are byte-identical to before, `sr-pin:` remains the exact auditable
  escape hatch, and the frozen audit field set is unchanged (logical
  requests audit like unprofiled routes: selected == executed exact
  target, `routing_profile` null).
- **Alternatives considered:** synthetic per-model aliases generated at
  adoption (rejected: a second alias namespace with silent precedence
  and stale entries after retirement); wildcard/prefix model matching
  (rejected: invents routing semantics the client cannot audit);
  exposing restricted/unclassified inventory entries for transparency
  (rejected: discovery must never advertise what cannot be executed);
  per-target 404s for adopted-but-unavailable models (rejected: hides
  an availability state the operator and client must distinguish).
- **Boundary:** Execution-surface contract change only (v1-additive:
  previously-valid requests behave identically). No routing-engine,
  selector, compatibility-matrix or worker-protocol change; no
  reasoning-dialect parsing (child C, #135); no limits semantics
  (child D, #136).

### D-056 — Harness-independent execution backend: responsibility boundary, semantic harness contract and local transport

D-068 supersedes only the suggestion of Router-owned future agent/
orchestration algorithms: Kernel owns that lifecycle. The semantic backend,
client-owned tool and local-transport direction remain. Accepted direction
must not be read as implementation or live evidence; #174/#179/#181 track
the uncovered route-consumption/identity/protocol guarantees.

- **Status:** Accepted (issue #146; architecture-only child of program
  #132; branch `arch/harness-independent-backend`)
- **Date:** 2026-09-27
- **Base:** `develop` @ `a573af5` (children A–C of program #132 merged as
  PRs #142/#144/#145)
- **Confidence:** High for the responsibility boundary, the semantic
  contract and the transport tiers. The same-host container tier carries
  normal design risk at implementation time; no implementation is authorized
  by this record alone.
- **Context:** Program #132 was discovered through ZCode, and its children
  are naturally ZCode-shaped. The product is not a backend for ZCode: ZCode
  is the first demanding representative harness that exposed gaps in the
  execution contract. The intended client population includes ZCode, Kilo,
  Cline, other coding-agent harnesses, OpenAI-compatible SDK clients,
  simple scripts and Scarcity Router's own future agent/orchestration
  algorithms. A harness must not need Scarcity-Router-specific hacks merely
  to use a model.
- **Decision:**
  1. **Product identity.** Scarcity Router is a harness-independent
     execution backend. Every execution-surface capability is defined and
     evaluated against the semantic contract below, never against one
     client's payload shape; ZCode is the current representative fixture,
     not the design target.
  2. **Responsibility boundary.** The HARNESS owns user interaction,
     conversation UX, the workspace, tools and tool permissions, local
     shell/editor/browser/file actions, presentation of intermediate
     actions and the confirmation policy. SCARCITY ROUTER owns logical
     model resolution, resource selection, scarcity/capacity policy,
     authorization, exact model and reasoning-effort preservation,
     execution-source capability admission, transport of model semantics,
     evidence, usage accounting, the selected-vs-executed audit and typed
     failure semantics. The EXECUTION SOURCE/BACKEND owns actual model
     execution and only the backend capabilities it explicitly evidences.
     A client-owned tool never becomes worker-owned merely because the
     backend has its own internal tool system.
  3. **Exact model/effort identity is the invariant, unchanged.** A request
     for a `(model, reasoning_effort)` pair may select among multiple
     eligible resources providing exactly that logical
     provider/model/effort identity, and may never silently substitute
     another model, family, effort, restricted model, or a resource that
     cannot satisfy the request semantics. D-054 max-only semantics and
     D-055 logical resolution stand unchanged; `sr-pin:` remains the
     explicit exact-resource escape hatch; logical model ids are the normal
     harness path.
  4. **Semantic harness compatibility contract.** Compatibility with
     harnesses is a first-class SEMANTIC contract — model discovery,
     logical model selection, reasoning controls, system/developer/user/
     assistant history, streaming, client-owned tool declarations, tool
     calls returned to the client, client tool-result continuation,
     structured output, max output semantics, context capability,
     cancellation, usage, typed errors, authentication and transport
     security — not a list of client-specific payload quirks. ZCode, Kilo,
     Cline and first-party algorithms consume the same semantics. A
     client's harmless additional syntax may be normalized at the protocol
     edge only when its semantics are unambiguous and bounded (the #135
     reasoning-dialect precedent); the routing core never branches on
     client identity.
  5. **Client-owned tool lifecycle.** Harness advertises tools → Scarcity
     Router transports the tool definitions → the backend/model requests a
     client tool → Scarcity Router returns a `tool_call` to the harness →
     the harness executes it under the HARNESS permission model → the
     harness sends the tool result → Scarcity Router transports the
     continuation → the backend/model continues. Scarcity Router and its
     worker never execute a client-owned Bash/Edit/Read/browser-style
     tool. Backend-native tools are a different capability domain and are
     never presented as if they were client tool calls. An execution
     source that cannot implement this contract is INELIGIBLE for
     tool-requiring requests: a limitation of that source, never of the
     architecture (#137 investigates the Codex case under exactly this
     rule). This is a per-source capability, already met where evidence
     exists: evidence-backed server-direct presets carry
     `tool_calls`/`tool_results` PASS/PARTIAL cells with dated evidence
     (the evidence-free generic OpenAI-compatible preset defaults every
     cell to UNKNOWN), so #137 is specifically the Codex worker-source
     gap (`tool_calls`/`tool_results` UNSUPPORTED there), not a
     contract-wide gap.
  6. **Capability layers and the effective intersection.** Four distinct
     layers: (a) logical model hard capabilities (catalog,
     provenance-bearing); (b) execution-source/channel capabilities — what
     the route evidences it can carry (context ceiling, output ceiling,
     tool round trip, streaming, cancellation); (c) administrator
     policy/limits (authoritative ceilings that only narrow); (d)
     client-request requirements (which may only narrow, never expand,
     D-042). The effective executable capability is
     `model capability ∩ execution-channel capability ∩ administrator
     allowance`; a powerful model reached through a weaker execution
     channel exposes the weaker effective capability for that route.
     UNKNOWN stays UNKNOWN: a model-catalog maximum is never evidence
     that an execution source provides it, and an unknown input yields an
     unknown effective value, never a guessed number. A request routes
     only to a source whose evidenced capability satisfies the full
     semantic request. Implementation of the limits dimensions is #136,
     which also settles how multiple routes with differing per-route
     effective ceilings aggregate into one advertised model-level number;
     this record fixes only the per-route intersection rule.
  7. **Two layers, one core.** Every surface — the frozen recommendation
     interfaces (CLI, loopback REST, MCP), the authenticated machine/
     control surfaces and the execution gateway — consumes the ONE
     selection/routing core (the D-007/D-028 parity rule extended to the
     execution era); recommendation and machine/control surfaces are
     consumers of that core, not adapters of the semantic chat/tool
     execution contract. Execution-protocol adapters are a separate
     relation around the internal semantic execution model: OpenAI Chat
     Completions today (execution surface v1), a future explicit OpenAI
     Responses surface, and internal first-party execution consumers. No
     execution-protocol adapter duplicates routing or selection policy
     into its own HTTP API. No Responses API is implemented or implied by
     this record; faking Responses through Chat Completions and promising
     protocol support that does not exist remain forbidden (D-043).
  8. **Local transport policy.** HTTPS/TLS remains required for traffic
     crossing a host trust boundary, but plain HTTP is a SUPPORTED LOCAL
     TRANSPORT, not an insecure-debug escape hatch. Tiers: (A) LOOPBACK
     (`http://127.0.0.1` / `http://[::1]` / `http://localhost`) — a
     normal supported configuration: a locally running harness or client
     against a locally running router, including a container sharing the
     host network namespace (native Linux `--network host` shares the
     host loopback); no certificates required. A standard Docker bridge
     publish of a loopback port (`-p 127.0.0.1:8787:8787`) is NOT
     currently supported in plaintext — the published traffic reaches
     the container on a non-loopback interface, where a plaintext bind is
     refused — and belongs to the accepted container tier in (B).
     (B) SAME-HOST CONTAINER TRANSPORT — architecturally permitted, NOT
     implemented; implementation is assigned to existing child #139,
     whose deployment tooling/docs scope covers it (no new issue).
     Plaintext HTTP between containers on one physical host is permitted
     only where deployment isolation makes the transport host-local and
     non-routable from external networks: a dedicated or `internal: true`
     Docker network, and a host publication bound ONLY to loopback (for
     example `-p 127.0.0.1:8787:8787`) as an allowed target of the
     explicit local-container mode. Plaintext publication reachable from
     LAN/WAN is forbidden. The implementation may need the server to bind
     a non-loopback address INSIDE the container in that explicit mode
     (today's code refuses any non-loopback plaintext bind); what is
     forbidden is a general/default non-loopback plaintext bind with no
     deployment-boundary enforcement — #139's implementation must prove
     the deployment remains host-local and fail closed when the bounded
     mode is not explicitly selected. The tier is a property of the
     COMPOSED HTTP LISTENER, never a
     per-surface mix: the server component serves execution,
     machine-interface, control and administration endpoints on one
     listener (D-041 one-process composition), so a host-local trust
     exception that covers inference traffic covers that entire listener;
     splitting an execution-only plaintext listener off the composed
     server would be a separate explicit decision, not part of this
     tier. It is NEVER solved by a global non-loopback `0.0.0.0`
     plaintext listener, and the implementation must keep
     explicitly-local container transport meaningfully distinct from
     arbitrary non-loopback exposure — an explicit deployment/
     local-transport mode may be defined but must make accidentally
     turning a LAN-facing endpoint into plaintext difficult. Until that
     mode lands, non-loopback binds require TLS exactly as today.
     (C) CROSS-HOST / LAN / VPN / REMOTE — TLS required; plain HTTP over a
     VPN is not automatically local merely because the VPN may encrypt
     traffic; TLS-by-default stays predictable. (D) REMOTE TLS UX — a
     public FQDN with a publicly trusted certificate and automated
     renewal (for example `https://scarcity-router.creatidy.com:8787`) is
     the preferred normal path; a private CA is a supported advanced
     option and is never required for ordinary localhost operation;
     `verify=false`, certificate-verification bypass, TOFU and silent
     HTTPS→HTTP fallback never exist, and a scheme change is always
     explicit. (E) WORKER TRANSPORT — unchanged. The local-HTTP tiers
     govern CLIENT traffic to the COMPOSED HTTP LISTENER as a whole: in
     an explicit host-local mode that listener may carry execution,
     machine, control and administration HTTP over plaintext inside the
     accepted local trust boundary, with authentication, authorization,
     CSRF and credential separation fully enforced — only the transport
     confidentiality requirement changes inside that bounded boundary,
     and cross-host traffic remains TLS-required. The worker protocol
     keeps its separate authentication/transport security semantics
     unchanged unless a separate explicit decision changes them.
  9. **Harness-independent configuration target.** The normal harness
     configuration is base URL + API key + logical model id (local:
     `http://localhost:8787/v1`; remote:
     `https://scarcity-router.example.com:8787/v1`). The normal path
     requires no `sr-pin:` strings, worker ids, shell-environment CA
     hacks, custom reasoning JSON, hidden output-limit reductions or
     knowledge of which source implements the model.
  10. **Layered representative-harness acceptance.** Tier 1:
      protocol-level generic clients — deterministic OpenAI-compatible
      request fixtures (#133) and SDK-level smoke tests where practical.
      Tier 2: one representative coding harness — ZCode, the primary
      demanding fixture because a real request capture exists. Tier 3:
      broader harness evidence — Kilo, Cline and additional harnesses as
      practical. No harness compatibility is claimed without evidence.
      Adding a harness validates the common contract; it never adds a
      client-specific adapter and never introduces
      `if zcode`/`if kilo`/`if cline` behavior in the routing core.
- **Reason:** The gaps program #132 exposed are correctly read as gaps in a
  harness-independent execution contract, not as ZCode integration work.
  Naming the boundary, the semantic contract, the capability intersection
  and the local-transport tiers keeps each remaining child (#136, #137,
  #139, #141) from growing a client-shaped or deployment-shaped special
  case, and keeps future protocol adapters and first-party algorithms from
  duplicating selection logic.
- **Alternatives considered:** keep the ZCode-shaped program framing
  (rejected: silently narrows the product to one client and invites
  client-specific hacks); per-harness adapters or client detection
  (rejected: violates the one-core rule and the no-client-specific-code
  boundary); a global plaintext non-loopback listener for Docker
  convenience (rejected: erases the local/LAN trust distinction D-044
  exists to protect); relaxing exact model/effort identity to widen the
  eligible set (rejected: D-054/D-055 invariants); starting a Responses
  adapter now (rejected: no evidence; explicitly deferred by D-043 and
  #137's non-goals).
- **Reconciliation:** D-044's "verified TLS everywhere / plain-HTTP
  loopback as a bounded exception" rule is amended exactly by the tier
  policy in point 8: loopback becomes a supported local transport and a
  bounded same-host container tier is architecturally permitted. The
  tiers govern CLIENT traffic to the COMPOSED HTTP LISTENER as a whole —
  in an explicit host-local mode that listener may carry execution,
  machine, control and administration HTTP over plaintext inside the
  accepted local trust boundary, with authentication, authorization, CSRF
  and credential separation fully enforced; only transport
  confidentiality relaxes inside that bounded boundary. Everything
  cross-host still requires TLS, `verify=false` never exists, no
  per-surface TLS/plaintext mixing exists on one listener, and the worker
  protocol transport keeps its existing rules completely unchanged.
  D-042
  (precedence), D-043 (execution contracts and the compatibility matrix),
  D-045 (surface versioning), D-053/D-054/D-055 (sources, efforts,
  logical resolution) are unchanged; this record adds the
  harness-independence framing, the semantic contract, the
  capability-intersection statement and the acceptance tiers on top of
  them.
- **Boundary:** Architecture-only. This record amends authoritative
  documents and settles direction; it implements nothing. The
  effective-limits intersection and its model-level aggregation land in
  #136; the client tool round trip on the Codex worker source lands in
  #137; the same-host container plaintext tier (including bridge
  loopback-publish support) is implemented under existing child #139
  together with the TLS lifecycle. Until #139 lands that mode, the
  implemented rule stays "non-loopback bind requires TLS", and
  tool-requiring requests to sources without an evidenced `tool_calls`
  capability fail closed.

### D-057 — Public recommendation contract: serialized candidates carry their catalog reasoning effort

- **Status:** Accepted (issue #148; branch `contract/reasoning-effort-serialization`)
- **Date:** 2026-09-28
- **Confidence:** High for the contract and its parity; the motivating gap is
  an observed external-consumer failure, not a projection.
- **Context:** Creatidy Kernel K8 (issue #11) failed its public-contract gate
  because `/v1/select` could not convey the exact execution configuration of
  a recommendation without forbidden inference: the reasoning effort is an
  authoritative selection input (the D-032 catalog field and the D-032/D-054
  effort tie-break), but the serialized `CandidateEvaluation` omitted it, and
  in the shipped catalog `identity.variant` names coincide with effort names —
  a calibration coincidence, not a contract. D-032 explicitly deferred public
  explicit effort output; that deferral is superseded by an observed consumer
  need.
- **Decision:**
  1. Every serialized `CandidateEvaluation` — hence `selected`,
     `alternatives`, `excluded`, `closest_candidates` and
     `recoverable_candidates` in `SelectionDecision` — carries
     `reasoning_effort: string | null`, and the member is always present.
  2. Provenance: the value is carried verbatim from the same
     `ModelCatalogEntry` that participated in ranking (a required
     construction argument, so a candidate evaluation cannot exist without
     its catalog provenance). It is never reconstructed after selection from
     `ModelIdentity.variant` or any other opaque identity, and no new
     inference or mapping rule is introduced.
  3. `null` means the entry has no configured effort and is materially
     distinct from the real configured effort `"none"`.
  4. Versioning: an additive backwards-compatible machine-interface v1
     domain field per `docs/machine-interfaces.md` (the D-039 `eligibility`
     precedent); envelope `schema_version` stays `1`; no compatibility
     serializer is needed.
  5. One-core parity: the field propagates through CLI JSON, loopback REST
     `/v1/select`, MCP `scarcity_select`, the authenticated control
     `/v1/select` and the remote bridge unchanged; no transport adapter gains
     selection logic.
  6. No selector-engine changes: ranking, capability minima, margins, model
     identity semantics and execution routing are untouched.
- **Alternatives considered:** (a) reconstruct effort after selection from
  `variant` — rejected: forbidden inference, wrong for unconfigured entries
  and for any future catalog where variant names diverge from efforts;
  (b) a machine-interface v2 bump — rejected: the frozen versioning rules
  permit additive backwards-compatible members within v1; (c) a
  selected-only top-level `reasoning_effort` — rejected: a special
  representation that diverges from every other candidate in the same
  decision; (d) folding effort into `ModelIdentity` — rejected: identity
  semantics are frozen and effort is calibrated configuration, not identity.
- **Boundary:** Public recommendation serialization only. No catalog ratings,
  capability claims, ranking semantics, model identity semantics, execution
  gateway behavior, provider telemetry or account/access-mode/business-model
  fields are changed. The D-032 deferral sentence in
  `docs/selection-policy.md` is updated accordingly.

### D-058 — Effective limits: the capability intersection, honest defaults, unenforceable-output normalization and model-level aggregation

- **Status:** Accepted (issue #136; child D of program #132; branch
  `gateway/effective-limits`)
- **Date:** 2026-09-28
- **Base:** `develop` @ `81b8e63` (D-056 merged as PR #147; D-057 — the
  reasoning-effort serialization contract, issue #148/PR #149 — merged
  while this branch was in flight, so this decision is numbered D-058)
- **Confidence:** High for the intersection, enforcement and
  aggregation rules (implemented and test-pinned at the HTTP boundary).
  The shipped default VALUES are evidence-based policy for the supported
  coding-agent workload and remain administrator-owned configuration.
- **Context:** D-056 fixed the per-route intersection rule
  (`model capability ∩ execution-channel capability ∩ administrator
  allowance`) and delegated to this child: the limits implementation,
  the Codex output-token semantics, the 272k context re-evidence, and
  the settlement of how per-route effective ceilings aggregate into one
  advertised model-level number. Before touching the Codex semantics the
  CURRENT runtime was re-evidenced (2026-09-28,
  `codex-cli 0.155.0-alpha.16.3`, binary-generated schemas + structure-
  only probes + official docs): the app-server turn contract carries NO
  output-token control (stable or experimental), exposes no
  context-ceiling discovery, and the 272000 registration fact could not
  be re-established from any provider surface (its original M06 citation
  never contained the number — provenance gap recorded in the evidence
  doc).
- **Decision:**
  1. **Per-route effective ceilings, exact-variant.** For one registered
     route and one limits dimension (context, output):
     `effective = min(known of: the EXACT calibrated variant's hard
     property, channel ceiling, administrator allowance)`; UNKNOWN when
     neither the variant nor the channel evidences a ceiling — an
     administrator allowance alone never certifies a capability, so an
     all-UNKNOWN input set yields `null`, never a number. The hard
     property is always the executing variant's own calibration
     (`provider`, `model`, exact `variant`): a request executing
     `gpt-X/max` uses max's proven maximum, never a sibling variant's
     and never a minimum across variants. New channel facts in
     `ExecutionCapabilities`: `output_limit_tokens` (evidenced output
     ceiling; `None` is UNKNOWN, never unlimited) and
     `output_limit_control` (`True` = the channel honors an explicit
     output limit; `False` = no such control exists on the channel;
     `None` = UNKNOWN, keeping the refuse-not-drop backstop).
  2. **Pre-ranking eligibility, then route-specific rejection-based
     enforcement.** Output capability gates routes BEFORE competitive
     ranking — a correctness requirement, not an optimization: with two
     routes serving the same exact model/effort, a request must execute
     on a route that satisfies it, never be routed to a weaker route and
     rejected there. The routing core's compatibility stage applies the
     shared output rule (`route_output_code`, one source of truth with
     post-admission enforcement) per candidate: a known effective output
     ceiling below the request, or a `output_limit_control: false`
     channel with a binding requested limit (or an unresolved variant /
     UNKNOWN hard maximum, which cannot prove the limit non-binding),
     makes that route INELIGIBLE before ranking, with the closed reason
     codes `output_limit_unknown` / `output_limit_insufficient` /
     `output_limit_unenforceable`. Pinned requests have no alternate
     routing: the pinned route is evaluated exactly and rejected with
     the mapped typed 400s. After admission the coordinator enforces the
     SELECTED route's effective ceilings (`context_length_exceeded`,
     `output_limit_exceeded`) — defense in depth, never silent clipping.
     The administrator's global pre-check stays authoritative and runs
     first; it is deliberately NOT part of pre-ranking eligibility
     because it is uniform across routes (it can never discriminate
     between them) and is enforced before routing I/O; a client request
     can never raise any limit.
  3. **Unenforceable-output normalization (Codex rule).** On a channel
     evidencing `output_limit_control: false` (today the Codex
     execution surface), an explicitly requested output limit cannot be
     honored. It is normalized away ONLY when non-binding — at or above
     the exact selected model's proven hard maximum
     (`hard_properties.output_tokens`) — and the normalization is
     audited (`output_limit_normalized` on EVERY terminal audit record
     written after the normalization — completed, failed, failed-
     ambiguous, timed out, cancelled and unexpected failure after
     dispatch — never on rejections that precede normalization, and
     never replacing the primary failure reason); a smaller (binding)
     request is rejected `output_limit_unenforceable` rather than
     silently ignored; an UNKNOWN hard maximum is never normalized.
     Arbitrary
     `generation_params` remain refuse-not-drop everywhere. The rule is
     channel-fact-driven, never client-identity-driven; the Codex
     adapter keeps the same typed refusal as its preflight backstop.
  4. **Model-level aggregation (the delegated settlement).** Multiple
     routes serving one logical model may carry different effective
     ceilings; admission stays route-specific. `GET /v1/models`
     advertises as the headline (`effective_context_limit_tokens`,
     `max_output_tokens`) the STRONGEST bound route's effective ceiling
     — pre-ranking eligibility routes each request to a route whose
     evidenced capability satisfies its semantics — plus an additive
     `x_scarcity_router.routes` array carrying
     every bound resource's own effective ceilings (`null` when
     unknown), so the spread is visible: the headline is never presented
     as if every route supports it, requests are never constrained to
     the weakest route, and UNKNOWN never becomes a number. The headline
     is executable, not aspirational: pre-ranking output eligibility
     (point 2) routes each request to a route that actually satisfies
     it. Each route's detail is computed per exact calibrated variant it
     binds (point 1) and reports the WEAKEST such variant, so the detail
     never over-advertises any variant the route serves. One boundary
     of the headline's executability claim: on channels without an
     output-limit control (point 3), an explicit binding limit below the
     exact variant's proven maximum cannot be carried by any route and
     finds no eligible target — the typed `output_limit_unenforceable`
     400 (mapped for pinned and unpinned decisions alike), with the
     remediations being to omit the limit or request at or above the
     advertised maximum. This
     supersedes the D-055 interim reading of `max_output_tokens` as the
     bare model hard property (D-055 explicitly deferred channel-level
     output capability to this child); the UNKNOWN→`null` rule is
     D-055's unchanged precedent.
  5. **Honest defaults: administrator policy, not channel capability.**
     The shipped `GatewayLimits` defaults are bounded operational guards
     that only narrow; they are deliberately NOT derived from any single
     channel's registration fact, and what a route CAN do lives in the
     per-route capability intersection, not in these numbers. Defaults:
     16 MiB request body, 2,097,152 (2^21) input-context tokens, 131072
     output tokens and 1200 s execution time. The body bound carries
     deliberate headroom above the largest evidenced context (a full
     1.05M-token conversation is ~4.2 MiB of raw text at the documented
     chars/4 estimator; JSON escaping, tool schemas and framing inflate
     the wire body) and is intentionally tokenization-independent rather
     than computed from tokens. The input-context guard sits one binary
     order above the strongest evidenced model hard context in the
     current catalog (1.05M), so policy never silently narrows an
     evidenced route — the earlier 272000 default conflated the Codex
     channel's registration fact with gateway policy and would have
     silently capped every stronger route. Reachability is enforced per
     route from the model/channel intersection (the >272k request
     executes on an evidenced 1.05M route and is rejected on the 272k
     Codex channel). All values stay administrator-owned: every one may
     be lowered knowingly, non-default limits are exactly what the
     configuration export represents, and an explicit legacy value
     (e.g. `max_output_tokens: 16384`) stays explicit after upgrade.
     Concurrency defaults are unchanged.
  6. **Context re-evidence outcome.** The 272000 Codex channel fact is
     RETAINED as the owner-reviewed registration fact (not re-confirmed:
     no provider surface publishes or exposes it today; the runtime's
     `contextWindowExceeded` failure signal is the backstop), with the
     provenance gap recorded. The effective context a client is shown or
     admitted against is always the intersection above — never the bare
     272000 claim.
- **Reason:** Program #132's acceptance failure 3 (a normal supported
  model unusable under an invisible generic ceiling) is a defaults and
  visibility problem, not a safeguard problem: the safeguards
  (rejection-based enforcement, administrator authority, UNKNOWN
  fail-closed) are preserved and made visible. Delegating the
  aggregation settlement here (D-056 pt 6) required choosing honestly
  among per-route facts: strongest-only advertising lies about weak
  routes, weakest-route aggregation needlessly constrains what stronger
  routes execute, and UNKNOWN-to-number fabrication is forbidden —
  strongest-headline + per-route detail + null-UNKNOWN satisfies all
  three constraints and gives child H the exact per-route data its
  operator surface consumes.
- **Alternatives considered:** advertising the weakest route's ceiling
  (rejected: hides capability stronger routes genuinely provide);
  advertising the strongest route with no per-route detail (rejected:
  reads as "every route supports it"); folding the administrator
  allowance alone into UNKNOWN intersections to manufacture a number
  (rejected: D-056's UNKNOWN discipline); mapping `max_output_tokens`
  onto the Codex channel (rejected: no control exists to map —
  re-evidenced 2026-09-28); enforcing output capability only after
  admission (rejected by remediation review: with two routes serving the
  same exact identity, select-then-reject can return a failure another
  route would have executed — pre-ranking eligibility is a correctness
  requirement of D-056's "routes only to a source whose evidenced
  capability satisfies the full semantic request", so the routing core's
  compatibility stage now applies the shared output rule before ranking);
  keeping a 272000 default administrator input ceiling because Codex
  carries 272000 (rejected: that conflates one channel's registration
  fact with gateway policy and silently caps every stronger evidenced
  route); computing hard properties as a minimum across a model's
  variants (rejected: the executing identity is the exact variant; a
  sibling variant's calibration is not evidence for it);
  dropping the 272000 fact to UNKNOWN (rejected: it is an
  administrator-owned registration fact, and retracting it without new
  contrary evidence would fail the supported workload closed for no
  evidenced reason — the provenance gap is recorded instead).
- **Reconciliation:** D-056 pt 6 (intersection; aggregation delegated
  here) is implemented by points 1–4; D-055's `max_output_tokens`
  interim semantics are superseded by point 4 as D-055 itself anticipated;
  D-042 (request narrowing only), D-043 (matrix authority for
  compatibility cells), D-044 (bounded limits discipline) and
  D-053/D-054/D-055 are otherwise unchanged. The child-A acceptance pin
  (representative output ceiling) flips to the new contract.
- **Boundary:** Implementation of the limits dimensions of the D-056
  intersection on the existing execution surface (v1-additive: a
  headline whose value changes only where multi-route spreads or
  channel facts now exist, plus one additive metadata array and three
  additive closed error codes). The routing core's compatibility stage
  gains the pre-ranking output-eligibility check mandated by point 2 —
  the one routing/admission path, no second selector, no selector-engine
  change (ranking, capability minima and margins untouched). No
  tool-call work (#137); no operator UI (child H consumes
  `x_scarcity_router.routes`); no new execution channel. Merged D-057 is
  untouched.

### D-059 — Dated blackout policy: temporary Z.ai campaigns ride the existing schedule machinery

- **Status:** Accepted (issue #154; branch `policy/zai-temp-campaigns`)
- **Date:** 2026-09-28
- **Confidence:** High for the campaign facts themselves — they are quoted
  from current official Z.ai documentation (fetched 2026-09-28): the Plan
  Update Announcement
  (https://docs.z.ai/devpack/notice/usage-revision.md): "From September 25
  to October 7, 2026, all-day usage will be charged at the off-peak rate."
  with "Peak hours: Monday to Friday, 14:00–18:00 Singapore Standard Time
  (UTC+8)" and GLM-5.3 at "1× during off-peak hours and 3× during peak
  hours" / GLM-5.3-Flash at "0.4× during off-peak hours and 1.2× during
  peak hours"; and the GLM-5.3-Flash Usage Campaign notice
  (https://docs.z.ai/devpack/notice/event-glm-5.3-flash.md): "Campaign
  period: September 3, 2026 to October 7, 2026", "every day from 23:00 to
  09:00 the following day" Singapore Time, "Zero quota consumption for
  unlimited usage" via ZCode/AutoClaw, "Available quota is doubled based on
  your plan's standard quota rules" via other supported agents, "This
  campaign takes effect only in ZCode version 3.10 and later.", the 5
  hours/week participation cap, and "This campaign applies only to
  GLM-5.3-Flash."
- **Context:** The shipped default selector policy
  (`examples/selector-policy.json`, provisioned on first use) models Z.ai
  peak hours as a standing weekly blackout `zai-peak-hours-sgt`
  (Mon–Fri 14:00–18:00 Asia/Singapore, `preserve_zai_offpeak`). During the
  vendor's all-day off-peak campaign the blackout still fires in every
  nominal peak window, so an otherwise eligible request constrained to
  `zai/glm-5.3` or `zai/glm-5.3-flash` is excluded as `policy_blocked`
  even though the plan is billed at the cheap off-peak rate — the opposite
  of the rule's conservation intent. Separately, the shipped Flash-campaign
  happy hour `zai-flash-campaign-night-sgt` carried the stale
  `end_date: 2026-09-20`; the vendor extended the campaign through
  October 7, 2026.
- **Decision:**
  1. `WeeklyBlackoutRule` gains the same optional inclusive local calendar
     bounds `start_date`/`end_date` (`YYYY-MM-DD`, in the rule's zone,
     `start_date <= end_date`) that `WeeklyHappyHourRule` has had since
     D-035, backed by shared helpers (`_v_date_bounds`,
     `_date_bounds_contain`, `_date_bounds_expired`) so the two rule kinds
     cannot drift at boundaries — the same one-shared-matcher principle
     D-035 set for the weekly window. A blackout whose weekly window
     covers an instant while its date bounds do not does not block: the
     ordinary peak schedule is suspended, not enforced. This amends
     D-026 additively.
  2. Explanation symmetry with D-035: `WeeklyBlackoutRule` gains
     `is_date_expired_at`, and `SelectionDecision` gains the additive
     member `expired_blackout_rules` (sorted, serialized only when
     non-empty, `--explain` lists it) naming parked rules — the
     "campaign suspended my blackout" signal. It is explanation-only
     provenance and never an eligibility input. Envelope `schema_version`
     stays 1; documents without the new rule keys load and round-trip
     unchanged (the D-039 `eligibility` / D-035 additive precedent).
  3. The shipped default encodes the two temporary campaigns as dated
     policy over the unchanged permanent baseline: the peak blackout is
     split into `zai-peak-hours-sgt` (`end_date: 2026-09-24`) and
     `zai-peak-hours-sgt-post-campaign` (`start_date: 2026-10-08`), both
     otherwise identical, so the campaign is the dated gap between them
     (September 25 through October 7 inclusive, calendar-date granular as
     officially defined) and ordinary peak behavior resumes on October 8
     without another change; `zai-flash-campaign-night-sgt` is extended to
     `end_date: 2026-10-07`. The permanent weekly peak schedule is NOT
     replaced by "always off-peak" and peak logic is not disabled.
  4. Execution-method economics stay out of selection fact: the Flash
     campaign's zero-quota-via-ZCode-≥-3.10/AutoClaw versus doubled-quota
     distinction and its 5 h/week participation cap are NOT modeled as
     routing inputs, because the selector has no authoritative per-request
     execution-source identity or version (D-053 sources are
     administrator grants bound to workers, not request attestation). The
     happy-hour rule remains the honest representation — a ranking
     preference inside the documented nightly window, never an
     eligibility or zero-cost claim; capacity exhaustion still excludes.
     If execution-source attestation becomes authoritative, that is a
     separate decision.
- **Alternatives considered:** (a) disabling or globally suspending the
  peak blackout for the campaign — rejected: it erases the permanent
  baseline and requires remembering to restore it; (b) a new generalized
  "campaign" framework overriding blackouts — rejected: D-035's date
  bounds already express a dated policy window and a second mechanism
  would drift against it; (c) a dated happy hour to "lift" the blackout —
  rejected: preferences never bypass eligibility stages and a 24-hour
  preference window is inexpressible (`start == end` is invalid); (d)
  modeling the Flash zero-quota benefit as selection fact keyed on a
  guessed execution source — rejected: fabricated certainty, violates
  harness-independence and the fail-closed evidence rules; (e) encoding
  the campaign only in documentation without dated rules — rejected: the
  selector would keep excluding Z.ai during the campaign.
- **Boundary:** `scarcity_router/policy.py`, `scarcity_router/selector.py`,
  `scarcity_router/selection_app.py` explanation rendering,
  `examples/selector-policy.json`, tests, `README.md` and this record plus
  `docs/selection-policy.md`. No catalog ratings, capability claims,
  qualitative ranking semantics, model identity semantics, capacity
  telemetry, execution gateway behavior, REST/MCP schema versions or
  serialized-contract breaking changes. The official campaign documents
  give the all-day campaign as calendar dates without an hour-level
  boundary; the inclusive local-calendar-date encoding follows the D-035
  convention and is recorded here as the resolved interpretation.

### D-061 — M07 Stage 2 reopen evaluation: all gates pass under single-owner scope; Stage 2 REOPENED

- **Status:** Accepted (owner-authorized reopen evaluation; gate C
  re-evaluated the same day on the owner's direction; issue #92)
- **Date:** 2026-09-28
- **Issue:** BioMedical-IT/scarcity-router#92 (M07); executes the D-047
  point-4 reopen procedure; evidence:
  [`docs/zcode-adapter-stage2-evidence.md`](zcode-adapter-stage2-evidence.md)
- **Confidence:** High for the interface, permission and live findings
  (first-party source at a pinned release plus a live probe). High for
  the terms verdict within its method: a clause-by-clause textual
  analysis of current official ZCode/Z.ai sources (ZCode ToS effective
  2026-06-15, Z.AI ToU 2026-04-14, GLM Coding Plan Usage Policy,
  Subscription Terms, devpack overview and ZCode tool guide; all
  retrieved 2026-09-28), quoted verbatim in the evidence document. The
  two interpretive readings (network-proxy scope; third-party scope)
  are interpretations of official text, not vendor statements; the
  verdict is scoped to the recorded single-owner deployment scope and
  voided by any widening of it.
- **Context:** D-047 closed M07 Stage 2 with a reopen condition: M07 may
  be reconsidered only when ZCode ships an official supported
  programmatic interface AND the applicable vendor terms permit the
  intended use, through a new superseding decision. The owner authorized
  a re-evaluation after ZCode published an open-source CLI. The first
  pass of this evaluation (this decision as originally recorded, head
  `112e950`) accepted the interface and permission evidence but
  concluded the terms gate unresolved, reading Scarcity Router's
  execution-routing role as "proxy-style use" lacking vendor
  authorization. The owner directed a re-evaluation of the terms gate
  only, against the concrete deployment scope (one natural-person
  account owner; the owner's own paid GLM Coding Plan; supported
  installation and authentication; local subprocess launch of the
  official CLI; credentials local; no third party, no public or
  multi-user gateway, no resale, no pooling, no quota circumvention, no
  scraping/IPC/reverse engineering/spoofing), noting that D-047 was
  written when no supported external interface existed and the
  contemplated path was undocumented desktop IPC — a materially
  different fact pattern. The decision id leaves D-060 unassigned on
  purpose: open issue #156 reserves D-060 for the delegated-model-
  governance record (the same gap-handling precedent as the
  D-057/D-058 renumber in PR #152).
- **Decision:**
  1. **D-047 reopen condition 1 is now MET.** ZCode release v3.14.3
     (2026-09-24, commit `29628c9`) ships a first-party Apache-2.0 CLI
     (`apps/zcode-cli`) with an officially documented non-interactive
     path: `--prompt`/`-p`, `--target`, `--cwd`, `--mode`, strict
     `--output-format text|json|stream-json` (unknown values are
     rejected, never silently downgraded to text), NDJSON session events
     terminated by a typed final result, `--disallowed-tools`,
     `--resume`, `app-server`/`agent-server` and `doctor --json`.
     `NOTICE.md` documents the non-interactive `--prompt` path and the
     automation-risk table in the vendor's own words. Stage 1's
     "no supported programmatic surface" finding no longer holds.
  2. **A supported safe permission model exists**, satisfying the
     evaluation's requirement that the integration must not rely
     silently on an unsafe unrestricted execution mode. Headless
     `--prompt` defaults to yolo — confirmed in help text,
     `NOTICE.md` and source (`DEFAULT_HEADLESS_PROMPT_MODE`) — but
     `--mode build|plan|edit` is first-party supported, and under
     non-yolo modes every side-effecting/high/critical tool returns an
     `ask` decision that a headless run cannot answer: the default
     `DenyPermissionBroker` denies it. The failure mode is fail-closed.
     Any future adapter must always pass an explicit safe mode, never
     rely on the default.
  3. **D-047 reopen condition 2 is MET under the recorded single-owner
     deployment scope.** Clause-by-clause analysis of the official
     sources (quotes and retrieval dates in the evidence document,
     section 5): the "unauthorized proxy server" prohibition (ZCode ToS
     §IV) targets network-infrastructure misuse — "using ZCode as a
     virtual server, unauthorized proxy server, or mail server" — and
     the proposed architecture has no proxied resource, no proxy
     beneficiary and no network/service boundary: the only model client
     is the owner's own authenticated CLI process launched locally.
     The third-party clauses (ZCode ToS §III–§IV; Coding Plan Usage
     Policy; Subscription Terms §4.3) address other persons or
     organizations receiving account access — "anyone other than the
     original registrant", "bulk or automated usage on behalf of
     others" — and the ZCode ToS itself deems account activities the
     owner's own actions and CLI operations "an extension of your own
     actions"; owner-controlled software is the owner's instrument, not
     a third party. The automated-means clauses are purpose-bound to
     scraping and unauthorized access, not to invoking the vendor's own
     product. The commercial-use limitation (ZCode ToS §VI.2) is
     expressly lifted when the user "subscribed to the corresponding
     services on ZCode and paid the applicable fees"; official
     documentation (devpack overview; the vendor's "Using GLM Coding
     Plan in ZCode" guide) establishes the paid GLM Coding Plan as that
     corresponding service for coding through ZCode, so no separate
     written vendor authorization is required for the subscribed coding
     use. The supported-tools rule (Usage Policy; Subscription Terms
     §4.2) is satisfied by construction — the only model client is the
     official tool. No remaining clause clearly prohibits the exact
     deployment; generic reservations are insufficient under the
     evaluation rule.
  4. **Live feasibility (recorded as gate D in the evidence document;
     advisory — points 1–3 govern).** The CLI
     was built from the pinned official source and probed in a
     disposable workspace: headless invocation without a shell wrapper, structured
     event stream, typed provider-error attribution, meaningful exit
     status, timeout bounding, stderr separation and OS-boundary SIGTERM
     cancellation all demonstrated; `doctor --json` is a usable
     capability probe. A successful completion was not observed because
     this workstation's shared configuration pins a custom provider
     endpoint that currently fails the CLI's TLS validation — the CLI
     refused it instead of bypassing validation, which is itself
     favorable evidence. The interface carried the spike; the
     environment did not.
  5. **M07 Stage 2 is REOPENED; D-047's Stage-2 NO-GO is superseded**
     through the point-4 reopen procedure D-047 itself defined — both
     conjuncts of the reopen condition are met. Implementation of the
     ZCode CLI execution adapter is authorized subject to (a) the
     already-established technical constraints: explicit safe
     permission mode always passed (never the yolo default), typed
     denial outcomes, bounded runtimes, cancellation, redaction,
     dated-version capability pinning; and (b) the retained exclusions
     in point 6. The implementation is a follow-up task; the change
     recording this decision is documentation-only.
  6. **Scope boundary of this PASS (retained exclusions).** The terms
     verdict covers exactly the single-owner local integration. Outside
     the evaluation — each requiring a new decision before any such
     use — are: sharing credentials or account access with any third
     party; a public or multi-user ZCode gateway; resale or repackaging
     of access; account pooling; quota circumvention; use of the plan
     outside officially supported tools (the adapter must never extract
     plan credentials or call the coding endpoints directly from
     Scarcity Router); modifying or bypassing ZCode security-
     restriction or permission configuration; providing model
     capabilities as a service to third parties (Subscription Terms
     §4.2). Any widening of the deployment scope voids this evaluation.
- **Reason:** The reopen condition was written as a conjunction and
  both conjuncts are now met. The first pass preserved NO-GO by reading
  the router's local process orchestration as "proxy-style use" —
  an inference from the product's routing function that the
  re-evaluation retracts — without analyzing the third-party clauses'
  person-focused objects or the ToS §VI.2 paid-subscription exception
  at all. D-047's caution was formed under a materially different fact
  pattern (no official external interface; undocumented desktop IPC);
  its own point-4 procedure requires a superseding decision on current
  facts, which this record provides with verbatim official quotations.
- **Alternatives considered:** (a) keeping NO-GO pending written vendor
  authorization — rejected: the Terms themselves provide the
  paid-subscription exception (§VI.2) and no analyzed clause reaches
  the described architecture; inventing a written-authorization
  requirement for this path would contradict the official text, which
  reserves written agreements for use outside supported tools
  (Subscription Terms §4.2); (b) recording UNCLEAR — rejected: UNCLEAR
  requires an applicable clause whose scope is genuinely ambiguous for
  this architecture; the clause-by-clause review found none, and the
  two readings the verdict relies on are supported by the clauses'
  objects and the ToS's own deeming language; (c) implementing the
  adapter in this same change — rejected: the owner scoped this
  remediation to the evidence record, D-061 and existing M07
  cross-references; the implementation follows as its own task; (d)
  recording no decision and only keeping the evidence doc — rejected:
  D-047 requires reopenings to go through an explicit decision.
- **Boundary:** Documentation only — this record,
  `docs/zcode-adapter-stage2-evidence.md`, and dated cross-reference
  updates in `docs/roadmap.md`, `docs/architecture.md` and
  `docs/providers.md`. No code, no catalog ratings, no capability
  claims, no serialized contracts, no execution-surface behavior. M04's
  Z.ai HTTP/API path (D-047 point 5) is unaffected.

### D-062 — Client-owned tool continuation on the Codex execution source: the Family-A suspended turn, worker protocol v3 and the bounded continuation boundary

- **Status:** Accepted (issue #137; child E of program #132; branch
  `gateway/codex-client-tools`). Numbered D-062 because D-060 is
  reserved by open issue #156 and D-061 was taken (merged mid-flight)
  while this branch was in flight; the renumbering is a scoped
  substitution of this section only — D-061's own reference to the
  D-060 reservation is history and stays untouched.
- **Date:** 2026-09-28
- **Base:** `develop` @ `6fec46c` (D-058/#136 and D-059/#154 merged;
  #150's Stage-A reuse evidence consumed as input, its program untouched)
- **Confidence:** High for the responsibility boundary, the state
  machine, the exactly-once continuation discipline and the security
  invariants (implemented and test-pinned at the HTTP, protocol and
  adapter boundaries against the deterministic fake App Server). The
  LIVE signed-in round trip stays behind the recorded
  ``LIVE_CODEX_SUBSCRIPTION``-class gate: the tool cells are PARTIAL,
  never PASS, until that acceptance. The ``success`` mapping (pt 6)
  is an OWNER DECISION accepting a deliberately lossy translation —
  its provenance is the owner's resolution of the 2026-09-28 decision
  packet, not mechanism evidence.
- **Context:** #137's investigation concluded TOOL_BRIDGE_VIABLE
  (2026-09-28, issue comment): the client-tool mechanism on the current
  runtime (``codex-cli 0.155.0-alpha.16.3``; upstream re-pin
  ``rust-v0.157.1`` @ ``36650394`` by #150) is ``dynamicTools`` on
  ``thread/start``, gated by the single ``experimentalApi`` capability,
  with ``item/tool/call`` as the per-invocation suspension and a
  ``{success, contentItems}`` answer into the SAME thread/turn.
  Declarations are THREAD-scoped, not per-turn (F2), which makes the
  tool set part of continuation identity. Family B (stateless
  reconstruction) was not proved semantically equivalent (its two
  hinges — interrupt-while-pending and inject_items fidelity — are
  unverified), so under #137's frozen rule Family A is the only
  selectable design.
- **Decision:**
  1. **Family A — the suspension IS the mechanism.** One Codex
     App Server process, one thread, one turn per logical backend
     execution. When Codex emits ``item/tool/call``, the worker holds
     the request unanswered, relays it to the gateway over the worker
     protocol, and the gateway ends that HTTP leg with a normal OpenAI
     ``assistant.tool_calls`` + ``finish_reason="tool_calls"``
     response. The harness executes its own tool; the next ordinary
     Chat Completions request carries ``role:"tool"``; the gateway
     answers the held ``item/tool/call`` with the harness's verbatim
     text so the SAME turn continues — final answer or another
     evidenced suspension. Reconstruction, replay into a new thread,
     rerouting of a suspended turn and silent restarts do not exist; a
     lost suspended runtime is a typed failure
     (``continuation_not_found`` before delivery, honest
     ``ambiguous_execution_state`` after it).
  2. **Worker protocol v3 (closed, version-gated).** Exactly two new
     attempt-scoped messages: ``execute_tool_call``
     (worker→server: ``attempt_id``, backend ``call_id``, ``name``,
     ``arguments`` JSON text, optional pre-suspension ``content``) and
     ``execute_tool_result`` (server→worker: the harness's text
     content for that call, ≤ 4 MiB). ``WORKER_PROTOCOL_VERSION = 3``;
     the server accepts (3, 2, 1). v1/v2 sessions never carry the v3
     vocabulary (violation is fatal), an old worker is NEVER
     tool-continuation-capable, and ordinary non-tool execution on old
     workers is unchanged. The transport, framing, authentication and
     exactly-once dispatch discipline are untouched; there is still no
     arbitrary-command surface and no second transport.
  3. **Opaque, single-subscriber continuation identity.** The
     externally visible ``tool_call_id`` is a server-issued random
     token (``srct-`` + 128 bits); Codex's ``callId``, thread ids and
     process facts never leave the worker. One bounded server-side
     registry (≤ 64 pending) maps token → suspended execution bound to
     the authenticated client, the exact worker/resource, the original
     tool set fingerprint, the conversation-prefix fingerprint, the
     echoed assistant tool_calls and the absolute deadline. Exactly one
     client may submit the result and exactly one result is accepted:
     replay/double-delivery is ``409 continuation_already_resolved``
     (a bounded client-scoped tombstone ring keeps post-terminal
     replays precise), a foreign client's replay is indistinguishably
     ``404 continuation_not_found``, and every fingerprint mismatch
     (model, effort, tools, tool_choice, prefix, assistant echo, extra
     tool messages) is ``400 continuation_mismatch``. Prompt, tool
     arguments and tool results are never stored — only bounded
     digests.
  4. **One absolute lifetime — reuse, not a new policy.** The logical
     model turn's budget is the ORIGINAL attempt's admission deadline
     (``execution_time_limit_seconds`` from the initial dispatch). The
     worker's existing deadline timer (already armed on the execute
     frame) interrupts the suspended Codex turn at expiry; the
     gateway's reaper tick additionally expires the registry record and
     cancels the worker turn; a later tool result receives the typed
     expired/not-found response. No per-leg reset exists, so no request
     pattern can keep a Codex process alive indefinitely, and no new
     client-expandable knob was introduced.
  5. **Narrowly scoped experimental API.** The stable surface keeps
     ``initialize`` with empty ``capabilities`` byte-for-byte. ONLY a
     request that actually carries client tools opts into
     ``capabilities.experimentalApi = true`` and declares the client's
     function tools verbatim as thread-scoped ``dynamicTools`` (no
     renaming, truncation, schema weakening or sanitization; bounded
     count/bytes/depth; anything unrepresentable is a typed
     pre-execution rejection). Tool-``choice`` modes the surface cannot
     enforce (``required``/named/``none``) are refused before
     execution — no prompt-based emulation; ``parallel_tool_calls``
     keeps its existing refuse-not-drop treatment (it lands in
     ``generation_params``), and sequential multi-round turns are
     bounded (32 rounds/turn) with one pending call at a time.
  6. **The ``success`` semantic: explicit OWNER DECISION — an
     accepted lossy protocol translation (resolves the 2026-09-28
     decision packet; supersedes the interim answer-point STOP).**
     Upstream (verified first-hand at ``openai/codex`` @ ``36650394``,
     ``codex-rs/protocol/src/protocol.rs``) defines the dynamic-tool
     answer's ``success`` as "Whether the tool call succeeded" — a
     REQUIRED ``bool`` with no default. The generic Chat Completions
     ``role:"tool"`` message (execution surface v1: text-only, closed
     field set) carries NO independent boolean expressing whether the
     external tool OPERATION succeeded, so the richer upstream
     distinction cannot be preserved across this source contract. The
     OWNER has therefore accepted, for the generic Chat Completions
     execution surface, the explicit compatibility rule: **a
     syntactically valid ``role:"tool"`` message with the expected
     ``tool_call_id`` is represented on the Codex side as
     ``DynamicToolCallResponse {success: true, contentItems:
     [{"type": "inputText", "text": <verbatim message content>}]}``.**
     This is an owner-accepted LOSSY protocol translation and must be
     read exactly as follows: it is NOT the native meaning of Codex
     ``success`` (the upstream fact above stands); ``success: true``
     does NOT prove the external operation succeeded; it asserts only
     that the generic result is represented as a successfully returned
     function-call output on the Codex side. Semantic/tool failures
     may still be represented by the harness in the verbatim result
     content, which Scarcity Router never inspects, parses,
     pattern-matches or reinterprets; ``success: false`` is never
     inferred from content, HTTP outcomes or id validity. The rule
     applies generically to every conforming Chat Completions client —
     no client-specific branch exists. The mapping is applied only
     after ALL continuation validation has succeeded (exact client,
     exact continuation, digest-validated echo, exactly-once claim,
     current hard-authority recheck, absolute deadline). The
     interim answer-point STOP (refusing the answer as
     ``tool_result_success_unresolved``) is superseded by this
     decision and removed.
  7. **Honest audit across the multi-request turn.** The initial leg
     audits ``completed`` with an ``unknown``-status, usage-free call
     observation (the provider call is open) plus the additive reason
     code ``suspended_for_client_tool``; the terminal continuation leg
     audits ``completed`` with the turn's SINGLE usage-bearing
     observation plus ``continuation_resumed`` and repeats the
     original decision/target identity. Usage is therefore carried
     exactly once; records correlate by shared ``decision_id``. Additive
     reason codes only; the frozen field set is unchanged.
  8. **Capability honesty and rolling upgrade.** ``tool_calls`` and
     ``tool_results`` move UNSUPPORTED → PARTIAL (dated 2026-09-28:
     mechanism evidence + the deterministic round trip under the pt 6
     owner-approved ``success`` mapping; signed-in live acceptance
     still outstanding — neither cell is claimed PASS) and the Codex
     surface registration fact ``tool_calls`` becomes true — but tool
     eligibility additionally requires the LIVE worker session to
     negotiate protocol v3, so an old worker never becomes tool-call
     eligible because the static matrix moved. A tool-bearing request
     selected onto a v3-less worker fails closed with a typed backend
     failure before any experimental API use.
  9. **Sticky vs revocable.** Competitive changes (D-059 campaigns,
     blackouts, scarcity, quota, newly-cheaper resources) can never
     move or re-rank a suspended turn — the continuation path performs
     no routing I/O at all. Hard authority is separate: worker/source
     revocation, source disappearance, session loss and expiry
     terminate the pending turn (interrupt + bounded process teardown)
     and fail the continuation closed.
- **Reason:** The investigation's evidence (mechanism-level, three
  agreeing classes) leaves exactly one protocol-native design, and the
  frozen #137 constraints (generic OpenAI continuation carrier, no
  cross-client access, bounded lifetime, closed versioned worker
  contract, honest evidence) each map onto one mechanism above. Reusing
  the admission deadline as the turn lifetime avoids a second policy
  surface while satisfying the no-loophole requirement.
- **Alternatives considered:** Family B stateless reconstruction
  (rejected: semantic equivalence unproved — the #137 STOP rule);
  passing Codex's ``callId`` through as the client-visible tool_call_id
  (rejected: leaks worker-internal correlation ids and grants nothing
  back — an opaque server-issued token is strictly safer); a new
  administrator ``continuation_ttl_seconds`` (rejected for now: the
  admission deadline already bounds the whole turn and a second
  configurable lifetime invites divergence; revisiting is cheap if a
  real workload needs a longer tool budget than its inference budget);
  enabling ``experimentalApi`` globally (rejected: scope creep on the
  experimental surface); serving parallel dynamic-tool fan-out
  (rejected: unevidenced; ``parallel_tool_calls`` stays
  refuse-not-drop); durable continuation state (rejected: in-memory is
  the honest architecture — a gateway restart loses pending
  continuations and says so).
- **Reconciliation:** D-056 pt 5 (the client-owned tool lifecycle) is
  implemented for the Codex source; D-043's worker-protocol closedness
  is preserved through an explicit version bump; D-058's effective
  limits, output-limit normalization and audit provenance are
  untouched and apply to the initial tool-bearing leg as to any Codex
  request; D-059's policy semantics govern initial selection only and
  by construction cannot reroute a suspended turn. The #137 frozen
  scope's non-goals stand: no Responses API, no Anthropic/MCP bridge,
  no worker-side or router-side tool execution. The pt 6 ``success``
  mapping is an amendment to THIS record resolving its own decision
  packet — no new decision number is created, and the upstream fact it
  cites ("Whether the tool call succeeded") remains the authoritative
  description of Codex's native semantic.
- **Boundary:** ``worker_protocol.py``, ``worker_endpoint.py``,
  ``worker_client.py``, ``worker_bridged_adapter.py``,
  ``worker_codex_adapter.py``, ``worker_local_adapters.py``,
  ``gateway_continuation.py`` (new), ``gateway_adapters.py``,
  ``gateway_coordinator.py``, ``gateway_contracts.py``,
  ``routing_core.py`` (the live v3 availability gate, the
  ``continuation_capable_resource_ids`` request input and the
  compatibility reason-code dedup), ``control_api.py``,
  ``control_server.py``, ``codex_worker_evidence.py``,
  ``execution_sources.py``, tests,
  ``docs/worker-protocol.md``, ``docs/execution-surface.md``,
  ``docs/codex-adapter-stage1-evidence.md`` and this record. The live
  signed-in acceptance remains open; no cell above PARTIAL is claimed.

### D-063 — M07 Stage 2 implementation: the ZCode execution source behind the existing D-053 source architecture

Current-state qualification (2026-10-04, #173): the workspace-editing path
below is integrated and preserved in this documentation task. It conflicts
with D-068's agreed Kernel/harness workspace ownership; U-014 / #180 require
explicit compatibility/authority/migration disposition. Do not describe it as
target conformance or replace it silently. PR #161 records historical live
acceptance at `a89975f`, beyond the earlier TLS-blocked Stage-2 evidence;
neither is a new live check of the current deployment.

- **Status:** Accepted, AMENDED 2026-09-29 (issue #92; branch
  `task/92-zcode-stage2`; implements the scope D-061 authorized; the
  amendment records the owner-directed remediation round on PR #161 —
  authorized-workspace execution, the evidenced `--mode edit`
  semantics, and the routable plan-managed lane — in place, without a
  corrective decision chain; the original 2026-09-28 record stands
  below with its superseded choices corrected at each point)
- **Date:** 2026-09-28 (amended 2026-09-29)
- **Base:** `develop` @ `59538e9` (D-061 merged via PR #157)
- **Confidence:** High for the integration shape (the D-053/D-056
  mechanisms are reused unchanged); the honest-limitation choices below
  follow directly from the D-061 evidence record's surface facts. The
  decision id skips D-062 on purpose: two open PRs (#159, #160) both
  carry D-062 records on their branches, and the collision is already
  annotated on both; numbering this record D-063 avoids a third claim
  on the same id.
- **Context:** D-061 reopened M07 Stage 2 and authorized implementing
  the ZCode CLI execution adapter under recorded constraints (explicit
  safe permission mode always passed, typed denials, bounded runtimes,
  cancellation, redaction, dated-version capability pinning; the
  single-owner scope and retained exclusions). The evidence record
  pins the executable surface facts this implementation had to fit:
  headless `--prompt` (yolo default), `--mode build|edit|plan|yolo`,
  `--cwd`, strict `--output-format text|json|stream-json`, NDJSON
  events terminated by a typed final result, `doctor --json`, exit
  semantics — and NO supported model listing, NO supported headless
  model steering, and NO supported non-inference authentication probe.
- **Decision:**
  1. **One execution source kind behind the existing architecture.**
     The adapter is a worker-side D-053 SOURCE INSTANCE
     (`zcode:<source_id>`), the M05 `LocalAdapter` seam, the D-049
     `worker_bridged` channel and the D-053 inventory/report path —
     no second runtime architecture, no new execution channel, no
     legacy hand-configured single-model mode. The closed kind
     vocabulary gains `zcode_subscription` (provider `zai`) in both
     the server configuration and the inventory contract; entitlement
     is pinned to `subscription_included` like the codex kind (the
     owner's own paid plan; any other billing class is a new
     decision).
  2. **No model identity is ever invented; the lane routes as what it
     is.** AMENDED 2026-09-29: ZCode exposes no supported listing or
     steering, so the executed physical model stays plan-managed by the
     user's own ZCode configuration and the source's inventory carries
     exactly one effort-less reserved descriptor slug (`plan-managed` —
     the plan lane), with no variant and no reasoning-effort claims.
     The original record left the lane visible-but-never-routable
     pending future track evidence; the owner's remediation round
     directed making the lane actually routable, so THIS record adds
     the owner-reviewed evidence (the `zai/plan` track in
     `model-tracks.json`, flag `plan_managed`, conservative
     minimum-of-scale floor with the plan-family context/output
     continuity) and the smallest generic adoption extension: a
     plan_managed track adopts its effort-less lane from a HEALTHY
     source observation as ONE variant-less resource with ONE
     effort-less catalog entry (variant `plan`, `reasoning_effort`
     null, `supports_reasoning_mode` false). A plain
     `model: "plan-managed"` request then resolves and routes through
     the normal D-055/selector machinery; an effort-bearing request is
     a typed `unsupported_reasoning_effort` rejection, and physical
     slugs (`glm-5.3`) still classify nowhere on `zai`, so nothing is
     ever silently substituted. No hand-made `zcode enabled` switch
     exists (the worker flag enables the SOURCE INSTANCE; eligibility
     is always the bounded probes plus the intact authorized
     workspace). If ZCode ever ships a real listing surface, listed
     models adopt through the normal gates carrying the ZCODE surface
     facts.
  3. **Registration-owned surface facts are honest and dated.**
     `ZCODE_SURFACE_CAPABILITIES` (evidence 2026-09-28, CLI
     v3.14.3 / bundle 0.16.9): streaming `False` (the stream carries
     progress events; the single evidenced answer surface is the
     terminal result line), `tool_calls` `False` (client tools return
     to clients, D-043; ZCode's internal tools are its own under the
     explicit safe mode), `structured_output`/`reasoning_controls`/
     `output_limit_control` `False` (no supported control on the
     evidenced surface), `usage_reporting` UNKNOWN (the result's
     optional usage member has no evidenced internal field names —
     nothing is mapped). AMENDED 2026-09-29: context/output ceilings
     carry the OWNER-REVIEWED registration facts of this remediation —
     `context_limit_tokens` 1_000_000 and `output_limit_tokens`
     128_000, the reviewed plan-family calibration minimum
     (`model-catalog.json` calibrates both GLM Coding Plan models at
     1M/128K) — the same registration-fact class as the codex
     surface's owner-reviewed 272_000, bounded admission ceilings that
     never claim a per-model property; the runtime remains the
     enforcement backstop. The D-043 matrix stays the per-request
     admission authority, contributed as reviewed static cells
     (`zcode_worker_evidence.py`: streaming/tools/structured output/
     effort controls UNSUPPORTED, usage absent — fail closed).
  4. **The invocation contract is one argv vector, one safe mode.**
     AMENDED 2026-09-29: exactly one official `zcode` subprocess per
     dispatched call: `zcode --prompt <text> --cwd <authorized
     workspace> --mode edit --output-format stream-json --no-browser`,
     argv only (prompt and path are data; no shell exists anywhere on
     the path). The original record pinned `--mode build`; the owner's
     remediation round required PROOF that the selected mode can
     actually perform the coding workflow, and the first-party evidence
     (official source `permission/service.ts` at the D-061-pinned
     commit `29628c9`, verified identical in the shipped 0.16.9
     bundle) shows `build` allows only read-only plus low-risk
     session-local tools — every workspace-writing tool returns `ask`
     and is denied headless, so `build` cannot edit the project. The
     least-authority officially supported mode that permits the
     workflow is **`edit`**: its first check explicitly ALLOWS
     workspace-scoped file-edit tools (`permissionName == "edit" &&
     sideEffectScope == "workspace"` → `mode.edit.fileEdit`); every
     other side-effecting or high/critical-risk tool (command
     execution included) still returns `ask` and the vendor's default
     broker DENIES it headless — fail closed, never pre-approved, and
     yolo is never relied on, restored or fallen back to. The CLI
     confines its file tools to the workspace (outside paths rejected,
     symlinks judged by real path). The prompt is bounded (encoded
     64 KiB — safely under the kernel's 128 KiB single-argument
     limit); larger conversations are a typed rejection, never a
     truncation.
     Representable input is exactly one non-empty user message — the
     evidenced surface has no system/developer channel, no history
     injection and no tool-result continuation, so every other
     conversation shape, client tools, structured output, explicit
     output limits, generation parameters and reasoning-effort
     requests are typed rejections BEFORE any execution (the
     refuse-not-drop precedent; D-056 exact-identity is never
     silently substituted).
  5. **Workspace authority is construction-time and
     administrator-owned.** AMENDED 2026-09-29 — the original record's
     per-attempt scratch directory made the integration safe but
     useless (ZCode could not see the project the task is about); the
     owner's round directed real workspace execution. Now the adapter
     is constructed with ONE explicitly authorized project workspace
     (`--zcode-workspace`, required with `--zcode-source`):
     canonicalized with `realpath` at construction (a configured
     symlink resolves to the real directory), verified to be an
     existing real directory (a missing or non-directory path fails
     construction loudly), re-validated fresh before every run, and
     passed as BOTH `--cwd` and the process cwd — ZCode inspects and
     edits THE AUTHORIZED PROJECT. Request content can never supply,
     alter or select a path (no request field reaches the workspace
     decision — there is no route from request input to filesystem
     authority), the ambient cwd is never trusted, and the adapter
     keeps NO execution directory of its own: the state/workspace
     separation is structural (the scratch machinery was removed, not
     fallback-ed). Unlike the Codex adapter there is NO controlled
     config home: ZCode runs with its own supported installation and
     login state (D-061's supported-authentication scope), and the
     adapter never reads or writes ZCode's configuration or security
     files.
  6. **Auth is honest, never inferred.** No supported non-inference
     auth probe exists on the evidenced surface, so a healthy CLI
     reports `unverified` — never `authenticated` without evidence,
     and never "healthy because the binary exists"
     (`unavailable` covers discovery/version/doctor/workspace
     failures). AMENDED 2026-09-29: because `unverified` is the lane's
     honest steady state, the plan-managed adoption gate accepts a
     HEALTHY source observation (`authenticated` or `unverified`;
     scoped to `plan_managed` tracks via
     `AUTH_UNPROBEABLE_KINDS`), and the lane's snapshot reports the
     probe-level health (`ok` with the `telemetry_unknown` diagnostic
     kept — the same probe-health semantics as the loopback adapter)
     so the Daybreak snapshot-drop rule cannot permanently hide a
     healthy lane; an actual sign-in failure surfaces as a typed
     execution failure, and `unavailable` still closes the source.
     Physical-model sources (codex) keep the strict `authenticated`
     gate and their unverified-drop semantics unchanged. Capability
     probes are strictly non-inference (`--version`, `doctor --json`,
     bounded; a nonzero probe exit is a probe failure). The owner's
     official `zcode login zai` stays the only sign-in path; the
     adapter never wraps, automates or fallbacks login, and never
     extracts or logs credential material.
  7. **The terminal contract is result line AND exit 0.** A completed
     classification requires the documented `type:"result"` line
     (response required, bounded; `sessionId` kept as bounded opaque
     provenance) AND a proven exit 0. Result-with-failing-exit and
     failing-exit-without-result are typed failures carrying only
     closed safe notes (stderr is counted, never read — its text can
     carry provider or prompt-derived content); clean-exit-without-
     result and unprovable-exit-after-result are explicit `unknown`
     observations. A process loss after spawn is ambiguous
     (`unknown`), and nothing is ever retried (exactly one
     invocation per dispatched call, the Codex honesty discipline).
  8. **Process lifecycle is the Codex seam, reused.** The spawn spec,
     process protocol, default spawner (argv-only `Popen`, new
     session) and bounded terminate/kill/reap-proof helper are
     imported unchanged from the Codex adapter under neutral names;
     streaming budgets reuse the shared bounded reader
     (per-line 8 MiB + 64 KiB sized by the terminal response bound,
     32 MiB total, 20k events, 1024 unknown-event tolerance, 8 KiB
     stderr cap). Discovery is pin-then-`PATH` only; the supported
     generation floor is the evidenced bundle version (`0.16.9`);
     pre-release suffixes are tolerated. The child environment is
     `PATH`+`HOME` (Windows process basics defensively) — never the
     full inherited environment.
  9. **Server-side registry facts follow the kind.** Derived
     registrations select their surface capabilities by source kind,
     the adapter-instance prefix per kind is an explicit mapping
     (`codex:<sid>` / `zcode:<sid>`), and the track-floor catalog
     entry provider comes from the source configuration instead of a
     hard-coded `openai` (a latent kind-correctness defect that only
     a second provider kind could expose; corrected here).
  10. **Enabling and diagnosing.** `scarcity-router-worker run
      --zcode-source <id> --zcode-workspace <dir>` (repeatable source,
      `--zcode-bin` pin; the authorized workspace is REQUIRED — a
      source without one never constructs) enables the source
      instance; the server learns the kind through the
      existing source configuration (`kind: "zcode_subscription"`);
      source health converges through the existing inventory
      TTL/report path (a newly installed, broken, upgraded or
      logged-out ZCode installation changes the source's honest
      state without router reconfiguration). An older server rejects
      the whole report carrying the new kind's inventory document —
      non-fatally, the same fail-closed atomicity every inventory
      document already has (the closed vocabulary is versioned with
      the protocol); single-owner deployments upgrade
      worker and server together, and the kind arrives through this
      explicit decision as the vocabulary requires.
- **Reason:** Every choice above is forced by an evidenced surface
  fact plus an existing project rule: no listing/steering (D-056
  exact-identity) means no model claims and a lane that routes only
  as its honest descriptor; no non-inference auth probe means
  `unverified` steady state with healthy-lane adoption scoped to the
  plan_managed track; the yolo default means an explicit safe mode in
  every argv — and the remediation round's demand for PROOF moved
  that mode from `build` (safe but unable to edit) to `edit` (the
  least-authority mode the official permission service allows to edit
  workspace files), recorded here with verbatim first-party logic;
  the single-prompt surface means typed rejections for everything
  else; and reuse-first (D-061's implementation constraints) means
  the Codex process seam and the D-053 source machinery are extended,
  not duplicated.
- **Alternatives considered:** (a) an administrator-configured
  physical-model resource (the codex legacy shape) — rejected: with
  no `model/list`-style verification the resource would claim a
  model identity the runtime cannot be held to, exactly what task
  §11 and D-056 forbid; (b) mapping multi-message conversations by
  concatenating them into the prompt — rejected: collapsing role
  boundaries invents semantics (refuse-not-drop); (c) an auth probe
  via a trivial paid prompt — rejected: the capability check must
  not consume quota merely to prove availability; (d) reporting the
  lane as `authenticated` after any successful run — rejected:
  execution results are not inventory observations, and mixing them
  would make the source state depend on usage; (e) implementing a
  `zcode-login` wrapper — rejected: D-061 keeps authentication
  inside the CLI's supported mechanisms, and unlike Codex there is
  no adapter-owned home to log in against.
- **Boundary:** Implementation only — the worker adapter module, the
  kind vocabulary (configuration + inventory), the per-kind registry
  facts/mappings, the owner-reviewed `zai/plan` track artifact (this
  remediation's evidence addition), the static compatibility cells,
  the worker CLI flags, deterministic fake-CLI tests plus the
  composed router-path acceptance, and documentation. AMENDED
  2026-09-29: the lane IS routable through the normal selector (the
  original "not routable until future evidence" boundary is
  superseded by point 2's amendment); no frozen interface changes;
  no physical-model claims; the single-owner scope, retained
  exclusions and all D-061 constraints carry over unchanged.
  Live-execution acceptance remained environment-blocked at the
  owner's shared ZCode provider endpoint (TLS validation failure,
  unchanged since D-061 §4) — the owner-run acceptance procedure
  lives on issue #92.

### D-064 — Provider reasoning output: preserve through one normalized representation or fail closed

- **2026-12-07 amendment:** The response-only history rule in points 4 and 5
  is superseded by D-089 below. The remaining output, privacy and transport
  guarantees remain in force.
- **Status:** Accepted (issue #158; branch `translation/reasoning-output-semantics`; PR #160).
  Numbered D-062 at recording time from the then-current `develop` frontier;
  renumbered to **D-063** after merged PR #159 took D-062 for the
  client-tool continuation, and to **D-064** after merged PR #161 took
  D-063 for the M07 ZCode Stage 2 implementation (both per the recorded
  D-057/D-058 renumber precedent; whole-record textual renumber,
  semantics unchanged; owner-authorized 2026-09-30).
- **Date:** 2026-09-28
- **Confidence:** High. Defect reproduced on canonical `develop` @
  `6fec46ca82901a5fb8761909778c16d8322bbb97` before any change. Provider
  evidence re-retrieved 2026-09-28 from official references: DeepSeek
  create-chat-completion (https://api-docs.deepseek.com/api/create-chat-completion:
  `message.reasoning_content` and `delta.reasoning_content`, "string
  nullable, for thinking mode only"; input `reasoning_content` is a BETA
  Chat-Prefix-Completion feature on the beta base URL only); OpenRouter
  reasoning-tokens (https://openrouter.ai/docs/use-cases/reasoning-tokens:
  plaintext `reasoning` on message and delta with `reasoning_content`
  documented as an identical alias; structured `reasoning_details`
  arrays); Z.ai chat-completion (https://docs.z.ai/api-reference/llm/chat-completion:
  `message.reasoning_content`, "Reasoning content, supported by GLM-4.5
  series"; streaming delta schema not separately documented — coding
  endpoint parity stays PARTIAL as before). OpenAI's chat completions
  reference exposes no reasoning-output field, and Ollama's
  OpenAI-compatibility reference (retrieved 2026-09-28) documents
  reasoning effort controls only.
- **Context:** The translation core (D-055's request-side home,
  `providers/openai_http_core.py`) accepted reasoning controls on
  requests but had NO normalized representation for provider reasoning
  output: `parse_chat_completion_response` read only `content`/`tool_calls`,
  `interpret_stream_frame` read only `delta.content`, and
  `AdapterMessage`/`AdapterStreamChunk` could not carry reasoning at all.
  A backend returning reasoning was answered 200 with the reasoning
  silently discarded — in both transports (server-direct HTTP,
  worker-loopback), which share the one core. A reasoning-only response
  even failed with the wrong error ("neither content nor tool_calls").
  This violates the central translation rule: unsupported or
  unrepresentable semantics are never silently discarded.
- **Decision:**
  1. **Normalized seam:** `AdapterMessage.reasoning: str | None` (bounded
     16 MiB, the content bound) on the assistant result, and a new closed
     stream-chunk kind `reasoning_delta` (bounded 1 MiB like `text_delta`).
     Reasoning is opaque provider output: never parsed, never used for
     routing, never telemetry, never merged into content, never rendered
     as a tool call.
  2. **Translation policy:** new closed per-preset fact
     `reasoning_output_policy` ∈ {`none`, `reasoning_content`, `reasoning`}.
     The preset decides which response shape is evidenced — DeepSeek and
     Z.ai map `reasoning_content`; OpenRouter maps `reasoning` with
     `reasoning_content` accepted as its documented identical alias
     (conflicting values fail closed); OpenAI, Ollama and the generic
     preset evidence none. Known reasoning-output field names
     (`reasoning_content`, `reasoning`, `reasoning_details`) in a response
     position are therefore either the evidenced mapping or explicit
     protocol drift — never tolerated-unknown, never flattened, never
     stringified, never auto-detected from payload shape.
  3. **Public wire contract (additive):** ONE documented client-facing
     representation — `choices[0].message.reasoning_content` (non-streaming)
     and `choices[0].delta.reasoning_content` (streaming) — present only
     when reasoning was preserved (absence stays absence; no fabricated
     nulls or empty strings). The name follows the ecosystem-standard
     DeepSeek-origin convention (native in DeepSeek and Z.ai; documented
     by OpenRouter as an identical alias; LiteLLM's normalized
     representation is exactly `reasoning_content`, with `delta.reasoning`
     canonicalized into it). Existing non-reasoning responses are
     byte-identical.
  4. **Fail-closed behavior:** wrong type → `TranslationError` (never
     stringified); conflicting equivalent fields → typed failure (one is
     never chosen silently); the structured `reasoning_details`
     representation → typed drift under every policy; an unevidenced
     reasoning field (including an explicit null) → typed drift; a
     reasoning-only evidenced response is valid and represented honestly;
     reasoning is preserved independently alongside content and tool
     calls; reasoning in REQUEST history is refused (no preset evidences
     re-injection), and the client-facing ingress keeps its closed
     message key set (an echoed `reasoning_content` is the existing typed
     `unknown_parameter` 400).
  5. **History/round-trip: response-only.** No supported preset accepts
     reasoning re-injection (DeepSeek's input form is a beta base-URL
     feature; OpenRouter's re-injection is its own router facility), so
     the gateway does not emit a field clients are expected to echo.
  6. **Streaming:** reasoning deltas stay a distinct normalized kind in
     provider arrival order (reasoning precedes text within one frame);
     fragmentation correctness is inherited from the authoritative SSE
     parser; no full-stream buffering of reasoning.
  7. **Worker transport:** worker protocol version 4 adds ONE optional
     bounded `reasoning` member on conversation messages, on top of the
     COMPLETE version-3 (D-062 tool-continuation) semantics — the same
     documented "one optional member" precedent. The server accepts
     v1/v2/v3/v4 peers; a `reasoning` member on a session that negotiated
     below 4 is a schema violation the receiver rejects typed, and an
     evidenced-reasoning response under a negotiated schema that cannot
     represent it fails closed worker-side — negotiation can never
     silently drop reasoning.
- **Reuse (focused, #150 not repeated):** LiteLLM v1.102.1 @ `1ceeefbf`
  (MIT), `litellm/types/utils.py` — ADOPTED the normalized semantics
  (one `reasoning_content` field on message and delta; provider-variant
  `reasoning` canonicalized into it), NOT the code (pydantic framework
  idioms do not fit the stdlib translation core). CLIProxyAPI @
  `4a2c8186` (MIT) — corroborates keeping provider-specific reasoning
  knowledge at the translation edge; no reuse. Both remain REJECTed as
  machinery (silent-drop design center, #150); our policy discipline is
  strictly stronger than either.
- **Privacy:** reasoning content flows ONLY through the bounded execution
  response path. It never enters logs, audit notes or the SQLite audit
  store (the audit record structurally cannot carry content), error
  messages (drift errors name parameter structure, never values),
  diagnostic notes, routing state, metrics or persisted configuration.
- **Rejected alternatives:** (a) forwarding unknown upstream keys
  verbatim — the silent-loss-by-design opposite of the fail-closed rule
  and a nondeterministic public contract; (b) merging reasoning into
  `content` — destroys the semantic distinction every reasoning-aware
  client depends on; (c) per-provider response rendering at the gateway
  (`reasoning` for OpenRouter-shaped backends) — leaks provider identity
  into the public contract and makes the gateway's response shape depend
  on the selected backend; (d) silently tolerating known reasoning fields
  on non-evidencing presets — that IS the defect; (e) representing
  structured `reasoning_details` objects — no evidenced consumer, a
  speculative content-block abstraction, explicitly out of scope; (f)
  auto-detecting reasoning fields by payload shape — violates the
  no-auto-detection discipline that D-055 set for request controls.
- **Boundary:** `providers/openai_http_core.py`,
  `providers/openai_http_presets.py`, `providers/openai_http_adapter.py`,
  `gateway_adapters.py`, `gateway_openai.py`, `gateway_server.py`,
  `worker_local_translation.py`, `worker_local_adapters.py`,
  `worker_protocol.py` (protocol version 4 on top of the D-062 v3), tests,
  `docs/execution-surface.md`, `docs/worker-protocol.md`, this record.
  No selector, ranking, capability-rating, catalog or routing-core
  change; no new admission dimension (reasoning output is response-side,
  not a compatibility-matrix gate); the Codex (M06) adapter's
  `item/reasoning/*` summary handling is adjacent observed behavior on a
  different protocol/evidence path and is deliberately unchanged.
### D-065 — First-class worker service lifecycle: the generated systemd user unit as the supported Linux/WSL deployment

- **Status:** Accepted 2026-10-01 (issue #138, child F of the #132
  program; branch `task/138-worker-service-lifecycle`); amended
  2026-10-02 (PR #167 review): the service-mode filesystem contract is
  narrowed to the invoking user's home subtree and the mountinfo
  read-only-trust relaxation is removed (points 1, 3, 4 and 6)
- **Date:** 2026-10-01
- **Base:** `develop` @ `db4e1bd`
- **Confidence:** High for the lifecycle shape (every mechanism is
  pre-existing: the `run` entry point, the `WorkerLocalStore` identity,
  systemd's own unit semantics; the decision fixes how they compose and
  what the tooling refuses to do).
- **Context:** Until #138 the supported Linux background path was a
  static example unit (`examples/scarcity-router-worker.service`) that
  an administrator copied to `~/.config/systemd/user/` and hand-edited
  (M10/#95). That path could not preserve the D-053 source selection,
  had no idempotency, no overwrite protection, no foreground/service
  exclusion, and the Sources UI recommended the foreground `run`
  command for deployment. Child F froze the scope: `service
  install/status/restart/uninstall`, user unit only, no secrets in
  units, no ad-hoc `SSL_CERT_FILE` hacks, lifetime single-instance lock
  per worker state directory.
- **Decision:**
  1. **One generated user unit, one fixed name.**
     `scarcity-router-worker service install` renders
     `scarcity-router-worker.service` into the invoking user's
     `$XDG_CONFIG_HOME/systemd/user/` (default `~/.config/systemd/user/`),
     which must lie beneath the invoking user's canonical home directory:
     an `XDG_CONFIG_HOME` outside home is refused for `service install`
     (2026-10-02 narrowing; the normal default location qualifies).
     The unit name is fixed: the supported shape is one worker service
     per user account; a second worker on one host is a second user
     account with its own state directory. No root, no system units, no
     own daemonizing logic (systemd owns the lifecycle; `Type=simple`).
  2. **The unit is derived, never configured.** `ExecStart` names the
     ACTUAL installed executable (the console script or packaged binary
     the command ran through, resolved to an absolute path — a user
     manager's PATH is minimal) and the ACTUAL worker state directory
     (`--state-dir` always pinned), plus the same adapter-selection
     flags `run` accepts (`--codex-source` instances, loopback Ollama,
     ZCode sources, the legacy single-Codex triple). Every
     filesystem-valued argument that enters the unit — `--state-dir`,
     the worker executable, `--codex-bin`, `--zcode-bin`,
      `--zcode-workspace`, and the ZCode state home — is resolved EXACTLY
      ONCE at install time to
     the canonical absolute path that was validated (`realpath`
     canonicalization; relative input resolves against the INSTALLER's
     working directory, and a pinned bare command name is refused rather
     than PATH-resolved), so a user manager can never re-resolve a
     relative or non-canonical value against its own different
      working-directory context after reboot. Rendering is serialization,
      not filesystem validation: it emits those exact canonical strings
      without resolving them again, even if a pathname changes afterward.
      Every rendered
     value follows systemd's own substitution semantics: a literal `%`
     is doubled to `%%` wherever specifier expansion applies (`ExecStart`
     AND `ReadWritePaths`; quoting never suppresses that expansion), and
     `ExecStart` carries the documented `:` executable prefix so
     `$`-variable substitution is suppressed for the whole command line
     — a literal `$` in a path stays literal (`ExecStart` is not a shell
     line, and `ReadWritePaths` does no variable substitution). The
     frozen issue scope's `--server` is deliberately ABSENT from
     `service install`: the service uses the stored server origin of the
     already-paired identity, so service tooling can never introduce a
     new worker origin (and therefore cannot weaken the D-044
     verified-TLS `srws://` rule that D-056 explicitly preserved for
     workers).
  3. **Idempotency and ownership by content marker.** The rendered unit
     is deterministic (no timestamps): identical inputs render
     identical bytes, so idempotency is content equality. Every unit
     this tooling writes starts with a generation marker; a DIFFERENT
     marked unit is replaced (the documented configuration-update path,
     applied by `service restart` — install never restarts on its own).
     An existing unit WITHOUT the marker is never overwritten or
     removed: install/uninstall refuse with the inspection/removal
     recipe. This retires the copied-example workflow; the example unit
     is deleted and the refusal message names the migration. The write
     itself is a SECURE ATOMIC replacement (Daybreak review): the unit
      directory's complete chain is opened component-by-component with
      `O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC`, relative to retained parent
      descriptors, and `fstat`-checked before traversal or provisioning.
      Because the unit directory lies beneath the invoking user's
      canonical home (point 1), the walk ANCHORS AT the home directory:
      the home anchor must be a real directory owned by the effective
      user and closed to group/other writes, and only the components
      BELOW it are checked — the admin-managed namespace above home
      (`/`, `/home`) is never opened or inspected, and mount ownership
      is never security evidence. Below the anchor the conservative
      component checks apply: non-sticky
      group/other-writable parents are refused. A sticky parent is accepted
      only with a root/current-user-owned next component: neither the
      parent nor that component belongs to another user, so sticky unlink/
      rename restrictions protect it. The final directory must belong to
      the invoking user and be closed to group/other writes. Missing
      components are created 0o700 relative to trusted parent descriptors;
      existing modes are never silently repaired. Unit-directory spellings
      containing symlinks are refused with a private canonical
      `XDG_CONFIG_HOME` remedy: systemd's implicit search path must not
      traverse a different, replaceable chain from the canonical writer.
      The final verified directory descriptor is retained from marker
      inspection through exclusive temp creation, publication and fsync;
     the content goes through a RANDOMIZED EXCLUSIVELY CREATED temporary
     file inside that same directory (never a predictable
     `.tmp-<pid>` path, never a symlink target), the descriptor is
     `fstat`-verified regular, the 0o644 mode is set on the open fd, the
     bytes are written and fsync'd through the fd, and the replacement
      is one same-directory `rename` (source/destination use the SAME
      retained dir fd) followed by a
     directory fsync where supported — a planted predictable temp path
      can neither redirect the write nor clobber an unrelated file. The
      visible directory identity is compared with the retained fd before
      systemctl is invoked; the trusted chain excludes cross-user swaps
      after that comparison too.
  4. **Hardening matching the worker's actual needs.** `Restart=
     on-failure` + `RestartSec=5s` (the runtime's bounded reconnect
     backoff already covers connection loss; the unit restart covers
     process death), `TimeoutStopSec=30s`, `NoNewPrivileges`,
     `PrivateTmp`, `ProtectSystem=strict`, `ProtectHome=read-only`,
     `RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6`, and
     `ReadWritePaths` limited to the state directory, a configured ZCode
     authorized workspace, and — for a ZCode source — the ZCode CLI's
     own resolved state home (`$HOME/.zcode`, canonicalized with
     `realpath`; the ZCode adapter's own `HOME` contract). Service mode
     is sandboxed with `ProtectHome=read-only`, and normal ZCode CLI
     execution writes session/runtime/log/rollout and database state
     under that supported state home, so the unit must except exactly
     that one directory or ZCode execution breaks under the service —
     and the write grant stays worker state + that one directory + the
     authorized workspace, never a writable `$HOME` (a ZCode source
     executes its edits OUTSIDE the state directory; without the
     workspace exception `ProtectHome=read-only` would break every
     workspace edit). The state home must already exist: install
     refuses with the `zcode login zai` remediation instead of
     rendering an impossible path, and the tooling never creates, reads
     or writes ZCode's own state (D-061 constraint 3). Every
     `ReadWritePaths` grant is additionally ROLE-VALIDATED before
     anything is written (Daybreak review; a small fixed policy, not a
     sandbox subsystem): no grant may resolve to the filesystem root or
     the invoking user's home directory itself; the ZCode state home
     must stay the dedicated ZCode state subtree (`~/.zcode -> $HOME`
     or `~/.zcode -> /` fails installation, as does any ancestor of
     `$HOME` broader than that subtree); the worker state directory
     must be a dedicated private tree STRICTLY BENEATH the invoking
      user's canonical home directory — the narrowed service-mode
      contract (2026-10-02): the filesystem root, the home directory
      itself and every location outside home — including a custom state
      directory, or a symlink, that resolves outside home — are refused
      at install with an actionable error naming the offending canonical
      path, BEFORE anything is validated, written or enabled; the
      tooling never relocates them. The normal
      `$HOME/.local/share/scarcity-router/worker` location is the
      primary supported path, and an explicit custom state directory
      beneath home remains supported when it satisfies the
      private-tree requirements (existing, owner-owned, not
      group/world-writable). The boundary is established BEFORE opening
      `WorkerLocalStore` or touching SQLite, through the HOME-ANCHORED
      descriptor walk shared with the unit directory (point 3): open
      the canonical home directory, require the opened home to be a
      real directory owned by the effective user and closed to
      group/other writes, retain that home descriptor, and traverse
      each descendant component relative to the retained fd with
      `O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC`, preserving the existing
      ownership/private-mode checks below home and retaining the
      verified final directory fd. This home-anchored traversal IS the
      systemd-compatible security boundary: under
      `ProtectSystem=strict` + `ProtectHome=read-only` the synthetic
      read-only sandbox ancestors (`/`, `/home`, displaying the
      overflow uid 65534 in systemd's user mapping) are simply outside
      the trust computation — the walk never consults them, and mount
      ownership/mountinfo is not security evidence anywhere. The
      earlier namespace-aware relaxation (accepting an untrusted
      read-only-mount ancestor selected from `/proc/self/mountinfo`)
      is REMOVED, not corrected: selecting the effective mount from
      mountinfo requires mount-ID/parent-ID reasoning the review found
      unsound as a trust input, so the owner decision removed the
      dependency from the trust model instead of extending it. The
      product-owned default tree is provisioned through trusted
      directory descriptors when missing; a missing custom state
      directory is refused, and a shared custom directory is never
      silently repaired. SQLite's filename open is safe against
      cross-principal substitution because both its directory chain and
      leaf are unavailable for other-user replacement; a planted
      non-regular database entry is refused before store access. A
      dedicated private state directory OUTSIDE home remains a
      FOREGROUND `run` capability with the conservative root-to-leaf
      ownership/permission validation and NO read-only-mount
      relaxation: an untrusted displayed owner stays untrusted there.
      A workspace may still live outside `$HOME` (the workspace is not
      the worker's identity/security boundary) but
     never contains — or equals — the worker state directory or the
     ZCode state home, and a state home that is a broad parent of the
     workspace is refused, so no broader grant can subsume a narrower
     boundary. Every refusal names the offending canonical path and the
     reason and happens before `daemon-reload`/`enable --now`.
  5. **Linger is deliberate and visible, never fatal.** Install queries
     `loginctl show-user --property=Linger`, attempts
     `enable-linger` for the invoking user, and reports the outcome in
     every case; a failure (polkit, no loginctl) is a remediation-
     bearing warning naming the exact `sudo loginctl enable-linger`
     command — the install itself still succeeds. Uninstall never
     touches linger (other units may depend on it).
  6. **Lifetime single-instance lock per state directory.** One worker
     runtime per state directory, enforced by an OS advisory lock
     (`<state_dir>/worker.lock`; `flock` on POSIX, `msvcrt.locking` on
     Windows) acquired by the `run` command before the runtime is
     built: a foreground worker and the service worker are mutually
     exclusive, and the second contender fails closed (exit 2) with a
     message naming the holder and the stop command. The OS releases
     the lock on every exit path — clean stop, exception, SIGKILL — so
     a stale lock can never block a later start. `pair`, `codex-login`
     and the `service` subcommands never take the lock (they do not run
     the loop). The lock file itself is opened WITHOUT FOLLOWING LINKS
     (Daybreak review): on POSIX the open is `openat`-relative to the
     verified private state directory with `O_NOFOLLOW` and the
     descriptor is `fstat`-verified regular with the 0o600 mode
     enforced on the open fd — a planted `worker.lock` symlink (or
     FIFO/device) produces a typed refusal and its target is never
      touched. The POSIX directory fd is returned by the trusted-chain
      traversal and retained for the entire lock lifetime: it is never
      closed and reopened by pathname between verification and child open.
      On Windows, `NtCreateFile` opens each single component relative to
      the preceding directory handle (`RootDirectory`), with
      `FILE_OPEN_REPARSE_POINT`; handle information/type rejects reparses
      and non-filesystem objects before child lookup. Missing directories
      are provisioned handle-relative. The entire handle chain is retained
      without write-data/delete sharing, so directory/ancestor swaps cannot
      redirect lock lookup. Attribute-only in-place reparse conversion is
      not prevented by sharing: the next no-follow handle-relative open
      fails closed before lock creation or truncation (tested on native
      Windows). Lock-file read/write sharing preserves ordinary contention.
      No check-then-`CreateFileW(path)` sequence and no `realpath` that
      resolves away junctions exist. The state directory must pass
     the private-tree verification (home-anchored, per point 4)
     before the lock is taken, the holder
     pid is written only AFTER the advisory lock is acquired (byte 0 is
     the reserved lock byte; the pid line follows it, so a Windows
     contender can read it despite the held byte-range lock) and is
     read back through the already-open descriptor — no second pathname
     resolution, and no unlink/recreate race on release.
  7. **Clean SIGTERM.** The `run` command wires SIGTERM/SIGINT to the
     runtime's existing deterministic stop path (stop event set, active
     transport closed, in-flight attempts cancelled and reported
     interrupted per D-043) instead of the default kill disposition;
     exit 0 on a requested stop. systemd stop/journal logs need no new
     machinery: the worker logs redacted diagnostics to
     stdout/stderr already, which the user manager owns.
  8. **Exit codes stay the worker CLI's.** 0 success (idempotent
     repeats included), 2 refused configuration/failed operation;
     `service status`/`restart` pass `systemctl`'s own exit code
     through (e.g. 3 = inactive) rather than re-interpreting it. The
     `service` subcommand never opens the worker store as a side
     effect of `status`/`restart`.
- **Security posture:** no secret enters the unit file, the CLI output
  or an error message (negative-scanned by tests): pairing identity and
  provider-controlled homes stay in the 0700 state directory the unit
  only points at; no credential-bearing command line (the only
  subprocess arguments are unit names and systemctl verbs); no CA/TLS
  configuration here at all — child G (#139) persists custom CA trust
  through the supported worker configuration, and this decision freezes
  that unit files never carry `SSL_CERT_FILE` shell hacks.
- **Sources UI:** the admin Sources page now prints the service install
  command as the NORMAL deployment step and frames the foreground `run`
  command as debugging (the frozen scope's "Sources UI promotes service
  installation").
- **Rejected alternatives:** (a) keeping the copy-and-edit example
  unit — cannot preserve source selection, no overwrite protection,
  exactly the manual lifecycle the issue retires; (b) a root system
  unit or a root-managed installer — a per-user worker needs no
  privileges and a root service would widen the credential boundary
  across accounts (D-044); (c) baking secrets or `EnvironmentFile=`
  into the unit — unnecessary (the identity store already persists the
  credential with 0600 semantics) and a new credential surface;
  (d) auto-restart inside install — makes configuration updates
  unpredictable when the frozen scope defines `service restart`;
  (e) deriving the unit name from the state directory — a second
  per-account worker is already excluded by the fixed name and the
  state-dir lock; dynamic names would invite unbounded parallel workers
  against one provider account; (f) relying on PID files or our own
  daemonizer — systemd owns the lifecycle; the lock is advisory state
  only.
- **Boundary:** `scarcity_router/worker_service.py` (new),
  `worker_client.py` (`service` subcommand, run lock, signal wiring),
  `worker_local_store.py` (`WorkerStateDirLock`), `control_api.py` /
  `server_ui.py` (Sources UI promotion), tests, `README.md`,
  `docs/m10-acceptance.md` (supersede note), this record. No selector,
  routing, capacity, provider, catalog, protocol-version or server
  composition change; `run`/`pair` semantics are unchanged except the
  lock and signal wiring; the Windows tray path is untouched (no
  Windows service mechanics).

### D-066 — `make codex-login`: the installed worker unit is the Codex login's source of truth

- **Status:** Accepted 2026-10-04 (issue #168; branch
  `task/168-codex-login-make-target`); amended 2026-10-04 (owner field
  test on Precision): the read-back is TIERED — the strict generated-unit
  parse applies to marker-carrying units, and a hand-written unit (the
  retired pre-tooling deployment actually in service on Precision) is
  read by a targeted, still-fail-closed flag scan with exact
  `%h`/`%%` user-specifier resolution; the marker keeps gating every
  WRITE (point 1 rewritten)
- **Base:** `develop` @ `5792d2d`
- **Confidence:** High for the contracts (marker gating, fail-closed
  parsing, flag precedence, no-restart pickup); parse mechanics are
  pinned by round-trip tests against the renderer and the existing
  systemd word oracle.
- **Context:** Refreshing a Codex execution source's credentials required
  the operator to retype the host-specific source id
  (`scarcity-router-worker codex-login --source <id>`), although the id
  was already recorded once — at `service install --codex-source` time —
  in the generated systemd user unit's `ExecStart` (D-065). ROG and
  Precision use different source ids, and the requested UX is one
  identical command on both hosts (`make codex-login`) with no second
  credential store, no `~/.codex` fallback, no Codex installation and no
  new authorization mechanism. Field evidence (2026-10-04, owner test):
  Precision's worker runs under a HAND-WRITTEN unit at the standard user
  unit path — the retired copied-example shape (`%h`-anchored paths),
  the exact deployment D-065 retired — so a marker-only read-back
  refused the host's only persisted configuration, and the first
  `make codex-login` there failed with "missing managed marker".
- **Decision:**
  1. **Discovery reads the installed unit, tiered by fidelity.**
     `read_installed_service_configuration` reads back the INSTALLED
     unit's `ExecStart` into the executable, state directory and
     selection flags. A unit this tooling generated (marker first line)
     is parsed by `parse_exec_start`, the exact inverse of
     `render_unit`'s rendering (`:` no-substitution prefix, systemd word
     quoting, `%%` unescaping, full generated-shape validation; unknown
     flags, wrong shapes and dangling values fail closed). A HAND-WRITTEN
     unit is read by a targeted flag scan
     (`_selection_from_foreign_exec_start`) that extracts exactly the
     three flags the login needs (`--codex-source`, `--state-dir`,
     `--codex-bin`), tolerates wrapper variation (`env`, prefixes) in
     everything else, resolves the documented user specifiers exactly
     (`%%` literal, `%h` = the invoking user's passwd home — the same
     source systemd uses; the retired example unit anchored every path
     at `%h`), and REFUSES everything it cannot model exactly: `$`
     variables and shell-like syntax, unsupported specifiers (`%S`,
     `%E`, `%t`, ...), continuation lines, a relative `--state-dir`
     (systemd would resolve it against its own working directory), and a
     line that does not invoke the worker's `run` command — each refusal
     carries the migration recipe. `run` without `--state-dir` uses the
     platform default state directory (derivable, never a guess). The
     marker keeps gating every WRITE: install/uninstall still never
     replace or remove a unit they did not generate. A missing unit
     fails with the install recipe, and nothing is read outside the unit
     (no `/proc` scraping, no `~/.codex`). A successful login against a
     hand-written unit prints a one-line note naming the unit and the
     `service install` regeneration path.
  2. **`codex-login` without `--source` discovers.** Exactly one
     configured `--codex-source` is required: zero or several refuse
     with an actionable message (the configured ids listed, `--source`
     named as the explicit choice). The discovered state directory (and
     the pinned `--codex-bin`, when the unit carries one) is passed
     through, so the login addresses the source's own controlled home
     (`<state_dir>/codex-sources/<source_id>/`) — exactly the home the
     running worker probes. Explicit `--source`/`--state-dir`/
     `--codex-bin` flags keep their exact prior semantics; discovery
     only fills what was omitted.
  3. **The Make target is the UX, not a new mechanism.**
     `make codex-login` runs `uv run scarcity-router-worker
     codex-login` — the same CLI path and the same official
     `codex login --device-auth` flow against the source-controlled
     `CODEX_HOME` (D-053), byte-identical on every host. Listed in the
     normal `make help`. No `.dev`/`.prd` variants, no host-specific
     arguments, no second credential store, no Codex installation.
  4. **No worker restart is required.** The Codex adapter re-probes
     account auth from the controlled home on every eligibility check,
     so a completed device-auth login is picked up by the running
     worker on its next check without a restart.
- **Rejected alternatives:** (a) hard-coding
  `precision-codex-live` — bakes one transient deployment into the repo
  and breaks the second host; (b) host-specific Make targets
  (`.dev`/`.prd`) — the exact UX the issue forbids; (c) shell-parsing
  the unit inside Make or scraping running processes — a second, weaker
  parser outside the tooling that renders the file; (d) persisting the
  selection into the worker settings document — that document is the
  GUI settings surface and knows only loopback Ollama today; the unit is
  where the selection is persisted, so reading it back introduces no
  second configuration store; (e) a `~/.codex` fallback — forbidden; the
  controlled per-source home is the only credential location this
  program touches (D-018/D-044/D-053); (f) keeping the marker as a hard
  gate on READING (the original amendment-free shape) — it refused the
  host's only persisted configuration on the very deployment (Precision)
  the target must serve; the tiered scan keeps every fidelity guarantee
  that matters (exact specifier resolution, refusal of unresolvable
  constructs) while working on the retired deployment shape;
  (g) requiring the operator to migrate the hand-written unit to
  `service install` BEFORE the login works — correct long-term (the
  note after every hand-written-unit login says so) but it blocks the
  one-command UX the issue defines on a live host.
- **Boundary:** `scarcity_router/worker_service.py`
  (`parse_exec_start`, `_split_exec_start_words`,
  `_expand_user_specifiers`, `_selection_from_foreign_exec_start`,
  `read_installed_service_configuration`,
  `InstalledServiceConfiguration`, `ServiceUnitReadError`),
  `worker_client.py` (`codex-login` discovery branch; `--source` now
  optional), `Makefile` (`codex-login` target), `README.md`, tests,
  this record. No protocol, catalog, selector, server, capacity or
   serialized contract change; `codex-login --source` behavior is
   unchanged.

### D-067 - Recommendation telemetry follows the installed Codex source

- **Status:** Accepted 2026-10-04 for the owner-authorized fix, issue #171.
- **Context:** D-066 makes `make codex-login` discover the installed worker's
  source, but recommendation collection previously inherited ambient
  `CODEX_HOME`. This contradicts the one-login operator path: a successful
  worker-source login could leave plain `status` reading an unrelated session.
  This supersedes only that default session selection, not D-018 recovery,
  D-044 isolation or D-066 login discovery.
- **Decision:** The shared default OpenAI collector reads the same installed
  unit configuration as login. One Codex source selects that source's
  existing controlled home, even when ambient `CODEX_HOME` points elsewhere.
  No service or no configured source preserves the ordinary local path.
  `SCARCITY_ROUTER_CODEX_SOURCE` selects one configured source explicitly;
  `@local` deliberately opts out of worker discovery (the sentinel cannot
  collide with a valid source id). Multiple sources without an explicit
  choice, unknown ids, unreadable/malformed units and unsafe/missing homes
  produce safe actionable configuration errors, never another account's
  quota. `SCARCITY_ROUTER_CODEX_BIN` keeps precedence over the service's
  binary pin; unpinned worker-source collection shares login's existing
  PATH-first/extension discovery, while ordinary local collection keeps its
  previous extension discovery.
- **Security/compatibility:** Session selection validates the existing home
  read-only, does not provision or repair it and passes `CODEX_HOME` only
  through the child's explicit environment. Credentials stay provider-managed;
  no new credential authority, store, endpoint, inference or global
  environment/configuration write is introduced. CLI/REST/MCP use the same
  collector; normalized capacity and eligibility contracts are unchanged.
  Worker login, SSH/headless behavior and execution isolation are preserved.
- **Implementation boundary:** Existing Codex home lifecycle code is moved to
  `codex_home.py`, and binary discovery is moved to the existing acquisition
  module, preserving the worker's imports and behavior. The existing ZCode
  state-path helper moves to `worker_local_store.py` without behavior changes
  so the installed-unit reader has no execution-adapter dependency. These
  dependency-only moves avoid import cycles, not a new configuration framework.
- **Evidence/confidence:** High. The owner-reported failure was reproduced on
  2026-10-04; changing only the child's home restored normalized OpenAI windows.
  Deterministic tests cover source precedence, real generated/handwritten
  unit parsing, isolation validation, ambiguity, local compatibility and
  child-only environment. Transient deployment paths and quota values belong
  in issue evidence, not universal product policy.
- **Rejected alternatives:** Global `export CODEX_HOME` changes unrelated
  Codex usage and imposes recurring host-specific work; copying credentials
  breaks provider-managed isolation; silent first-source selection or merging
  account windows invents identity/pool semantics. Failing back from a
  malformed configured source to the user's home hides configuration errors.

### D-068 - Creatidy shared-system ownership and evidence-backed alignment

- **Status:** Accepted owner direction; documentation/planning only (#173).
- **Date:** 2026-10-04.
- **Source:** Creatidy shared architecture v1.0, 2026-10-04; supplied file/hash,
  available brief, evidence baseline and status interpretation are recorded in
  [`architecture.md`](architecture.md#creatidy-system-alignment). Full source
  bytes were not found locally; no independent hash verification is claimed.
- **Terminology clarification:** The owner's later 2026-10-04 instruction
  supersedes the earlier brief's naming explanation. Use the actual distinct
  Creatidy Kernel / `creatidy-kernel` and Scarcity Router / `scarcity-router`
  names directly; remove erroneous explanatory naming text, without a
  compatibility/deprecated alias, rename or additional component. Preserve
  immutable history, not invalid current terminology.
- **Decision:** Kernel owns intent/TaskSpec/WorkUnit/Attempt, authority,
  workspace/harness lifecycle, durable state and accepted-result evidence;
  Router owns sources/accounts/pools, private telemetry, channel compatibility,
  cost/selection policy, admission/gateway/provider calls; MI owns versioned
  public evidence; Console consumes authorized product-owned state/commands.
  Reuse existing harnesses and local routing/admission/pin/UI mechanisms.
  Public products cannot require private onprem. Product boundaries do not
  mandate four services, a common database/broker or infrastructure platform.
- **Selection invariants:** Eligible inventory is narrowed by authorization,
  task quality, channel/harness compatibility, data/cost policy and sufficiently
  fresh state. Savings never weaken quality minima. No solution is explained,
  pins are optional and admission rechecks them without hidden substitution
  within a pinned Attempt. Existing unpinned clients are not automatically
  migrated into that contract. Opaque variant, effort, access mode, physical
  model vs plan lane and requested/resolved/observed facts remain separate.
- **Economics and knowledge:** Optimize accepted-result path, not token rate.
  Router supplies/enforces only supported source/call facts/limits; Kernel
  aggregates the path. no PAYG is access authorization; unknown is not zero,
  tokens are not quota, local reservations are not provider reservations and
  uncontrollable output is not a cost guarantee. MI snapshot consumption is
  agreed; publication/admission/migration details remain To prove (#176/#185).
  Preserve the working bootstrap; no second public-facts database. Local
  outcome analysis (#177) is explicit, not automatic upload/learning.
- **Observability:** Router status improvement does not wait for Console;
  state/events need freshness/correlation/dedup/reconnect/gap semantics. Reuse
  admin UI; no consumer DB reads or command authorization bypass (#182/#183).
- **Supersession:** D-056's Router-owned agent/orchestration suggestion is
  replaced by Kernel ownership. D-022's conceptual compound recommendations
  do not authorize a Router task/review executor. D-047's no-adapter statement
  is already superseded by D-061/D-063, not revived here. D-063's integrated
  workspace behavior remains the documented conflict below, not silently
  removed or asserted compliant.
- **Proposed clarifications:** Existing composed surfaces and version families
  should be reused for new consumers to avoid duplicate services/rankers; the
  concrete exposure, MI admission, event transport and native-agent migration
  options are recommendations requiring evidence and owner-reviewed decisions
  in #174/#176/#180/#183/#185. No new API/flag/payload/protocol version or
  numerical cost/quality/time budget is accepted by this record.
- **Boundary and evidence:** No product code/schema/catalog rating/credential/
  service/permission change, inference or live task. The full known backlog is
  registered in Forgejo and mapped in
  [`roadmap.md`](roadmap.md#creatidy-requirement-coverage); implemented code,
  proposed PR, deployment and live acceptance stay distinct. Documentation
  approval is not product completeness or READY_FOR_LIVE_TASK.

### D-069 - Repository-local Model Intelligence development workflow

- **Status:** Accepted owner-directed workflow migration, 2026-10-05 (#188).
- **Authority/reference:** Adrian explicitly requested replacement with the
  current local `/home/adrian/workspace/model-intelligence` commands, supporting
  rules, independent reviewer and workflow-contract tests, not an older revision
  or a new orchestration design. No local `.kilo/command/*` commands existed at
  migration start. This decision authorizes the contract, not its own merge.
- **Conflict resolved:** D-015/D-029, AGENTS and the operating policy previously
  limited delivery to one initial review/one remediation/narrow verification and
  a human-only merge gate. For repository command delivery only, the owner mandate
  supersedes those defaults: at most 10 persistent whole-PR review invocations,
  exact HEAD/base approval, and explicit `/loop`-only canonical Forgejo PR merge
  into develop followed by verified integrated acceptance/issue closure/SELECT.
  Standalone implement remains owner-selected; review is read-only; finish never
  merges. The migration itself uses pre-migration review limits and remains open
  for human integration; it cannot bootstrap merge authority from its new files.
- **Final one-time #212 supersession:** Adrian's latest direct owner amendment recorded
  in D-077 raises the effective maximum to 20 for issue #212/PR #213 only: #1-15 retain
  actual outcomes; #16 is next ordinary, #17-19 ordinary only after diagnosed findings/
  recovery and completed remediation. After valid approval the next slot is manual
  security; #20 is manual security only, never ordinary. No #21. This direct
  supersession is not derived from D-069A and does not change the default ten elsewhere.
- **Preserved model:** The primary invocation context is the sole orchestrator,
  using one normal delivery checkout/one mutator, no stash/reset of owner work.
  D-078 clarifies that a fresh conversationally independent reviewer may use that
  same checkout; separate filesystem/worktree isolation is not required. The excluded
  `.task_progress.md` ledger persists
  pre-dispatch ordinals across phase/finish/task/model/session changes; no review
  above ten by default except the exact #212 supersession recorded below. Fresh
  conversationally independent read-only reviewers inspect the complete frozen PR;
  reviewer permissions preserve read-only scope, not OS isolation. Selection
  pages all current open canonical issues, filters only exact case-insensitive
  invalid/wontfix/duplicate, verifies explicit gates and orders by explicit
  priority/required ordering/created_at/issue number. Issues, not PRs, select work.
  Pre-merge excluded issues return nonterminally to SELECT without merge/closure.
  Genuine owner decisions stop the entire loop; routine reversible choices are
  autonomous. Merge, ancestry, acceptance and closure are verified before continuing.
- **Boundaries/adaptation:** Only canonical BioMedical-IT/scarcity-router may be
  mutated; no direct develop push, main, release, deploy or speculative issue
  creation. Do not use Scarcity Router for model selection, execution,
  orchestration, telemetry or operation of this loop. No external controller,
  scheduler/service/daemon or Router dependency. Adapt only repository identity,
  product/architecture context and existing validation (`uv sync --only-dev`,
  `make check`, `uv run basedpyright`, `git diff --check`); reviewer permissions
  preserve read-only scope and use available repository checks, not MI-only Ruff.
- **Unchanged:** Runtime product architecture/ownership/security, generic
  non-delivery governance, catalog/model policy/profiles/ratings, frozen public
  contracts and licensing. The scoped command override takes precedence over
  generic descriptive model-policy defaults, without mutating that artifact.
  The restricted independent security-critical gate remains additional, not
  replaceable by ordinary review. Offline text contract tests are consistency
  evidence, not proof of live loop execution or dynamic native-agent discovery.
- **Review-governance amendment (2026-12-02, issue #278):** The owner-directed
  consequence-based verdict, separate nonblocking-suggestion, finite-session-budget
  and no-progress rules apply to native whole-PR reviews in this repository. A review
  session is limited to 60 minutes or 60 read-only source/Git/Forgejo calls, whichever
  comes first; this does not change review ordinals, security gates or `/loop`-only
  merge authority. The orchestrator uses one deadline wakeup, stops a still-busy
  session and records `NO_RESULT` rather than chaining short polls, retrying an
  unchanged review or inferring approval. The #25 session for #277/PR #277 was stopped
  with no JSON result; that ordinal and all earlier outcomes remain consumed under
  the exact #25 authorization, not extended by this amendment. See issue #278 and
  its linked review-runaway record for implementation scope. A blocker names the
  binding requirement/behavior, trigger, evidence, practical consequence and minimal
  fix; severity alone is not dispositive for P2. `findings` contains blockers only;
  suggestions are separate and do not require remediation or another review. The
  author verifies and groups findings before the smallest fix; unchanged-source repeat
  reviews are not used to seek a preferred verdict.

### D-069A - Canonical owner-authorized finite review exceptions

- **Status:** Owner-authorized bootstrap under issue #212. This policy text is
  proposed on the bootstrap branch and has no operational effect until the change
  is integrated into `develop`. This mechanism itself does not authorize an
  exception for #212; the separate direct owner supersession is recorded in D-077.
- **Authority:** Adrian's direct bootstrap instruction is retained in
  `.review-evidence-212/owner-authorization-2026-10-15.txt`, SHA-256
  `c8a2fa23c72c122bc4ef52b7c73ff76662142af045fbad796280c5c25ab64476`, and
  transcribed in Kilo-authored issue #212 comment #17305. The comment is not
  owner-authored; this source authorizes only the bootstrap scope. The separate
  direct owner source for #210/PR #211 is retained in
  `.review-evidence-210/owner-directory-grant-decision-2026-10-15.txt`, SHA-256
  `013e313e1a009ef4b51168df4a49f2f4582e8880d98728df64ee87bcab2ae7b3`. Issue #210
  comment #17258 is a Kilo-authored transcription receipt, not an owner decision;
  it preserves the source and its digest. The intended maximum 11 applies only
  after this policy is integrated and freshly verified.
- **Conflict resolved:** D-069's ten-review maximum remains the default. D-069A
  supersedes D-069's unconditional "no review 11" only for the exact single issue
  and linked PR with a valid finite owner exception admitted below. It does not
  alter the default, product contracts, security gates or `/loop`-only merge
  authority. A delivery cannot use this rule merely because its branch or PR
  contains it: the primary must verify that D-069A is already present in the
  freshly fetched canonical `develop`. This generic mechanism is not the source of
  D-077's one-time direct owner amendment for #212/PR #213.
- **Exception admission:** A maximum above ten is usable only for one specifically
  named canonical `BioMedical-IT/scarcity-router` issue and its linked PR, with a
  positive finite integer maximum and exact task scope. Before reserving each
  exceptional ordinal, the primary fetches the canonical repository, selected
  issue, linked PR and directly linked owner-decision object(s) through Forgejo
  MCP. Verify repository identity/database ID, issue and PR IDs/URLs/ownership,
  the issue-to-PR link, owner source author/provenance/time, original source bytes
  and digest, canonical source record, maximum and scope against current frozen
  refs. A Kilo-authored transcription is not owner-authored; it is acceptable only
  when the original direct owner instruction is present in the primary context and
  the canonical comment preserves the exact source (or an exact attested excerpt)
  with a matching digest. Missing, stale, conflicting, mismatched, ambiguous or
  unlinked evidence fails closed at the default 10.
- **Scope and persistence:** An exception cannot transfer to another issue/PR,
  renew itself, expand its stated scope or raise the cap automatically. Reserve and
  persist every invocation ordinal before dispatch, including failed, COMMENT and
  invalidated attempts. Preserve every prior verdict/reservation across reentry,
  phases, reviewers, models, sessions and source changes. The local excluded
  ledger records usage only; it cannot create, increase, renew, transfer or
  reinterpret authority. Assign reviewer roles from the currently unmet approval
  gates, not an ordinal-to-role map. All required final roles must fit under the
  verified maximum; otherwise stop without dispatch or bypassing a gate.
- **Pending #210 allocation:** The separately retained direct owner source records
  Adrian's intended maximum 11 for #210/PR #211 (#10 ordinary, #11 owner-manual);
  Kilo-authored issue #210 comment #17258 is its transcription receipt. Until this
  D-069A change is integrated and the primary revalidates the exact current owner source,
  canonical issue/PR link, scope and refs, #210 remains at the default 10. Do not
  reserve or dispatch #10 or #11 from this bootstrap branch. All nine consumed
  #210 ordinals and verdicts remain immutable. The #185/PR #209 and #205/PR #206
  histories and any separately recorded owner scopes remain exclusive and require
  their own fresh verification; none transfers authority to #210 or #212.
- **Security and merge boundary:** Review-authority changes are `security_critical`.
  Fresh independent whole-PR ordinary approval, the existing mandatory owner-manual
  security gate when applicable, exact currentness and full repository validation
  remain unchanged. This addendum does not authorize automatic Daybreak, substituted
  approval, standalone merge or issue closure; only an explicit owner `/loop` may
  merge after every accepted gate passes.

  | Case | Evidence | Result |
  | --- | --- | --- |
  | Normal delivery | No valid canonical owner exception | Default maximum 10. |
  | Bootstrap #212 | D-069A remains unintegrated; D-077 records the final direct owner amendment | Maximum 20 only for #212/PR #213 under that direct amendment; no authority is derived from D-069A. |
  | Pending #210 allocation | Direct owner source and Kilo-authored receipt #17258 state future maximum 11, but D-069A is not integrated | Keep maximum 10 effective; do not reserve/dispatch #10 or #11. |
  | Ledger-only extension | No matching direct owner source in the canonical accepted scope | Deny exception; keep default 10. |
  | Scope mismatch | Owner record names another issue/PR, repository or task scope | Deny transfer; use this delivery's default/verified maximum only. |
  | Stale or ambiguous evidence | Changed refs/source hash, missing canonical link, malformed maximum or conflicting owner record | Fail closed at default 10 and recover evidence; never infer authority. |
  | Verified finite exception | D-069A is integrated and direct source plus exact canonical Repo/Issue/PR record match | Use only that finite maximum for that issue/PR; preserve all prior ordinals/results. |
  | Gate requires another reviewer role | The verified maximum cannot fit every currently required gate | Do not dispatch/patch around the gate; stop at the effective bound. |

### D-070 - Autonomous technical recovery before owner escalation

- **Status:** Accepted owner-directed workflow/UX correction, 2026-10-05 (#190).
- **Authority:** Owner explicitly requested consistent loop, implementation, review
  and remediation correction; authorized this delivery's isolated worktree, PR,
  independent exact-HEAD review and automatic gated merge, not a general standalone
  merge grant. Issue registration was explicitly confirmed.
- **Conflict resolved:** D-069's blanket no-worktree/alternate-checkout rule and the
  one-corrected-retry/immediate-tool-blocker wording prevented safe autonomous
  recovery. Supersede only those execution constraints with the generic shared
  `.kilo/rules/35-technical-recovery.md` contract. Keep one designated delivery
  checkout/mutator and prohibit parallel implementation controllers. Temporary
  evidence checkouts/worktrees and ephemeral containers are execution mechanisms,
  not product architecture/dependency adoption.
- **Recovery:** Classify technical obstacles versus genuine owner commitments;
  distinguish findings, infrastructure failures and unresolved judgment. Diagnose
  and attempt the smallest existing authorized remedy before escalation, preserving
  synthetic secret-safe environments and independently inspected pinned public
  source provenance. Up to three materially changed recovery attempts per obstacle
  and 120 minutes of technical recovery per delivery (or an existing smaller budget)
  persist with every consumed review ordinal. No identical retries or counter reset.
- **Escalation:** STOP_AND_ASK records exact decision, owner-controlled nature,
  considered remedies, why they cannot avoid changing owner commitments, and the
  smallest materially distinct choices. BLOCKED names exhausted authorized paths/
  budget or an external dependency with no authorized workaround. Environment
  inconvenience is neither a defect nor a fabricated owner question.
- **Preserved:** The default ten-review ceiling is subject to D-069A's exact
  finite canonical owner exceptions and the separately recorded one-time direct
  owner supersession for issue #212/PR #213; fresh independent whole-PR exact-HEAD/base
  review, frozen result schema, model-bound/restricted gates, full validation,
  scope/acceptance, canonical merge authority/currentness, and all product/runtime,
  credential/network, licensing and non-delivery model-policy contracts. No new
  persistent infrastructure, broad permission grant or cross-repository mutation.
  Text contract tests establish consistency, not live failover/isolation execution.

### D-071 - Gateway effort is configured catalog data, not opaque variant identity

- **Status:** Accepted correction under #179 and the owner's deterministic-scope
  continuation, 2026-10-05T16:41:45Z.
- **Conflict resolved:** D-055 points 2/5 describe calibrated variants as efforts;
  D-057 already separates opaque variant and configured catalog effort, and D-063
  adopts an effort-less plan lane. Supersede only D-055's variant-as-effort reading
  with that existing catalog field. Provider/model narrowing, exact pin admission,
  authorization, protocol/quality gates, audit schema and D-054 remain unchanged.
- **Logical requests:** Explicit effort intersects exact logical identity with
  catalog entries carrying that effort. Omitted effort uses the sole distinct
  configured effort, including null for unconfigured entries; different efforts
  require an explicit choice. Opaque variants sharing an effort compete through
  the existing core. Null is not literal `none`; accepting configured `none` is
  an additive ingress vocabulary correction, not an omission or disabled-flag
  synonym. Previously valid dialects and conflict checks remain intact.
  Unknown reasoning support yields
  an explicit unknown refusal when a requested effort has no evidenced match;
  known unsupported effort is an unsupported refusal. No effort is invented.
  The internal competitive candidate intersection retains the complete catalog,
  registry snapshot and confirmed quota pools for resource gates and diagnostics;
  it narrows only the existing selector view. No wire field or second inventory
  is introduced. Single-configuration output checks carry the exact opaque variant;
  same-effort variant-qualified resources use their own output calibration.
- **Discovery/dispatch:** Advertise only non-null catalog efforts with a matching
  bound provider/model/configuration. Dispatch uses that configured effort, never
  variant text. Explicit pins compare effort to their exact catalog entry. Omitted
  effort on plain HTTP pins AND ordinary logical HTTP requests keeps the shipped
  preset's omitted-wire semantics; no max-to-high mapping is invented for Z.ai.
  Worker defaults with PASS/PARTIAL reasoning-control evidence and variant-qualified
  source pins carry catalog effort; unknown/unsupported loopback controls keep
  omission. PARTIAL remains scoped evidence, not universal mapping or observation;
  native runtime preflight still verifies the exact model/effort before any turn.
  Existing shipped variants have matching configured efforts,
  so no pin/config/data migration is needed. Plan pins remain effort-less lane pins.
  Codex validates carried effort against its runtime listing, separately from
  opaque catalog identity. Source-mode native bindings still reject conflicting
  efforts and supply their evidenced native effort when omitted. Raw unconfigured
  legacy adapter calls retain null on the wire instead of inventing control from
  variant text; composed known logical/pinned worker calls already supply catalog
  effort. Model/resource checks, auth, isolation and runtime effort checks remain.
  A native alias's explicit effort cannot override the configuration whose profile
  minima passed: a catalog-effort conflict refuses before dispatch, without
  interpreting opaque text. Plain HTTP alias carried controls remain unchanged.
- **Evidence boundary:** Requested, resolved and dispatched facts remain separate
  from independent observation. Frozen response/audit fields cannot attest actual
  physical model/effort or billing/access mode; `executed_target` is dispatch
  provenance. UNKNOWN/unattested identity never becomes RUNTIME_VERIFIED from
  configuration, a dispatch echo, usage totals or model self-report. Physical-model
  requirements cannot use a plan-only lane. A new attestation-requiring consumer
  interface is not introduced here; missing consumer guarantees belong to #174/#175.
- **Acceptance/authority:** Owner explicitly permits deterministic #179 delivery
  and closure after full validation and independent technical/security/UX review.
  **REAL_HARNESS_IDENTITY_ACCEPTANCE** stays OPEN under #174/#181 for separately
  authorized version-pinned actual harness receipts. #180/U-014 retain affected
  workspace-editing authority. No live inference, credentials, worker authority,
  deployment, cross-repository mutation, catalog-rating change or readiness claim.
- **Alternatives:** Inferring effort from variant text is rejected by D-057/null
  semantics; adding another ranker/identity store is unnecessary. For same-effort
  configurations, existing core competition preserves capability/scarcity policy
  without inventing defaults. Requiring effort on an unconfigured lane invents a
  nonexistent control. Making every omitted HTTP pin inject effort would change
  proven preset behavior and is explicitly rejected absent migration authority.

### D-072 - Readable terminal status without changing JSON, pipes or collector semantics

- **Status:** Accepted backward-compatible presentation choice under #182,
  2026-10-06. Independent operator lane; no Console/MI rollout prerequisite.
- **Existing operation:** Both installed/module CLI entry points collect fixed
  provider order once with one injected UTC observation instant. Worker-source
  session discovery/login alignment stays unchanged. CLI JSON is the canonical v3
  snapshot array, unlike REST/MCP's separate envelope/eligibility reports. Ordinary
  degraded provider data still exits zero; configuration failures retain exits.
- **Choice:** Enhance TTY output only, with static plain ASCII overview and inline
  details. Keep `render_human`, redirected/piped text, JSON bytes/order, streams,
  exits, existing flags and normalization untouched. No optional flag/schema,
  collector, selector, policy, live connection or new dependency is introduced.
  Capture the same single clock before collection for deterministic fetch ages
  and reset intervals; never infer a refill after a reported reset has passed.
- **Evidence semantics:** Lowest reported percentages are facts, not model/policy
  rankings or universal task bottlenecks; unknown/unclassified windows are separate.
  No scopes/accounts/pools are summed or inferred. Missing resets are unknown,
  not immediate. Fetch age is not a freshness verdict or worker health. Paired
  included-allowance eligibility is not task/model fit, authorization or general
  execution readiness; absent policy reports remain unknown. Recommendation-only
  mode does not execute; optional gateway/worker readiness is separately established.
  Recovery points to existing offline doctor/service/login commands, never inference,
  paths/secrets, purchased-credit fallback or benefit redemption.
  Multi-source worker recovery explicitly names existing source/state-dir/binary
  flags: use the same selected telemetry source and service settings, not a new
  default home. No source/private path values are rendered or automatically read
  by the formatter; login's discovery/authority remain unchanged.
  Offline doctor diagnoses packaged artifacts/default configuration, not provider
  credentials/source access/availability. Unavailable/unknown telemetry guidance
  instead points to documented source/binary/service checks and a read-only retry;
  no new live diagnostic authority is inferred from the doctor command.
- **Rich evaluation:** Public Textualize/rich HEAD observed 2026-10-06 at immutable
  [`9d8f9a372cc5916fd4781fec207ced7ddac2f08f`](https://github.com/Textualize/rich/tree/9d8f9a372cc5916fd4781fec207ced7ddac2f08f),
  commit date 2026-06-23, source manifest version 15.0.0 (not a claimed published
  latest release). Inspected LICENSE (MIT, Will McGugan), pyproject.toml and
  rich/console.py, table.py, live.py, cells.py, text.py, control.py, box.py. Console
  supports explicit width/file/no-color/force-terminal controls; no-color alone
  does not suppress all styles/control sequences. Default strings permit markup/
  emoji/highlighting, tables use Unicode and may ellipsize, Live defaults to a
  refresh thread/stream redirection. Rich is not a general input sanitizer.
  New Rich/markdown-it-py/Pygments and update/license/output-maintenance obligations
  are unnecessary for this one ASCII snapshot. Reuse stdlib textwrap and existing
  normalized serializers instead of dependency adoption or a custom layout engine.
  No upstream code copied; licensing notices need no adaptation here.
- **Watch/TUI disposition:** Conditional/deferred client requirement, not implemented
  or silently dropped. A future separately scoped client of the same state contract
  must have bounded polling/reconnect/clean exit without another collector/policy/
  service. Current status snapshots need no #183 prerequisite; that contract applies
  only if a future client consumes its new state/events. No watch flag or runtime authority
  is added by a static presentation correction.
- **Validation:** Synthetic collectors/clock/eligibility/windows, actual renderer,
  32-column/no-color screen content and control-character assertions; both CLI
  entry points prove one collection/clock and exact JSON/piped text. No live quota,
  account/source/service/real-harness or inference acceptance claimed.

### D-073 - Staged native-agent authority migration and Router inference-only grants

- **Status:** Accepted owner direction under #180, 2026-10-06T14:57:10Z;
  implementation scoped to the Router boundary, not replacement/retirement.
- **Conflict resolved:** D-063's working `--mode edit` lane is a temporary legacy
  compatibility exception, not the D-068 target. Kernel/harness owns workspace,
  coding-agent lifecycle, tools and repository edits. Preserve the legacy mode,
  project, service/authentication/operator journey and required capabilities until
  equivalent Kernel-controlled functionality and explicit migration are accepted.
- **Router phase:** Add optional strict `ClientAuthorization.inference_only`
  (default false/omitted for compatibility) to the administrator-issued grant.
  It narrows existing channel authorization to `server_direct_http` using the
  authoritative core, including exact pinned admission and continuation checks;
  dispatch checks the current published registration, administrator/client grant,
  active client identity and adapter composition again at a fresh clock. Failed
  post-claim continuation authority reads terminally close/cancel, and rebinding
  a native resource to HTTP cannot renew its suspended native authority.
  Native continuations retain their actual original adapter and pin its resource
  binding (adapter/version, process-local endpoint, configured worker/local-adapter)
  before execution; equal route IDs alone are insufficient after configuration
  rebuild. Unchanged bindings preserve the original handle/turn across benign
  rebuilds; changed or unknown replacement bindings terminally refuse/cancel.
  This is internal configured-authority evidence, not a new worker protocol,
  external-editor lease or vendor permission guarantee.
  No request-supplied workspace, new
  endpoint, wire field/version, inventory, ranker, sandbox or lifecycle is created.
  Administrators explicitly issue Kernel clients this restricted key; arbitrary
  labels/metadata and old unrestricted keys are not evidence of that migration.
- **Support/refusal:** HTTP transport does not launch a Router-owned coding agent;
  client tools return to the harness. This is not remote provider-native-tool,
  hidden-call, physical-model or billing attestation. All other current channels
  are unsupported for this grant: Codex scratch is not native-tool-free, and
  ZCode edit is not inference-only. Do not relabel them or silently choose plan/
  build, which lose legacy capabilities and still permit native reads/tools.
  Worker-bridged HTTP support can be evidenced separately; conservatively refusing
  it in this new opt-in grant changes no existing supported worker mode.
- **Source/provenance:** Inspected official ZCode v3.14.3 commit
  `29628c9acdb81b703bbd4080c207a0e7ce5e276e`, CLI 0.16.9, permission service
  `checkEditMode` and headless mode selection; Codex schema rust-v0.155.1 commit
  `be2951ea34f0d295ed0becf97079f92fa5f6950e`. Router baseline
  `1dae1948f372e0f1739896655bb7db97d6b08460` supplies actual consumed controls.
  Structural source/tests are not live vendor confinement or installed acceptance.
  No upstream code/dependency adopted or redistributed; original Apache-2.0
  source checkouts are evidence only. Service terms remain separately governed
  by D-061's single-owner approval; no new credential or access scope.
- **Legacy authority correction:** Pin construction-time canonical project
  device/inode and recheck after structural probes. A different directory at
  the same path with changed identity cannot silently inherit the grant. Explicit
  worker restart renews a deliberately replaced configured project. This does
  not promise atomic filesystem fencing, external-editor exclusion, helper-model
  control or undo on cancellation/revocation. No second workspace manager.
- **Validation/remaining gates:** Core intersection/pins, composed restricted-key
  refusal with zero native runs, client-tool return, malicious metadata/path,
  project loss/replacement, legacy edit/argv/cancellation evidence. Kernel #50/#52
  and composed installed/live receipt govern replacement and retirement, not
  permission to begin this bounded Router phase. Do not close the full migration
  or claim replacement/retirement merely from Router-phase delivery.

### D-074 - Direct-Codex security review path and timing for Router delivery

- **Status:** Accepted explicit owner clarification, 2026-10-06T19:44:26Z,
  same invocation `2026-10-06T16:00:17Z`; #180 review count still zero at clarification.
- **Correction:** Kilo discovery failure was incorrectly treated as restricted
  reviewer unavailability and a pre-implementation gate. Daybreak is available
  only through direct Codex. Implement normally, validate, obtain ordinary
  independent whole-PR approval, then freeze the complete exact PR base/HEAD and
  run fresh independent `gpt-daybreak-blue-latest` through read-only Codex before
  completion or merge. Persist identity/path/SHAs/findings/verdict. HEAD/base
  changes invalidate approval and require renewed exact review.
- **Unavailability:** Only direct-Codex inability after authorized bounded recovery
  establishes `SECURITY_REVIEW_UNAVAILABLE`. No substitute, waiver or permission
  weakening; no owner mechanics handoff when the path can run autonomously.
  This is Router-specific development governance, not a product inference route
  or cross-repository propagation authority. Model-policy/catalog remain unchanged.

### D-075 - Kernel ordinary requirement local interpretation

- **Status:** Contract-first proposal independently inspected (#175 review 1,
  COMMENT, no findings), followed by bounded local implementation. No public transport change, Kernel #51
  successful transmission or live task readiness is asserted.
- **Evidence:** Kernel #49 / PR #73 approved declaration production and intact
  translation/refusal at merge `a9a65006cc8cc5b5e4468746a18ff51daf742e6b`, approved
  HEAD `4ae082d709b680f73e2fd067826dbaf3113a4588`, tree
  `75028f5877c6720dee4a9f416c844b32e2b4a09b`. `core/intake.py:98-155` declares
  quality/interface/context as text arrays; `adapters/scarcity_router.py:413-421`
  preserves full `RequirementsHandoff` in a refusal, while its separate legacy
  reference mapper still emits L0/no minima. Router at `8a0ae13` has the existing
  requirement/profile/tightening, compatibility and authorization machinery but
  no supplied rich ordinary interpretation path. Source was read at exact pin;
  no Kernel mutation, inferred calibration, dependency or execution adopted.
- **Ownership/order:** Kernel owns approved meaning/authority/current subject;
  Router owns supported requirement interpretation. Actual declarations now exist,
  so #175 can establish its own contract before Kernel #51 adoption. Agreement is
  not inferred from #49 closure, and #51 success is not invented as a prerequisite
  to the contract it consumes. Public-source research and MI calibration remain
  separate from per-task meaning; no new global ontology or quality scale.
- **Local contract:** Versioned, explicit markers inside existing approved quality and
  interface strings carry the existing `TaskRequirement` and `RequestBinding`
  shapes; see capability-model's coverage table. Quality is always supplied, not
  classified from prose or budget. Optional known profiles remain monotone floors.
  The original declaration bytes bind the choice, preventing an out-of-band
  weaker mapping. Unknown textual quality/interface/context remains an explicit
  refusal; local/no-egress privacy cannot be approximated. Kernel result recipes
  and scoped requests are accounted for but never grants or Router-executed tools.
  Profile choice uses a fully supplied expanded floor and existing monotone
  resolver, with actual profile version/contents retained and revalidated.
  Cached mappings cannot silently weaken on changed policy; marker aliases
  cannot replace trusted client aliases. Exact missing/null/false/unknown/version
  semantics and fixed-context monotonicity are recorded in the coverage section.
  Projection binds only model/channel requirements; Kernel retains and validates
  its complete approval handoff. Source schema pin is evidence, not proof of
  arbitrary input's origin or authority. Generic clients/quality/ranking unchanged.
  Exact admission must evaluate the same authoritative catalog hard/capability
  predicates as competitive selection, without ranking or target substitution;
  resource gates alone cannot establish model sufficiency. Admission's additive
  refusal vocabulary reuses existing selector/route codes (hard_constraint_failed,
  capability_failed, pinned_request_failed), with no new serialized fields/version;
  old consumers reject unknown refusal rather than widening authority. Context
  amounts combine monotonically before resolution, while explicit weakening of
  profile/quality constraints and output-ceiling contradictions still refuse.
  Output capability floors never become execution caps. The existing shared
  output rule distinguishes allowance-only checking from genuine-cap enforcement;
  pinned admission supplies its exact variant's fact. No-output-control resources
  must not be incorrectly excluded or gain eligibility as a floor increases.
- **Alternatives rejected as unsupported:** Heuristic prose-to-minima/profile,
  new quality scale, ordinary reference/L0 fallback, arbitrary allowlist and
  forged approval/grants. No new Kernel schema fields, transport endpoint or
  protocol version is assumed from future candidate names. This local semantic
  contract received independent feedback before implementation; final acceptance
  still needs complete local conformance and fresh review, without claiming
  unimplemented external transmission or dropping requirements.
- **Compatibility/security:** Existing frozen recommendation/worker interfaces
  and generic clients remain unchanged. Exact identity constraints, private data,
  authority and spending stay in their owning layers and fail when unsupported.
  Refusal/provenance must avoid raw meaning, prompt, credential or private-account
  contents. Positive semantic fixtures are new interpretation examples in an
  actual accepted producer shape, not existing Kernel transmission receipts.

### D-076 - Opt-in strict verified non-paid execution admission

- **Status:** Accepted explicit owner decision for #184,
  2026-10-08T09:49:32Z; deterministic implementation/reception to be verified.
- **Boundary:** Strict mode is explicitly enabled through administrator-issued
  authorization, never silently added to existing clients/grants. Preserve all
  stronger existing restrictions, including D-039, entitlement precedence,
  confirmed quota-pool semantics and inference-only/client-tool boundaries.
  It can only narrow; no fallback, downgrade, paid overflow or benefit redemption.
- **Strict sufficiency:** Admission requires sufficiently current, source-specific
  evidence covering the complete authorized execution path, its source/binding
  incarnation and actual implementation/control version. PAYG, purchased-credit,
  paid-overflow and unaccounted paid-helper execution must be excluded by
  evidenced controls. Unknown, mixed, opaque or incomplete paths refuse before
  execution with actionable typed reasons. Recheck current binding, authority
  and evidence before dispatch and native continuation; no stale snapshot can
  renew a removed/replaced path. Source labels, rates, quota observations,
  reservations, authenticated worker statements and a new `verified` boolean
  cannot manufacture this evidence.
- **Truthful scope:** Verified Router admission enforcement is not observed
  provider billing or settlement. Never claim zero actual charges, a total task
  cost ceiling or zero hidden-call cost without independent evidence. Router
  owns source/call facts and supported controls; Kernel owns whole-task
  accounting/authorization, including failed/retried/helper/review/tool work.
  No numerical task budget, quota-to-token conversion, provider reservation,
  overflow/credit/reset permission or billing attestation is invented.
- **Current evidence inventory:** Existing D-039 parses included-allowance and
  credit/control fields from the same official account result; it is a stronger
  start-eligibility restriction, not proof of future billing closure. Native
  Codex's ChatGPT authentication and controlled home/model binding, ZCode's
  configured subscription/edit path, generic HTTP and loopback/Ollama origins,
  reported runtime/model inventories, available quota and dated promotions do
  not presently establish full non-paid-path closure. No current production
  source may be newly marked verified from those partial facts. Strict refusal
  is useful/enforceable without fictional positive production evidence.
- **Evidence reception:** Keep policy separate from an internal Router-owned
  source/control assessment with immutable scope, provenance and bounded
  validity. No client/admin configuration or ordinary worker payload can
  attest a positive path; default producers report supported partial facts and
  unknown closure. Positive deterministic reception must use an inspected fixed
  synthetic backend/control implementation through real existing producer
  grammar, not a mutable callback claiming verification or a future vendor
  attestation. Its positive scope is fixture-controlled execution only.
- **Facts and compatibility:** Configured token rate, actual supported output
  ceiling, token/usage observation class, visible adapter call count and local
  reservation remain separate from exhaustive helper multiplicity and billing,
  which remain unknown where unobserved. Missing usage is not zero; one reported
  call cannot prove total coverage. A balance delta cannot attribute a task
  amid other clients. Promotions require exact scoped/version/time prerequisites
  and expire without refresh; no price/promotion fabricates free quota. Reuse
  existing core, source registry, pools, collectors, accounting and reservations,
  not a second economics/ranker/finance service.
- **Review and remaining authority:** This is security-critical. Full normal
  deterministic validation and fresh whole-PR technical/UX review precede the
  mandatory independent `gpt-daybreak-blue-latest` direct-Codex exact-base/HEAD
  gate. Source/control/synthetic receipts are not live financial acceptance.
  Any remaining separately authorized provider/billing/inference/effect test
  stays explicitly open; no broad completion, deployment or external mutation
  authority is granted. D-063/default grants remain supported and #199's
  replacement/retirement gate is untouched.

### D-077 - Transparent visible review and the #212 acceptance history

- **Current owner decision (2026-10-20T18:58:08Z), as superseded by D-078:**
  Development/review model identity and execution must remain explicitly
  USER-VISIBLE inside Kilo or official Codex. D-078 supersedes personal owner
  initiation for ordinary Kilo reviews: an authorized orchestrator may start a fresh
  visible Kilo session natively. The implementation agent may not start another
  model through scripts, subprocesses, Task/delegation, background jobs, Make/CI/hooks
  or HTTP inference. Do not generate a convenience owner launcher or reproduce it
  under another name. This changes development workflow, not Router product inference.
- **Review:** Prepare concise acceptance/source instructions and exact frozen
  HEAD/base/merge-base directly. Ordinary Kilo reviews use D-078's native fresh
  reviewer session and automatic result collection; no owner prompt/result relay is
  required. Use actual Git objects, complete compact
  diff/changed regions and necessary context, canonical Forgejo records and native
  harness references. Keep source integrity, scoped permissions, no credentials/
  unapproved context, actual identity/provenance and explicit UX assessment. A
  handoff names the exact pending gate; it is not approval, skipped review or proof
  that the repository has no eligible work. No self-review or silent substitution.
- **Evidence retirement:** The owner authorized removal of ALL local
  `.review-evidence-*` directories in registered Scarcity Router worktrees, including
  obsolete generated packets, source copies, transcripts and `run-owner-review.sh`.
  Do not retain complete copies/archives/renamed replacements or create an evidence
  database, receipt hierarchy or persistent runner. Ordinary offline tests use
  cleaned OS temporary directories, never worktrees. No local directory/history
  reconstruction is an eligibility, review, merge or acceptance prerequisite.
  Retained packet/trace validators are optional deterministic offline test tools,
  not live harness connectors, model launchers or authority.
- **Authority and attribution:** The current direct owner instruction is in the
  user-visible Kilo conversation, supplied timestamp above; no source hash or
  unexposed session ID is invented for it. Canonical Issue/PR comments and this
  document are agent transcriptions, not owner-authored evidence. Original owner
  messages/native records remain the legitimate sources where available. Local
  source files listed by older commits existed historically but were deleted by
  explicit owner instruction; historical hashes do not imply current availability
  or recreate authority. An unavailable original is not replaced by an agent claim.
  The current owner explicitly reaffirms the #20 exception below.

**Preserved #212/PR #213 decisions (not transferred to other deliveries):**

| Direct instruction | Historical decision | Current effect |
|---|---|---|
| 2026-10-17 | Separate standalone Kilo path for bootstrap review | Historical architecture; scripted session starts retired by current owner |
| 2026-10-18 | Issue-specific maximum11 | Superseded ceiling, actual attempts preserved |
| 2026-10-19T07:16:05Z | Maximum12 | Superseded ceiling, no counter reset |
| 2026-10-19T10:39:34Z | Maximum14 | Superseded ceiling, actual results unchanged |
| 2026-10-19T17:40:57Z | Maximum16 | Superseded allocation, not D-069A authority |
| 2026-10-19T20:49:07Z | Model-visible evidence and practical changed-region coverage | Retain substantive source/security guarantees, not persistent packets |
| 2026-10-19T22:41:20Z | Maximum20, quoted "Zatwierdzam, od razu do 20." | Ceiling remains20, default ten elsewhere; no #21/reset/transfer |
| 2026-10-20T06:26:22Z | ONE final owner-manual combined correctness AND security review at #20 without historical ordinary APPROVE | Remains in force, no ordinary Kilo review |
| 2026-10-20T18:58:08Z | Remove local evidence/launch scripts; use visible harnesses | Current workflow; #20 stays reserved/unconsumed on NEW exact HEAD |

The combined source was the direct owner instruction, historically preserved as
full-source SHA-256 `90594e2d98c4ae713073497d5c0427279f25910d3fe308b7983250367c816922`
and Section2 SHA-256 `4386e0ac0f881b0ad0cbc5d0b7d1bccf7f8c7aa3fa569120808c25a6a09b67d5`.
Those local bytes are now unavailable by owner-authorized deletion, not required to
be reconstructed. The current direct instruction reaffirms scope. Prior max20
source SHA-256 `222e3be1eadd381ce7a5a351943e7490a44edf907febea4e2f45fa013a53e4af`
is likewise historical metadata, not current proof by itself. Earlier detailed
decision text remains in Git history at `1dcb4a08d9d57d02ed67bf8e7f7d15275c5b3ecf`;
this is not a claim that deleted original owner files were Git-tracked.

**Minimal actual review history:** canonical Issue #212 comment
[#18011](https://forgejo.creatidy.com/BioMedical-IT/scarcity-router/issues/212#issuecomment-18011)
records #1-19 outcomes, exact frozen Git SHAs, known native session references and
availability caveats. It is an attributed metadata transcription, not new owner
authority. This preserves #6's APPROVE at an old, later-invalidated HEAD; #7's
owner-reported manual REQUEST_CHANGES with unverified provenance; and #19's
REQUEST_CHANGES with valid runtime audit. No historical failure/COMMENT is upgraded.
Do not require large local audit files/transcripts for future work.

**#20 final combined gate:** Adrian manually opens official Codex in the existing
worktree at the NEW final HEAD, visibly selects `gpt-daybreak-blue-latest`, enables
read-only source access and starts ONE complete PR review. No script, batch command,
Kilo invocation, automatic retry, model substitute, #21 or counter reset. #20 is
reserved but remains unconsumed until actual invocation. The old generated handoff
is retired, not executed, archived or silently reused. A valid result must explicitly
approve BOTH implementation and security, exact reviewed refs and complete material
scope with no unresolved blockers and verified real execution/context/tool provenance.
Security-only/nonpositive/incomplete/unverified results are preserved and stop for
Adrian. Do not infer backend identity from self-report or labels; existing Router
owner-manual provenance/explicit-acceptance requirements remain.

`CLEAN_WORKFLOW_READY_FOR_OWNER_COMBINED_REVIEW` is descriptive handoff only, never
acceptance or READY_TO_MERGE. Only after actual verified acceptance, exact fresh
currentness/clean state and explicit applicable `/loop` authority may integration/
closure occur. No merge, main promotion, release or deployment is granted here.

**Retired local source-cache provenance:** All copies were clean/inactive, separate
from registered source worktrees/shared Git stores; canonical objects are retained.
Source references, not copies or current-availability claims:

| Removed cache | Canonical source/ref retained as metadata |
|---|---|
| #175 kernel-source | https://forgejo.creatidy.com/Creatidy/creatidy-kernel.git at `a9a65006cc8cc5b5e4468746a18ff51daf742e6b` |
| #182 rich-source | https://github.com/Textualize/rich.git at `9d8f9a372cc5916fd4781fec207ced7ddac2f08f` |
| #180 Codex copies | https://github.com/openai/codex.git at `be2951ea34f0d295ed0becf97079f92fa5f6950e` and `01fc69f4026735edfdf6789820549727a4867b11` (latter confirmed by canonical upstream commit getter) |
| #180 ZCode copy | https://github.com/zai-org/ZCode.git at `29628c9acdb81b703bbd4080c207a0e7ce5e276e` |
| #180 frozen Router snapshots | Existing canonical Scarcity Router Git objects for #174/#185/#205, not registered delivery worktrees |
| #212 generated source copy | Existing canonical Router object `1dcb4a08d9d57d02ed67bf8e7f7d15275c5b3ecf`; no unique work |

The exact native-denial correction remains in source and offline regression tests:
positive pinned PermissionDeniedError representation and request/rule/path binding,
not permissive denial keywords or canary blacklists. No security validation or product
adapter is removed merely to eliminate orchestration. See the actual Git source/tests.

### D-079 - Additive executable recommendation and retained requirements

- **Numbering conflict and resolution:** PR #204 originally recorded this #174
  contract as D-077, then D-078. Integrated develop reserves D-077 for the #212
  review history and D-078 for #216's governing conversational-review contract.
  The unchanged, still-unintegrated #174 producer decision is therefore D-079.
  Neither accepted review decision is reopened; this renumbering changes no
  executable contract semantics or authority.
- **Status:** Accepted producer contract within #174's explicit selected scope;
  exact independent conformance/security reviews required before integration.
  Installed consumer/harness acceptance remains open, not implied by this decision.
- **Evidence:** Router `edd31326d4abe5cc282adb419cb54c78d4677ec4` exposes
  model-only `/v1/select` while its route core already owns executable decisions
  and exact admission. Kernel source `73e3af45c911aa9ae8c26b97bf0ec9f452063f10`,
  `adapters/scarcity_router.py:359-364,613,647-782`, implements #51 approved
  requirement recommendation and immutable evidence, not resource-bound execution.
  Kernel #52 follows producer conformance; its unfinished receipt is not a producer
  implementation prerequisite. Existing harness preservation is not attested.
- **Decision:** Add `POST /v1/route` to the existing optional gateway listener,
  authenticated with the existing inference-client bearer key. A closed version-1
  request carries an existing gateway `model`, complete `TaskRequirement` and
  existing structural `RequestBinding`; no client identity, grant, catalog,
  endpoint, private telemetry or approval assertion is accepted as authority.
  Current composed inventory, policy, readiness, grants and route core remain
  authoritative. This operation selects but never dispatches, reserves quota or
  introduces another service. Frozen recommendation-only interfaces stay unchanged.
- **Retention:** The executable response carries the actual route decision and
  an exact ready-to-use `sr-pin:` reference constructed by the existing pin grammar,
  plus catalog-sourced effort and a separately versioned executable requirement
  context. The context retains the complete resolved quality and structural
  requirements and any used profile's version and actual expansion. Execution
  carries it in an explicit `execution_requirements` Chat Completions member,
  never generic metadata. It requires an exact pin and rechecks current profile,
  grants, registry, capabilities and limits before exact admission, without ranking
  or substitution. Submitted context is a demand, not trusted approval or authority.
- **Consumer boundary:** A narrow producer-response preparation helper validates
  the retained expected requirements, target/pin/decision/effort relationship and
  outbound request, avoiding manual pin copying. Missing or changed pin/context
  refuses on this supported consumer path, including final outbound validation
  without repair (`require_bound=True`). If a harness strips opt-in context (with or
  without its historically valid pin), a stateless server cannot infer the lost
  Attempt from a subsequently valid ordinary request. Do not claim universal loss
  detection or silently relabel that request. Kernel owns immutable Attempt binding
  and actual harness acceptance.
- **Alternatives:** Replacing recommendation v1, trusting metadata/decision IDs as
  grants, a second inventory/ranker, a decision cache/token/receipt authority, new
  per-request model allowlist and a separately started API are rejected. Reuse the
  existing server/core/strict parsers; no foreign code/dependency is adopted.
- **Compatibility/security:** Existing logical/alias/pin clients retain their
  historical semantics unless they explicitly carry the new context. Decision IDs
  remain optional audit provenance, not authenticity, reservation or physical-model
  attestation. No prompts/credentials/raw approved task meaning enter recommendation
  fixtures, diagnostics or new persistence. Runtime authorization and requirement
  fidelity make this delivery security_critical; full validation and ordinary exact
  independent review precede the mandatory direct-Codex Daybreak review.
- **Acceptance:** Producer/helper/gateway tests are synthetic offline dispatch
  preservation, not installed Kernel/harness reception, physical observation or
  live provider billing. Kernel #52 and REAL_HARNESS_IDENTITY_ACCEPTANCE under
  #174/#181 remain separate integration/acceptance, requiring explicit live/effect
  authorization; no owner approval, deployment or product GO is fabricated.

### U-014 - Native coding backend versus Kernel-owned workspace lifecycle

- **Status:** Direction settled by D-073; replacement/retirement evidence remains
  open under #180 and its Kernel counterparts.
- **Conflict:** D-063 intentionally launches ZCode under `--mode edit` in an
  administrator-authorized project; D-068 assigns workspaces/harness lifecycle
  to Kernel and excludes uncoordinated internal/external agents editing one
  workspace. Passing synthetic adapter tests or the historical PR #161 live
  edit does not resolve that ownership conflict.
- **Alternatives to prove:** A separately declared compatible coding lane with
  explicit Kernel/harness authority; a supported inference-only native surface;
  or justified adaptation/removal with operator/configuration migration. No
  alternative was selected in the original record; D-073 now selects staged
  migration. No working mode is silently downgraded, and no
  second general sandbox is proposed.
- **Decision evidence:** Exact official runtime/version/tool/control semantics,
  authority/side-effect matrix, negative producer-consumer tests, compatible
  operator journey, vendor-term scope, hidden-call/identity/cost limitations
  and separately authorized live proof when necessary. #180 must conclude
  feasibility, an evidenced adaptation or an exact owner decision; it is not
  permission to run a real task or alter permissions now.

### D-078 - Conversational independence for ordinary Kilo review

- **Status:** Accepted direct owner decision, 2026-10-23.
- **Authority:** Adrian's direct instruction authorizes this narrow correction to
  repository development workflow only; it does not change Scarcity Router product
  architecture or runtime authority.
- **Conflict resolved:** D-069, D-077 and their command/rule mirrors required the
  owner to start ordinary independent-review sessions and treated separate reviewer
  worktrees/checkouts as an expected mechanism. Supersede only those requirements
  for ordinary Kilo review. An owner-authorized `/loop` or selected `/finish-pr`
  autonomously starts a fresh user-visible Kilo reviewer through native session
  management, provides only review scope/acceptance/exact refs/contracts/source
  instructions, and collects the native result without owner relay.
- **Independence and source integrity:** Independence is conversational separation
  from implementation history, not execution-environment separation. The reviewer
  may use the same repository, checkout, Git objects, tools and runtime. A separate
  worktree/container/sandbox is optional only for a demonstrated technical need.
  Review remains read-only at exact frozen refs; implementation does not mutate source
  during review. No implementation reasoning, private deliberations or desired verdict
  are provided to the reviewer.
- **Preserved:** Fresh-session identity, finite review ordinals/ceilings, exact
  currentness, acceptance, read-only behavior, no self-review, no hidden model
  invocation/wrapper, no silent substitution, and `/loop`-only merge authority remain.
  The owner-manual Daybreak-through-Codex security gate is unchanged and is never
  started automatically. Text tests establish instruction consistency, not proof
  that a live session workflow was exercised.

### U-015 - Claude subscription automation terms and source freshness

- **Status:** Open after a bounded public-source refresh under #214 (2026-12-03).
  The current URLs, source wording and npm metadata snapshot are recorded in
  `poc-evidence.md#current-official-source-refresh-2026-12-03`; no package was
  installed or executed.
- **Source boundary:** The Claude-plan Agent SDK article, displayed as updated
  2026-10-30, says Agent SDK and `claude -p` use can draw on subscription limits
  under Claude-plan sign-in; its API-credit update describes a separate API-key/
  Console path. Current Claude Code legal/compliance guidance
  prohibits a developer from offering Claude.ai login or routing subscription
  credentials on users' behalf, while describing a narrower hosted-unmodified-CLI
  case where each user authenticates and is billed directly. These statements do
  not establish which Router deployment/auth boundary is permitted. SDK
  availability is not permission or a legal ruling. The EEA/Swiss individual
  consumer terms have an additional scope-specific restriction on credential
  sharing and automated use; they are not generalized to other audiences or
  jurisdictions.
- **Freshness gap:** Current status-line docs say rate-limit data appears only
  after a first API response and can be replayed by event/timer script runs. They
  still provide no original quota-observation timestamp. CLI auth-method output,
  credential precedence and configuration alone do not prove model applicability,
  complete-path no-PAYG or actual billing/settlement.
- **Containment:** Only a pure, unregistered partial parser with synthetic tests;
  no acquisition, OAuth extraction, subscription execution, new tool/workspace
  permission, provider/public-enum activation or claimed healthy quota. Accepted
  D-078 conversational independence and D-081's ordinary independent review,
  including applicable security assessment, remain in force. No per-PR manual
  Daybreak gate applies; the final project audit is a production-release gate only.
- **Evidence needed:** Clarify the exact official permission scope and validate
  an allowed read-only source with original observation/freshness, auth/plan/reset/
  model and whole-call tool/billing/limits/cancellation evidence. Until then those
  paths remain unsupported and account-backed acceptance is explicitly DEFERRED.

### D-080 - Bounded stateless Responses ingress over shared gateway semantics

- **Status:** Selected contract within #181's owner-authorized D-056 scope;
  implementation/conformance and independent security acceptance are still
  required. This is not installed-harness or live-provider acceptance.
- **Evidence:** Official openai-python 3.37.0 at
  `718aee979a9c334d37302aeff21cee6cbff4d43c`, generated Responses input/output/event
  types; LiteLLM 1.108.0 at `dddbaa803d6e9fcc862ea7a5412f771cb1ae040e`, selected
  response/completion transformations and negative tests. Both selected source
  licenses are MIT; no foreign code is copied, adopted as a dependency or executed.
- **ADOPT before BUILD:** Whole LiteLLM/runtime and direct translator port are
  rejected: selected helpers repair missing calls/arguments, drop unsupported
  controls, maintain response-session state and manufacture missing usage as zero.
  Those semantics conflict with Router ownership/refusal/unknown guarantees.
  Reuse owned semantic DTOs, strict validators, coordinator, adapters and existing
  continuation/cancellation. Original wire-only code is the bounded remainder.
- **Decision:** Add authenticated `POST /v1/responses` to the existing optional
  gateway. Its independent `responses_surface_version` starts at 1; frozen Chat,
  machine, worker, policy and package versions are not collapsed or replaced.
  Require explicit `store: false`; no response store, retrieval, background job,
  conversation or previous-response lookup is introduced. Full explicit input is
  the only supported state representation.
- **Supported semantics:** Documented user-text shorthand or explicit ordered
  roles/single text parts, real function calls/results with unchanged call IDs,
  existing reasoning effort and output ceilings, supported structured formats and
  generation controls. Preserve exact D-079 context/pins through the same semantic
  admission; the backend binding protocol is not silently rewritten to compensate
  for a mismatch. No second selection or HTTP Chat proxy. New wire items/events
  represent the actual semantic outcome, including distinct opaque reasoning text,
  functions, incomplete/error states and honest accounting.
- **Refusal boundary:** Hosted tools, multimodal/multipart input, non-null phase,
  instructions role ambiguity, native reasoning summary/encrypted-state replay,
  server-managed continuation and unimplemented fields refuse before inference.
  No flattening, invented missing call, lossy downlevel or inference about model
  identity/quality/billing is allowed. Concrete item IDs are validated non-authority
  annotations, never lookups or aliases for function call IDs. Existing native
  continuation IDs stay opaque and use the current coordinator, not a new harness.
- **Usage/output:** Responses' required cache/reasoning token details are not
  evidenced by current aggregate accounting. Standard `usage` therefore stays
  null; known provider-reported/estimated aggregates and scope stay explicit in
  `x_scarcity_router`. No zero details, fabricated summary/phase or terminal
  success on a failed/ambiguous stream. Unsupported replay refuses rather than
  discarding opaque reasoning.
- **Compatibility/security:** Existing Chat/recommendation behavior and authority
  remain. Per-feature/source/version cells distinguish synthetic source-shaped
  proof from UNKNOWN live consumers; no universal OpenAI-compatible or Anthropic
  Messages claim. This authenticated execution ingress is security_critical:
  ordinary independent acceptance and the existing owner-manual Daybreak gate
  remain required for #181; #174/#185 exceptions do not transfer. Live/physical/
  billing/installed Kernel acceptance remains separately authorized and tracked.

### D-081 - Continuous PR security and final project audit

- **Status and authority:** Accepted, effective immediately by Adrian's direct
  USER decision at 2026-10-25T18:46:24Z in native Kilo session
  `ses_e8b9d5991ffeHiYz2c7oRH9BA2`, titled "Scarcity Router - Owner Decision:
  Project-Level Security Audit and Autonomous PR Delivery". Canonical attributed
  evidence: [PR #218 comment18858](https://forgejo.creatidy.com/BioMedical-IT/scarcity-router/pulls/218#issuecomment-18858)
  and [policy issue #219](https://forgejo.creatidy.com/BioMedical-IT/scarcity-router/issues/219).
  These records transcribe the direct owner source; they are not independent
  owner-authored originals or reconstructed historical files.
- **Conflict resolved:** Supersede D-053 point 9 and all related prospective
  mandatory per-PR Daybreak gates in this repository's decisions, issue acceptance
  criteria and workflow mirrors. Ordinary-accepted security-sensitive PRs no longer
  wait for a manual Daybreak review/ordinal or routine owner confirmation. Do not
  propagate this decision to other projects or retrospectively rewrite historical
  reviews, findings, consumed ordinals or completed acceptance evidence.
- **Continuous security:** Every consequential PR requires independent correctness
  review including applicable security assessment. Security-critical changes need
  rigorous ordinary independent review by a sufficiently capable model of the
  complete frozen PR. P0/P1 defects, unresolved material security findings and
  data-integrity risks block merge, must be corrected and independently verified,
  and are not deferred to the final audit. D-078 conversational independence,
  read-only fresh sessions, source integrity, exact currentness, validation, UX
  review and finite review ceilings remain unchanged.
- **Delivery authority:** The owner's existing `/loop` continues autonomously
  through supported Forgejo PR integration into `develop` after all ordinary
  acceptance gates pass. Standalone finish/review does not gain merge authority.
  No product, catalog, model-selection, provider-routing or review-infrastructure change
  is implied. No main promotion, release, deployment, cross-project mutation,
  Daybreak execution, credentials or access provisioning is authorized.
- **Final release gate:** Require one comprehensive independent Daybreak audit at
  the end of development on one frozen release candidate before first production
  release. It covers the complete integrated product and relevant assumptions;
  findings must be corrected and verified against the final candidate before
  release. Changed candidates require current audit acceptance. The minimal scope,
  provenance and future access checks are authoritative in
  [the final-audit contract](llm-operating-policy.md#final-release-candidate-audit),
  linked from release engineering, not a new audit framework or automatic CI gate.
- **Current official evidence (2026-10-25):** The Daybreak guide documents upstream
  Responses `access_programs.cyber`, separate organization/project/program/model
  approval and model-specific eligibility. The older model page's Markdown marks
  `gpt-daybreak-blue-latest` deprecated. Re-verify the actually available model,
  program, access level and authorized mechanism at audit time. Existing Codex
  subscriptions and a selected program prove neither API access nor effective
  audit acceptance; Router's bounded Responses subset is not arbitrary upstream
  passthrough. No future alias, Codex path or account enablement is assumed.
- **#218 disposition:** Native ordinary #5 at HEAD `bc7bc40647b5284f3c2f22081d384679d28ac4a8`
  over base `c38c8ae5390e27b9bfb9ae210b76d6efa89a2d36` was retrieved and assessed
  as adequate complete-PR correctness/security/UX APPROVE with no findings or
  limitations. #1-4 outcomes and consumed #5 remain history; #6's unused manual
  reservation is SUPERSEDED / UNCONSUMED, not Daybreak approval. No #6-8 invocation
  was needed; the owner's conditional ordinary security/correction allocation
  remains bounded at maximum8 for this PR only. Merge
  `8799899ea22c3c131cfbb8953d8461a9cb3ec9df` retains the exact reviewed tree.
  #181 closed only for accepted Router implementation; installed/live/provider/
  physical-identity acceptance remains separately open (issue comment18869).
- **#209 preservation:** PR #209 / issue #185 remains owner-paused at
  `12e54397c58377a2ee8ab5cb7c7f311dfd31bdb7`. Review16's unresolved SQLite transition race,
  all consumed history, maximum18 and unused17-18 are preserved. No silent restart,
  waiver, deferral or integration is authorized; unrelated eligible work continues.

## D-082: Bounded MI Consumer, Separate Activation Policy (#176, 2026-10-26)

**Accepted implementation scope:** Adrian's direct 2026-10-26T00:01:13Z directive
resumes #176 after merged #181/#185. The dependency order is MI publication ->
Router consumer -> MI #19 installed acceptance; Kernel #55 is a separate downstream
utilized-reference consumer. Their acceptance is not an implementation prerequisite.
The owner authorizes bounded initially non-disruptive consumer implementation,
deterministic tests, independent review and `/loop` integration, not automatic
calibration or broader live activation. Canonical issue history records the directive.

Implement explicit-input explanation-only use of the exact-pinned MI public
publication/validation/projection/utilization package. Freeze the cut and full
evaluation context before selection; use applicable supported public facts in the
actual explanation path; retain exact result/context/manifest bytes and emit the
accepted utilization reference. Preserve the existing catalog, ratings, hard
properties, local policy, entitlement and execution-identity boundaries. Do not add
a second catalog, evidence database or producer. No default network/configuration
activation is implied. See the [consumer contract](machine-interfaces.md#explicit-mi-consumer-176).

**Approved active-admission policy:** Adrian explicitly approved this conservative
policy in the direct owner directive of 2026-10-26T22:57:22Z, recorded in #222.
The approval authorizes implementation, independent validation and accepted
integration into `develop`, NOT production activation, release or deployment.
#176 and MI #19 remain completed; this is a scoped follow-up, not a reopening.
Use explicit opt-in for exact independently trusted publication references, `/1` or `/2` versions,
fixed scope/source membership and reviewed full model/channel/configuration/effort
associations. Require explicit fresh-at-evaluation evidence for any positive new
use; unknown freshness is not fresh. Retain conflict alternatives without a silent
winner. A reported critical revocation withholds its targeted public facts for new
decisions immediately, even when the reporting observation is stale, pending owner
adjudication; it neither silently disables unrelated routes nor grants publisher
authority over private admission. Retractions must follow retained notice history.
No entitlement/billing inference, quality-rating changes, automatic calibration or
bootstrap replacement. Reject incompatible/malformed/failed publications without
changing local bootstrap or private policy. Retained old cuts support historical
replay only; new decisions recheck applicability/freshness/withdrawal and never
retroactively relabel old decisions. Production activation still requires separate
authorization and verified deployment inputs; no default setting is enabled here.
Supported fresh public input/output token allowances may conservatively intersect
known bootstrap ceilings for explicitly bound identities, not increase them or
fill unknown bootstrap guarantees. Missing required public evidence blocks only
those opted-in identities through the existing policy/admission boundaries. Exact
execution channels and supported independent effort controls must still match;
public facts cannot bypass administrator/client authorization or compatibility.

MI #19 is now closed with installed explicit-input interoperability at MI
`8f572c332db8290b5dad9e03f5b0f960271a8349`; that receipt does not prove real-source
positive admission or production activation. Kernel #55 adoption remains separate.
No MI/Kernel mutation, model inference, Daybreak, release or deployment is authorized.

## D-083: Owner backlog disposition — re-homing excluded `wontfix` requirements and correcting #183/#186 prerequisites (#228, 2026-10-27)

- **Status:** Accepted 2026-10-27 (direct owner directive 2026-10-27T21:19Z approving
  the 2026-10-27 read-only reconciliation; delivery issue #228).
- **Context:** The six historical issues #132, #139, #140, #141, #165 and #166 carry
  exact `wontfix` labels applied 2026-10-05 with no recorded rationale. A 2026-10-27
  evidence-based reconciliation against `develop` `4a182affa4775a4a38b47860ad7622a099c56c4a`
  found accepted requirements still assigned to those excluded issues, and #183/#186
  declaring prerequisites on excluded issues that `/loop` can never select. This
  decision records a **prospective correction**; it invents no retrospective reason
  for the 2026-10-05 labels, and all six issues remain open with their labels,
  original text and history unchanged.
- **Re-homing (old issue → new owner, stage, retained invariant):**

  | Excluded issue | Re-homed requirement | New owner | Stage | Retained invariant |
  | --- | --- | --- | --- | --- |
  | #139 | D-056 tier-B same-host container transport, persisted/validated CA trust, certificate lifecycle, origin migration | #224 | implementation | No plaintext LAN/WAN; whole-composed-listener exception with proven deployment-boundary enforcement; never `verify=false`/TOFU/bypass; TLS/CSRF/credential separation unweakened |
  | #140 | Producer-owned resource-state correctness: derived/discovered representation, honest availability/freshness, stable consistent consumer projection | #183 (scope integration) | implementation | No fabricated completeness or availability; durable restart-stable cursors, never manufactured from request-audit sequences or restart-local registry revisions |
  | #140 | Administrator-facing remainder (derived-resources display, honest counters, state-aware remediation, revoked-worker deletion, limits visibility) | #226 | implementation | Reuse existing UI/control plane; read-only derived resources; §6 client-integration UX already delivered under D-055/D-058 is not duplicated |
  | #141 | Composed Tier-2/Tier-3 harness and installed integration acceptance | #227 | downstream acceptance | D-056 pt 10 layered evidence; follows component implementations and artifacts; never an upstream prerequisite; live/owner gates stay separately authorized |
  | #165 | Cancellation/disconnect defects (chunk-branch cancel propagation, SSE header-write translation in Chat Completions and Responses, suspension-emission handling) | #225 (**P1**) | implementation | Ambiguous-outcome contract preserved; no retry of ambiguous execution; no duplicate cancellation effects |
  | #166 | None (test-infrastructure limitation only) | — | recorded | No successor absent a concrete CI failure or demonstrated product impact |
  | #132 | None beyond the above (children A–F delivered; program framing superseded by D-056) | — | — | — |

- **Dependency corrections:** native edges #183 → #140, #186 → #139 and #186 → #141
  were removed as stale or inverted; #227 now depends on #183 and #186, matching the
  canonical ordering (composed acceptance receives installed proof after component
  delivery). #183's producer surface includes the state correctness formerly gated on
  #140; #186's independently executable artifact/build work no longer waits on
  excluded issues. Current-facing documentation was updated to reference the active
  owners; historical decision text is not rewritten.
- **Consequences:** `/loop` selection is no longer frozen by excluded issues; the
  cancellation defects receive owner-declared P1 priority. This decision authorizes
  governance changes, successor registration and continued `/loop` delivery — it does
  NOT authorize production release, deployment, signing, live provider calls,
  weakened security guarantees or retirement of working functionality. A new
  read-only consumer identity or exposed network contract under #183 still requires
  explicit security authorization.

## D-084: Remove static model governance (#234, 2026-10-28)

- **Status:** Accepted by direct owner directive 2026-10-28; implementation in
  progress under #234. This decision does not assert that the migration is complete.
- **Decision:** Remove the repository-versioned model catalog, model policy and
  track registry, including family-inherited quality floors and workflow model
  assignments. Router selects and admits authorized executable resources using
  actual source discovery, adapter evidence, applicable trusted MI evidence and
  local policy. Kernel/harness owns task requirements and review/acceptance; MI
  owns public facts and provenance; Router does not assign agents or reviewers.
- **Supersession:** Supersedes D-082 and earlier decisions only insofar as they
  require permanent static bootstrap models, inherited family ratings, calibrated
  task profiles or rating-based routing. Historical decisions and their original
  evidence remain unchanged. Preserve exact identity, authorization, applicable
  evidence, conflict/withdrawal and immutable decision provenance; do not infer
  entitlement, capability, model quality or quota from names or discovery.
- **Migration:** Existing user policy and historical records must not be silently
  reinterpreted. Unsupported inputs require explicit, actionable refusal or a
  versioned migration; no fabricated equivalent rating or automatic expansion of
  an old track grant. Empty inventory must not manufacture recommendations.
- **Delivery:** #234 requires source-based positive and refusal tests, installed
  upgrade/package validation, full gates, and a fresh independent GPT-6.1 Sol High
  native review before authorized integration. No live inference, release,
  deployment or external-repository mutation is authorized by this decision.

## D-085: Standalone and Foundry deployment direction (#239, 2026-10-31)

The owner's 2026-11-11 decision for #224 supersedes the transport and
acceptance obligations below where they conflict with the supported single-host
Compose plaintext configuration. Native loopback HTTP and verified TLS for
advanced networked deployments remain supported; topology enforcement,
automatic certificate management and origin migration are not local
installation prerequisites. Historical evidence and review outcomes remain.

- **Status:** Owner-directed prospective architecture, subject to independent
  review and integration. This record does not retire #224's accepted Tier-B
  requirement or grant additional review capacity.
- **Context:** The owner directed that Router remain a complete standalone
  product and an independently deployable Foundry component. Foundry owns
  integrated installation, Compose, compatible versions and end-to-end
  acceptance, not routing or authorization. Router owns executable resources,
  capacity, routing, authorization, evidence admission, execution and provenance;
  MI owns public evidence and publication provenance; Kernel owns task intent,
  harness/workspace lifecycle and accepted outcomes; Console presents authorized
  state. No other product is a mandatory Router runtime dependency.
- **Transport:** Native loopback HTTP remains supported, including WSL and
  containers genuinely sharing a verified host loopback namespace. Ordinary
  bridge or multi-container deployments use authenticated verified TLS, as do
  LAN, VPN and cross-host connections. Network isolation and loopback port
  publication alone do not establish a non-routable plaintext boundary. The
  unprivileged container cannot continuously enforce host Docker/firewall state.
  Optional Docker Desktop host networking remains unverified. Secure issuance
  and renewal automation is a future goal, not an implemented claim.
- **Reconciliation:** D-056 Tier B and D-083 assigned #224 an accepted
  same-host plaintext mode with proven enforcement. It is unimplemented and
  unsafe under the tested isolation assumptions, and is not the owner-directed
  default. Formal retirement or amendment of that specific accepted obligation
  remains pending explicit owner disposition under #224's governing rules;
  this decision neither silently removes it nor authorizes implementation of
  a plaintext exception. #224 also retains outstanding certificate lifecycle,
  verified origin migration and applicable live acceptance. Its consumed
  review ordinals and narrow exceptional authority are not transferable.
- **Evidence:** #224 comments 20027, 20035 and 20057 record topology mutation,
  Docker Desktop and native WSL observations. Native WSL loopback access was
  observed; complete authenticated Windows execution and Docker Desktop host
  networking were not established. Host-header rejection of `localhost` on a
  `127.0.0.1` bind is a separate security-sensitive behavior, not relaxed here.

## D-086: Read-only observer access (#183, 2026-11-02)

- **Status:** Owner-authorized, bounded implementation; subject to independent
  review and integration. Supersedes D-083's prior external-access decision
  gate only for this observer scope. It does not establish Console/CLI
  conformance or browser/installed acceptance by downstream consumers.
- **Identity:** The administrator issues labeled, individually revocable
  observer keys through the existing client-key lifecycle. They are displayed
  once and stored hash-only with an explicit scope. Existing keys migrate as
  inference keys. Observer and inference access are disjoint; neither grants
  administrator or worker privileges. Each observer request checks live scope.
- **Contract:** Versioned bounded snapshot and replay reads use the existing
  listener and internal producer. A single explicit allowlist applies to current
  and historical state. Credentials, prompts, raw account/provider payloads,
  private audit content and unapproved operational identifiers are excluded.
  No reader triggers collection or inference. Cursor gaps and restart epochs
  require the existing explicit resynchronization behavior.
- **Transport:** Existing loopback/TLS rules remain unchanged; no new remote
  exposure, cross-origin access, stream transport, listener or service is
  authorized. A consumer must keep its key in a trusted server-side or otherwise
  separately accepted secure boundary, never browser localStorage.
- **Review:** Owner separately allowed preparation of one linked PR despite
  exhausted #183 review capacity solely to obtain its canonical identity. This
  does not authorize review #11, raise the effective maximum, alter D-069A,
  authorize integration, or reset the ten consumed ordinals. Any review beyond
  #10 requires direct owner authority for that exact PR and finite maximum.

## D-087: Browser-compatible administration referrer policy (#255, 2026-11-08)

- **Status:** Owner-authorized correction of the confirmed first-administrator
  browser defect; supersedes only the Web UI's documented `no-referrer` policy.
- **Evidence:** `ControlPlane.send_html()` emitted `no-referrer` while
  onboarding required one exact non-null `Origin`. The owner's Chrome HTML
  form POST had `Origin: null` and `Sec-Fetch-Site: same-origin`. Fetch's
  [append-request-Origin algorithm](https://fetch.spec.whatwg.org/#append-a-request-origin-header)
  and [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy#effect_on_the_origin_header)
  specify this interaction for non-CORS form submissions.
- **Decision:** Use `Referrer-Policy: same-origin` for administration HTML.
  Preserve exact origin verification, rejection of null/missing/duplicate or
  cross-origin origins, existing CSRF, claim issuance/expiry/atomic one-time
  consumption, passwords, sessions, CSP and other security headers. No new
  endpoint, JavaScript, browser exception or authentication mechanism.
- **Privacy:** Cross-origin `Referer` disclosure remains suppressed.
  Same-origin requests may now carry the source path/query to the same server;
  credentials and CSRF tokens must remain out of URLs and logs under D-044.
  Referrer metadata is not authentication or bootstrap authority.

## D-088: Test Evidence And CI Execution (Owner Direction, 2026-11-11)

- **Status:** Owner-directed repository validation policy. Supersedes the
  requirement for a routine full local gate before every commit or PR update;
  it does not reduce required acceptance, security, native-platform, release,
  review or exact-source evidence. Historical validation records are unchanged.
- **Decision:** Run focused change-relevant checks locally; run the complete
  required gate in canonical CI for the exact committed source or explicitly
  identified merge tree before integration. Run a local full gate when needed
  to diagnose failures or provide a required proof CI cannot produce. Do not
  represent a local substitute as a CI pass or waive a missing platform proof.
  Verify the CI checkout/tree, all required step results, and current HEAD/base;
  a status badge alone is insufficient. Independent review evaluates exact-run
  evidence and runs additional targeted checks when necessary, not a duplicate
  full gate by default.
- **Test design:** Avoid duplicate scenario executions unless the evidence
  boundary differs; retain all assertions when consolidating true duplicates.
  Define scenarios once where practical. Reuse artifacts only with verified
  identity and provenance; never share mutable test state except as the subject
  of a test. Prove process isolation before parallelizing. Any sharding must
  check complete, disjoint case identities, including parameters. Installed
  artifact tests verify origin in workers and representative child processes and
  keep separate clean-runtime dependency proof.
- **Evidence:** Measure wall-clock, phases, run/skip counts and runner conditions
  before and after optimizations. Mark unavailable native, security, external or
  failure-recovery evidence UNPROVED. Current workflow capabilities and gaps
  must be checked rather than inferred from this policy; this decision does not
  itself change CI, create an issue, or authorize release/deployment.

## D-089: Reasoning History By Default (#283, 2026-12-07)

- **Authority:** Adrian's direct owner decision in this conversation on
  2026-12-07 changes D-064. This records the decision, not a claim that every
  provider or client has been verified to support it.
- **Decision:** Preserve assistant `reasoning_content` in request history by
  default, without an operator or client opt-in, except for providers known not
  to support it. Supersede D-064's response-only request-history refusal, not its
  opaque output, privacy, bounded validation or no-silent-loss guarantees.
  Translate the normalized field to the provider's corresponding form where
  necessary. An unsupported or unrepresentable history must fail explicitly,
  never be discarded, merged into content, or cause an unauthorized route change.
- **Boundary:** Accept the supported field only on valid assistant messages;
  keep rejecting unknown fields and malformed shapes. Account for reasoning in
  applicable bounds and continuation identity. Generation defaults are separate
  from preserving reasoning already present. Evidence for each actual backend,
  including the Strata/Kilo tool round trip, must be reported honestly rather
  than inferred from this default policy.
