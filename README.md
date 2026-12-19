# unified-product-engineering (7-Harness Single-Skill & Sub-Agent Edition)

Blends all **38 skills** from [phuryn/product-engineering](https://github.com/phuryn/product-engineering) (MIT License, Paweł Huryn) with the **65-word product craft vocabulary** (57 product words + 8 UI-leaking system words) from [sorrycc/product-words](https://github.com/sorrycc/product-words) (CC BY 4.0 © sorrycc) into **1 context-lean skill + 13 native sub-agents (with 3-tier `top`/`mid`/`fast` review & audit panels) + 5 workflow guides + 39 on-demand modules** natively adapted for **Command Code, Claude Code, Grok Build, Codex, OpenCode, Capy, and fx (`fx.sh`)**.

## Supported Harnesses (`workflows/harness-compatibility.md`)

| Harness | `--target` | Installed Layout |
|---|---|---|
| **Command Code** (`cmd`/`cmdc`) | `commandcode` | `.commandcode/skills/` + `.commandcode/agents/*.md` (`reasoningEffort`, snake_case tool IDs) |
| **Claude Code** | `claude` | `.claude/skills/` + `.claude/agents/*.md` (`effort`, `mcp__*` deny, `omitClaudeMd: true` on reviewers) |
| **Grok Build** | `grok` | `.grok/skills/` + `.grok/agents/*.md` (Terminal UI; `--grok-surface both` adds `.cursor/`) |
| **OpenAI Codex** | `codex` | `.agents/skills/` + `.codex/agents/*.toml` (official skill path + native TOML `sandbox_mode`) |
| **OpenCode** | `opencode` | `.opencode/skills/` + `.opencode/agents/*.md` (OpenCode 2.0 native `permissions:` array) |
| **fx (`fx.sh`)** | `fx` | `.fx/skills/` + `.fx/agents/<name>/{profile.json,prompt.md}` (real copies, `mcp_servers: []` on reviewers) |
| **Capy** | `capy` | `.agents/skills/` + `.capy/subagents/*.md` ready-to-paste briefs + `.capy/rules/*.md` always-apply router; `--scope user` installs into Capy Drive; native hook plugin in `capy-plugin/` ([guide](workflows/capy.md)) |
| **Generic** | `generic` | `.agents/skills/` + `.agents/agents/*.md` |

## What's Inside

- **1 Lean Router (`SKILL.md`, ~11.2 KB):** Spends 1 skill slot across all 39 modules loaded strictly on demand.
- **Blended Product Craft (`modules/product/product-craft/`):** Turns vague feelings ('smoother', 'cleaner') into verifiable behavioral acceptance criteria with numeric thresholds (`perceived latency <100ms`, `Doherty <400ms`, `CLS <0.1`, `frequency-gated motion`, `undo over confirm`, `complete state coverage`, `friction log`, `paper cuts`, `backoff with jitter`, `feature flag`), wired directly into `handoff-contract.md`, `execution-pipelines.md`, `ui-design`, and 6 sub-agents.
- **13 Native Sub-Agents (`agents/*.md`):** Single primary adjudicator (`product-coordinator`), 3-tier parallel review panel (`independent-reviewer`, `-mid`, `-fast`), 3-tier parallel static audit panel (`security-perf-auditor`, `-mid`, `-fast`), 2-tier discovery (`research-scout` → `product-strategist`), plus `app-builder` (worktree-parallel), `test-verifier`, `harness-maintainer`, and `work-editor`.
- **5 Workflow Guides (`workflows/`):** `execution-pipelines.md`, `handoff-contract.md`, `multi-tier-panels.md`, `harness-compatibility.md`, and `capy.md` (Capy's skill discovery, prompt-only subagents, shared/fresh placement, Drive installs, and native hooks).
- **Operator Manual & Real Walkthrough:** [`HOW-TO-USE.md`](HOW-TO-USE.md) (quickstart, 7-harness invocation table, copy-paste prompt recipes, script reference, pitfalls) and [`WALKTHROUGH.md`](WALKTHROUGH.md) (end-to-end multi-tenant feature shipped in **Command Code**, from `start-here` and `product-craft` through parallel worktrees, fresh `independent-reviewer`, `ship-check`, `release-gate`, and `retro`).
- **5 Verified Scripts (`scripts/`):** `install_single_harness.py` (with automatic per-harness `Skill root` injection & `--uninstall`), `prepare_review_subject.py`, `worktree_manager.py`, `validate_unified.py`, and `test_scripts.py`.
- **Capy Hook Plugin (`capy-plugin/`):** a native `@capy/plugin-sdk` plugin that refuses a bare force push, a direct push to a protected branch, and a commit-identity override, with its guard logic tested under plain Node (`node --test capy-plugin/hooks.test.mjs`).

## Quick Install

```bash
git clone https://github.com/malikshi/unified-product-engineering.git /tmp/unified-product-engineering
INST=/tmp/unified-product-engineering/scripts/install_single_harness.py

# Install into ALL 7 harnesses globally (add --scope project --project-dir /repo for project-local)
# Capy's global install goes to your personal Capy Drive, and is skipped with a warning
# when no single user-* drive is detected (pass --capy-drive-location to name one).
python3 "$INST" --target all --scope user --emit-agents-snippet

# Capy: project skill + 13 subagent briefs + always-apply router rule
python3 "$INST" --target capy --scope project --project-dir /path/to/repo --emit-agents-snippet

# Capy: Drive install, so every thread in that scope sees the skill without a commit
python3 "$INST" --target capy --scope user --capy-drive-location user-malikshi

# Or pick specific harnesses with custom model-tier mapping:
python3 "$INST" --target commandcode,opencode,fx --scope project --project-dir /path/to/repo \
  --model-top nexrouter/opus-model --model-mid nexrouter/sonnet-model --model-fast nexrouter/haiku-model \
  --emit-agents-snippet

# Preview without writing files:
python3 "$INST" --target claude,grok,codex --scope user --dry-run
```

## Verify Everything

```bash
python3 scripts/validate_unified.py
python3 scripts/test_scripts.py
node --test capy-plugin/hooks.test.mjs
```

## License & Attribution

This repository is an independent community adaptation maintained by **Ibnu Malik Al Kusaeri (`malikshi`)**. It is not affiliated with or endorsed by Paweł Huryn (The Product Compass) or `sorrycc`.

| Scope | License | Details |
|---|---|---|
| Original scripts, single-harness architecture, `SKILL.md`, `agents/*`, `workflows/*`, docs, and the 38 adapted modules from [`phuryn/product-engineering`](https://github.com/phuryn/product-engineering) (Copyright (c) 2026 Pawel Huryn) | **MIT License** | [`LICENSE`](LICENSE) |
| Adapted 65-word product craft vocabulary in `modules/product/product-craft/` from [`sorrycc/product-words`](https://github.com/sorrycc/product-words) (Copyright © `sorrycc`) | **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)** | [`LICENSES/CC-BY-4.0.txt`](LICENSES/CC-BY-4.0.txt) · [`modules/product/product-craft/LICENSE`](modules/product/product-craft/LICENSE) |

Full upstream commit SHAs, copyright notices, modification disclosures, and warranty/no-endorsement terms are documented in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
