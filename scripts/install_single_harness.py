#!/usr/bin/env python3
"""install_single_harness.py — Deploy unified-product-engineering + 13 native sub-agents.

Verified against latest official CLI/app docs (Dec 2026) for all 6 harnesses + generic:
  - commandcode : .commandcode/skills/ + .commandcode/agents/*.md
                  (exact snake_case tool IDs: read_file, read_directory, grep, glob,
                   edit_file, write_file, shell_command, run_command, web_search, web_fetch;
                   disallowedTools; reasoningEffort)
  - claude      : .claude/skills/ + .claude/agents/*.md
                  (PascalCase tools; disallowedTools with mcp__* on read-only panels;
                   omitClaudeMd: true on independent-reviewer* for true unsteered isolation; effort)
  - grok        : Terminal UI -> .grok/skills/ + .grok/agents/*.md
                  Agents Window / Cloud -> --grok-surface agents-window (or `both`) writes
                  .cursor/skills/ + .cursor/agents/*.md
  - codex       : .agents/skills/ (official Codex CLI local/user skill path) +
                  .codex/agents/*.toml (standalone TOML with sandbox_mode & model_reasoning_effort)
  - opencode    : .opencode/skills/ (~/.config/opencode/skills/) +
                  .opencode/agents/*.md (~/.config/opencode/agents/*.md)
                  Native OpenCode 2.0 `permissions:` array using `shell`/`subagent` action names
                  and strictly schema-only keys (no `name:` or legacy `tools:`/`permission:` keys).
  - fx          : .fx/skills/ (real copies, never symlinks) +
                  .fx/agents/<name>/{profile.json,prompt.md} (verified built-in tool names,
                  mcp_servers: [] on read-only panels, profile <=64 KiB, prompt <=256 KiB)
  - generic     : .agents/skills/ + .agents/agents/*.md (portable YAML frontmatter)

Examples:
  # Install into all 6 harnesses (project-local) with 3-tier model panel:
  python3 scripts/install_single_harness.py --target all --scope project --project-dir /path/to/repo \
    --model-top nexrouter/opus-model --model-mid nexrouter/sonnet-model --model-fast nexrouter/haiku-model \
    --emit-agents-snippet

  # Grok Build both Terminal UI (.grok/) and Agents Window (.cursor/):
  python3 scripts/install_single_harness.py --target grok --grok-surface both --scope project --project-dir .
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
ALL_HARNESSES = ("commandcode", "claude", "grok", "codex", "opencode", "fx")
VALID_TARGETS = (*ALL_HARNESSES, "generic")

INDEPENDENT_REVIEWER_AGENTS = {
    "independent-reviewer",
    "independent-reviewer-mid",
    "independent-reviewer-fast",
}
READONLY_AGENTS = INDEPENDENT_REVIEWER_AGENTS | {
    "security-perf-auditor",
    "security-perf-auditor-mid",
    "security-perf-auditor-fast",
}

# Exact canonical snake_case tool IDs for Command Code (commandcode.ai/docs/agents & /permissions)
COMMANDCODE_TOOLS_BY_AGENT: dict[str, tuple[str | list[str], list[str]]] = {
    # agent_name: (tools_allowlist_or_star, disallowed_tools)
    "product-coordinator": ("*", []),
    "product-strategist": (
        ["read_file", "read_directory", "grep", "glob", "write_file", "edit_file", "web_search", "web_fetch"],
        ["shell_command", "run_command", "monitor_command", "kill_shell", "agent"],
    ),
    "research-scout": (
        ["read_file", "read_directory", "grep", "glob", "web_search", "web_fetch"],
        ["edit_file", "write_file", "shell_command", "run_command", "monitor_command", "kill_shell", "agent"],
    ),
    "app-builder": (
        ["read_file", "read_directory", "grep", "glob", "edit_file", "write_file", "shell_command", "run_command", "monitor_command", "kill_shell"],
        ["agent"],
    ),
    "test-verifier": (
        ["read_file", "read_directory", "grep", "glob", "edit_file", "write_file", "shell_command", "run_command", "monitor_command", "kill_shell"],
        ["agent"],
    ),
    "harness-maintainer": (
        ["read_file", "read_directory", "grep", "glob", "edit_file", "write_file", "shell_command", "run_command", "monitor_command", "kill_shell"],
        ["agent"],
    ),
    "work-editor": (
        ["read_file", "edit_file", "write_file", "shell_command"],
        ["web_search", "web_fetch", "agent"],
    ),
}
COMMANDCODE_READONLY_TOOLS = (
    ["read_file", "read_directory", "grep", "glob"],
    ["edit_file", "write_file", "shell_command", "run_command", "monitor_command", "kill_shell", "web_search", "web_fetch", "agent"],
)

# Exact built-in tool profiles for fx (fx.sh/docs/configure-fx/agent-profiles & /capabilities/tools)
FX_TOOLS_BY_AGENT: dict[str, tuple[list[str], list[str] | None]] = {
    "product-coordinator": (["*"], None),
    "product-strategist": (
        ["read_file", "grep_files", "glob_files", "write_file", "edit_file", "web_search", "web_fetch", "skill", "read_tool_result"],
        [],
    ),
    "research-scout": (
        ["read_file", "grep_files", "glob_files", "web_search", "web_fetch", "read_tool_result"],
        [],
    ),
    "app-builder": (["*", "!subagent"], None),
    "test-verifier": (["*", "!subagent"], None),
    "harness-maintainer": (["*", "!subagent"], None),
    "independent-reviewer": (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []),
    "independent-reviewer-mid": (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []),
    "independent-reviewer-fast": (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []),
    "security-perf-auditor": (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []),
    "security-perf-auditor-mid": (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []),
    "security-perf-auditor-fast": (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []),
    "work-editor": (["read_file", "edit_file", "write_file", "shell", "skill"], []),
}


def parse_agent(path: Path) -> tuple[dict[str, str], str]:
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", raw, re.DOTALL)
    if not m:
        raise ValueError(f"Agent missing YAML frontmatter: {path}")
    fm: dict[str, str] = {}
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if km:
            k, v = km.group(1), km.group(2).strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            fm[k] = v
    body = raw[m.end():].lstrip("\n")
    return fm, body


def yaml_escape(val: str) -> str:
    return val.replace("\\", "\\\\").replace('"', '\\"')


def toml_escape_basic(val: str) -> str:
    return val.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def toml_escape_multiline(val: str) -> str:
    escaped = val.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return escaped.rstrip() + "\n"


def render_agent_artifacts(
    fm: dict[str, str],
    body: str,
    target: str,
    tier_models: dict[str, str | None],
) -> list[tuple[str, str]]:
    name = fm["name"]
    desc = fm["description"]
    mode = fm.get("mode", "subagent")
    tier = fm.get("model_tier", "mid")
    effort = fm.get("effort", "medium")
    model = tier_models.get(tier)
    tools_list = [t.strip() for t in fm.get("tools", "").split(",") if t.strip()]
    disallowed_list = [t.strip() for t in fm.get("disallowedTools", "").split(",") if t.strip()]
    is_readonly = name in READONLY_AGENTS
    is_independent_reviewer = name in INDEPENDENT_REVIEWER_AGENTS

    if target == "claude":
        cc_disallowed = list(disallowed_list)
        if is_readonly and "mcp__*" not in cc_disallowed:
            cc_disallowed.append("mcp__*")
        lines = [
            "---",
            f"name: {name}",
            f'description: "{yaml_escape(desc)}"',
        ]
        if tools_list:
            lines.append(f"tools: {', '.join(tools_list)}")
        if cc_disallowed:
            lines.append(f"disallowedTools: {', '.join(cc_disallowed)}")
        if model:
            lines.append(f"model: {model}")
        if effort:
            lines.append(f"effort: {effort}")
        if is_independent_reviewer:
            lines.append("omitClaudeMd: true")
        lines.append("---")
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + body)]

    if target == "commandcode":
        cc_tools, cc_deny = (
            COMMANDCODE_READONLY_TOOLS
            if is_readonly
            else COMMANDCODE_TOOLS_BY_AGENT.get(name, ("*", ["agent"]))
        )
        lines = [
            "---",
            f"name: {name}",
            f'description: "{yaml_escape(desc)}"',
        ]
        if cc_tools == "*":
            lines.append('tools: "*"')
        else:
            lines.append(f"tools: {', '.join(cc_tools)}")
        if cc_deny:
            lines.append(f"disallowedTools: {', '.join(cc_deny)}")
        if model:
            lines.append(f"model: {model}")
        if effort:
            lines.append(f"reasoningEffort: {effort}")
        lines.append("---")
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + body)]

    if target == "grok":
        lines = [
            "---",
            f"name: {name}",
            f'description: "{yaml_escape(desc)}"',
            f"model: {model if model else 'inherit'}",
        ]
        if is_readonly:
            lines.append("readonly: true")
        if tools_list:
            lines.append(f"tools: {', '.join(tools_list)}")
        if disallowed_list:
            lines.append(f"disallowedTools: {', '.join(disallowed_list)}")
        lines.append("---")
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + body)]

    if target == "codex":
        sandbox = "read-only" if (is_readonly or name == "research-scout") else "workspace-write"
        lines = [
            f'name = "{toml_escape_basic(name)}"',
            f'description = "{toml_escape_basic(desc)}"',
        ]
        if model:
            lines.append(f'model = "{toml_escape_basic(model)}"')
        if effort:
            lines.append(f'model_reasoning_effort = "{toml_escape_basic(effort)}"')
        lines.append(f'sandbox_mode = "{sandbox}"')
        lines.append('developer_instructions = """')
        lines.append(toml_escape_multiline(body).rstrip("\n"))
        lines.append('"""')
        return [(f"{name}.toml", "\n".join(lines) + "\n")]

    if target == "opencode":
        allow_write = ("Write" in tools_list or "Edit" in tools_list) and not is_readonly
        allow_bash = ("Bash" in tools_list) and not is_readonly
        allow_web = ("WebSearch" in tools_list or "WebFetch" in tools_list) and not is_readonly
        allow_subagent = (name == "product-coordinator")

        # Keep strictly schema-valid OpenCode keys (NO `name:`, NO legacy `tools:` map)
        # so OpenCode 2.x never swallows permissions into request.body.
        lines = [
            "---",
            f'description: "{yaml_escape(desc)}"',
            f"mode: {mode}",
        ]
        if model:
            lines.append(f"model: {model}")

        # Native OpenCode 2.0 `permissions:` array (strict schema-only keys)
        rules: list[tuple[str, str, str]] = []
        if name == "product-coordinator":
            rules = []  # primary orchestrator keeps full permissions
        elif is_readonly:
            rules = [
                ("*", "*", "deny"),
                ("read", "*", "allow"),
                ("glob", "*", "allow"),
                ("grep", "*", "allow"),
                ("list", "*", "allow"),
                ("skill", "*", "allow"),
            ]
        else:
            if not allow_write:
                rules.append(("edit", "*", "deny"))
            if not allow_bash:
                rules.append(("shell", "*", "deny"))
            if not allow_web:
                rules.append(("webfetch", "*", "deny"))
                rules.append(("websearch", "*", "deny"))
            if not allow_subagent:
                rules.append(("subagent", "*", "deny"))
        if rules:
            lines.append("permissions:")
            for act, res, eff in rules:
                lines.append(f'  - action: "{act}"')
                lines.append(f'    resource: "{res}"')
                lines.append(f'    effect: "{eff}"')

        lines.append("---")
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + body)]

    if target == "fx":
        fx_tools, fx_mcp = FX_TOOLS_BY_AGENT.get(
            name,
            (["read_file", "grep_files", "glob_files", "read_tool_result", "skill"], []) if is_readonly else (["*", "!subagent"], None),
        )
        profile: dict[str, object] = {
            "description": desc,
            "tools": fx_tools,
            "prompt": "append",
        }
        if fx_mcp is not None:
            profile["mcp_servers"] = fx_mcp
        if model:
            profile["model"] = model
        if effort in ("low", "medium", "high"):
            profile["effort"] = effort
        return [
            (f"{name}/profile.json", json.dumps(profile, indent=2) + "\n"),
            (f"{name}/prompt.md", body),
        ]

    # generic portable format
    lines = [
        "---",
        f"name: {name}",
        f'description: "{yaml_escape(desc)}"',
        f"mode: {mode}",
        f"model_tier: {tier}",
    ]
    if model:
        lines.append(f"model: {model}")
    if effort:
        lines.append(f"effort: {effort}")
    if tools_list:
        lines.append(f"tools: {', '.join(tools_list)}")
    if disallowed_list:
        lines.append(f"disallowedTools: {', '.join(disallowed_list)}")
    if fm.get("isolation"):
        lines.append(f"isolation: {fm['isolation']}")
    lines.append("---")
    return [(f"{name}.md", "\n".join(lines) + "\n\n" + body)]


def resolve_install_targets(
    target: str,
    scope: str,
    project_dir: Path,
    home_dir: Path,
    grok_surface: str = "terminal",
) -> list[tuple[str, Path, Path]]:
    """Return list of (label, skill_dst, agents_dst) pairs for the target."""
    if target == "commandcode":
        base = (project_dir / ".commandcode") if scope == "project" else (home_dir / ".commandcode")
        return [("commandcode", base / "skills" / "unified-product-engineering", base / "agents")]
    if target == "claude":
        base = (project_dir / ".claude") if scope == "project" else (home_dir / ".claude")
        return [("claude", base / "skills" / "unified-product-engineering", base / "agents")]
    if target == "grok":
        out: list[tuple[str, Path, Path]] = []
        if grok_surface in ("terminal", "both"):
            base = (project_dir / ".grok") if scope == "project" else (home_dir / ".grok")
            out.append(("grok-terminal", base / "skills" / "unified-product-engineering", base / "agents"))
        if grok_surface in ("agents-window", "both"):
            base = (project_dir / ".cursor") if scope == "project" else (home_dir / ".cursor")
            out.append(("grok-agents-window", base / "skills" / "unified-product-engineering", base / "agents"))
        return out
    if target == "codex":
        # Latest Codex CLI docs: skills live in .agents/skills ($CWD/.agents/skills or $HOME/.agents/skills);
        # custom subagents live in .codex/agents/*.toml (~/.codex/agents/*.toml).
        skills_base = (project_dir / ".agents") if scope == "project" else (home_dir / ".agents")
        agents_base = (project_dir / ".codex") if scope == "project" else (home_dir / ".codex")
        return [("codex", skills_base / "skills" / "unified-product-engineering", agents_base / "agents")]
    if target == "opencode":
        base = (project_dir / ".opencode") if scope == "project" else (home_dir / ".config" / "opencode")
        return [("opencode", base / "skills" / "unified-product-engineering", base / "agents")]
    if target == "fx":
        base = (project_dir / ".fx") if scope == "project" else (home_dir / ".fx")
        return [("fx", base / "skills" / "unified-product-engineering", base / "agents")]
    base = (project_dir / ".agents") if scope == "project" else (home_dir / ".agents")
    return [("generic", base / "skills" / "unified-product-engineering", base / "agents")]


def parse_targets(raw: str) -> list[str]:
    if raw.strip().lower() == "all":
        return list(ALL_HARNESSES)
    out: list[str] = []
    for part in raw.split(","):
        t = part.strip().lower()
        if not t:
            continue
        if t == "all":
            for h in ALL_HARNESSES:
                if h not in out:
                    out.append(h)
        elif t in VALID_TARGETS:
            if t not in out:
                out.append(t)
        else:
            raise ValueError(
                f"Unknown target {t!r}. Valid targets: {', '.join(VALID_TARGETS)}, or 'all'."
            )
    if not out:
        raise ValueError("No valid targets specified.")
    return out


AGENTS_SNIPPET = """## Product Engineering Workflow Router (`unified-product-engineering`)

Delegate to the installed specialist sub-agents instead of doing everything in one thread.
Specify UI and product requirements with concrete terms and numeric thresholds (`modules/product/product-craft/MODULE.md`), never "smoother" or "easier to use".

| When doing | Sub-Agent / Profile | Load Module |
|---|---|---|
| Lost / starting fresh *(explicit)* | `product-coordinator` | `modules/product/start-here/MODULE.md` |
| Idea, proposal, segments, competitors | `research-scout` (`fast`) → `product-strategist` (`top`) | `modules/product/<module>/MODULE.md` |
| Any UI screen, component, or mock | `app-builder` (`mid`) | `ui-design` + `product-craft` |
| Polish, friction log, paper cuts, UX spec | `product-coordinator` / `app-builder` | `modules/product/product-craft/MODULE.md` |
| Auth, DB, Clerk, MCP, email, envs | `app-builder` (`mid`, worktrees if parallel) | `modules/app-stack/<module>/MODULE.md` |
| Tests, coverage map, system docs | `test-verifier` (`mid`) | `modules/ai-shipping/<module>/MODULE.md` |
| Any deploying push or release | 3-tier `independent-reviewer` (`top`/`mid`/`fast`) → `product-coordinator` verify | `scripts/prepare_review_subject.py --panel` + `release-gate` |
| Full pre-ship audit *(explicit)* | `product-coordinator` + 3-tier `security-perf-auditor` & review panels | `modules/ai-shipping/ship-check/MODULE.md` |
| Handover or setup retro *(explicit)* | `harness-maintainer` | `handover` / `retro` |
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install unified-product-engineering skill and 13 native sub-agents across harnesses."
    )
    parser.add_argument(
        "--target",
        required=True,
        help="Harness target: commandcode, claude, grok, codex, opencode, fx, generic, all, or comma-separated list.",
    )
    parser.add_argument("--scope", choices=["project", "user"], default="project")
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--home-dir", type=Path, default=Path.home())
    parser.add_argument("--model-top", type=str, default=None, help="Model ID for top-tier agents")
    parser.add_argument("--model-mid", type=str, default=None, help="Model ID for mid-tier agents")
    parser.add_argument("--model-fast", type=str, default=None, help="Model ID for fast-tier agents")
    parser.add_argument(
        "--grok-surface",
        choices=["terminal", "agents-window", "both"],
        default="terminal",
        help="Grok Build surface: terminal (.grok/), agents-window (.cursor/), or both.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview installation paths without writing files")
    parser.add_argument("--emit-agents-snippet", action="store_true", help="Print compact AGENTS.md router snippet")
    args = parser.parse_args()

    try:
        targets = parse_targets(args.target)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    project_dir = args.project_dir.resolve()
    home_dir = args.home_dir.resolve()
    tier_models = {"top": args.model_top, "mid": args.model_mid, "fast": args.model_fast}
    src_agents = sorted((PACKAGE_ROOT / "agents").glob("*.md"))

    copied_skills: set[Path] = set()

    for target in targets:
        planned: list[tuple[str, str]] = []
        for sa in src_agents:
            fm, body = parse_agent(sa)
            planned.extend(render_agent_artifacts(fm, body, target, tier_models))

        for label, skill_dst, agents_dst in resolve_install_targets(
            target, args.scope, project_dir, home_dir, grok_surface=args.grok_surface
        ):
            if args.dry_run:
                print(f"[DRY RUN] target={label} scope={args.scope}")
                print(f"  Skill  -> {skill_dst}")
                print(f"  Agents -> {agents_dst} ({len(planned)} file(s): {', '.join(p for p, _ in planned)})")
                continue

            if skill_dst not in copied_skills:
                if skill_dst.exists():
                    shutil.rmtree(skill_dst)
                skill_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(
                    PACKAGE_ROOT,
                    skill_dst,
                    symlinks=False,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
                copied_skills.add(skill_dst)

            agents_dst.mkdir(parents=True, exist_ok=True)
            for rel_out, content in planned:
                out_path = agents_dst / rel_out
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(content, encoding="utf-8", newline="\n")

            print(f"Installed target={label} (scope={args.scope}):")
            print(f"  Skill:  {skill_dst}")
            print(f"  Agents: {agents_dst} ({len(planned)} file(s))")

    if args.emit_agents_snippet:
        print("\n" + AGENTS_SNIPPET.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
