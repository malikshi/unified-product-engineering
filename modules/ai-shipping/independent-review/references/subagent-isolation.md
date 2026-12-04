# Single-Harness Sub-Agent Isolation & Verification

In a single-CLI harness, independent review uses the native **`independent-reviewer`** sub-agent (`agents/independent-reviewer.md`) paired with `scripts/prepare_review_subject.py`.

## Isolation Bar for `independent-reviewer`

Every review round must satisfy these six controls—and name in the report any control your specific harness cannot disable:

1. **Fresh context window (mandatory):** Spawn a brand-new `independent-reviewer` sub-agent instance for every round. Never resume, fork, or reuse the building thread or a previous review round's sub-agent.
2. **Strictly read-only tools (mandatory):** Allow only `Read`, `Grep`, `Glob` (no `Edit`, `Write`, `Bash`, `WebSearch`, `WebFetch`, or `Agent`).
3. **Neutral prompt only (mandatory):** Pass ONLY the generated `<scratch>/reviewer-prompt.md` (which combines your 5-part neutral brief with the path to `<scratch>/subject.md`). Do not pass conversation summaries, earlier findings, suspected files, or design defenses.
4. **Top model tier & high effort (mandatory):** Always spawn `independent-reviewer` on `top` tier / `high` effort. If your harness routes through a multi-model proxy (e.g., via a local model router), pointing `independent-reviewer` at a different model family than `app-builder` is an optional bonus—never a prerequisite. A fresh isolated session of the same model family still satisfies independence because it never saw the build.
5. **Memory & external connectors off (best-effort; disclose if harness cannot toggle):** Disable persistent memory and external MCP connectors for the reviewer agent where the harness allows. If the harness still loads project `AGENTS.md` or user instructions, record that plainly under **Audit Provenance**.
6. **Mechanical report verification (mandatory):** Save the sub-agent's output to `<scratch>/round-NNN.md` and run:
   ```bash
   python3 <skill-root>/scripts/prepare_review_subject.py --verify-report <scratch>/round-NNN.md
   ```
   Exit `2` means the round failed (under 800 chars, refused reads, or missing file citations). Re-run a fresh sub-agent rather than treating a short answer as a clean bill of health.

## Related Modules

- Design debate or second opinion → `modules/agent-teams/delegation/MODULE.md` § Peer discussion
- Targeted correctness review with forced probes → `modules/ai-shipping/code-review/MODULE.md`
- Static security or performance audit → `modules/ai-shipping/static-audit/MODULE.md` (dispatched via `security-perf-auditor`)
