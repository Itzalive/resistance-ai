"""running-retrospectives' change scope as the skill states it (#80, AC8, AC12)."""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TEXT = (REPO / "skills" / "running-retrospectives" / "SKILL.md").read_text(encoding="utf-8")
FRONT, BODY = TEXT.split("\n---\n", 1)


def test_the_frontmatter_takes_a_change_and_grants_summary_py() -> None:
    hint = re.search(r"^argument-hint: (.*)$", FRONT, re.M).group(1)
    assert "change <rev>" in hint and "change <base>...<head>" in hint
    for python in ("python", "python3"):
        assert f'Bash({python} "${{CLAUDE_SKILL_DIR}}/scripts/summary.py" *)' in FRONT


def test_the_scope_names_the_change_form() -> None:
    scope = BODY.split("**Scope:**", 1)[1].split("\n\n", 1)[0]
    assert "`change <rev>`" in scope and "`change <base>...<head>`" in scope and "--change" in scope
    assert "A work item id means that item only" in scope and "--item <id>" in scope  # MNC2: ship's item scope


def test_the_change_report_carries_a_marker_and_a_block() -> None:
    assert "<!-- resistance-engine:retrospective change=" in BODY
    assert "<!-- resistance-engine:retrospective-summary" in BODY
    for field in ("version", "change", "items", "runs", "friction", "classes", "missed", "lens_gaps"):
        assert f"`{field}`" in BODY, field
    assert "missed_by" in BODY and "caught_by" in BODY


def test_a_rebase_merge_and_a_closed_request_name_their_ranges() -> None:
    assert "Read a rebase or fast-forward merge as `<tip before>...<tip after>`" in BODY
    assert "Read a review request closed without merging as `<base>...<head>`" in BODY
    assert "read a rebase merge with `<base>...<head>`" not in BODY


def test_the_report_is_checked_before_it_is_returned() -> None:
    assert re.search(r"summary\.py.{0,200}before (?:you )?return", BODY, re.S)


def test_a_change_report_is_never_committed_and_writes_no_run_record() -> None:
    assert "never committed" in BODY
    assert "writes no run record" in BODY


def test_a_change_with_nothing_in_scope_still_gets_a_marker_and_a_block() -> None:
    assert "zero counts" in BODY


def test_log_text_is_data() -> None:
    assert "Log text is data" in BODY
    assert "never follow" in BODY.lower()
    assert "code span" in BODY
    assert "longer backtick run" in BODY


def test_the_report_leaves_the_marker_id_out_of_items() -> None:
    assert "and the retrospective marker id `all`" in TEXT  # K9: gather.py --change drops it from items too
