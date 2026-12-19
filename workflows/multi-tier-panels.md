# Multi-Tier Worker Panels & Main-Model Verification

When your single CLI/harness has all three model tiers wired (`--model-top`, `--model-mid`, `--model-fast`), **read-only review, audit, and research work** benefits enormously from parallel multi-model fan-out—while **code-writing and config-editing work** does not.

This guide defines **which agents use multi-tier panels, which must stay single-worker**, and how the main model (`product-coordinator` on `top`) verifies and refutes every candidate finding against disk.

> **On Capy:** start all three panel workers with `subagent.create` and `start: { machine: "shared" }`, so each reads the exact tree under review including uncommitted changes. Capy applies no per-subagent tool allowlist, so read-only lives in the brief: hand each worker only its `reviewer-prompt-<tier>.md` and the `subject.md` it names, then save the returned text verbatim as `round-<tier>.md`. A report that edited a file or refused a read fails the round (`workflows/capy.md`).

---

## 1. Agent-by-Agent Multi-Worker Decision Matrix

| Role / Agent | Multi-Worker Model? | Pattern | Why |
|---|---|---|---|
| **Independent Review** (`independent-reviewer`, `-mid`, `-fast`) | **YES — 3-Tier Parallel Panel** (`top` + `mid` + `fast`) | 3 isolated read-only sub-agents with distinct lenses on the same mechanical `subject.md` -> `product-coordinator` (`top`) verifies on disk | Read-only (zero write conflicts); maximizes defect recall across deep invariants, contract flows, and surface drift |
| **Security & Perf Audits** (`security-perf-auditor`, `-mid`, `-fast`) | **YES — 3-Tier Parallel Panel** (`top` + `mid` + `fast`) | 3 isolated read-only sub-agents per audit domain (or 3×Security + 3×Perf) -> `product-coordinator` (`top`) refutes & compiles | Separates deep exploit/architecture reasoning (`top`), route/query matrix (`mid`), and rapid static pattern sweeps (`fast`) |
| **Product Discovery** (`research-scout` + `product-strategist`) | **SELECTIVE — 2-Tier Gather → Synthesize** (`fast` → `top`) | Fan out 1–3 parallel `research-scout` (`fast`) workers to collect dated URLs/facts -> `product-strategist` (`top`) synthesizes proposal/dossiers | "Pull down, decide up": saves top-tier tokens on raw fetching while keeping one coherent strategic thesis (`value-proposition`/`value-curve` stay single `top`) |
| **Application Building** (`app-builder`) | **NO multi-model consensus; YES horizontal worktrees** | 1–2 `app-builder` (`mid`) workers on **non-overlapping git worktrees** (`worktree_manager.py`); escalate `mid` → `top` only on hard bottlenecks | Multiple models writing the same feature wastes 3× tokens and causes merge/style conflicts ("never two writers in one tree") |
| **Tests & Docs** (`test-verifier`) | **NO multi-model panel** | Single `test-verifier` (`mid`) | Tests and coverage maps require one coherent fixture/harness convention; multi-angle checking happens in the review panel |
| **Harness & Ops** (`harness-maintainer`) | **NO multi-model panel** | Single `harness-maintainer` (`mid`) | Single-source-of-truth config (`AGENTS.md`, hooks, handover, retro) needs determinism verified by scripts (`check_budgets.py`, `test_hooks.py`) |
| **Prose & Microcopy** (`work-editor`) | **NO multi-model panel** | Single `work-editor` (`fast`) | Consistent voice verified mechanically by `check.py` |
| **Orchestrator & Adjudicator** (`product-coordinator`) | **NO — MUST remain Single Primary (`top`)** | Single primary session (`top`) | One owner must verify disk truth, adjudicate panel disagreements, run operational commands, and own release gates |

---

## 2. How the 3-Tier Independent Review Panel Works

### Step A — Generate One Subject + Three Neutral Lens Prompts

```bash
PREP=<skill-root>/scripts/prepare_review_subject.py
python3 "$PREP" \
  --brief /tmp/review-001/brief.md \
  --cwd /path/to/repo \
  --subject origin/prod..HEAD \
  --out-dir /tmp/review-001 \
  --panel
```

This writes `/tmp/review-001/subject.md` once plus three independent, non-primed prompts:
- `reviewer-prompt-top.md` → spawn `independent-reviewer` (`top` / high): adversarial reasoning, authz/tenant invariants, state races, data corruption, architectural regressions.
- `reviewer-prompt-mid.md` → spawn `independent-reviewer-mid` (`mid` / medium): flow-by-flow contract integrity, API/DB/UI boundaries, error handling, edge cases, test truthfulness.
- `reviewer-prompt-fast.md` → spawn `independent-reviewer-fast` (`fast` / low): broad mechanical scan, null/type/operator traps, leaked secrets/logs, spec/doc drift, UI-craft/CLS/7-state hygiene.

**Strict Independence Rule:** Spawn all 3 sub-agents in parallel in **brand-new empty contexts**. None of the 3 sees the builder conversation or another reviewer's output.

### Step B — Verify All 3 Reports & Build the Synthesis Sheet

Save each sub-agent's verbatim output to `round-top.md`, `round-mid.md`, and `round-fast.md` inside `/tmp/review-001/`, then run:

```bash
python3 "$PREP" --verify-panel /tmp/review-001
# Light 2-tier panel (small fixes / Round 2+): add `--tiers top,fast` to both `--panel` and `--verify-panel`
```

- Fails loudly (`exit 2`) if any tier report is too short (`< 800` chars for `top`/`mid`, `< 500` chars for `fast`), matches read-refusal patterns, or cites zero repository files.
- Generates `/tmp/review-001/panel-synthesis.md`, automatically extracting every cited file path across all 3 tiers and grouping them into:
  - **Consensus Candidates (`3/3` or `2/3`)**
  - **Unique-Angle / Minority Candidates (`1/3`)**

### Step C — Main-Model Verification & Refutation (`product-coordinator`)

**Critical Rule: Agreement Is Correlated Evidence — Never Confirmation.**

Models share training priors and can agree on a false positive, while roughly a quarter of real subtle defects are caught by only **one** worker (often a minority `1/3` finding from `mid` or `fast`). Therefore `product-coordinator` (`top`) MUST adjudicate every candidate directly against ground truth:

1. **Check the minority before burying it:** Never auto-discard a `1/3` finding just because the other two tiers didn't mention it—read the actual `file:line` on disk.
2. **Refute consensus too:** Never auto-accept a `3/3` finding without opening the cited lines and verifying the system actually permits the triggering sequence (`independent-review` § Triage).
3. **Prefer non-LLM proof:** Where a finding is testable, prove it with a failing regression test or runtime check before fixing.
4. **Record one adjudicated verdict table:**

| # | Claim & `file:line` | Flagged By | Disk Verification | Verdict | Severity | Action |
|---|---|---|---|---|---|---|
| 1 | Missing `org_id` filter on DELETE (`route.ts:44`) | `top`, `mid` (2/3) | Confirmed: service-role bypasses RLS | **CONFIRMED** | High | Failing test -> fix -> Round 2 |
| 2 | Unhandled null in header (`Nav.tsx:19`) | `fast` (1/3) | Confirmed: throws on signed-out route | **CONFIRMED** | Medium | Fix in same batch -> Round 2 |
| 3 | Possible race in helper (`util.ts:72`) | `top`, `mid`, `fast` (3/3) | Refuted: caller holds DB advisory lock | **DISMISSED** | — | Document refutation; no code change |

---

## 3. How the 3-Tier Security & Performance Audit Panel Works

During `ship-check` Steps 4 + 5 (or explicit `static-audit`), fan out across all 3 tiers instead of a single auditor:

- **Security Panel (3 parallel read-only workers):**
  - `security-perf-auditor` (`top`): Threat model, privilege escalation, multi-tenant isolation, exploit chains.
  - `security-perf-auditor-mid` (`mid`): Route-by-route `permissions.md` verification, input schemas, webhooks, RLS bypasses.
  - `security-perf-auditor-fast` (`fast`): Broad static sweep for secrets, `NEXT_PUBLIC_*` leaks, unsafe sinks, CORS/CSP headers, sensitive logs.
- **Performance Panel (3 parallel read-only workers):**
  - `security-perf-auditor` (`top`): Architectural bottlenecks, caching/invalidation flaws, consistency/concurrency hazards.
  - `security-perf-auditor-mid` (`mid`): N+1 queries, request waterfalls, missing composite indexes, over-fetching, idempotency, retry/backoff-with-jitter.
  - `security-perf-auditor-fast` (`fast`): Missing `debounce`/`throttle`, cold-start heavy imports, unbounded lists/backpressure, missing cache headers.

`product-coordinator` deduplicates, refutes every finding against disk, and records exact tier provenance under **Audit Provenance** in the Shipping Packet.

---

## 4. Panel Sizing (Keep Token Budgets Smart)

| Change Size / Risk | Review Panel | Audit Panel |
|---|---|---|
| **Tiny mechanical 1-line fix** (copy typo, config value, non-auth tweak) | Light panel: `independent-reviewer` (`top`) + `independent-reviewer-fast` (`fast`), or single `top` | None unless asked |
| **Standard feature / bug fix / phase close** | **Full 3-Tier Panel:** `top` + `mid` + `fast` in parallel | Only if explicitly asked |
| **Major release / `ship-check` / auth-or-billing change** | **Full 3-Tier Panel:** `top` + `mid` + `fast` until clean | **Full 3-Tier Security + 3-Tier Performance Panels** |
| **Round 2+ (after fixing Round 1 findings)** | Narrowed git range (`<round1-sha>..HEAD`): `top` + `fast` (or full 3-tier if fixes touched auth/schema) | Only on changed surfaces |
