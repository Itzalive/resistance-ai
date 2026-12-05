"""Runs writing-skills' check-skill.py over every skill and fails on errors (design §9, §15).

Known errors are allowlisted until the PR that fixes each lands; an allowlist entry that no longer
matches an error fails too, so the list only shrinks.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CHECKER = REPO / "skills" / "writing-skills" / "scripts" / "check-skill.py"

# (skill directory, start of the error message) -> the PR that removes it (design §16).
ALLOWLIST = {
    ("writing-plans", "SKILL.md is 791 lines (limit 500)"): "step 10+, writing-plans split",
    ("specifying-work-items", "SKILL.md is 523 lines (limit 500)"): "step 10+, specifying-work-items split",
    ("shared", "skills/shared: no SKILL.md"): "step 2, skills/shared moves into recording-runs and defining-architecture",
}


def _errors() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for skill_dir in sorted(p for p in (REPO / "skills").iterdir() if p.is_dir()):
        result = subprocess.run(
            [sys.executable, str(CHECKER), str(skill_dir.relative_to(REPO))], capture_output=True, text=True, cwd=REPO
        )
        for line in (result.stdout + result.stderr).splitlines():
            name, sep, rest = line.partition(": error: ")
            if sep:
                found.add((name.strip(), rest.strip()))
        if result.returncode != 0:
            assert any(name == skill_dir.name for name, _ in found), (
                f"check-skill.py exited {result.returncode} on {skill_dir.name} without an error line:\n"
                f"{result.stdout}{result.stderr}"
            )
    return found


def test_no_errors_outside_the_allowlist() -> None:
    unexpected = sorted(_errors() - set(ALLOWLIST))
    assert unexpected == [], "check-skill.py errors:\n" + "\n".join(f"{n}: {m}" for n, m in unexpected)


def test_allowlist_has_no_stale_entries() -> None:
    stale = sorted(set(ALLOWLIST) - _errors())
    assert stale == [], "fixed, so remove from ALLOWLIST:\n" + "\n".join(f"{n}: {m}" for n, m in stale)
