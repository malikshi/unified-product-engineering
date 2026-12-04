# Execution Pipelines (Single-Harness Multi-Agent Workflows)

Choose the pipeline that matches the user's request. Keep `product-coordinator` as the primary session; spawn only the specialist sub-agents needed for the active stage.

---

## Pipeline A — New Product / Idea → First Release

1. **Orient (`product-coordinator`)**
   - Confirm repository ownership (`git rev-parse --show-prefix`) and current records.
   - If starting from an unvalidated idea, dispatch `product-strategist` (`propose`, `market-segments`, `beachhead-segment`, `competitor-analysis`, `value-proposition`, `value-curve`, `growth-loops` as needed).
   - `product-strategist` defines the one-sentence `job to be done`, target `time to value` (< 60s), `pit of success` / `sensible defaults`, and Kano must-haves + 1 delighter (`modules/product/product-craft/MODULE.md`).
   - If the proposal includes UI mocks, `product-strategist` must also load `modules/app-stack/ui-design/MODULE.md`.
   - **Gate:** Owner approves the proposal, key screens, and stage plan (`app-lifecycle`).
2. **Stage Build (`app-builder` + `test-verifier`)**
   - `product-coordinator` writes a scoped Brief (`workflows/handoff-contract.md`) naming exact target modules (`ui-design`, `product-craft`, `supabase-production`, `clerk-production`, `saas-authorization`, `environments`, etc.) plus 3–5 verifiable behavioral acceptance criteria (numeric thresholds, motion/latency rules, complete state coverage, and UI-leaking system guards).
   - For independent non-overlapping stages, check file overlap with `scripts/worktree_manager.py overlap`, create isolated worktrees with `scripts/worktree_manager.py create`, and run parallel `app-builder` sub-agents.
   - Merge into the integration branch in `product-coordinator`, then dispatch `test-verifier` (`test-harness`, `derive-tests`, `document-app`) to verify coverage and system docs.
   - **Gate:** `product-coordinator` re-runs the full local test/typecheck/build gate directly on disk.
3. **Fresh Independent Review (`independent-reviewer`)**
   - Generate the mechanical subject outside the repo with `scripts/prepare_review_subject.py`.
   - Spawn a brand-new read-only `independent-reviewer` sub-agent (`top` tier / `high` effort) with **only** `<scratch>/reviewer-prompt.md`.
   - Verify output with `scripts/prepare_review_subject.py --verify-report`.
   - Triage every finding against disk (`independent-review` § Triage). Fix confirmed defects above Low (and any High/Critical of any age), pin a regression test for each, re-run gate, and spawn a fresh `independent-reviewer` round until clean.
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
| Review | Short fresh `independent-reviewer` round before any deploying push | Full phase `independent-reviewer` series (narrowing diff after round 1) |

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
4. **Parallel Static Audits (2 × `security-perf-auditor` in parallel)**
   - Spawn two read-only `security-perf-auditor` instances concurrently:
     - Instance 1: Security trust-boundary audit (`static-audit` § security + `intended-vs-implemented`).
     - Instance 2: Performance audit (`static-audit` § performance + Group 8 UI-leaking system checks: `p99 tail latency`, `cold start`, `backpressure`, `debounce/throttle`, `backoff with jitter`).
5. **Fresh Unsteered Review (`independent-reviewer`)**
   - Run `scripts/prepare_review_subject.py` over `<last-release>..HEAD` (or `HEAD` before first release) + working tree.
   - Spawn a brand-new `independent-reviewer` with zero priming from Steps 3–4; verify with `--verify-report`.
6. **Coverage Map & Shipping Packet (`test-verifier` → `product-coordinator`)**
   - Update `tests.md` (`derive-tests`), compile the single reviewer-ready Shipping Packet, resolve all Launch Blockers, and hand to owner for go/no-go (`release-gate`).
