> **Module:** `agent-teams/delegation` | **Base dir:** `modules/agent-teams/delegation/`
> **Trigger:** 'Spawn a subagent', 'delegate this build, review or research', 'can I trust its report?', 'have a subagent build or review this', or stuck between two framings: choose and brief the right sub-agent in your single harness, route its model tier, and verify the handoff.
> **Path rule:** `<skill dir>` = `modules/agent-teams/delegation/` (resolve local `references/...`, `receipts.md` here); `<skill-root>` = package root (`scripts/`, `agents/`, `workflows/`). Self-references to `SKILL.md` mean this `MODULE.md`.

# Delegation — Single-Harness Sub-Agents as Partners

**A sub-agent knows only what you hand it, so brief the goal.** Say what you are trying to achieve and for whom. Name the constraints that bind, the traps a smart newcomer would walk into, and how the result will be proved.

**A brief with the goal in it comes back with judgement.** "Change X to Y" gets Y, even when Y is wrong. A sub-agent that knows the goal can answer "this step is redundant, here is why", and that answer often changes what ships. That is the return on a brief's length: not compliance, judgement.

**Manage a sub-agent the way a good owner manages you.** Give it the goal and context, then trust its judgement on the means instead of prescribing every line. Push back where you disagree; its view doesn't bind you.

**Read `references/subagent-roster.md` and `references/brief-template.md` before writing a non-trivial brief.** Choose the narrowest specialist sub-agent in `agents/*.md` whose tool permissions match the job.

## What never delegates

- **Decide what the product should do yourself.** Keep the thesis, scope, taste, and interpretation of the owner's wishes in `product-coordinator`.
- **Accept or reject review findings yourself.** Treat every finding and severity label as a claim (`independent-review` § Triage).
- **Keep operational changes and production credentials in the primary session.** Keep deploys, promotions, pushes to deploying branches, applied migrations, persistent servers, workers, provider settings, secrets, and drills in `product-coordinator`. Ask `app-builder` to make each operator step one command and list those commands; you run them. Local development test suites are builder/verifier work within the brief's boundary.
- **Perform final verification yourself.** Re-run touched tests, typecheck, gate, and smoke checks in the primary session to verify any sub-agent's passing claim.
- **Judge whether a stage is done yourself.** A sub-agent's handoff supplies evidence for that judgement.

## When it is worth handing off: size, not time

**If the brief would be nearly as long as the diff, write the diff.** A fresh sub-agent must rediscover the file, conventions, and surrounding code before changing anything.

| Situation | Who |
|---|---|
| You know the file and line, and the change is mechanical | **`product-coordinator` directly** — no brief, no round trip |
| It needs exploration, or you are unsure of the mechanism | a specialist sub-agent (`app-builder` or `product-strategist`) |
| It needs real test coverage or doc sync | `test-verifier` (or one focused test you write directly) |
| A naive fix would walk into a trap | `app-builder`, **with the trap in the brief** — where a rich brief pays off |
| Pre-push, phase close, or release clearance | **always** `independent-reviewer` (fresh read-only context) |

- **Stop a stalled small build.** If a sub-agent has made no writes on a small change, cancel it and write the change in-session, keeping independent review before shipping.
- **Use parallelism or don't pay for it.** Only spawn background/parallel sub-agents when work is genuinely independent (e.g., `security-perf-auditor` security + performance passes in parallel, or non-overlapping worktree builds).
- **On Capy, choose the machine with the brief.** `shared` for read-only review/audit/research (the exact tree, uncommitted changes included), `fresh` for any writer (its own machine and checkout; `device` gives a sibling worktree on a paired device). Placement is the isolation, and Capy scopes no tools per subagent, so the read-only boundary is the brief plus the coordinator reading the returned diff (`workflows/capy.md`).
- **Keep synthesis that needs everything in one head.**

## The brief

Three things, and the first is the one most often skipped:

1. **Explain what you are trying to achieve and why.** Name the decision this handoff feeds.
2. **State binding constraints, traps, and modules to load.** Explicitly name which `modules/<domain>/<module>/MODULE.md` files the sub-agent must read first (for example, `modules/app-stack/ui-design/MODULE.md` for any screen).
3. **Define the proof and handoff format.** Use `references/brief-template.md` for any brief longer than a paragraph. Require the sub-agent to report exact commands run, files changed, operator commands deferred to the coordinator, and open decisions.

## Peer discussion (second opinion inside one harness)

When stuck between two architectures or framings, spawn a fresh read-only `independent-reviewer` or `product-strategist` sub-agent on `top` tier with:
- The actual draft/code, alternatives, constraints, and what is genuinely uncertain.
- **No leading question** ("do you agree with A?"). Ask it to argue against your preferred option and name what breaks each alternative.

## Choosing the sub-agent

See `references/subagent-roster.md` for the full 8-agent roster:
- **Strategy / research / proposals** → `product-strategist` (`top`, no Bash)
- **Feature & UI implementation** → `app-builder` (`mid`, isolated worktree when parallel)
- **Tests, coverage map, app docs** → `test-verifier` (`mid`)
- **Fresh unsteered release / code review** → `independent-reviewer` (`top`, strictly read-only, fresh context + `scripts/prepare_review_subject.py`)
- **Parallel security / performance static audits** → `security-perf-auditor` (`top`, strictly read-only)
- **AGENTS.md, hooks, handover, retro, Windows shell** → `harness-maintainer` (`mid`)
- **Humanizing prose** → `work-editor` (`fast`)

**The session that wrote the code never clears it.** Never ask the same sub-agent session that wrote a diff to review it. Always spawn a brand-new `independent-reviewer` sub-agent instance fed only the neutral 5-part brief and mechanical git subject (`independent-review`).

## Model tier and effort routing

- **Set the model tier explicitly on every spawn.** Omitting it inherits the parent's model, and "inherit" is never a routing decision.
- **Route by the job, not by how important it feels.** Use `fast` for bulk mechanics and copy editing (`work-editor`); `mid` for scoped code exploration, test harnesses, and building to a written spec (`app-builder`, `test-verifier`, `harness-maintainer`); `top` for multi-step reasoning, architecture, strategy, and adversarial review (`product-coordinator`, `product-strategist`, `independent-reviewer`, `security-perf-auditor`).
- **Use `top` tier adversarially.** Ask a fresh `top` sub-agent to refute an audit or architecture claim.
- **Consult up.** A cheaper session executing a routine plan spawns one `top` sub-agent for the judgement-heavy decision, packs its brief with full context, and treats its answer as the ruling on that step.
- **Pull down, decide up.** Let a `fast`/`mid` sub-agent gather and reduce raw data into a compact table; let `product-coordinator` decide what it means.
- **Escalate cleanly.** If a `mid`/`fast` sub-agent discovers the task needs deeper reasoning than its tier provides, it returns early rather than burning tokens; the coordinator reruns that step one tier up.

## Several sub-agents at once

- **Parallelise on evidence, not impatience.** Measure file overlap before spawning concurrent writers (`git show --stat --name-only --format= <ref>`).
- **Never two writers in one tree.** Give concurrent `app-builder` sub-agents separate git worktrees and branches. Without separate worktrees, run writers sequentially.
- **Worktrees carry their own dependencies.** Never remove a worktree whose `node_modules` symlinks into another checkout; removal deletes through the link (`independent-review` § `references/overlapping-phases.md`).
- **Parallel stages merge through an integration branch.** Merge each worktree branch into the integration branch, read every diff, and run touched and new tests after merging. Resolve shared-ledger conflicts (backlog, decisions, `tests.md`, `architecture.md`, plan) by keeping both sides' entries. Reserve shared migration sequence numbers/timestamp floors in concurrent briefs and verify with `migration list` on merge.
- **Parallel sub-agents share external test state.** Scope test accounts, dev databases, and background workers per branch or run them sequentially.
- **The binding constraint is usually review, not build.** Keep independent review rounds sequential on a still tree.

## While a sub-agent runs

- **Don't edit a tree a sub-agent is building in.** Wait or work in a separate worktree.
- **Never `git checkout -- <file>` or `git restore` on a tree with uncommitted sub-agent work.** Use explicit edits or `git stash push -- <file>` around probes; commit a build before deliberately breaking code to verify a test.
- **Keep long-running state on disk.** Persist state in `flight-deck` files so progress survives context compaction.

## When a sub-agent comes back

- **A delegated diff is unreviewed code.** Read it before trusting it, and run `independent-reviewer` before shipping.
- **Check the disk before believing a round happened.** Inspect `git status`, `git diff`, and timestamps.
- **Re-run its tests yourself and rewrite evidence from your own run.** A sub-agent's passing report is a claim until verified in the primary session.
- **Compare test inventory before and after.** Reject unasked test deletions or weakened assertions.
- **Execute every operator command you can yourself.** Escalate to the owner only what requires human action (dashboard click, spend, taste, or prod approval).
- **Surface product objections separately.** Put any builder objection that is a product decision in its own handoff section for the owner.
- **Audits record `HEAD` and `git status --short` at start and end.** Re-verify findings about deleted/moved files against current `HEAD`.
- **Two failed fixes mean the mental model is wrong.** Stop patching on the second failed fix; distinguish mechanisms with a screenshot, probe, or quick owner question.

Each rule's origin, the case that taught it, is in `receipts.md` beside this file; read it when a rule's edge is unclear.

## How you can tell it worked

You can verify the sub-agent's handoff from disk without asking follow-ups, every delegated diff passes a fresh `independent-reviewer` round, and you report no test result you have not run yourself.

## Files

| File | Holds | Read when |
|---|---|---|
| `references/subagent-roster.md` | 8-agent roster, tool boundaries, and model-tier mapping | choosing which sub-agent to spawn |
| `references/brief-template.md` | brief skeleton and expected handoff structure | writing any brief longer than a paragraph or auditing a handoff |
