---
name: unified-product-engineering
description: "Single-harness unified product engineering suite (1 skill + 13 native sub-agents with 3-tier top/mid/fast review & audit panels + 5 workflow guides + 39 on-demand modules) for Command Code, Claude Code, Grok Build, Codex, OpenCode, Capy, and fx. Runs idea-to-production inside one CLI/harness with structured handoffs, worktree isolation, 65-word product craft, SaaS stack, truthful tests, multi-tier static audits & independent reviews adjudicated by the main model, and release gates."
license: MIT AND CC-BY-4.0
metadata:
  maintainer: Ibnu Malik Al Kusaeri (malikshi)
  upstream_authors: Pawel Huryn (MIT), sorrycc (CC-BY-4.0)
  source: https://github.com/phuryn/product-engineering + https://github.com/sorrycc/product-words
  agents: 13
  modules: 39
---

# Unified Product Engineering

Single-harness suite consolidating **39 modules** (including the 65-word `product-craft` behavioral vocabulary) behind **1 lean router**, **13 native sub-agents** (`agents/`, including 3-tier `top`/`mid`/`fast` review & audit panels + `research-scout`), and **5 workflow guides** (`workflows/`), verified for **Command Code, Claude Code, Grok Build, Codex, OpenCode, Capy, and fx** (`workflows/harness-compatibility.md`, `workflows/capy.md`, `HOW-TO-USE.md`, `WALKTHROUGH.md`).

## Operating Rules

1. **Orchestrate in one harness:** Run primary work as `product-coordinator`. Follow `workflows/execution-pipelines.md` and dispatch only the specialist sub-agent(s) needed. On Capy, subagents are prompts rather than registered files: launch the briefs `--target capy` installs under `.capy/subagents/` (read-only panels on a `shared` machine, writers on `fresh`), per `workflows/capy.md`.
2. **Load on demand:** Read only the matching `modules/<domain>/<module>/MODULE.md` (`<skill dir>`); open its local `references/*`, `receipts.md`, `templates/*`, or `scripts/*` only when instructed. Top-level scripts live at `<skill-root>/scripts/`.
3. **Precision over vibes & structured handoffs:** Translate vague UX/product feelings into 3–5 concrete terms + numeric thresholds (`modules/product/product-craft/MODULE.md`) inside `workflows/handoff-contract.md`. Re-run touched tests on disk before accepting any claim.
4. **3-tier read-only review & audit panels -> main-model verification:** Never clear code in the session that wrote it. Run `scripts/prepare_review_subject.py --panel` outside the repo, spawn `independent-reviewer` (`top`), `-mid`, and `-fast` in parallel with isolated lens prompts (and 3-tier `security-perf-auditor` panels for `ship-check`), run `--verify-panel`, then verify **every** `3/3`, `2/3`, and `1/3` minority finding against disk in `product-coordinator` (`workflows/multi-tier-panels.md`).
5. **Worktree isolation & 2-strike recovery:** Check overlap and isolate concurrent `app-builder` writers via `scripts/worktree_manager.py`. After 2 failed fixes on the same bug, stop patching and diagnose root cause or escalate (`mid` → `top`).
6. **Explicit-only (`*`):** Run `start-here`, `ship-check`, `handover`, `retro`, or `static-audit` only when requested (or `static-audit` inside `ship-check`).
7. **Mandatory cross-triggers:** Any UI screen/mock → also load `ui-design` + `product-craft`. Any deploying push/release → load `release-gate` + fresh `independent-reviewer`.

## Pipelines (`workflows/execution-pipelines.md`)

| Journey | Flow |
|---|---|
| **A. Idea → Release** | `research-scout` → `product-strategist` → owner OK → `app-builder` + `test-verifier` → 3-tier review panel → `release-gate` |
| **B. Feature / Change** | Fast path (`product-coordinator`) or worktree `app-builder` → `test-verifier` → 3-tier review panel → coordinator verify |
| **C. Bug Fix** | Failing test (`test-verifier`) → scoped fix (`app-builder`) → 2-strike diagnosis → review panel → coordinator verify |
| **D. Pre-Ship (`ship-check`)** | Docs/context → correctness → 3-tier `security-perf-auditor` panels → 3-tier review panel → coordinator adjudicate → packet |

## Agents (`agents/`)

| Agent | Mode / Tier | Boundary | File |
|---|---|---|---|
| `product-coordinator` | primary / `top` | Full (decisions, triage, merges, deploys, gates) | `agents/product-coordinator.md` |
| `product-strategist` | subagent / `top` | Read/Write docs + Web (no Bash) | `agents/product-strategist.md` |
| `research-scout` | subagent / `fast` | **Read + Web only** (parallel source gatherer) | `agents/research-scout.md` |
| `app-builder` | subagent / `mid` | Scoped worktree Read/Write/Bash (no prod ops) | `agents/app-builder.md` |
| `test-verifier` | subagent / `mid` | Tests, docs & local test suites | `agents/test-verifier.md` |
| `independent-reviewer` | subagent / `top` | **Read-only** panel lead (adversarial/arch) | `agents/independent-reviewer.md` |
| `independent-reviewer-mid` | subagent / `mid` | **Read-only** panel worker (flows/contracts) | `agents/independent-reviewer-mid.md` |
| `independent-reviewer-fast` | subagent / `fast` | **Read-only** panel worker (surface/hygiene) | `agents/independent-reviewer-fast.md` |
| `security-perf-auditor` | subagent / `top` | **Read-only** audit lead (threats/arch perf) | `agents/security-perf-auditor.md` |
| `security-perf-auditor-mid` | subagent / `mid` | **Read-only** audit worker (routes/queries) | `agents/security-perf-auditor-mid.md` |
| `security-perf-auditor-fast` | subagent / `fast` | **Read-only** audit worker (pattern sweep) | `agents/security-perf-auditor-fast.md` |
| `harness-maintainer` | subagent / `mid` | `AGENTS.md`, hooks, handover, retro, shell | `agents/harness-maintainer.md` |
| `work-editor` | subagent / `fast` | Draft prose + `check.py` | `agents/work-editor.md` |

On Capy these files are source definitions: `--target capy` renders each into a launchable brief under `.capy/subagents/` (project) or `<skill-root>/capy/subagents/` (Drive), carrying its `shared`/`fresh` placement and its tier's model id (`workflows/capy.md`).

## Module Index (39 Modules — `*` = explicit-only)

| Module | Agent | Trigger | Path |
|---|---|---|---|
| `start-here` `*` | `product-coordinator` | Orient work & next lifecycle step | `modules/product/start-here/MODULE.md` |
| `product-craft` | `product-coordinator` | 65 verifiable UX/product/system terms, thresholds, friction logs & state matrix | `modules/product/product-craft/MODULE.md` |
| `propose` | `product-strategist` | Research idea; sourced proposal + key screens | `modules/product/propose/MODULE.md` |
| `market-segments` | `product-strategist` | 3–5 customer segments, jobs, pains & fit | `modules/product/market-segments/MODULE.md` |
| `beachhead-segment` | `product-strategist` | Score & pick first segment to win | `modules/product/beachhead-segment/MODULE.md` |
| `competitor-analysis` | `product-strategist` | Competitor/substitute dossiers & differentiation | `modules/product/competitor-analysis/MODULE.md` |
| `value-proposition` | `product-strategist` | 6-part value proposition | `modules/product/value-proposition/MODULE.md` |
| `value-curve` | `product-strategist` | Value curve on top segment needs + price | `modules/product/value-curve/MODULE.md` |
| `growth-loops` | `product-strategist` | Compounding viral/usage/collab/UGC/referral loops | `modules/product/growth-loops/MODULE.md` |
| `app-lifecycle` | `product-coordinator` | Stage-by-stage SaaS path & done-when gates | `modules/app-stack/app-lifecycle/MODULE.md` |
| `ui-design` | `app-builder` | Mandatory for any screen, component, or visual mock | `modules/app-stack/ui-design/MODULE.md` |
| `supabase-production` | `app-builder` | Server keys, deny-all RLS, CLI migrations, backups | `modules/app-stack/supabase-production/MODULE.md` |
| `clerk-production` | `app-builder` | Next.js auth, orgs, roles, billing, CSP & sessions | `modules/app-stack/clerk-production/MODULE.md` |
| `saas-authorization` | `app-builder` | Multi-tenant RBAC, entitlements, tokens & threats | `modules/app-stack/saas-authorization/MODULE.md` |
| `environments` | `app-builder` | Dev/prod split, secrets, domains, backups & incidents | `modules/app-stack/environments/MODULE.md` |
| `embedded-agents` | `app-builder` | Embedded Claude agents (SDK / Messages API / Managed) | `modules/app-stack/embedded-agents/MODULE.md` |
| `mcp-server` | `app-builder` | Remote MCP server, OAuth, registry & ChatGPT plugin | `modules/app-stack/mcp-server/MODULE.md` |
| `transactional-email` | `app-builder` | Idempotent outbox email, receipts & unsubscribe | `modules/app-stack/transactional-email/MODULE.md` |
| `product-analytics` | `app-builder` | Cookieless Clarity/PostHog analytics & read-back | `modules/app-stack/product-analytics/MODULE.md` |
| `uptime-monitoring` | `app-builder` | `/health`, multi-region probes, heartbeats & alerts | `modules/app-stack/uptime-monitoring/MODULE.md` |
| `legal-pages` | `app-builder` | Code-backed privacy/terms/consent held by tests | `modules/app-stack/legal-pages/MODULE.md` |
| `ship-check` `*` | `product-coordinator` | Full pre-ship sequence + shipping packet | `modules/ai-shipping/ship-check/MODULE.md` |
| `release-gate` | `product-coordinator` | Pre-push/deploy gate, preview, promote & rollback | `modules/ai-shipping/release-gate/MODULE.md` |
| `independent-review` | `independent-reviewer` | Fresh read-only review + triage before deploy/release | `modules/ai-shipping/independent-review/MODULE.md` |
| `code-review` | `independent-reviewer` | Correctness-first review with forced probes | `modules/ai-shipping/code-review/MODULE.md` |
| `intended-vs-implemented` | `independent-reviewer` | Audit code vs documented specs & roles | `modules/ai-shipping/intended-vs-implemented/MODULE.md` |
| `static-audit` `*` | `security-perf-auditor` | Parallel static security & performance audits | `modules/ai-shipping/static-audit/MODULE.md` |
| `test-harness` | `test-verifier` | Truthful tests, boundary fakes & regression rules | `modules/ai-shipping/test-harness/MODULE.md` |
| `derive-tests` | `test-verifier` | Coverage map (`tests.md`) & missing tests | `modules/ai-shipping/derive-tests/MODULE.md` |
| `document-app` | `test-verifier` | Write or check system docs from code | `modules/ai-shipping/document-app/MODULE.md` |
| `shipping-artifacts` | `test-verifier` | Reviewable docs (architecture, flows, perms, vars) | `modules/ai-shipping/shipping-artifacts/MODULE.md` |
| `delegation` | `product-coordinator` | Brief quality, tier routing, worktrees & handoffs | `modules/agent-teams/delegation/MODULE.md` |
| `agent-instructions` | `harness-maintainer` | Budgeted `AGENTS.md`/`CLAUDE.md` routers | `modules/agent-harness/agent-instructions/MODULE.md` |
| `guardrail-hooks` | `harness-maintainer` | Turn repeated rule breaks into hooks or scripts | `modules/agent-harness/guardrail-hooks/MODULE.md` |
| `flight-deck` | `harness-maintainer` | Compaction-proof status & owner page | `modules/agent-harness/flight-deck/MODULE.md` |
| `handover` `*` | `harness-maintainer` | Disk-reconciled handover for a fresh session | `modules/agent-harness/handover/MODULE.md` |
| `retro` `*` | `harness-maintainer` | Turn session friction into a verified setup fix | `modules/agent-harness/retro/MODULE.md` |
| `windows-agent-shell` | `harness-maintainer` | Git Bash paths, PowerShell quoting & CRLF fixes | `modules/agent-harness/windows-agent-shell/MODULE.md` |
| `work-humanizer` | `work-editor` | Humanize AI-sounding prose (`check.py`) | `modules/work-humanizer/work-humanizer/MODULE.md` |
