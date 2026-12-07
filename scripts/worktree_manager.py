#!/usr/bin/env python3
"""worktree_manager.py — Safe git worktree lifecycle & overlap guard for parallel sub-agents.

Enforces three single-harness multi-agent safety rules in code instead of prose:
  1. Never two writers in one tree (`create` gives each concurrent `app-builder` or
     overlapping `independent-reviewer` its own worktree).
  2. Parallelize on evidence, not impatience (`overlap` measures exact file collisions
     between branches/refs before merging or fanning out).
  3. Never delete through a symlinked/junctioned `node_modules` or touch the main
     checkout (`remove` verifies the target is a registered linked worktree and refuses
     to remove while linked/junctioned `node_modules` exist unless safely unlinked).

Usage:
  python3 scripts/worktree_manager.py list --repo .
  python3 scripts/worktree_manager.py create --repo . --name stage-auth --base HEAD
  python3 scripts/worktree_manager.py create --repo . --name review-p1 --base <sha> --detached
  python3 scripts/worktree_manager.py overlap --repo . --base main --ref-a feat/a --ref-b feat/b
  python3 scripts/worktree_manager.py remove --repo . --path ../repo-stage-auth [--unlink-node-modules]
"""
from __future__ import annotations

import argparse
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

FILE_ATTRIBUTE_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)


def run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        proc = subprocess.run(
            ["git", "-c", "core.quotePath=false", *args],
            cwd=str(repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise RuntimeError("`git` executable not found on PATH.") from exc
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()}")
    return proc


def is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    # Python 3.12+ has os.path.isjunction on Windows
    isj = getattr(os.path, "isjunction", None)
    if callable(isj):
        try:
            if isj(str(path)):
                return True
        except OSError:
            pass
    # Fallback for Windows Python 3.8–3.11: NTFS junctions set FILE_ATTRIBUTE_REPARSE_POINT
    if os.name == "nt":
        try:
            attrs = getattr(os.lstat(path), "st_file_attributes", 0)
            return bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT)
        except OSError:
            return False
    return False


def find_linked_node_modules(worktree_path: Path) -> list[Path]:
    found: list[Path] = []
    if not worktree_path.exists():
        return found
    for root, dirs, _ in os.walk(worktree_path, followlinks=False):
        for d in list(dirs):
            if d == "node_modules":
                cand = Path(root) / d
                if is_link_or_junction(cand):
                    found.append(cand)
                dirs.remove(d)  # never descend into node_modules
    return found


def safe_unlink_dir_link(link_path: Path) -> None:
    if os.name == "nt":
        # On Windows, os.rmdir removes both NTFS junctions and directory symlinks without touching targets
        try:
            os.rmdir(link_path)
            return
        except OSError:
            link_path.unlink()
            return
    link_path.unlink()


def parse_registered_worktrees(porcelain_output: str) -> list[Path]:
    """Return ordered list of registered worktree paths (index 0 is always the main worktree)."""
    paths: list[Path] = []
    for line in porcelain_output.splitlines():
        if line.startswith("worktree "):
            paths.append(Path(line[len("worktree "):].strip()).resolve())
    return paths


def cmd_list(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    out = run_git(repo, ["worktree", "list", "--porcelain"]).stdout
    print(out.strip() or "(no worktrees)")
    return 0


def cmd_create(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    top = Path(run_git(repo, ["rev-parse", "--show-toplevel"]).stdout.strip()).resolve()
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "-", args.name.strip()).strip("-")
    if not safe_name:
        print("ERROR: Invalid --name.", file=sys.stderr)
        return 1

    wt_path = args.path.resolve() if args.path else (top.parent / f"{top.name}-{safe_name}")
    if wt_path.exists():
        print(f"ERROR: Target worktree path already exists: {wt_path}", file=sys.stderr)
        return 1

    if args.detached:
        run_git(repo, ["worktree", "add", "--detach", str(wt_path), args.base])
        print(f"CREATED_WORKTREE={wt_path} mode=detached base={args.base}")
        return 0

    branch = args.branch or f"wt/{safe_name}"
    branch_exists = run_git(repo, ["show-ref", "--verify", "--quiet", f"refs/heads/{branch}"], check=False).returncode == 0
    if branch_exists:
        if not args.reuse_branch:
            print(
                f"ERROR: Branch {branch!r} already exists. Pass --reuse-branch to check it out, "
                "or choose a new --name/--branch.",
                file=sys.stderr,
            )
            return 1
        run_git(repo, ["worktree", "add", str(wt_path), branch])
        print(f"CREATED_WORKTREE={wt_path} branch={branch} reused=true")
    else:
        run_git(repo, ["worktree", "add", "-b", branch, str(wt_path), args.base])
        print(f"CREATED_WORKTREE={wt_path} branch={branch} base={args.base}")
    return 0


def cmd_overlap(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    files_a = {
        l.strip()
        for l in run_git(repo, ["diff", "--name-only", f"{args.base}...{args.ref_a}"]).stdout.splitlines()
        if l.strip()
    }
    files_b = {
        l.strip()
        for l in run_git(repo, ["diff", "--name-only", f"{args.base}...{args.ref_b}"]).stdout.splitlines()
        if l.strip()
    }
    shared = sorted(files_a & files_b)
    print(f"REF_A={args.ref_a} ({len(files_a)} files)")
    print(f"REF_B={args.ref_b} ({len(files_b)} files)")
    print(f"OVERLAP={len(shared)}")
    for f in shared:
        print(f"  - {f}")
    return 2 if shared else 0


def cmd_remove(args: argparse.Namespace) -> int:
    repo = args.repo.resolve()
    wt_path = args.path.resolve()
    if not wt_path.exists():
        print(f"ERROR: Worktree path does not exist: {wt_path}", file=sys.stderr)
        return 1

    # Verify target is a registered LINKED worktree — never touch the main checkout!
    porcelain = run_git(repo, ["worktree", "list", "--porcelain"]).stdout
    registered = parse_registered_worktrees(porcelain)
    if registered:
        main_wt = registered[0]
        linked_wts = set(registered[1:])
        if wt_path == main_wt:
            print(f"REFUSED (exit 2): {wt_path} is the main repository checkout, not a linked worktree.", file=sys.stderr)
            return 2
        if wt_path not in linked_wts:
            print(
                f"REFUSED (exit 2): {wt_path} is not a registered linked worktree of {main_wt}. "
                "Run `worktree_manager.py list` to inspect active worktrees.",
                file=sys.stderr,
            )
            return 2

    linked_nm = find_linked_node_modules(wt_path)
    if linked_nm:
        if not args.unlink_node_modules:
            print(
                "REFUSED (exit 2): Linked/junctioned node_modules detected inside worktree. "
                "Removing the worktree directly could destroy the main checkout's node_modules:",
                file=sys.stderr,
            )
            for p in linked_nm:
                print(f"  - {p}", file=sys.stderr)
            print("Re-run with --unlink-node-modules to safely unlink first.", file=sys.stderr)
            return 2
        for p in linked_nm:
            safe_unlink_dir_link(p)
            print(f"Unlinked node_modules safely: {p}")

    cmd = ["worktree", "remove"]
    if args.force:
        cmd.append("--force")
    cmd.append(str(wt_path))
    run_git(repo, cmd)
    print(f"REMOVED_WORKTREE={wt_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe git worktree manager for parallel sub-agents.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List active git worktrees.")
    p_list.add_argument("--repo", type=Path, default=Path.cwd())
    p_list.set_defaults(func=cmd_list)

    p_create = sub.add_parser("create", help="Create an isolated worktree for a sub-agent.")
    p_create.add_argument("--repo", type=Path, default=Path.cwd())
    p_create.add_argument("--name", type=str, required=True, help="Short label (e.g. stage-auth, review-p1)")
    p_create.add_argument("--base", type=str, default="HEAD")
    p_create.add_argument("--branch", type=str, default=None)
    p_create.add_argument("--path", type=Path, default=None)
    p_create.add_argument("--detached", action="store_true", help="Use detached HEAD (ideal for read-only reviews)")
    p_create.add_argument("--reuse-branch", action="store_true", help="Check out existing branch instead of failing")
    p_create.set_defaults(func=cmd_create)

    p_ov = sub.add_parser("overlap", help="Check file overlap between two refs (exit 2 if overlap exists).")
    p_ov.add_argument("--repo", type=Path, default=Path.cwd())
    p_ov.add_argument("--base", type=str, required=True)
    p_ov.add_argument("--ref-a", type=str, required=True)
    p_ov.add_argument("--ref-b", type=str, required=True)
    p_ov.set_defaults(func=cmd_overlap)

    p_rm = sub.add_parser("remove", help="Safely remove a linked worktree with linked node_modules protection.")
    p_rm.add_argument("--repo", type=Path, default=Path.cwd())
    p_rm.add_argument("--path", type=Path, required=True)
    p_rm.add_argument("--unlink-node-modules", action="store_true")
    p_rm.add_argument("--force", action="store_true")
    p_rm.set_defaults(func=cmd_remove)

    args = parser.parse_args()
    try:
        return args.func(args)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
