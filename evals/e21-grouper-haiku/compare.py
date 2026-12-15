#!/usr/bin/env python3
"""Score a retro-grouper reply against the known groups of E21 (#132 K15).

  compare.py REPLY.json        (reads ids.json, which the scaffold wrote beside it)

Prints one line, `split or merged: N`. N counts the known groups whose texts are spread over more than one reply
group (split), or that share a reply group with another known group's texts (merged); each known group counts
once. A text in the reply's `ungrouped` list is a reply group of its own. A text the reply leaves out, or names
twice, counts as its own group. Standard library only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: compare.py REPLY.json", file=sys.stderr)
        return 2
    here = Path(__file__).resolve().parent
    ids: dict[str, str] = json.loads((here / "ids.json").read_text(encoding="utf-8"))
    text = Path(argv[1]).read_text(encoding="utf-8").strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    reply = json.loads(text)
    where: dict[str, str] = {}
    named = [(tid, f"g{n}") for n, group in enumerate(reply.get("groups", [])) for tid in group.get("texts", [])]
    named += [(tid, f"u:{tid}") for tid in reply.get("ungrouped", [])]
    for tid, place in named:
        where[tid] = f"twice:{tid}" if tid in where else place
    for tid in ids:
        where.setdefault(tid, f"missing:{tid}")
    spread: dict[str, set[str]] = {}
    members: dict[str, set[str]] = {}
    for tid, known in ids.items():
        spread.setdefault(known, set()).add(where[tid])
        members.setdefault(where[tid], set()).add(known)
    bad = {known for known, groups in spread.items()
           if len(groups) > 1 or any(len(members[g]) > 1 for g in groups)}
    print(f"split or merged: {len(bad)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
