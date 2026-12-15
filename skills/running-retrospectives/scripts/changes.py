#!/usr/bin/env python3
"""Find finished changes with no retrospective, and record a change's report as a git note (#93).

  changes.py fetch
  changes.py pending [--since <rev>] [--max N] [--extra <base>...<head>]...   (--max default: `retro_pending_max`, else 5)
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
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from collections.abc import Callable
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
    group = network and hasattr(os, "killpg")
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                          errors="replace", env=env, start_new_session=group) as proc:
        try:
            out, err = proc.communicate(timeout=timeout)
        except BaseException as error:
            # A timed-out or interrupted transport (ssh, a remote helper) is killed with git, not left running.
            # wait(), not communicate(): a detached process still holding the pipes must not hold this call.
            # A local git is left to finish, so it never dies holding a ref lock.
            if network:
                if group:
                    os.killpg(proc.pid, signal.SIGKILL)
                proc.kill()
            proc.wait()
            if isinstance(error, subprocess.TimeoutExpired):
                return subprocess.CompletedProcess(command, 1, "", f"changes: git {args[0]} timed out")
            raise
    return subprocess.CompletedProcess(command, proc.returncode, out, err)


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
    if marked is None:
        return fail(2, "changes: the report's first line is not a retrospective marker")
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
        if copy is None:
            return fail(2, f"changes: cannot read {report}")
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


def has_origin(root: Path) -> bool:
    return "origin" in (gather.git(root, "remote") or "").split()


def note_blobs(root: Path, ref: str) -> dict[str, str]:
    """Each noted object under refs/notes/<ref> and its note blob; empty when the ref doesn't exist."""
    listing = gather.git(root, "notes", "--ref", ref, "list") or ""
    return {fields[1]: fields[0] for fields in (row.split() for row in listing.splitlines()) if len(fields) == 2}


def fetch_notes(root: Path) -> int:
    """Fetch origin's default branch and retrospective notes, and merge the notes in; origin's note wins (D2, B7)."""
    if not has_origin(root):
        print("changes: no origin; nothing fetched")
        return 0
    default = default_branch(root)
    if default is None:
        return fail(2, "changes: no default branch (origin/HEAD, main or master)")
    result = run(root, "fetch", "--quiet", "origin", f"+refs/heads/{default}:refs/remotes/origin/{default}",
                 network=True)
    if result.returncode != 0:
        return fail(1, *result.stderr.splitlines())
    result = run(root, "ls-remote", "origin", NOTES, network=True)
    if result.returncode != 0:
        return fail(1, *result.stderr.splitlines())
    if not result.stdout.strip():
        print(f"changes: fetched {default}; origin has no retrospective notes yet")
        return 0
    result = run(root, "fetch", "--quiet", "origin", f"+{NOTES}:{ORIGIN_NOTES}", network=True)
    if result.returncode != 0:
        return fail(1, *result.stderr.splitlines())
    # B7: every note this clone held that the merge replaced or removed is named, with its blob.
    ours = note_blobs(root, "retrospectives")
    result = run(root, "notes", "--ref", "retrospectives", "merge", "-s", "theirs", ORIGIN_NOTES)
    if result.returncode != 0:
        return fail(1, *result.stderr.splitlines())
    after = note_blobs(root, "retrospectives")
    for obj in sorted(ours):
        if obj not in after:
            print(f"changes: origin removed the retrospective on {obj}; this clone's was dropped "
                  f"(git cat-file -p {ours[obj]})")
        elif after[obj] != ours[obj]:
            print(f"changes: kept origin's retrospective on {obj}; this clone's was dropped "
                  f"(git cat-file -p {ours[obj]})")
    print(f"changes: fetched {default} and the retrospective notes")
    return 0


def push_notes(root: Path) -> int:
    """Push the retrospective notes, never forced; a rejected push fetches and merges once, then pushes again."""
    if not has_origin(root):
        print("changes: no origin; nothing pushed")
        return 0
    if gather.git(root, "rev-parse", "--verify", "--quiet", NOTES) is None:
        print("changes: no retrospective notes; nothing to push")
        return 0
    push = ("push", "--quiet", "origin", f"{NOTES}:{NOTES}")
    result = run(root, *push, network=True)
    if result.returncode != 0 and "[rejected]" in result.stderr:
        code = fetch_notes(root)
        if code != 0:
            return 1
        result = run(root, *push, network=True)
    if result.returncode != 0:
        return fail(1, *result.stderr.splitlines(),
                    "changes: the push failed; the notes stay local and the next run pushes them")
    print("changes: pushed the retrospective notes")
    return 0


def walked_ref(root: Path, default: str) -> str | None:
    """origin's copy of the default branch when there is an origin, else the local branch; None when it's missing."""
    if has_origin(root):
        ref = f"refs/remotes/origin/{default}"
        if gather.git(root, "rev-parse", "--verify", "--quiet", ref) is None:
            return None
        return ref
    return f"refs/heads/{default}"


def first_parent_line(root: Path, walked: str) -> tuple[list[str], dict[str, set[str]]] | int:
    """The walked ref's first-parent commits, oldest first, and each one's changed files, from one git log (B9)."""
    result = run(root, "log", "--first-parent", "--diff-merges=first-parent", "--root", "--name-only",
                 "--no-show-signature", "--no-renames", "--format=%x00%H", "--reverse", walked, "--")
    if result.returncode != 0:
        return fail(1, *result.stderr.splitlines())
    line, files = [], {}
    for chunk in result.stdout.split("\x00"):
        if not chunk.strip():
            continue
        sha, *names = chunk.split("\n")
        line.append(sha)
        files[sha] = {name for name in names if name}
    return line, files


def is_marker_line(text: str) -> bool:
    try:
        value = json.loads(text)
    except ValueError:
        return False
    return isinstance(value, dict) and gather.is_marker(value)


def pending(root: Path, since: str | None, max_text: str | None, extras: list[str]) -> int:
    if max_text is None:
        cap, problem = gather.positive_int_setting(root, "retro_pending_max", 5)
        if problem:
            return fail(2, f"changes: {problem}")
    else:
        try:
            cap = int(max_text)
        except ValueError:
            cap = 0
        if cap < 1:
            return fail(2, "changes: --max must be a whole number of at least 1")
    for extra in extras:
        if not PAIR.fullmatch(extra):
            return fail(2, f"changes: {extra} is not a full commit id or a <base>...<head> pair of them")
    if gather.run_logs_mode(root)[0] == "main-checkout":
        return fail(2, "changes: run_logs is main-checkout, so changes hold no logs; pending can't read them")
    if gather.git(root, "rev-parse", "--is-shallow-repository") == "true":
        return fail(2, "changes: this is a shallow clone, so older changes and their notes can't be read; "
                       "run git fetch --unshallow")
    default = default_branch(root)
    if default is None:
        return fail(2, "changes: no default branch (origin/HEAD, main or master)")
    walked = walked_ref(root, default)
    if walked is None:
        return fail(2, f"changes: refs/remotes/origin/{default} is missing; run changes.py fetch first")
    walk = first_parent_line(root, walked)
    if isinstance(walk, int):
        return walk
    line, files = walk
    noted = set(note_blobs(root, "retrospectives"))

    counted: dict[str, tuple[int, list[str], list[str]]] = {}

    def log_lines(spec: str) -> tuple[int, list[str], list[str]]:
        """The change's added log lines: (count, .run_records.jsonl's, .review_log.jsonl's), memoised."""
        if spec in files and not files[spec] & set(LOGS):
            return 0, [], []
        if spec not in counted:
            span = gather.change_range(root, spec)
            runs = gather.changed_lines(root, span["base"], span["head"], LOGS[0])[0]
            reviews = gather.changed_lines(root, span["base"], span["head"], LOGS[1])[0]
            counted[spec] = (len(runs) + len(reviews), runs, reviews)
        return counted[spec]

    def marker_only(sha: str) -> bool:
        """B6: only the two logs changed, at least one line added, no review line, every run line a marker."""
        if not files[sha] or not files[sha] <= set(LOGS):
            return False
        count, runs, reviews = log_lines(sha)
        return count > 0 and not reviews and all(is_marker_line(text) for text in runs)

    def candidates(start: int) -> list[str]:
        return [sha for sha in line[start:] if sha not in noted and not marker_only(sha)]

    try:
        start, code = start_index(root, since, walked, line, noted, log_lines, candidates)
        if code is not None:
            return code
        entries = [] if start is None else [{"change": sha, "target": sha} for sha in candidates(start)]
        for extra in extras:
            head = PAIR.fullmatch(extra).group(2)
            if head in noted or any(entry["target"] == head for entry in entries):
                continue
            span = gather.change_range(root, extra)
            entries.append({"change": f"{span['base']}...{span['head']}", "target": span["head"]})
        shown = entries[:cap]
        for entry in shown:
            entry["log_lines"] = log_lines(entry["change"])[0]
    except gather.ChangeError as error:
        return fail(2, str(error))
    print(json.dumps({"changes": shown, "remaining": max(0, len(entries) - cap),
                      "start": None if start is None else line[start], "walked": walked}))
    return 0


def start_index(root: Path, since: str | None, walked: str, line: list[str], noted: set[str],
                log_lines: Callable[[str], tuple[int, list[str], list[str]]],
                candidates: Callable[[int], list[str]]) -> tuple[int | None, int | None]:
    """Where the list starts, as (index into line, None), or (None, exit code) after the message.

    --since when given (B4); else the oldest noted commit (D6); else, on the first run, an exit asking for a
    start point (D4), or (None, None) when no commit adds log lines and there is nothing to select."""
    if since is not None:
        sha = gather.git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{since}^{{commit}}")
        if sha is None:
            return None, fail(2, f"changes: unknown commit {since}")
        if sha not in line:
            return None, fail(2, f"changes: {since} is not on {walked}'s first-parent line")
        return line.index(sha), None
    for index, sha in enumerate(line):
        if sha in noted:
            return index, None
    first = next((index for index, sha in enumerate(line) if log_lines(sha)[0] > 0), None)
    if first is None:
        return None, None
    return None, fail(2, f"changes: no retrospective is recorded on {walked}'s first-parent line yet. The first "
                         f"change with log lines is {line[first]}, with {len(candidates(first))} candidates from "
                         "it; pass --since <rev> to choose where to start (D4)")


def parser_for() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Find finished changes with no retrospective, and record one.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", allow_abbrev=False, help="fetch origin's default branch and retrospective notes")
    pending = commands.add_parser("pending", allow_abbrev=False, help="list finished changes with no note")
    pending.add_argument("--since", help="the first commit to list (needed on the first run)")
    pending.add_argument("--max", default=None, help="the most changes to list (default: retro_pending_max, else 5)")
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
    if args.command == "pending":
        return pending(root, args.since, args.max, args.extra)
    if args.command == "fetch":
        return fetch_notes(root)
    return push_notes(root)


if __name__ == "__main__":
    # SIGTERM becomes SystemExit, so run() kills a network git's process group on the way out.
    signal.signal(signal.SIGTERM, lambda signum, _frame: sys.exit(128 + signum))
    sys.exit(main())
