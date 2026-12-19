#!/usr/bin/env python3
"""Validate unified-product-engineering across all 7 target harnesses + generic."""
from __future__ import annotations

import importlib.util
import json
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN_FILES = {"agy.py", "claude_agent.py", "codex.py", "test_agy.py", "review.py", "karpathy_loop.py"}
MAX_SKILL_MD_BYTES = 12_000
LEGACY_PLUGIN_RX = re.compile(
    r"(?:(?<!\w)/|\$)(?:product|ai-shipping|agent-teams|agent-harness|app-stack|work-humanizer):[a-z0-9-]+"
)
FX_ALLOWED_TOOLS = {
    "*",
    "!subagent",
    "!shell",
    "read_file",
    "grep_files",
    "glob_files",
    "write_file",
    "edit_file",
    "shell",
    "web_search",
    "web_fetch",
    "subagent",
    "toolbox",
    "skill",
    "mcp_select_tool",
    "capability_search",
    "read_tool_result",
    "ask_user_question",
    "install_skill",
}


def validate_toml_minimal(text: str, label: str, errors: list[str]) -> None:
    try:
        import tomllib  # type: ignore[import-not-found]
        data = tomllib.loads(text)
        for req in ("name", "description", "developer_instructions", "sandbox_mode"):
            if not data.get(req):
                errors.append(f"{label}: missing required Codex TOML key {req!r}")
        if data.get("sandbox_mode") not in ("read-only", "workspace-write"):
            errors.append(f"{label}: invalid sandbox_mode {data.get('sandbox_mode')!r}")
        return
    except ModuleNotFoundError:
        pass

    for req in ("name =", "description =", "sandbox_mode =", 'developer_instructions = """'):
        if req not in text:
            errors.append(f"{label}: missing required Codex TOML assignment {req!r}")
    if text.count('"""') != 2:
        errors.append(f"{label}: unbalanced triple quotes in developer_instructions")
    if re.search(r"^\[[^\]]+\]", text, re.MULTILINE):
        errors.append(f"{label}: unexpected [table] header in flat Codex agent TOML")


def main() -> int:
    errors: list[str] = []

    all_skill_mds = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("SKILL.md")]
    if all_skill_mds != ["SKILL.md"]:
        errors.append(f"Expected only root SKILL.md, found: {all_skill_mds}")

    skill_md = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    skill_bytes = len(skill_md.encode("utf-8"))
    if skill_bytes > MAX_SKILL_MD_BYTES:
        errors.append(f"Root SKILL.md exceeds {MAX_SKILL_MD_BYTES} bytes: {skill_bytes}")
    fm_match = re.match(r"^---\n(.*?)\n---\n", skill_md, re.DOTALL)
    if not fm_match:
        errors.append("Root SKILL.md missing YAML frontmatter")
    else:
        fm_raw = fm_match.group(1)
        name_m = re.search(r"^name:\s*(.+)$", fm_raw, re.MULTILINE)
        desc_m = re.search(r'^description:\s*"(.+)"$', fm_raw, re.MULTILINE)
        if not name_m or name_m.group(1).strip() != "unified-product-engineering":
            errors.append(f"Unexpected frontmatter name: {name_m.group(1) if name_m else None}")
        if not desc_m:
            errors.append("Missing description in root SKILL.md frontmatter")
        elif len(desc_m.group(1)) > 1024:
            errors.append(f"Description exceeds 1024 chars: {len(desc_m.group(1))}")

    agent_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "agents").glob("*.md"))
    if len(agent_files) != 13:
        errors.append(f"Expected 13 agents in agents/, found {len(agent_files)}")
    for af in agent_files:
        txt = (ROOT / af).read_text(encoding="utf-8")
        if not re.match(r"^---\n.*?\n---\n", txt, re.DOTALL):
            errors.append(f"Agent missing YAML frontmatter: {af}")
        if f"`{af}`" not in skill_md:
            errors.append(f"Agent not listed in SKILL.md roster: {af}")

    workflow_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "workflows").glob("*.md"))
    expected_workflows = [
        "workflows/capy.md",
        "workflows/execution-pipelines.md",
        "workflows/handoff-contract.md",
        "workflows/harness-compatibility.md",
        "workflows/multi-tier-panels.md",
    ]
    if workflow_files != expected_workflows:
        errors.append(f"Expected workflows {expected_workflows}, found {workflow_files}")

    module_mds = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "modules").rglob("MODULE.md"))
    if len(module_mds) != 39:
        errors.append(f"Expected 39 modules, found {len(module_mds)}")
    routed_paths = sorted(set(re.findall(r"`(modules/[^`<>]+/MODULE\.md)`", skill_md)))
    missing_from_router = sorted(set(module_mds) - set(routed_paths))
    missing_on_disk = sorted(set(routed_paths) - set(module_mds))
    if missing_from_router:
        errors.append(f"Modules missing from SKILL.md router: {missing_from_router}")
    if missing_on_disk:
        errors.append(f"Router paths missing on disk: {missing_on_disk}")


    # 5b. Verify blended product-craft module, CC BY 4.0 license, and all 65 vocabulary terms
    for doc in (
        "README.md",
        "HOW-TO-USE.md",
        "WALKTHROUGH.md",
        "LICENSE",
        "LICENSES/CC-BY-4.0.txt",
        "THIRD_PARTY_NOTICES.md",
        "modules/product/product-craft/LICENSE",
        ".gitignore",
        "scripts/test_scripts.py",
        "workflows/capy.md",
        "capy-plugin/plugin.json",
        "capy-plugin/hooks.js",
        "capy-plugin/hooks.test.mjs",
        "capy-plugin/README.md",
    ):
        if not (ROOT / doc).is_file():
            errors.append(f"Missing required repo/license file: {doc}")

    # Prevent duplicate root LICENSE* files that confuse GitHub licensee detection
    for stale_lic in ("LICENSE.md", "LICENSE-CC-BY-4.0.md"):
        if (ROOT / stale_lic).exists():
            errors.append(f"Stale root license file found (use LICENSE + LICENSES/CC-BY-4.0.txt): {stale_lic}")

    # Verify MIT copyright retention + maintainer copyright in root LICENSE
    if (ROOT / "LICENSE").is_file():
        lic_txt = (ROOT / "LICENSE").read_text(encoding="utf-8")
        for req_str in ("MIT License", "Pawel Huryn", "Ibnu Malik Al Kusaeri"):
            if req_str not in lic_txt:
                errors.append(f"Root LICENSE missing expected notice: {req_str!r}")

    # Verify CC BY 4.0 required disclosures in THIRD_PARTY_NOTICES.md
    if (ROOT / "THIRD_PARTY_NOTICES.md").is_file():
        tp_txt = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        for req_str in (
            "dac1580f8adaa3c4f63f2a2bd4d6b032d892bb24",
            "7d3944ae8c2fc717a07ec90779525fc0fddb47ef",
            "https://creativecommons.org/licenses/by/4.0/",
            "sorrycc",
            "Pawel Huryn",
            "Modifications Made",
            "No Endorsement",
        ):
            if req_str not in tp_txt:
                errors.append(f"THIRD_PARTY_NOTICES.md missing required disclosure: {req_str!r}")
    vocab_path = ROOT / "modules/product/product-craft/references/vocabulary.md"
    if not vocab_path.is_file():
        errors.append("Missing modules/product/product-craft/references/vocabulary.md")
    else:
        vtxt = vocab_path.read_text(encoding="utf-8").lower()
        required_terms = [
            "perceived latency", "response time limits", "doherty threshold", "optimistic ui",
            "skeleton screen", "stale-while-revalidate", "prefetch on intent", "animate the result",
            "frequency-gated motion", "ease-out vs ease-in", "interruptible animation", "transform-origin",
            "rubber-banding", "reduced motion", "hitstop / juice",
            "progressive disclosure", "information scent", "affordance / signifier", "recognition over recall",
            "hick's law", "fitts's law", "jakob's law", "mental model", "empty state", "command palette",
            "undo over confirm", "poka-yoke", "error prevention / recovery", "complete state coverage",
            "graceful degradation", "idempotency", "autosave", "local-first",
            "layout shift (cls)", "stable identity", "visual hierarchy", "design tokens",
            "optical alignment", "concentric radius", "tabular numerals", "information density",
            "microcopy", "verb-first labels", "one verb per action", "let the layout explain", "front-loading",
            "job to be done", "time to value", "pit of success", "sensible defaults", "escape hatch",
            "low floor, high ceiling", "paper cuts", "friction log", "kano model", "peak-end rule", "dogfooding",
            "race condition", "debounce / throttle", "tail latency (p99)", "cold start",
            "backpressure", "eventual consistency", "backoff with jitter", "feature flag",
        ]
        missing_terms = [t for t in required_terms if t not in vtxt]
        if missing_terms:
            errors.append(f"vocabulary.md missing {len(missing_terms)} term(s): {missing_terms[:10]}")

    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if p.name in FORBIDDEN_FILES or "karpathy" in p.name.lower():
            errors.append(f"Forbidden leftover file: {p.relative_to(ROOT)}")
        if p.suffix == ".md" and p.name != "receipts.md":
            txt = p.read_text(encoding="utf-8", errors="replace")
            if LEGACY_PLUGIN_RX.search(txt):
                errors.append(f"Legacy plugin:skill syntax found in {p.relative_to(ROOT)}")


    # 6b. Catch swallowed shell backslash-newlines (`   --`) and double-backtick glitches in top-level/workflow docs
    for doc in ("SKILL.md", "README.md", "HOW-TO-USE.md", "WALKTHROUGH.md", *expected_workflows):
        dtxt = (ROOT / doc).read_text(encoding="utf-8")
        if "   --" in dtxt:
            errors.append(f"{doc}: found swallowed backslash-newline (`   --`); fix multiline shell command")
        if "``*" in dtxt:
            errors.append(f"{doc}: found glued double-backtick (` ``* `); insert space before `*`")

    op_txt = (ROOT / "modules/ai-shipping/independent-review/references/overlapping-phases.md").read_text(encoding="utf-8")
    if "scripts/review.py" in op_txt:
        errors.append("Stale scripts/review.py reference remains in overlapping-phases.md")

    inst_path = ROOT / "scripts" / "install_single_harness.py"
    spec = importlib.util.spec_from_file_location("install_single_harness", inst_path)
    assert spec and spec.loader
    inst_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst_mod)

    tier_models = {"top": "model-top", "mid": "model-mid", "fast": "model-fast"}
    for target in inst_mod.VALID_TARGETS:
        for af in agent_files:
            fm, body = inst_mod.parse_agent(ROOT / af)
            name = fm["name"]
            sample_root = f".{target}/skills/unified-product-engineering"
            if target == "capy":
                artifacts = inst_mod.render_capy_brief(
                    fm, body, tier_models, skill_root_display=sample_root
                )
            else:
                artifacts = inst_mod.render_agent_artifacts(
                    fm, body, target, tier_models, skill_root_display=sample_root
                )
            body_blob = "\n".join(c for _, c in artifacts)
            if f"**Skill root:** `{sample_root}`" not in body_blob:
                errors.append(f"{target}/{name}: missing injected Skill root header")
            if "<skill-root>" in body_blob:
                errors.append(f"{target}/{name}: unreplaced <skill-root> placeholder remained")
            if target == "codex":
                if len(artifacts) != 1 or not artifacts[0][0].endswith(".toml"):
                    errors.append(f"codex/{name}: expected single .toml artifact")
                else:
                    validate_toml_minimal(artifacts[0][1], f"codex/{artifacts[0][0]}", errors)
                    if name in inst_mod.READONLY_AGENTS and 'sandbox_mode = "read-only"' not in artifacts[0][1]:
                        errors.append(f"codex/{name}: read-only agent missing sandbox_mode = read-only")
            elif target == "fx":
                by_rel = dict(artifacts)
                prof_key, prompt_key = f"{name}/profile.json", f"{name}/prompt.md"
                if prof_key not in by_rel or prompt_key not in by_rel:
                    errors.append(f"fx/{name}: missing profile.json or prompt.md")
                else:
                    if len(by_rel[prof_key].encode("utf-8")) > 65536:
                        errors.append(f"fx/{prof_key}: exceeds 64 KiB limit")
                    if len(by_rel[prompt_key].encode("utf-8")) > 262144:
                        errors.append(f"fx/{prompt_key}: exceeds 256 KiB limit")
                    prof = json.loads(by_rel[prof_key])
                    if not prof.get("description"):
                        errors.append(f"fx/{prof_key}: missing required description")
                    for tool in prof.get("tools", []):
                        if tool not in FX_ALLOWED_TOOLS:
                            errors.append(f"fx/{prof_key}: unknown fx tool {tool!r}")
                    if name in inst_mod.READONLY_AGENTS and prof.get("mcp_servers") != []:
                        errors.append(f"fx/{prof_key}: read-only agent must set mcp_servers=[]")
            elif target == "capy":
                content = artifacts[0][1]
                if len(artifacts) != 1 or not artifacts[0][0].endswith(".md"):
                    errors.append(f"capy/{name}: expected a single .md brief")
                if "subagent.create" not in content:
                    errors.append(f"capy/{name}: brief never names subagent.create")
                if name in inst_mod.CAPY_SHARED_AGENTS:
                    if "`shared`" not in content:
                        errors.append(f"capy/{name}: read-only work must run on a shared machine")
                    if "read-only" not in content:
                        errors.append(f"capy/{name}: read-only brief missing its read-only boundary")
                    if name == "research-scout" and "read + web only" not in content:
                        errors.append("capy/research-scout: missing its read + web only boundary")
                elif name == "product-coordinator":
                    if "never spawn" not in content:
                        errors.append(f"capy/{name}: primary brief must never be spawned")
                elif "`fresh`" not in content:
                    errors.append(f"capy/{name}: writer must run on a fresh machine")
            elif target == "commandcode":
                content = artifacts[0][1]
                if "reasoningEffort:" not in content:
                    errors.append(f"commandcode/{name}: missing reasoningEffort")
                if re.search(r"^(?:tools|disallowedTools):.*\b(?:Read|Grep|Glob|Edit|Write|Bash)\b", content, re.MULTILINE):
                    errors.append(f"commandcode/{name}: found PascalCase tool name; Command Code requires snake_case IDs")
                if name in inst_mod.READONLY_AGENTS and "read_file" not in content:
                    errors.append(f"commandcode/{name}: read-only reviewer missing read_file allowlist")
            elif target == "grok":
                content = artifacts[0][1]
                if name in inst_mod.READONLY_AGENTS and "readonly: true" not in content:
                    errors.append(f"grok/{name}: read-only reviewer missing readonly: true")
            elif target == "opencode":
                content = artifacts[0][1]
                fm_block = content.split("---\n", 2)[1]
                if "mode:" not in fm_block:
                    errors.append(f"opencode/{name}: missing mode")
                if re.search(r"^(?:name|tools|permission):", fm_block, re.MULTILINE):
                    errors.append(f"opencode/{name}: forbidden legacy key (name/tools/permission) in OpenCode 2.0 frontmatter")
                if name in inst_mod.READONLY_AGENTS:
                    if "permissions:" not in fm_block or 'action: "*"' not in fm_block or 'effect: "deny"' not in fm_block:
                        errors.append(f"opencode/{name}: read-only reviewer missing OpenCode 2.0 deny-all permissions array")
            elif target == "claude":
                content = artifacts[0][1]
                if "effort:" not in content:
                    errors.append(f"claude/{name}: missing effort")
                if name in inst_mod.READONLY_AGENTS and "mcp__*" not in content:
                    errors.append(f"claude/{name}: read-only reviewer missing mcp__* in disallowedTools")
                if name in inst_mod.INDEPENDENT_REVIEWER_AGENTS and "omitClaudeMd: true" not in content:
                    errors.append(f"claude/{name}: independent reviewer missing omitClaudeMd: true")

    capy_rule = inst_mod.render_capy_rule(
        ".agents/skills/unified-product-engineering",
        ".capy/subagents",
        tier_models,
    )
    for required in ("alwaysApply: true", "description:", "Subagent briefs:", "subagent.create", "pr_create"):
        if required not in capy_rule:
            errors.append(f"capy rule missing {required!r}")
    if "---" not in capy_rule.split("\n")[0]:
        errors.append("capy rule missing YAML frontmatter")

    plugin_path = ROOT / "capy-plugin" / "plugin.json"
    hooks_path = ROOT / "capy-plugin" / "hooks.js"
    if plugin_path.is_file():
        plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
        if not plugin.get("name"):
            errors.append("capy-plugin/plugin.json missing name")
        if not plugin.get("description"):
            errors.append("capy-plugin/plugin.json missing description")
        if not plugin.get("$schema", "").startswith("https://agent-plugins.org/schemas/"):
            errors.append("capy-plugin/plugin.json missing the Agent Plugins $schema")
        hooks_rel = plugin.get("extensions", {}).get("ai.capy", {}).get("hooks")
        if hooks_rel != "./hooks.js":
            errors.append(f"capy-plugin/plugin.json must point extensions[ai.capy].hooks at ./hooks.js, found {hooks_rel!r}")
    if hooks_path.is_file():
        hooks_txt = hooks_path.read_text(encoding="utf-8")
        for required in (
            'import { definePlugin } from "@capy/plugin-sdk";',
            "export default definePlugin({",
            "beforeTool",
            'match: ["bash"]',
            'onFailure: "block"',
            "upe-block-force-push",
            "upe-block-protected-branch-push",
            "upe-block-wrong-identity",
        ):
            if required not in hooks_txt:
                errors.append(f"capy-plugin/hooks.js missing {required!r}")
        if hooks_txt.count("onFailure: \"block\"") < 3:
            errors.append("capy-plugin/hooks.js: every guard must fail closed")

    for doc, needles in {
        "README.md": ("Capy", "capy-plugin/", "--capy-drive-location"),
        "HOW-TO-USE.md": ("Capy", ".capy/subagents", "--capy-drive-location"),
        "SKILL.md": ("Capy", "workflows/capy.md"),
        "workflows/harness-compatibility.md": ("**Capy**", "subagent.create"),
        "workflows/capy.md": ("subagent.create", "`shared`", "`fresh`", "capy-plugin"),
        "AGENTS.md": ("capy-plugin/", "workflows/capy.md"),
        "THIRD_PARTY_NOTICES.md": ("Capy",),
    }.items():
        if not (ROOT / doc).is_file():
            continue
        text = (ROOT / doc).read_text(encoding="utf-8")
        for needle in needles:
            if needle not in text:
                errors.append(f"{doc} missing Capy requirement {needle!r}")

    py_files = sorted(ROOT.rglob("*.py"))
    for pyf in py_files:
        try:
            py_compile.compile(str(pyf), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"Python syntax error in {pyf.relative_to(ROOT)}: {exc}")

    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(
        f"OK: 1 lean SKILL.md ({skill_bytes} bytes), "
        f"{len(agent_files)} canonical agents, "
        f"{len(workflow_files)} workflow guides, "
        f"{len(module_mds)} modules routed & verified, "
        f"8 harness adapters (commandcode/claude/grok/codex/opencode/fx/capy/generic) schema-verified, "
        f"0 legacy/Karpathy/external-CLI leftovers, "
        f"{len(py_files)} Python scripts compiled cleanly."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
