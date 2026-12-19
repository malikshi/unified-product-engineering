import { definePlugin } from "@capy/plugin-sdk";

/**
 * Adapt these three rules before you install the plugin.
 *
 * A hook sees one shell command at a time and cannot ask the owner anything, so
 * every rule here refuses and names the safe alternative. Prose rules that a
 * turn can forget belong in a hook; judgement calls stay in the agent brief.
 */
export const POLICY = {
  protectedBranches: ["main", "master", "production"],
  identityHint:
    "Commit identity is this machine's own git configuration. Never set user.name/user.email, pass -c user.email=, --author, or GIT_AUTHOR_*/GIT_COMMITTER_* — commits here always use the device owner's identity.",
};

const SEPARATORS = /(?:&&|\|\||;|\n|\|)/;
const WRAPPERS = new Set(["sudo", "command", "time", "env", "nohup", "exec"]);
const HEREDOC_OPEN = /<<-?\s*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\1/g;
const IDENTITY_ENV = /^GIT_(?:AUTHOR|COMMITTER)_(?:NAME|EMAIL)=/;
const GIT_VALUE_FLAGS = new Set([
  "-C",
  "-c",
  "--git-dir",
  "--work-tree",
  "--namespace",
  "--exec-path",
]);
const PUSH_VALUE_FLAGS = new Set(["-o", "--push-option", "--repo", "--receive-pack", "--exec"]);
const CONFIG_READ_FLAGS = new Set([
  "--get",
  "--get-all",
  "--get-regexp",
  "--list",
  "-l",
  "--show-origin",
  "--show-scope",
  "--name-only",
]);
const CONFIG_WRITE_FLAGS = new Set([
  "--unset",
  "--unset-all",
  "--add",
  "--replace-all",
  "--rename-section",
  "--remove-section",
  "--edit",
  "-e",
]);
const AUTHOR_SUBCOMMANDS = new Set(["commit", "merge", "tag", "rebase", "am", "cherry-pick", "revert"]);

/** Drop heredoc bodies: text written to a file is not a command. */
export function stripHeredocs(command) {
  const lines = String(command ?? "").split("\n");
  const kept = [];
  let terminators = null;
  for (const line of lines) {
    if (terminators) {
      const match = terminators.findIndex((term) => line.trim() === term);
      if (match >= 0) {
        terminators.splice(match, 1);
        if (!terminators.length) terminators = null;
      }
      continue;
    }
    kept.push(line);
    const opened = [...line.matchAll(HEREDOC_OPEN)].map((found) => found[2]);
    if (opened.length) terminators = opened;
  }
  return kept.join("\n");
}

/** Split a shell command into the segments that actually run. */
export function segments(command) {
  return stripHeredocs(command)
    .split(SEPARATORS)
    .map((part) => part.trim().replace(/^[({]\s*/, "").replace(/[)}]\s*$/, ""))
    .filter(Boolean);
}

function tokensOf(segment) {
  let tokens = segment.split(/\s+/).filter(Boolean);
  while (tokens.length && /^[A-Za-z_][A-Za-z0-9_]*=/.test(tokens[0])) tokens = tokens.slice(1);
  while (tokens.length && WRAPPERS.has(tokens[0])) {
    tokens = tokens.slice(1);
    while (tokens.length && /^[A-Za-z_][A-Za-z0-9_]*=/.test(tokens[0])) tokens = tokens.slice(1);
  }
  return tokens;
}

function gitInvocation(segment) {
  const tokens = tokensOf(segment);
  if (!tokens.length) return null;
  if (tokens[0].split("/").pop() !== "git") return null;
  let rest = tokens.slice(1);
  while (rest.length) {
    const token = rest[0];
    if (GIT_VALUE_FLAGS.has(token)) {
      rest = rest.slice(2);
      continue;
    }
    if (token.startsWith("--git-dir=") || token.startsWith("--work-tree=") || token.startsWith("--namespace=")) {
      rest = rest.slice(1);
      continue;
    }
    if (token.startsWith("-")) {
      rest = rest.slice(1);
      continue;
    }
    break;
  }
  return { tokens, subcommand: rest[0] ?? "", args: rest.slice(1) };
}

function positionals(args) {
  const out = [];
  for (let i = 0; i < args.length; i += 1) {
    const token = args[i];
    if (PUSH_VALUE_FLAGS.has(token)) {
      i += 1;
      continue;
    }
    if (token.startsWith("-")) continue;
    out.push(token);
  }
  return out;
}

/** `git push --force`, `-f`, or a `+refspec` — but never `--force-with-lease`. */
export function forcePushReason(command) {
  for (const segment of segments(command)) {
    const invocation = gitInvocation(segment);
    if (!invocation || invocation.subcommand !== "push") continue;
    const forced = invocation.args.some(
      (arg) =>
        arg === "--force" ||
        (!arg.startsWith("--") && /^-[A-Za-z]*f[A-Za-z]*$/.test(arg)) ||
        (arg.startsWith("+") && arg.length > 1)
    );
    if (forced) {
      return "Blocked: a bare force push rewrites shared history. Use --force-with-lease against the branch head you fetched, and only on a branch you own.";
    }
  }
  return null;
}

/** A direct push (or delete/mirror) into a protected branch. */
export function protectedPushReason(command, policy = POLICY) {
  const protectedBranches = new Set((policy.protectedBranches ?? []).map((b) => b.toLowerCase()));
  if (!protectedBranches.size) return null;
  for (const segment of segments(command)) {
    const invocation = gitInvocation(segment);
    if (!invocation || invocation.subcommand !== "push") continue;
    if (invocation.args.some((arg) => arg === "--all" || arg === "--mirror")) {
      return "Blocked: `git push --all/--mirror` would move protected branches too. Push the feature branch and open a pull request.";
    }
    for (const ref of positionals(invocation.args).slice(1)) {
      const destination = (ref.includes(":") ? ref.split(":").pop() : ref)
        .replace(/^\+/, "")
        .replace(/^refs\/heads\//i, "")
        .toLowerCase();
      if (protectedBranches.has(destination)) {
        return `Blocked: that push targets protected branch \`${destination}\`. Push a feature branch and open a pull request with \`pr_create\`; protected branches change through review.`;
      }
    }
  }
  return null;
}

/** Setting, overriding, or forging a commit identity. */
export function identityReason(command, policy = POLICY) {
  const hint = policy.identityHint ?? POLICY.identityHint;
  for (const segment of segments(command)) {
    const raw = segment.split(/\s+/).filter(Boolean);
    let index = raw[0] === "export" ? 1 : 0;
    while (index < raw.length && /^[A-Za-z_][A-Za-z0-9_]*=/.test(raw[index])) {
      if (IDENTITY_ENV.test(raw[index])) return hint;
      index += 1;
    }

    const invocation = gitInvocation(segment);
    if (!invocation) continue;
    const joined = invocation.tokens.join(" ");
    if (/(?:^|\s)-c\s*user\.(?:email|name)=/.test(joined) || /-cuser\.(?:email|name)=/.test(joined)) {
      return hint;
    }
    if (invocation.subcommand === "config") {
      const args = invocation.args;
      const writes = args.some((arg) => /^user\.(?:email|name)$/i.test(arg));
      if (writes && !args.some((arg) => CONFIG_READ_FLAGS.has(arg))) {
        const positional = args.filter((arg) => !arg.startsWith("-"));
        const explicitWrite = args.some((arg) => CONFIG_WRITE_FLAGS.has(arg));
        if (explicitWrite || positional.length >= 2) return hint;
      }
    }
    if (AUTHOR_SUBCOMMANDS.has(invocation.subcommand)) {
      if (invocation.args.some((arg) => arg === "--author" || arg.startsWith("--author="))) return hint;
    }
  }
  return null;
}

function commandOf(event) {
  const command = event?.input?.command;
  return typeof command === "string" ? command : "";
}

export default definePlugin({
  name: "unified-product-engineering-guardrails",
  hooks: {
    beforeTool: [
      {
        id: "upe-block-force-push",
        description: "Refuse a bare git push --force; --force-with-lease is allowed",
        match: ["bash"],
        timeoutSeconds: 5,
        onFailure: "block",
        run(event) {
          const reason = forcePushReason(commandOf(event));
          return reason ? { block: reason } : undefined;
        },
      },
      {
        id: "upe-block-protected-branch-push",
        description: "Refuse a direct push, delete, --all, or --mirror into a protected branch",
        match: ["bash"],
        timeoutSeconds: 5,
        onFailure: "block",
        run(event) {
          const reason = protectedPushReason(commandOf(event));
          return reason ? { block: reason } : undefined;
        },
      },
      {
        id: "upe-block-wrong-identity",
        description: "Refuse setting, overriding, or forging a commit identity",
        match: ["bash"],
        timeoutSeconds: 5,
        onFailure: "block",
        run(event) {
          const reason = identityReason(commandOf(event));
          return reason ? { block: reason } : undefined;
        },
      },
    ],
  },
});
