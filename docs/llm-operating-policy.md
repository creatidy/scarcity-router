# LLM Operating Policy

## Current D-069A Amendment (2026-10-20)

This current notice supersedes conflicting later historical #212 references in this
document. All #1-20 for #212/PR #213 are consumed; #20 approval applies only to
`1dcb4a08d9d57d02ed67bf8e7f7d15275c5b3ecf`, cleanup `cddcac0d7a475c32eb2d8ad942b4f004c1ea1256`
was separately owner-accepted, and `121ee3fe33b74dc38b2401d22e7aa6df1b124bc9` integrated
the PR and closed #212. No #20 reuse, #21 or transfer.

D-069A remains default ten; only verified direct owner evidence and exact canonical
scope can admit #210/PR #211 at maximum11. Nine prior outcomes remain unchanged; #10
is ordinary, #11 is owner-manual security only after #10 passes, and #12 is prohibited.
The Router-only manual Codex backend-identity limit is narrow: if the official path
cannot independently expose backend identity, use `RUNTIME_UNOBSERVABLE` only after
official binary/provenance, actual requested-model dispatch, native session/turn/input/
output, context/tool audit, exact refs, structured APPROVE and no blockers are verified.
Never infer `RUNTIME_VERIFIED` from UI/configuration/self-report. Mismatch/substitution
is FAIL; other missing proof keeps the gate open. No automatic Daybreak, skipped review,
generic identity weakening, or cross-delivery transfer.

The allocation and Codex-path records above are historical assurance, not
prospective PR gates. D-081 supersedes their mandatory per-PR Daybreak timing and
fixed future reviewer path; it does not upgrade historical provenance or relax
identity honesty. The current security/release contract is below.

## Purpose

This document is the authoritative human-readable policy for multi-model work
performed around Scarcity Router. It governs role assignment, task routing,
authoring, review, evidence handling, durable progress, provenance and
bounded recovery. It does not expand the active selector catalog.

D-084 removes the static model-policy and catalog artifacts. Development model
assignment belongs to the authorized harness and owner, not Router product
configuration. Earlier calibration documents and decisions are historical.

## Core principles

- Keep model capability, task requirements, runtime capacity and user policy as
  separate concepts.
- Choose the least costly or least scarce model that is fully capable of the
  task, but never sacrifice a required capability merely to save quota.
- Capability minima and hard constraints must all pass. Quota never changes a
  capability rating, and availability is not capability.
- Model classes are non-exclusive archetypes, not rankings. Class membership
  does not establish selector eligibility.
- Execution generalists are capable professional workers, not
  mechanical-only or low-capability models. Escalate because of difficulty,
  not task size, prestige or file count.
- Translation and multilingual quality are first-class concerns.
- Recommendation-only mode recommends models and bounded alternatives,
  without model calls. The optional gateway executes authorized calls;
  neither mode executes autonomous fallback workflows.

## Stable capability archetypes

The provider-independent archetypes remain:

- `EXECUTION_GENERALIST`
- `ORCHESTRATION_SYNTHESIS`
- `DEEP_TECHNICAL_REASONER`
- `SCIENTIFIC_METHODOLOGICAL_SPECIALIST`
- `TRANSLATION_EDITORIAL_SPECIALIST`

These are descriptive lenses for task fit. The selector still resolves explicit
task requirements, filters hard constraints, requires every capability minimum,
evaluates applicable capacity and policy, ranks sufficient candidates and
explains the result. It never chooses directly from an archetype.

## Current reference model mapping

These are the owner's dated operating references, not catalog entries or
capability ratings:

### GPT-5.6 Luna / OpenAI / max

Primary roles are `PROGRAM_ORCHESTRATOR`, `ORCHESTRATION_SYNTHESIS` and
`EDITORIAL_AUTHOR`. It is also a general non-specialist execution fallback and
the execution fallback when the preferred execution model is unavailable. It
fits orchestration, long-context synthesis, authoring, editorial restructuring,
ordinary repository work, mechanical evidence preparation and QA.

### GPT-6 Astra / OpenAI / low

The role-assignment reference specialist is `SCIENTIFIC_METHODOLOGICAL_SPECIALIST`,
`DEEP_TECHNICAL_REASONER` and `SEMANTIC_FIGURE_REVIEWER`. It fits
scientific/methodological review, expert evidence adjudication, difficult
cross-document reasoning, difficult technical reasoning, semantic scientific
figure review and final whole-project expert review. Its default approved
reasoning effort is `low`; low effort is an effort setting, not a low
capability rating.

The older reference assignment did not make Astra selector-eligible. The
current catalog v5 does contain Astra Low under D-053's reviewed,
lower-confidence track floor; that is not the stronger conditional specialist
calibration. Actual eligibility comes from the active catalog/requirements/
capacity, never from this role metadata. See `docs/model-calibration.md`.

### GPT-5.6 Sol / OpenAI / high

The primary role is `TRANSLATION_EDITORIAL_SPECIALIST` and
`PL_TRANSLATION_EDITOR`. Sol is an authorized alternate for
`SCIENTIFIC_METHODOLOGICAL_SPECIALIST`, including an independent second
opinion, targeted scientific confirmation and continuity with Sol-reviewed
artifacts. A second specialist review is not automatic for every Astra review.

### GLM-5.3-Flash / Z.ai / max

The primary role is `EXECUTION_GENERALIST` and
`ROUTINE_EXECUTION_WORKER`. It fits coding, repository operations, extraction,
evidence preparation, tests, QA, normal debugging, routine implementation and
high-throughput technical work. It is not a mechanical-only or low-capability
model.

### GLM-5.3 / Z.ai / max

The primary role is `DEEP_TECHNICAL_REASONER`. Use it when Flash lacks
reasoning margin or the task is intrinsically difficult. Escalation is caused
by difficulty, not by size.

## Task routing

Task routing is role- and requirement-driven. A role assignment is a useful
starting reference; it does not override the active task profile, hard
constraints, capability minima, capacity applicability or user reservations.

The active selector remains the least-scarce-sufficient implementation. Current
artifacts are catalog v5 / policy v9, including the reviewed D-053 Astra Low
track floor. D-032's v2 configurations and calibration are historical records,
not today's complete eligible set. Reference operating assignment and active
selector eligibility are different layers: an Astra reference assignment does
not confer capability, but the admitted catalog entry can be recommended when
the actual requirement, applicability, policy and capacity gates pass. The
lower-confidence floor is not the older proposed specialist calibration.

## Implementation vs judgment

For consequential work, select the smallest workflow that provides the needed
confidence. A useful pattern is:

```text
execution/preparation
-> authoring where needed
-> independent specialist review for consequential judgment
-> finite mechanical remediation
-> narrow specialist recheck of the meaningful delta
-> translation after source verification
-> final mechanical QA
```

This is a pattern, not an unconditional eight-stage workflow. Purely
mechanical work does not automatically require specialist review. The selected
workflow must have explicit stop conditions and a finite budget.

## Review independence

Consequential review uses a distinct session from the author or implementer.
A different model family is useful when it materially improves independence,
but is not mandatory in every case. A second complete specialist review is not
the default. Use one only when uncertainty remains, evidence conflicts, the
consequence is unusually high or independent confirmation materially increases
confidence.

Freeze immutable reviewed HEAD/base and serialize implementation/review/remediation.
For an owner-authorized `/loop` or `/finish-pr`, the orchestrator starts a fresh
user-visible ordinary Kilo reviewer through native session management and collects
its result through native session communication/retrieval. User visibility does not
require the owner to start the session or relay prompts/results. Independence is
conversational, not filesystem-based: the reviewer may use the same repository,
checkout, Git object database, tools and runtime. A separate worktree, checkout,
container or sandbox is optional only for a demonstrated technical need, such as
concurrent source mutation.

Provide only the task/scope, acceptance, exact Git refs, relevant contracts and source
instructions. Never transfer implementation history/reasoning, private deliberations
or a desired verdict. Keep the source frozen throughout the read-only review. Native
Kilo session start is visible and permitted; no script/subprocess, Task/subagent,
background job, Make/CI/hook, HTTP inference or generated wrapper may launch a model.
No silent substitute/fallback. No persistent local packet/source/transcript or renamed
receipt hierarchy. Native session records and canonical metadata preserve actual
identity/scope/results without claiming OS isolation or backend identity from
UI/self-report. Credentials remain outside context. Only a genuinely unsupported
native session/result capability after bounded recovery leaves an exact pending gate.
A default maximum of 10 invocations per issue delivery
includes initial, COMMENT, invalidated reviews and corrected retries. The completed
#212/PR #213 maximum20 exception and consumed #1-20 remain historical under D-077,
not a pending handoff or transferable allocation. Use legitimate native owner
records, never an agent transcription as original evidence or an old hash as proof
of local availability. Verify source and canonical scope/currentness before each
reservation. D-069A permits a greater finite maximum only after the primary verifies the
direct owner source, exact canonical repository/issue/linked-PR identity, scope and
cap, and confirms the policy is already integrated in freshly fetched `develop`. An
unmerged branch cannot authorize its own exception; stale, missing or mismatched
evidence leaves the default 10 active. Record minimal ordinals/outcomes/refs canonically
before imminent authorized visible review/handoff; no local file is a prerequisite.
Reentry/phase/
process/model/session changes never reset them. Every HEAD/base change requires a new
counted review. Missing or ambiguous recovery is BLOCKED. Implementation never
self-approves or resumes a reviewer. Standalone review is read-only. Standalone
finish returns `READY_TO_MERGE` only when all ordinary correctness/security gates
pass, including security-critical work. It never merges. Only an explicit owner
`/loop` may proceed through canonical Forgejo PR merge into develop, verified
integrated acceptance and issue
closure, then fresh selection. Review independence does not expand scope.

## Review verdict threshold and bounded execution

Block for consequences, not labels. `REQUEST_CHANGES` is reserved for a confirmed
violation of a binding requirement or a material regression/risk in a supported
scenario. Every blocker identifies the exact requirement/behavior, triggering
condition, frozen-source evidence, practical consequence and smallest sufficient
remediation. P0/P1 security and data-integrity defects remain blocking; a P2 label
alone does not make an issue blocking. A separate reproduction or test matrix is
unnecessary when the code path and existing tests already establish the consequence.
Do not block on out-of-contract combinations or optional checks.

`findings` contains blocking issues only. Optional style, pattern, test-coverage or
defense-in-depth ideas use the separate `suggestions` field. Suggestions do not change
the verdict, require remediation or consume another review. An exact-scope `APPROVE`
may include suggestions while keeping blocking `findings` and material `limitations`
empty. The author verifies findings against code and acceptance, groups a shared
cause and chooses the smallest sufficient fix; suggestions are not applied
automatically. If the author disagrees with a finding, record the concise
code/requirement evidence. Never dispatch a second review on the same HEAD/base merely
to obtain a different verdict; a new review needs a material source or evidence change
and remaining owner authority.

`COMMENT` is a completed review that names an unresolved material scope/evidence gap;
optional missing checks and tool failures are not code findings. A native session that
never returns a valid final JSON is an orchestrator `NO_RESULT`, not `COMMENT` or
approval, and consumes its reserved ordinal.

Each native reviewer session is bounded to 60 minutes or 60 read-only source/Git/
Forgejo inspection calls, whichever comes first. The reviewer tracks changed-path/hunk
coverage and does not repeat a successful read of the same ref/path without a new
material question or a truncated result. The orchestrator starts one deadline wakeup;
it collects an earlier terminal result or, at the deadline, checks once and stops a
still-busy session. Do not chain short busy polls, automatically restart, silently
substitute or spend another ordinal without a changed diagnosis and remaining
authority. A scope/time ceiling is not permission to approve an incomplete review.
If the native session is stopped with no result, preserve the exact unfinished gate as
`NO_RESULT` and require fresh owner authority before any review beyond the existing
finite cap. The existing per-delivery 10/default and exact verified owner exceptions
remain unchanged; the session budget does not increase a review-count cap.

## UX is a mandatory review dimension (D-053, #121)

Every review — independent review, remediation verification, PR review — must
explicitly answer `UX impact: none` or assess the user-facing consequences of the
change. The standalone reviewer JSON records this in its required `ux_impact` field.
For a user-facing change the reviewer inspects, at minimum: the first-run
experience; the normal happy path; the recovery/error path; the
upgrade/model-change path; whether technical IDs are exposed unnecessarily;
whether configuration can be discovered automatically; whether errors tell the
user what to do; whether security friction is necessary and understandable;
whether the change adds repeated manual work; and whether the user can
understand current system state. A material UX regression is
`REQUEST_CHANGES` even when the implementation is technically correct. This
is deliberately not a bureaucracy: no separate UX review phase or UX checklist
artifact is required beyond the explicit review-result field.

## Continuous PR Security and Final Project Audit (D-081)

Adrian's direct owner decision of 2026-10-25T18:46:24Z applies immediately to
Scarcity Router repository development only. It supersedes D-053 point 9's
mandatory per-PR Daybreak requirement and related prospective gates, including
fixed alias/direct-Codex handoffs. It does not rewrite historical review results,
consumed ordinals or other projects' policies. D-078 is unchanged.

Every consequential PR requires independent correctness review including
applicable security assessment. Security-critical changes require rigorous ordinary
independent review using a sufficiently capable model, covering the complete frozen
PR and material threat boundaries, not merely its last correction. P0/P1 defects,
unresolved material security findings and data-integrity risks block merge and are
never deferred to the final audit. Exact approval, empty findings, honest limitations,
validation, currentness, source integrity and UX assessment remain mandatory.
Here `findings` means blocking findings; optional suggestions are separate and do not
block an otherwise valid APPROVE.

Daybreak is not a PR merge gate. Individual security-sensitive PRs do not wait for
Daybreak. The authorized `/loop` integrates ordinary-accepted current PRs into
`develop` without another routine owner confirmation. Standalone finish still
cannot merge. PR #209 remains owner-paused with its unresolved review16 SQLite
transition race; the policy neither resumes it nor waives that finding.

### Final Release-Candidate Audit

At the end of development, before the first production release, require one
comprehensive independent project-level Daybreak audit of one frozen release-candidate revision.
It covers the complete integrated product, not a collection of PR approvals:

- Authentication, credentials and authorization.
- Provider routing and exact execution identity.
- Gateway protocol boundaries and tool handling.
- SQLite persistence, migrations and concurrency.
- Worker and native-agent execution boundaries.
- Secrets, logs and diagnostics.
- Network exposure and TLS.
- Recovery, failure handling and data integrity.
- Significant security findings from prior PR reviews, including their remediation.
- Relevant integration and deployment assumptions, with unproved live/platform scope explicit.

Record the exact candidate SHA, reviewed scope, current threat/deployment assumptions,
actual reviewer/program/execution provenance, verdict, findings and limitations in
canonical release evidence. Audit findings must be corrected and verified before release;
a changed candidate cannot reuse stale audit approval. Re-freeze the corrected
candidate and obtain verification covering corrections and affected integrated
security properties before accepting that final revision. Ordinary PR reviews
cannot substitute for the project audit. Missing access, incomplete coverage or
unresolved findings leave the release gate open, not ordinary development blocked.
This is a documented human-controlled release acceptance gate, not an automatic CI check.

Official evidence checked 2026-10-25:

- [Daybreak guide](https://developers.openai.com/api/docs/guides/daybreak) documents
  `access_programs.cyber` on the upstream Responses API. The prerequisites are
  organization approval, project setup and access to both the program and model.
  Program values and eligibility are model-specific; a request selects within approved
  access, never grants it. Check actual response/program/model evidence where available.
  The guide's current Markdown distinguishes Blue request treatment from required
  approval: GPT-6.1 Sol/Astra use `daybreak_blue` but require Red approval and project access.
  This is dated evidence, not a fixed future model assignment.
- The [older model page](https://developers.openai.com/api/docs/models/gpt-daybreak-blue-latest)'s
  [Markdown representation](https://developers.openai.com/api/docs/models/gpt-daybreak-blue-latest.md)
  explicitly marks the alias deprecated and directs users to an available current cyber model.
  At audit time determine the actual available model, program, access level and execution mechanism
  from then-current official evidence and authorized account/project access; do not hardcode a future reviewer alias.
- A Codex subscription does not establish Daybreak API access, and program enablement
  for this account is not verified. A selected program is not effective security-review acceptance:
  require actual complete review and verified remediation, not a dispatch flag or successful request.
- Router's bounded `/v1/responses` subset does not support `access_programs` and is
  not equivalent to all upstream Responses parameters or an audit execution path.
  This policy adds no parameter passthrough, provider routing or orchestration.

Preserve authentic independent context/tool/execution provenance and distinguish
requested, dispatched and observable runtime identity. Never infer `RUNTIME_VERIFIED`
from a UI, selected program or model self-report. Historical Router-only Codex
`RUNTIME_UNOBSERVABLE` acceptance is not generic approval for a future mechanism;
document its actual observability and any genuine unresolved assurance requirement.
No automatic Daybreak or silent substitute may close this release gate.
No Daybreak execution, credentials, provisioning, release, deployment or promotion to main
is authorized by D-081; the release owner verifies access and authorizes that future
audit separately. No new audit framework, receipt hierarchy or recurring PR handoff is required.

## Evidence work

**LLM OUTPUT IS NEVER EVIDENCE.** Models may locate, extract, organize, build
candidate evidence packets and identify contradictions. Candidate evidence is
not adjudicated support.

Keep these roles separate:

- `EVIDENCE_PREPARATION` extracts candidate sources and builds a ledger.
- `SCIENTIFIC_METHODOLOGICAL_REVIEW` decides whether the evidence actually
  supports the claim and whether the method is correct.

An execution worker must not silently transform `candidate source` into
`source supports claim` unless adjudication is explicitly within its assigned
expert role. A specialist recheck should cover only a scientifically
meaningful delta when the source has not materially changed.

## Incremental durable work

Large artifacts and analyses are produced in bounded units:

```text
bounded unit
-> inspect
-> extract/reason
-> durable write/checkpoint
-> validate
-> next unit
```

The first durable write should happen early. Do not require a model to hold a
whole analysis in context before writing an artifact, checkpoint or commit.

## Durable state

Before assuming an interrupted or stalled task failed, inspect:

- actual model output;
- observable runtime metadata;
- filesystem and worktree state;
- commits and uncommitted changes; and
- durable artifacts and validation checkpoints.

Durable repository and artifact state outrank session UI state. A dispatch is
not proof of completion, and a hanging session card is not proof of failure.

## Model provenance and attestation

Execution governance uses these states:

- `REQUESTED`: the controller requested a provider/model/variant/effort
  assignment.
- `DISPATCH_VERIFIED`: machine-visible dispatch configuration matches the
  requested assignment.
- `RUNTIME_VERIFIED`: generated-turn or runtime metadata independently confirms
  the required assignment.
- `RUNTIME_UNOBSERVABLE`: runtime identity cannot be independently observed;
  this is not automatically failure.
- `FAIL`: observed runtime identity conflicts with the required model-bound
  assignment.

Do not infer runtime identity from a prompt, task title, UI label alone or model
self-report. Historical provenance is immutable; changing today's assignment
does not rewrite historical records.

Recommendation-only mode does not execute. The optional gateway does execute
authorized provider calls, but its dispatch audit is not runtime identity
attestation. Kernel/harness owns task-level binding/evidence; Router reports
what its adapter can actually prove (#179/#181). No new `SelectionDecision`
field is introduced by this governance correction.

## Shared-System and Evidence Discipline

Follow D-068 and `docs/architecture.md#creatidy-system-alignment`: Agreed,
Verified, Proposed clarification and To prove are distinct. Repository/artifact
state outranks issue labels/UI status; integrated, proposed PR, deployment and
live evidence must not be conflated. Fresh review covers the whole frozen
base/HEAD and registered gap matrix, including UX, completeness and absence
of unauthorized assumptions. A substantive verdict for a SHA is separate
from Forgejo COMMENT/APPROVED state. If actual model dispatch is unobservable,
record RUNTIME_UNOBSERVABLE, not a guessed model from a title/self-report.

Known proof-dependent product work remains registered (#173's G01-G13
matrix); development review/remediation here is not a Router product review
loop. Kernel owns work/harness/workspace/outcome lifecycle. No reviewer model
name or today's dispatch becomes permanent product architecture.

## Retry / anti-loop policy

Retries are finite. A retry requires a concrete diagnosis or a materially
changed strategy. Progress means new durable state, such as an artifact,
meaningful commit, advanced gate, new concrete blocker or validated checkpoint.
Do not repeat identical failures.

General non-delivery defaults remain one initial review, one remediation and
narrow verification. Repository command
delivery uses D-069's scoped override, not those generic round counts: the default
ceiling is 10 whole-PR reviews. The final direct D-077 owner amendment separately sets
a one-time maximum of 20 for #212/PR #213 only; for every other delivery, D-069A's exact
canonical owner exception can set a greater finite ceiling for one named issue/linked
PR after integration and fresh verification. Never exceed the effective maximum or
patch without capacity for a fresh review.
Command delivery follows [the shared technical-recovery contract](../.kilo/rules/35-technical-recovery.md)
under D-070: distinguish engineering blockers from genuine owner decisions and
review findings from infrastructure failure or unresolved judgment. Diagnose and
automatically attempt the minimum sufficient authorized changed environment/strategy,
including secret-safe synthetic environments, ephemeral containers/checkouts, locked
dependencies and pinned public source inspection. Ordinary reviewer sessions use
native Kilo dispatch/result retrieval and the existing checkout where safe; do not
turn a separate worktree or owner-mediated handoff into a prerequisite. No automatic
model failover or hidden script is permitted. Docker isolation is not product dependency
adoption. No permission/model-bound gate is weakened. At most three materially different recovery attempts per obstacle and
120 minutes of technical recovery per delivery (or an existing smaller budget) persist
alongside all review ordinals. Session/model changes alone never justify retries.
At the bound, exact current APPROVE may advance; actionable blockers yield STOP_REVISE,
an exhausted reviewer session without a final JSON yields NO_RESULT/BLOCKED, exhausted
technical paths/budget or external dependencies without an authorized
workaround yield BLOCKED, and genuine owner decisions stop the entire `/loop` as
STOP_AND_ASK. Record its five decision fields before asking; never ask artificial
questions about execution trivia. Material scope/complexity commitments remain owner decisions.

## Review/remediation convergence

General non-delivery findings remain `MERGE_BLOCKER` or `DEFER`, with one
mechanical remediation and narrow verification. Command delivery uses the Router
verdict contract APPROVE/REQUEST_CHANGES/COMMENT, with blocking findings separate
from nonblocking suggestions; severity alone never determines materiality. In-scope
remediation receives a fresh complete PR review within the persistent ceiling. Genuine architecture/scope
decisions stop rather than widening authority. A moving HEAD/base invalidates
the result; valid exact approval requires empty blocking findings, required validation,
clean checkout and fresh canonical state.

Review effort is subordinate to delivering Scarcity Router. Mandatory inspection
covers acceptance/applicable owner decisions, the complete byte-verified compact
Git diff (`--unified=3`) and Git-derived changed-source ranges plus immediate
context, not unrelated unchanged file bodies. Retrieve the complete diff once and
maintain an in-session changed-path/hunk checklist. Repeat a read only for a new
material question or a truncated result; do not re-fetch identical sources to gain
confidence by repetition. Keep full sources and other contracts available as optional
actual source references. Reviewers deepen inspection where a material dependency/
security question requires it; unread optional material alone does not justify COMMENT.
Block only confirmed requirement violations or material risks with a supported trigger
and practical consequence. Do not seek speculative requirements or unlimited
procedural completeness, and never convert genuine material uncertainty or incomplete
coverage into APPROVE.

Retained deterministic offline auditors security-check all supplied calls, even
from assistant messages discarded by the pinned Kilo conversion. They are not live
harness connectors or required review machinery; fixtures use cleaned OS temp space.
Only model-visible evidence counts toward the final verdict's mandatory coverage;
pinned conversion drops most errored assistant messages, retains meaningful
`MessageAbortedError` messages and clears compacted tool results. Qualifying later
rereads restore coverage. Preserve terminal/model/context/permission checks and
fail closed when visibility is genuinely unverifiable, without reconstructing a
new context engine. The completed D-077/#212 review history remains in the decision
log and canonical records; no historical outcome or budget is reset. Default ten
elsewhere and `/loop`-only integration remain; no transfer or authority from
unintegrated D-069A. The cleanup policy prohibits scripted/invisible development model
execution, including synthetic preflight model calls. Offline synthetic responses,
Git/hash/static/build tools remain allowed. No `.review-evidence-*` directory or
replacement hierarchy may be created or required. Historical source bytes removed
at the owner's direction are unavailable; canonical metadata is not reconstructed
original authority. No fresh owner input is needed merely to rebuild obsolete files.

## Operational UX and compatibility review

Review of a material refactor, redesign or generalization additionally
assesses operational compatibility. The reviewer asks: what was the actual
working operator journey before this change, what is it after the change, and
which operational properties changed? Verify that the change did not silently
add manual work; that an interactive/browser assumption did not replace a
working headless path, or vice versa, without authority; that authentication
and credential boundaries did not change accidentally; that network,
filesystem and process assumptions were not lost during abstraction; and that
environment-sensitive behavior has appropriate real-environment evidence.

Synthetic tests prove the behavior of the synthetic boundary they exercise.
They do not by themselves prove an environment-dependent workflow. When
acceptance materially depends on an external runtime, authentication flow,
network topology, filesystem behavior, process supervisor, hardware or a
comparable environment property, obtain bounded evidence from the relevant
real environment or leave that acceptance gate explicitly OPEN. Do not
fabricate closure from passing synthetic E2E tests.

Environment observations collected during review are evidence for that
change; they become durable repository assumptions only through an explicit
product/architecture/deployment decision. A material unapproved regression in
an existing operator path is `CHANGES_REQUESTED`.

## Completed work stays completed

Do not redo a passed gate, adjudicated claim, confirmed remediation, accepted
translation or validated build unless the underlying source materially changed
or a later gate identifies a concrete regression. A fresh session or model is
not a reason to repeat completed work.

## Scarcity and availability

Scarcity is evaluated only after hard constraints and capability sufficiency,
over every applicable capacity scope and relevant quota window. Unknown
applicability remains explicit. Prefer the least scarce sufficient candidate,
but never use availability to compensate for a capability deficit. Reservations
protect scarce capacity without declaring a capable model intrinsically weak.

## Reasoning-effort policy

Reasoning effort is a routing parameter. Use the lowest reasoning effort that
reliably satisfies the task. Escalate effort only when a bounded attempt shows
insufficient reasoning margin, the problem demonstrates unresolved difficulty,
or there is evidence that additional depth is likely to materially help.

Do not escalate merely because a task is important, large, expensive or
prestigious. The current reference default for GPT-6 Astra is `low`.

D-032 implements effort-aware ranking among explicitly calibrated catalog
configurations, not arbitrary dynamic effort generation. The selector compares
known capacity, scarcity penalty, capability margin, lowest configured effort,
preference and identity in that order after all eligibility gates. Effort comes
from the catalog field, never from opaque variants. Current capability vectors
and eligible configurations come from catalog v5 / policy v9, including the
subsequent reviewed corrections; this documentation does not alter them.
Historically D-032 introduced policy content v6 when
`reasoning_effort_policy.selector_support` changed from `not_implemented` to
`calibrated_configurations`. The model-policy schema remains v1 while current
content is policy_version 9. Task profiles, profile minima and dated reference
assignments are not changed by this alignment.

## Concurrency

Prefer a small ready queue. Parallelize only genuinely independent lanes whose
state cannot collide. Do not maximize agent count or use concurrency as a
substitute for durable checkpoints and bounded orchestration.

## Durable role names and assignment layer

Stable role IDs are model-independent:

```text
PROGRAM_ORCHESTRATOR
ROUTINE_EXECUTION_WORKER
EDITORIAL_AUTHOR
DEEP_EXECUTION_WORKER
SCIENTIFIC_REVIEWER
SEMANTIC_FIGURE_REVIEWER
PL_TRANSLATION_EDITOR
```

These historical role labels are not Router model assignments or routing input.

## Project-specific overrides

The reusable generic operating principle is that local inference may be used
when it is stable and sufficient and disabled when it is unstable. Scarcity
Router's stricter D-017 override excluded local inference entirely; D-040
(2026-09-19) supersedes D-017: local inference, including Ollama, returns as
an execution resource of the optional execution gateway (server-direct HTTP
when network-accessible, worker-bridged when localhost-only), and the D-017
operational-instability rationale remains a design input for isolation,
health handling and honest unknown states. No local model is in the active
catalog today; executable resources enter only through the execution-gateway
module issues with evidence.

D-069 governs repository-command review bounds independently of any model-policy
artifact. D-084 removes the former static selector profiles and ratings.
Immutable review objects and serialized phases remain mandatory. Only the sole
primary context of an explicit owner `/loop` has the narrowly checked PR merge
and completed-issue closure authority. Never direct-push develop, touch main,
release/deploy, mutate other repositories or use Scarcity Router for model
selection, execution, orchestration, telemetry or operation of this loop.
No second controller, daemon, scheduler or database is authorized. D-070 permits
bounded temporary worktrees/evidence checkouts, one designated delivery checkout and
one mutator, preserving unrelated work and exact frozen read-only review.
Security-critical work retains rigorous ordinary independent security assessment;
D-081 moves the comprehensive Daybreak audit to the final production-release gate.

## Failure handling

Before rerouting or restarting, ask: **did the model fail, or did the
execution harness fail?** Inspect durable output, runtime evidence, disk state,
Git state and artifacts first. Then choose exactly one bounded response:

- recover existing output;
- retry with a changed strategy;
- route to another capable model; or
- stop with a concrete blocker.

Never reflexively restart from zero.

## Current practical routing

The current dated reference assignments are:

```text
PROGRAM_ORCHESTRATOR -> GPT-5.6 Luna / OpenAI / max
ROUTINE_EXECUTION_WORKER -> GLM-5.3-Flash / Z.ai / max; Luna fallback
EDITORIAL_AUTHOR -> GPT-5.6 Luna / OpenAI / max
DEEP_EXECUTION_WORKER -> GPT-6 Astra / OpenAI / low reference; GLM-5.3 / Z.ai / max alternate
SCIENTIFIC_REVIEWER -> GPT-6 Astra / OpenAI / low reference; GPT-5.6 Sol / OpenAI / high alternate
SEMANTIC_FIGURE_REVIEWER -> GPT-6 Astra / OpenAI / low reference; GPT-5.6 Sol / OpenAI / high alternate
PL_TRANSLATION_EDITOR -> GPT-5.6 Sol / OpenAI / high; GPT-6 Astra / OpenAI / low alternate
```

These references are not a promise that every named model is currently
available or selector-eligible.

## Scarcity Router product boundary

Scarcity Router is two-mode (D-040). In the default recommendation-only mode
it reads normalized subscription capacity, evaluates task requirements and
user policy, and recommends a model with ranked alternatives and an
explanation; it does not proxy prompts or execute models. The optional
execution gateway (explicit deployment; decisions D-040 through D-045, see
[`docs/architecture.md`](architecture.md)) may receive prompts and execute or
proxy model traffic to authorized resources. Forbidden in both modes:
autonomous fallback execution, inspecting repositories for clients,
issue-to-PR orchestration, repository management, generic agent workflow
frameworks, general task schedulers, benefit-consuming actions and executing
client-supplied tools; repositories and client-side tools remain controlled
by the client. REST, MCP and any future dashboard must call the same
authoritative core; they must not introduce execution or role-assignment
logic of their own.
