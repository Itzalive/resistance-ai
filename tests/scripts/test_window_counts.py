"""#132 trend counts: rates per change, reverts by K11 (AC11, AC12)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import git, init_repo

import candidates  # noqa: E402


def test_rates_divide_by_the_windows_change_count() -> None:
    previous = {"rejections": {"CODE_REVIEW": 2}}
    current = {"rejections": {"CODE_REVIEW": 4}}
    prev_rates = candidates.rates(previous, 2)
    cur_rates = candidates.rates(current, 8)
    assert prev_rates["rejections"]["CODE_REVIEW"] == 1.0 and cur_rates["rejections"]["CODE_REVIEW"] == 0.5
    assert candidates.trends(cur_rates, prev_rates)["rejections"]["CODE_REVIEW"] == -0.5


def test_with_no_previous_window_there_are_only_rates() -> None:
    assert candidates.trends({"rejections": {"X": 1.0}}, None) == {}


def branch_with(repo: Path, name: str, message: str) -> str:
    git(repo, "checkout", "-q", "-b", name)
    (repo / f"{name}.txt").write_text(name)
    git(repo, "add", f"{name}.txt")
    git(repo, "commit", "-qm", message)
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", name)
    return git(repo, "rev-parse", "HEAD")


def test_a_merge_branchs_revert_counts_once_against_that_change(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    m1 = branch_with(repo, "a", f"Revert \"x\"\n\nThis reverts commit {'a' * 40}.")
    m2 = branch_with(repo, "b", f"Revert \"y\"\n\nThis reverts commit {'b' * 64}.")
    counts = candidates.reverts(repo, [m1, m2])
    assert counts == {m1: 1, m2: 1}


def test_a_revert_reachable_from_two_changes_counts_once_against_the_earlier(tmp_path: Path) -> None:
    # Two pair changes share a base, so the later one's range holds the earlier one's revert too (K11).
    repo = init_repo(tmp_path / "r")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "s.txt").write_text("s")
    git(repo, "add", "s.txt")
    git(repo, "commit", "-qm", f"Revert\n\nThis reverts commit {'c' * 40}.")
    first = f"{base}...{git(repo, 'rev-parse', 'HEAD')}"
    (repo / "l.txt").write_text("l")
    git(repo, "add", "l.txt")
    git(repo, "commit", "-qm", "later work")
    second = f"{base}...{git(repo, 'rev-parse', 'HEAD')}"
    assert candidates.reverts(repo, [first, second]) == {first: 1, second: 0}


def test_a_revert_before_the_change_is_not_its_own(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    (repo / "old.txt").write_text("o")
    git(repo, "add", "old.txt")
    git(repo, "commit", "-qm", f"Revert\n\nThis reverts commit {'c' * 40}.")
    m = branch_with(repo, "x", "plain work")
    assert candidates.reverts(repo, [m]) == {m: 0}


def test_a_crlf_revert_line_counts(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    git(repo, "checkout", "-q", "-b", "x")
    (repo / "x.txt").write_text("x")
    git(repo, "add", "x.txt")
    git(repo, "commit", "-q", "--cleanup=verbatim", "-m", f"Revert\r\n\r\nThis reverts commit {'a' * 40}.\r\n")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "x")
    m = git(repo, "rev-parse", "HEAD")
    assert candidates.reverts(repo, [m]) == {m: 1}


@pytest.mark.parametrize("message", ["mentions This reverts commit " + "d" * 40 + " in passing",
                                     "This reverts commit deadbeef.", "This reverts commit " + "e" * 41,
                                     "Note: This reverts commit " + "f" * 40 + "."])
def test_only_an_anchored_hex_revert_line_counts(tmp_path: Path, message: str) -> None:
    repo = init_repo(tmp_path / "r")
    m = branch_with(repo, "x", f"Subject\n\n{message}")
    assert candidates.reverts(repo, [m]) == {m: 0}


def test_window_counts_sum_the_five_kinds(tmp_path: Path) -> None:
    per_change = [
        # gather_change's counts: rounds[phase] = {"entries": review entries, "rejected": REJECTED or FAIL ones}
        {"counts": {"friction": {"rejection": 1}, "rounds": {"CODE_REVIEW": {"entries": 2, "rejected": 1}}},
         "items": ["80"], "missed": [{"kind": "real-bug", "caught_by": "code-review", "missed_by": "plan-review"}]},
        {"counts": {"friction": {"rejection": 2}, "rounds": {"CODE_REVIEW": {"entries": 1, "rejected": 0}}},
         "items": ["93"], "missed": []},
    ]
    total = candidates.window_counts(per_change, reverts={"x": 1, "y": 0})
    assert total["friction"] == {"rejection": 3}
    assert total["rejections"] == {"CODE_REVIEW": 1}
    assert total["missed_later"] == {"plan-review": 1}
    assert total["rounds_per_item"] == 1.5
    assert total["reverts"] == 1


def test_rounds_are_per_distinct_item_and_only_a_named_missed_by_counts() -> None:
    per_change = [
        {"counts": {"rounds": {"CODE_REVIEW": {"entries": 2, "rejected": 0}}}, "items": ["80"],
         "missed": [{"kind": "real-bug", "caught_by": "code-review", "missed_by": None}]},
        {"counts": {"rounds": {"CODE_REVIEW": {"entries": 2, "rejected": 0}}}, "items": ["80"], "missed": []},
        {"counts": {"rounds": {"CODE_REVIEW": {"entries": 2, "rejected": 0}}}, "items": [], "missed": []},
    ]
    total = candidates.window_counts(per_change, reverts={})
    assert total["rounds_per_item"] == 3.0       # 6 entries over item 80 and the item-less change
    assert total["missed_later"] == {}


def test_rates_round_to_three_places_and_keep_rounds_per_item() -> None:
    out = candidates.rates({"rejections": {"X": 1}, "rounds_per_item": 1.23456, "reverts": 2}, 3)
    assert out == {"rejections": {"X": 0.333}, "rounds_per_item": 1.235, "reverts": 0.667}


def test_trends_cover_keys_in_either_window_and_round() -> None:
    now = {"rejections": {"A": 0.3}, "friction": {}}
    before = {"rejections": {"B": 0.1}, "friction": {"rejection": 0.2}}
    assert candidates.trends(now, before) == {"rejections": {"A": 0.3, "B": -0.1}, "friction": {"rejection": -0.2}}
    assert candidates.trends({"reverts": 0.3}, {"reverts": 0.1}) == {"reverts": 0.2}
