# AGENTS.md

Instructions for every coding agent working in `unified-product-engineering`. This repository is a **skill package**: one lean router (`SKILL.md`), 13 source agent definitions (`agents/`), 5 workflow guides (`workflows/`), 39 on-demand modules (`modules/`), 5 Python scripts (`scripts/`), and one native Capy hook plugin (`capy-plugin/`). It installs into eight targets: Command Code, Claude Code, Grok, Codex, OpenCode, fx, Capy, and generic.

When a rule here and an installed skill disagree, this file wins for the repository; the skill wins for the product being built.

## Commands

- Validate everything: `python3 scripts/validate_unified.py`
- Regression tests: `python3 scripts/test_scripts.py`
- Capy hook guards: `node --test capy-plugin/hooks.test.mjs`
- Install smoke test: `python3 scripts/install_single_harness.py --target capy --scope project --project-dir /tmp/upe-smoke --dry-run --emit-agents-snippet`

Run the first three before claiming a change is done.

## Layout

| Path | Holds | Change it when |
|---|---|---|
| `SKILL.md` | The only router; must stay under 12,000 bytes | A module, agent, or workflow is added or renamed |
| `agents/*.md` | The 13 agent definitions; the single source for every harness | An agent's boundary, tier, or tools change |
| `workflows/*.md` | Pipelines, handoff contract, panel rules, harness matrix, Capy guide | A process changes for every harness |
| `modules/<domain>/<module>/MODULE.md` | On-demand depth, `references/`, `scripts/`, `receipts.md` | The procedure itself changes |
| `scripts/install_single_harness.py` | Per-harness rendering, install, uninstall | A harness changes its layout or schema |
| `scripts/validate_unified.py` | Structure, counts, licence, per-harness schema checks | A new invariant should fail the build |
| `capy-plugin/` | Capy-native hooks, `POLICY`, Node tests | A repo-wide rule must hold in code |

## Rules

- **One source of truth per agent.** Edit `agents/*.md`; never hand-edit a rendered brief or an installed agent file. The installer renders every target from the frontmatter.
- **A harness change touches every surface.** Adding or renaming a target means updating `ALL_HARNESSES`, `resolve_install_targets`, the validator loop, the tests, `README.md`, `HOW-TO-USE.md`, `workflows/harness-compatibility.md`, and (for Capy) `workflows/capy.md`.
- **Keep counts honest.** 13 agents, 39 modules, 5 workflows, 8 targets. The validator fails when a count, a router path, or a roster entry drifts.
- **Progressive disclosure is the architecture.** Never tell a session to read all 39 modules; load only the 1–3 that match the step.
- **Prove claims with a command.** A test, validator run, or dry-run output, not a sentence.
- **Licences stay split.** Original work is MIT; the product-craft vocabulary is CC BY 4.0 with the notices in `THIRD_PARTY_NOTICES.md`.

## Router

| When you are | The rule that applies | Open |
|---|---|---|
| Changing an agent's behaviour | Edit the source definition once; every harness renders from it | `agents/<name>.md`, then `scripts/install_single_harness.py` |
| Adding or changing a harness | Renderer, resolver, validator, tests, and both docs tables move together | `workflows/harness-compatibility.md` |
| Working on Capy support | Skills are folders, subagents are prompts, hooks are plugins | `workflows/capy.md` |
| Writing or editing modules | Match the existing MODULE.md header and path-rule line | `modules/<domain>/<module>/MODULE.md` |
| Touching the review scripts | Preserve the panel contract and the exit codes | `scripts/prepare_review_subject.py`, `workflows/multi-tier-panels.md` |
| Adding a repo-wide guard | A hook holds it; prose does not | `capy-plugin/hooks.js`, `modules/agent-harness/guardrail-hooks/MODULE.md` |
