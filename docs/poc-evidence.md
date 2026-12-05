# Proof-of-concept evidence

This document distinguishes experimentally established facts from design
assumptions and future work. Historical usage values are evidence that the
mechanisms worked at one point; they are not current configuration or defaults.

## CONFIRMED

### OpenAI/Codex subscription capacity

Test environment:

```text
codex-cli 0.151.0-alpha.7.2
```

A Codex binary available under the VS Code ChatGPT extension was launched as:

```text
codex app-server
```

The successful JSONL interaction was:

```text
initialize
initialized notification (`method: "initialized"`)
account/rateLimits/read
```

The response included plan type and two quota windows with `usedPercent`,
`windowDurationMins` and `resetsAt`, plus a rate-limit-reached field. The observed
durations were:

```text
300 minutes   -> five-hour window
10080 minutes -> seven-day/weekly window
```

No model prompt or model request was required.

Representative redacted response shape observed in the PoC:

```json
{
  "rateLimits": {
    "limitId": "codex",
    "primary": {
      "usedPercent": 6,
      "windowDurationMins": 300,
      "resetsAt": 1788306212
    },
    "secondary": {
      "usedPercent": 52,
      "windowDurationMins": 10080,
      "resetsAt": 1788748064
    },
    "planType": "plus",
    "rateLimitReachedType": null
  }
}
```

The example timestamps and percentages are historical evidence only.

### 2026-09-03 M1 Codex collector reconnaissance

Read-only reconnaissance at 2026-09-03 supporting the OpenAI collector and
the narrow U-001 discovery decision. No credential value, account telemetry
value or raw protocol message text is recorded here; probe output was
filtered to structure (keys/types) before inspection.

Discovery facts (Linux host):

- the PoC binary is the VS Code **ChatGPT extension's** vendored codex:
  `~/.vscode-server/extensions/openai.chatgpt-<ext-version>-<platform>/bin/<platform-dir>/codex`
  (observed: extension `26.825.51511`, platform dir `linux-x86_64`,
  static ELF reporting `codex-cli 0.151.0-alpha.7.2`, identical to the PoC
  environment);
- a sibling `codex-package.json` carries `layoutVersion: 1`,
  `variant: "codex"`, `version: "<codex-cli version>"`, `target` and
  `entrypoint` — a validated, stable layout discriminator for discovery;
- `codex --version` is read-only and requires no authentication;
- no `codex` exists on this host's PATH, so PATH-based discovery is not
  evidenced.

App-server wire facts (structure-only probes; no model prompt issued):

- requests use the generated app-server framing (`{id, method, params}`);
  outbound frames omit `jsonrpc`. **Responses omit the `jsonrpc` echo** and
  carry `id` plus exactly one of `result`/`error`; tagged request IDs are
  strings or signed i64 integers;
- the `initialize` response arrives as the first stdout line (no banner) and
  its `result` is an object requiring string `userAgent`, `codexHome`,
  `platformFamily` and `platformOs` (validated but deliberately not consumed
  by the collector);
- matching error responses require a signed i64 integer `code` and string
  `message`;
  `error: null` or another malformed error value is protocol drift, and error
  text is never retained or surfaced;
- the server may emit notifications (carrying `method`, optional `params`
  and `emittedAtMs`) between responses; interleaving has no significance,
  so responses must be matched by request identity;
- `initialize` succeeded identically with empty capabilities,
  `experimentalApi`, and the extension's full capability set; the generated
  `initialized` notification form is used exactly and carries no `id` or
  `params`;
- during reconnaissance `account/rateLimits/read` returned a well-formed
  JSON-RPC **error** response (`code` `-32603`, free-text message not
  recorded) in every capability variant, consistent with an account/auth
  condition of the local app-server rather than a protocol defect; no
  successful live `result` was re-captured, so the 2026-09-01 PoC
  `rateLimits` shape above remains the validated success mapping, and
  error-response text must not be classified by the collector (it maps to
  `unknown` until failure shapes are captured);
- the extension's own webview derives `remainingPercent = 100 - usedPercent`
  from these responses, independently corroborating the used orientation of
  `usedPercent`.

Protocol schema facts (read-only serde string-table inspection of the
installed codex binary at tag `rust-v0.151.0-alpha.7.2`, cross-checked
against the review-confirmed generated schema; structure only, no message
text):

- the `account/rateLimits/read` result is the protocol's
  `GetAccountRateLimitsResponse` envelope. For adapter input deserialization,
  its JSON Schema **requires** only the `rateLimits` member;
  `rateLimitsByLimitId` (additional metered buckets keyed by limit id) and
  `rateLimitResetCredits` are nullable optional members and may be absent or
  explicitly null. The tagged Rust serializer does not skip these `Option`
  fields and the TypeScript shape requires both keys, so this is deserializer
  tolerance rather than a claim about the exact emitted success object; the
  normal tagged success processor emits the map;
- `rateLimits` is the protocol's `RateLimitSnapshot` with **nine** members:
  `limitId`, `limitName`, `primary`, `secondary`, `credits`,
  `individualLimit`, `spendControlReached`, `planType`,
  `rateLimitReachedType` (matches the extension's view model and the PoC
  subset; `RateLimitWindow` has required i32 `usedPercent` plus nullable i64
  `windowDurationMins`/`resetsAt`);
- `credits` is the evidenced `CreditsSnapshot`: required boolean `hasCredits`,
  required boolean `unlimited` and optional `balance` as a **string or null**
  (never a JSON number); `individualLimit` is the evidenced
  `SpendControlLimitSnapshot` with four required fields, string `limit`/`used`,
  integer `remainingPercent` and integer `resetsAt`; `spendControlReached` is
  a **boolean spend-control blocker**; `rateLimitResetCredits` is the reset-
  credit summary with integer `availableCount` and optional typed `credits`
  rows. Each row requires `id`, `resetType`, `status` and `grantedAt`;
  `expiresAt`, `title` and `description` are optional nullable fields.
  Exact generated-schema enum values are required. A valid reset-credit summary
  is supplemental telemetry; its presence or count does not represent current
  quota exhaustion or withhold current quota percentages. Missing or null
  `spendControlReached` is unavailable and is handled conservatively;
- the exact tagged `PlanType` enum retains (safe v2 grammar, verbatim):
  `free`, `go`, `plus`, `pro`, `prolite`, `team`, `business`, `edu`,
  `edu_plus`, `edu_pro`, `enterprise`, `ent26`,
  `enterprise_cbp_automation`, `enterprise_cbp_usage_based`,
  `self_serve_business_prolite`, `self_serve_business_usage_based` and
  `unknown` (the string tables show the `KnownPlan` variant run plus the
  `unknown` catch-all; `run` is **not** a plan member — its string
  occurrence belongs to an unrelated process context);
- `rateLimitReachedType` members observed: `rate_limit_reached`,
  `workspace_member_credits_depleted`,
  `workspace_owner_credits_depleted`,
  `workspace_owner_usage_limit_reached`,
  `workspace_member_usage_limit_reached` (the exact snake_case generated
  values; camelCase and arbitrary strings are not accepted);
- these string tables and the review-confirmed generated schema evidence
  the *shape*; they are not a live capture, and the adapter still fails
  closed on any shape outside this validated mapping.
- The generated-schema cross-check used the tagged upstream sources for
  [`GetAccountRateLimitsResponse`](https://github.com/openai/codex/blob/rust-v0.151.0-alpha.7.2/codex-rs/app-server-protocol/schema/json/v2/GetAccountRateLimitsResponse.json)
  and its referenced type definitions; this is evidence for the wire shape,
  not a permission to make live provider calls.

### 2026-09-05 current Codex schema compatibility evidence

The 2026-09-03 tagged evidence above is retained as the **previous validated
schema**. It describes the installed `codex-cli 0.151.0-alpha.7.2` shape and
the nine-member `RateLimitSnapshot`; it is not silently rewritten to represent
later upstream additions.

The current upstream `openai/codex` head inspected for this task is commit
`a7a4321593c77933c18f84ba9bd28eba095759d8`. The exact sources inspected were
the v2 `GetAccountRateLimitsResponse` JSON and TypeScript schemas,
`codex-rs/app-server/tests/suite/v2/rate_limits.rs`,
`codex-rs/backend-client/src/client/rate_limit_resets.rs`,
`codex-rs/backend-client/src/types.rs`,
`codex-rs/app-server/src/request_processors/account_processor.rs` and the TUI
rate-limit/banner handling. They define these current additions:

- the envelope has optional `ordinaryUsageAllowed` (boolean or null),
  `accountId` (string or null) and `rateLimitUpsell` (opaque JSON value or
  null), in addition to the existing rate-limit and reset-credit members;
- `RateLimitSnapshot` has optional `normalModelSlug` (string or null);
- backend `rate_limit.allowed` becomes `ordinaryUsageAllowed`, and the current
  TUI recovery predicate requires explicit permission plus no upsell, reached
  type or explicit spend-control blocker. Current source therefore supports
  missing/null `spendControlReached` only when ordinary permission is true;
  it does not support inferring permission from display percentages;
- `credits`, `individualLimit`, reached-type blockers and additional buckets
  remain conservative existing adapter states. Reset-credit telemetry remains
  supplemental. The adapter validates the new fields, discards account/banner/
  model metadata from v2 output, treats a non-null upsell as a blocker, and
  continues to fail closed on unknown structured fields.

The installed supported binary was also inspected without changing it:
`codex-cli 0.151.0-alpha.7.2` successfully generated its JSON schema into
temporary storage. That generated schema is the previous shape and does not
contain the four current additions above. The generated-schema result was
deleted after inspection.

One structure-only live read on 2026-09-05 reached the installed app-server but
returned a well-formed protocol error before a rate-limit result; no provider
payload or error text was retained. After the narrow parser compatibility fix,
the one allowed live acceptance retry returned the same normalized
`unknown`/`telemetry_unknown` result with no OpenAI windows. Z.ai remained
`ok` in both acceptance runs. No model prompt was issued and no personal quota
value was recorded.

### 2026-09-05 stale-managed-auth discriminator and live recovery evidence

The `-32603` error above was root-caused with one bounded structural
discriminator session against the installed `codex-cli 0.151.0-alpha.7.2`
app-server (no model request, no login, no credential inspection):

- after the normal handshake, one official `account/read` request with the
  installed version's documented `{"refreshToken": true}` params succeeded,
  with the account still visible;
- exactly one subsequent no-params `account/rateLimits/read` returned a real
  quota result (a `primary` window structurally present; `secondary`
  absent). Presence only — no values recorded;
- tagged source (`rust-v0.151.0-alpha.7.2`, matching the installed binary)
  confirms the mapping: the rate-limits handler answers `-32600` when auth is
  missing or not ChatGPT-backed and `-32603` (`internal_error`) only when its
  backend fetch fails after auth was found — and that path never refreshes
  tokens. A successful `account/read(refreshToken=true)` response does not
  itself expose the refresh outcome; the subsequent successful rate-limits
  read is the recovery oracle.

Classification: **stale managed auth confirmed** (the earlier terminal
`PROVIDER_BACKEND` classification is superseded). The owner approved the
bounded recovery as D-018; the generation/window compatibility rules built on
this evidence are D-019.

Post-implementation live acceptance (2026-09-05, sanitized structural facts
only):

- OpenAI live collection returned real normalized subscription windows
  (schema v2): one main weekly window plus one additional limit bucket with
  its own five-hour and weekly windows; reset instants were populated. The
  limit-bucket identifier is an account/workspace identity and is not
  recorded here;
- the same response is the legacy generation (envelope without
  `ordinaryUsageAllowed`) and carries blocker evidence: a present valid
  `CreditsSnapshot` on the main quota and a `null` `spendControlReached`
  inside the additional bucket. Under the conservative contract preserved by
  D-019, the snapshot honestly degrades to `unknown` with percentage pairs
  withheld (`percentage_unknown`) while the validated windows and reset
  facts are preserved. No window was synthesized;
- Z.ai remained `ok` in the same run (JSON status: exactly the two providers,
  schema v2). No model prompt was issued; no personal quota values were
  recorded.

**Remediation (2026-09-05, post-review).** The first acceptance interpretation
treated the credit snapshot and the bucket's unavailable spend-control signal
as blockers; bounded review established that this conflated supplemental
provider state with invalid quota evidence. D-019 was amended with the
principle that provider telemetry v2 does not yet expose must not invalidate
independently validated quota facts v2 can represent. After the remediation,
the one live acceptance run returned:

- OpenAI `status=ok` (schema v2) with three validated windows — the main
  weekly window plus the additional limit bucket's five-hour and weekly
  windows — all with present, usable percentage pairs and populated reset
  instants. Multiple buckets coexist; no missing window was synthesized; no
  credit, account or other supplemental value was exposed (the bucket
  identifier remains unrecorded);
- Z.ai `status=ok` in the same run.

Both the human-readable and JSON status surfaces were exercised; no model
prompt was issued and no personal quota values were recorded.

### Z.ai Coding Plan capacity

PoC environment included Kilo 7.5.6. Kilo reported a `Z.AI Coding Plan`
provider and stored authentication data at:

```text
~/.local/share/kilo/auth.json
```

The relevant provider identifier was `zai-coding-plan` with credential type
`api`. Using that existing credential, this read-only request succeeded:

```text
GET https://api.z.ai/api/monitor/usage/quota/limit
Authorization: <existing Z.ai credential>
```

It returned plan level, typed quota limits and utilization percentages. No model
prompt or model request was required.

The PoC summary recorded a partial shape (see "Historical M0 PoC shape" at the
end of this section). The authoritative current shape, re-verified on
2026-09-01, is below.

### 2026-09-01 M1 reconnaissance

Read-only reconnaissance of `GET https://api.z.ai/api/monitor/usage/quota/limit`
performed at `2026-09-01T22:49:51Z` confirmed the following. The credential was
used only in-process and never printed; the Authorization value was the stored
credential as-is (no `Bearer` prefix was required for a 200).

Envelope:

```json
{
  "code": 200,
  "msg": "Operation successful",
  "success": true,
  "data": {
    "level": "pro",
    "limits": [
      {
        "type": "TIME_LIMIT",
        "unit": 5,
        "number": 1,
        "usage": 1000,
        "currentValue": 0,
        "remaining": 1000,
        "percentage": 0,
        "nextResetTime": <epoch-ms>,
        "usageDetails": [
          {"modelCode": "<feature>", "usage": 0},
          {"modelCode": "<feature>", "usage": 0},
          {"modelCode": "<feature>", "usage": 0}
        ]
      },
      {
        "type": "TOKENS_LIMIT",
        "unit": 3,
        "number": 5,
        "percentage": <int 0-100>,
        "nextResetTime": <epoch-ms>
      },
      {
        "type": "TOKENS_LIMIT",
        "unit": 6,
        "number": 1,
        "percentage": <int 0-100>,
        "nextResetTime": <epoch-ms>
      }
    ]
  }
}
```

(The Kilo auth entry for this provider carries its credential under a `key`
field with `type="api"`; the credential value is intentionally never reproduced.)

Established facts:

- **Envelope.** `code` (int), `msg` (str), `success` (bool), `data` (object).
  `data.level` is the plan tier (`"pro"` observed). `data.limits` is an ordered
  array; array position carries no semantics.
- **Window kinds are carried by `type`.** `TOKENS_LIMIT` entries are
  token-quota windows; `TIME_LIMIT` is a different, non-token limit. The adapter
  must not read the `usageDetails.modelCode` entries (non-token per-feature
  counters) as model token quota.
- **Reset metadata.** Every window observed carries `nextResetTime`, a
  **13-digit epoch-millisecond** value (interpreting it as seconds overflows the
  representable date). The three windows reset at distinct instants: the
  `(unit=3, number=5)` entry ~1h after retrieval (five-hour cadence), the
  `(unit=6, number=1)` entry ~2d after (weekly cadence), and the `TIME_LIMIT`
  entry ~26d after. This independently corroborates the known-window cadences.
- **Percentage orientation — used (evidence-backed).** The `TIME_LIMIT` entry's
  counter triple was observed as `currentValue=0`, `remaining=1000`,
  `usage=1000` alongside `percentage=0`. Reading those as used / remaining /
  cap, `percentage=0` equals the used percentage and the remaining percentage
  is its complement (100%); the used% reading is the only self-consistent one.
  The M0 historical reading (98% "used", 2% remaining) agrees. A two-snapshot
  check (percentage moving with consumption) would fully confirm this and is
  listed under Future evidence.
- **Window discrimination.** A known window is one whose `(unit, number)`
  combination is in the validated set `{(3,5): five-hour tokens, (6,1): weekly
  tokens}`. Any other `(unit, number)`, or a `TOKENS_LIMIT` missing `unit` or
  `number`, is an **unknown window** and must be reported with unknown semantics
  — never guessed, and never defaulted to 0%/100% remaining.
- **Fields that distinguish known from unknown windows:** `type` (kind),
  `unit`, `number`, and `percentage`. `nextResetTime` presence is separate
  evidence and is not a window-identity marker by itself.
- **Fail-safe for unknown `(unit, number)`:** preserve the raw non-secret fields,
  mark the window `unknown` (semantics unresolved), and let the core apply the
  unknown-window policy; do not synthesize a known `kind`.

Historical M0 PoC shape (partial; pre-dates the re-verification):

```json
{
  "data": {
    "limits": [
      {"type": "TIME_LIMIT", "percentage": 0},
      {"type": "TOKENS_LIMIT", "unit": 3, "number": 5, "percentage": 2},
      {"type": "TOKENS_LIMIT", "unit": 6, "number": 1, "percentage": 98}
    ],
    "level": "pro"
  }
}
```

This M0 summary omitted `code`/`msg`/`success`, `nextResetTime`, and the
`TIME_LIMIT` counter fields later observed; treat it as a partial record, not
the current schema.

### Confirmed historical observation

At one test point the normalized interpretation was:

```text
OpenAI:
  five-hour used: 6%       (94% remaining)
  weekly used:   52%       (48% remaining)

Z.ai:
  five-hour used: 2%       (98% remaining)
  weekly used:   98%       (2% remaining)
```

This demonstrated why all active windows matter: the Z.ai short window looked
plentiful while the weekly capacity was critical.

### Security fact

The working mechanisms did not require browser-cookie inspection or a model
prompt. No actual credential value belongs in this repository, its history,
fixtures, logs or documentation.

### Claude Offline Feasibility (2026-10-24, #214)

**Scope:** Public docs/package metadata and synthetic fixtures only; no account,
credential store, installed CLI, model call, purchase or provider-setting change.
Official public npm registry metadata checked 2026-10-24 pins observed releases:

| Package | Version | SHA-512 SRI |
| --- | --- | --- |
| `@anthropic-ai/claude-code` | `2.1.310` | `sha512-EySpBwaocdU1nc9r7JH+GOlnMsbXc764d3HX7NL8fr7qqdxz2MiXI9hqf/rzeE/XgU23HHFltIqhb+Fq6G1CVw==` |
| `@anthropic-ai/claude-agent-sdk` | `0.3.310` | `sha512-fo+sr+9Ks73P001f6XKRQlyzfIBAJMgXArLUkH5Tu98NikRDZeGtFQVj23d5/hj2ijpFgzffrr4fHywY9qUkoQ==` |

Neither package was installed/executed/adopted as a dependency. Mutable docs were
retrieved on this date, not falsely attributed to an immutable package ABI.

| Official source (retrieved 2026-10-24) | Finding | Disposition |
| --- | --- | --- |
| [Claude-plan SDK support](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) | Says Pro/Max can use the SDK and share plan limits through managed auth | Candidate only, not proof of a permitted Router inference-only/billing path |
| [Legal/compliance](https://code.claude.com/docs/en/legal-and-compliance) | Restricts third-party OAuth subscription use unless expressly permitted | Conflict with an unqualified permissive SDK reading remains U-015; no token extraction/execution |
| [Statusline](https://code.claude.com/docs/en/statusline.md) | `rate_limits.five_hour`/`seven_day`: used-oriented numeric `used_percentage`, Unix-second `resets_at`; null/missing possible; separate `spend_limit` | Partial parser only; not token units, model scope, entitlement or remaining credits |
| Same statusline contract | No original quota timestamp; repeated/timer delivery is not a provider read; session/context token/cost fields are distinct | No production freshness/acquisition claim; file mtime/hook time cannot refresh quota |
| [CLI reference](https://code.claude.com/docs/en/cli-reference.md) | Non-prompt `auth status` distinguishes `claude.ai`, OAuth, API and third-party methods; model/effort/stream flags exist | No command run; labels/flags do not verify account, model/backend or billing |
| [Headless](https://code.claude.com/docs/en/headless.md) | `--bare` skips hooks/config/MCP but also subscription OAuth/keychain login; normal print mode loads project/user machinery | Neither API-key bare mode nor an ordinary coding process is silently substituted |
| CLI reference | `--max-budget-usd` is an estimate and can overshoot; fallback/helpers/tools are separate | Not hard no-PAYG, settlement, exhaustive usage or no-hidden-call proof |

| Surface | Identity/auth and I/O | Tools/lifecycle and supported boundary |
| --- | --- | --- |
| Native CLI/print | Managed auth, JSON/stream/model/effort flags documented; actual serving identity, plan/no-paid mode and enforced input/output caps unverified | Hooks/MCP/native tools may load; bare mode changes auth. No coding workspace/process grant; interrupt/cleanup/settlement unverified |
| Agent SDK | Pinned version/support article exist; account/model/rate-limit APIs do not override conflicting terms or prove total billing/hidden calls | No SDK dependency/adapter/helper adopted; stream/tool/interrupt mapping needs a separate evidenced contract |
| MCP/app-server-style bridge | Protocol availability is not subscription permission, original quota freshness or model/billing assurance | Unsupported; no renamed whole-agent wrapper or new native permissions |
| Statusline projection | Validated period/used orientation/reset units only; plan, quota units/scope and original observation provenance unknown | Pure zero-I/O partial parser, never healthy/selectable; synthetic fixture is not an account capture |

`tests/fixtures/claude-statusline/known-windows.json` is entirely synthetic.
Fractional percentages are withheld rather than rounded into v3; unknown buckets/
shape drift fail closed. Missing/stale/future/reset-crossed observations never
manufacture healthy quota. Known reset facts may remain partial while unproven
percentages are withheld. Account/session/path/auth/cost/raw text is not emitted
or logged; parser output grants no authority.

**Offline acceptance:** deterministic projection/refusal/serialization/no-echo/
no-I/O tests, with existing provider/public contracts unchanged.
**Live acceptance: DEFERRED:** permitted source, real plan/shared/model windows,
auth expiry, moving resets, original freshness/latency, billing/overflow/control,
enforced caps, hidden tools/calls, stream/interrupt/cleanup and serving identity
need separately authorized evidence. None is inferred from offline fixtures.

#### Current Official-Source Refresh (2026-12-03)

Public documentation and npm `latest` metadata only; no package was downloaded,
installed or executed, and no account, credential, prompt or inference was used.
The refreshed findings do not activate the partial parser or resolve U-015.

| Official source | Current evidence | Boundary |
| --- | --- | --- |
| [Claude-plan Agent SDK support](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan), displayed as updated 2026-10-30 | The June 15 update says Agent SDK, `claude -p` and third-party app usage still draw subscription limits. Its October 7 update says monthly API credits apply separately to API-key use through a linked Console organization. | Usage-limit descriptions do not establish third-party authorization or make an API-key path subscription-backed. |
| [Claude Code legal/compliance](https://code.claude.com/docs/en/legal-and-compliance) | Says a product hosting Claude Code must use the unmodified binary and, absent a separate agreement, commercial terms; end users authenticate with their own credentials and usage is billed directly to them. It also says developers may not offer Claude.ai login or route requests through subscription credentials on users' behalf, or collect/store/intermediate those credentials. It expressly preserves an end user's direct sign-in to the unmodified CLI, including when a platform hosts it. | The text distinguishes user-authenticated unmodified CLI hosting from third-party SDK/API mediation, but does not determine whether any specific Router deployment/auth boundary qualifies. No permissive legal conclusion is inferred. |
| [Consumer Terms](https://www.anthropic.com/legal/consumer-terms), effective 2025-10-08 | For individual consumers resident in the EEA or Switzerland, prohibits sharing account credentials and automated/non-human access except through an API key or where explicitly permitted. | Jurisdiction- and audience-limited terms; not a global interpretation or Router-specific permission. |
| [Claude Code status line](https://code.claude.com/docs/en/statusline.md) | The `rate_limits` object may be absent until the first API response; statusline scripts may also rerun on events/timers. | A timer rerun is not a new provider observation. The JSON still has no original quota-observation timestamp, so source freshness remains unproved. |
| [Claude Code authentication](https://code.claude.com/docs/en/authentication.md) | The docs describe API-key precedence over subscription OAuth, `/status` identification of the active credential, and `claude auth status --text` for sign-in expiry. | Configuration or CLI status alone does not establish actual entitlement, complete-path no-PAYG, or billing settlement. No command was run. |
| [Claude Code npm `latest`](https://registry.npmjs.org/%40anthropic-ai%2Fclaude-code/latest) | `2.1.334`, `sha512-yMCkuvXBNicF9La9cXZyo2J1Szz1tbiihk5Bu9bGf5+QkC+xvd7ECx5UEuHVFY/f8w+pVN90HRKyWYtyMZuHRw==`. | Registry metadata snapshot only; `latest` is mutable, package ABI/runtime behavior is not established, and the package is not adopted. |
| [Agent SDK npm `latest`](https://registry.npmjs.org/%40anthropic-ai%2Fclaude-agent-sdk/latest) | `0.3.334`, `sha512-UfSIpsNBCW4f0/Fs4ibHrPGXEtV3IBjBlovWixYglr2I6l6VT3dl/5Dhz4Kb2xcslLTuSfgmoZf8tkV3UzC34Q==`. | Registry metadata snapshot only; `latest` is mutable, package ABI/runtime behavior is not established, and the package is not adopted. |

The support article's subscription-usage description and the legal page's limits
on third-party OAuth/intermediation leave the applicable boundary unresolved. The
unmodified CLI/user-auth carve-out is not evidence that Router may collect or
proxy credentials, and does not change the separate account, model, freshness,
billing, tool, cancellation or live-acceptance gates above.

**Verbatim source excerpts captured 2026-12-03:**

- Support article page date: "October 30, 2026." June 15 update: "Claude Agent SDK, claude -p, and third-party app usage still draw from your subscription limits."
- Support article, October 7 update: "Claude Max, Ultra, and Team plans now include monthly API credits." They cover the SDK and `claude -p` when run with an API key "from your linked Claude Console organization." For plan sign-in, "the Claude Agent SDK and claude -p still draw from your subscription limits."
- [Legal/compliance](https://code.claude.com/docs/en/legal-and-compliance): "Customers may not pay for, resell, or intermediate Claude usage on their end users' behalf." Product hosting "requires agreeing to our Commercial Terms of Service." "Each end user must authenticate with their own Anthropic API key, Claude subscription plan credentials, or 3P inference provider credential" and "That usage is billed directly to the end user." The same page requires the binary remain unmodified and says end-user sign-in to that binary may use their own subscription, including on a hosted platform.
- [Consumer Terms](https://www.anthropic.com/legal/consumer-terms): page metadata says "Effective Oct 8, 2025." The applicability sentence is "These Terms apply to you if you are a consumer who is resident in the European Economic Area or Switzerland." It says "You may not share your Account login information, Anthropic API key, or Account credentials with anyone else" and prohibits access by automated or non-human means except via API key or where explicitly permitted.
- Status line: "The `rate_limits` object is only present for claude.ai Pro, Max, and Ultra subscribers, or behind a Claude apps gateway with spend limits, and only after the first API response." Timer updates may run when a window in the data "your script last received reaches its `resets_at` time"; that trigger does not itself fetch a new provider observation.
- Authentication: "In non-interactive mode (`-p`), the key is always used when present." The docs also say `/status` marks which credential is in use and `claude auth status --text` reports the claude.ai sign-in end range.

Legal/compliance, status-line and authentication pages exposed no publication or
effective date in the retrieved content; 2026-12-03 is their retrieval date, not
an inferred update date. The status-line schema exposes usage percentage and
reset time but no original observation timestamp.

The following minimal fields were transcribed from the public npm registry's
`latest` responses on 2026-12-03. No tarball was downloaded:

```json
{
  "name": "@anthropic-ai/claude-code",
  "version": "2.1.334",
  "dist": {
    "tarball": "https://registry.npmjs.org/@anthropic-ai/claude-code/-/claude-code-2.1.334.tgz",
    "integrity": "sha512-yMCkuvXBNicF9La9cXZyo2J1Szz1tbiihk5Bu9bGf5+QkC+xvd7ECx5UEuHVFY/f8w+pVN90HRKyWYtyMZuHRw=="
  }
}
```

```json
{
  "name": "@anthropic-ai/claude-agent-sdk",
  "version": "0.3.334",
  "dist": {
    "tarball": "https://registry.npmjs.org/@anthropic-ai/claude-agent-sdk/-/claude-agent-sdk-0.3.334.tgz",
    "integrity": "sha512-UfSIpsNBCW4f0/Fs4ibHrPGXEtV3IBjBlovWixYglr2I6l6VT3dl/5Dhz4Kb2xcslLTuSfgmoZf8tkV3UzC34Q=="
  }
}
```

### Responses Subset Source Proof (2026-10-25, #181)

This is source-shaped/synthetic protocol evidence, not an installed SDK/harness,
live account, source capability, physical identity, billing or deployment receipt.
No external package was installed/imported/executed or adopted as a dependency.
No real prompt, credential or private export was used. Exact Router/test HEAD and
module/test blobs belong to this delivery's canonical review/validation record;
`responses_surface_version: 1` identifies this independent bounded wire contract.

| Source | Exact version/revision | Selected evidence |
| --- | --- | --- |
| Official `openai/openai-python` | 3.37.0, `718aee979a9c334d37302aeff21cee6cbff4d43c` | Generated `types/responses/response_create_params.py`, `response_input_param.py`, `response.py`, reasoning/text/function/output/content/error event types, `_models.py` and `_base_client.py` |
| Selected `BerriAI/litellm` code | 1.108.0, `dddbaa803d6e9fcc862ea7a5412f771cb1ae040e` | `responses/litellm_completion_transformation/{transformation,streaming_iterator,session_handler}.py`; function-result/reasoning-preservation/stream negative tests |
| Existing Router semantics | baseline `c38c8ae5390e27b9bfb9ae210b76d6efa89a2d36`, D-079 and D-064 | Canonical message/tool/capability request, current single coordinator/registry/admission/continuation/adapter/audit primitives; no new ranker or harness actor |

Selected base license blobs: OpenAI
`cbb5bb26e40dd13a02c7874298f70b9d68bab57e` (MIT), LiteLLM
`3bfef5bae9b48c334acf426d5b7f21bc1913aab9` (MIT; enterprise code not selected).
No foreign implementation is copied or substantially adapted: field-level wire
facts are mapped by original code through owned validators. Apache-2.0 remains.

**ADOPT before BUILD:** whole LiteLLM/runtime/dependency is unnecessary and rejected.
The selected translator's `_ensure_tool_results_have_corresponding_tool_calls` /
`_reconstruct_tool_call_from_tools` repair absent lineage with inferred calls and
empty arguments (1735-1814); `transform_chat_completion_response_to_responses_api_response`
uses zero missing token/cache/reasoning counts (3610-3699); developer-to-system,
drop-parameter, summary and stored-session helpers have provider/lifecycle semantics
not owned by this gateway. Direct port would violate strict refusal/role/unknown/
Kernel lifecycle rules. Reuse owned semantic code, not its permissive repairs.

| Exact combination / dimension | Cell | Evidence and consequence |
| --- | --- | --- |
| Owned stdlib HTTP fixture -> Responses surface1 -> `synthetic-http` 1.2.3 / synthetic `glm-5.3 high` or `gpt-5.6-luna` fixture catalog | PASS, synthetic only | Real loopback JSON/SSE/auth/admission/adapter/audit path and bounded codec tests; no live model/provider claim |
| Official SDK3.37.0 request/output/event source -> owned fixture JSON | PARTIAL, source matched | Exact supported wire members/types inspected and exercised with original producer-shaped fixtures; SDK runtime not installed/executed, so runtime integration remains UNKNOWN |
| Explicit roles/single text, complete functions/results/call IDs, effort, actual ceiling and structured format -> shared semantics | PASS, synthetic supported subset | Preserve all representable fields/order; no guessed tool lineage, flattening, effort-from-variant or bound-context repair |
| Normalized text/opaque reasoning/functions/finish/error -> Responses SSE events | PASS, synthetic supported subset | Real sequence/item identity and actual terminal outcome; reasoning_text not guessed summary, incomplete/cancelled function arguments not marked done; disconnect/mapping failure uses existing cancellation |
| Existing composed worker protocol4 / real Codex adapter / shared fake App Server -> default Responses client functions | PASS, deterministic fake backend only | Verified-TLS real coordinator/worker/adapter path, suspension and opaque call_id/result delivery, one thread/start and turn/start through both JSON and SSE legs; not a real Codex/account or physical-model receipt |
| Production loopback Ollama adapter / shared translation core / synthetic HTTP SSE -> Responses stream consumer | PASS, deterministic fake endpoint only | Provider fragments flush as complete function calls after the finish marker; original call ID/arguments, monotone events and actual terminal framing survive. Late text/reasoning, duplicate finish, conflicting outcomes and false argument completion remain refused; no real Ollama/whole-worker acceptance claimed |
| Explicit parallel generation control -> current native Codex adapter | UNSUPPORTED, before turn | Explicit controls are retained and refused with zero turn/start; an omitted wire permission does not inject this control or block the supported serial continuation path |
| Strict function-schema demand -> current native Codex adapter | UNSUPPORTED, before thread/turn | Native declarations have no evidenced strict control/equivalent guarantee; Responses and Chat strict:true refuse instead of discarding it. Supported false/omitted native controls remain; the HTTP wire mapping retains true for capable sources, not an attestation of arbitrary provider enforcement |
| Actual accounting -> full standard ResponseUsage | PARTIAL | Aggregate facts/source retained; cache/cache-write/reasoning detail absent in IR, so usage=null, never manufactured zero/paid cost |
| SDK3.37.0 `_base_client.py:936-959` retry behavior | PARTIAL, source matched | Explicit x-should-retry:false is honored before 408/409/429/5xx retries in source; other clients/live runtime unknown, no universal retry suppression promise |
| Stored response/conversation/previous ID/background, hosted tools, phase, multimodal/multipart, native reasoning replay or unimplemented parameters | UNSUPPORTED | Typed refusal before inference, not a fake successful Chat conversion or invented state |
| Old worker/channel with missing tools/results/reasoning/limits support | Existing PARTIAL/UNSUPPORTED/UNKNOWN cells preserved | Normalization does not promote channel capability; current core refuses required unsupported features before dispatch |
| Installed Kernel/Codex/generic harness and actual source/backend/physical model versions | UNKNOWN | Requires separately authorized exact-version real-harness receipts; source-shaped tests are not that proof |
| Anthropic Messages ingress | UNSUPPORTED | No Messages listener/parser/compatibility promise introduced; #214's passive statusline parser is not subscription execution |

Notable source constraints: current official assistant phase must survive follow-up
for relevant models, but current owned IR has no phase; non-null phase refuses.
Opaque reasoning output has a distinct official `reasoning_text` content/event
shape; no native summary/encrypted-state/replay inference is made. Tool argument
completion is not tool execution. Responses' default stored state is not silently
changed: callers must explicitly request store=false. The parser uses finite UTF-8
JSON and safe errors, retaining no second persistent input or raw diagnostics.

Actual fake-source cancellation/loss/unknown-usage tests prove only the declared
transport/core boundary. Native settlement, hidden calls, complete task cost,
source identity and real consumer acceptance stay unknown where not evidenced.
D-081 retains D-080/#181's ordinary independent correctness/security acceptance
and supersedes its per-PR Daybreak requirement with the final project release audit;
historical outcomes and the #174/#185-specific exception are not rewritten or reused.

Post-initial-review corrections retain the same subset contract: JSON-schema
envelopes validate actual required name/object-schema and optional types before
dispatch, not through provider failure; large known final text/reasoning suffixes
are split into bounded deltas without losing content or defeating aggregate caps.
Configured-key reflection tests use only conspicuously synthetic keys and confirm
rejection in metadata names/values/tool descriptions before any adapter call;
unconfigured public labels remain valid. No actual credential was inspected.
Required function choices without declarations and forced undeclared names refuse
before JSON/SSE dispatch; composed native fake-backend tests verify zero turn/start.

## ASSUMED / NOT YET VALIDATED

- The OpenAI app-server fields and method will remain compatible with a future
  collector version.
- A robust Codex binary discovery strategy can support installations beyond
  the tested VS Code extension layout. Narrowly resolved for M1 (U-001,
  2026-09-03): `~/.vscode/extensions` and `~/.vscode-server/extensions`
  `openai.chatgpt-*` installations with `codex-package.json` layout 1 are
  supported; every other source and any minimum/maximum codex version policy
  remain unvalidated.
- Z.ai's `(unit, number)` mapping and endpoint schema will remain compatible.
  The 2026-09-01 reconnaissance confirms the current mapping (`3/5` five-hour,
  `6/1` weekly) and `nextResetTime` (epoch-ms) as currently observed, but it is
  provider-specific evidence, not a permanent contract.
- Z.ai reset metadata semantics are now captured in a fully redacted fixture
  (`tests/fixtures/zai-coding-plan/`); only the current epoch-ms `nextResetTime`
  is treated as a normalized reset time.
- Kilo auth layout and provider identifier remain stable across releases.
- The `TIME_LIMIT` counter triple (`usage`/`currentValue`/`remaining`) is
  stable and its used/remaining reading is correct; only the used-orientation
  reading is relied on.
- Provider terms permit this continued read-only personal use; this should be
  checked before public release and maintained as providers evolve.

Assumptions must not be described as supported behavior in user-facing output.

## FUTURE EVIDENCE NEEDED

- A minimal redacted raw fixture for a successful **OpenAI** response is now
  derived from the PoC shape (`tests/fixtures/openai-codex-appserver/`);
  a re-captured live success confirmation is still desirable because the
  2026-09-03 probes could not complete a live read (see the reconnaissance
  section).
- Failure captures still needed for **OpenAI**: auth required, rate limit
  reached, malformed JSON, missing windows and app-server protocol mismatch.
  Fixture-based shapes for these exist (synthetic); live wire captures do
  not (the **Z.ai** auth-failed, missing-window, unknown-unit and
  schema-changed shapes already exist as fixtures).
- A second-snapshot **Z.ai** check that `percentage` moves with consumption,
  fully confirming used-orientation.
- Z.ai redirect behavior under an authorization-bearing response (the 2026-09-01
  reconnaissance observed no redirect; no cross-host redirect with Authorization
  was exercised).
- Supported Codex binary discovery and compatibility matrix: the VS Code
  extension layout is now evidenced and implemented; discovery beyond those
  roots (PATH/npm installs, other editors) and a codex version matrix
  remain open under U-001.
- Freshness/refresh behavior and latency measurements.
- Security review of provider terms and any public redistribution implications.
