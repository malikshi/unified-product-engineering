# Single-Harness Sub-Agent Roster

All work runs inside **one CLI/harness** using the 8 native agent definitions in `agents/*.md` instead of shelling out to external CLIs.

| Agent (`agents/<name>.md`) | Mode | Default Tier | Effort | Write Access | Primary Responsibility |
|---|---|---|---|---|---|
| `product-coordinator` | primary | `top` | high | Full (owns git/ops/gates) | Lifecycle routing, product decisions, triage, merges, deploys, final verification |
| `product-strategist` | subagent | `top` | high | Docs/research only (no Bash) | Proposals, market segments, beachhead, competitors, value prop/curve, growth loops |
| `app-builder` | subagent | `mid` | medium | Code in scoped worktree (no prod ops) | Feature builds, UI screens, Supabase, Clerk, auth, envs, embedded agents, MCP, email, analytics, monitoring, legal pages |
| `test-verifier` | subagent | `mid` | medium | Tests & docs + local suites | Test harnesses, coverage maps, regression pinning, app docs (`document-app` / `derive-tests`) |
| `independent-reviewer` | subagent | `top` | high | **Read-only** (no Edit/Write/Bash/Web) | Fresh unsteered release/phase/commit reviews, correctness reviews, spec-vs-code audits |
| `security-perf-auditor` | subagent | `top` | high | **Read-only** (parallelizable) | Static security trust-boundary audit and static performance audit (`static-audit`) |
| `harness-maintainer` | subagent | `mid` | medium | Agent config, hooks, scripts | `AGENTS.md`/`CLAUDE.md` budgets, guardrail hooks, flight-deck, handover, retro, Windows shell |
| `work-editor` | subagent | `fast` | low | Draft files + `check.py` | Humanizing AI-sounding work writing (`work-humanizer`) |

## Model Tier Mapping

Never omit the model tier when spawning a sub-agent—"inherit" is the absence of a routing decision. Map `top`, `mid`, and `fast` to your harness's configured models (or pass `--model-top`, `--model-mid`, `--model-fast` to `scripts/install_single_harness.py`):

- **`top`**: Multi-step reasoning, architecture, adversarial review (`independent-reviewer`, `security-perf-auditor`), product strategy, and coordinator rulings.
- **`mid`**: Scoped implementation to a written brief (`app-builder`), test harnesses & docs (`test-verifier`), and harness maintenance (`harness-maintainer`).
- **`fast`**: Bulk mechanics without product judgement, log scans, and prose humanizing (`work-editor`).
