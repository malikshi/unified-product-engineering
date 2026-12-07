> **Module:** `ai-shipping/independent-review` | **Base dir:** `modules/ai-shipping/independent-review/`
> **Trigger:** Before 'ship it', a deploy or release, for 'an independent review', and after each fix until a round is clean: a fresh read-only `independent-reviewer` sub-agent that never saw the build.
> **Path rule:** `<skill dir>` = `modules/ai-shipping/independent-review/` (resolve local `references/...`, `receipts.md` here); `<skill-root>` = package root (`scripts/`, `agents/`, `workflows/`). Self-references to `SKILL.md` mean this `MODULE.md`.

# Independent review — the gate before a change ships

**The session that wrote the code never clears it.** A fresh `independent-reviewer` sub-agent that never saw the build reads the change for what would block or break it. That separation applies at every size: a one-line fix that ships gets a short round, never no round. Inside a phase, it joins the phase's series (§ When).

## Reviewer selection and isolation (Single Harness)

**The external CLI is optional; the fresh review is not.** Inside a single CLI/harness, maximize model diversity by fanning out a **3-tier strictly read-only review panel** in parallel—`independent-reviewer` (`top`), `independent-reviewer-mid` (`mid`), and `independent-reviewer-fast` (`fast`)—each in a brand-new context window with its own complementary lens (`workflows/multi-tier-panels.md`). For tiny 1-line mechanical fixes, a light panel (`top` + `fast` or single `top`) is sufficient. The main `product-coordinator` (`top`) then verifies and refutes every `3/3`, `2/3`, and `1/3` minority finding against actual code on disk.

**A fresh sub-agent of the builder's own model family is independent: it never saw the build.** It shares more blind spots than a cross-family reviewer would (if your single harness supports mapping `independent-reviewer` to another model via a router, even better). Accept that cost: a fresh round that runs beats one skipped.

**The repository's own instructions come first.** Follow its agent instructions or release docs for review bar, required moments, release range, test gate, and where deferred findings go.

**Apply one isolation bar to every review round.** Require a fresh `independent-reviewer` spawn that never saw the build—never a resumed builder thread or conversation summary. Enforce read-only tools (`Read`, `Grep`, `Glob` only), no web/MCP tools, no memory where supported, and `top` tier / `high` effort. Name anything the harness could not switch off (such as auto-loaded `AGENTS.md`) in the round's report. See `references/subagent-isolation.md`.

Where repository instructions say nothing, use these defaults. Ask when a default needs an owner-only fact, such as the released branch or last release.

**Verify findings yourself, and after every fix rerun the tests it touches yourself.** Check each finding against the code, including its severity and how often its trigger happens (§ Triage). Fix what the bar names and run each fix's regression test and the tests it touches. Spawn a brand-new `independent-reviewer` round on the changed state until the bar holds.

**Treat findings and their severity labels as claims, not results.** Triage below is mandatory; it is the part that most often goes wrong.

## When

- **Review before every release, however green the tests are.** A release without an independent pass is not a release.
- **Review before every push to a branch that deploys.** When users receive the push, "just push it" requires a round first. The push closes the round (§ Keep the subject still).
- Before the first push, open `references/subject-scope.md` to check the destination.
- **Review again after fixing anything a round found.** A fix is unreviewed code, and fixes produce the worst defects. Never report readiness from a round you fixed anything after, however small or confident the fix.
- **Review the completed phase; test each stage as it lands.** A phase is the review unit: related stages ending in one state the owner can try.
- When planning phase size and review cadence before building, open `references/subject-scope.md`.
- **Run phase reviews after the coordinator's gate, visual and docs checks.** Apply `release-gate` § Stage and phase close for stage checks, the ordered phase checks, closing push and owner preview. A stage's optional advisory round clears nothing.
- **Run the full applicable gate before reviewing a finished standalone change.** Rerun it on the cleared phase or standalone change if a fix followed its last full run, before pushing or calling it done. If that gate fails, its fix gets a fresh round. A gate of a couple of minutes can run after every fix.

## The subject: computed from git, and it narrows after round 1

**Compute the subject from git, covering the whole phase or unreleased range.** A prose description can leave an unapplied migration or untracked file unreviewed. A phase's first round starts at the last commit a round cleared, or at the work's first commit when none has. It takes everything from there, plus the working tree. Before a release, round 1 takes everything unreleased, committed or not: last release to `HEAD`, plus the working tree.

Before a first release, or when a clone or fork's history began elsewhere, open `references/subject-scope.md`.

```bash
git log --oneline $RELEASED..HEAD               # the unreleased commits
git diff $RELEASED...HEAD --stat                # its shape
git status --porcelain -uall                    # and anything uncommitted, file by file
```

**Read that status for what does not belong, too.**

When `git status` lists untracked files or the subject looks larger than the diff, open `references/subject-scope.md`.

**Use the repository's last released state as `$RELEASED`.** It may be production branch `origin/<prod>`, a release tag or the deployed commit.

**Never narrow the range by hand to make it fit.** A release's first round includes already-pushed code: when pushes deploy, that code is exactly what users run.

When a range is too large for one round, open `references/subject-scope.md` to split it.

**Narrow every later round to commits since the previous round.** Give the remaining unreleased range as context to read for interactions. Naming new code is scoping, not steering. Re-reviewing cleared code adds time and pre-existing noise while burying new findings. Passes find bugs, so cheap rounds beat thorough ones.

**Bring old code into scope only where the change makes it newly reachable or newly wrong.** Say this explicitly in the brief; interactions hold serious findings. Keep both kinds of pass: a whole-range review sees composition that per-commit rounds cannot.

When the coordinator has suspected defects or running triage notes, open `references/subject-scope.md` before including them.

**Scope the subject by what a reviewer must read, not by file count, and keep generated prose out of it.** When generated docs are in the range, open `references/subject-scope.md`.

## Running it (Single-Harness Workflow)

**Step 1 — Prepare the mechanical git subject and neutral prompt outside the repository:**

```bash
S="<a scratch directory outside the repo, e.g. /tmp/review-001>"
python3 <skill-root>/scripts/prepare_review_subject.py \
  --brief "$S/brief.md" \
  --cwd <repo> \
  --subject "<range>" \
  --out-dir "$S" \
  --panel
```

`--subject` takes a git range (`<released>..HEAD`), `<sha>^!` for one commit, or `HEAD` before the first release. The script refuses an empty subject or clean range and writes `$S/subject.md` plus three isolated lens prompts (`$S/reviewer-prompt-top.md`, `$S/reviewer-prompt-mid.md`, `$S/reviewer-prompt-fast.md`) and base `$S/reviewer-prompt.md`. Keep `$S` outside the repository so review artifacts are never committed.

When a range contains a merge, reverted code, or paths outside the change, open `references/subject-scope.md`.

**Step 2 — Spawn the fresh, read-only 3-tier review panel in parallel:**

- Dispatch `independent-reviewer` (`top`) with `$S/reviewer-prompt-top.md`, `independent-reviewer-mid` (`mid`) with `$S/reviewer-prompt-mid.md`, and `independent-reviewer-fast` (`fast`) with `$S/reviewer-prompt-fast.md` in **brand-new empty contexts** (none sees the builder thread or the other reviewers' outputs).
- Save each verbatim output to `$S/round-top.md`, `$S/round-mid.md`, and `$S/round-fast.md` (or `$S/round-NNN.md` for a single-agent tiny hotfix).

**Step 3 — Verify all panel reports & synthesize for main-model adjudication:**

```bash
python3 <skill-root>/scripts/prepare_review_subject.py --verify-panel "$S"
# exit 0: all 3 verified & writes $S/panel-synthesis.md (consensus + minority file index)
# exit 2: FAILED panel (short report, refused reads, or missing file citations)
# Single-report tiny fix: python3 <skill-root>/scripts/prepare_review_subject.py --verify-report "$S/round-NNN.md"
```

**Step 4 — Main-model verification & refutation:** Open `$S/panel-synthesis.md` in `product-coordinator` (`top`) and verify **every** consensus (`3/3`, `2/3`) AND minority (`1/3`) finding directly against disk (`workflows/multi-tier-panels.md`). Never vote blindly.

- **A short clean round is a failed round.** A genuinely empty round argues its way there over paragraphs, naming the files and flows it read, what it checked, and why it holds. `--verify-report` fails output under 800 characters with exit `2`.
- **A round whose reviewer couldn't read is failed however long it is.** Refused reads ("blocked by policy", "could not open") without verified file reads invalidate the round.
- **Clean up scratch files** once triage is recorded and the round closes.

See `references/subagent-isolation.md` for harness-specific isolation details.

## Keep the subject still

**Review in a still checkout for the length of the round.** Use the current checkout for serial review and keep it still throughout. For a phase or advisory stage round that overlaps another build, follow `references/overlapping-phases.md`. It isolates the exact snapshot, preserves the full gate and release go, and protects linked dependencies when removing the worktree.

**Commit means "reviewed from here". Push means "this round is closed".** Local history is working state; a deploying branch receives only the state a closing series cleared. Advisory stage rounds clear nothing; before hosting, a phase can remain local. A production push remains a release and requires the owner's go.

When a push can apply migrations or publish through an integration or hook, open `references/subject-scope.md` before pushing.

**the whole-range round before a release still runs against a still tree.**

When planning a whole-range release round while another build is running, open `references/overlapping-phases.md`.

## Writing the brief

**Write only these five parts, in this order, to avoid steering.**

1. Say what the product is in two sentences. Name its binding spec files, such as agent instructions and architecture docs. Explain how its pieces fit: trust boundaries, ownership and where writes go. A diff alone cannot show interactions.
2. Paste the subject from the git commands above, naming the earlier range as context.
3. Give the usage model: who uses which surface, how many and at what moment. State what stays serious however exotic the trigger, in terms of harm to a person. For most products, that includes someone seeing another tenant's data, receiving someone else's personal information, or reading private content on a public surface. Someone who lacks permission to see a credential finds it in a log. A person loses work or has it written twice. An outcome is attributed to the wrong person or happens without their approval. A member-only action becomes available to a signed-out visitor. State what does not block, such as cosmetic divergence the next refresh fixes. When information is hidden from users, explain from whom, why, what honest users might expose accidentally, and what requires deliberately defeating their own measurement (§ Triage).
4. Ask what would block or break this release. State that the round reads the code; it does not build requests against a running system. Label every finding INTRODUCED or PRE-EXISTING. Require the literal triggering sequence and who performs it. A finding unable to name its trigger usually has none; requiring it exposes over-claiming before a fix is briefed.
5. Request a numbered list: claim, `file:line` evidence, what to change. Keep it terse, without praise, ranked. End with those most likely to bite.

Do not include earlier findings, suspected files, your argument for the design, or a request for approval. A reviewer asked whether it approves will tell you it approves. For documented product limits, open `references/subject-scope.md` § Known limits.

## Triage — the part that goes wrong

**Question zero, before any other: say in ONE SENTENCE what actually goes wrong for the person.** If it does not sound bad read aloud, there is nothing to fix. "You land on one of your own items that a filter was hiding" dies unaided. The reviewer's severity label is part of its claim, and taking one at face value is how a clean release grows two invented P1s.

**Weigh how often a finding happens before fixing it, and prefer a simpler assumption.** A reviewer reports what the code permits, not what people hit, and its severity is a claim like the rest; check both, whichever model it is. A failure seen in real use outranks a finding read out of code. A trigger that needs two uncommon conditions at once is Low unless it crosses a line below. When a fix would add machinery for a case almost nobody meets and no such line is crossed, state the limit, drop the case or refuse it with a clear message instead, and tell the owner. A system most people can understand beats one that serves every case.

**A trigger that needs a rare precondition is Low.** The usual ones:

- two people, apps or views of one app acting on the same work at once;
- a system or environment failure, at the instant of an act or lasting;
- two acts within the same second;
- the person removing what running work stands on, such as deleting or restarting it mid-run;
- state that only an unreleased build could have written;
- a device or width the product does not support.

The exception is crossing one of the lines below, such as lost work or an irreversible external write the person did not approve or had stopped. A stated limit is safe when the case stops loudly, with a refusal or a state the person can see and repair, and never produces a wrong result silently. Refusing at the door while the work runs is often the cheapest. Write each limit where the product keeps its assumptions, so a later round's report of the same case is matched against it rather than fixed.

**Record each finding's harm, who hits it and how often, and the line it crosses.** Write one sentence for each before the verdict, which follows from them; the reviewer's label is one more claim. Judge them by the usage model the brief gave the reviewer (§ Writing the brief). A finding a later round reports again keeps its recorded verdict unless new evidence changes it. A principle with no place to write it down gets skipped under time pressure.

**does anything cross a line the person cares about?** Start with what the brief told the reviewer stays serious however exotic the trigger (§ Writing the brief): that list names this product's lines, and a rare trigger that crosses one is not Low. Other examples are another tenant's data, private data on a public surface, another user's private content, disappearing work, lost writes, an irreversible external write the person did not approve or had stopped, or anonymous access to a member capability. If everything already belongs to the person and stays visible, it is a surprise; a surprise is polish. Distrust a real mechanism with a scary label and speculative harm. Ask whether the person can see where they are. Builder reports and reviewer priorities are both claims; neither model decides.

**Require literal steps, permitted execution and a person with a reason.** A finding that cannot answer these three questions is not a finding:

1. **What exact sequence produces it?** Not "an attacker could": literal steps in order.
2. **Does this system permit that sequence?** Check the code that must allow it. This is where most die.
3. **Who does it, and why?** If it needs someone already holding the owner's session on the owner's own screen, they had the screen.

For layout or performance claims, or clustered findings, open `references/triage-cases.md`.

**Rank by what it costs this product, not by where it sits in the list.** Read user and business impact: who sees it, how many and at what moment. A widely seen instruction failing at a critical moment can cost more than its mechanism suggests. A recoverable flow one admin meets once can cost less than its label.

When deciding whether to accept a confirmed finding or add machinery to fix it, open `references/triage-cases.md`.

**A fix that did not need to happen is itself a defect.** Weigh branches, permanent complexity and new review surface against the occasional actual harm. Run the fix's regression test on the tree before the fix. If it passes, the finding was false: revert the fix and keep the assertion. Apply `test-harness` for that rule.

When fixes interact, findings recur, or a repair records who decided, open `references/triage-cases.md`. It also covers rare cases, attacker assumptions, hidden information and polish.

**Say it plainly when a round is empty after triage.** "Three findings, none survive the usage model" is a result, expected on a well-built change.

**Read a clean round's argument, not only its verdict.** Code cited to prove safety can expose the same defect one surface over.

When a repair changes user-facing copy, shared doc claims or what the platform decides, open `references/triage-cases.md`.

## The stopping rule

**Stop at no INTRODUCED finding above Low and no High or Critical of any age.** A finding's level is the one Triage gives it, not the reviewer's label. Fix High and Critical now, regardless of age. Small releases reach that bar fastest; later releases review only their own commits.

**A Low goes to the owner's list, not into the loop.** An introduced Low needs no fix and opens no round. Record it with its round number and revisit trigger where pre-existing findings are recorded, and name it in the summary to the owner. Fix one only in a batch that already needs another round, or when the owner asks. Any fix is new code and gets a round.

If one mechanism draws findings two rounds running, open `references/triage-cases.md` before fixing it again.

When planning work in ingest, queue or concurrency code, open `references/triage-cases.md`.

**Record pre-existing findings with their deferral reason and a revisit trigger.** Include the trigger because it is what gets the finding fixed. Use the product's existing durable backlog or issue tracker; ask if it names none. High and Critical are the exception: fix them now, regardless of age. Never silently drop a finding. The release summary states each round's finding count and what happened to each, including those not worth fixing and why.

**Number rounds in one sequence per repository.** Cite the number wherever the outcome lands: fix commit, backlog row, merge and release record.

**Verify every finding against code by hand before acting.** Cited line numbers are claims too, and so is the INTRODUCED label: check it against the released text (`git show <release>:<file>`). Rerun the tests the fix touches yourself after every fix; "it says it passes" is a claim, never a result. Record disproved findings as wrong beside confirmed ones, making the next round's hit rate legible.

Each rule's origin, the case that taught it, is in `receipts.md` beside this file; read it when a rule's edge is unclear.

## How you can tell it worked

The last round came from a fresh reviewer given only the mechanical range and found no introduced finding above Low, with nothing fixed after it. No High or Critical of any age is open; every earlier finding was checked against code before being fixed or dismissed, and accepted Lows are recorded.

## Not this skill

For a design discussion or delegated build, open `modules/agent-teams/delegation/MODULE.md`. For a targeted correctness review with forced probes, open `modules/ai-shipping/code-review/MODULE.md`. For static security or performance audits, dispatch `security-perf-auditor` with `modules/ai-shipping/static-audit/MODULE.md`.
