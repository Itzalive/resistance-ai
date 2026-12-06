#!/usr/bin/env python3
"""List mentions of skills renamed, merged or dropped from 0.9.0, with their replacements.

Usage: find-old-names.py [REPO_ROOT] [--json]

Scans CLAUDE.md, .claude/CLAUDE.md, AGENTS.md and the overlays (at the paths
.claude/resistance-engine.json gives, else at the root). Reports; never edits. Always exits 0.
The replacements follow the README's "Upgrading to 0.9" table. Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPLACEMENTS = {
    "subagent-driven-development": "executing-plans (it picks inline or subagents)",
    "requesting-code-review": "reviewing-code",
    "receiving-code-review": "reviewing-code",
    "finishing-a-development-branch": "ship",
    "systematic-debugging": "debugging",
    "test-driven-development": "writing-plans' testing guide and executing-plans' implementer prompt; build for a Trivial change",
    "using-git-worktrees": "Claude Code's built-in worktrees",
    "verification-before-completion": "build's verify step and the router's \"Before saying it's done\" (run the check after the last edit and read its output)",
    "dispatching-parallel-agents": "executing-plans' fan-out rule (parallel subagents for independent, read-only work)",
    "using-resistance-engine": "nothing: a session hook prints the router",
}
# Stages still load as resistance-engine:<stage>, but are gone from the / menu.
STAGES = ("specifying-epics", "planning-features", "specifying-features", "specifying-work-items",
          "writing-plans", "executing-plans", "survivability")
STAGE_COMMAND = "/resistance-engine:design or /resistance-engine:build (stages left the / menu)"

PATTERNS = [(re.compile(rf"(?<![\w/-]){re.escape(old)}(?![\w-])"), old, new)
            for old, new in REPLACEMENTS.items()]
PATTERNS += [(re.compile(rf"(?<![\w-])/resistance-engine:{stage}(?![\w-])"),
              f"/resistance-engine:{stage}", STAGE_COMMAND) for stage in STAGES]

OVERLAY_DEFAULTS = {"risk": "RISK.md", "spec_design": "SPEC_DESIGN.md", "plan_writing": "PLAN_WRITING.md",
                    "architecture_design": "ARCHITECTURE_DESIGN.md"}


def files_to_scan(root: Path) -> list[str]:
    overlays = dict(OVERLAY_DEFAULTS)
    try:
        data = json.loads((root / ".claude" / "resistance-engine.json").read_text(encoding="utf-8"))
        configured = data.get("overlays", {}) if isinstance(data, dict) else {}
        overlays.update({k: v for k, v in configured.items() if k in overlays and isinstance(v, str)})
    except (OSError, ValueError, AttributeError):
        pass
    names = ["CLAUDE.md", ".claude/CLAUDE.md", "AGENTS.md", *overlays.values()]
    return list(dict.fromkeys(names))


def scan(root: Path) -> list[dict]:
    found = []
    for name in files_to_scan(root):
        path = root / name
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for pattern, old, new in PATTERNS:
                if pattern.search(line):
                    found.append({"file": name, "line": number, "old": old, "new": new, "text": line.strip()})
    return found


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if a != "--json"]
    found = scan(Path(args[0] if args else "."))
    if "--json" in argv:
        print(json.dumps(found, indent=2))
    elif not found:
        print("No mentions of renamed, merged or dropped skills.")
    else:
        for f in found:
            print(f"{f['file']}:{f['line']}: {f['old']} -> {f['new']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
