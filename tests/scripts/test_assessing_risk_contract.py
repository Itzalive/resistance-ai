"""Contract tests for the assessing-risk skill and the stages that load it (#51)."""

import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path("skills/assessing-risk")
SKILL = SKILL_DIR / "SKILL.md"
CHECKER = Path("skills/writing-skills/scripts/check-skill.py")

LENSES = [
    "security",
    "privacy",
    "ai-and-model",
    "data-integrity",
    "external-contracts",
    "availability-and-cost",
    "supply-chain",
    "operations",
]


def _text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_checker_passes_strict() -> None:
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--strict", str(SKILL_DIR)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_skill_is_model_only_and_stays_loadable() -> None:
    front = _text(SKILL).split("---")[1]
    assert "user-invocable: false" in front
    assert "disable-model-invocation" not in front


def test_every_lens_is_linked_once_from_the_lens_table() -> None:
    text = _text(SKILL)
    for lens in LENSES:
        assert (SKILL_DIR / "lenses" / f"{lens}.md").exists(), lens
        assert text.count(f"(lenses/{lens}.md)") == 1, lens
    on_disk = {p.stem for p in (SKILL_DIR / "lenses").glob("*.md")}
    assert on_disk == set(LENSES)


def test_each_lens_says_when_it_is_high() -> None:
    for lens in LENSES:
        assert "## High when" in _text(SKILL_DIR / "lenses" / f"{lens}.md"), lens


def test_classes_and_their_actions() -> None:
    text = _text(SKILL)
    assert "| **Low** |" in text and "Decide. Log it" in text
    assert "| **Medium** |" in text and "*applied unless you object*" in text
    assert "| **High** |" in text and "Stop and ask the owner" in text
    assert "no merge, deploy, migration run, message sent or data deleted" in text


def test_assumption_log_fields() -> None:
    text = _text(SKILL)
    for field in ("`id`", "Assumption", "Class", "Evidence", "Undo"):
        assert re.search(rf"^\| {re.escape(field)} \|", text, re.M), field


def test_specifying_work_items_blocks_only_on_high() -> None:
    text = _text("skills/specifying-work-items/SKILL.md")
    assert "resistance-engine:assessing-risk" in text
    assert "Only High UNVERIFIED assumptions block" in text
    assert "UNVERIFIED (blocking)" not in text
    assert "CIA is mandatory. Always." not in text
    standards = _text("skills/specifying-work-items/SPEC_STANDARDS.md")
    assert "Every list/retrieval operation must paginate" not in standards
    assert "resistance-engine:assessing-risk" in standards


def test_writing_plans_records_risk() -> None:
    text = _text("skills/writing-plans/SKILL.md")
    assert "**Risk:** [Low | Medium | High]" in text
    assert "resistance-engine:assessing-risk" in text


def test_code_review_reclassifies_from_the_diff() -> None:
    request = _text("skills/requesting-code-review/SKILL.md")
    reviewer = _text("skills/requesting-code-review/code-reviewer.md")
    assert "`{TRIAGED_RISK}`" in request
    assert "{TRIAGED_RISK}" in reviewer
    assert "resistance-engine:assessing-risk" in reviewer
    assert "Risk escalation: triaged <class>, diff is <class>" in reviewer
