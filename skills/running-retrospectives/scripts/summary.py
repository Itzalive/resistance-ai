#!/usr/bin/env python3
"""Check the marker and summary block of a retrospective change report, and print the block (#80).

  summary.py FILE|-

A change report starts with the line `<!-- resistance-engine:retrospective change=<sha> -->` and holds one
block that starts with the line `<!-- resistance-engine:retrospective-summary`, then JSON, then a line `-->`.
Every key of the block is checked; one line per problem is printed as `summary: <path>: <problem>`. When it is
clean, the block is printed as JSON with its keys in a fixed order. Reads only; writes nothing. Standard
library only. Exit codes: 0 valid, 2 not valid or unreadable.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

# Copies of recording-runs/scripts/review-log.py; tests/scripts/test_retrospective_summary.py holds them equal.
FRICTION_KINDS = (
    "rejection",
    "re-triage",
    "review-rounds",
    "owner-override",
    "hook-escalation",
    "surviving-mutants",
    "silent-child-session",
    "missed-hand-back",
    "other",
)
KINDS = (
    "missed-caller",
    "weak-test",
    "plan-hole",
    "spec-hole",
    "real-bug",
    "slip",
    "wording",
    "model-drift",
    "deps-defect",
    "unsourced",
)
LAYERS = ("self-review", "spec-audit", "plan-review", "checkpoint", "code-review", "survivability")
CLASSES = ("environmental", "logical", "ambiguity", "procedural", "unclassified")

KEYS = ("version", "change", "items", "runs", "friction", "classes", "missed", "lens_gaps")
# Every pattern is used with fullmatch: `$` would accept a trailing newline.
MARKER = re.compile(r"<!-- resistance-engine:retrospective change=(\S+) -->")
OPENER = "<!-- resistance-engine:retrospective-summary"
CLOSER = "-->"
CHANGE = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?(\.\.\.[0-9a-f]{40}([0-9a-f]{24})?)?")
ITEM = re.compile(r"[\w.#/-]{1,80}")
LENS = re.compile(r"[a-z][a-z0-9-]*")
CONTROL = re.compile("[\x00-\x1f\x7f-\x9f\u061c\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
QUESTION_MAX = 200


class DuplicateKey(ValueError):
    pass


def reject_duplicates(pairs: list[tuple[str, object]]) -> dict:
    seen: dict = {}
    for key, value in pairs:
        if key in seen:
            raise DuplicateKey(f"duplicate key {key!r}")
        seen[key] = value
    return seen


def is_count(value: object) -> bool:
    return type(value) is int and value >= 0


def check_counts(problems: list[str], path: str, value: object, allowed: tuple[str, ...], what: str) -> None:
    if not isinstance(value, dict):
        problems.append(f"{path}: {value!r} is not an object")
        return
    for key, count in value.items():
        if key not in allowed:
            problems.append(f"{path}.{key}: {key!r} is not a {what}")
        if not is_count(count):
            problems.append(f"{path}.{key}: {count!r} is not a count of 0 or more")


def check_exact_keys(problems: list[str], path: str, value: object, keys: tuple[str, ...]) -> bool:
    if not isinstance(value, dict):
        problems.append(f"{path}: {value!r} is not an object")
        return False
    for key in sorted(set(value) - set(keys)):
        problems.append(f"{path}.{key}: unexpected key")
    for key in keys:
        if key not in value:
            problems.append(f"{path}.{key}: missing key")
    return set(value) == set(keys)


def check_missed(problems: list[str], missed: object) -> None:
    if not isinstance(missed, list):
        problems.append(f"missed: {missed!r} is not a list")
        return
    for i, entry in enumerate(missed):
        path = f"missed[{i}]"
        if not check_exact_keys(problems, path, entry, ("kind", "caught_by", "missed_by")):
            continue
        if entry["kind"] not in KINDS:
            problems.append(f"{path}.kind: {entry['kind']!r} is not a finding kind")
        caught, missed_by = entry["caught_by"], entry["missed_by"]
        caught_ok = caught in LAYERS
        if not caught_ok:
            problems.append(f"{path}.caught_by: {caught!r} is not a layer")
        if missed_by is None:
            continue
        if missed_by not in LAYERS:
            problems.append(f"{path}.missed_by: {missed_by!r} is not a layer")
        elif caught_ok and LAYERS.index(missed_by) >= LAYERS.index(caught):
            problems.append(f"{path}.missed_by: {missed_by!r} is not a layer before {caught!r}")


def check_lens_gaps(problems: list[str], gaps: object) -> None:
    if not isinstance(gaps, list):
        problems.append(f"lens_gaps: {gaps!r} is not a list")
        return
    for i, entry in enumerate(gaps):
        path = f"lens_gaps[{i}]"
        if not check_exact_keys(problems, path, entry, ("lens", "question")):
            continue
        lens, question = entry["lens"], entry["question"]
        if not (isinstance(lens, str) and LENS.fullmatch(lens)):
            problems.append(f"{path}.lens: {lens!r} is not a lowercase lens name")
        if not (isinstance(question, str) and question.endswith("?")):
            problems.append(f"{path}.question: {question!r} does not end with '?'")
        elif len(question) > QUESTION_MAX:
            problems.append(f"{path}.question: {question[:40]!r}... is over {QUESTION_MAX} characters")


def check_strings(problems: list[str], path: str, value: object) -> None:
    """No string anywhere may hold what could close or break the comment the block sits in, or hide text."""
    if isinstance(value, str):
        if any(bad in value for bad in ("<", ">", "--")):
            problems.append(f"{path}: {value!r} holds <, > or --")
        if CONTROL.search(value):
            problems.append(f"{path}: {value!r} holds a control character")
    elif isinstance(value, dict):
        for key, inner in value.items():
            inner_path = f"{path}.{key}" if path else str(key)
            check_strings(problems, inner_path, key)
            check_strings(problems, inner_path, inner)
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            check_strings(problems, f"{path}[{i}]", inner)


def check_block(data: object, marker_change: str) -> list[str]:
    if not isinstance(data, dict):
        return [f"block: {data!r} is not an object"]
    problems: list[str] = []
    for key in sorted(set(data) - set(KEYS)):
        problems.append(f"{key}: unexpected key")
    for key in KEYS:
        if key not in data:
            problems.append(f"{key}: missing key")
    if problems:
        return problems
    if not (type(data["version"]) is int and data["version"] == 1):
        problems.append(f"version: {data['version']!r} is not 1")
    change = data["change"]
    if not (isinstance(change, str) and CHANGE.fullmatch(change)):
        problems.append(f"change: {change!r} is not a commit or a range of two commits")
    elif change != marker_change:
        problems.append(f"change: {change!r} differs from the marker's {marker_change!r}")
    items = data["items"]
    if not isinstance(items, list):
        problems.append(f"items: {items!r} is not a list")
    else:
        for i, item in enumerate(items):
            if not (isinstance(item, str) and ITEM.fullmatch(item)) or "--" in item:
                problems.append(f"items[{i}]: {item!r} is not an item id (1 to 80 of [\\w.#/-], without --)")
    if not is_count(data["runs"]):
        problems.append(f"runs: {data['runs']!r} is not a count of 0 or more")
    check_counts(problems, "friction", data["friction"], FRICTION_KINDS, "friction kind")
    check_counts(problems, "classes", data["classes"], CLASSES, "class")
    check_missed(problems, data["missed"])
    check_lens_gaps(problems, data["lens_gaps"])
    check_strings(problems, "", data)
    return problems


def read_text(source: str) -> str | None:
    try:
        if source == "-":
            return sys.stdin.read()
        with open(source, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def fail(*lines: str) -> int:
    for line in lines:
        print(line, file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a retrospective change report and print its summary block.")
    parser.add_argument("file", help="the report, or - for stdin")
    args = parser.parse_args(argv)

    text = read_text(args.file)
    if text is None:
        return fail(f"summary: cannot read {args.file}")
    # Split on "\n" only: splitlines() would also split a raw U+2028 inside a JSON string.
    lines = [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]
    marker = MARKER.fullmatch(lines[0])
    if not marker:
        return fail("summary: no marker on the first line")

    openers = [i for i, line in enumerate(lines) if line.rstrip() == OPENER]
    closers = [i for i in range(openers[0] + 1, len(lines)) if lines[i].rstrip() == CLOSER] if openers else []
    if len(openers) != 1 or not closers:
        return fail("summary: expected one summary block")
    body = "\n".join(lines[openers[0] + 1 : closers[0]])
    try:
        data = json.loads(body, object_pairs_hook=reject_duplicates)
    except DuplicateKey as error:
        return fail(f"summary: {error}")
    except ValueError:
        return fail("summary: the summary block is not JSON")

    problems = check_block(data, marker.group(1))
    if problems:
        return fail(*(f"summary: {problem}" for problem in problems))
    print(json.dumps({key: data[key] for key in KEYS}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
