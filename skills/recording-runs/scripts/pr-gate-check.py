#!/usr/bin/env python3
"""PreToolUse hook: before a pull request opens, warn when the review log lacks its gates.

Reads the hook payload on stdin. When the tool call opens a pull request (a Bash `gh pr create`, a
Bash `gh api` POST to `repos/<owner>/<repo>/pulls`, a `gh api graphql` `createPullRequest` mutation,
or an MCP `create_pull_request` tool), it reads `.review_log.jsonl` at the root of the checkout it
runs in and prints hookSpecificOutput.additionalContext with:

  1. a warning when no CODE_REVIEW entry was logged since the branch head's last commit that changes
     anything but the two logs (#73). Entries carry no commit id, so time decides; a commit of the
     logs alone doesn't make a review stale. Any verdict and any item counts: it checks that a review
     ran, not what it found.
  2. a warning when that CODE_REVIEW entry records the item as Medium or High risk and the log has no
     SURVIVABILITY entry for the item (#109). The class is read from the entry, never guessed.

Advisory only: it never blocks and always exits 0. Silent for any other command, outside a git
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
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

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
PULLS = re.compile(r"""(?:^|\s)['"]?/?repos/[^\s'"]+/pulls/?['"]?(?=\s|$)""")
METHOD = re.compile(r"""(?:-X[ \t=]*|--method(?:[ \t]+|=))['"]?([A-Za-z]+)""")
FIELDS = re.compile(r"(?:^|\s)(?:-[fF]|--field|--raw-field|--input)(?=\s|=)")
MCP_CREATE = re.compile(r"^mcp__.+__create_pull_request$")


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
    found = git(root, "log", "-1", "--format=%h %cI", "--", ".", *(f":(exclude){name}" for name in LOGS),
                timeout=timeout)
    if not found:
        return None
    sha, stamp = found.split(" ", 1)
    since = when(stamp)
    return None if since is None else (sha, stamp, since)


def reviews_since(log: list[dict], since: datetime) -> list[dict]:
    """CODE_REVIEW entries whose ts parses and is at or after `since`, in log order."""
    return [e for e in log
            if e.get("phase") == "CODE_REVIEW" and (logged := when(e.get("ts"))) is not None and logged >= since]


def survivability_gap(log: list[dict], reviews: list[dict], *, approved_only: bool = False) -> tuple[str, str] | None:
    """(item, risk) when the last review's item_id is a string, its class Medium or High (and its verdict APPROVED,
    if asked), and no SURVIVABILITY entry has its item. Callers pass a non-empty `reviews`."""
    last = reviews[-1]
    item, risk = last.get("item_id"), last.get("risk_class")
    if risk not in GATED or not isinstance(item, str):
        return None
    if approved_only and last.get("verdict") != "APPROVED":
        return None
    if any(e.get("phase") == "SURVIVABILITY" and e.get("item_id") == item for e in log):
        return None
    return item, risk


def named(item: str) -> str:
    return f"`{item}`" if ITEM.fullmatch(item) else "this item"  # the log is repository text, not ours


def gap_text(item: str, risk: str) -> str:
    return (f"`{LOG}` records {named(item)} as {risk.title()} risk in its last `CODE_REVIEW` entry, and has no "
            "`SURVIVABILITY` entry for it. Medium and High work runs `resistance-engine:survivability` before it ships")


def warnings(cwd: str) -> list[str]:
    root = git(cwd, "rev-parse", "--show-toplevel")
    if not root or not (Path(root) / LOG).is_file():
        return []
    found = head(root, 10)
    if found is None:
        return []
    sha, stamp, since = found
    log = entries(Path(root) / LOG)
    reviews = reviews_since(log, since)
    if not reviews:
        return [f"resistance-engine: this opens a pull request, but `{LOG}` has no `CODE_REVIEW` entry logged "
                f"since the branch's last commit ({sha}, {stamp}). Every change gets code review "
                "(`resistance-engine:reviewing-code`): run and log it before the PR opens, or say in the PR "
                "why it didn't run."]
    gap = survivability_gap(log, reviews)
    if gap is None:
        return []
    return [f"resistance-engine: {gap_text(*gap)}: run and log it, or say in the PR why it didn't run."]


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict) or not opens_pr(payload):
            return 0
        cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else "."
        found = warnings(cwd)
        if found:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                     "additionalContext": "\n".join(found)}}))
    except Exception as err:  # advisory: a broken check must never block a PR
        print(f"resistance-engine pr-gate-check: {type(err).__name__}: {err}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
