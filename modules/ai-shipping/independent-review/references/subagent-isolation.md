# Single-Harness Sub-Agent Isolation & Verification

In a single-CLI harness, independent review uses the **3-tier native review panel**—`independent-reviewer` (`top`), `independent-reviewer-mid` (`mid`), and `independent-reviewer-fast` (`fast`)—paired with `scripts/prepare_review_subject.py --panel` and `--verify-panel` (`workflows/multi-tier-panels.md`).

## Isolation Bar for `independent-reviewer`

Every review round must satisfy these six controls—and name in the report any control your specific harness cannot disable:

1. **Fresh context window (mandatory):** Spawn a brand-new `independent-reviewer` sub-agent instance for every round. Never resume, fork, or reuse the building thread or a previous review round's sub-agent.
2. **Strictly read-only tools (mandatory):** Allow only `Read`, `Grep`, `Glob` (no `Edit`, `Write`, `Bash`, `WebSearch`, `WebFetch`, or `Agent`).
3. **Neutral prompt only (mandatory):** Pass ONLY the generated `<scratch>/reviewer-prompt.md` (which combines your 5-part neutral brief with the path to `<scratch>/subject.md`). Do not pass conversation summaries, earlier findings, suspected files, or design defenses.
4. **Multi-tier diversity + main-model adjudication:** Run all three configured model tiers (`top`, `mid`, `fast`) in parallel with distinct lenses so you maximize recall across heterogeneous models, then verify and refute every `3/3`, `2/3`, and `1/3` minority finding against actual disk code in `product-coordinator` (`top`). None of the 3 workers may see another worker's output.
5. **Memory & external connectors off (best-effort; disclose if harness cannot toggle):** Disable persistent memory and external MCP connectors for the reviewer agent where the harness allows. If the harness still loads project `AGENTS.md` or user instructions, record that plainly under **Audit Provenance**.
6. **Mechanical panel verification (mandatory):** Save each tier's output to `<scratch>/round-top.md`, `<scratch>/round-mid.md`, and `<scratch>/round-fast.md` and run:
   ```bash
   python3 <skill-root>/scripts/prepare_review_subject.py --verify-panel <scratch>
   # (Or --verify-report <scratch>/round-NNN.md for a light single-worker hotfix)
   ```
   Exit `2` means the round failed (under 800 chars, refused reads, or missing file citations). Re-run a fresh sub-agent rather than treating a short answer as a clean bill of health.

**On Capy, controls 2 and 5 are held by the brief rather than the harness.** A Capy subagent gets its own context and never sees the parent's history (control 1 holds by construction), and `start.machine: "shared"` puts it on the exact tree under review. Capy applies no per-subagent tool allowlist, so read-only is instruction-held: the brief forbids writes, the worker returns text only, and the coordinator reads the returned diff before trusting the report. A subagent still loads the repository's `AGENTS.md` where Capy does, so record that under **Audit Provenance** instead of claiming it was disabled. Rerun any round that edited a file (`workflows/capy.md`).

## Related Modules

- Design debate or second opinion → `modules/agent-teams/delegation/MODULE.md` § Peer discussion
- Targeted correctness review with forced probes → `modules/ai-shipping/code-review/MODULE.md`
- Static security or performance audit → `modules/ai-shipping/static-audit/MODULE.md` (dispatched via `security-perf-auditor`)
