#!/usr/bin/env python3
"""PreToolUse and Stop hook: warn when the review log lacks its gates.

Reads the hook payload on stdin. When the tool call opens a pull request (a Bash `gh pr create`, a
Bash `gh api` POST to `repos/<owner>/<repo>/pulls`, a `gh api graphql` `createPullRequest` mutation,
or an MCP `create_pull_request` tool), it reads `.review_log.jsonl` in the
log folder (`log_paths.py`: the checkout's root, or the main checkout's under `run_logs: main-checkout`)
and prints hookSpecificOutput.additionalContext with:

  1. a warning when no CODE_REVIEW entry was logged since the branch head's last commit that changes
     anything but the two logs and `.gitattributes` (#73). Entries carry no commit id, so time decides;
     a commit of the logs alone doesn't make a review stale. Any verdict and any item counts: it checks
     that a review ran, not what it found.
  2. a warning when that CODE_REVIEW entry records the item as Medium or High risk and the log has no
     round-1 SURVIVABILITY entry for the item (#109, #161). The class is read from the entry, never guessed.
  3. a warning for each must-not-change test a CHECKPOINT_REVIEW entry recorded (`mnc_tests`, #144) whose file a
     commit on this branch changed after the entry, when no entry logged after the newest such commit gives a
     reason for it (`mnc_changes`). A test id is `path` or `path::name`; the file is what is compared, and a reason
     may name either. Commit times are committer dates, so a rebase re-dates the branch's commits. An error in this
     check drops only this check's warnings.

At `PreToolUse` it is advisory: it never blocks. Always exits 0. Silent for any other command, outside a git
repository, with no log, and when the class is unknown. A command is matched where one starts (a line,
or after `;`, `&`, `|`, `(` or a backtick), so the words inside a commit message or an `echo` don't
count; a heredoc line that starts with `gh pr create` does, and so does a `;` inside a quoted string
followed by it. `env`, `time` and `command` are looked through, but not with flags (`env -i`,
`time -p`); other wrappers (`sudo`, `nohup`, `bash -c`, `xargs`) aren't, nor is a VAR=value with an
unquoted space in it (`GH_TOKEN=$(cat t)`) or a GraphQL query read from a file (`-F query=@create.graphql`).
A GraphQL mutation is read to the end of the command text, so `gh api graphql ...; echo
createPullRequest` warns. `gh pr create --help` warns too: a stray warning costs less than missing a
PR whose title mentions `--help`. The log's schema is in ../SKILL.md (the recording-runs skill).
Standard library only.

At `Stop` (the main agent's turn end, #109) it checks the survivability half only (any round counts there, and
the must-not-change check doesn't run), and only after an APPROVED review: when the condition holds it prints a `block` decision once per item per session, so
Claude continues one turn with the reason. Silent when `stop_hook_active` is set (no loop), when the
last 2 MB of the transcript already hold the reason's first line for the item, and on any error.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LOG = ".review_log.jsonl"
LOGS = (LOG, ".run_records.jsonl")
GATED = ("medium", "high")

# Where a command begins: a line or a separator, then any VAR=value, `env`, `time` or `command`, and gh by any path.
# A VAR=value stops at a separator, so a long command with no spaces can't make the scan quadratic.
# A value is any run of unquoted and quoted pieces, each quoted piece read to its closing quote, and a backslash
# escapes the next character outside single quotes (unrolled, so still linear). A quoted piece over a line isn't read.
VALUE_PART = r"(?:[^\s;&|(`'\"\\]|\\.)*"
START = (r"(?:^|[;&|(`])[ \t]*(?:[A-Za-z_][A-Za-z0-9_]*=" + VALUE_PART
         + r"(?:(?:'[^'\n]*'|\"(?:[^\"\\\n]|\\.)*\")" + VALUE_PART + r")*[ \t]+"
         r"|(?:env|time|command)[ \t]+)*"
         r"(?:[^\s;&|()`'\"]*/)?gh[ \t]+")
PR_CREATE = re.compile(START + r"pr[ \t]+(?:create|new)\b", re.M)
GH_API = re.compile(START + r"api\b([^;&|\n]*)", re.M)
# A GraphQL mutation's query often spans lines, so it is read to the end of the command text.
GRAPHQL_CREATE = re.compile(START + r"""api[ \t]+['"]?graphql\b[\s\S]*?\bcreatePullRequest\b""", re.M)
ITEM = re.compile(r"[\w.#/-]{1,80}")  # an item id quoted back to the model; anything else is left out
TEST_ID = re.compile(r"[\w.#/:\[\]-]{1,200}")  # a test id or path quoted back, on the same terms
PULLS = re.compile(r"""(?:^|\s)['"]?/?repos/[^\s'"]+/pulls/?['"]?(?=\s|$)""")
METHOD = re.compile(r"""(?:-X[ \t=]*|--method(?:[ \t]+|=))['"]?([A-Za-z]+)""")
FIELDS = re.compile(r"(?:^|\s)(?:-[fF]|--field|--raw-field|--input)(?=\s|=)")
MCP_CREATE = re.compile(r"^mcp__.+__create_pull_request$")
STOP_TIMEOUT = 5          # seconds per git call at Stop (A7)
TAIL = 2 * 1024 * 1024    # bytes of transcript searched for the marker (A5)


def opens_pr(payload: dict) -> bool:
    tool = payload.get("tool_name")
    if isinstance(tool, str) and MCP_CREATE.match(tool):
        return True
    if tool != "Bash":
        return False
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str):
        return False
    if PR_CREATE.search(command) or GRAPHQL_CREATE.search(command):
        return True
    for match in GH_API.finditer(command):
        args = match.group(1)
        if not PULLS.search(args):
            continue
        method = METHOD.search(args)
        # gh api sends GET unless told otherwise, and POST once it has fields to send.
        if (method.group(1).upper() if method else ("POST" if FIELDS.search(args) else "GET")) == "POST":
            return True
    return False


def git(root: str, *args: str, timeout: float = 10) -> str:
    result = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=timeout)
    return result.stdout.strip() if result.returncode == 0 else ""


def when(text: object) -> datetime | None:
    if not isinstance(text, str):
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def entries(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def head(root: str, timeout: float) -> tuple[str, str, datetime] | None:
    """The branch head's last commit outside LOGS: (short sha, ISO time, parsed time), or None."""
    found = git(root, "log", "-1", "--format=%h %cI", "--", ".",
                *(f":(exclude){name}" for name in (*LOGS, ".gitattributes")), timeout=timeout)
    if not found:
        return None
    sha, stamp = found.split(" ", 1)
    since = when(stamp)
    return None if since is None else (sha, stamp, since)


def reviews_since(log: list[dict], since: datetime) -> list[dict]:
    """CODE_REVIEW entries whose ts parses and is at or after `since`, in log order."""
    return [e for e in log
            if e.get("phase") == "CODE_REVIEW" and (logged := when(e.get("ts"))) is not None and logged >= since]


def survivability_gap(log: list[dict], reviews: list[dict], *, approved_only: bool = False,
                      round_one: bool = False) -> tuple[str, str] | None:
    """(item, risk) when the last review's item_id is a string, its class Medium or High (and its verdict APPROVED,
    if asked), and no SURVIVABILITY entry (a round-1 one, if asked) has its item. Callers pass a non-empty
    `reviews`."""
    last = reviews[-1]
    item, risk = last.get("item_id"), last.get("risk_class")
    if risk not in GATED or not isinstance(item, str):
        return None
    if approved_only and last.get("verdict") != "APPROVED":
        return None
    if any(e.get("phase") == "SURVIVABILITY" and e.get("item_id") == item and (not round_one or e.get("round") == 1)
           for e in log):
        return None
    return item, risk


def shown(item: str, quote: str = "") -> str:
    return f"{quote}{item}{quote}" if ITEM.fullmatch(item) else "this item"  # the log is repository text, not ours


def named(item: str) -> str:
    return shown(item, "`")


def gap_text(item: str, risk: str) -> str:
    return (f"`{LOG}` records {named(item)} as {risk.title()} risk in its last `CODE_REVIEW` entry, and has no "
            "`SURVIVABILITY` entry for it. Medium and High work runs `resistance-engine:survivability` before it ships")


def log_path(root: str, timeout: float | None = None) -> Path:
    from log_paths import folder_for  # inside the fail-open path (R6)
    return folder_for(Path(root), timeout=timeout)[0] / LOG


def test_file(test_id: str) -> str:
    return test_id.split("::", 1)[0].strip()


def branch_changes(root: str, path: str, base: str | None) -> list[datetime]:
    """Commit times of the commits on this branch (since `base`, when there is one) that change `path`."""
    span = ["HEAD"] if base is None else ["HEAD", "--not", base]
    out = git(root, "log", "--format=%cI", *span, "--", path)
    return [moment for line in out.splitlines() if (moment := when(line.strip())) is not None]


def mnc_warnings(root: str, log: list[dict]) -> list[str]:
    """Must-not-change tests recorded at a checkpoint and changed afterwards on this branch with no logged reason."""
    from log_paths import default_branch  # inside the fail-open path (R6)
    base = default_branch(Path(root), 10)
    if base is not None and git(root, "rev-parse", "--abbrev-ref", "HEAD") == base:
        return []
    if base is not None and git(root, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{base}"):
        base = f"origin/{base}"  # what was merged, even when the local branch is stale or absent
    found, seen, changes = [], set(), {}
    for entry in log:
        recorded = when(entry.get("ts"))
        tests = entry.get("mnc_tests")
        if entry.get("phase") != "CHECKPOINT_REVIEW" or recorded is None or not isinstance(tests, list):
            continue
        for test in tests:
            if not isinstance(test, str) or not (path := test_file(test)) or path in seen:
                continue
            if path not in changes:
                changes[path] = branch_changes(root, path, base)
            changed = [moment for moment in changes[path] if moment > recorded]
            if not changed:
                continue
            latest = max(changed)  # a reason explains the changes before it, not ones made after it
            explained = any(
                (logged := when(other.get("ts"))) is not None and logged >= latest
                and isinstance(other.get("mnc_changes"), list)
                and any(isinstance(c, dict) and isinstance(c.get("test"), str) and test_file(c["test"]) == path
                        for c in other["mnc_changes"])
                for other in log)
            if explained:
                continue
            seen.add(path)
            name = f"`{test}`" if TEST_ID.fullmatch(test) else "a test"
            found.append(f"resistance-engine: {name} is a must-not-change test recorded at a checkpoint, and a "
                         "later commit on this branch changes its file with no reason logged since. Undo the change, "
                         "or give the reason to a code review (`{RECORDED_REASONS}` in `resistance-engine:"
                         "reviewing-code`) and log it on that review's entry with `--mnc-change \"<test> | "
                         "<reason>\"`.")
    return found


def warnings(cwd: str) -> list[str]:
    root = git(cwd, "rev-parse", "--show-toplevel")
    if not root or not (path := log_path(root, 10)).is_file():
        return []
    found = head(root, 10)
    if found is None:
        return []
    sha, stamp, since = found
    log = entries(path)
    try:
        found_mnc = mnc_warnings(root, log)
    except Exception:  # the newer check must never cost the older warnings (code review, #144)
        found_mnc = []
    reviews = reviews_since(log, since)
    if not reviews:
        return found_mnc + [f"resistance-engine: this opens a pull request, but `{LOG}` has no `CODE_REVIEW` entry logged "
                f"since the branch's last commit ({sha}, {stamp}). Every change gets code review "
                "(`resistance-engine:reviewing-code`): run and log it before the PR opens, or say in the PR "
                "why it didn't run."]
    gap = survivability_gap(log, reviews, round_one=True)
    if gap is None:
        return found_mnc
    return found_mnc + [f"resistance-engine: {gap_text(*gap)}: run and log it, or say in the PR why it didn't run."]


def warned(transcript: object, marker: str) -> bool:
    """Whether the transcript's last TAIL bytes hold the marker (raw UTF-8, as Claude Code writes it)."""
    if not isinstance(transcript, str) or not transcript:
        return False
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            return marker.encode("utf-8") in f.read()
    except OSError:
        return False


def stop_reason(payload: dict) -> str | None:
    if payload.get("stop_hook_active"):  # any truthy value: a malformed flag errs toward silence, never a loop (A2)
        return None
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else "."
    root = git(cwd, "rev-parse", "--show-toplevel", timeout=STOP_TIMEOUT)
    if not root or not (path := log_path(root, STOP_TIMEOUT)).is_file():
        return None
    found = head(root, STOP_TIMEOUT)
    if found is None:
        return None
    log = entries(path)
    reviews = reviews_since(log, found[2])
    gap = survivability_gap(log, reviews, approved_only=True) if reviews else None
    if gap is None:
        return None
    item, risk = gap
    marker = f"resistance-engine: survivability check ({shown(item)})"
    if warned(payload.get("transcript_path"), marker):
        return None
    return (f"{marker}\n{gap_text(item, risk)}. If this run is at plan end (the plan's last task is done, or the "
            "work is ready to ship), run and log it now. Otherwise don't start it: tell the user in one line that "
            f"survivability hasn't run for {named(item)}, and stop.")


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict):
            return 0
        if payload.get("hook_event_name") == "Stop":
            reason = stop_reason(payload)
            if reason:
                print(json.dumps({"decision": "block", "reason": reason}))
            return 0
        if not opens_pr(payload):
            return 0
        cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else "."
        found = warnings(cwd)
        if found:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                     "additionalContext": "\n".join(found)}}))
    except Exception as err:  # a broken check must never block a PR or a turn end
        print(f"resistance-engine pr-gate-check: {type(err).__name__}: {err}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
