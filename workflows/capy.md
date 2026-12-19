# Capy Harness Guide (`--target capy`)

Capy is not a CLI: a thread runs on a cloud machine or on a paired device, and the product around the model decides where skills, instructions, subagents, and hooks live. Three facts shape this install:

1. **Skills are folders Capy discovers**, at `.agents/skills/<name>/` in a repository or `skills/<name>/` in a Drive scope.
2. **Subagents are prompts, not registered definitions.** Capy ignores third-party subagent files; the coordinator drafts each subagent with `subagent.create` and a full prompt.
3. **Instructions are `AGENTS.md` plus glob rules**, and hooks only exist inside a plugin.

Read from [docs.capy.ai](https://docs.capy.ai) on `2026-12-19`. Correct a line here when Capy changes the behaviour, and keep its date.

---

## 1. What Capy reads, and what it ignores

| Surface | Location | Behaviour |
|---|---|---|
| Repository skill | `.agents/skills/<name>/SKILL.md` (preferred) or `.claude/skills/<name>/SKILL.md` | Read from the branch the thread starts from. A thread on your own computer reads them from disk |
| Drive skill | `<drive>/skills/<name>/SKILL.md` | On demand in every thread in that scope: organization, project, personal, project + personal |
| Plugin skill | `skills/<name>/SKILL.md` inside an installed plugin | Cloud machines where the plugin is available |
| Root instructions | `AGENTS.md`, falling back to `CLAUDE.md` | Loaded at thread start |
| Nested instructions | `AGENTS.md` in any subdirectory | Loaded the first time the agent touches that subtree; deeper wins |
| Glob rules | `.capy/rules/*.{md,mdc}`, `.cursor/rules/*.{md,mdc}` | Need `alwaysApply: true` or a `globs` list |
| Subagents | — | Drafted with `subagent.create`; nothing is read from disk |
| Hooks | `extensions["ai.capy"].hooks` in `plugin.json` | TypeScript or JavaScript in a sandboxed Node subprocess on the thread's machine |

Capy **ignores** skills under `.capy/`, `.cursor/`, `.devin/`, or any skills folder below the repository root, third-party subagent definitions, and shell hook files such as `hooks.json`. A brief filed under `skills/` would be read as a skill, not as an agent; a brief under `.capy/subagents/` is inert data the coordinator opens.

Skill precedence when two share a name: repository, then Drive, then built in, then plugin. Root instructions and skill descriptions share one context budget, so a bloated `AGENTS.md` costs what the skill router costs.

## 2. What `--target capy` installs

**Project scope** (`--scope project`, the default):

```text
.agents/skills/unified-product-engineering/      # the whole package: SKILL.md, agents/, modules/, workflows/, scripts/
.capy/subagents/<agent>.md                        # 13 ready-to-paste subagent briefs
.capy/rules/unified-product-engineering.md        # alwaysApply router rule
```

**User scope** (`--scope user`): Capy documents no user-level skills folder, so the installer writes into a Drive location instead:

```text
~/.capy/drive/<location>/skills/unified-product-engineering/       # a personal or project Drive skill
~/.capy/drive/<location>/skills/unified-product-engineering/capy/subagents/<agent>.md
```

Pass `--capy-drive-location <folder>` when auto-detection cannot pick a drive (several `user-*` locations, or none on a fresh machine); with exactly one personal drive the installer finds it, and otherwise stops with the candidates listed. Files written under `~/.capy/drive/` on a device are published to that Drive, so cloud threads in the same scope see the skill without a commit.

`--emit-agents-snippet` prints an `AGENTS.md` block: use **either** that block **or** the generated `.capy/rules/` file. Both at once means the router is injected twice. `--no-capy-rule` skips the rule when you prefer `AGENTS.md`.

`--uninstall` removes the skill folder, the 13 briefs, and only the rule file it generated, then prunes `.capy/subagents` and `.capy/rules` when they are left empty. Custom briefs and custom rules stay.

## 3. Subagents are prompts, and placement is the isolation

A Capy subagent starts from its prompt alone: it never sees the parent's history, earlier corrections, or the files the parent explored. That is exactly the property a review panel needs, and it is why each brief carries its skill root, its scope, and its reporting contract.

Launch one brief with `subagent.create`:

```text
subagent.create({
  tasks: [{ title: "app-builder: billing webhook", prompt: <brief + task brief> }],
  start: { machine: "fresh" }
})
```

| Placement | Use it for | Why |
|---|---|---|
| `shared` | `independent-reviewer*`, `security-perf-auditor*`, `research-scout` | Reads the parent machine exactly as it stands, uncommitted changes included |
| `fresh` | `app-builder`, `test-verifier`, `harness-maintainer`, `work-editor`, `product-strategist` | Its own machine and clean checkout, so two writers cannot collide |
| `device` | Any writer on a paired-device thread | A fresh sibling worktree on that device instead of a cloud machine |

| Agent | Tier | Placement | Brief |
|---|---|---|---|
| `product-coordinator` | `top` | The thread itself — never spawned | `.capy/subagents/product-coordinator.md` |
| `product-strategist` | `top` | `fresh` | `.capy/subagents/product-strategist.md` |
| `research-scout` | `fast` | `shared` | `.capy/subagents/research-scout.md` |
| `app-builder` | `mid` | `fresh` | `.capy/subagents/app-builder.md` |
| `test-verifier` | `mid` | `fresh` | `.capy/subagents/test-verifier.md` |
| `independent-reviewer` | `top` | `shared` | `.capy/subagents/independent-reviewer.md` |
| `independent-reviewer-mid` | `mid` | `shared` | `.capy/subagents/independent-reviewer-mid.md` |
| `independent-reviewer-fast` | `fast` | `shared` | `.capy/subagents/independent-reviewer-fast.md` |
| `security-perf-auditor` | `top` | `shared` | `.capy/subagents/security-perf-auditor.md` |
| `security-perf-auditor-mid` | `mid` | `shared` | `.capy/subagents/security-perf-auditor-mid.md` |
| `security-perf-auditor-fast` | `fast` | `shared` | `.capy/subagents/security-perf-auditor-fast.md` |
| `harness-maintainer` | `mid` | `fresh` | `.capy/subagents/harness-maintainer.md` |
| `work-editor` | `fast` | `fresh` | `.capy/subagents/work-editor.md` |

**Read-only is held by the brief, not by the harness.** Capy applies no per-subagent tool allowlist, so a `shared` reviewer has the same tools as its parent. The brief forbids writes, the coordinator reads the returned diff, and a report showing an edit fails the round. The alternative — spawning reviewers on `fresh` machines — costs a clone and hides uncommitted work; keep `shared` for panels and enforce read-only in the brief.

**Model tiers** use `start.model.model_id`; omit it to inherit the thread's model. Passing `--model-top/--model-mid/--model-fast` writes the ids into the briefs. `machine_size: "small"` covers most review and research work; builds and test suites keep the project's size.

**Shipping from a subagent:** `pr_create(index: N)` opens the PR from that subagent's branch, and Capy attaches CI, review, and merge wakes to PRs opened that way. Stack dependent subagents on the previous PR branch; run only disjoint files in parallel.

Local `worktree_manager.py` remains the right tool outside Capy, and for parallel work on one machine. On Capy, `fresh` and `device` already give every writer its own checkout.

## 4. The review panel on Capy

The panel flow from `workflows/multi-tier-panels.md` is unchanged; only placement and delivery differ:

1. `scripts/prepare_review_subject.py --panel --out-dir /tmp/review-NNN` on the parent machine writes `subject.md` and the three lens prompts outside the repo.
2. Start `independent-reviewer`, `-mid`, and `-fast` with `machine: "shared"`, each prompt being its lens file plus its brief. Never paste the builder conversation or another reviewer's report.
3. Save each report verbatim as `round-<tier>.md` and run `--verify-panel`.
4. `product-coordinator` verifies every `3/3`, `2/3`, and `1/3` finding against disk before fixing anything. Correlated agreement is not confirmation.

Capy's own PR review is a separate input, not a substitute: it sees the diff, not the artifact chain from product brief to tests. Read its findings with `tools.pr.getFindings` and triage them like any other review comment; do not wait on it before shipping.

## 5. Release, merge, and the two hard rules

- Open every PR with `pr_create`, never `gh pr create`. Only Capy-opened PRs get CI, review, and merge wakes routed back to the thread or the subagent.
- Merge is the owner's call: ask with a decision request, then merge the head you verified.
- Rewrites use `--force-with-lease`, never `--force`.
- A protected branch changes through review, never by a direct push.

The bundled hook plugin holds the last two as code, because a prose rule can be forgotten mid-turn.

## 6. Hooks: the bundled plugin

`capy-plugin/` is a native Capy hook plugin: `plugin.json` plus `hooks.js` exporting `definePlugin` from `@capy/plugin-sdk`. It refuses three shell patterns with `onFailure: "block"` (fails closed):

| Hook id | Refuses |
|---|---|
| `upe-block-force-push` | `git push --force`, `-f`, or a `+refspec`; `--force-with-lease` still passes |
| `upe-block-protected-branch-push` | A push, delete, `--all`, or `--mirror` whose destination is `main`, `master`, or `production` |
| `upe-block-wrong-identity` | `git config user.email/user.name`, `-c user.email=`, `--author` on a commit, and `GIT_AUTHOR_*`/`GIT_COMMITTER_*` |

Install it from GitHub (Settings → MCP & plugins → From GitHub repository) with the folder URL, then set Access and Project. On a paired device, approve the compiled hook bundle under Settings → Devices; approval is pinned to the bundle digest, so any hook update pauses until you approve it again.

```bash
capy-plugin check ./capy-plugin
capy-plugin dry-run ./capy-plugin --event beforeTool --payload '{"tool":"bash","input":{"command":"git push --force"}}'
node --test capy-plugin/hooks.test.mjs
```

The `capy-plugin` CLI ships in `@capy/plugin-sdk` inside Capy; the `node --test` run exercises the guard logic under plain Node without the SDK. Adapt `POLICY` in `hooks.js` before installing: protected branches differ per repository.

A hook sees one shell command and cannot ask the owner anything, so it refuses and names the alternative. It does not see `bash -c "…"` nested commands, `python -c` code, edits to `.git/config`, MCP tools, or a bare `git push` with no refspec whose upstream is protected. It is a guardrail, not a sandbox.

## 7. Instructions: route, do not duplicate

- Keep the router in one place: the generated `.capy/rules/unified-product-engineering.md` (`alwaysApply: true`) or a section of `AGENTS.md`, not both.
- Put cross-cutting repository truths (install/build/test, PR conventions) in root `AGENTS.md`; keep must-follow rules inside the first 32 KiB.
- Put subtree-specific rules in nested `AGENTS.md`; they load only when the agent touches that subtree.
- Put file-type rules in `.capy/rules/` with `globs`, and no `alwaysApply`.
- Keep `SKILL.md` descriptions short: skill descriptions compete with root instructions for one context budget.

## 8. Optional: expose the scripts as Capy commands

Capy launches a project command by name from the thread pane, and every thread's prompt lists the available names. Add the two checks to the repository's `.capy/setup.json` so a person can run them without typing a path, and so the agent can launch them by name:

```json
{
  "$schema": "https://api.capy.ai/schemas/setup.v1.json",
  "format_version": 1,
  "scripts": { "initialize": "pnpm install --frozen-lockfile" },
  "commands": [
    { "name": "validate-skill", "command": "python3 .agents/skills/unified-product-engineering/scripts/validate_unified.py" },
    { "name": "test-skill", "command": "python3 .agents/skills/unified-product-engineering/scripts/test_scripts.py" }
  ]
}
```

This file **is** the repository's setup: keep the `scripts`, `startup`, and `timeouts` keys the project already has, and read the existing file before writing. Capy reads it from GitHub on the setup branch, never from a checkout, so the commands appear only after the change is pushed there.

**For a whole organization,** put the router in the organization Drive's root `AGENTS.md` and the skill in its `skills/` folder, and every repository gets the workflow without installing anything per repo. Per-repository installs still win inside that repository, so keep one statement of the router per scope.

## 9. Gotchas

1. **Skills load from the branch the thread starts from.** Install, commit, then start a new thread; running threads do not pick up a new skill.
2. **A `fresh` subagent sees pushed commits only.** Commit the project install, or use the Drive install, before spawning one.
3. **Do not move the briefs under `skills/`.** Capy would read them as skills; `.capy/subagents/` is data the coordinator opens.
4. **One install per scope.** Installing into both `.agents/skills/` and Drive works, but the repository copy wins inside that repo, so update both when the skill changes.
5. **`--scope user` needs a Drive location.** With several `user-*` drives, or none, the installer refuses rather than guessing; pass `--capy-drive-location`. A multi-target run such as `--target all` skips Capy with a warning instead of failing the rest.
6. **Hook approval is per device and per digest.** Re-approve after any change to `hooks.js`.
7. **`gh pr create` loses the thread.** Capy routes CI and review wakes only for PRs opened with its PR tool.
8. **A panel reviewer has write tools.** Read-only lives in the brief; check the returned diff before trusting the report.

## 10. Verify an install

```bash
python3 scripts/validate_unified.py
python3 scripts/test_scripts.py
node --test capy-plugin/hooks.test.mjs

python3 scripts/install_single_harness.py --target capy --scope project --project-dir . --dry-run --emit-agents-snippet
python3 .agents/skills/unified-product-engineering/scripts/validate_unified.py
```

In Capy, type `$` in the message box and confirm `unified-product-engineering` lists; then ask a thread to "read `.capy/subagents/app-builder.md` and spawn it on a fresh machine" and check that the placement and model in the start result match the brief.
