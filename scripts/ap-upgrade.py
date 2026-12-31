#!/usr/bin/env python3
"""Awesome Plan (local-only vNext) — Repo-Bundled Skill & Managed-Block Upgrader.

Zero third-party dependencies (Python 3 standard library only).
Lives in the AwesomePlan source repository and upgrades target repos that already
use repo-bundled `.agents/skills/awesome-plan/`.

Defaults to read-only `--dry-run`. Never runs `git commit` or `git push`.
"""

from __future__ import annotations

import argparse
import difflib
import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Sequence, Set, Tuple


MARKER_START = "<!-- awesome-plan:start -->"
MARKER_END = "<!-- awesome-plan:end -->"
SHIPPED_SOURCE_PATHS = (
    "VERSION",
    "UPGRADING.md",
    "skills/awesome-plan",
    "templates",
)
IGNORED_TARGET_NAMES = {".DS_Store"}
IGNORED_TARGET_DIRS = {"__pycache__"}
IGNORED_TARGET_SUFFIXES = (".pyc", ".pyo")
HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def run_git(
    repo: pathlib.Path,
    args: Sequence[str],
    *,
    text: bool = True,
    check: bool = False,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=text,
        check=check,
        timeout=30,
    )


def is_git_worktree(repo: pathlib.Path) -> bool:
    res = run_git(repo, ["rev-parse", "--is-inside-work-tree"])
    return res.returncode == 0 and res.stdout.strip() == "true"


def is_executable(path: pathlib.Path) -> bool:
    return bool(path.lstat().st_mode & stat.S_IXUSR)


def check_no_symlink_components(root: pathlib.Path, rel_parts: Sequence[str]) -> Optional[pathlib.Path]:
    cur = root
    for part in rel_parts:
        cur = cur / part
        if cur.is_symlink():
            return cur
    return None


def scan_symlinks_under(directory: pathlib.Path) -> List[pathlib.Path]:
    found: List[pathlib.Path] = []
    if not directory.exists():
        return found
    if directory.is_symlink():
        return [directory]
    for root, dirs, files in os.walk(directory, followlinks=False):
        rpath = pathlib.Path(root)
        kept_dirs: List[str] = []
        for d in dirs:
            dp = rpath / d
            if dp.is_symlink():
                found.append(dp)
            elif d not in IGNORED_TARGET_DIRS:
                kept_dirs.append(d)
        dirs[:] = kept_dirs
        for f in files:
            fp = rpath / f
            if fp.is_symlink():
                found.append(fp)
    return found


def read_source_info(source_root: pathlib.Path) -> Tuple[str, str, List[str], List[str]]:
    """Return (version, full_sha, shipped_skill_relpaths, dirty_shipped_lines)."""
    if not is_git_worktree(source_root):
        raise SystemExit(f"ERROR: AwesomePlan source is not a Git worktree: {source_root}")

    version_file = source_root / "VERSION"
    if not version_file.is_file():
        raise SystemExit(f"ERROR: Missing VERSION file in source repo: {version_file}")
    version = version_file.read_text(encoding="utf-8").strip()
    if not version or "\n" in version:
        raise SystemExit(f"ERROR: Invalid VERSION file content in {version_file}")

    head_res = run_git(source_root, ["rev-parse", "HEAD"])
    if head_res.returncode != 0 or not head_res.stdout.strip():
        raise SystemExit("ERROR: Could not resolve HEAD SHA in AwesomePlan source repo.")
    full_sha = head_res.stdout.strip()

    ls_res = run_git(
        source_root,
        ["ls-files", "-z", "skills/awesome-plan"],
        text=False,
    )
    if ls_res.returncode != 0:
        raise SystemExit("ERROR: Failed to enumerate skills/awesome-plan via git ls-files.")
    raw_entries = [e for e in ls_res.stdout.decode("utf-8").split("\0") if e]
    prefix = "skills/awesome-plan/"
    relpaths: List[str] = []
    for entry in raw_entries:
        if not entry.startswith(prefix):
            continue
        rel = entry[len(prefix):]
        if rel == "UPSTREAM":
            continue
        p = source_root / entry
        if p.is_symlink():
            raise SystemExit(f"ERROR: Symlink found in source skill tree: {p}")
        if p.is_file():
            relpaths.append(rel)
    relpaths.sort()
    if "SKILL.md" not in relpaths:
        raise SystemExit("ERROR: Source skills/awesome-plan/SKILL.md not tracked in Git.")

    status_res = run_git(
        source_root,
        ["status", "--porcelain", "--untracked-files=all", "--", *SHIPPED_SOURCE_PATHS],
    )
    dirty_lines = [ln for ln in status_res.stdout.splitlines() if ln.strip()]
    return version, full_sha, relpaths, dirty_lines


def validate_entry_file(target_root: pathlib.Path, rel_str: str) -> Tuple[pathlib.Path, str]:
    rel = pathlib.Path(rel_str)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise SystemExit(f"ERROR: --entry-file must be a clean repo-relative path: {rel_str}")
    sym = check_no_symlink_components(target_root, rel.parts)
    if sym is not None:
        raise SystemExit(f"ERROR: Symlink rejected on entry-file path: {sym}")
    full = (target_root / rel).resolve()
    try:
        full.relative_to(target_root.resolve())
    except ValueError:
        raise SystemExit(f"ERROR: --entry-file escapes target root: {rel_str}")
    return full, rel.as_posix()


def parse_upstream_stamp(stamp_path: pathlib.Path) -> Tuple[str, Optional[str], Optional[str], Optional[str]]:
    """Parse UPSTREAM stamp.

    Returns (state, version, sha, detail) where state in {'absent', 'valid', 'malformed'}.
    """
    if not stamp_path.exists():
        return "absent", None, None, None
    if stamp_path.is_symlink() or not stamp_path.is_file():
        return "malformed", None, None, "UPSTREAM is not a regular file"
    try:
        text = stamp_path.read_text(encoding="utf-8")
    except OSError as exc:
        return "malformed", None, None, f"unreadable UPSTREAM: {exc}"

    kv: Dict[str, str] = {}
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if "=" not in s:
            return "malformed", None, None, f"unexpected line in UPSTREAM: {s!r}"
        k, v = s.split("=", 1)
        kv[k.strip()] = v.strip()

    ver = kv.get("version")
    sha = kv.get("sha")
    if not ver or not sha or not HEX_SHA_RE.match(sha):
        return "malformed", ver, sha, "UPSTREAM must contain valid 'version=' and hex 'sha=' lines"
    return "valid", ver, sha, None


def verify_baseline_sha(
    source_root: pathlib.Path,
    old_sha: str,
    new_sha: str,
) -> Tuple[str, Optional[str]]:
    """Verify old_sha exists in source repo and is an ancestor of new_sha.

    Returns (state, resolved_full_sha) where state in {'verified', 'unresolvable', 'non_ancestor'}.
    """
    rev_res = run_git(source_root, ["rev-parse", "--verify", f"{old_sha}^{{commit}}"])
    if rev_res.returncode != 0:
        return "unresolvable", None
    resolved = rev_res.stdout.strip()
    anc_res = run_git(source_root, ["merge-base", "--is-ancestor", resolved, new_sha])
    if anc_res.returncode != 0:
        return "non_ancestor", resolved
    return "verified", resolved


def git_show_file_at_rev(
    source_root: pathlib.Path,
    rev: str,
    repo_relpath: str,
) -> Optional[Tuple[bytes, bool]]:
    """Return (bytes, is_executable) of repo_relpath at rev, or None if absent."""
    tree_res = run_git(source_root, ["ls-tree", rev, "--", repo_relpath])
    if tree_res.returncode != 0 or not tree_res.stdout.strip():
        return None
    mode = tree_res.stdout.strip().split()[0]
    exec_bit = mode == "100755"
    blob_res = run_git(source_root, ["show", f"{rev}:{repo_relpath}"], text=False)
    if blob_res.returncode != 0:
        return None
    return blob_res.stdout, exec_bit


def enumerate_target_skill_files(target_skill_dir: pathlib.Path) -> List[str]:
    rels: List[str] = []
    for root, dirs, files in os.walk(target_skill_dir, followlinks=False):
        rpath = pathlib.Path(root)
        dirs[:] = [d for d in sorted(dirs) if d not in IGNORED_TARGET_DIRS]
        for f in sorted(files):
            if f in IGNORED_TARGET_NAMES or f.endswith(IGNORED_TARGET_SUFFIXES):
                continue
            fp = rpath / f
            rel = fp.relative_to(target_skill_dir).as_posix()
            if rel == "UPSTREAM":
                continue
            rels.append(rel)
    return sorted(rels)


def extract_managed_block(lines: List[str]) -> Tuple[str, Optional[int], Optional[int]]:
    """Find whole-line start/end markers.

    Returns (status, start_idx, end_idx) where status in {'ok', 'missing', 'malformed'}.
    """
    starts = [i for i, ln in enumerate(lines) if ln.rstrip("\r\n") == MARKER_START]
    ends = [i for i, ln in enumerate(lines) if ln.rstrip("\r\n") == MARKER_END]
    if not starts and not ends:
        return "missing", None, None
    if len(starts) == 1 and len(ends) == 1 and starts[0] < ends[0]:
        return "ok", starts[0], ends[0]
    return "malformed", None, None


def slice_upgrading_notes(
    upgrading_path: pathlib.Path,
    old_version: Optional[str],
    new_version: str,
    old_sha: Optional[str],
    new_sha: str,
) -> Tuple[str, str]:
    """Return (header_note, body_text) sliced from UPGRADING.md."""
    if not upgrading_path.is_file():
        return "UPGRADING.md not found in source repository.", ""
    content = upgrading_path.read_text(encoding="utf-8")
    lines = content.splitlines(keepends=True)

    if not old_version:
        return (
            "No existing UPSTREAM stamp (first upgrade) — showing full UPGRADING.md:",
            content.strip(),
        )

    pat = re.compile(rf"^##\s+{re.escape(old_version)}(?:\s|$)")
    match_idx: Optional[int] = None
    for idx, ln in enumerate(lines):
        if pat.match(ln):
            match_idx = idx
            break

    if match_idx is None:
        return (
            f"Heading '## {old_version}' not found in UPGRADING.md — showing full UPGRADING.md:",
            content.strip(),
        )

    if old_version == new_version:
        if old_sha and (old_sha == new_sha or new_sha.startswith(old_sha)):
            return (f"Already at {new_version} ({new_sha[:7]}).", "")
        short_old = old_sha[:7] if old_sha else "unknown"
        return (
            f"Same VERSION label ({new_version}) with newer commit ({short_old} -> {new_sha[:7]}); "
            "review file diffs below.",
            "",
        )

    # Extract section headings above match_idx (skipping top preamble before first '## ')
    first_h2 = next((i for i, ln in enumerate(lines) if ln.startswith("## ")), None)
    if first_h2 is None or first_h2 >= match_idx:
        return (f"No newer entries above '## {old_version}' in UPGRADING.md.", "")
    sliced = "".join(lines[first_h2:match_idx]).strip()
    return (f"UPGRADING.md entries newer than {old_version}:", sliced)


def is_tracked_and_clean(target_root: pathlib.Path, relpath: str) -> Tuple[bool, str]:
    tr = run_git(target_root, ["ls-files", "--error-unmatch", "--", relpath])
    if tr.returncode != 0:
        return False, "untracked"
    st = run_git(target_root, ["status", "--porcelain", "--untracked-files=all", "--", relpath])
    if st.returncode != 0:
        return False, "git status failed"
    if st.stdout.strip():
        return False, f"dirty/staged ({st.stdout.strip()})"
    return True, "clean"


def is_gitignored(target_root: pathlib.Path, relpath: str) -> bool:
    res = run_git(target_root, ["check-ignore", "-q", "--", relpath])
    return res.returncode == 0


def atomic_write_bytes(path: pathlib.Path, data: bytes, executable: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
        os.chmod(tmp_path, 0o755 if executable else 0o644)
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def prune_empty_subdirs(root_dir: pathlib.Path) -> List[pathlib.Path]:
    removed: List[pathlib.Path] = []
    for cur_root, dirs, files in os.walk(root_dir, topdown=False, followlinks=False):
        p = pathlib.Path(cur_root)
        if p == root_dir:
            continue
        if p.name in IGNORED_TARGET_DIRS:
            continue
        try:
            entries = list(p.iterdir())
        except OSError:
            continue
        if not entries:
            p.rmdir()
            removed.append(p)
    return removed


def unified_text_diff(old_bytes: bytes, new_bytes: bytes, label: str) -> str:
    old_lines = old_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)
    new_lines = new_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)
    return "".join(
        difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{label}", tofile=f"b/{label}")
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Awesome Plan (local-only vNext) repo-bundled skill & managed-block upgrader."
    )
    parser.add_argument(
        "--target",
        required=True,
        help="Path to target repository already using repo-bundled Awesome Plan vNext",
    )
    parser.add_argument(
        "--entry-file",
        default="AGENTS.md",
        help="Repo-relative entry file containing managed markers (default: AGENTS.md)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to target repo (default is read-only dry-run)",
    )
    parser.add_argument(
        "--rev",
        help="Required with --apply: approved AwesomePlan commit SHA matching source HEAD",
    )
    parser.add_argument(
        "--allow-unverified-baseline",
        action="store_true",
        help="Allow --apply when an existing UPSTREAM stamp is malformed, unresolvable, or non-ancestor",
    )
    args = parser.parse_args(argv)

    source_root = pathlib.Path(__file__).resolve().parent.parent
    target_root = pathlib.Path(args.target).expanduser().resolve()

    if not target_root.is_dir():
        raise SystemExit(f"ERROR: Target directory not found: {target_root}")

    if source_root == target_root or source_root in target_root.parents or target_root in source_root.parents:
        raise SystemExit("ERROR: Source AwesomePlan repo and --target repo must not overlap.")

    if not is_git_worktree(target_root):
        raise SystemExit(f"ERROR: Target directory is not a Git worktree: {target_root}")

    # Pre-check: target must already be a repo-bundled vNext repo
    target_config = target_root / "plan" / "config.md"
    target_skill_dir = target_root / ".agents" / "skills" / "awesome-plan"
    target_skill_md = target_skill_dir / "SKILL.md"

    sym_anc = check_no_symlink_components(target_root, (".agents", "skills", "awesome-plan"))
    if sym_anc is not None:
        raise SystemExit(f"ERROR: Symlink rejected on skill path: {sym_anc}")

    if not target_config.is_file() or not target_skill_md.is_file():
        raise SystemExit(
            "ERROR: Target does not look like an adopted repo-bundled Awesome Plan vNext repo "
            "(missing plan/config.md or .agents/skills/awesome-plan/SKILL.md). "
            "Use references/adoption.md for first-time adoption or legacy migration."
        )

    target_symlinks = scan_symlinks_under(target_skill_dir)
    if target_symlinks:
        raise SystemExit(f"ERROR: Symlink(s) found inside target skill tree: {target_symlinks[0]}")

    entry_full, entry_rel = validate_entry_file(target_root, args.entry_file)

    new_version, new_sha, source_skill_rels, dirty_source_lines = read_source_info(source_root)
    source_skill_dir = source_root / "skills" / "awesome-plan"
    source_agents_tpl = source_root / "templates" / "AGENTS.md"
    if not source_agents_tpl.is_file():
        raise SystemExit(f"ERROR: Missing templates/AGENTS.md in source repo: {source_agents_tpl}")

    tpl_lines = source_agents_tpl.read_text(encoding="utf-8").splitlines(keepends=True)
    tpl_status, tpl_s, tpl_e = extract_managed_block(tpl_lines)
    if tpl_status != "ok" or tpl_s is None or tpl_e is None:
        raise SystemExit("ERROR: Source templates/AGENTS.md does not contain valid managed markers.")
    tpl_block_lines = tpl_lines[tpl_s : tpl_e + 1]

    # Parse target UPSTREAM stamp & verify baseline
    stamp_path = target_skill_dir / "UPSTREAM"
    stamp_rel = ".agents/skills/awesome-plan/UPSTREAM"
    stamp_state, old_version, old_sha, stamp_err = parse_upstream_stamp(stamp_path)

    baseline_state = "absent"
    resolved_old_sha: Optional[str] = None
    if stamp_state == "malformed":
        baseline_state = "malformed"
    elif stamp_state == "valid" and old_sha is not None:
        baseline_state, resolved_old_sha = verify_baseline_sha(source_root, old_sha, new_sha)

    # Compute Layer 1 mirror diff
    target_skill_rels = enumerate_target_skill_files(target_skill_dir)
    source_set = set(source_skill_rels)
    target_set = set(target_skill_rels)

    add_rels: List[str] = []
    modify_rels: List[str] = []
    delete_rels: List[str] = []
    unchanged_rels: List[str] = []
    local_modified_rels: List[str] = []
    layer1_diffs: List[str] = []

    for rel in sorted(source_set | target_set):
        src_p = source_skill_dir / rel
        dst_p = target_skill_dir / rel
        target_repo_rel = f".agents/skills/awesome-plan/{rel}"

        if rel in source_set and rel not in target_set:
            add_rels.append(rel)
            continue

        if rel in target_set and rel not in source_set:
            delete_rels.append(rel)
            if baseline_state == "verified" and resolved_old_sha is not None:
                base_info = git_show_file_at_rev(source_root, resolved_old_sha, f"skills/awesome-plan/{rel}")
                dst_bytes = dst_p.read_bytes()
                dst_exec = is_executable(dst_p)
                if base_info is None or base_info != (dst_bytes, dst_exec):
                    local_modified_rels.append(rel)
            continue

        # Present in both source and target
        src_bytes = src_p.read_bytes()
        src_exec = is_executable(src_p)
        dst_bytes = dst_p.read_bytes()
        dst_exec = is_executable(dst_p)

        if src_bytes == dst_bytes and src_exec == dst_exec:
            unchanged_rels.append(rel)
            continue

        modify_rels.append(rel)
        layer1_diffs.append(unified_text_diff(dst_bytes, src_bytes, target_repo_rel))
        if baseline_state == "verified" and resolved_old_sha is not None:
            base_info = git_show_file_at_rev(source_root, resolved_old_sha, f"skills/awesome-plan/{rel}")
            if base_info is None or base_info != (dst_bytes, dst_exec):
                local_modified_rels.append(rel)

    # Compute Layer 2 (<entry-file>) managed block update
    entry_status = "MANUAL MERGE NEEDED"
    entry_reason = ""
    entry_new_bytes: Optional[bytes] = None
    entry_diff_text = ""
    entry_dirty_warning = ""

    if not entry_full.is_file():
        entry_status = "MANUAL MERGE NEEDED"
        entry_reason = f"{entry_rel} does not exist"
    else:
        cur_entry_text = entry_full.read_text(encoding="utf-8")
        cur_entry_lines = cur_entry_text.splitlines(keepends=True)
        m_status, m_s, m_e = extract_managed_block(cur_entry_lines)
        if m_status == "ok" and m_s is not None and m_e is not None:
            new_entry_lines = cur_entry_lines[:m_s] + tpl_block_lines + cur_entry_lines[m_e + 1 :]
            new_entry_text = "".join(new_entry_lines)
            if new_entry_text == cur_entry_text:
                entry_status = "UNCHANGED"
                # Warn if entry file is dirty even though script will not write it
                st_entry = run_git(target_root, ["status", "--porcelain", "--", entry_rel])
                if st_entry.stdout.strip():
                    entry_dirty_warning = (
                        f"WARNING: {entry_rel} managed block is already up to date, "
                        f"but {entry_rel} has local uncommitted edits ({st_entry.stdout.strip()}). "
                        "Avoid staging unrelated edits into Commit 1."
                    )
            else:
                entry_status = "UPDATE"
                entry_new_bytes = new_entry_text.encode("utf-8")
                entry_diff_text = unified_text_diff(
                    cur_entry_text.encode("utf-8"), entry_new_bytes, entry_rel
                )
        else:
            entry_status = "MANUAL MERGE NEEDED"
            entry_reason = (
                "managed markers not found (expected on first upgrade; replace the old Awesome Plan "
                "constitution with the marked block — do NOT append duplicate rules)"
                if m_status == "missing"
                else "managed markers are malformed/duplicated"
            )
            entry_diff_text = unified_text_diff(
                cur_entry_text.encode("utf-8"),
                source_agents_tpl.read_bytes(),
                entry_rel,
            )

    # Compute UPSTREAM stamp target content
    desired_stamp_bytes = f"version={new_version}\nsha={new_sha}\n".encode("utf-8")
    stamp_needs_write = True
    if stamp_path.is_file() and not stamp_path.is_symlink():
        if stamp_path.read_bytes() == desired_stamp_bytes:
            stamp_needs_write = False

    # Build write-set and run Git tracked/clean/ignored checks ONLY on write-set paths
    existing_write_paths: List[str] = []
    new_write_paths: List[str] = []

    for rel in add_rels:
        new_write_paths.append(f".agents/skills/awesome-plan/{rel}")
    for rel in modify_rels + delete_rels:
        existing_write_paths.append(f".agents/skills/awesome-plan/{rel}")
    if entry_status == "UPDATE":
        existing_write_paths.append(entry_rel)
    if stamp_needs_write:
        if stamp_path.exists():
            existing_write_paths.append(stamp_rel)
        else:
            new_write_paths.append(stamp_rel)

    write_set_blockers: List[str] = []
    for p_rel in sorted(set(existing_write_paths)):
        ok, reason = is_tracked_and_clean(target_root, p_rel)
        if not ok:
            write_set_blockers.append(f"write-set path not tracked/clean: {p_rel} ({reason})")
    for p_rel in sorted(set(new_write_paths)):
        if is_gitignored(target_root, p_rel):
            write_set_blockers.append(f"new path is gitignored (breaks git revert): {p_rel}")

    # Assemble all apply blockers
    blockers: List[str] = []
    if dirty_source_lines:
        blockers.append(
            "AwesomePlan source repo has uncommitted/untracked changes in shipped paths:\n  "
            + "\n  ".join(dirty_source_lines)
        )
    if args.apply:
        if not args.rev:
            blockers.append("--apply requires --rev <sha> matching the approved Queue Scope Snapshot.")
        elif not HEX_SHA_RE.match(args.rev) or not new_sha.lower().startswith(args.rev.lower()):
            blockers.append(
                f"--rev '{args.rev}' does not match source HEAD '{new_sha[:12]}' (full: {new_sha})."
            )
    if baseline_state in ("malformed", "unresolvable", "non_ancestor") and not args.allow_unverified_baseline:
        detail = stamp_err or f"old_sha={old_sha}"
        blockers.append(
            f"Existing UPSTREAM baseline is {baseline_state} ({detail}); "
            "pass --allow-unverified-baseline only after verifying this is not an accidental downgrade."
        )
    if local_modified_rels:
        blockers.append(
            "LOCAL-MODIFIED file(s) detected inside .agents/skills/awesome-plan/ "
            "(restore upstream version or reconcile manually before applying): "
            + ", ".join(local_modified_rels)
        )
    blockers.extend(write_set_blockers)

    # Print report
    mode_label = "APPLY" if args.apply else "DRY-RUN"
    print(f"=== Awesome Plan Upgrade ({mode_label}) ===")
    print(f"SOURCE_VERSION={new_version}")
    print(f"SOURCE_SHA={new_sha}")
    print(f"TARGET_REPO={target_root}")
    print(f"TARGET_UPSTREAM_STATE={baseline_state}")
    print(f"TARGET_OLD_VERSION={old_version or 'none'}")
    print(f"TARGET_OLD_SHA={old_sha or 'none'}")
    print(f"ENTRY_FILE={entry_rel}")
    print(f"ENTRY_STATUS={entry_status}")
    print("")

    if baseline_state == "absent":
        print(
            "NOTE: No .agents/skills/awesome-plan/UPSTREAM stamp found (first upgrade). "
            "Committed local-edit detection is unavailable; inspect the file diffs below before approving."
        )
        print("")

    if entry_dirty_warning:
        print(entry_dirty_warning)
        print("")

    # UPGRADING.md slice
    upg_header, upg_body = slice_upgrading_notes(
        source_root / "UPGRADING.md", old_version, new_version, old_sha, new_sha
    )
    print(f"--- Release Notes ({upg_header}) ---")
    if upg_body:
        print(upg_body)
    print("")

    # Layer 1 summary
    print("--- Layer 1: .agents/skills/awesome-plan/ ---")
    print(
        f"ADD: {len(add_rels)} | MODIFY: {len(modify_rels)} | "
        f"DELETE: {len(delete_rels)} | UNCHANGED: {len(unchanged_rels)}"
    )
    for rel in add_rels:
        print(f"  ADD    .agents/skills/awesome-plan/{rel}")
    for rel in modify_rels:
        tag = " [LOCAL-MODIFIED]" if rel in local_modified_rels else ""
        print(f"  MODIFY .agents/skills/awesome-plan/{rel}{tag}")
    for rel in delete_rels:
        tag = " [LOCAL-MODIFIED]" if rel in local_modified_rels else ""
        print(f"  DELETE .agents/skills/awesome-plan/{rel}{tag}")
    if stamp_needs_write:
        action = "UPDATE" if stamp_path.exists() else "ADD   "
        print(f"  {action} {stamp_rel} -> {new_version} ({new_sha[:7]})")
    else:
        print(f"  UNCHANGED {stamp_rel}")
    print("")

    if layer1_diffs:
        print("--- Layer 1 Unified Diffs ---")
        for d in layer1_diffs:
            if d:
                print(d.rstrip("\n"))
        print("")

    # Layer 2 summary
    print(f"--- Layer 2: {entry_rel} ({entry_status}) ---")
    if entry_reason:
        print(f"Reason: {entry_reason}")
    if entry_diff_text:
        print(entry_diff_text.rstrip("\n"))
    print("")

    if blockers:
        print("--- BLOCKERS (cannot --apply until resolved) ---")
        for b in blockers:
            print(f"  - {b}")
        print("")
        return 2 if args.apply else 0

    if not args.apply:
        print("DRY-RUN COMPLETE (no files modified).")
        print(
            f"To apply after Queue approval: python3 {pathlib.Path(__file__).resolve()} "
            f"--target {target_root} --entry-file {entry_rel} --apply --rev {new_sha[:12]}"
        )
        return 0

    # Execute --apply atomically per file, writing UPSTREAM stamp LAST
    for rel in add_rels + modify_rels:
        src_p = source_skill_dir / rel
        dst_p = target_skill_dir / rel
        atomic_write_bytes(dst_p, src_p.read_bytes(), is_executable(src_p))

    for rel in delete_rels:
        (target_skill_dir / rel).unlink()

    pruned_dirs = prune_empty_subdirs(target_skill_dir)

    if entry_status == "UPDATE" and entry_new_bytes is not None:
        atomic_write_bytes(entry_full, entry_new_bytes, is_executable(entry_full))

    if stamp_needs_write:
        atomic_write_bytes(stamp_path, desired_stamp_bytes, executable=False)

    print("=== APPLY COMPLETE (no git commit executed) ===")
    if add_rels or (stamp_needs_write and stamp_state == "absent"):
        added_list = [f".agents/skills/awesome-plan/{r}" for r in add_rels]
        if stamp_needs_write and stamp_state == "absent":
            added_list.append(stamp_rel)
        print("ADDED_PATHS:")
        for ap in added_list:
            print(f"  {ap}")
    if pruned_dirs:
        print(f"PRUNED_EMPTY_DIRS: {len(pruned_dirs)}")
    if entry_status == "MANUAL MERGE NEEDED":
        print(
            f"ACTION REQUIRED: Manually update {entry_rel} (replace old Awesome Plan constitution "
            "with the marked block; do not append) before committing."
        )
    print("NEXT: Re-read the updated .agents/skills/awesome-plan/SKILL.md before closing the Queue.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
