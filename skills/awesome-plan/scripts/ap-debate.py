#!/usr/bin/env python3
"""Awesome Plan (local-only vNext) — Turn-Based Model-Agnostic Debate Orchestrator.

Zero third-party dependencies (Python 3 standard library only).
Runs a bounded, read-only 2-agent debate via explicit 3-argument CLI adapters:
    <adapter> <prompt-file> <output-file> <repo-root>
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Set, Tuple


DEFAULT_LENS_A = (
    "Architecture, long-term maintainability, failure modes, and safety boundaries"
)
DEFAULT_LENS_B = (
    "Day-to-day practical execution, compliance reliability, ergonomics, and simplicity"
)
UNTRACKED_HASH_CAP_BYTES = 1_048_576  # 1 MiB cap per untracked file

STATUS_RE = re.compile(
    r"^(?:[-*]\s*)?(?:\*\*|`)?status(?:\*\*|`)?\s*:\s*(?:\*\*|`)?(OPEN|CONVERGED|STOPPED)(?:\*\*|`)?\b",
    re.IGNORECASE,
)

GROUND_RULES = """\
## Ground Rules (Mandatory)
1. **Evidence First**: Separate verified primary facts (cite file paths/sections) from hypotheses or opinions. Mark anything not inspected as `unverified`.
2. **Scientific / Anti-Hype**: Weigh costs, side effects, and failure modes equally alongside benefits. Avoid unsubstantiated claims like "completely safe" or "guaranteed".
3. **No Sycophancy**: Do not rubber-stamp the other agent. Rebut weak claims with evidence, and candidly retract your own errors when disproven.
4. **Human Authority Boundary**: Never override established human decisions or force a compromise on product direction, priority, or risk acceptance — isolate those under **Human Decisions Needed** with concrete options and tradeoffs.
5. **Concise Diffs**: Aim for <= 100 lines. Do not re-explain settled points; focus on unresolved diffs, edge cases, and decisions.
6. **Strict Read-Only**: Do NOT execute shell commands or modify any files; rely strictly on the inlined context and read-only file inspection (if available).

## Required First Line (`Status`)
Your response MUST start with exactly one of these lines:
- `Status: OPEN` — unresolved points, rebuttals, or questions remain.
- `Status: CONVERGED` — no further AI-to-AI progress remains (either substantive agreement reached OR remaining tradeoffs are cleanly isolated under Human Decisions Needed; do NOT force artificial agreement).
- `Status: STOPPED` — broken premise or missing prerequisite prevents meaningful continuation (explain why).

## Suggested Concise Structure (omit empty sections)
- **Current Agreements**: bullet list of settled points.
- **Rebuttals / Open Points / Risks**: evidence-backed points for this turn.
- **Human Decisions Needed**: options + tradeoffs requiring human judgment.
"""


_ACTIVE_LOCK = threading.Lock()
_ACTIVE_PGIDS: Set[int] = set()
_INTERRUPTED = threading.Event()


def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def now_hms() -> str:
    return datetime.datetime.now().astimezone().strftime("%H:%M:%S")


def kill_pgid(pgid: int, grace_sec: float = 1.5) -> None:
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    except PermissionError:
        return
    deadline = time.monotonic() + grace_sec
    while time.monotonic() < deadline:
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            return
        except PermissionError:
            return
        time.sleep(0.1)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def terminate_all_active_children() -> None:
    with _ACTIVE_LOCK:
        pgids = list(_ACTIVE_PGIDS)
    for pgid in pgids:
        kill_pgid(pgid)


class ProgressTracker:
    """Flushed stderr progress + durable progress.log + atomic live status.json."""

    def __init__(self, debate_dir: pathlib.Path, max_rounds: int) -> None:
        self.debate_dir = debate_dir
        self.log_path = debate_dir / "progress.log"
        self.status_path = debate_dir / "status.json"
        self.max_rounds = max_rounds
        self.started_at = now_iso()
        self.t0 = time.monotonic()
        self._lock = threading.Lock()
        self._active: List[str] = []

    def emit(self, message: str) -> None:
        line = f"[{now_hms()}] {message}"
        with self._lock:
            print(line, file=sys.stderr, flush=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
                fh.flush()

    def write_status(
        self,
        *,
        phase: str,
        current_round: int,
        active_agents: List[str],
        turns_completed: int,
        final_status: Optional[str] = None,
        stop_reason: Optional[str] = None,
    ) -> None:
        payload = {
            "debate_dir": str(self.debate_dir),
            "progress_log": str(self.log_path),
            "started_at": self.started_at,
            "updated_at": now_iso(),
            "elapsed_total_sec": round(time.monotonic() - self.t0, 2),
            "phase": phase,
            "current_round": current_round,
            "max_rounds": self.max_rounds,
            "active_agents": active_agents,
            "turns_completed": turns_completed,
            "final_status": final_status,
            "stop_reason": stop_reason,
        }
        tmp = self.debate_dir / ".status.json.tmp"
        with self._lock:
            tmp.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            os.replace(tmp, self.status_path)


def is_git_worktree(repo_root: pathlib.Path) -> bool:
    try:
        res = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return res.returncode == 0 and res.stdout.strip() == "true"
    except (OSError, subprocess.SubprocessError):
        return False


def hash_untracked_file(path: pathlib.Path) -> str:
    try:
        st = path.lstat()
        if path.is_symlink():
            return f"symlink:{os.readlink(path)}"
        if not path.is_file():
            return f"nonfile:{st.st_mode}"
        if st.st_size > UNTRACKED_HASH_CAP_BYTES:
            return f"capped:{st.st_size}:{st.st_mtime_ns}"
        h = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return f"sha256:{st.st_size}:{h.hexdigest()}"
    except OSError as exc:
        return f"err:{exc}"


def git_repo_snapshot(repo_root: pathlib.Path) -> Optional[Dict[str, Any]]:
    """Capture HEAD SHA, porcelain status, diff digest, and untracked file digests.

    Returns None if git inspection fails (distinct from a clean/dirty snapshot).
    Note: gitignored files are not tracked by git status and remain outside this check.
    """
    try:
        head_res = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        head_sha = head_res.stdout.strip() if head_res.returncode == 0 else "UNBORN"

        status_res = subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "status",
                "--porcelain",
                "-z",
                "--untracked-files=all",
            ],
            capture_output=True,
            timeout=15,
            check=True,
        )
        status_raw = status_res.stdout.decode("utf-8", errors="replace")

        diff_cmd = (
            ["git", "-C", str(repo_root), "diff", "HEAD"]
            if head_sha != "UNBORN"
            else ["git", "-C", str(repo_root), "diff"]
        )
        diff_res = subprocess.run(diff_cmd, capture_output=True, timeout=20, check=True)
        diff_digest = hashlib.sha256(diff_res.stdout).hexdigest()

        untracked: Dict[str, str] = {}
        entries = status_raw.split("\0")
        i = 0
        while i < len(entries):
            entry = entries[i]
            if not entry:
                i += 1
                continue
            code = entry[:2]
            rel = entry[3:]
            if code == "??":
                untracked[rel] = hash_untracked_file(repo_root / rel)
            if "R" in code or "C" in code:
                i += 2
            else:
                i += 1

        porcelain_text = subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "status",
                "--porcelain",
                "--untracked-files=all",
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        ).stdout

        return {
            "head": head_sha,
            "porcelain": porcelain_text,
            "diff_sha256": diff_digest,
            "untracked": untracked,
        }
    except (OSError, subprocess.SubprocessError):
        return None


def parse_status(text: str) -> Tuple[str, bool]:
    """Parse Status line from the first 10 non-empty lines. Returns (status, parsed_ok)."""
    non_empty = [ln.strip() for ln in text.splitlines() if ln.strip()][:10]
    for ln in non_empty:
        m = STATUS_RE.match(ln)
        if m:
            return m.group(1).upper(), True
    return "OPEN", False


def read_inline_files(
    repo_root: pathlib.Path, inline_paths: List[str]
) -> List[Tuple[str, str]]:
    items: List[Tuple[str, str]] = []
    for raw in inline_paths:
        p = pathlib.Path(raw)
        if not p.is_absolute():
            p = (repo_root / p).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Inline file not found: {raw} (resolved: {p})")
        try:
            display = str(p.relative_to(repo_root))
        except ValueError:
            display = str(p)
        items.append((display, p.read_text(encoding="utf-8")))
    return items


def safe_fence(text: str, min_len: int = 4) -> str:
    """Return a backtick fence strictly longer than any backtick run inside text."""
    runs = re.findall(r"`+", text)
    longest = max((len(r) for r in runs), default=0)
    return "`" * max(min_len, longest + 1)


def build_prompt(
    *,
    topic: str,
    repo_root: pathlib.Path,
    debate_dir: pathlib.Path,
    round_num: int,
    max_rounds: int,
    self_label: str,
    partner_label: str,
    self_lens: str,
    inline_files: List[Tuple[str, str]],
    ref_paths: List[str],
    own_prev_text: Optional[str],
    own_prev_label: Optional[str],
    partner_prev_text: Optional[str],
    partner_prev_label: Optional[str],
    older_archive_paths: List[pathlib.Path],
) -> str:
    parts: List[str] = [
        f"# Multi-Agent Debate — Round {round_num}/{max_rounds}",
        "",
        f"- **Your Role**: `{self_label}`",
        f"- **Partner**: `{partner_label}`",
        f"- **Your Evaluation Lens**: {self_lens}",
        f"- **Repository Root (READ-ONLY — NEVER MODIFY)**: `{repo_root}`",
        "",
        "## Topic",
        topic.strip(),
        "",
        GROUND_RULES.strip(),
    ]

    if inline_files:
        parts.append("")
        parts.append("## Primary Context Files (Inlined)")
        for display, content in inline_files:
            body = content.rstrip("\n")
            fence = safe_fence(body, min_len=4)
            parts.append(f"### File: `{display}`")
            parts.append(f"{fence}markdown")
            parts.append(body)
            parts.append(fence)

    if ref_paths:
        parts.append("")
        parts.append("## Additional Read-Only Reference Paths (Inspect as Needed)")
        for rp in ref_paths:
            parts.append(f"- `{rp}`")

    if round_num == 1:
        parts.append("")
        parts.append("## Round 1 Instructions (Independent Opening)")
        parts.append(
            "Produce your independent opening analysis without seeing the partner's view. "
            "Set `Status: OPEN` (Round 1 never closes the debate before reading the partner's opening)."
        )
    else:
        parts.append("")
        parts.append(f"## Recent Debate Turns (Sliding Window — Round {round_num})")
        if own_prev_text is not None:
            own_body = own_prev_text.rstrip("\n")
            own_fence = safe_fence(own_body, min_len=4)
            parts.append(f"### Your Previous Turn (`{own_prev_label}`)")
            parts.append(f"{own_fence}markdown")
            parts.append(own_body)
            parts.append(own_fence)
        if partner_prev_text is not None:
            partner_body = partner_prev_text.rstrip("\n")
            partner_fence = safe_fence(partner_body, min_len=4)
            parts.append("")
            parts.append(f"### Partner's Latest Turn (`{partner_prev_label}`)")
            parts.append(f"{partner_fence}markdown")
            parts.append(partner_body)
            parts.append(partner_fence)
        if older_archive_paths:
            parts.append("")
            parts.append(
                "### Earlier Archive Files (Read-Only Paths — Inspect Only If File-Reading Tools Are Available & Needed)"
            )
            for ap in older_archive_paths:
                parts.append(f"- `{ap}`")
        parts.append("")
        parts.append("## This Turn's Task")
        parts.append(
            "Respond directly to the partner's latest turn from your lens. "
            "Update agreements, rebut or refine open points with evidence, and separate any "
            "value/policy tradeoffs into **Human Decisions Needed**."
        )

    return "\n".join(parts) + "\n"


def run_adapter(
    *,
    adapter: pathlib.Path,
    prompt_text: str,
    debate_dir: pathlib.Path,
    repo_root: pathlib.Path,
    slot: str,
    round_num: int,
    timeout_sec: float,
    model_name: Optional[str] = None,
    effort_level: Optional[str] = None,
) -> Dict[str, Any]:
    prompt_file = debate_dir / f"prompt-{slot}-v{round_num:02d}.md"
    raw_out = debate_dir / f"out-{slot}-v{round_num:02d}.tmp"
    archive_file = debate_dir / "archive" / f"{slot}-v{round_num:02d}.md"
    latest_file = debate_dir / f"{slot}-latest.md"
    stderr_file = debate_dir / f"stderr-{slot}-v{round_num:02d}.log"

    prompt_file.write_text(prompt_text, encoding="utf-8")
    if raw_out.exists():
        raw_out.unlink()

    env = os.environ.copy()
    env["AP_DEBATE_DIR"] = str(debate_dir)
    env["AP_DEBATE_ROUND"] = str(round_num)
    env["AP_DEBATE_AGENT"] = slot
    env["AP_DEBATE_TIMEOUT"] = str(max(1, int(timeout_sec)))
    env["AP_DEBATE_STATE_FILE"] = str(debate_dir / f"state-{slot}.txt")
    if model_name:
        env["AP_DEBATE_MODEL"] = model_name
    else:
        env.pop("AP_DEBATE_MODEL", None)
    if effort_level:
        env["AP_DEBATE_EFFORT"] = effort_level
    else:
        env.pop("AP_DEBATE_EFFORT", None)

    t0 = time.monotonic()
    proc: Optional[subprocess.Popen[str]] = None
    pgid: Optional[int] = None
    timed_out = False
    stderr_str = ""
    returncode: Optional[int] = None

    try:
        proc = subprocess.Popen(
            [str(adapter), str(prompt_file), str(raw_out), str(repo_root)],
            cwd=str(repo_root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        pgid = proc.pid
        with _ACTIVE_LOCK:
            _ACTIVE_PGIDS.add(pgid)
        _, stderr_str = proc.communicate(timeout=timeout_sec)
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        if pgid is not None:
            kill_pgid(pgid)
        if proc is not None:
            _, stderr_str = proc.communicate()
            returncode = proc.returncode
    except KeyboardInterrupt:
        _INTERRUPTED.set()
        if pgid is not None:
            kill_pgid(pgid)
        if proc is not None:
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        raise
    except OSError as exc:
        stderr_str = str(exc)
        returncode = -1
    finally:
        if pgid is not None:
            with _ACTIVE_LOCK:
                _ACTIVE_PGIDS.discard(pgid)

    elapsed = round(time.monotonic() - t0, 2)
    if stderr_str:
        stderr_file.write_text(stderr_str, encoding="utf-8")

    result: Dict[str, Any] = {
        "slot": slot,
        "round": round_num,
        "finished_at": now_iso(),
        "elapsed_sec": elapsed,
        "returncode": returncode,
        "timed_out": timed_out,
        "archive_file": str(archive_file),
        "stderr_file": str(stderr_file) if stderr_str else None,
        "ok": False,
        "status": "STOPPED",
        "status_parsed": False,
        "error": None,
    }

    if _INTERRUPTED.is_set():
        result["error"] = "Interrupted by signal"
        return result
    if timed_out:
        result["error"] = f"Adapter timed out after {round(timeout_sec, 1)}s"
        return result
    if returncode != 0:
        result["error"] = f"Adapter exited with code {returncode}"
        return result
    if not raw_out.is_file():
        result["error"] = "Adapter exited 0 but did not write output file"
        return result

    text = raw_out.read_text(encoding="utf-8")
    if not text.strip():
        result["error"] = "Adapter produced empty output"
        return result

    shutil.copy2(raw_out, archive_file)
    tmp_latest = debate_dir / f".{slot}-latest.tmp"
    shutil.copy2(raw_out, tmp_latest)
    os.replace(tmp_latest, latest_file)
    raw_out.unlink(missing_ok=True)

    parsed_status, parsed_ok = parse_status(text)
    result["ok"] = True
    result["status"] = parsed_status
    result["status_parsed"] = parsed_ok
    result["bytes"] = len(text.encode("utf-8"))
    result["lines"] = len(text.splitlines())
    result["text"] = text
    return result


def write_summary(
    debate_dir: pathlib.Path,
    metadata: Dict[str, Any],
    last_a: Optional[str],
    last_b: Optional[str],
) -> pathlib.Path:
    json_path = debate_dir / "summary.json"
    safe_meta = dict(metadata)
    safe_meta["turns"] = [
        {k: v for k, v in t.items() if k != "text"} for t in metadata["turns"]
    ]
    json_path.write_text(
        json.dumps(safe_meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    md_path = debate_dir / "summary-raw.md"
    lines = [
        "# Multi-Agent Debate Raw Summary",
        "",
        f"- **Final Status**: `{metadata['final_status']}`",
        f"- **Stop Reason**: `{metadata['stop_reason']}`",
        f"- **Tamper Check**: `{metadata['tamper_check']}`",
        f"- **Rounds Completed**: `{metadata['rounds_completed']}` / `{metadata['max_rounds']}`",
        f"- **Debate Dir**: `{debate_dir}`",
        f"- **Progress Log**: `{debate_dir / 'progress.log'}`",
        f"- **Repository**: `{metadata['repo_root']}`",
        f"- **Agent A**: `{metadata['name_a']}` (`{metadata['adapter_a']}` | model: `{metadata['model_a'] or 'adapter-default'}` | effort: `{metadata['effort_a'] or 'adapter-default'}`) — {metadata['lens_a']}",
        f"- **Agent B**: `{metadata['name_b']}` (`{metadata['adapter_b']}` | model: `{metadata['model_b'] or 'adapter-default'}` | effort: `{metadata['effort_b'] or 'adapter-default'}`) — {metadata['lens_b']}",
        "",
        "## Topic",
        str(metadata["topic"]),
        "",
        "## Turn Log",
        "| Round | Agent | Status | Parsed | Elapsed (s) | Archive | Note |",
        "| ---: | --- | --- | --- | ---: | --- | --- |",
    ]
    for t in safe_meta["turns"]:
        note = t.get("error") or ("" if t.get("status_parsed") else "Status missing -> OPEN")
        lines.append(
            f"| {t['round']} | `{t['slot']}` | `{t['status']}` | {t['status_parsed']} "
            f"| {t['elapsed_sec']} | `{t['archive_file']}` | {note} |"
        )
    if metadata.get("tamper_diff"):
        lines += [
            "",
            "## Repository Modification Alert",
            "```text",
            str(metadata["tamper_diff"]).rstrip("\n"),
            "```",
        ]
    if last_a:
        lines += ["", f"## Final Output — Agent A (`{metadata['name_a']}`)", "", last_a.rstrip("\n")]
    if last_b:
        lines += ["", f"## Final Output — Agent B (`{metadata['name_b']}`)", "", last_b.rstrip("\n")]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md_path


def validate_adapter(path_str: str, label: str) -> pathlib.Path:
    p = pathlib.Path(path_str).expanduser().resolve()
    if not p.is_file():
        raise SystemExit(f"ERROR: {label} adapter not found: {p}")
    if not os.access(p, os.X_OK):
        raise SystemExit(f"ERROR: {label} adapter is not executable: {p}")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Awesome Plan turn-based, model-agnostic 2-agent debate orchestrator."
    )
    parser.add_argument("--repo", required=True, help="Read-only target repository root")
    topic_grp = parser.add_mutually_exclusive_group(required=True)
    topic_grp.add_argument("--topic", help="Debate topic text")
    topic_grp.add_argument("--topic-file", help="Path to file containing debate topic")
    parser.add_argument("--agent-a", required=True, help="Explicit executable path for Agent A adapter")
    parser.add_argument("--agent-b", required=True, help="Explicit executable path for Agent B adapter")
    parser.add_argument("--name-a", help="Display label for Agent A (default: adapter filename stem)")
    parser.add_argument("--name-b", help="Display label for Agent B (default: adapter filename stem)")
    parser.add_argument("--model-a", help="Optional model identifier passed to Agent A via AP_DEBATE_MODEL")
    parser.add_argument("--effort-a", help="Optional effort level passed to Agent A via AP_DEBATE_EFFORT")
    parser.add_argument("--model-b", help="Optional model identifier passed to Agent B via AP_DEBATE_MODEL")
    parser.add_argument("--effort-b", help="Optional effort level passed to Agent B via AP_DEBATE_EFFORT")
    parser.add_argument("--lens-a", default=DEFAULT_LENS_A, help="Evaluation lens for Agent A")
    parser.add_argument("--lens-b", default=DEFAULT_LENS_B, help="Evaluation lens for Agent B")
    parser.add_argument(
        "--inline",
        action="append",
        default=[],
        help="File to inline into every prompt (repeatable; repo-relative or absolute)",
    )
    parser.add_argument(
        "--ref",
        action="append",
        default=[],
        help="Read-only reference path listed for autonomous lookup (repeatable)",
    )
    parser.add_argument("--max-rounds", type=int, default=5, help="Hard upper bound on rounds (default: 5)")
    parser.add_argument("--timeout", type=int, default=300, help="Per-turn timeout in seconds (default: 300)")
    parser.add_argument(
        "--total-timeout",
        type=int,
        default=0,
        help="Optional total wall-clock timeout in seconds across all rounds (0 = disabled)",
    )
    args = parser.parse_args(argv)

    if args.max_rounds < 1:
        raise SystemExit("ERROR: --max-rounds must be >= 1")
    if args.timeout < 1:
        raise SystemExit("ERROR: --timeout must be >= 1")
    if args.total_timeout < 0:
        raise SystemExit("ERROR: --total-timeout must be >= 0")

    repo_root = pathlib.Path(args.repo).expanduser().resolve()
    if not repo_root.is_dir():
        raise SystemExit(f"ERROR: --repo is not a directory: {repo_root}")

    adapter_a = validate_adapter(args.agent_a, "Agent A")
    adapter_b = validate_adapter(args.agent_b, "Agent B")
    name_a = args.name_a or adapter_a.stem
    name_b = args.name_b or adapter_b.stem

    topic = (
        pathlib.Path(args.topic_file).read_text(encoding="utf-8")
        if args.topic_file
        else args.topic
    )
    inline_files = read_inline_files(repo_root, args.inline)

    tmp_base = os.environ.get("TMPDIR") or "/tmp"
    debate_dir = pathlib.Path(tempfile.mkdtemp(prefix="ap-debate-", dir=tmp_base))
    os.chmod(debate_dir, 0o700)
    archive_dir = debate_dir / "archive"
    archive_dir.mkdir(mode=0o700, exist_ok=True)

    progress = ProgressTracker(debate_dir, args.max_rounds)
    _INTERRUPTED.clear()

    def _on_signal(signum: int, _frame: Any) -> None:
        _INTERRUPTED.set()
        raise KeyboardInterrupt(f"signal {signum}")

    prev_sigterm = signal.signal(signal.SIGTERM, _on_signal)

    tamper_enabled = is_git_worktree(repo_root)
    baseline_snap: Optional[Dict[str, Any]] = None
    startup_tamper_failed = False
    if tamper_enabled:
        baseline_snap = git_repo_snapshot(repo_root)
        if baseline_snap is None:
            startup_tamper_failed = True
    tamper_check_label = "enabled" if tamper_enabled else "disabled"

    turns: List[Dict[str, Any]] = []
    history_a: List[Tuple[int, pathlib.Path, str]] = []
    history_b: List[Tuple[int, pathlib.Path, str]] = []

    final_status = "stopped"
    stop_reason = "unknown"
    rounds_completed = 0
    tamper_diff: Optional[str] = None
    start_mono = time.monotonic()

    def remaining_turn_timeout() -> Optional[float]:
        if args.total_timeout <= 0:
            return float(args.timeout)
        rem = float(args.total_timeout) - (time.monotonic() - start_mono)
        if rem <= 0:
            return None
        return min(float(args.timeout), rem)

    def is_total_timeout_exceeded() -> bool:
        return args.total_timeout > 0 and (time.monotonic() - start_mono) >= args.total_timeout

    def check_tamper() -> bool:
        nonlocal tamper_diff, final_status, stop_reason
        if not tamper_enabled or baseline_snap is None:
            return False
        cur = git_repo_snapshot(repo_root)
        if cur is None:
            tamper_diff = "Git tamper snapshot command failed mid-debate."
            final_status = "stopped"
            stop_reason = "tamper_check_failed"
            progress.emit("ALERT: tamper_check_failed (git snapshot command failed)")
            return True
        if cur != baseline_snap:
            tamper_diff = (
                f"--- baseline ---\n{json.dumps(baseline_snap, indent=2, sort_keys=True)}\n"
                f"--- current ---\n{json.dumps(cur, indent=2, sort_keys=True)}"
            )
            final_status = "stopped"
            stop_reason = "repo_modified_during_debate"
            progress.emit("ALERT: repo_modified_during_debate detected; halting!")
            return True
        return False

    def finalize_and_report(exit_code_override: Optional[int] = None) -> int:
        metadata: Dict[str, Any] = {
            "finished_at": now_iso(),
            "repo_root": str(repo_root),
            "debate_dir": str(debate_dir),
            "tamper_check": tamper_check_label,
            "topic": topic.strip(),
            "adapter_a": str(adapter_a),
            "adapter_b": str(adapter_b),
            "name_a": name_a,
            "name_b": name_b,
            "model_a": args.model_a,
            "effort_a": args.effort_a,
            "model_b": args.model_b,
            "effort_b": args.effort_b,
            "lens_a": args.lens_a,
            "lens_b": args.lens_b,
            "max_rounds": args.max_rounds,
            "timeout_sec": args.timeout,
            "total_timeout_sec": args.total_timeout,
            "rounds_completed": rounds_completed,
            "final_status": final_status,
            "stop_reason": stop_reason,
            "tamper_diff": tamper_diff,
            "turns": turns,
        }
        last_a = history_a[-1][2] if history_a else None
        last_b = history_b[-1][2] if history_b else None
        summary_path = write_summary(debate_dir, metadata, last_a, last_b)
        progress.write_status(
            phase="finished" if exit_code_override != 130 else "interrupted",
            current_round=rounds_completed,
            active_agents=[],
            turns_completed=len(turns),
            final_status=final_status,
            stop_reason=stop_reason,
        )
        progress.emit(
            f"Finished: FINAL_STATUS={final_status} STOP_REASON={stop_reason} "
            f"ROUNDS={rounds_completed}/{args.max_rounds}"
        )

        print(f"DEBATE_DIR={debate_dir}")
        print(f"PROGRESS_LOG={debate_dir / 'progress.log'}")
        print(f"TAMPER_CHECK={tamper_check_label}")
        print(f"FINAL_STATUS={final_status}")
        print(f"STOP_REASON={stop_reason}")
        print(f"ROUNDS_COMPLETED={rounds_completed}")
        print(f"SUMMARY_FILE={summary_path}")

        if exit_code_override is not None:
            return exit_code_override
        return 0 if final_status == "converged" or stop_reason == "max_rounds_reached" else 2

    try:
        progress.emit(
            f"DEBATE_DIR={debate_dir} (progress: {debate_dir / 'progress.log'}, "
            f"tamper_check: {tamper_check_label})"
        )
        if startup_tamper_failed:
            tamper_diff = "Git baseline tamper snapshot failed at startup inside a Git worktree."
            final_status = "stopped"
            stop_reason = "tamper_check_failed"
            progress.emit("ALERT: tamper_check_failed at startup; halting before Round 1!")
            return finalize_and_report()
        progress.emit(
            f"[Round 1/{args.max_rounds}] Starting parallel opening: "
            f"a ({name_a}) & b ({name_b})..."
        )
        progress.write_status(
            phase="round_1_parallel",
            current_round=1,
            active_agents=[f"a:{name_a}", f"b:{name_b}"],
            turns_completed=0,
        )

        p_a1 = build_prompt(
            topic=topic,
            repo_root=repo_root,
            debate_dir=debate_dir,
            round_num=1,
            max_rounds=args.max_rounds,
            self_label=name_a,
            partner_label=name_b,
            self_lens=args.lens_a,
            inline_files=inline_files,
            ref_paths=args.ref,
            own_prev_text=None,
            own_prev_label=None,
            partner_prev_text=None,
            partner_prev_label=None,
            older_archive_paths=[],
        )
        p_b1 = build_prompt(
            topic=topic,
            repo_root=repo_root,
            debate_dir=debate_dir,
            round_num=1,
            max_rounds=args.max_rounds,
            self_label=name_b,
            partner_label=name_a,
            self_lens=args.lens_b,
            inline_files=inline_files,
            ref_paths=args.ref,
            own_prev_text=None,
            own_prev_label=None,
            partner_prev_text=None,
            partner_prev_label=None,
            older_archive_paths=[],
        )
        r1_timeout = remaining_turn_timeout()
        if r1_timeout is None:
            final_status = "stopped"
            stop_reason = "total_timeout_reached"
            return finalize_and_report()

        pool = concurrent.futures.ThreadPoolExecutor(max_workers=2)
        try:
            fut_a = pool.submit(
                run_adapter,
                adapter=adapter_a,
                prompt_text=p_a1,
                debate_dir=debate_dir,
                repo_root=repo_root,
                slot="a",
                round_num=1,
                timeout_sec=r1_timeout,
                model_name=args.model_a,
                effort_level=args.effort_a,
            )
            fut_b = pool.submit(
                run_adapter,
                adapter=adapter_b,
                prompt_text=p_b1,
                debate_dir=debate_dir,
                repo_root=repo_root,
                slot="b",
                round_num=1,
                timeout_sec=r1_timeout,
                model_name=args.model_b,
                effort_level=args.effort_b,
            )
            results_r1: Dict[str, Dict[str, Any]] = {}
            future_map = {fut_a: ("a", name_a), fut_b: ("b", name_b)}
            for fut in concurrent.futures.as_completed(future_map):
                slot, label = future_map[fut]
                res = fut.result()
                results_r1[slot] = res
                progress.emit(
                    f"[Round 1/{args.max_rounds}] Done {slot} ({label}): "
                    f"{res['elapsed_sec']}s, Status={res['status']}"
                    + (f" ({res['error']})" if res["error"] else "")
                )
            res_a1 = results_r1["a"]
            res_b1 = results_r1["b"]
        except KeyboardInterrupt:
            _INTERRUPTED.set()
            terminate_all_active_children()
            raise
        finally:
            pool.shutdown(wait=True)

        turns.extend([res_a1, res_b1])
        if res_a1["ok"]:
            history_a.append((1, pathlib.Path(str(res_a1["archive_file"])), str(res_a1["text"])))
        if res_b1["ok"]:
            history_b.append((1, pathlib.Path(str(res_b1["archive_file"])), str(res_b1["text"])))

        if check_tamper():
            pass
        elif (res_a1["timed_out"] or res_b1["timed_out"]) and is_total_timeout_exceeded():
            final_status = "stopped"
            stop_reason = "total_timeout_reached"
        elif not res_a1["ok"] or not res_b1["ok"]:
            final_status = "stopped"
            stop_reason = "adapter_error_round_1"
        elif res_a1["status"] == "STOPPED" or res_b1["status"] == "STOPPED":
            rounds_completed = 1
            final_status = "stopped"
            stop_reason = "agent_requested_stop"
        else:
            rounds_completed = 1
            if args.max_rounds == 1:
                final_status = "stopped"
                stop_reason = "max_rounds_reached"
            else:
                consecutive_converged = 0
                finished = False
                for r in range(2, args.max_rounds + 1):
                    # Turn A(r)
                    t_lim = remaining_turn_timeout()
                    if t_lim is None:
                        final_status = "stopped"
                        stop_reason = "total_timeout_reached"
                        finished = True
                        break
                    progress.emit(f"[Round {r}/{args.max_rounds}] Running a ({name_a})...")
                    progress.write_status(
                        phase=f"round_{r}_a",
                        current_round=r,
                        active_agents=[f"a:{name_a}"],
                        turns_completed=len(turns),
                    )
                    older_a = [p for _, p, _ in history_a[:-1]] + [p for _, p, _ in history_b[:-1]]
                    p_ar = build_prompt(
                        topic=topic,
                        repo_root=repo_root,
                        debate_dir=debate_dir,
                        round_num=r,
                        max_rounds=args.max_rounds,
                        self_label=name_a,
                        partner_label=name_b,
                        self_lens=args.lens_a,
                        inline_files=inline_files,
                        ref_paths=args.ref,
                        own_prev_text=history_a[-1][2],
                        own_prev_label=f"a-v{history_a[-1][0]:02d}.md",
                        partner_prev_text=history_b[-1][2],
                        partner_prev_label=f"b-v{history_b[-1][0]:02d}.md",
                        older_archive_paths=older_a,
                    )
                    res_ar = run_adapter(
                        adapter=adapter_a,
                        prompt_text=p_ar,
                        debate_dir=debate_dir,
                        repo_root=repo_root,
                        slot="a",
                        round_num=r,
                        timeout_sec=t_lim,
                        model_name=args.model_a,
                        effort_level=args.effort_a,
                    )
                    turns.append(res_ar)
                    progress.emit(
                        f"[Round {r}/{args.max_rounds}] Done a ({name_a}): "
                        f"{res_ar['elapsed_sec']}s, Status={res_ar['status']}"
                        + (f" ({res_ar['error']})" if res_ar["error"] else "")
                    )
                    if res_ar["ok"]:
                        history_a.append((r, pathlib.Path(str(res_ar["archive_file"])), str(res_ar["text"])))
                    if check_tamper():
                        finished = True
                        break
                    if not res_ar["ok"]:
                        final_status = "stopped"
                        stop_reason = (
                            "total_timeout_reached"
                            if res_ar["timed_out"] and is_total_timeout_exceeded()
                            else f"adapter_error_a_round_{r}"
                        )
                        finished = True
                        break
                    if res_ar["status"] == "STOPPED":
                        final_status = "stopped"
                        stop_reason = f"agent_a_requested_stop_round_{r}"
                        finished = True
                        break
                    consecutive_converged = (
                        consecutive_converged + 1 if res_ar["status"] == "CONVERGED" else 0
                    )
                    if consecutive_converged >= 2:
                        rounds_completed = r
                        final_status = "converged"
                        stop_reason = "two_consecutive_converged_turns"
                        finished = True
                        break

                    # Turn B(r)
                    t_lim = remaining_turn_timeout()
                    if t_lim is None:
                        final_status = "stopped"
                        stop_reason = "total_timeout_reached"
                        finished = True
                        break
                    progress.emit(f"[Round {r}/{args.max_rounds}] Running b ({name_b})...")
                    progress.write_status(
                        phase=f"round_{r}_b",
                        current_round=r,
                        active_agents=[f"b:{name_b}"],
                        turns_completed=len(turns),
                    )
                    older_b = [p for _, p, _ in history_a[:-1]] + [p for _, p, _ in history_b[:-1]]
                    p_br = build_prompt(
                        topic=topic,
                        repo_root=repo_root,
                        debate_dir=debate_dir,
                        round_num=r,
                        max_rounds=args.max_rounds,
                        self_label=name_b,
                        partner_label=name_a,
                        self_lens=args.lens_b,
                        inline_files=inline_files,
                        ref_paths=args.ref,
                        own_prev_text=history_b[-1][2],
                        own_prev_label=f"b-v{history_b[-1][0]:02d}.md",
                        partner_prev_text=history_a[-1][2],
                        partner_prev_label=f"a-v{history_a[-1][0]:02d}.md",
                        older_archive_paths=older_b,
                    )
                    res_br = run_adapter(
                        adapter=adapter_b,
                        prompt_text=p_br,
                        debate_dir=debate_dir,
                        repo_root=repo_root,
                        slot="b",
                        round_num=r,
                        timeout_sec=t_lim,
                        model_name=args.model_b,
                        effort_level=args.effort_b,
                    )
                    turns.append(res_br)
                    progress.emit(
                        f"[Round {r}/{args.max_rounds}] Done b ({name_b}): "
                        f"{res_br['elapsed_sec']}s, Status={res_br['status']}"
                        + (f" ({res_br['error']})" if res_br["error"] else "")
                    )
                    if res_br["ok"]:
                        history_b.append((r, pathlib.Path(str(res_br["archive_file"])), str(res_br["text"])))
                    if check_tamper():
                        finished = True
                        break
                    if not res_br["ok"]:
                        final_status = "stopped"
                        stop_reason = (
                            "total_timeout_reached"
                            if res_br["timed_out"] and is_total_timeout_exceeded()
                            else f"adapter_error_b_round_{r}"
                        )
                        finished = True
                        break
                    if res_br["status"] == "STOPPED":
                        final_status = "stopped"
                        stop_reason = f"agent_b_requested_stop_round_{r}"
                        finished = True
                        break
                    rounds_completed = r
                    consecutive_converged = (
                        consecutive_converged + 1 if res_br["status"] == "CONVERGED" else 0
                    )
                    if consecutive_converged >= 2:
                        final_status = "converged"
                        stop_reason = "two_consecutive_converged_turns"
                        finished = True
                        break

                if not finished:
                    final_status = "stopped"
                    stop_reason = "max_rounds_reached"

        return finalize_and_report()
    except KeyboardInterrupt:
        _INTERRUPTED.set()
        progress.emit("Interrupted (SIGINT/SIGTERM); terminating active child process groups...")
        terminate_all_active_children()
        final_status = "stopped"
        stop_reason = "interrupted"
        return finalize_and_report(exit_code_override=130)
    finally:
        signal.signal(signal.SIGTERM, prev_sigterm)


if __name__ == "__main__":
    raise SystemExit(main())
