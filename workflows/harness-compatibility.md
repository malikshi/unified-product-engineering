# Harness Compatibility Matrix (6 Single-Harness Targets)

`unified-product-engineering` installs **1 skill slot** + **8 native sub-agents** adapted to the exact file layout and schema of each supported single CLI/harness. Run `scripts/install_single_harness.py --target <harness>` (or `--target all` / comma-separated list).

## Directory & Agent Format Matrix

| Harness (`--target`) | Skill Root (Project / User) | Agent Format & Path (Project / User) | Read-Only Isolation Enforcement |
|---|---|---|---|
| **Command Code** (`commandcode`) | `.commandcode/skills/unified-product-engineering/`<br>`~/.commandcode/skills/unified-product-engineering/` | Markdown + YAML frontmatter (`reasoningEffort`, `tools`, `disallowedTools`, `showOutput`)<br>`.commandcode/agents/<name>.md` / `~/.commandcode/agents/<name>.md` | Explicit `tools` allowlist + `disallowedTools` deny list; `showOutput: true` on reviewers |
| **Claude Code** (`claude`) | `.claude/skills/unified-product-engineering/`<br>`~/.claude/skills/unified-product-engineering/` | Markdown + YAML frontmatter (`effort`, `tools`, `disallowedTools`, `model`)<br>`.claude/agents/<name>.md` / `~/.claude/agents/<name>.md` | Explicit `tools: Read, Grep, Glob` + `disallowedTools` deny list |
| **Grok Build** (`grok`) | `.grok/skills/unified-product-engineering/`<br>`~/.grok/skills/unified-product-engineering/` | Markdown + YAML frontmatter (`readonly: true`, `tools`, `disallowedTools`, `model`)<br>`.grok/agents/<name>.md` / `~/.grok/agents/<name>.md` | `readonly: true` + explicit `tools` / `disallowedTools` |
| **OpenAI Codex** (`codex`) | `.codex/skills/unified-product-engineering/`<br>`~/.codex/skills/unified-product-engineering/` | Standalone TOML (`name`, `description`, `model`, `model_reasoning_effort`, `sandbox_mode`, `developer_instructions`)<br>`.codex/agents/<name>.toml` / `~/.codex/agents/<name>.toml` | `sandbox_mode = "read-only"` + `model_reasoning_effort = "high"` |
| **OpenCode** (`opencode`) | `.opencode/skills/unified-product-engineering/`<br>`~/.config/opencode/skills/unified-product-engineering/` | Markdown + YAML frontmatter (`description`, `mode`, `model`, `tools: {write, edit, bash, webfetch}`)<br>`.opencode/agents/<name>.md` / `~/.config/opencode/agents/<name>.md` | `mode: subagent` + `write: false`, `edit: false`, `bash: false`, `webfetch: false` |
| **fx (`fx.sh`)** (`fx`) | `.fx/skills/unified-product-engineering/`<br>`~/.fx/skills/unified-product-engineering/` | Profile directory (`profile.json` + `prompt.md`, `"prompt": "append"`)<br>`.fx/agents/<name>/` / `~/.fx/agents/<name>/` | `tools: ["read_file", "grep_files", "glob_files", "read_tool_result", "skill"]` + `mcp_servers: []` |
| **Generic** (`generic`) | `.agents/skills/unified-product-engineering/`<br>`~/.agents/skills/unified-product-engineering/` | Portable Markdown + YAML frontmatter<br>`.agents/agents/<name>.md` / `~/.agents/agents/<name>.md` | Portable `tools`, `disallowedTools`, and `isolation` metadata |

## Harness-Specific Operational Notes

- **Command Code (`cmd` / `cmdc` on Windows):** Subagents run one level deep (the `agent` tool is removed from subagents automatically) and honor `PreToolUse` hooks. Always use `reasoningEffort` (never `effort`). Invoke the skill via `/unified-product-engineering` or describe the task naturally.
- **Claude Code:** Supports `effort` and `disallowedTools` directly in `.claude/agents/*.md`. Keep `CLAUDE.md` as `@AGENTS.md` (or use `AGENTS.md` canonically) when wiring the router snippet from `--emit-agents-snippet`.
- **Grok Build:** Reads `.grok/skills/` and `.grok/agents/` (and also recognizes `.agents/skills/`). Read-only reviewers set `readonly: true` plus `disallowedTools`. For plain cross-surface project rules, put the router snippet in root `AGENTS.md`.
- **OpenAI Codex:** Custom subagents **must** be standalone `.toml` files in `.codex/agents/` or `~/.codex/agents/` with top-level keys before any `[table]` header. Codex only spawns subagents when explicitly asked in the prompt, `AGENTS.md`, or a skill—run `--emit-agents-snippet` and paste the router table into `AGENTS.md`. Verify load health with `codex doctor`.
- **OpenCode:** Primary agent (`product-coordinator`) sets `mode: primary`; specialists set `mode: subagent`. Map custom router models directly during install with `--model-top`, `--model-mid`, and `--model-fast`.
- **`fx` (`fx.sh`):** Never symlink into `~/.fx/skills/`—`fx` ignores symlinks there, so `install_single_harness.py` always copies real files. Profiles in `~/.fx/agents/` take precedence over `.fx/agents/`. Read-only reviewers explicitly set `"mcp_servers": []` and omit `shell`, `write_file`, `edit_file`, `web_search`, `web_fetch`, and `subagent`. Invoke via `$unified-product-engineering` or `/skills`.
