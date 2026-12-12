"""running-retrospectives' gather.py --change: one finished change's log lines, read from git (#80, D2)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import git, init, isolated, set_mode  # noqa: F401 (autouse isolation)

GATHER = REPO / "skills" / "running-retrospectives" / "scripts" / "gather.py"  # noqa: F405


def run_line(item: str, friction: list | None = None) -> str:
    return json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": item, "skill": "build",
                       "triage": {"size": "small", "risk_class": "low"}, "reviews": {"CODE_REVIEW": 1},
                       "findings": {}, "tokens": {}, "friction": friction or []})


def review_line(item: str) -> str:
    return json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": item, "skill": "reviewing-code",
                       "phase": "CODE_REVIEW", "round": 1, "verdict": "APPROVED", "orchestrator": "m",
                       "reviewer_model": "m", "independence": "fresh-context", "risk_class": "low", "findings": []})


def add(repo: Path, name: str, *lines: str, message: str = "log") -> str:
    with (repo / name).open("a", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in lines))
    git(repo, "add", name)
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def gather(repo: Path, *args: str, rc: int = 0) -> dict | str:
    result = subprocess.run([sys.executable, str(GATHER), *args], cwd=repo, capture_output=True, text=True,
                            encoding="utf-8")
    assert result.returncode == rc, result.stdout + result.stderr
    return json.loads(result.stdout) if rc == 0 else result.stdout + result.stderr


@pytest.fixture
def main_repo(tmp_path: Path) -> Path:
    repo = init(tmp_path / "repo", branch="main")
    (repo / ".gitattributes").write_text(".review_log.jsonl merge=union\n.run_records.jsonl merge=union\n",
                                         encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    return repo


def merge(repo: Path, branch: str) -> str:
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", branch)
    return git(repo, "rev-parse", "HEAD")


def test_a_merge_reads_the_lines_its_branch_added(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "b")
    add(main_repo, ".review_log.jsonl", review_line("b-item"))
    add(main_repo, ".run_records.jsonl", run_line("b-item"))
    rev = merge(main_repo, "b")
    out = gather(main_repo, "--change", rev)
    assert out["log_lines"] == 2 and out["removed"] == 0
    assert out["items"] == ["b-item"]
    assert [r["item_id"] for r in out["runs"]] == ["b-item"]
    assert [r["item_id"] for r in out["reviews"]] == ["b-item"]
    assert out["counts"]["runs"] == 1
    assert out["scope"] == f"change:{rev}"
    assert out["change"]["spec"] == rev and out["change"]["base"] == git(main_repo, "rev-parse", f"{rev}^1")
    assert "cutoff" not in out and "since" not in out


def test_only_the_branchs_lines_are_read_after_union_merges(main_repo: Path) -> None:
    add(main_repo, ".run_records.jsonl", run_line("base"))
    git(main_repo, "checkout", "-q", "-b", "b")
    add(main_repo, ".run_records.jsonl", run_line("b-item"))
    git(main_repo, "checkout", "-q", "main")
    add(main_repo, ".run_records.jsonl", run_line("main-later"))
    git(main_repo, "checkout", "-q", "b")
    git(main_repo, "merge", "-q", "--no-edit", "main")
    rev = merge(main_repo, "b")
    out = gather(main_repo, "--change", rev)
    assert out["items"] == ["b-item"] and out["log_lines"] == 1


def test_a_merge_with_no_log_lines(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "docs")
    (main_repo / "README.md").write_text("hi\n", encoding="utf-8")
    git(main_repo, "add", "README.md")
    git(main_repo, "commit", "-qm", "docs")
    out = gather(main_repo, "--change", merge(main_repo, "docs"))
    assert out["log_lines"] == 0 and out["items"] == [] and out["runs"] == [] and out["reviews"] == []


def test_a_change_to_the_run_records_only(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "r")
    add(main_repo, ".run_records.jsonl", run_line("r-item"))
    out = gather(main_repo, "--change", merge(main_repo, "r"))
    assert [r["item_id"] for r in out["runs"]] == ["r-item"] and out["reviews"] == []


def test_the_range_form_reads_an_unmerged_branch(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "c")
    add(main_repo, ".run_records.jsonl", run_line("c-item"))
    git(main_repo, "checkout", "-q", "main")
    out = gather(main_repo, "--change", "main...c")
    assert out["items"] == ["c-item"]
    assert out["scope"] == "change:main...c"


def test_the_range_form_ignores_main_merged_into_the_branch(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "c")
    add(main_repo, ".run_records.jsonl", run_line("c-item"))
    git(main_repo, "checkout", "-q", "main")
    add(main_repo, ".run_records.jsonl", run_line("main-later"))
    git(main_repo, "checkout", "-q", "c")
    git(main_repo, "merge", "-q", "--no-edit", "main")
    git(main_repo, "checkout", "-q", "main")
    out = gather(main_repo, "--change", "main...c")
    assert out["items"] == ["c-item"]


def test_a_single_parent_commit_reports_its_parents(main_repo: Path) -> None:
    rev = add(main_repo, ".run_records.jsonl", run_line("squash"))
    out = gather(main_repo, "--change", rev)
    assert out["change"]["parents"] == 1 and out["items"] == ["squash"]


def test_a_malformed_line_starting_with_plus_is_counted(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "pp")
    add(main_repo, ".run_records.jsonl", "++not json")
    out = gather(main_repo, "--change", merge(main_repo, "pp"))
    assert out["log_lines"] == 1 and out["malformed"] == 1


def test_unrelated_histories_exit_2(main_repo: Path, tmp_path: Path) -> None:
    git(main_repo, "checkout", "-q", "--orphan", "other")
    git(main_repo, "commit", "-q", "--allow-empty", "-m", "other root")
    git(main_repo, "checkout", "-q", "main")
    text = gather(main_repo, "--change", "main...other", rc=2)
    assert "share no history" in text


def test_a_fast_forward_is_read_with_the_range_form(main_repo: Path) -> None:
    before = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "d")
    add(main_repo, ".run_records.jsonl", run_line("d-1"))
    add(main_repo, ".review_log.jsonl", review_line("d-1"))
    add(main_repo, ".run_records.jsonl", run_line("d-2"))
    git(main_repo, "checkout", "-q", "main")
    git(main_repo, "merge", "-q", "--ff-only", "d")
    after = git(main_repo, "rev-parse", "HEAD")
    out = gather(main_repo, "--change", f"{before}...{after}")
    assert out["items"] == ["d-1", "d-2"] and out["log_lines"] == 3


def test_a_moved_line_counts_in_neither(main_repo: Path) -> None:
    add(main_repo, ".run_records.jsonl", run_line("one"), run_line("two"))
    git(main_repo, "checkout", "-q", "-b", "m")
    (main_repo / ".run_records.jsonl").write_text(run_line("two") + "\n" + run_line("one") + "\n", encoding="utf-8")
    git(main_repo, "commit", "-qam", "reorder")
    out = gather(main_repo, "--change", merge(main_repo, "m"))
    assert out["log_lines"] == 0 and out["removed"] == 0


def test_a_crlf_only_rewrite_counts_in_neither(main_repo: Path) -> None:
    git(main_repo, "config", "core.autocrlf", "false")
    add(main_repo, ".run_records.jsonl", run_line("one"), run_line("two"))
    git(main_repo, "checkout", "-q", "-b", "crlf")
    (main_repo / ".run_records.jsonl").write_bytes((run_line("one") + "\r\n" + run_line("two") + "\r\n").encode())
    git(main_repo, "commit", "-qam", "crlf")
    out = gather(main_repo, "--change", merge(main_repo, "crlf"))
    assert out["log_lines"] == 0 and out["removed"] == 0


def test_a_crlf_to_lf_rewrite_counts_in_neither(main_repo: Path) -> None:
    git(main_repo, "config", "core.autocrlf", "false")
    (main_repo / ".run_records.jsonl").write_bytes((run_line("one") + "\r\n" + run_line("two") + "\r\n").encode())
    git(main_repo, "add", ".run_records.jsonl")
    git(main_repo, "commit", "-qm", "crlf")
    git(main_repo, "checkout", "-q", "-b", "lf")
    (main_repo / ".run_records.jsonl").write_bytes((run_line("one") + "\n" + run_line("two") + "\n").encode())
    git(main_repo, "commit", "-qam", "lf")
    out = gather(main_repo, "--change", merge(main_repo, "lf"))
    assert out["log_lines"] == 0 and out["removed"] == 0


def test_a_removed_line_is_counted_and_not_read(main_repo: Path) -> None:
    add(main_repo, ".run_records.jsonl", run_line("one"), run_line("two"))
    git(main_repo, "checkout", "-q", "-b", "rm")
    (main_repo / ".run_records.jsonl").write_text(run_line("one") + "\n", encoding="utf-8")
    git(main_repo, "commit", "-qam", "drop")
    out = gather(main_repo, "--change", merge(main_repo, "rm"))
    assert out["removed"] == 1 and out["runs"] == []


def test_malformed_added_lines_are_counted(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "bad")
    add(main_repo, ".run_records.jsonl", "{not json", run_line("ok"))
    out = gather(main_repo, "--change", merge(main_repo, "bad"))
    assert out["malformed"] == 1 and out["log_lines"] == 2 and out["items"] == ["ok"]


def test_the_root_commit_is_diffed_against_the_empty_tree(tmp_path: Path) -> None:
    repo = tmp_path / "fresh"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    rev = add(repo, ".run_records.jsonl", run_line("first"))
    out = gather(repo, "--change", rev)
    assert out["items"] == ["first"]


def test_a_shallow_clone_missing_the_parent_exits_2(main_repo: Path, tmp_path: Path) -> None:
    add(main_repo, ".run_records.jsonl", run_line("old-1"), run_line("old-2"))
    git(main_repo, "checkout", "-q", "-b", "sh")
    add(main_repo, ".run_records.jsonl", run_line("sh-item"))
    merge(main_repo, "sh")
    clone = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{main_repo}", str(clone))
    assert git(clone, "rev-parse", "--is-shallow-repository") == "true"
    text = gather(clone, "--change", "HEAD", rc=2)
    assert "shallow" in text and "git fetch --deepen=1" in text


def test_a_log_marked_diff_is_still_read(main_repo: Path) -> None:
    (main_repo / ".gitattributes").write_text(".run_records.jsonl -diff\n", encoding="utf-8")
    git(main_repo, "add", ".gitattributes")
    git(main_repo, "commit", "-qm", "binary attrs")
    git(main_repo, "checkout", "-q", "-b", "bin")
    add(main_repo, ".run_records.jsonl", run_line("bin-item"))
    out = gather(main_repo, "--change", merge(main_repo, "bin"))
    assert out["items"] == ["bin-item"] and out["log_lines"] == 1


def test_a_subdirectory_finds_the_logs(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "s")
    add(main_repo, ".run_records.jsonl", run_line("s-item"))
    rev = merge(main_repo, "s")
    (main_repo / "sub").mkdir()
    result = subprocess.run([sys.executable, str(GATHER), "--change", rev], cwd=main_repo / "sub",
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["items"] == ["s-item"]


@pytest.mark.parametrize(("args", "needle"), [
    (("--change", "nope"), "nope"),
    (("--change", "main..main"), "..."),
    (("--change=-x...HEAD",), "-x"),
    (("--change", "HEAD", "--item", "x"), "--item"),
    (("--change", "HEAD", "--all"), "--all"),
    (("--change", "HEAD", "--runs", "r.jsonl"), "--runs"),
    (("--change", "HEAD", "--log", "l.jsonl"), "--log"),
    (("--change", "...HEAD"), "empty side"),
    (("--change", "HEAD..."), "empty side"),
], ids=["unknown", "two dots", "option-like", "item", "all", "runs", "log", "empty side", "empty head side"])
def test_bad_arguments_exit_2_with_one_line(main_repo: Path, args: tuple[str, ...], needle: str) -> None:
    text = gather(main_repo, *args, rc=2)
    assert needle in text


def test_main_checkout_exits_2(main_repo: Path) -> None:
    set_mode(main_repo, "main-checkout")
    text = gather(main_repo, "--change", "HEAD", rc=2)
    assert "main-checkout" in text


def test_the_range_form_diffs_from_the_merge_base(main_repo: Path) -> None:
    split = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "c")
    add(main_repo, ".run_records.jsonl", run_line("c-item"))
    git(main_repo, "checkout", "-q", "main")
    add(main_repo, ".run_records.jsonl", run_line("main-later"))
    out = gather(main_repo, "--change", "main...c")
    assert out["change"]["base"] == split
    assert out["items"] == ["c-item"] and out["log_lines"] == 1 and out["removed"] == 0


def test_a_merge_commit_reports_two_parents(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "two")
    add(main_repo, ".run_records.jsonl", run_line("two"))
    assert gather(main_repo, "--change", merge(main_repo, "two"))["change"]["parents"] == 2


def test_items_list_run_records_first_then_review_entries(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "o")
    add(main_repo, ".review_log.jsonl", review_line("rev-only"))
    add(main_repo, ".run_records.jsonl", run_line("run-z"), run_line("run-a"))
    out = gather(main_repo, "--change", merge(main_repo, "o"))
    assert out["items"] == ["run-z", "run-a", "rev-only"]


def test_outside_git_exits_2(tmp_path: Path) -> None:
    (tmp_path / "plain").mkdir()
    text = gather(tmp_path / "plain", "--change", "HEAD", rc=2)
    assert "needs a git repository" in text


def marker_line() -> str:
    return json.dumps({"ts": "2026-01-02T00:00:00Z", "item_id": "all", "skill": "running-retrospectives",
                       "triage": None, "reviews": {}, "findings": {}, "tokens": {}, "friction": [],
                       "cutoff": {"runs": 0, "reviews": 0}})


def test_change_items_leave_out_the_marker_id(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "mk")
    add(main_repo, ".run_records.jsonl", marker_line(), run_line("132"))
    out = gather(main_repo, "--change", merge(main_repo, "mk"))
    assert out["items"] == ["132"]
    assert out["counts"]["runs"] == 1
    assert [r["item_id"] for r in out["runs"]] == ["all", "132"]


def test_a_review_for_an_item_named_all_is_left_out_too(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "rv")
    add(main_repo, ".review_log.jsonl", review_line("all"), review_line("80"))
    out = gather(main_repo, "--change", merge(main_repo, "rv"))
    assert out["items"] == ["80"]


def test_an_id_that_only_contains_all_stays_in_items(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "ia")
    add(main_repo, ".run_records.jsonl", marker_line(), run_line("install-80"), run_line("All"))
    out = gather(main_repo, "--change", merge(main_repo, "ia"))
    assert out["items"] == ["install-80", "All"]
