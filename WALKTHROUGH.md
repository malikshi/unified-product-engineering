# Walkthrough: Shipping a Real Feature End-to-End in Command Code

This walkthrough follows a realistic production change from first prompt to verified release inside the **Command Code** harness (`cmd` on Linux/WSL/macOS, `cmdc` on Windows), showing exact terminal commands, prompts, sub-agent briefs, handoff reports, fresh independent review, triage, and release-gate sign-off.

> **Using Claude Code, Grok Build, Codex, OpenCode, Capy, or `fx` instead?** Every step below is identical—only the `--target` flag, the invocation syntax, and (on Capy) where subagents come from change (see [Section 8: Running This Same Walkthrough in the Other 6 Harnesses](#8-running-this-same-walkthrough-in-the-other-6-harnesses)).

---

## Scenario

You maintain **PulseGate**, a Next.js + Supabase + Clerk multi-tenant SaaS app already live on branch `origin/pulsegate-prod`.

**Goal:** Ship **Org-Scoped API Keys & Usage Threshold Alerts**:
- Org admins can create, label, view masked prefixes, and revoke API keys scoped strictly to their organization.
- When an org hits 80% or 100% of its monthly quota, PulseGate sends **exactly one** idempotent alert email with a one-click unsubscribe link.
- The UI must feel fast, stable, and mistake-proof under real traffic.

---

## Step 0 — Install Into Command Code & Wire `AGENTS.md`

From your project root (`/workspace/pulsegate`):

```bash
git clone https://github.com/malikshi/unified-product-engineering.git /tmp/unified-product-engineering
python3 /tmp/unified-product-engineering/scripts/install_single_harness.py \
  --target commandcode \
  --scope project \
  --project-dir . \
  --model-top opus \
  --model-mid sonnet \
  --model-fast haiku \
  --emit-agents-snippet
```

This creates **1 skill slot** and **13 native Command Code sub-agents** (all 3 model tiers wired):

```text
.commandcode/
├── skills/
│   └── unified-product-engineering/
│       ├── SKILL.md                     # Lean master router
│       ├── workflows/                   # Pipelines, handoff contract, multi-tier panels, harness matrix
│       ├── scripts/                     # worktree_manager.py, prepare_review_subject.py, ...
│       └── modules/                     # 39 modules loaded strictly on demand
└── agents/
    ├── product-coordinator.md           # top / high — primary adjudicator & ops owner
    ├── product-strategist.md            # top / high — strategy synthesis
    ├── research-scout.md                # fast / low — parallel read/web source gatherer
    ├── app-builder.md                   # mid / medium — scoped worktree builder
    ├── test-verifier.md                 # mid / medium — truthful tests & docs
    ├── harness-maintainer.md            # mid / medium — AGENTS.md, hooks, handover, retro
    ├── work-editor.md                   # fast / low — prose & microcopy humanizer
    ├── independent-reviewer.md          # top / high, read-only (adversarial lens)
    ├── independent-reviewer-mid.md      # mid / medium, read-only (flow/contract lens)
    ├── independent-reviewer-fast.md     # fast / low, read-only (surface/craft lens)
    ├── security-perf-auditor.md         # top / high, read-only (deep threat/perf)
    ├── security-perf-auditor-mid.md     # mid / medium, read-only (routes/queries)
    └── security-perf-auditor-fast.md    # fast / low, read-only (pattern sweep)
```

Verify the install and append the printed router snippet to `AGENTS.md`:

```bash
python3 .commandcode/skills/unified-product-engineering/scripts/validate_unified.py
# Expected: OK: 1 lean SKILL.md (...), 8 canonical agents, 3 workflow guides, 39 modules routed & verified...
```

Now launch Command Code in your repo:

```bash
cmd          # Linux / WSL / macOS
# or: cmdc   # Windows PowerShell / Terminal
```

---

## Step 1 — Orient With `start-here` (Explicit-Only)

Inside Command Code, start by grounding the coordinator against git and existing docs:

```text
/unified-product-engineering start-here
We want to add org-scoped API keys and 80%/100% quota alert emails to PulseGate.
Check where the repo stands and lay out the plan.
```

**What `product-coordinator` does:**
1. Loads `modules/product/start-here/MODULE.md` only (other 38 modules stay unloaded).
2. Runs `git rev-parse --show-prefix`, `git fetch`, `git status`, and reads `AGENTS.md`, `docs/architecture.md`, and `docs/permissions.md`.
3. Identifies this as an agreed multi-surface feature touching **DB/RLS**, **Multi-Tenant Auth**, **Transactional Email**, and **UI Screens** → selects **Pipeline B (Staged / Parallel Path)** from `workflows/execution-pipelines.md`.
4. Proposes splitting the build into two non-overlapping worktrees:
   - **Track A (Backend):** Supabase migration + deny-all RLS, server-only key hashing/verification, org-admin RBAC route handlers, idempotent outbox quota alert email.
   - **Track B (Frontend):** Settings → API Keys screen built with the repo's design tokens, optimistic revoke with undo grace window, and 7-state coverage specimen.

You approve the 2-track plan.

---

## Step 2 — Convert UX Vibes Into Verifiable Specs (`product-craft`)

Suppose you tell Command Code:

```text
Make the API keys page feel really snappy and safe so admins don't accidentally break prod.
```

Instead of passing "snappy and safe" to `app-builder`, `product-coordinator` loads `modules/product/product-craft/MODULE.md` and translates your intent into **5 measurable acceptance criteria** inside the Task Brief:

1. **`perceived latency` + `Doherty threshold`:** Creating/revoking a key shows visible feedback in `< 100ms` and completes in `< 400ms` (with content-shaped `skeleton screen` on initial load).
2. **`poka-yoke` + `undo over confirm`:** Key secret is shown once with a one-click Copy button; revoking a *test/non-production* key uses a **5-second Undo toast**, while revoking a *live* key requires typing the key's label prefix (`poka-yoke`).
3. **`CLS < 0.1` + `tabular numerals` + `stable identity`:** Usage counters (`4,120 / 5,000`) use `font-variant-numeric: tabular-nums`; status badges occupy a fixed slot so rows never jump.
4. **`frequency-gated motion` + `reduced motion`:** Zero animation on copying/toggling rows; modal enter uses `cubic-bezier(0.23, 1, 0.32, 1)` (`150ms`) and degrades to fade under `prefers-reduced-motion`.
5. **`complete state coverage` + `idempotency`:** All 7 states (`empty`, `loading`, `partial`, `error`, `no permission`, `offline`, `expired`) render cleanly; double-clicking **Create API key** or retrying a quota webhook never creates duplicate keys or duplicate emails.

---

## Step 3 — Parallel Worktree Builds With `app-builder`

`product-coordinator` creates two isolated git worktrees so two `app-builder` sub-agents never collide in one working tree:

```bash
WT=.commandcode/skills/unified-product-engineering/scripts/worktree_manager.py
python3 "$WT" create --repo . --name stage-keys-backend --base HEAD
python3 "$WT" create --repo . --name stage-keys-ui --base HEAD
```

Command Code dispatches two `app-builder` sub-agents (running on `--model-mid` with `reasoningEffort: medium`) using the structured `Task Brief` from `workflows/handoff-contract.md`:

```markdown
### Task Brief (Track A — Backend)
- **Goal & Why:** Implement org-scoped API keys (create/list/revoke) and 80%/100% quota alert email outbox for PulseGate admins.
- **Target Agent & Tier:** `app-builder` (`mid`)
- **Workspace:** `../pulsegate-stage-keys-backend` (branch: `wt/stage-keys-backend`, base HEAD: `a1b2c3d`)
- **Modules to Load First:**
  - `modules/app-stack/saas-authorization/MODULE.md`
  - `modules/app-stack/supabase-production/MODULE.md`
  - `modules/app-stack/transactional-email/MODULE.md`
- **Behavioral Acceptance Criteria:**
  1. `idempotency`: `Idempotency-Key` header prevents duplicate key creation; unique constraint `(org_id, period_key, threshold)` prevents duplicate quota alert emails.
  2. `graceful degradation`: Email provider timeout leaves outbox row queued with capped exponential `backoff with jitter`, never failing the user's API request.
- **Binding Constraints & Known Traps:**
  - Store SHA-256 hash + 8-char display prefix only; never persist raw secret.
  - Deny-all RLS on `org_api_keys` and `email_outbox`; derive `org_id` exclusively from verified Clerk session—never request body.
  - Do NOT run `supabase db push` or push git branches; write the migration SQL and list the exact operator command for `product-coordinator`.
- **Scope Boundary:** `supabase/migrations/*`, `src/server/api-keys/*`, `src/app/api/org/api-keys/*`, `src/server/email/quota-alert.ts`. Do not touch `src/components/*`.
- **Proof Required:** Unit + integration tests covering cross-tenant denial (Org B cannot list/revoke Org A's key), idempotent creation, and outbox deduplication.
```

Track B receives an analogous brief loading `modules/app-stack/ui-design/MODULE.md` and `modules/product/product-craft/MODULE.md` scoped strictly to `src/app/(dashboard)/settings/api-keys/*` and `src/components/api-keys/*`.

**What Track A returns (compact `Handoff Report`):**

```markdown
### Handoff Report
- **Status:** `DONE`
- **Checkout:** HEAD `f8e7d6c` | dirty: `no` | worktree: `../pulsegate-stage-keys-backend`
- **Files Changed:**
  - `supabase/migrations/20261204153000_org_api_keys_and_outbox.sql` — tables, deny-all RLS, idempotency unique index
  - `src/server/api-keys/service.ts` — SHA-256 key generation, prefix masking, org-scoped CRUD
  - `src/app/api/org/api-keys/route.ts` — POST/GET handlers with Clerk `orgId` + `org:admin` check
  - `src/app/api/org/api-keys/[id]/route.ts` — DELETE revoke handler
  - `src/server/email/quota-alert.ts` — transactional outbox enqueue + one-click unsubscribe token
  - `tests/api-keys.integration.test.ts` — 11 tests (authz matrix, idempotency, outbox dedupe)
- **Commands Actually Run:**
  - `npm run typecheck` → exit `0`
  - `npm test -- tests/api-keys.integration.test.ts` → exit `0` (11 passed, 0 skipped)
- **Deferred Operator Commands (for Coordinator):**
  - `supabase db push --linked` (development DB first, then prod at release gate)
- **Risks, Traps & Open Decisions:**
  - `DELETE /api/org/api-keys/[id]` currently hard-revokes immediately; confirm whether soft-revoke (`revoked_at` + 5s undo window) is needed for non-prod keys to match Track B's Undo toast.
```

**Notice how the structured handoff caught a real seam:** Track A flagged the soft-revoke vs hard-revoke alignment before merge!

`product-coordinator` checks file overlap before merging:

```bash
python3 "$WT" overlap --repo . --base HEAD --ref-a wt/stage-keys-backend --ref-b wt/stage-keys-ui
# Output: OVERLAP=0 (exit 0)
```

`product-coordinator` merges both branches into the integration branch, adds the 5s undo cancel path on non-prod keys cleanly, removes the temporary worktrees safely (protecting any linked `node_modules`), and applies the dev migration itself:

```bash
python3 "$WT" remove --repo . --path ../pulsegate-stage-keys-backend
python3 "$WT" remove --repo . --path ../pulsegate-stage-keys-ui
```

---

## Step 4 — Truthful Verification & Docs Sync (`test-verifier`)

Next, `product-coordinator` dispatches `test-verifier` (`modules/ai-shipping/test-harness/MODULE.md`, `derive-tests`, `document-app`):
- Adds a browser test verifying all 7 UI states, `CLS < 0.1`, `tabular-nums`, Undo cancel flow, and double-click `idempotency`.
- Updates `docs/permissions.md`, `docs/flows.md`, and `docs/tests.md` so documentation matches implemented routes.

Then **`product-coordinator` re-runs the full gate directly on disk** (never copying a sub-agent's claim):

```bash
npm run typecheck && npm run lint && npm test && npm run build
# exit 0 — 94 passed, 0 failed, 0 skipped
```

---

## Step 5 — Fresh 3-Tier Independent Review Panel (`top` + `mid` + `fast` -> Main-Model Verification)

Before pushing to any deploying branch, `product-coordinator` freezes the commit and runs the mechanical panel builder **outside the repository**:

```bash
mkdir -p /tmp/review-001
# Coordinator writes neutral 5-part brief (product, git range, usage model & serious harms,
# "what would block or break this release?", ranked output format — ZERO priming or hints)
# to /tmp/review-001/brief.md

PREP=.commandcode/skills/unified-product-engineering/scripts/prepare_review_subject.py
python3 "$PREP" \
  --brief /tmp/review-001/brief.md \
  --cwd . \
  --subject origin/pulsegate-prod..HEAD \
  --out-dir /tmp/review-001 \
  --panel
```

Script output:
```text
SUBJECT=/tmp/review-001/subject.md
PROMPT=/tmp/review-001/reviewer-prompt.md
PROMPT_TOP=/tmp/review-001/reviewer-prompt-top.md
PROMPT_MID=/tmp/review-001/reviewer-prompt-mid.md
PROMPT_FAST=/tmp/review-001/reviewer-prompt-fast.md
HEAD=9c4e2a1f8b7d
BUDGET commits=5 files=14 +612/-18 chars=21480 dirty=False untracked=0
```

Command Code spawns **all 3 strictly read-only reviewers in parallel** in brand-new empty contexts (none sees the builder thread or the other reviewers' outputs):
- `independent-reviewer` (`top` / high) ← `/tmp/review-001/reviewer-prompt-top.md` → saved to `round-top.md`
- `independent-reviewer-mid` (`mid` / medium) ← `/tmp/review-001/reviewer-prompt-mid.md` → saved to `round-mid.md`
- `independent-reviewer-fast` (`fast` / low) ← `/tmp/review-001/reviewer-prompt-fast.md` → saved to `round-fast.md`

`product-coordinator` verifies all 3 reports and generates the synthesis sheet:

```bash
python3 "$PREP" --verify-panel /tmp/review-001
# OK: 3-tier panel verified (top=2410c, mid=1890c, fast=1120c; consensus_files=2, minority_files=2).
# SYNTHESIS=/tmp/review-001/panel-synthesis.md
```

### Main-Model Verification & Refutation of Round 1 Panel Findings

`product-coordinator` (`top`) inspects **every** consensus AND minority finding directly on disk:

1. **`INTRODUCED` (`top` + `mid`, 2/3) — Missing `org_id` filter on `DELETE /api/org/api-keys/[id]` (`src/app/api/org/api-keys/[id]/route.ts:44`):**
   - *Coordinator checks code on disk:* Confirmed! The query filtered by `id` only while using the service-role Supabase client (which bypasses RLS). An admin in Org B holding a key UUID from Org A could revoke Org A's key.
   - *Verdict:* **CONFIRMED — High (crosses tenant boundary).**
   - *Action:* Write a failing cross-tenant revocation test first, add `.eq('org_id', session.orgId)` + check affected row count.
2. **`INTRODUCED` (`fast` minority, 1/3!) — Unredacted prefix lookup error logs raw header (`src/server/api-keys/service.ts:91`):**
   - *Coordinator checks code on disk:* Confirmed! The `fast` worker caught a `console.error("bad auth", req.headers)` line that `top` and `mid` skimmed past.
   - *Verdict:* **CONFIRMED — High (credential leak in logs).** Checking the `1/3` minority finding saved a real leak.
3. **`INTRODUCED` (`fast`, 1/3) — Missing keyboard shortcut badge on mobile viewport (`src/components/api-keys/KeyTable.tsx:88`):**
   - *Coordinator checks usage model:* Mobile touch users don't use `⌘K` hover tooltips.
   - *Verdict:* **DISMISSED (does not survive usage model).**

### Round 2 (Narrowed to Fix Commit)

Because code changed after Round 1, `product-coordinator` runs Round 2 narrowed to `<round1-sha>..HEAD` (with `origin/pulsegate-prod..<round1-sha>` as context):

```bash
mkdir -p /tmp/review-002
python3 "$PREP" \
  --brief /tmp/review-002/brief.md \
  --cwd . \
  --subject 9c4e2a1f8b7d..HEAD \
  --out-dir /tmp/review-002 \
  --panel --tiers top,fast
# Spawn fresh independent-reviewer (top) + independent-reviewer-fast (fast) -> save round-top.md & round-fast.md
python3 "$PREP" --verify-panel /tmp/review-002 --tiers top,fast
# OK: Report verified (1185 chars, file evidence present, no read refusals).
```

Round 2 returns **0 INTRODUCED findings above Low and 0 High/Critical of any age**, naming the exact lines inspected and why the tenant filter holds.

---

## Step 6 — Optional Pre-Ship Audit (`ship-check`) & Release Gate (`release-gate`)

If this is a major release (or you want a full human sign-off packet), invoke explicitly in Command Code:

```text
/unified-product-engineering ship-check
```

`product-coordinator` runs:
- **3-Tier `security-perf-auditor` Panels (`top` + `mid` + `fast`):** Security and Performance panels fan out across all 3 tiers (`top` threats/arch, `mid` `permissions.md` route matrix + N+1/indexes/retries, `fast` secrets/headers/debounce/cold-start sweep), then `product-coordinator` refutes false positives against disk.
- **Shipping Packet:** Compiles Docs Inventory, Agent Context, Test Coverage, Correctness/Security/Performance Summaries, Independent Review Rounds 1–2, Audit Provenance, and Launch Blockers (`none`).

Finally, `product-coordinator` loads `modules/ai-shipping/release-gate/MODULE.md`:
1. Verifies preview deploy and `/health` JSON response.
2. Presents the **Go / No-Go summary** (migration order, rollback command, review round results, open Lows) and waits for your explicit **"Go"**.
3. On your go: runs `supabase db push` on production, promotes the exact reviewed commit, proves live `/health` + smoke check, and cleans up `/tmp/review-*`.

---

## Step 7 — End-of-Session Hygiene (`retro` / `handover`)

Notice that the missing `.eq('org_id', ...)` bug slipped past Track A's initial tests because the integration test only tested `GET` cross-tenant isolation, not `DELETE`! Before closing Command Code:

```text
/unified-product-engineering retro
Our builder forgot the org_id filter on a service-role DELETE route. Turn that into a permanent check so it can't happen again.
```

`harness-maintainer` loads `modules/agent-harness/retro/MODULE.md` and `guardrail-hooks`, adds a static repo test requiring every `src/app/api/org/**` handler to assert both `GET` and mutating methods in the authorization test matrix, verifies the test fails without the filter and passes with it, and commits the guardrail.

---

## 8. Running This Same Walkthrough in the Other 6 Harnesses

Every command in Steps 3–6 (`worktree_manager.py`, `prepare_review_subject.py`, `validate_unified.py`) is identical across all harnesses—only the install target and chat trigger change:

| Harness | Install Flag | Skill Trigger in Chat | Where Sub-Agents Live |
|---|---|---|---|
| **Command Code** | `--target commandcode` | `/unified-product-engineering <module>` | `.commandcode/agents/*.md` |
| **Claude Code** | `--target claude` | `/unified-product-engineering <module>` | `.claude/agents/*.md` |
| **Grok Build** | `--target grok` | `Use unified-product-engineering: <module>` | `.grok/agents/*.md` |
| **OpenAI Codex** | `--target codex` | `$unified-product-engineering <module>` | `.codex/agents/*.toml` |
| **OpenCode** | `--target opencode` | `Use unified-product-engineering: <module>` | `.opencode/agents/*.md` |
| **`fx` (`fx.sh`)** | `--target fx` | `$unified-product-engineering <module>` | `.fx/agents/<name>/{profile.json,prompt.md}` |
| **Capy** | `--target capy` | `$unified-product-engineering <module>` in a thread, or name the step in plain words | `.capy/subagents/<name>.md` briefs launched with `subagent.create` (`shared` for review/audit, `fresh` for writers); `--scope user` installs into Capy Drive |
