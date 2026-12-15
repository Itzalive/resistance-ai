#!/usr/bin/env python3
"""Check a design document (a plan) for what a script can decide, before any review reads it (#144 point 8).

  check-plan.py PLAN [--spec SPEC]

Errors (exit 1):
  - a header field `executing-plans` reads is missing (**Risk:**, **Trust boundary:**, **Open decisions:**);
  - a fenced code block not introduced by a `**Contract:**` line: the document holds no code;
  - a placeholder (TBD, TODO, "implement later");
  - no `### Task N:` heading, or a task with no **Covers:** line;
  - a task that is in no checkpoint group, or in more than one, or a group naming a task that doesn't exist;
  - with --spec: an acceptance criterion (AC or MNC id) of the spec that no task's **Covers:** names;
  - a Medium or High plan with no `## Risk register`, or a changed trust boundary with no `## Trust-boundary table`.
Exit 2 when a file can't be read. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HEADER_FIELDS = ("**Risk:**", "**Trust boundary:**", "**Open decisions:**")
CRITERION = re.compile(r"\b(AC|MNC)[-_ ]?(\d+)\b")
TASK = re.compile(r"^### Task (\d+)\b", re.M)
FENCE = re.compile(r"^\s*(```|~~~)")
PLACEHOLDER = re.compile(r"\bTBD\b|\bTODO\b|implement later", re.I)
RANGE = re.compile(r"(\d+)\s*[–-]\s*(\d+)|(\d+)")


def criteria(text: str) -> set[str]:
    return {f"{kind}{number}" for kind, number in CRITERION.findall(text)}


def section(text: str, heading: str) -> str | None:
    match = re.search(rf"^## {re.escape(heading)}\b.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else None


def tasks(text: str) -> dict[int, str]:
    found = list(TASK.finditer(text))
    bodies = {}
    for i, match in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        bodies[int(match.group(1))] = text[match.end():end].split("\n## ", 1)[0]
    return bodies


def group_tasks(cell: str) -> list[int]:
    numbers = []
    for start, stop, single in RANGE.findall(cell):
        numbers.extend(range(int(start), int(stop) + 1) if start else [int(single)])
    return numbers


def checkpoint_groups(text: str) -> dict[str, list[int]] | None:
    body = section(text, "Checkpoints")
    if body is None:
        return None
    groups = {}
    for line in body.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not line.lstrip().startswith("|") or set(cells[0]) <= set("-: ") or cells[0] == "Group":
            continue
        groups[cells[0]] = group_tasks(cells[1])
    return groups


def check(plan: str, spec: str | None) -> list[str]:
    errors = []
    lines = plan.splitlines()
    for field in HEADER_FIELDS:
        if field not in plan:
            errors.append(f"header: missing {field}")
    inside = False
    for number, line in enumerate(lines, 1):
        if FENCE.match(line):
            if not inside:
                before = next((prev for prev in reversed(lines[:number - 1]) if prev.strip()), "")
                if not before.lstrip().startswith("**Contract:**"):
                    errors.append(f"line {number}: code block with no **Contract:** line before it; "
                                  "the design document holds no code")
            inside = not inside
        elif not inside and PLACEHOLDER.search(line):
            errors.append(f"line {number}: placeholder: {line.strip()[:80]}")
    found = tasks(plan)
    if not found:
        errors.append("tasks: no `### Task N:` heading")
    covered: set[str] = set()
    for number, body in found.items():
        covers = re.search(r"^\*\*Covers:\*\*(.*)$", body, re.M)
        if covers is None:
            errors.append(f"Task {number}: no **Covers:** line")
        else:
            covered |= criteria(covers.group(1))
    groups = checkpoint_groups(plan)
    if groups is None:
        errors.append("checkpoints: no `## Checkpoints` section")
    else:
        placed: dict[int, list[str]] = {}
        for name, members in groups.items():
            for member in members:
                placed.setdefault(member, []).append(name)
                if member not in found:
                    errors.append(f"checkpoints: {name} names Task {member}, which doesn't exist")
        for number in found:
            where = placed.get(number, [])
            if len(where) != 1:
                errors.append(f"Task {number}: in {len(where)} checkpoint groups ({', '.join(where) or 'none'}); "
                              "each task is in exactly one")
    if spec is not None:
        for missing in sorted(criteria(spec) - covered, key=lambda c: (c.rstrip("0123456789"), int(c.lstrip("ACMN")))):
            errors.append(f"coverage: {missing} is in the spec and in no task's **Covers:**")
    risk = re.search(r"^\*\*Risk:\*\*\s*(\w+)", plan, re.M)
    if risk and risk.group(1).lower() in ("medium", "high") and section(plan, "Risk register") is None:
        errors.append("risk: a Medium or High plan needs a `## Risk register`")
    boundary = re.search(r"^\*\*Trust boundary:\*\*\s*(\w+)", plan, re.M)
    if boundary and boundary.group(1).lower() == "changed" and section(plan, "Trust-boundary table") is None:
        errors.append("trust boundary: changed, but there is no `## Trust-boundary table`")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan")
    parser.add_argument("--spec")
    args = parser.parse_args(argv)
    try:
        plan = Path(args.plan).read_text(encoding="utf-8")
        spec = Path(args.spec).read_text(encoding="utf-8") if args.spec else None
    except (OSError, UnicodeDecodeError) as error:
        print(f"check-plan: {error}", file=sys.stderr)
        return 2
    errors = check(plan, spec)
    for error in errors:
        print(f"check-plan: {error}")
    if not errors:
        print("check-plan: OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
