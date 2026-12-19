# How to Use `unified-product-engineering`

This guide covers installing, wiring, invoking, and operating the single-skill + 13-sub-agent product engineering suite (featuring 3-tier `top`/`mid`/`fast` review & audit panels adjudicated by the main model) inside **one CLI/harness** (Command Code, Claude Code, Grok Build, Codex, OpenCode, Capy, or `fx`).

For a concrete, step-by-step example of shipping a real feature from prompt to production inside **Command Code**, read [`WALKTHROUGH.md`](WALKTHROUGH.md).

---

## 1. Three-Step Quickstart

### Step 1 — Install for your harness

Clone the repository and run `scripts/install_single_harness.py`:

```bash
git clone https://github.com/malikshi/unified-product-engineering.git /tmp/unified-product-engineering
INST=/tmp/unified-product-engineering/scripts/install_single_harness.py

# Command Code (project-local .commandcode/ — use --scope user for ~/.commandcode/)
python3 "$INST" --target commandcode --scope project --project-dir /path/to/repo \
  --model-top <top-model> --model-mid <mid-model> --model-fast <fast-model> \
  --emit-agents-snippet

# Or install into any combination of supported harnesses (or `--target all`):
# commandcode | claude | grok | codex | opencode | fx | capy | generic
python3 "$INST" --target commandcode,claude,opencode,fx --scope user --emit-agents-snippet

# Capy: project skill + 13 subagent briefs + always-apply router rule
python3 "$INST" --target capy --scope project --project-dir /path/to/repo --emit-agents-snippet

# Capy: Drive install, visible to every thread in that Drive scope without a commit
python3 "$INST" --target capy --scope user --capy-drive-location user-malikshi
```

> **Safe & reversible:** Add `--dry-run` to preview every destination path before writing, or `--uninstall` to cleanly remove only `unified-product-engineering` and its 13 managed agents (leaving your other custom agents untouched). The installer automatically injects each harness's resolved `Skill root` path into every rendered agent so fresh sub-agents always find `modules/`, `workflows/`, and `scripts/`.
>
> **Capy specifics:** Capy reads repository skills from `.agents/skills/` and has no user-level skills folder, so `--scope user` writes into a Capy Drive location (auto-detected when there is exactly one `user-*` drive). Capy registers no agent files either: the 13 agents become ready-to-paste briefs under `.capy/subagents/`, and a project install also writes `.capy/rules/unified-product-engineering.md` with `alwaysApply: true` as the router. Full contract: [`workflows/capy.md`](workflows/capy.md).

### Step 2 — Wire your repository's `AGENTS.md`

Paste the table printed by `--emit-agents-snippet` into your repository's root `AGENTS.md` (if you use Claude Code, keep `CLAUDE.md` as `@AGENTS.md` so both stay synced). **Capy users:** a project install already wrote `.capy/rules/unified-product-engineering.md`, which Capy injects at thread start; use the snippet or the rule, not both.

Why this matters:
- **OpenAI Codex** only spawns custom `.codex/agents/*.toml` sub-agents when explicitly directed by the prompt, `AGENTS.md`, or a skill.
- **All harnesses** benefit from one short routing table reminding the primary session to dispatch specialists and specify UI requirements with concrete `product-craft` terms + numeric thresholds.

### Step 3 — Verify installation

```bash
# Validate the installed skill bundle (example for Command Code project install)
python3 .commandcode/skills/unified-product-engineering/scripts/validate_unified.py

# Codex users: also verify TOML agent loading
codex doctor

# Capy users: validate the install, then the bundled hook guards
python3 .agents/skills/unified-product-engineering/scripts/validate_unified.py
node --test capy-plugin/hooks.test.mjs
```

---

## 2. How to Invoke Across All 7 Harnesses

| Harness | Launch CLI | Invoke Skill / Workflow | Spawn / Target Specific Sub-Agent |
|---|---|---|---|
| **Command Code** | `cmd` (Windows: `cmdc`) | `/unified-product-engineering <task>` or natural language | Ask coordinator to dispatch `@app-builder`, `@independent-reviewer`, etc. (`.commandcode/agents/*.md`) |
| **Claude Code** | `claude` | `/unified-product-engineering <task>` or natural language | Coordinator spawns via `Agent` tool using `.claude/agents/*.md` |
| **Grok Build** | `grok` | Reference `unified-product-engineering` or describe task | Coordinator dispatches `.grok/agents/*.md` (`readonly: true` on reviewers) |
| **OpenAI Codex** | `codex` | `$unified-product-engineering <task>` | Coordinator spawns `.codex/agents/*.toml` (prompt/`AGENTS.md` directs delegation) |
| **OpenCode** | `opencode` | Mention `unified-product-engineering` or switch to `product-coordinator` | `product-coordinator` (`mode: primary`) spawns `mode: subagent` specialists |
| **`fx` (`fx.sh`)** | `fx` | `$unified-product-engineering <task>` or `/skills` | `subagent` tool using `.fx/agents/<name>/profile.json` + `prompt.md` |
| **Capy** | a Capy thread (cloud machine or paired device) | `$unified-product-engineering <task>` in the message box, or ask in plain words | `subagent.create` with the brief in `.capy/subagents/<name>.md`: `shared` machine for read-only panels, `fresh` for writers |

> **Explicit-only modules (`*`):** Five workflows never auto-trigger because they write broad artifacts or change your setup. Ask for them by name when you want them:
> - `start-here` — orient where the repo stands and what comes next
> - `ship-check` — full end-to-end pre-ship audit + reviewer-ready shipping packet
> - `static-audit` — standalone read-only security or performance static audit
> - `handover` — disk-reconciled handover note for a fresh session
> - `retro` — turn session friction into a verified rule, hook, or script fix

---

## 3. Copy-Paste Prompt Recipes

### A. Starting fresh or lost in a repo
```text
/unified-product-engineering start-here
We want to build <1-sentence product idea / next milestone>. Tell me where the repo stands and what we should do next.
```

### B. Turning a rough idea into a sourced proposal
```text
Use unified-product-engineering (`product-strategist` + `propose` + `product-craft`):
Research <idea>, define the one-sentence JTBD and target time-to-value (< 60s), identify top competitors/substitutes, and propose the first version with key screens.
```

### C. Building a feature with crisp UX craft (Precision over Vibes)
Instead of *"make the settings page smoother"*, pick **3–5 words + thresholds** from `modules/product/product-craft/MODULE.md`:
```text
Use unified-product-engineering (`app-builder` + `ui-design` + `product-craft`):
Build the team members page with:
1. perceived latency < 100ms on role changes using optimistic UI with error rollback toast
2. CLS < 0.1 and tabular numerals for seat counters
3. frequency-gated motion (zero animation on row selection; ease-out 150ms on modal enter)
4. undo over confirm (5s Undo toast for member removal; confirmation dialog only for org deletion)
5. complete state coverage (empty, loading skeleton, error, no-permission, offline)
```

### D. Parallelizing two independent features safely
```text
Use unified-product-engineering (Pipeline B — Staged/Parallel Path):
1. Check file overlap and create two isolated worktrees with `scripts/worktree_manager.py`.
2. Dispatch one `app-builder` for the billing webhook backend and one for the billing UI.
3. Verify zero overlap, merge both into our integration branch, run the full gate yourself, and run a fresh `independent-reviewer` round.
```

### E. Fixing a tricky bug without thrashing
```text
Use unified-product-engineering (Pipeline C — Bug Fix):
Reproduce <bug> with a failing regression test via `test-verifier` first, apply the minimal root-cause fix via `app-builder` (2-strike stop-and-diagnose rule if it fails twice), verify the suite yourself, then run a short fresh `independent-reviewer` round before pushing.
```

### F. Running a fresh 3-tier independent review panel before push or release
```text
Run a 3-tier independent review panel on `origin/prod..HEAD` using `scripts/prepare_review_subject.py --panel` (scratch dir `/tmp/review-001` outside the repo), spawn `independent-reviewer` (top), `independent-reviewer-mid` (mid), and `independent-reviewer-fast` (fast) in parallel with only their respective `reviewer-prompt-{top,mid,fast}.md`, verify all 3 reports with `--verify-panel`, then verify every consensus (3/3, 2/3) and minority (1/3) finding directly against disk before deciding fixes.
```

### G. Full pre-ship packet before launching
```text
/unified-product-engineering ship-check
Check for doc/coverage-map overwrites first, run correctness + parallel security/performance audits + fresh unsteered independent review, and compile the Shipping Packet for my sign-off.
```

### H. Closing a long session cleanly
```text
/unified-product-engineering handover
Reconcile with git status and real disk evidence first so tomorrow's fresh session can resume immediately.
```

---

## 4. Helper Scripts Reference (`<skill-root>/scripts/`)

| Script | Purpose | Common Command |
|---|---|---|
| `install_single_harness.py` | Install skill + harness-adapted agents (Capy: skill + briefs + router rule) | `python3 scripts/install_single_harness.py --target commandcode --scope project --project-dir . --emit-agents-snippet` |
| `worktree_manager.py` | Isolate parallel `app-builder` / review checkouts & protect linked `node_modules` | `python3 scripts/worktree_manager.py create --repo . --name feat-ui --base HEAD`<br>`python3 scripts/worktree_manager.py overlap --repo . --base main --ref-a wt/feat-api --ref-b wt/feat-ui`<br>`python3 scripts/worktree_manager.py remove --repo . --path ../repo-feat-ui` |
| `prepare_review_subject.py` | Build mechanical git subject + 3-tier lens prompts, verify reports & generate `panel-synthesis.md` | `python3 scripts/prepare_review_subject.py --brief /tmp/r1/brief.md --cwd . --subject origin/prod..HEAD --out-dir /tmp/r1 --panel`<br>`python3 scripts/prepare_review_subject.py --verify-panel /tmp/r1` |
| `validate_unified.py` | Self-test router, agents, 39 modules, 65 craft terms, all 7 harness schemas, and Python syntax | `python3 scripts/validate_unified.py` |
| `test_scripts.py` | Automated regression tests for installer safety, skill-root injection, review panel verification, and worktree guards | `python3 scripts/test_scripts.py` |

---

## 5. Common Pitfalls to Avoid

1. **Letting the builder review its own code:** Never ask the same thread or `app-builder` session to clear its diff. Always use `prepare_review_subject.py` + a brand-new read-only `independent-reviewer`.
2. **Putting review scratch files inside the git repo:** Always pass `--out-dir /tmp/review-NNN` (outside the repository) so `subject.md` and `round-NNN.md` are never accidentally committed or treated as untracked changes.
3. **Accepting a short "LGTM" review:** A genuine clean review argues what files and flows it checked over >= 800 characters (`>= 500` for `fast`). Always run `--verify-panel` (or `--verify-report` for a single-agent hotfix); exit `2` means the round failed and must be rerun.
4. **Two sub-agents editing one checkout simultaneously:** Always use `worktree_manager.py create` for parallel writers, and `worktree_manager.py remove` when tearing down so symlinked/junctioned `node_modules` cannot wipe your main checkout.
5. **Bulk-loading modules:** Never ask an agent to "read all 39 modules." The entire point of this single-skill architecture is progressive disclosure—load only the 1–3 `MODULE.md` files that match the active step.
6. **Symlinking into `~/.fx/skills/`:** `fx` ignores symlinks in `~/.fx/skills/`; always install with `install_single_harness.py` (which copies real files).
7. **Expecting a Capy `fresh` subagent to see an uncommitted skill:** Capy reads repository skills from the branch a thread starts from, and a fresh machine checks out pushed commits only. Commit the install, or use the Drive (`--scope user`) install. Running threads do not pick up a skill added after they started.
8. **Trusting a Capy reviewer's tool boundary:** Capy applies no per-subagent tool allowlist, so a read-only panel is held by its brief. Read the returned diff before trusting the report, and rerun a round that edited files.
9. **Opening PRs with `gh pr create` inside Capy:** CI and review wakes attach only to PRs opened with `pr_create`; `gh` loses the thread and the review routing.
