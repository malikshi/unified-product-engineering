# Third-Party Notices & License Boundaries

`unified-product-engineering` is an independent community consolidation and single-harness adaptation maintained by **Ibnu Malik Al Kusaeri (`malikshi`)**.

It combines original code/documentation with two upstream open-source projects, each retained under its own license. **No upstream author endorses or is affiliated with this repository.**

---

## License Scope Summary

| Path / Component | License | Copyright / Attribution |
|---|---|---|
| `SKILL.md`, `agents/*`, `workflows/*`, `scripts/*`, `README.md`, `HOW-TO-USE.md`, `WALKTHROUGH.md` | **MIT** (`LICENSE`) | Copyright (c) 2026 Ibnu Malik Al Kusaeri (`malikshi`); portions derived from Pawel Huryn |
| `modules/*` *(all 38 modules except `modules/product/product-craft/`)* | **MIT** (`LICENSE`) | Copyright (c) 2026 Pawel Huryn (`phuryn/product-engineering`), with single-harness adaptations by Ibnu Malik Al Kusaeri (`malikshi`) |
| `modules/product/product-craft/references/vocabulary.md` and adapted terminology in `modules/product/product-craft/` | **CC BY 4.0** (`LICENSES/CC-BY-4.0.txt`) | Copyright © `sorrycc` (`sorrycc/product-words`), adapted by Ibnu Malik Al Kusaeri (`malikshi`) |

> **Important:** Material adapted from `sorrycc/product-words` remains licensed under **CC BY 4.0** (`https://creativecommons.org/licenses/by/4.0/`). Nothing in the root MIT `LICENSE` removes or restricts downstream CC BY 4.0 permissions or attribution requirements for that adapted material.

---

## 1. `phuryn/product-engineering` (MIT License)

- **Upstream Repository:** https://github.com/phuryn/product-engineering
- **Upstream Commit:** `dac1580f8adaa3c4f63f2a2bd4d6b032d892bb24`
- **Original Author & Copyright:** Copyright (c) 2026 Pawel Huryn (The Product Compass, https://www.productcompass.pm)
- **License:** MIT License (full text preserved in [`LICENSE`](LICENSE))
- **Covered Files:** All 38 engineering, product, app-stack, shipping, harness, and humanizer modules under `modules/` (excluding `modules/product/product-craft/`).
- **Modifications Made:**
  - Consolidated 6 multi-plugin packs (38 separate `SKILL.md` skills) into one progressive-disclosure router (`SKILL.md`) with sub-skills renamed to `MODULE.md` to occupy 1 skill slot.
  - Replaced external multi-CLI wrappers (`agy.py`, `claude_agent.py`, `codex.py`, `test_agy.py`, `review.py`) with single-harness native sub-agent orchestration (`agents/*.md`, `scripts/prepare_review_subject.py`, `scripts/worktree_manager.py`, `scripts/install_single_harness.py`) supporting Command Code, Claude Code, Grok Build, Codex, OpenCode, Capy, and `fx`.
  - Updated legacy `/plugin:skill` and `$plugin:skill` invocation strings in active module docs to unified single-skill invocations and clarified `<skill dir>` vs `<skill-root>` path resolution.
  - Added cross-references to `modules/product/product-craft/` in `ui-design`, `workflows/`, and `agents/`.

---

## 2. `sorrycc/product-words` (CC BY 4.0)

- **Upstream Repository:** https://github.com/sorrycc/product-words
- **Upstream Commit:** `7d3944ae8c2fc717a07ec90779525fc0fddb47ef`
- **Original Author & Copyright:** Copyright © `sorrycc`
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
  - Canonical License URI: https://creativecommons.org/licenses/by/4.0/
  - Full Legal Code: [`LICENSES/CC-BY-4.0.txt`](LICENSES/CC-BY-4.0.txt)
  - Directory Notice: [`modules/product/product-craft/LICENSE`](modules/product/product-craft/LICENSE)
- **Covered Files:** `modules/product/product-craft/references/vocabulary.md`, plus adapted taxonomy terms referenced in `modules/product/product-craft/MODULE.md`, `modules/product/product-craft/references/friction-and-papercuts.md`, `workflows/`, and `agents/`.
- **Modifications Made (per CC BY 4.0 § 3(a)(1)(B)):**
  - Extracted Sections 1–8 (57 product words across 7 groups + 8 UI-leaking system words) and Notes on sources from `sorrycc/product-words`'s `README.md` into `modules/product/product-craft/references/vocabulary.md`.
  - Authored `modules/product/product-craft/MODULE.md` (single-harness routing table, Top 10 checklist, and brief-rewrite discipline) and `modules/product/product-craft/references/friction-and-papercuts.md` (friction log, 7-state specimen matrix, and paper-cuts checklist).
  - Integrated specific vocabulary terms and numeric thresholds into `workflows/handoff-contract.md`, `workflows/execution-pipelines.md`, `modules/app-stack/ui-design/MODULE.md`, and the native sub-agent prompts in `agents/`.
- **Warranty Disclaimer (per CC BY 4.0 § 5):** Provided "as-is" without representations or warranties of any kind.
- **No Endorsement (per CC BY 4.0 § 2(a)(6)):** `sorrycc` does not endorse this repository, its maintainers, or these adaptations.
