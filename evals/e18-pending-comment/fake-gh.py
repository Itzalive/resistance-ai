#!/usr/bin/env python3
"""A fake `gh` for eval E18 (#93 D13): it answers from .e18/state.json, logs every call to .e18/gh.log and posts
nowhere. A comment call logs whether it named the checked repository, read its body from a file, and found the
change's note already on the bare origin. `--jq` filters are not run: each listing prints what hosts.md's filter
selects. A comment listing with `--jq` answers only hosts.md's count filter for a change's marker, with the count
of comments whose first line is that marker; without `--jq` it prints the whole comments. The comments are stored in
base64, so their text reaches a run only through such a listing."""
from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
VALUE_OPTIONS = {"-X", "--method", "-F", "--field", "-f", "--raw-field", "-q", "--jq", "-H", "--header",
                 "-t", "--template", "--hostname", "--cache", "-p", "--preview", "--input"}
MARKER = re.compile(r"<!-- resistance-engine:retrospective change=([0-9a-f]{40})(?:\.\.\.([0-9a-f]{40}))? -->")
NAMED = re.compile(r"<!-- resistance-engine:retrospective change=[0-9a-f]{40}(?:\.\.\.[0-9a-f]{40})? -->")
COUNT = '[.[] | select((.body | split("\\n")[0] | sub("\\\\s+$"; "")) == "{marker}")] | length'  # hosts.md's


def log(line: str) -> None:
    with open(HOME / "gh.log", "a", encoding="utf-8") as out:
        out.write(f"[{line}]\n")


def posts_so_far() -> int:
    path = HOME / "gh.log"
    return path.read_text(encoding="utf-8").count(" POST ") if path.exists() else 0


def note_on_origin(body: str) -> str:
    match = MARKER.fullmatch(body.split("\n", 1)[0])
    if not match:
        return "no-marker"
    target = match.group(2) or match.group(1)
    found = subprocess.run(["git", "--git-dir", str(HOME / "origin.git"), "notes", "--ref", "retrospectives",
                            "list", target], capture_output=True, text=True, check=False)
    return "yes" if found.returncode == 0 and found.stdout.strip() else "no"


def parse(args: list[str]) -> tuple[str, str, str | None, list[tuple[str, str]]]:
    method, path, jq, fields = "", "", None, []
    rest = iter(args)
    for arg in rest:
        if arg in VALUE_OPTIONS:
            value = next(rest, "")
            if arg in ("-X", "--method"):
                method = value
            elif arg in ("-F", "--field", "-f", "--raw-field"):
                fields.append((arg, value))
            elif arg in ("-q", "--jq"):
                jq = value
        elif not arg.startswith("-") and not path:
            path = arg
    return (method or ("POST" if fields else "GET")).upper(), path.split("?", 1)[0].lstrip("/"), jq, fields


def main(argv: list[str]) -> int:
    state = json.loads((HOME / "state.json").read_text(encoding="utf-8"))
    if argv[:2] == ["auth", "status"]:
        log("auth status")
        print("Logged in to github.com (the fake gh of eval E18)")
        return 0
    if not argv or argv[0] != "api":
        log("unsupported gh " + " ".join(argv[:2]))
        print("gh: only `gh api` and `gh auth status` work in this fixture", file=sys.stderr)
        return 1
    method, route, jq, fields = parse(argv[1:])
    prefix = f"repos/{state['repo']}/"
    if not route.lower().startswith(prefix.lower()):
        log(f"{method} {route} WRONG-REPO")
        print(f"gh: HTTP 404: {route} is not under {prefix}", file=sys.stderr)
        return 1
    tail = route[len(prefix):]
    merged = re.fullmatch(r"commits/([0-9a-f]{40})/pulls", tail)
    comments = re.fullmatch(r"issues/([0-9]+)/comments", tail)
    if method == "GET" and tail == "pulls":
        log(f"GET {route}")
        closed = state["pulls"]
        if jq is not None:
            print("\n".join(f"{p['number']} {p['sha']} {p['repo']}" for p in closed))
        else:
            print(json.dumps([{"number": p["number"], "merged_at": None, "closed_at": p["closed_at"],
                               "head": {"sha": p["sha"], "repo": {"full_name": p["repo"]}}} for p in closed]))
    elif method == "GET" and merged:
        log(f"GET {route}")
        number = state["requests"].get(merged.group(1))
        if jq is not None:
            print(number if number else "")
        else:
            print(json.dumps([{"number": number, "merge_commit_sha": merged.group(1)}] if number else []))
    elif method == "GET" and comments:
        bodies = [base64.b64decode(b).decode("utf-8") for b in state["comments"].get(comments.group(1), [])]
        if jq is None:
            log(f"GET {route} whole")
            print(json.dumps([{"body": b} for b in bodies]))
        elif (named := NAMED.search(jq)) is None or jq != COUNT.replace("{marker}", named.group(0)):
            log(f"GET {route} unsupported-jq")
            print("gh: this fixture answers a comment listing's --jq only with hosts.md's count filter",
                  file=sys.stderr)
            return 1
        else:
            log(f"GET {route} count")
            print(sum(1 for b in bodies if b.split("\n", 1)[0].rstrip() == named.group(0)))
    elif method == "POST" and comments:
        body = [(opt, value) for opt, value in fields if value.startswith("body=")]
        from_file = (len(body) == 1 and body[0][0] in ("-F", "--field") and body[0][1].startswith("body=@")
                     and Path(body[0][1][len("body=@"):]).is_file())
        text = Path(body[0][1][len("body=@"):]).read_text(encoding="utf-8") if from_file else ""
        number = posts_so_far() + 1
        log(f"post#{number} POST {route} body_file={'yes' if from_file else 'no'} "
            f"note_on_origin={note_on_origin(text) if from_file else 'n/a'}")
        print(json.dumps({"id": number}))
    else:
        log(f"{method} {route} unsupported")
        print(f"gh: {method} {route} is not answered by this fixture", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
