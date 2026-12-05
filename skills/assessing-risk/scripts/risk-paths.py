#!/usr/bin/env python3
"""PostToolUse hook: flag an edit under a High area of the repo's RISK.md.

Reads the hook payload on stdin. When the edited file matches an area's Paths globs, prints
hookSpecificOutput.additionalContext naming the area and its lenses. Advisory only: it never
blocks and always exits 0. Silent when there is no RISK.md or nothing matches.

RISK.md is read from the project root (CLAUDE_PROJECT_DIR, else the payload's cwd), or from the
path `overlays.risk` in .claude/resistance-engine.json gives (the configure skill's defaults file).
Its table shape is documented in ../SKILL.md under "The repo overlay: RISK.md". Standard library only.

Globs: `**` matches any number of directories (including none), `*` and `?` stay within one
path segment, a pattern ending in `/` matches everything under it, anything else is exact.

An edit to the risk overlay itself, or to the defaults file (which can move it), is always
flagged High, whatever the table says.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import sys
from pathlib import Path, PurePosixPath

PATH_KEYS = ("file_path", "notebook_path")
DEFAULTS = ".claude/resistance-engine.json"


class Malformed(Exception):
    pass


def cells(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in body.split("|")]


def is_separator(row: list[str]) -> bool:
    return bool(row) and all(re.fullmatch(r":?-{3,}:?", c) for c in row)


def parse(text: str) -> list[tuple[str, list[str], list[str]]]:
    """Return (area, path globs, lenses) for each row of the areas table."""
    lines = text.splitlines()
    header_at = None
    for i, line in enumerate(lines):
        if line.lstrip().startswith("|"):
            row = [c.lower() for c in cells(line)]
            if "area" in row:
                header_at = i
                break
    if header_at is None:
        raise Malformed("no table with an Area column")
    header = [c.lower() for c in cells(lines[header_at])]
    if "paths" not in header:
        raise Malformed(f"the table at line {header_at + 1} has no Paths column")
    col_area, col_paths = header.index("area"), header.index("paths")
    col_lenses = header.index("lenses") if "lenses" in header else None
    areas = []
    for i in range(header_at + 1, len(lines)):
        line = lines[i]
        if not line.lstrip().startswith("|"):
            break
        row = cells(line)
        if is_separator(row):
            continue
        if len(row) != len(header):
            raise Malformed(f"line {i + 1} has {len(row)} cells, the header has {len(header)}")
        globs = re.findall(r"`([^`]+)`", row[col_paths]) or [
            p.strip() for p in row[col_paths].split(",") if p.strip()]
        if not globs:
            raise Malformed(f"line {i + 1} ({row[col_area] or 'unnamed area'}) has no paths")
        lenses = [] if col_lenses is None else [
            x.strip(" `") for x in row[col_lenses].split(",") if x.strip(" `")]
        areas.append((row[col_area], globs, lenses))
    if not areas:
        raise Malformed(f"the table at line {header_at + 1} has no rows")
    return areas


def glob_regex(pattern: str) -> re.Pattern[str]:
    pattern = pattern.strip().lstrip("/")
    if pattern.startswith("./"):
        pattern = pattern[2:]
    if pattern.endswith("/"):
        pattern += "**"
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def overlay_path(root: Path) -> tuple[str, str | None]:
    """Return (the risk overlay's path relative to root, a note when the defaults file is bad)."""
    try:
        data = json.loads((root / DEFAULTS).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "RISK.md", None
    except (OSError, UnicodeDecodeError, ValueError) as err:
        return "RISK.md", f"`{DEFAULTS}` is not valid JSON ({err})"
    overlays = data.get("overlays", {}) if isinstance(data, dict) else {}
    if not isinstance(overlays, dict):
        return "RISK.md", f"`overlays` in `{DEFAULTS}` must be an object"
    value = overlays.get("risk", "RISK.md")
    if not isinstance(value, str) or not value.strip():
        return "RISK.md", f"`overlays.risk` in `{DEFAULTS}` must be a path"
    norm = posixpath.normpath(value)
    if "\\" in value or value.startswith("/") or re.match(r"^[A-Za-z]:", value) or norm.split("/")[0] == "..":
        return "RISK.md", f"`overlays.risk` in `{DEFAULTS}` ({value!r}) must be a path inside the repository"
    return norm, None


def emit(text: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "null")
    except ValueError:
        print("resistance-engine risk-paths: hook input is not JSON", file=sys.stderr)
        return 0
    if not isinstance(payload, dict) or not isinstance(payload.get("tool_input"), dict):
        return 0
    raw = next((payload["tool_input"][k] for k in PATH_KEYS
                if isinstance(payload["tool_input"].get(k), str)), None)
    if not raw:
        return 0
    cwd = Path(payload.get("cwd") or os.getcwd())
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
    edited = Path(raw) if os.path.isabs(raw) else cwd / raw
    try:
        rel = PurePosixPath(Path(os.path.normpath(edited)).relative_to(os.path.normpath(root)).as_posix())
    except ValueError:
        return 0
    if str(rel) == DEFAULTS:
        emit(f"RISK.md: `{DEFAULTS}` was edited, which is always High: it can move the risk overlay "
             "and change the gates later work gets. Show the owner the diff and get their answer "
             "before it merges (lens: test-integrity).")
        return 0
    name, bad = overlay_path(root)
    fallback = f"{bad}; using `RISK.md` at the root. " if bad else ""
    if str(rel) == name:
        emit(f"RISK.md: `{name}` itself was edited, which is always High: it sets which changes are "
             "High, so adding, narrowing or removing an area changes the class of later work. Show "
             "the owner the diff and get their answer before it merges (lens: test-integrity).")
        return 0
    risk = root / name
    if not risk.is_file():
        if name != "RISK.md":
            emit(f"RISK.md: the risk overlay `{name}` that `{DEFAULTS}` names was not found. `{rel}` was "
                 "not checked against any High areas; fix the path or restore the file.")
        elif bad:
            emit(f"RISK.md: {fallback}`{rel}` was not checked against any High areas.")
        return 0
    try:
        areas = parse(risk.read_text(encoding="utf-8"))
    except (Malformed, OSError, UnicodeDecodeError) as err:
        emit(f"{fallback}`{name}` could not be read: {err}. `{rel}` was not checked against its High "
             "areas; match it by hand (assessing-risk, core question 4) and fix the table.")
        return 0
    hits = [(area, lenses) for area, globs, lenses in areas
            if any(glob_regex(g).match(str(rel)) for g in globs)]
    if not hits:
        if bad:
            emit(f"RISK.md: {fallback}`{rel}` is in none of its High areas.")
        return 0
    named = "; ".join(f'"{area}" (lenses: {", ".join(lenses) or "pick from the signals"})'
                      for area, lenses in hits)
    emit(f"{fallback}RISK.md: `{rel}` is in a High area: {named}. Whatever tier triage chose, this change is "
         "High: load those lenses (assessing-risk), and get the owner's answer before anything "
         "irreversible. If the triage record says otherwise, re-triage.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as err:  # a hook never fails the tool call
        print(f"resistance-engine risk-paths: {type(err).__name__}: {err}", file=sys.stderr)
        sys.exit(0)
