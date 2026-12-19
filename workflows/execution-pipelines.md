# Execution Pipelines (Single-Harness Multi-Agent Workflows)

Choose the pipeline that matches the user's request. Keep `product-coordinator` as the primary session; spawn only the specialist sub-agents needed for the active stage.

**Placement depends on the harness.** On a CLI harness, parallel `app-builder` writers get git worktrees (`scripts/worktree_manager.py`). On **Capy**, `subagent.create` already places a writer on a `fresh` machine (or a `device` worktree on a paired device) and a read-only panel on the `shared` machine, so the same pipelines run without the worktree script; see [`capy.md`](capy.md).

---

## Pipeline A — New Product / Idea → First Release

1. **Orient (`product-coordinator`)**
   - Confirm repository ownership (`git rev-parse --show-prefix`) and current records.
   - If starting from an unvalidated idea, optionally fan out parallel `research-scout` (`fast`) workers to gather dated competitor/market facts, then dispatch `product-strategist` (`top`) to synthesize (`propose`, `market-segments`, `beachhead-segment`, `competitor-analysis`, `value-proposition`, `value-curve`, `growth-loops`).
   - `product-strategist` defines the one-sentence `job to be done`, target `time to value` (< 60s), `pit of success` / `sensible defaults`, and Kano must-haves + 1 delighter (`modules/product/product-craft/MODULE.md`).
   - If the proposal includes UI mocks, `product-strategist` must also load `modules/app-stack/ui-design/MODULE.md`.
   - **Gate:** Owner approves the proposal, key screens, and stage plan (`app-lifecycle`).
2. **Stage Build (`app-builder` + `test-verifier`)**
   - `product-coordinator` writes a scoped Brief (`workflows/handoff-contract.md`) naming exact target modules (`ui-design`, `product-craft`, `supabase-production`, `clerk-production`, `saas-authorization`, `environments`, etc.) plus 3–5 verifiable behavioral acceptance criteria (numeric thresholds, motion/latency rules, complete state coverage, and UI-leaking system guards).
   - For independent non-overlapping stages, check file overlap with `scripts/worktree_manager.py overlap`, create isolated worktrees with `scripts/worktree_manager.py create`, and run parallel `app-builder` sub-agents.
   - Merge into the integration branch in `product-coordinator`, then dispatch `test-verifier` (`test-harness`, `derive-tests`, `document-app`) to verify coverage and system docs.
   - **Gate:** `product-coordinator` re-runs the full local test/typecheck/build gate directly on disk.
3. **Fresh 3-Tier Independent Review Panel (`top` + `mid` + `fast` -> Main-Model Verification)**
   - Generate the mechanical subject and 3 lens prompts outside the repo with `scripts/prepare_review_subject.py --panel`.
   - Spawn `independent-reviewer` (`top`), `independent-reviewer-mid` (`mid`), and `independent-reviewer-fast` (`fast`) in parallel in brand-new read-only contexts—each receiving only its own `reviewer-prompt-<tier>.md`.
   - Verify all 3 outputs and generate `panel-synthesis.md` via `scripts/prepare_review_subject.py --verify-panel <scratch>`.
   - `product-coordinator` (main `top` model) verifies **every** `3/3`, `2/3`, and `1/3` minority finding against actual code on disk (`workflows/multi-tier-panels.md`). Fix confirmed defects above Low (and any High/Critical of any age), pin a regression test for each, re-run gate, and run a fresh follow-up round until clean.
4. **Release Gate (`product-coordinator`)**
   - Load `modules/ai-shipping/release-gate/MODULE.md` (+ `references/go-live.md` for first launch).
   - Run a new-user `friction log` (`modules/product/product-craft/references/friction-and-papercuts.md`) and preview/staging checks, order migrations, verify `/health`, monitoring (`uptime-monitoring`), and rollback path.
   - **Gate:** Owner gives explicit go-live sign-off before production promotion.

---

## Pipeline B — Feature / Scoped Change Delivery

Select **Fast Path** or **Staged Path** based on diff size and risk:

| Criterion | Fast Path | Staged / Parallel Path |
|---|---|---|
| Scope | Mechanical edit or small self-contained change (1–3 files, clear contract) | Multi-file feature, schema/auth change, or multiple subsystems |
| Who builds | `product-coordinator` edits directly (don't pay brief overhead when brief ≈ diff) | Scoped `app-builder` sub-agent(s); use separate worktrees via `scripts/worktree_manager.py` when parallel |
| Verification | `product-coordinator` runs touched tests + gate | `test-verifier` adds/updates tests & docs, then `product-coordinator` re-runs full gate |
| Review | Light panel (`top` + `fast`, or single `top`) before any deploying push | Full 3-tier panel (`top` + `mid` + `fast`) -> main-model verification (`workflows/multi-tier-panels.md`) |

**Mandatory rules on both paths:**
- Translate any vague UX/feel request into 3–5 verifiable terms + thresholds (`modules/product/product-craft/MODULE.md`) before coding.
- Any UI screen or mock change loads `modules/app-stack/ui-design/MODULE.md` alongside `product-craft`.
- Any auth, role, or data route change loads `modules/app-stack/saas-authorization/MODULE.md`.
- No deploying push skips a fresh `independent-reviewer` round.

---

## Pipeline C — Bug Fix & Root-Cause Recovery

1. **Reproduce First (`test-verifier` or `product-coordinator`)**
   - Confirm the bug on disk before editing production code.
   - Write a minimal failing regression test that proves the broken invariant (if the test passes on unfixed code, the diagnosis is wrong).
2. **Scoped Fix (`app-builder` or `product-coordinator`)**
   - Apply the smallest clean fix addressing the root cause—never silence errors, weaken assertions, or patch symptoms.
3. **2-Strike Diagnosis Rule (Anti-Thrash)**
   - If two consecutive fix attempts fail to resolve the same symptom, **STOP patching**.
   - Re-read the actual execution path, run a targeted diagnostic probe or inspect runtime logs/screenshots, and question the underlying mental model. Escalate a `mid`-tier sub-agent's diagnosis up to `product-coordinator` or a fresh `top`-tier read-only `independent-reviewer`.
4. **Verify & Clear (`product-coordinator` → `independent-reviewer`)**
   - Confirm the new regression test and touched suite pass on your own run.
   - Run a short fresh `independent-reviewer` round on the fix commit(s) before pushing to a deploying branch.

---

## Pipeline D — Pre-Ship Audit & Release (`ship-check` + `release-gate`)

Triggered explicitly when the user asks "is this safe to ship?", invokes `ship-check`, or prepares a production release:

1. **Checkout & Overwrite Guard (`product-coordinator`)**
   - Verify git checkout is up to date (`git fetch`; check behind remote/last release). Ask owner before overwriting existing system docs or gate-maintained coverage maps.
2. **Docs & Context Sync (`test-verifier` → `harness-maintainer`)**
   - Sync system docs (`document-app` + `shipping-artifacts`) and operating instructions (`agent-instructions`).
3. **Correctness Pass (`independent-reviewer` in `code-review` mode)**
   - Run forced-probe correctness review fanned out over user/data flows, not files.
4. **Parallel Multi-Tier Static Audits (`top` + `mid` + `fast` Security & Performance Panels)**
   - Fan out the read-only `security-perf-auditor` (`top`), `security-perf-auditor-mid` (`mid`), and `security-perf-auditor-fast` (`fast`) workers in parallel for Security (`static-audit` § security + `intended-vs-implemented`) and Performance (`static-audit` § performance + Group 8 UI-leaking system checks: `p99 tail latency`, `cold start`, `backpressure`, `debounce/throttle`, `backoff with jitter`).
   - `product-coordinator` deduplicates and verifies every finding against code on disk (`workflows/multi-tier-panels.md`).
5. **Fresh Unsteered 3-Tier Independent Review Panel**
   - Run `scripts/prepare_review_subject.py --panel` over `<last-release>..HEAD` (or `HEAD` before first release) + working tree.
   - Spawn `independent-reviewer` (`top`), `independent-reviewer-mid` (`mid`), and `independent-reviewer-fast` (`fast`) in parallel with zero priming from Steps 3–4; verify with `--verify-panel`, then adjudicate every finding against disk in `product-coordinator`.
6. **Coverage Map & Shipping Packet (`test-verifier` → `product-coordinator`)**
   - Update `tests.md` (`derive-tests`), compile the single reviewer-ready Shipping Packet, resolve all Launch Blockers, and hand to owner for go/no-go (`release-gate`).
