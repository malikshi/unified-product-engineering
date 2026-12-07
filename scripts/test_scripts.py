#!/usr/bin/env python3
"""Automated regression tests for unified-product-engineering core scripts.

Zero external dependencies (Python stdlib unittest only). Run via:
  python3 scripts/test_scripts.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPTS_DIR.parent


def load_script(name: str):
    path = SCRIPTS_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"upe_test_{name}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


install_mod = load_script("install_single_harness")
prep_mod = load_script("prepare_review_subject")
wt_mod = load_script("worktree_manager")


class TestInstallSingleHarness(unittest.TestCase):
    def test_self_copy_is_safe_and_preserves_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "unified-product-engineering"
            pkg.mkdir()
            (pkg / "SKILL.md").write_text("sentinel\n", encoding="utf-8")
            status = install_mod.safe_copy_skill(pkg, pkg)
            self.assertEqual(status, "skipped-self")
            self.assertEqual((pkg / "SKILL.md").read_text(encoding="utf-8"), "sentinel\n")

    def test_refuses_destination_parent_of_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "workspace"
            src = parent / "nested" / "pkg"
            src.mkdir(parents=True)
            with self.assertRaises(RuntimeError):
                install_mod.safe_copy_skill(src, parent)

    def test_copy_inside_source_does_not_recurse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cloned_repo"
            src.mkdir()
            (src / "SKILL.md").write_text("ok\n", encoding="utf-8")
            dst = src / ".commandcode" / "skills" / "unified-product-engineering"
            status = install_mod.safe_copy_skill(src, dst)
            self.assertEqual(status, "copied")
            self.assertTrue((dst / "SKILL.md").is_file())
            self.assertFalse((dst / ".commandcode").exists())

    def test_copy_excludes_git_env_and_harness_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src_repo"
            dst = Path(tmp) / "installed_skill"
            src.mkdir()
            (src / "SKILL.md").write_text("ok\n", encoding="utf-8")
            (src / ".git").mkdir()
            (src / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            (src / ".claude").mkdir()
            (src / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
            (src / ".env").write_text("SECRET=123\n", encoding="utf-8")
            (src / ".env.local").write_text("SECRET=456\n", encoding="utf-8")
            (src / "reports").mkdir()
            (src / "reports" / "sec.md").write_text("private\n", encoding="utf-8")

            status = install_mod.safe_copy_skill(src, dst)
            self.assertEqual(status, "copied")
            self.assertTrue((dst / "SKILL.md").is_file())
            for excluded in (".git", ".claude", ".env", ".env.local", "reports"):
                self.assertFalse((dst / excluded).exists(), f"Should have excluded {excluded}")

    def test_skill_root_injection_and_placeholder_substitution(self) -> None:
        fm, body = install_mod.parse_agent(PACKAGE_ROOT / "agents" / "work-editor.md")
        tiers = {"top": "m-top", "mid": "m-mid", "fast": "m-fast"}
        skill_root = ".commandcode/skills/unified-product-engineering"
        arts = install_mod.render_agent_artifacts(
            fm, body, "commandcode", tiers, skill_root_display=skill_root
        )
        text = arts[0][1]
        self.assertIn(f"> **Skill root:** `{skill_root}`", text)
        self.assertNotIn("<skill-root>", text)
        self.assertIn(f"{skill_root}/modules/work-humanizer/work-humanizer/check.py", text)

    def test_yaml_and_toml_escaping(self) -> None:
        self.assertEqual(install_mod.yaml_escape('a "b"\nc\t\\d'), 'a \\"b\\"\\nc\\t\\\\d')
        body = 'Line 1 with """triple""" and """"quad"""" and \\slash and \x07bell'
        escaped = install_mod.toml_escape_multiline(body)
        self.assertNotIn('"""', escaped)
        self.assertIn("\\u0007", escaped)
        self.assertIn("\\\\slash", escaped)

    def test_all_7_targets_render_clean_readonly_isolation(self) -> None:
        fm, body = install_mod.parse_agent(PACKAGE_ROOT / "agents" / "independent-reviewer.md")
        tiers = {"top": "m-top", "mid": "m-mid", "fast": "m-fast"}
        for target in install_mod.VALID_TARGETS:
            arts = install_mod.render_agent_artifacts(
                fm, body, target, tiers, skill_root_display=f".{target}/skills/unified-product-engineering"
            )
            self.assertTrue(len(arts) >= 1)
            text = arts[0][1]
            if target == "commandcode":
                self.assertIn("tools: read_file, read_directory, grep, glob", text)
                self.assertIn("reasoningEffort: high", text)
                self.assertIn("**Skill root:** `.commandcode/skills/unified-product-engineering`", text)
            elif target == "claude":
                self.assertIn("mcp__*", text)
                self.assertIn("omitClaudeMd: true", text)
            elif target == "codex":
                self.assertIn('sandbox_mode = "read-only"', text)
            elif target == "opencode":
                self.assertIn("permissions:", text)
                self.assertNotIn("\npermission:", text)
                self.assertNotIn("\ntools:", text)
            elif target == "fx":
                by_rel = dict(arts)
                prof = json.loads(by_rel["independent-reviewer/profile.json"])
                self.assertEqual(prof["mcp_servers"], [])
                self.assertIn("read_file", prof["tools"])
                self.assertIn("**Skill root:** `.fx/skills/unified-product-engineering`", by_rel["independent-reviewer/prompt.md"])
            elif target == "grok":
                self.assertIn("readonly: true", text)

    def test_uninstall_removes_only_managed_files_and_keeps_custom_agents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "repo"
            proj.mkdir()
            inst_script = str(SCRIPTS_DIR / "install_single_harness.py")
            # Install into claude + fx + codex
            r1 = subprocess.run(
                [sys.executable, inst_script, "--target", "claude,fx,codex", "--scope", "project", "--project-dir", str(proj)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            # Add unrelated user-owned custom agents
            custom_claude = proj / ".claude" / "agents" / "my-custom-agent.md"
            custom_claude.write_text("# Keep me\n", encoding="utf-8")
            custom_fx = proj / ".fx" / "agents" / "my-custom-fx"
            custom_fx.mkdir(parents=True)
            (custom_fx / "profile.json").write_text("{}\n", encoding="utf-8")
            custom_codex = proj / ".codex" / "agents" / "my-custom.toml"
            custom_codex.write_text('name = "my-custom"\n', encoding="utf-8")

            # Uninstall
            r2 = subprocess.run(
                [sys.executable, inst_script, "--target", "claude,fx,codex", "--scope", "project", "--project-dir", str(proj), "--uninstall"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            # Managed skills & agents gone
            self.assertFalse((proj / ".claude" / "skills" / "unified-product-engineering").exists())
            self.assertFalse((proj / ".claude" / "agents" / "app-builder.md").exists())
            self.assertFalse((proj / ".fx" / "agents" / "app-builder").exists())
            self.assertFalse((proj / ".codex" / "agents" / "app-builder.toml").exists())
            # Unrelated custom agents preserved!
            self.assertTrue(custom_claude.is_file())
            self.assertTrue((custom_fx / "profile.json").is_file())
            self.assertTrue(custom_codex.is_file())


class TestPrepareReviewSubject(unittest.TestCase):
    def test_parse_porcelain_handles_untracked_modified_and_renames(self) -> None:
        status = (
            "?? src/new file.ts\n"
            " M src/app.ts\n"
            "R  src/old name.ts -> src/new name.ts\n"
            "C  a.py -> b.py\n"
        )
        untracked, dirty = prep_mod.parse_porcelain_status(status)
        self.assertEqual(untracked, ["src/new file.ts"])
        self.assertEqual(dirty, ["src/app.ts", "src/old name.ts", "src/new name.ts", "a.py", "b.py"])

    def test_fenced_block_avoids_triple_backtick_breakout(self) -> None:
        sample = "hello\n```ts\nconst x = 1;\n```\nworld"
        block = prep_mod.fenced_block(sample, "text")
        self.assertTrue(block.startswith("````text\n"))
        self.assertTrue(block.endswith("\n````\n"))

    def test_extract_cited_files_windows_extensionless_and_no_url_spoof(self) -> None:
        url_only = "Read https://example.com/docs/index.html and http://foo.bar/app.ts carefully."
        self.assertEqual(prep_mod.extract_cited_files(url_only), set())

        report = (
            "Checked src\\app\\(dashboard)\\page.tsx:18, prisma/schema.prisma:42, "
            "Dockerfile:10, Makefile, and components/Card.svelte:5. "
            "Ignored subject.md and round-top.md."
        )
        cited = prep_mod.extract_cited_files(report)
        self.assertIn("src/app/(dashboard)/page.tsx", cited)
        self.assertIn("prisma/schema.prisma", cited)
        self.assertIn("Dockerfile", cited)
        self.assertIn("Makefile", cited)
        self.assertIn("components/Card.svelte", cited)
        self.assertNotIn("subject.md", cited)
        self.assertNotIn("round-top.md", cited)

    def test_build_subject_subdir_cwd_and_flag_injection_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_top = Path(tmp) / "repo"
            subdir = repo_top / "apps" / "web"
            subdir.mkdir(parents=True)
            untracked_file = repo_top / "notes with space.md"
            untracked_file.write_text("```md\nhello\n```\n", encoding="utf-8")

            with self.assertRaises(RuntimeError):
                prep_mod.build_subject(subdir, "--evil-flag")

            class FakeProc:
                def __init__(self, stdout: str):
                    self.stdout = stdout
                    self.stderr = ""
                    self.returncode = 0

            def fake_git(cwd, args, check=True):
                if args[:2] == ["rev-parse", "--show-toplevel"]:
                    return FakeProc(str(repo_top) + "\n")
                if args == ["rev-parse", "HEAD"]:
                    return FakeProc("abc123def456\n")
                if args[:2] == ["rev-parse", "--abbrev-ref"]:
                    return FakeProc("main\n")
                if args[0] == "status":
                    return FakeProc("?? notes with space.md\n")
                if args[0] == "log" and "--oneline" in args:
                    return FakeProc("abc123d init\n")
                if args[0] == "ls-files":
                    return FakeProc("apps/web/index.ts\nDockerfile\n")
                return FakeProc("")

            with mock.patch.object(prep_mod, "run_git", side_effect=fake_git):
                subject_md, meta = prep_mod.build_subject(subdir, "HEAD")

            self.assertIn("apps/web/index.ts", subject_md)
            self.assertIn("notes with space.md", subject_md)
            self.assertIn("````text\n```md\nhello\n```\n````", subject_md)
            self.assertEqual(meta["untracked_count"], 1)

    def test_light_panel_two_tiers_verify_panel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp)
            (pdir / "round-top.md").write_text(
                "Reviewed `src/auth.ts:12` and `Dockerfile:4`.\n" + ("Detailed adversarial check. " * 35),
                encoding="utf-8",
            )
            (pdir / "round-fast.md").write_text(
                "Scanned `src\\auth.ts:12` and `src/ui/Button.tsx:8`.\n" + ("Surface hygiene check. " * 25),
                encoding="utf-8",
            )
            rc = prep_mod.verify_panel(pdir, tiers=["top", "fast"])
            self.assertEqual(rc, 0)
            synth = (pdir / "panel-synthesis.md").read_text(encoding="utf-8")
            self.assertIn("2-Tier Independent Review Panel", synth)
            self.assertIn("| `src/auth.ts` | `top`, `fast` | 2/2 |", synth)
            self.assertIn("| `src/ui/Button.tsx` | `fast` |", synth)


class TestWorktreeManager(unittest.TestCase):
    def test_refuses_removing_main_checkout_or_unregistered_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            main_repo = Path(tmp) / "repo"
            linked_wt = Path(tmp) / "repo-feat"
            other_dir = Path(tmp) / "stray"
            for d in (main_repo, linked_wt, other_dir):
                d.mkdir()

            class FakeProc:
                def __init__(self, stdout: str):
                    self.stdout = stdout
                    self.stderr = ""
                    self.returncode = 0

            porcelain = f"worktree {main_repo}\nHEAD 111\n\nworktree {linked_wt}\nHEAD 222\n"

            with mock.patch.object(wt_mod, "run_git", return_value=FakeProc(porcelain)):
                args_main = type("A", (), {"repo": main_repo, "path": main_repo, "unlink_node_modules": True, "force": False})()
                self.assertEqual(wt_mod.cmd_remove(args_main), 2)

                args_other = type("A", (), {"repo": main_repo, "path": other_dir, "unlink_node_modules": True, "force": False})()
                self.assertEqual(wt_mod.cmd_remove(args_other), 2)

    def test_linked_node_modules_refused_then_safely_unlinked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            main_repo = Path(tmp) / "repo"
            main_nm = main_repo / "node_modules"
            linked_wt = Path(tmp) / "repo-feat"
            main_nm.mkdir(parents=True)
            (main_nm / "keep.txt").write_text("safe", encoding="utf-8")
            linked_wt.mkdir()
            os.symlink(main_nm, linked_wt / "node_modules")

            class FakeProc:
                def __init__(self, stdout: str):
                    self.stdout = stdout
                    self.stderr = ""
                    self.returncode = 0

            porcelain = f"worktree {main_repo}\nHEAD 111\n\nworktree {linked_wt}\nHEAD 222\n"
            with mock.patch.object(wt_mod, "run_git", return_value=FakeProc(porcelain)):
                args_no = type("A", (), {"repo": main_repo, "path": linked_wt, "unlink_node_modules": False, "force": False})()
                self.assertEqual(wt_mod.cmd_remove(args_no), 2)
                self.assertTrue((main_nm / "keep.txt").is_file())

                args_yes = type("A", (), {"repo": main_repo, "path": linked_wt, "unlink_node_modules": True, "force": False})()
                self.assertEqual(wt_mod.cmd_remove(args_yes), 0)
                self.assertFalse((linked_wt / "node_modules").exists())
                self.assertTrue((main_nm / "keep.txt").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
