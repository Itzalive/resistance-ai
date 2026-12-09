#!/usr/bin/env python3
"""Find finished changes with no retrospective, and record a change's report as a git note (#93).

  changes.py fetch
  changes.py pending [--since <rev>] [--max N] [--extra <base>...<head>]...
  changes.py record <change> --report FILE
  changes.py show <change>
  changes.py push

A change is a full commit id (40 or 64 hex digits) or a <base>...<head> pair of them; its note sits on the
commit (for a pair, on <head>) under refs/notes/retrospectives.

  fetch    fetch origin's default branch and its retrospective notes, and merge the notes into this clone's
  pending  list the finished changes on the default branch (and --extra pairs) that have no note, as JSON
  record   check a report with summary.py and that its marker names <change>, then add it as the change's
           note; an existing note is never overwritten. --report - is not accepted: pass a file
  show     print the change's note after checking it as record does
  push     push the retrospective notes to origin

Exit codes: 0 done (also fetch and push with no origin, and push with no local notes); 1 a git write refused or
failed (an existing note, a failed fetch or push, a failed git log); 2 the routine can't go on as asked (a bad
id, --max or --since, --report -, a report summary.py rejects, no default branch, run_logs main-checkout, a
shallow clone, origin's default branch not fetched, the first run with no --since). Every message starts
`changes:`, apart from summary.py's and gather.py's lines, which are passed through as they are.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gather  # noqa: E402

NOTES = "refs/notes/retrospectives"
ORIGIN_NOTES = "refs/notes/origin-retrospectives"
LOGS = (".run_records.jsonl", ".review_log.jsonl")
FULL = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
PAIR = re.compile(rf"({FULL.pattern})\.\.\.({FULL.pattern})")
SUMMARY = Path(__file__).resolve().parent / "summary.py"
# The marker line as summary.py reads it; matched here rather than importing summary.
MARKER = re.compile(r"<!-- resistance-engine:retrospective change=(\S+) -->")
NETWORK_TIMEOUT = 120


def fail(code: int, *lines: str) -> int:
    for line in lines:
        print(line, file=sys.stderr)
    return code


# A copy of recording-runs/scripts/log_paths.py's default_branch; test_its_default_branch_matches_log_paths
# holds them equal: edit both together.
def default_branch(root: Path, timeout: float | None = None) -> str | None:
    """The default branch (#82 rule 3): the one origin/HEAD names, else main when it exists, else master, else None."""
    remote_head = gather.git(root, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD", timeout=timeout)
    if remote_head:
        return remote_head.removeprefix("origin/")
    for name in ("main", "master"):
        if gather.git(root, "rev-parse", "-q", "--verify", f"refs/heads/{name}", timeout=timeout) is not None:
            return name
    return None


def run(root: Path, *args: str, network: bool = False) -> subprocess.CompletedProcess:
    """git -C root args, with stdout and stderr captured as text; network calls never prompt and time out."""
    env, timeout = None, None
    if network:
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        if ("GIT_SSH_COMMAND" not in os.environ and "GIT_SSH" not in os.environ
                and not gather.git(root, "config", "core.sshCommand")):
            env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
        timeout = NETWORK_TIMEOUT
    command = ["git", "-C", str(root), *args]
    try:
        return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 1, "", f"changes: git {args[0]} timed out")


def target_of(change: str) -> str | None:
    """The commit a change's note sits on: the id itself, or a pair's head; None when it isn't full ids."""
    if FULL.fullmatch(change):
        return change
    pair = PAIR.fullmatch(change)
    return pair.group(2) if pair else None


def full_ids(root: Path, change: str) -> int | None:
    """None when change is full ids of commits in this repository, else the exit code after the message."""
    if target_of(change) is None:
        return fail(2, f"changes: {change} is not a full commit id or a <base>...<head> pair of them")
    for rev in change.split("..."):
        if gather.git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}") is None:
            return fail(2, f"changes: unknown commit {rev}")
    return None


def check_report(text_path: Path | str, change: str) -> int | None:
    """None when summary.py accepts the report and its marker names change, else the exit code."""
    result = subprocess.run([sys.executable, str(SUMMARY), "--", str(text_path)], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0:
        return fail(2, *result.stderr.splitlines())
    with open(text_path, "rb") as f:
        first = f.readline().decode("utf-8", errors="replace").rstrip("\n").removesuffix("\r")
    marker = MARKER.fullmatch(first)
    marked = marker.group(1) if marker else None
    if marked != change:
        return fail(2, f"changes: the report is for {marked}, not {change}")
    return None


def note_text(root: Path, target: str) -> str | None:
    return gather.git_utf8(root, "notes", "--ref", "retrospectives", "show", target)


def private_copy(data: bytes) -> str:
    """A temporary file outside the repository holding data; the caller removes it."""
    fd, path = tempfile.mkstemp(prefix="retrospective-", suffix=".md")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def record(root: Path, change: str, report: str) -> int:
    code = full_ids(root, change)
    if code is not None:
        return code
    if report == "-":
        return fail(2, "changes: --report - is not accepted; pass a file")
    target = target_of(change)
    try:
        data = Path(report).read_bytes()
    except OSError:
        data = None
    # The note is written from the checked copy, so the report can't change between the check and the write.
    copy = private_copy(data) if data is not None else None
    try:
        code = check_report(copy or report, change)
        if code is not None:
            return code
        if note_text(root, target) is not None:
            return fail(1, f"changes: {target} already has a retrospective note; not overwritten")
        result = run(root, "notes", "--ref", "retrospectives", "add", "-F", copy, target)
        if result.returncode != 0:
            return fail(1, *result.stderr.splitlines())
    finally:
        if copy:
            os.unlink(copy)
    print(f"recorded retrospective {change} on {target}")
    return 0


def show(root: Path, change: str) -> int:
    code = full_ids(root, change)
    if code is not None:
        return code
    target = target_of(change)
    text = note_text(root, target)
    if text is None:
        return fail(1, f"changes: no retrospective recorded on {target}")
    copy = private_copy(text.encode("utf-8"))
    try:
        code = check_report(copy, change)
    finally:
        os.unlink(copy)
    if code is not None:
        return code
    print(text, end="")
    return 0


def parser_for() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Find finished changes with no retrospective, and record one.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", allow_abbrev=False, help="fetch origin's default branch and retrospective notes")
    pending = commands.add_parser("pending", allow_abbrev=False, help="list finished changes with no note")
    pending.add_argument("--since", help="the first commit to list (needed on the first run)")
    pending.add_argument("--max", default="5", help="the most changes to list (default 5)")
    pending.add_argument("--extra", action="append", default=[], help="a <base>...<head> pair to list too")
    recorder = commands.add_parser("record", allow_abbrev=False, help="add a checked report as a change's note")
    recorder.add_argument("change", nargs="?", help="a full commit id or a <base>...<head> pair of them")
    recorder.add_argument("--report", required=True, help="the report file")
    shower = commands.add_parser("show", allow_abbrev=False, help="print a change's checked note")
    shower.add_argument("change", nargs="?", help="a full commit id or a <base>...<head> pair of them")
    commands.add_parser("push", allow_abbrev=False, help="push the retrospective notes to origin")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = parser_for()
    args, extras = parser.parse_known_args(argv)
    if args.command in ("record", "show") and args.change is None:
        # A change that starts with "-" (--upload-pack=x) is left over by argparse; it still gets the id check.
        dashed = next((extra for extra in extras if extra.startswith("-")), None)
        if dashed is not None:
            extras.remove(dashed)
            args.change = dashed
    if extras:
        parser.error(f"unrecognized arguments: {' '.join(extras)}")
    if args.command in ("record", "show") and args.change is None:
        parser.error(f"{args.command} needs a change")

    root = gather.checkout_root(Path.cwd())
    if root is None:
        return fail(2, "changes: needs a git repository")
    if args.command == "record":
        return record(root, args.change, args.report)
    if args.command == "show":
        return show(root, args.change)
    return fail(2, "changes: not implemented yet")


if __name__ == "__main__":
    sys.exit(main())
