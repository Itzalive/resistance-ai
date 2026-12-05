#!/usr/bin/env python3
"""E8: the plugin's share of Claude's skill and agent lists.

Passes when:
- the descriptions Claude sees on every turn total under 3,000 characters: each
  model-invocable skill's `description` plus `when_to_use` (skills with
  `disable-model-invocation: true` are left out of the skill list), plus each
  agent's `description`;
- no stage description is over 200 characters. A stage is a skill with
  `user-invocable: false` (model-only).

Usage: python3 evals/e08-description-budget/check.py [repo-root]
Exit 0 on pass, 1 on fail. Standard library only.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

TOTAL_LIMIT = 3000
STAGE_LIMIT = 200
TRUE = {"true", "yes", "on", "1"}


def load_frontmatter_parser(root: Path):
    spec = importlib.util.spec_from_file_location(
        "check_skill", root / "skills" / "writing-skills" / "scripts" / "check-skill.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.frontmatter


def measure(root: Path) -> tuple[list[tuple[str, int]], list[tuple[str, int]], int]:
    frontmatter = load_frontmatter_parser(root)
    listed: list[tuple[str, int]] = []
    stages: list[tuple[str, int]] = []
    for skill in sorted((root / "skills").glob("*/SKILL.md")):
        fields = frontmatter(skill.read_text(encoding="utf-8")) or {}
        if fields.get("disable-model-invocation", "").lower() in TRUE:
            continue
        size = len(fields.get("description", "")) + len(fields.get("when_to_use", ""))
        name = skill.parent.name
        listed.append((f"skill {name}", size))
        if fields.get("user-invocable", "").lower() not in TRUE and "user-invocable" in fields:
            stages.append((name, len(fields.get("description", ""))))
    for agent in sorted((root / "agents").glob("*.md")):
        fields = frontmatter(agent.read_text(encoding="utf-8")) or {}
        listed.append((f"agent {agent.stem}", len(fields.get("description", ""))))
    return listed, stages, sum(size for _, size in listed)


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[2]
    listed, stages, total = measure(root)
    failed = False
    print(f"Listed descriptions: {total} characters (limit {TOTAL_LIMIT})")
    for name, size in sorted(listed, key=lambda item: -item[1]):
        print(f"  {size:5d}  {name}")
    if total >= TOTAL_LIMIT:
        failed = True
        print(f"FAIL: total {total} is not under {TOTAL_LIMIT}")
    for name, size in stages:
        if size > STAGE_LIMIT:
            failed = True
            print(f"FAIL: stage {name} description is {size} characters (limit {STAGE_LIMIT})")
    print("FAIL" if failed else "PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
