#!/usr/bin/env python3
"""install_single_harness.py — Deploy or uninstall unified-product-engineering + 13 native sub-agents.

Verified against latest official CLI/app docs (Dec 2026) for all 7 harnesses + generic:
  - commandcode : .commandcode/skills/ + .commandcode/agents/*.md
                  (canonical snake_case tool IDs, disallowedTools, reasoningEffort)
  - claude      : .claude/skills/ + .claude/agents/*.md
                  (PascalCase tools; disallowedTools with mcp__* on read-only panels;
                   omitClaudeMd: true on independent-reviewer*; effort)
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
  - capy        : .agents/skills/ (Capy's preferred repository skill root) +
                  .capy/subagents/<name>.md ready-to-paste subagent briefs (Capy registers no
                  agent files; a subagent starts from its prompt alone) +
                  .capy/rules/unified-product-engineering.md always-apply router rule.
                  --scope user writes the skill into a Capy Drive location instead
                  (<drive>/skills/unified-product-engineering/) + <skill>/capy/subagents/.
                  Capy's native hook plugin lives in capy-plugin/ (install from GitHub).
  - generic     : .agents/skills/ + .agents/agents/*.md (portable YAML frontmatter)

Examples:
  # Install into all 7 harnesses (project-local) with 3-tier model panel:
  python3 scripts/install_single_harness.py --target all --scope project --project-dir /path/to/repo \
    --model-top nexrouter/opus-model --model-mid nexrouter/sonnet-model --model-fast nexrouter/haiku-model \
    --emit-agents-snippet

  # Grok Build both Terminal UI (.grok/) and Agents Window (.cursor/):
  python3 scripts/install_single_harness.py --target grok --grok-surface both --scope project --project-dir .

  # Capy project install (skill + 13 subagent briefs + always-apply rule):
  python3 scripts/install_single_harness.py --target capy --scope project --project-dir . --emit-agents-snippet

  # Capy user install into a Drive location (personal drive, shared across projects):
  python3 scripts/install_single_harness.py --target capy --scope user --capy-drive-location user-malikshi

  # Cleanly remove ONLY unified-product-engineering + its 13 managed agents:
  python3 scripts/install_single_harness.py --target commandcode --scope project --project-dir . --uninstall
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
ALL_HARNESSES = ("commandcode", "claude", "grok", "codex", "opencode", "fx", "capy")
VALID_TARGETS = (*ALL_HARNESSES, "generic")

CAPY_SKILL_NAME = "unified-product-engineering"
CAPY_PRIMARY_AGENT = "product-coordinator"
CAPY_BRIEF_DIR = Path(".capy") / "subagents"
CAPY_RULE_REL = Path(".capy") / "rules" / f"{CAPY_SKILL_NAME}.md"

COPY_IGNORE_PATTERNS = (
    "__pycache__",
    "*.pyc",
    "*.pyo",
    ".pytest_cache",
    ".git",
    ".DS_Store",
    "Thumbs.db",
    ".env",
    ".env.*",
    "*.local",
    "reports",
    "tmp",
    ".commandcode",
    ".claude",
    ".grok",
    ".cursor",
    ".codex",
    ".opencode",
    ".fx",
    ".agents",
    ".capy",
)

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
# Capy placement: read-only work shares the parent machine; research-scout reads and browses only.
CAPY_SHARED_AGENTS = READONLY_AGENTS | {"research-scout"}

# Exact canonical snake_case tool IDs for Command Code (commandcode.ai/docs/agents & /permissions)
COMMANDCODE_TOOLS_BY_AGENT: dict[str, tuple[str | list[str], list[str]]] = {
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
        ["read_file", "read_directory", "grep", "glob", "edit_file", "write_file", "shell_command"],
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
    "work-editor": (["read_file", "grep_files", "glob_files", "edit_file", "write_file", "shell", "skill"], []),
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
    return (
        val.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )


def toml_escape_basic(val: str) -> str:
    return (
        val.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )


def toml_escape_multiline(val: str) -> str:
    escaped = val.replace("\r\n", "\n").replace("\r", "\n").replace("\\", "\\\\")
    escaped = re.sub(r'"{3,}', lambda m: '\\"' * len(m.group(0)), escaped)
    escaped = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", lambda m: f"\\u{ord(m.group(0)):04x}", escaped)
    return escaped.rstrip() + "\n"


def _is_relative_to(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def format_skill_root_display(skill_dst: Path, scope: str, project_dir: Path, home_dir: Path) -> str:
    """Return a portable display path for agents (repo-relative for project, ~/... for user)."""
    if scope == "project":
        try:
            return skill_dst.resolve().relative_to(project_dir.resolve()).as_posix()
        except ValueError:
            return skill_dst.resolve().as_posix()
    try:
        rel_home = skill_dst.resolve().relative_to(home_dir.resolve()).as_posix()
        return f"~/{rel_home}"
    except ValueError:
        return skill_dst.resolve().as_posix()


def inject_skill_root(body: str, skill_root_display: str | None) -> str:
    """Inject resolved skill root header and substitute `<skill-root>` so fresh sub-agents never hit ENOENT."""
    if not skill_root_display:
        return body
    resolved_body = body.replace("<skill-root>", skill_root_display)
    header = (
        f"> **Skill root:** `{skill_root_display}` — resolve all `modules/...`, `workflows/...`, "
        "and `scripts/...` paths below relative to this directory.\n\n"
    )
    return header + resolved_body.lstrip("\n")


def _remove_tree(path: Path) -> None:
    """Remove a tree even when a syncing filesystem (Capy Drive) deletes empty dirs underneath us."""
    def ignore_missing(func, target, exc_info):  # type: ignore[no-untyped-def]
        if isinstance(exc_info[1], FileNotFoundError):
            return
        raise exc_info[1]

    if path.exists():
        shutil.rmtree(path, onerror=ignore_missing)


def _copy_tree_direct(src_root: Path, dst_root: Path) -> None:
    """Copy file by file, recreating a directory a syncing filesystem pruned between mkdir and write."""
    for current, _dirs, files in os.walk(src_root):
        target_dir = dst_root / Path(current).relative_to(src_root)
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in files:
            source = Path(current) / name
            target = target_dir / name
            try:
                shutil.copy2(source, target)
            except FileNotFoundError:
                target_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)


def _package_ignore(src_root: Path):
    """Ignore package noise everywhere, and the package's own root AGENTS.md only at the root."""
    base_ignore = shutil.ignore_patterns(*COPY_IGNORE_PATTERNS)

    def ignore(directory: str, names: list[str]) -> set[str]:
        ignored = set(base_ignore(directory, names))
        if Path(directory).resolve() == src_root and "AGENTS.md" in names:
            ignored.add("AGENTS.md")
        return ignored

    return ignore


def safe_copy_skill(src: Path, dst: Path) -> str:
    """Safely copy skill package from src to dst without self-deletion or nested .git leakage.

    Returns status string: 'skipped-self' or 'copied'.
    """
    src_res = src.resolve()
    dst_res = dst.resolve()

    if src_res == dst_res:
        return "skipped-self"

    if _is_relative_to(src_res, dst_res):
        raise RuntimeError(
            f"Refusing to overwrite destination {dst_res} because source package {src_res} is inside it."
        )

    dst_res.parent.mkdir(parents=True, exist_ok=True)
    # If dst is inside src (e.g., installing project-local inside cloned repo), stage in system temp
    # so the staging dir itself is never walked by copytree.
    stage_base = None if _is_relative_to(dst_res, src_res) else str(dst_res.parent)
    stage_parent = Path(tempfile.mkdtemp(prefix=".upe-stage-", dir=stage_base))
    stage_dir = stage_parent / dst_res.name
    try:
        shutil.copytree(
            src_res,
            stage_dir,
            symlinks=False,
            ignore=_package_ignore(src_res),
        )
        _remove_tree(dst_res)
        try:
            shutil.move(str(stage_dir), str(dst_res))
        except (OSError, shutil.Error):
            # Capy Drive is a FUSE mount: it refuses directory renames (EBUSY), prunes empty
            # directories while a walk deletes them, and a failed move can leave a partial
            # destination. Remove tolerantly, then copy file by file, which works there.
            _remove_tree(dst_res)
            _copy_tree_direct(stage_dir, dst_res)
    finally:
        if stage_parent.exists():
            shutil.rmtree(stage_parent, ignore_errors=True)
    return "copied"


def render_agent_artifacts(
    fm: dict[str, str],
    body: str,
    target: str,
    tier_models: dict[str, str | None],
    skill_root_display: str | None = None,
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
    final_body = inject_skill_root(body, skill_root_display)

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
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + final_body)]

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
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + final_body)]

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
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + final_body)]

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
        lines.append(toml_escape_multiline(final_body).rstrip("\n"))
        lines.append('"""')
        return [(f"{name}.toml", "\n".join(lines) + "\n")]

    if target == "opencode":
        allow_write = ("Write" in tools_list or "Edit" in tools_list) and not is_readonly
        allow_bash = ("Bash" in tools_list) and not is_readonly
        allow_web = ("WebSearch" in tools_list or "WebFetch" in tools_list) and not is_readonly
        allow_subagent = (name == "product-coordinator")

        lines = [
            "---",
            f'description: "{yaml_escape(desc)}"',
            f"mode: {mode}",
        ]
        if model:
            lines.append(f"model: {model}")

        rules: list[tuple[str, str, str]] = []
        if name == "product-coordinator":
            rules = []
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
        return [(f"{name}.md", "\n".join(lines) + "\n\n" + final_body)]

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
            (f"{name}/prompt.md", final_body),
        ]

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
    return [(f"{name}.md", "\n".join(lines) + "\n\n" + final_body)]


def capy_machine_for(name: str) -> str:
    """Capy placement: the primary stays in the thread, read-only work shares it, writers get their own."""
    if name == CAPY_PRIMARY_AGENT:
        return "primary"
    return "shared" if name in CAPY_SHARED_AGENTS else "fresh"


def render_capy_brief(
    fm: dict[str, str],
    body: str,
    tier_models: dict[str, str | None],
    skill_root_display: str,
    drive_location: str | None = None,
) -> list[tuple[str, str]]:
    """Render one ready-to-paste Capy subagent brief.

    Capy registers no agent files: a subagent starts from its prompt alone, so every
    brief carries its skill root, its placement, and its reporting contract.
    """
    name = fm["name"]
    tier = fm.get("model_tier", "mid")
    effort = fm.get("effort", "medium")
    model = tier_models.get(tier)
    machine = capy_machine_for(name)
    is_primary = machine == "primary"
    is_readonly = name in READONLY_AGENTS
    is_scout = name == "research-scout"
    final_body = inject_skill_root(body, skill_root_display)

    if is_primary:
        role_line = "primary — this is the thread's own agent; never spawn it as a subagent"
        access_line = "full owner proxy: edits, git, deployments, release gates"
        machine_line = "none — it runs in the thread itself"
    elif is_readonly:
        role_line = "subagent — read-only review/audit worker"
        access_line = "read-only (held by this brief; Capy applies no per-subagent tool scope)"
        machine_line = "`shared` — the parent machine exactly as it stands, uncommitted changes included"
    elif is_scout:
        role_line = "subagent — read-only source gatherer"
        access_line = "read + web only (held by this brief)"
        machine_line = "`shared` — the parent machine exactly as it stands, uncommitted changes included"
    else:
        role_line = "subagent — scoped writer"
        access_line = "write, limited to the task brief handed to it"
        machine_line = (
            "`fresh` — its own machine with a clean checkout (on a paired-device thread use "
            "`device` for a fresh sibling worktree instead)"
        )
    if is_primary:
        model_row = (
            f"the thread's own model, chosen when the thread starts (tier `{tier}` normally runs `{model}`)"
            if model
            else f"the thread's own model, chosen when the thread starts (no `{tier}` model configured)"
        )
    else:
        model_row = (
            f"inherit the thread's model, or `{model}` (tier `{tier}`)"
            if model
            else f"inherit the thread's model (no `{tier}` model configured)"
        )

    lines = [
        f"# `{name}` — Capy brief ({tier} / {effort})",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Role | {role_line} |",
        f"| Machine | {machine_line} |",
        f"| Model | {model_row} |",
        f"| Access | {access_line} |",
        "",
        "## Launch",
        "",
    ]

    if is_primary:
        lines += [
            "- Run this as the thread's own agent: Capy registers no agent files, so this brief is a role card, and every other brief launches with `subagent.create` from here.",
            "- Load `SKILL.md` and the 1–3 modules the current step names; adjudicate every panel finding against disk here.",
            "- Treat the body's `worktree_manager.py` instructions as the one-machine fallback: a `fresh` subagent already has its own checkout, so create a worktree only when two writers must share one machine.",
            "- Open pull requests with `pr_create`, never `gh pr create`: CI, review, and merge wakes only arrive for PRs opened that way.",
        ]
    else:
        lines += [
            f"- Create it with `subagent.create`: one task titled `{name}: <the change>`, its `prompt` set to this file plus the task brief.",
            f"- Start it with `start: {{ machine: \"{'shared' if is_readonly or is_scout else 'fresh'}\" }}`"
            + (f', and `start.model.model_id: "{model}"` when you want the `{tier}` tier explicitly.' if model else "."),
            "- A subagent starts from its prompt alone: paste this brief, the skill root, the scoped task, and the exact verification command. It never sees this thread's history.",
        ]
        if is_scout:
            lines += [
                "- It reads the repository and the web only. Paste the research question, the sources already known, and the output shape (dated URL, quote, what it proves); never the builder conversation.",
                "- Keep its output to sourced facts with dates and links. A claim with no URL and no date is the strategist's job to make, not the scout's.",
            ]
        elif is_readonly:
            lines += [
                "- Hand it only the mechanical `subject.md` plus its own lens prompt from `scripts/prepare_review_subject.py --panel`. Never the builder conversation or another reviewer's report.",
                "- Verify its report with `--verify-panel` and save it verbatim as `round-<tier>.md`. A report showing an edit or a read refusal fails the round and must be rerun.",
                "- A review/audit worker fits `machine_size: \"small\"` unless the diff is unusually large.",
                "- Report a findings table with real `file:line` citations, severity, why it breaks, and the files actually read. `--verify-panel` fails a report that cites no repository file.",
            ]
        else:
            lines += [
                (
                    "- This is a Drive install: threads in that Drive scope load it, including `fresh` subagents, with no commit involved."
                    if drive_location
                    else "- Commit the installed skill before a `fresh` subagent starts, or install it with `--scope user` (Drive): a fresh machine only sees pushed commits."
                ),
                "- One writer per checkout. Parallel writers get separate `fresh` machines, so the native placement already replaces a manual worktree for them.",
                "- Have it ship from its own index with `pr_create(index: N)` and report the PR number, the commands it ran with exit codes, and anything it could not verify.",
                "- Report back in the `workflows/handoff-contract.md` shape: what changed, the commands run with exit codes, the unverified parts, and the PR link.",
            ]
    if drive_location:
        lines += [
            f"- This copy lives in Capy Drive (`{drive_location}`). On a machine without that folder, load the skill by name "
            f"(`${CAPY_SKILL_NAME}`) and treat the folder Capy loads as the skill root.",
        ]

    lines += ["", "---", "", final_body.rstrip("\n"), ""]
    return [(f"{name}.md", "\n".join(lines))]


def render_capy_rule(skill_root_display: str, brief_root_display: str, tier_models: dict[str, str | None]) -> str:
    """Render Capy's always-apply router rule (`.capy/rules/*.md` with `alwaysApply: true`)."""
    tier_bits = " / ".join(
        f"{tier}=`{tier_models[tier]}`" for tier in ("top", "mid", "fast") if tier_models.get(tier)
    )
    model_note = f" Model tiers: {tier_bits}." if tier_bits else ""
    return f"""---
description: Route product-engineering work through the unified-product-engineering skill, its Capy subagent briefs, and product-craft thresholds
alwaysApply: true
---

# Product engineering router (`{CAPY_SKILL_NAME}`)

Skill root: `{skill_root_display}` — resolve `modules/...`, `workflows/...`, and `scripts/...` there.
Subagent briefs: `{brief_root_display}` — launch with `subagent.create`; read-only panels on a `shared` machine, writers on `fresh` (or `device` on a paired-device thread).{model_note}

- Read `SKILL.md` first, then only the 1–3 `modules/<domain>/<module>/MODULE.md` files the step names. Never read all 39.
- Any UI screen, component, or mock also loads `modules/app-stack/ui-design/MODULE.md` + `modules/product/product-craft/MODULE.md`, and states 3–5 numeric thresholds (`perceived latency <100ms`, `Doherty <400ms`, `CLS <0.1`, frequency-gated motion, undo over confirm).
- Never clear code in the session that wrote it: `scripts/prepare_review_subject.py --panel` writes the subject and lens prompts outside the repo, `--verify-panel` checks every report, and the coordinator refutes each finding against disk.
- Any deploying push or release loads `modules/ai-shipping/release-gate/MODULE.md` and runs a fresh review panel first.
- Open pull requests with `pr_create`, never `gh pr create`: CI, review, and merge wakes only arrive for PRs opened that way.
"""


def render_capy_snippet(skill_root_display: str, brief_root_display: str) -> str:
    return f"""### On Capy (`{CAPY_SKILL_NAME}`)

Skill root: `{skill_root_display}`; subagent briefs: `{brief_root_display}`.
Launch the briefs with `subagent.create`: read-only panels (`independent-reviewer*`, `security-perf-auditor*`, `research-scout`) on a `shared` machine, writers on `fresh` (or `device` on a paired-device thread). Open PRs with `pr_create`, never `gh pr create`."""


def detect_capy_drive_location(home_dir: Path) -> tuple[str | None, list[str]]:
    """Find the person's Drive location folder; Capy names personal drives `user-<slug>`."""
    drive_root = home_dir / ".capy" / "drive"
    if not drive_root.is_dir():
        return None, []
    candidates = sorted(p.name for p in drive_root.iterdir() if p.is_dir() and p.name.startswith("user-"))
    if len(candidates) == 1:
        return candidates[0], candidates
    return None, candidates


def resolve_install_targets(
    target: str,
    scope: str,
    project_dir: Path,
    home_dir: Path,
    grok_surface: str = "terminal",
    capy_drive_location: str | None = None,
) -> list[tuple[str, Path, Path]]:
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
        skills_base = (project_dir / ".agents") if scope == "project" else (home_dir / ".agents")
        agents_base = (project_dir / ".codex") if scope == "project" else (home_dir / ".codex")
        return [("codex", skills_base / "skills" / "unified-product-engineering", agents_base / "agents")]
    if target == "opencode":
        base = (project_dir / ".opencode") if scope == "project" else (home_dir / ".config" / "opencode")
        return [("opencode", base / "skills" / "unified-product-engineering", base / "agents")]
    if target == "fx":
        base = (project_dir / ".fx") if scope == "project" else (home_dir / ".fx")
        return [("fx", base / "skills" / "unified-product-engineering", base / "agents")]
    if target == "capy":
        if scope == "project":
            skill_dst = project_dir / ".agents" / "skills" / CAPY_SKILL_NAME
            return [("capy", skill_dst, project_dir / CAPY_BRIEF_DIR)]
        location = capy_drive_location
        if not location:
            location, candidates = detect_capy_drive_location(home_dir)
            if not location:
                hint = (
                    f"found several: {', '.join(candidates)}" if candidates else "found none"
                )
                raise ValueError(
                    "Capy documents no user-level skills folder; --scope user installs into a Capy Drive "
                    f"location under {home_dir / '.capy' / 'drive'} ({hint}). "
                    "Pass --capy-drive-location <location-folder-name>."
                )
        drive_root = home_dir / ".capy" / "drive" / location
        if not drive_root.is_dir():
            drive_base = home_dir / ".capy" / "drive"
            existing = (
                sorted(p.name for p in drive_base.iterdir() if p.is_dir()) if drive_base.is_dir() else []
            )
            raise ValueError(
                f"No Capy Drive location at {drive_root}. "
                f"Existing locations: {', '.join(existing) if existing else 'none'}."
            )
        skill_dst = drive_root / "skills" / CAPY_SKILL_NAME
        return [("capy-drive", skill_dst, skill_dst / "capy" / "subagents")]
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


def render_agents_snippet(skill_roots: list[str], capy: dict[str, str] | None = None) -> str:
    roots_line = ", ".join(f"`{r}`" for r in skill_roots) if skill_roots else "`<skill-root>`"
    capy_part = ""
    if capy:
        capy_part = "\n\n" + render_capy_snippet(capy["skill"], capy["briefs"])
    return f"""## Product Engineering Workflow Router (`unified-product-engineering`)

Skill root: {roots_line} (resolve `modules/...`, `workflows/...`, and `scripts/...` here).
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
| Handover or setup retro *(explicit)* | `harness-maintainer` | `handover` / `retro` |{capy_part}"""


def uninstall_target(
    label: str,
    target: str,
    skill_dst: Path,
    agents_dst: Path,
    managed_names: list[str],
    dry_run: bool,
    extra_files: list[Path] | None = None,
    prune_dirs: list[Path] | None = None,
) -> None:
    """Safely remove ONLY our skill folder, ONLY our 13 managed agent artifacts, and our own rule file."""
    skill_res = skill_dst.resolve()
    pkg_res = PACKAGE_ROOT.resolve()
    removed_agents = 0

    for name in managed_names:
        if target == "fx":
            cand = agents_dst / name
            if cand.is_dir():
                if dry_run:
                    print(f"[DRY RUN] Would remove agent dir -> {cand}")
                else:
                    shutil.rmtree(cand)
                removed_agents += 1
        else:
            ext = ".toml" if target == "codex" else ".md"
            cand = agents_dst / f"{name}{ext}"
            if cand.is_file() or cand.is_symlink():
                if dry_run:
                    print(f"[DRY RUN] Would remove agent file -> {cand}")
                else:
                    cand.unlink()
                removed_agents += 1

    for extra in extra_files or []:
        if extra.is_file() or extra.is_symlink():
            if dry_run:
                print(f"[DRY RUN] Would remove generated file -> {extra}")
            else:
                extra.unlink()

    skill_status = "not present"
    if skill_res == pkg_res:
        skill_status = "skipped (currently executing from this directory; remove manually)"
    elif skill_res.exists():
        if dry_run:
            skill_status = f"would remove {skill_res}"
        else:
            shutil.rmtree(skill_res)
            skill_status = f"removed {skill_res}"

    if not dry_run:
        for directory in prune_dirs or []:
            try:
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
            except OSError:
                pass

    prefix = "[DRY RUN] " if dry_run else ""
    print(f"{prefix}Uninstalled target={label}: skill={skill_status}, managed_agents_removed={removed_agents}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install or uninstall unified-product-engineering skill and 13 native sub-agents across harnesses."
    )
    parser.add_argument(
        "--target",
        required=True,
        help="Harness target: commandcode, claude, grok, codex, opencode, fx, capy, generic, all, or comma-separated list.",
    )
    parser.add_argument("--scope", choices=["project", "user"], default="project")
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--home-dir", type=Path, default=Path.home())
    parser.add_argument(
        "--capy-drive-location",
        type=str,
        default=None,
        help="Capy Drive location folder under ~/.capy/drive for --target capy --scope user "
        "(for example user-malikshi). Auto-detected when exactly one user-* location exists.",
    )
    parser.add_argument(
        "--no-capy-rule",
        action="store_true",
        help="Skip the always-apply .capy/rules/<name>.md router rule on a Capy project install.",
    )
    parser.add_argument("--model-top", type=str, default=None, help="Model ID for top-tier agents")
    parser.add_argument("--model-mid", type=str, default=None, help="Model ID for mid-tier agents")
    parser.add_argument("--model-fast", type=str, default=None, help="Model ID for fast-tier agents")
    parser.add_argument(
        "--grok-surface",
        choices=["terminal", "agents-window", "both"],
        default="terminal",
        help="Grok Build surface: terminal (.grok/), agents-window (.cursor/), or both.",
    )
    parser.add_argument("--uninstall", action="store_true", help="Remove ONLY our skill folder and 13 managed agent files")
    parser.add_argument("--dry-run", action="store_true", help="Preview installation/uninstallation without writing files")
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
    parsed_agents = [parse_agent(sa) for sa in src_agents]
    managed_names = [fm["name"] for fm, _ in parsed_agents]

    def capy_rule_for(label: str) -> Path | None:
        if not label.startswith("capy") or args.scope != "project" or args.no_capy_rule:
            return None
        return project_dir / CAPY_RULE_REL

    if args.uninstall:
        for target in targets:
            try:
                resolved = resolve_install_targets(
                    target,
                    args.scope,
                    project_dir,
                    home_dir,
                    grok_surface=args.grok_surface,
                    capy_drive_location=args.capy_drive_location,
                )
            except ValueError as exc:
                if len(targets) > 1:
                    print(f"WARNING: skipping target={target}: {exc}", file=sys.stderr)
                    continue
                print(f"ERROR: {exc}", file=sys.stderr)
                return 1
            for label, skill_dst, agents_dst in resolved:
                rule_path = capy_rule_for(label)
                extra = [rule_path] if rule_path else []
                prune = [agents_dst, project_dir / ".capy" / "rules", project_dir / ".capy"] if rule_path else [agents_dst]
                uninstall_target(
                    label,
                    target,
                    skill_dst,
                    agents_dst,
                    managed_names,
                    dry_run=args.dry_run,
                    extra_files=extra,
                    prune_dirs=prune,
                )
        return 0

    copied_skills: set[Path] = set()
    snippet_roots: list[str] = []
    snippet_capy: dict[str, str] | None = None

    for target in targets:
        try:
            resolved = resolve_install_targets(
                target,
                args.scope,
                project_dir,
                home_dir,
                grok_surface=args.grok_surface,
                capy_drive_location=args.capy_drive_location,
            )
        except ValueError as exc:
            if len(targets) > 1:
                print(f"WARNING: skipping target={target}: {exc}", file=sys.stderr)
                continue
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        for label, skill_dst, agents_dst in resolved:
            skill_display = format_skill_root_display(skill_dst, args.scope, project_dir, home_dir)
            if skill_display not in snippet_roots:
                snippet_roots.append(skill_display)

            is_capy = label.startswith("capy")
            brief_display = format_skill_root_display(
                agents_dst, args.scope, project_dir, home_dir
            )
            drive_location = skill_dst.parents[1].name if label == "capy-drive" else None
            planned: list[tuple[str, str]] = []
            for fm, body in parsed_agents:
                if is_capy:
                    planned.extend(
                        render_capy_brief(
                            fm,
                            body,
                            tier_models,
                            skill_root_display=skill_display,
                            drive_location=drive_location,
                        )
                    )
                else:
                    planned.extend(
                        render_agent_artifacts(
                            fm, body, target, tier_models, skill_root_display=skill_display
                        )
                    )

            rule_path = capy_rule_for(label)
            rule_text = (
                render_capy_rule(skill_display, brief_display, tier_models) if rule_path else None
            )
            if is_capy:
                snippet_capy = {"skill": skill_display, "briefs": brief_display}

            if args.dry_run:
                print(f"[DRY RUN] target={label} scope={args.scope}")
                print(f"  Skill  -> {skill_dst} (agent skill_root={skill_display})")
                print(f"  Agents -> {agents_dst} ({len(planned)} file(s): {', '.join(p for p, _ in planned)})")
                if rule_path:
                    print(f"  Rule   -> {rule_path} (alwaysApply: true)")
                continue

            skill_note = ""
            skill_dst_res = skill_dst.resolve()
            if skill_dst_res not in copied_skills:
                try:
                    status = safe_copy_skill(PACKAGE_ROOT, skill_dst)
                except RuntimeError as exc:
                    print(f"ERROR: {exc}", file=sys.stderr)
                    return 1
                copied_skills.add(skill_dst_res)
                if status == "skipped-self":
                    skill_note = " (already at destination; refreshed agents only)"

            agents_dst.mkdir(parents=True, exist_ok=True)
            for rel_out, content in planned:
                out_path = agents_dst / rel_out
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(content, encoding="utf-8", newline="\n")

            if rule_path and rule_text:
                rule_path.parent.mkdir(parents=True, exist_ok=True)
                rule_path.write_text(rule_text, encoding="utf-8", newline="\n")

            print(f"Installed target={label} (scope={args.scope}):")
            print(f"  Skill:  {skill_dst}{skill_note}")
            print(f"  Agents: {agents_dst} ({len(planned)} file(s), skill_root={skill_display})")
            if rule_path:
                print(f"  Rule:   {rule_path} (alwaysApply: true)")

    if args.emit_agents_snippet:
        print("\n" + render_agents_snippet(snippet_roots, capy=snippet_capy))
    return 0


if __name__ == "__main__":
    sys.exit(main())
