"""`build`'s path for a change with no plan keeps its refactor step (A3 of #47 step 10, B31, eval T2)."""
from __future__ import annotations

from pathlib import Path

BUILD = (Path(__file__).resolve().parents[2] / "skills" / "build" / "SKILL.md").read_text(encoding="utf-8")


def test_trivial_path_refactors_before_review_and_says_so() -> None:
    assert "**Refactor once it passes,** before review" in BUILD
    assert "a name or a branch the change introduced or made worse" in BUILD
    assert "Name anything older beside it (duplication the change didn't add) in the hand-off" in BUILD
    assert "where nothing needs changing, note what you looked at and why" in BUILD
    assert "the refactor once the tests pass" in BUILD
    assert "for a change with no plan that changed code, the hand-off says what the refactor looked at and what it changed, or why nothing" in BUILD


def test_trivial_path_never_prunes_a_safety_test() -> None:
    assert "never one that guards a security, privacy or data rule; that needs the owner" in BUILD
