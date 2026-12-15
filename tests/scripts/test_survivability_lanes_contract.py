from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_PATH = REPO_ROOT / "skills" / "survivability" / "SKILL.md"


def section(text: str, heading: str) -> str:
    assert heading in text, f"missing {heading}"
    return text.split(heading, 1)[1].split("\n## ", 1)[0]


def test_mutation_lane_skips_only_what_checkpoints_already_covered() -> None:
    # #144 point 6: the lane reads the checkpoints' fault records; an accepted fault with a reason is covered.
    selection = section(SKILL_PATH.read_text(encoding="utf-8"), "## Lane Selection")

    assert "CHECKPOINT_REVIEW" in selection and "`faults`" in selection
    assert "every changed decision point" in selection
    assert "changed after its checkpoint" in selection
    assert "uncovered-only" in selection
    assert "skipped" in selection
    assert "no checkpoint recorded `faults` for this work" in selection
    assert "`accepted` with a reason" in selection and "code review judges the reason" in selection
    assert "chaos lane always runs" in selection
    assert "Skip only on recorded faults, not on a statement that checkpoints ran" in selection


def test_first_slate_is_logged_and_survivors_mean_fail_then_hardened() -> None:
    log = section(SKILL_PATH.read_text(encoding="utf-8"), "## Review Log Submission")

    assert "--first-slate" in log
    assert "--mutation-lane" in log
    assert "--verdict FAIL" in log
    assert "FAIL -> hardened" in log
    assert "never log the hardened rerun as round 1" in log.lower()
