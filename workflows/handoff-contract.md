# Structured Brief & Sub-Agent Handoff Contract

Use this compact contract whenever `product-coordinator` dispatches a specialist sub-agent. Structured handoffs cut context bloat and make every sub-agent claim verifiable against disk.

---

## 1. Coordinator → Sub-Agent Brief (Input Contract)

Keep briefs high-signal. Include only what the sub-agent needs to exercise judgement:

```markdown
### Task Brief
- **Goal & Why:** <1-2 sentences: what outcome we want and what decision/stage it feeds>
- **Target Agent & Tier:** `<agent-name>` (`top` | `mid` | `fast`)
- **Workspace:** `<repo or worktree path>` (branch: `<branch>`, base HEAD: `<sha>`)
- **Modules to Load First:** `<modules/.../MODULE.md>`
- **Behavioral Acceptance Criteria (3–5 concrete terms + thresholds):** <translate vague feelings into verifiable words from `modules/product/product-craft/MODULE.md`, e.g., `perceived latency <100ms`, `CLS <0.1`, `undo over confirm (5s)`, `complete state coverage`, `idempotency` — never 'make it smoother'>
- **Binding Constraints & Known Traps:** <non-negotiables, invariants, pitfalls to avoid>
- **Scope Boundary:** <files/surfaces in scope; explicitly list off-limits ops/files>
- **Proof Required:** <exact checks/tests, state-matrix screenshots, friction log, or artifacts expected back>
```

> **Exception (Independent Review Panel):** Never use the builder brief template above for unsteered reviews. Run `scripts/prepare_review_subject.py --panel` with the neutral 5-part brief (`modules/ai-shipping/independent-review/MODULE.md`) to produce isolated prompts for `independent-reviewer` (`top`), `-mid`, and `-fast`, then adjudicate all findings in `product-coordinator` (`workflows/multi-tier-panels.md`).

---

## 2. Sub-Agent → Coordinator Report (Output Contract)

Every writing or verification sub-agent (`app-builder`, `test-verifier`, `harness-maintainer`, `product-strategist`, `work-editor`) must close with this compact block:

```markdown
### Handoff Report
- **Status:** `DONE` | `BLOCKED` | `ESCALATE_TIER` | `NEEDS_PRODUCT_DECISION`
- **Checkout:** HEAD `<sha>` | dirty: `yes/no` | worktree: `<path>`
- **Files Changed:**
  - `path/to/file` — <1-line reason>
- **Commands Actually Run:**
  - `<exact command>` → exit `<code>` (<key summary, e.g. 42 passed, 0 skipped>)
  - *(Never list commands you did not run.)*
- **Deferred Operator Commands (for Coordinator):**
  - `<exact one-liner for push / migration / deploy / secret>` *(or `none`)*
- **Risks, Traps & Open Decisions:**
  - <product objections, edge cases, or assumptions needing coordinator/owner ruling>
```

Read-only panel workers (`independent-reviewer*`, `security-perf-auditor*`) use their strict evidence format (`Lens & Tier` → `Files & Flows Read` → ranked findings with `INTRODUCED`/`PRE-EXISTING`, trigger sequence, `file:line`, and concrete fix). `product-coordinator` validates every `3/3`, `2/3`, and `1/3` minority candidate against disk.

---

## 3. Coordinator Verification Checklist (Before Accepting Any Handoff)

Never repeat a sub-agent's claim as fact without checking disk:

1. **Inspect actual diff:** Run `git status --short` and `git diff --stat` (or `git diff <base>...<branch>`) in the target checkout/worktree.
2. **Verify test inventory:** Confirm no tests or assertions were silently deleted or weakened.
3. **Re-run proof yourself:** Execute touched tests, typecheck, and/or full gate directly in `product-coordinator`; record your own run's output.
4. **Separate product objections:** Escalate any `NEEDS_PRODUCT_DECISION` item to the owner cleanly instead of silently deciding.
5. **Clean up worktrees safely:** Use `scripts/worktree_manager.py remove` after merging so linked `node_modules` cannot be damaged.
