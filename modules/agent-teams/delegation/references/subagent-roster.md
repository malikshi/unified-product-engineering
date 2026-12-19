# Single-Harness Sub-Agent Roster (13 Native Agents)

All work runs inside **one CLI/harness** using 13 native agent definitions in `agents/*.md`, maximizing all three configured model tiers (`top`, `mid`, `fast`) where multi-angle fan-out adds verified recall (`workflows/multi-tier-panels.md`).

Capy registers no agent files: `--target capy` renders each definition below into a launchable brief under `.capy/subagents/`, and the coordinator passes it to `subagent.create`. Placement carries the isolation the frontmatter asks for: read-only panels run on a `shared` machine (the exact tree, uncommitted changes included), writers on `fresh` (or `device` on a paired-device thread). Capy applies no per-subagent tool allowlist, so a read-only brief is enforced by instruction and by the coordinator reading the returned diff (`workflows/capy.md`).

| Agent (`agents/<name>.md`) | Mode | Tier / Effort | Write Access | Primary Responsibility |
|---|---|---|---|---|
| `product-coordinator` | primary | `top` / high | Full (owns git/ops/gates) | Orchestrator, product decisions, main-model panel verification & refutation, merges, deploys |
| `product-strategist` | subagent | `top` / high | Docs/Web (no Bash) | Proposals, JTBD, segments, beachhead, competitors, value prop/curve, growth loops |
| `research-scout` | subagent | `fast` / low | **Read + Web only** (no edits/Bash) | Parallel dated source/competitor gathering feeding `product-strategist` |
| `app-builder` | subagent | `mid` / medium | Code in scoped worktree (no prod ops) | Feature builds, UI screens, Supabase, Clerk, auth, envs, embedded agents, MCP, email, analytics, monitoring, legal pages |
| `test-verifier` | subagent | `mid` / medium | Tests & docs + local suites | Truthful test harnesses, 7-state coverage, coverage maps, regression pinning, app docs |
| `harness-maintainer` | subagent | `mid` / medium | Agent config, hooks, scripts | `AGENTS.md`/`CLAUDE.md` budgets, guardrail hooks, flight-deck, handover, retro, Windows shell |
| `work-editor` | subagent | `fast` / low | Draft files + `check.py` | Humanizing prose & UI microcopy (`work-humanizer` + `product-craft` Group 6) |
| `independent-reviewer` | subagent | `top` / high | **Read-only** (no Edit/Write/Bash/Web) | Review Panel Lead Lens: adversarial reasoning, architecture, authz/tenant invariants, state races |
| `independent-reviewer-mid` | subagent | `mid` / medium | **Read-only** (no Edit/Write/Bash/Web) | Review Panel Flow Lens: contract/API/DB boundaries, error paths, edge cases, integration drift |
| `independent-reviewer-fast` | subagent | `fast` / low | **Read-only** (no Edit/Write/Bash/Web) | Review Panel Surface Lens: broad mechanical/null/secret/doc-drift/UI-craft hygiene sweep |
| `security-perf-auditor` | subagent | `top` / high | **Read-only** (parallel) | Audit Panel Deep Lens: threat model, exploit chains, cross-tenant bypasses, architectural perf |
| `security-perf-auditor-mid` | subagent | `mid` / medium | **Read-only** (parallel) | Audit Panel Route/Query Lens: `permissions.md` route matrix, N+1/indexes, idempotency, retries |
| `security-perf-auditor-fast` | subagent | `fast` / low | **Read-only** (parallel) | Audit Panel Pattern Lens: secrets, unsafe sinks, CSP/headers, debounce/throttle, cold start |

## Model Tier Mapping

Pass `--model-top`, `--model-mid`, and `--model-fast` to `scripts/install_single_harness.py` so every agent definition binds directly to its tier in your harness (`commandcode`, `claude`, `grok`, `codex`, `opencode`, `fx`, `capy`). On Capy the ids land in the briefs and in `start.model.model_id`; omit them and every subagent inherits the thread's model. See `workflows/multi-tier-panels.md` for why writers stay single-tier/worktree while read-only reviewers and auditors fan out across all 3 tiers.
