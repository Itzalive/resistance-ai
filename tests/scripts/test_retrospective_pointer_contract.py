"""#132 AC2: running-retrospectives points repeats, trends and process proposals across changes to the new skill (D13)."""
from __future__ import annotations

from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "skills" / "running-retrospectives" / "SKILL.md").read_text(encoding="utf-8")


def test_the_pointer_follows_the_scope_paragraph() -> None:
    paragraphs = TEXT.split("\n\n")
    scope = next(i for i, p in enumerate(paragraphs) if p.startswith("**Scope:**"))
    line = paragraphs[scope + 1]
    assert "/resistance-engine:running-retro-of-retros" in line
    for word in ("repeats", "trends", "across finished changes"):
        assert word in line
    assert "tell the person" in line


def test_the_pointer_says_claude_cannot_start_the_skill() -> None:
    paragraphs = TEXT.split("\n\n")
    scope = next(i for i, p in enumerate(paragraphs) if p.startswith("**Scope:**"))
    assert "Claude can't start that skill itself" in paragraphs[scope + 1]
