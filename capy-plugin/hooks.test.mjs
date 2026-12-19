import test, { after } from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

// The plugin entry imports the Capy SDK, which only exists inside Capy. Replace that
// one documented import with a local stub so the guard logic itself runs under plain Node.
const SDK_IMPORT = 'import { definePlugin } from "@capy/plugin-sdk";';
const source = await readFile(new URL("./hooks.js", import.meta.url), "utf8");
assert.ok(
  source.includes(SDK_IMPORT),
  "hooks.js must import definePlugin from @capy/plugin-sdk exactly as documented"
);

const staging = await mkdtemp(join(tmpdir(), "upe-capy-hooks-"));
const staged = join(staging, "hooks.mjs");
await writeFile(staged, source.replace(SDK_IMPORT, "const definePlugin = (config) => config;"), "utf8");
const { forcePushReason, protectedPushReason, identityReason, stripHeredocs, POLICY } = await import(
  pathToFileURL(staged).href
);

after(async () => {
  await rm(staging, { recursive: true, force: true });
});

test("blocks a bare force push and its aliases", () => {
  for (const command of [
    "git push --force origin feature",
    "git push -f origin feature",
    "git push -fu origin feature",
    "git push origin +feature",
    "cd /repo && git push --force",
    "sudo git push -f origin main",
    "git -C /repo push --force",
  ]) {
    assert.ok(forcePushReason(command), `expected a block: ${command}`);
  }
});

test("allows --force-with-lease and anything that only mentions a force push", () => {
  for (const command of [
    "git push --force-with-lease origin feature",
    "git push --force-with-lease=feature:abc1234 origin feature",
    'grep -rn "git push --force" docs/',
    'echo "git push --force origin main"',
    "bash -c 'git push --force'",
  ]) {
    assert.equal(forcePushReason(command), null, `expected no block: ${command}`);
  }
});

test("ignores heredoc bodies", () => {
  const command = "cat > notes.md <<'EOF'\ngit push --force origin main\nEOF\ncat notes.md";
  assert.equal(forcePushReason(command), null);
  assert.equal(protectedPushReason(command), null);
  assert.ok(!stripHeredocs(command).includes("--force"));
});

test("blocks direct, deleted, and mirrored pushes into protected branches", () => {
  for (const command of [
    "git push origin main",
    "git push -u origin main",
    "git push origin HEAD:main",
    "git push origin refs/heads/main",
    "git push origin feat:x:production",
    "git push --delete origin main",
    "git push origin :main",
    "git push --all origin",
    "git push --mirror",
  ]) {
    assert.ok(protectedPushReason(command), `expected a block: ${command}`);
  }
});

test("allows feature-branch pushes and pushes whose destination is not protected", () => {
  for (const command of [
    "git push origin feature/billing",
    "git push -u origin feat/x",
    "git push origin main:feature",
    "git push origin",
    "git push",
    "git push --tags origin",
    "git status",
  ]) {
    assert.equal(protectedPushReason(command), null, `expected no block: ${command}`);
  }
});

test("honours a custom protected-branch list", () => {
  const policy = { ...POLICY, protectedBranches: ["release"] };
  assert.ok(protectedPushReason("git push origin release", policy));
  assert.equal(protectedPushReason("git push origin main", policy), null);
});

test("blocks every commit-identity override", () => {
  for (const command of [
    'git commit -m "x" --author="Alice <alice@example.com>"',
    "git commit -m x --author Alice",
    "git -c user.email=alice@example.com commit -m x",
    "git -cuser.name=Alice commit -m x",
    "git config user.email alice@example.com",
    "git config --global user.name Alice",
    "git config --unset user.email",
    "GIT_AUTHOR_EMAIL=alice@example.com git commit -m x",
    "GIT_COMMITTER_NAME=Alice git commit -m x",
    "export GIT_AUTHOR_EMAIL=alice@example.com",
  ]) {
    assert.ok(identityReason(command), `expected a block: ${command}`);
  }
});

test("allows reading identity, searching by author, and messages that mention one", () => {
  for (const command of [
    "git config user.email",
    "git config --get user.email",
    "git config --list",
    "git log --author=alice",
    "git log --author='Alice <alice@example.com>' -n 5",
    'git commit -m "GIT_AUTHOR_EMAIL=x explains the guard"',
    "git status",
  ]) {
    assert.equal(identityReason(command), null, `expected no block: ${command}`);
  }
});

test("policy carries the three rules and a hint", () => {
  assert.ok(POLICY.protectedBranches.includes("main"));
  assert.ok(POLICY.identityHint.length > 40);
});
