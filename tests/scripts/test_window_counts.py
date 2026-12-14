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
    repo = init_repo(tmp_path / "r")
    git(repo, "checkout", "-q", "-b", "shared")
    (repo / "s.txt").write_text("s")
    git(repo, "add", "s.txt")
    git(repo, "commit", "-qm", f"Revert\n\nThis reverts commit {'c' * 40}.")
    git(repo, "checkout", "-q", "-b", "later", "shared")
    (repo / "l.txt").write_text("l")
    git(repo, "add", "l.txt")
    git(repo, "commit", "-qm", "later work")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "shared")
    first = git(repo, "rev-parse", "HEAD")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "later")
    second = git(repo, "rev-parse", "HEAD")
    assert candidates.reverts(repo, [first, second]) == {first: 1, second: 0}


@pytest.mark.parametrize("message", ["mentions This reverts commit " + "d" * 40 + " in passing",
                                     "This reverts commit deadbeef.", "This reverts commit " + "e" * 41])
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
