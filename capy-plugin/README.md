# UPE guardrails — native Capy hooks

A hook-only Capy plugin that holds three rules the rest of the suite can only ask for in prose. It refuses the call, names the safe alternative, and fails closed (`onFailure: "block"`).

| Hook | Refuses | Safe path it names |
|---|---|---|
| `upe-block-force-push` | `git push --force`, `-f`, `-fu`, `+refspec` | `--force-with-lease` |
| `upe-block-protected-branch-push` | A push, delete, `--all`, or `--mirror` into a protected branch | Push a feature branch and open a PR |
| `upe-block-wrong-identity` | `git config user.email/user.name`, `-c user.email=`, `--author` on a commit, `GIT_AUTHOR_*`/`GIT_COMMITTER_*` | The machine's own git identity |

## Install

1. Open **Settings → MCP & plugins → From GitHub repository** and paste the folder link:

   ```text
   https://github.com/malikshi/unified-product-engineering/tree/main/capy-plugin
   ```

2. Set **Access** (only me, teammates, everyone) and **Project** (all projects or one).
3. On a paired device, approve the compiled hook bundle under **Settings → Devices → Plugin hooks**. Approval is pinned to the bundle digest, so any change to `hooks.js` pauses until you approve it again.

Cloud machines run approved plugin hooks automatically.

## Adapt the policy first

`POLICY` at the top of `hooks.js` is the only configuration:

```js
export const POLICY = {
  protectedBranches: ["main", "master", "production"],
  identityHint: "…",
};
```

Change the branch names to the ones this repository actually protects, and say what the alternative is in the hint. The guard refuses without asking, so a wrong hint sends the agent in a circle.

## Verify

```bash
# Structure, manifest, and bundle compilation without running user code (runs inside Capy)
capy-plugin check ./capy-plugin

# One event against a fixture payload
capy-plugin dry-run ./capy-plugin --event beforeTool \
  --payload '{"tool":"bash","input":{"command":"git push --force"}}'

# The guard logic itself, under plain Node, with the SDK import stubbed
node --test capy-plugin/hooks.test.mjs
```

`check` and `dry-run` come from `@capy/plugin-sdk`, which ships inside Capy. The `node --test` run needs no SDK and covers force-push aliases, `--force-with-lease`, protected-branch variants, heredoc bodies, mentions inside `echo`/`grep`, identity overrides, and read-only identity commands.

## What it does not cover

A hook sees one shell command per call:

- `bash -c "git push --force"`, `sh -c`, `python -c`, or a script file run by path is not inspected.
- An editor or a patch that writes `.git/config` is not inspected.
- A bare `git push` with no refspec can push a protected upstream; the guard cannot read the branch's upstream config.
- MCP tools and in-app actions are not shell commands and never reach `beforeTool`.
- Matching is per command segment after heredoc bodies are cut, so text written to a file is not treated as a command.

Treat it as a guardrail, not a sandbox. Rules that need judgement belong in the agent brief and the review panel.
