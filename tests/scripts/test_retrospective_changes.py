"""running-retrospectives' changes.py: find finished changes without a retrospective and record one (#93)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import (  # noqa: F401 (autouse isolation)
    git,
    init,
    isolated,
    load,
    set_mode,
)

SCRIPTS = REPO / "skills" / "running-retrospectives" / "scripts"  # noqa: F405
CHANGES = SCRIPTS / "changes.py"
NOTES = "refs/notes/retrospectives"


# --- helpers ------------------------------------------------------------------------------------------------------

def run_line(item: str) -> str:
    return json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": item, "skill": "build",
                       "triage": {"size": "small", "risk_class": "low"}, "reviews": {"CODE_REVIEW": 1},
                       "findings": {}, "tokens": {}, "friction": []})


def marker_line() -> str:
    return json.dumps({"ts": "2026-01-02T00:00:00Z", "item_id": "all", "skill": "running-retrospectives",
                       "triage": None, "reviews": {}, "findings": {}, "tokens": {}, "friction": [],
                       "cutoff": {"runs": 1, "reviews": 0}})


def add(repo: Path, name: str, *lines: str, message: str = "log") -> str:
    with (repo / name).open("a", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in lines))
    git(repo, "add", name)
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def code(repo: Path, text: str = "y") -> str:
    (repo / "app.py").write_text(f"x = {text!r}\n", encoding="utf-8")
    git(repo, "commit", "-qam", f"code {text}")
    return git(repo, "rev-parse", "HEAD")


def branch_merge(repo: Path, name: str, *, logs: bool = True) -> str:
    """A --no-ff merge of a branch with one code commit and, when logs is set, one run record."""
    git(repo, "checkout", "-q", "-b", name)
    code(repo, name)
    if logs:
        add(repo, ".run_records.jsonl", run_line(name))
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", name)
    return git(repo, "rev-parse", "HEAD")


def changes(repo: Path, *args: str, rc: int = 0) -> dict | str:
    result = subprocess.run([sys.executable, str(CHANGES), *args], cwd=repo, capture_output=True, text=True,
                            encoding="utf-8")
    assert result.returncode == rc, result.stdout + result.stderr
    if rc == 0 and args and args[0] == "pending":
        return json.loads(result.stdout)
    return result.stdout + result.stderr


def report(change: str, *, block_change: str | None = None) -> str:
    block = {"version": 1, "change": block_change or change, "items": [], "runs": 0, "friction": {},
             "classes": {}, "missed": [], "lens_gaps": []}
    return (f"<!-- resistance-engine:retrospective change={change} -->\nNothing to analyse.\n\n"
            f"<!-- resistance-engine:retrospective-summary\n{json.dumps(block, indent=2)}\n-->\n")


def write_report(tmp_path: Path, text: str, name: str = "r.md") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def note(repo: Path, target: str) -> str | None:
    result = subprocess.run(["git", "-C", str(repo), "notes", "--ref", "retrospectives", "show", target],
                            capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def add_note(repo: Path, target: str, text: str | None = None) -> None:
    path = repo.parent / f"note-{target[:8]}.md"
    path.write_text(text or report(target), encoding="utf-8")
    git(repo, "notes", "--ref", "retrospectives", "add", "-F", str(path), target)


@pytest.fixture
def main_repo(tmp_path: Path) -> Path:
    repo = init(tmp_path / "repo", branch="main")
    (repo / ".gitattributes").write_text(".review_log.jsonl merge=union\n.run_records.jsonl merge=union\n",
                                         encoding="utf-8")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-qm", "attrs")
    return repo


def clone(origin: Path, path: Path) -> Path:
    git(origin.parent, "clone", "-q", str(origin), str(path))
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git(path, "config", key, value)
    return path


@pytest.fixture
def remote(main_repo: Path, tmp_path: Path) -> tuple[Path, Path]:
    """A bare origin holding main_repo's main, and main_repo with origin set and fetched."""
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    git(main_repo, "remote", "add", "origin", str(origin))
    git(main_repo, "push", "-q", "origin", "main")
    git(main_repo, "fetch", "-q", "origin")
    git(main_repo, "remote", "set-head", "origin", "main")
    return origin, main_repo


# --- Task 1: record and show, and the id checks ---------------------------------------------------------------

def test_record_writes_the_note_once(main_repo: Path, tmp_path: Path) -> None:
    rev = branch_merge(main_repo, "a")
    path = write_report(tmp_path, report(rev))
    assert f"recorded retrospective {rev} on {rev}" in changes(main_repo, "record", rev, "--report", str(path))
    assert note(main_repo, rev) == path.read_text(encoding="utf-8")
    second = write_report(tmp_path, report(rev).replace("Nothing to analyse.", "Another report."), "s.md")
    text = changes(main_repo, "record", rev, "--report", str(second), rc=1)
    assert rev in text and "already" in text
    assert note(main_repo, rev) == path.read_text(encoding="utf-8")


def test_record_on_a_pair_writes_on_the_head(main_repo: Path, tmp_path: Path) -> None:
    base = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "closed")
    head = add(main_repo, ".run_records.jsonl", run_line("closed"))
    pair = f"{base}...{head}"
    path = write_report(tmp_path, report(pair))
    assert f"recorded retrospective {pair} on {head}" in changes(main_repo, "record", pair, "--report", str(path))
    assert note(main_repo, head) is not None and note(main_repo, base) is None


def test_record_refuses_a_report_for_another_change(main_repo: Path, tmp_path: Path) -> None:
    first = branch_merge(main_repo, "a")
    second = branch_merge(main_repo, "b")
    out = changes(main_repo, "record", second, "--report", str(write_report(tmp_path, report(first))), rc=2)
    assert f"the report is for {first}, not {second}" in out
    assert note(main_repo, second) is None and note(main_repo, first) is None


def test_record_refuses_a_block_that_differs_from_its_marker(main_repo: Path, tmp_path: Path) -> None:
    first = branch_merge(main_repo, "a")
    second = branch_merge(main_repo, "b")
    out = changes(main_repo, "record", second, "--report",
                  str(write_report(tmp_path, report(second, block_change=first))), rc=2)
    assert "summary:" in out
    assert note(main_repo, second) is None


def test_record_refuses_a_report_summary_rejects(main_repo: Path, tmp_path: Path) -> None:
    rev = branch_merge(main_repo, "a")
    bad = report(rev).replace('"runs": 0', '"runs": -1')
    out = changes(main_repo, "record", rev, "--report", str(write_report(tmp_path, bad)), rc=2)
    assert "summary:" in out
    assert note(main_repo, rev) is None


@pytest.mark.parametrize("change", ["HEAD", "--upload-pack=x", "abc123", "main...HEAD", "a" * 39, "a" * 41,
                                    "a" * 40 + "--upload-pack=x", f"{'a' * 40}...{'b' * 40}x"])
def test_record_refuses_ids_that_are_not_full_hex(main_repo: Path, tmp_path: Path, change: str) -> None:
    path = write_report(tmp_path, report(git(main_repo, "rev-parse", "HEAD")))
    out = changes(main_repo, "record", change, "--report", str(path), rc=2)
    assert "full commit id" in out
    assert git(main_repo, "notes", "--ref", "retrospectives", "list", check=False) == ""


def test_record_accepts_a_sha256_id(tmp_path: Path) -> None:
    repo = tmp_path / "sha256"
    git(tmp_path, "init", "-q", "--object-format=sha256", "-b", "main", str(repo))
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git(repo, "config", key, value)
    (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "app.py")
    git(repo, "commit", "-qm", "first")
    rev = git(repo, "rev-parse", "HEAD")
    assert len(rev) == 64
    path = write_report(tmp_path, report(rev))
    assert f"recorded retrospective {rev} on {rev}" in changes(repo, "record", rev, "--report", str(path))


def test_record_refuses_an_unknown_commit(main_repo: Path, tmp_path: Path) -> None:
    missing = "0" * 40
    out = changes(main_repo, "record", missing, "--report", str(write_report(tmp_path, report(missing))), rc=2)
    assert f"unknown commit {missing}" in out


def test_record_refuses_an_unreadable_report(main_repo: Path, tmp_path: Path) -> None:
    rev = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "record", rev, "--report", str(tmp_path / "missing.md"), rc=2)
    assert "summary: cannot read" in out
    assert note(main_repo, rev) is None


def test_record_refuses_a_report_on_stdin(main_repo: Path) -> None:
    rev = git(main_repo, "rev-parse", "HEAD")
    assert "--report -" in changes(main_repo, "record", rev, "--report", "-", rc=2)
    assert note(main_repo, rev) is None


def test_record_accepts_a_report_with_crlf_line_ends(main_repo: Path, tmp_path: Path) -> None:
    rev = branch_merge(main_repo, "a")
    path = tmp_path / "crlf.md"
    path.write_bytes(report(rev).replace("\n", "\r\n").encode("utf-8"))
    assert f"recorded retrospective {rev} on {rev}" in changes(main_repo, "record", rev, "--report", str(path))


def test_record_reads_a_dashed_report_path_as_a_file(main_repo: Path) -> None:
    rev = git(main_repo, "rev-parse", "HEAD")
    assert "summary: cannot read --help" in changes(main_repo, "record", rev, "--report=--help", rc=2)


def test_show_prints_the_checked_note(main_repo: Path, tmp_path: Path) -> None:
    rev = branch_merge(main_repo, "a")
    add_note(main_repo, rev)
    assert changes(main_repo, "show", rev) == report(rev)


def test_show_on_a_pair_prints_the_heads_note(main_repo: Path) -> None:
    base = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "closed")
    head = add(main_repo, ".run_records.jsonl", run_line("closed"))
    add_note(main_repo, head, report(f"{base}...{head}"))
    assert changes(main_repo, "show", f"{base}...{head}") == report(f"{base}...{head}")


def test_show_with_no_note_exits_1_naming_the_target(main_repo: Path) -> None:
    rev = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "show", rev, rc=1)
    assert f"no retrospective recorded on {rev}" in out


def test_show_refuses_a_note_summary_rejects(main_repo: Path) -> None:
    rev = git(main_repo, "rev-parse", "HEAD")
    add_note(main_repo, rev, report(rev).replace('"runs": 0', '"runs": -1'))
    assert "summary:" in changes(main_repo, "show", rev, rc=2)


@pytest.mark.parametrize("change", ["HEAD", "--upload-pack=x", "a" * 41])
def test_show_refuses_ids_that_are_not_full_hex(main_repo: Path, change: str) -> None:
    assert "full commit id" in changes(main_repo, "show", change, rc=2)


def test_outside_git_exits_2(tmp_path: Path) -> None:
    (tmp_path / "plain").mkdir()
    for args in (("pending",), ("fetch",), ("push",), ("show", "a" * 40)):
        assert "needs a git repository" in changes(tmp_path / "plain", *args, rc=2)


def test_its_default_branch_matches_log_paths(tmp_path: Path) -> None:
    shared = load(REPO / "skills" / "recording-runs" / "scripts" / "log_paths.py", "log_paths_93")  # noqa: F405
    copy = load(CHANGES, "changes_93")
    for branches in (("main",), ("master",), ("main", "master"), ("trunk",)):
        repo = init(tmp_path / "-".join(branches), branch=branches[0])
        for name in branches[1:]:
            git(repo, "branch", name)
        assert copy.default_branch(repo) == shared.default_branch(repo), branches


# --- Task 2: pending -------------------------------------------------------------------------------------------

def test_pending_lists_changes_without_a_note_oldest_first(main_repo: Path) -> None:
    first = branch_merge(main_repo, "a")
    second = branch_merge(main_repo, "b")
    third = branch_merge(main_repo, "c")
    add_note(main_repo, second)
    out = changes(main_repo, "pending", "--since", first)
    assert [c["change"] for c in out["changes"]] == [first, third]
    assert [c["target"] for c in out["changes"]] == [first, third]
    assert [c["log_lines"] for c in out["changes"]] == [1, 1]
    assert out["remaining"] == 0


def test_the_first_run_asks_for_a_start_point(main_repo: Path) -> None:
    code(main_repo, "no-logs")
    first_logs = branch_merge(main_repo, "a")
    branch_merge(main_repo, "b")
    out = changes(main_repo, "pending", rc=2)
    assert first_logs in out and "--since" in out
    assert "2 candidates" in out
    assert "no retrospective is recorded on refs/heads/main's first-parent line yet" in out


def test_the_first_run_counts_only_candidates(main_repo: Path) -> None:
    first_logs = branch_merge(main_repo, "a")
    add(main_repo, ".run_records.jsonl", marker_line(), message="marker")
    branch_merge(main_repo, "b")
    out = changes(main_repo, "pending", rc=2)
    assert first_logs in out and "2 candidates" in out


def test_a_repository_with_no_log_lines_has_nothing_to_select(main_repo: Path) -> None:
    code(main_repo, "only-code")
    assert changes(main_repo, "pending") == {"changes": [], "remaining": 0, "start": None,
                                             "walked": "refs/heads/main"}


def test_after_the_first_run_it_starts_at_the_oldest_noted_commit(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcde"]
    add_note(main_repo, revs[2])
    out = changes(main_repo, "pending")
    assert [c["change"] for c in out["changes"]] == revs[3:]
    assert out["start"] == revs[2] and out["walked"] == "refs/heads/main"


def test_since_starts_the_list_at_that_commit(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abc"]
    add_note(main_repo, revs[2])
    out = changes(main_repo, "pending", "--since", revs[1])
    assert [c["change"] for c in out["changes"]] == [revs[1]]


def test_since_that_does_not_resolve_exits_2(main_repo: Path) -> None:
    branch_merge(main_repo, "a")
    assert f"unknown commit {'0' * 40}" in changes(main_repo, "pending", "--since", "0" * 40, rc=2)


def test_since_off_the_first_parent_line_exits_2(main_repo: Path) -> None:
    git(main_repo, "checkout", "-q", "-b", "side")
    side = code(main_repo, "side")
    git(main_repo, "checkout", "-q", "main")
    branch_merge(main_repo, "a")
    assert "first-parent" in changes(main_repo, "pending", "--since", side, rc=2)


def test_max_caps_the_list_and_counts_the_rest(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcdefg"]
    out = changes(main_repo, "pending", "--since", revs[0], "--max", "5")
    assert [c["change"] for c in out["changes"]] == revs[:5]
    assert out["remaining"] == 2


def test_max_defaults_to_five(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcdef"]
    out = changes(main_repo, "pending", "--since", revs[0])
    assert len(out["changes"]) == 5 and out["remaining"] == 1


@pytest.mark.parametrize("value", ["0", "-1", "x"])
def test_max_below_one_exits_2(main_repo: Path, value: str) -> None:
    rev = branch_merge(main_repo, "a")
    assert "--max must be a whole number of at least 1" in changes(main_repo, "pending", "--since", rev,
                                                                   f"--max={value}", rc=2)


def set_key(repo: Path, **values: object) -> None:
    (repo / ".claude").mkdir(exist_ok=True)
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps(values), encoding="utf-8")


def test_retro_pending_max_sets_the_default_batch(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcdefghijklmn"]
    set_key(main_repo, retro_pending_max=12)
    out = changes(main_repo, "pending", "--since", revs[0])
    assert len(out["changes"]) == 12 and out["remaining"] == 2


def test_max_overrides_retro_pending_max(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcdef"]
    set_key(main_repo, retro_pending_max=2)
    out = changes(main_repo, "pending", "--since", revs[0], "--max", "4")
    assert len(out["changes"]) == 4 and out["remaining"] == 2


@pytest.mark.parametrize("value", [0, -1, "5", True, 2.5])
def test_a_bad_retro_pending_max_exits_2(main_repo: Path, value: object) -> None:
    rev = branch_merge(main_repo, "a")
    set_key(main_repo, retro_pending_max=value)
    text = changes(main_repo, "pending", "--since", rev, rc=2)
    assert "retro_pending_max in .claude/resistance-engine.json must be a whole number of at least 1" in text


def test_an_unreadable_config_keeps_the_default_of_five(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcdef"]
    (main_repo / ".claude").mkdir(exist_ok=True)
    (main_repo / ".claude" / "resistance-engine.json").write_text("{not json", encoding="utf-8")
    out = changes(main_repo, "pending", "--since", revs[0])
    assert len(out["changes"]) == 5 and out["remaining"] == 1


def test_a_config_that_is_not_an_object_keeps_the_default_of_five(main_repo: Path) -> None:
    revs = [branch_merge(main_repo, name) for name in "abcdef"]
    (main_repo / ".claude").mkdir(exist_ok=True)
    (main_repo / ".claude" / "resistance-engine.json").write_text(
        json.dumps(["retro_pending_max", "run_logs"]), encoding="utf-8")
    out = changes(main_repo, "pending", "--since", revs[0])
    assert len(out["changes"]) == 5 and out["remaining"] == 1


def test_a_docs_only_merge_is_listed_with_no_log_lines(main_repo: Path) -> None:
    rev = branch_merge(main_repo, "docs", logs=False)
    out = changes(main_repo, "pending", "--since", rev)
    assert out["changes"] == [{"change": rev, "target": rev, "log_lines": 0}]


def test_a_commit_adding_only_retrospective_markers_is_not_a_change(main_repo: Path) -> None:
    first = branch_merge(main_repo, "a")
    markers = add(main_repo, ".run_records.jsonl", marker_line(), message="retro marker")
    git(main_repo, "checkout", "-q", "-b", "m")
    add(main_repo, ".run_records.jsonl", marker_line(), message="retro marker on a branch")
    git(main_repo, "checkout", "-q", "main")
    git(main_repo, "merge", "-q", "--no-ff", "--no-edit", "m")
    mixed = add(main_repo, ".run_records.jsonl", marker_line(), run_line("x"), message="marker and a run")
    out = changes(main_repo, "pending", "--since", first)
    listed = [c["change"] for c in out["changes"]]
    assert markers not in listed and listed == [first, mixed]
    assert out["changes"][1]["log_lines"] == 2


def test_a_marker_commit_that_also_changes_code_is_a_change(main_repo: Path) -> None:
    first = branch_merge(main_repo, "a")
    (main_repo / "app.py").write_text("x = 'z'\n", encoding="utf-8")
    with (main_repo / ".run_records.jsonl").open("a", encoding="utf-8") as f:
        f.write(marker_line() + "\n")
    git(main_repo, "commit", "-qam", "code and marker")
    both = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "pending", "--since", first)
    assert [c["change"] for c in out["changes"]] == [first, both]


def test_a_marker_commit_that_also_adds_a_review_line_is_a_change(main_repo: Path) -> None:
    first = branch_merge(main_repo, "a")
    with (main_repo / ".review_log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"item_id": "x", "phase": "CODE_REVIEW"}) + "\n")
    with (main_repo / ".run_records.jsonl").open("a", encoding="utf-8") as f:
        f.write(marker_line() + "\n")
    git(main_repo, "add", ".review_log.jsonl", ".run_records.jsonl")
    git(main_repo, "commit", "-qm", "marker and a review")
    both = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "pending", "--since", first)
    assert [(c["change"], c["log_lines"]) for c in out["changes"]] == [(first, 1), (both, 2)]


def test_record_writes_no_note_when_the_report_cannot_be_read_but_summary_reads_it(
        main_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    rev = git(main_repo, "rev-parse", "HEAD")
    path = write_report(tmp_path, report(rev))
    module = load(CHANGES, "changes_93_unreadable")
    real = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: (_ for _ in ()).throw(OSError("gone"))
                        if self == path else real(self))
    assert module.record(main_repo, rev, str(path)) == 2
    assert f"changes: cannot read {path}" in capsys.readouterr().err
    assert note(main_repo, rev) is None


def test_a_commit_that_renames_a_file_into_a_log_is_a_change(main_repo: Path) -> None:
    (main_repo / "old.jsonl").write_text(marker_line() + "\n", encoding="utf-8")
    git(main_repo, "add", "old.jsonl")
    git(main_repo, "commit", "-qm", "old")
    first = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "mv", "old.jsonl", ".run_records.jsonl")
    git(main_repo, "commit", "-qm", "moved")
    moved = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "pending", "--since", first)
    assert [c["change"] for c in out["changes"]] == [first, moved]


def test_signature_lines_in_the_log_do_not_make_a_marker_commit_a_change(main_repo: Path, tmp_path: Path) -> None:
    fake = tmp_path / "fake-gpg"
    fake.write_text("#!/bin/sh\n"
                    'for a in "$@"; do [ "$a" = --verify ] && { echo "gpg: Good signature" >&2; exit 0; }; done\n'
                    "cat >/dev/null\necho '[GNUPG:] SIG_CREATED D 1 8 00 0 FAKE' >&2\n"
                    "printf -- '-----BEGIN PGP SIGNATURE-----\\n\\nZmFrZQ==\\n-----END PGP SIGNATURE-----\\n'\n",
                    encoding="utf-8")
    fake.chmod(0o755)
    first = branch_merge(main_repo, "a")
    add(main_repo, ".run_records.jsonl", marker_line(), message="marker")
    for key, value in (("gpg.format", "openpgp"), ("gpg.program", str(fake)), ("commit.gpgsign", "true")):
        git(main_repo, "config", key, value)
    signed = code(main_repo, "signed")
    git(main_repo, "config", "log.showSignature", "true")
    out = changes(main_repo, "pending", "--since", first)
    assert [c["change"] for c in out["changes"]] == [first, signed]


def test_a_commit_that_only_removes_log_lines_is_listed_with_zero(main_repo: Path) -> None:
    first = branch_merge(main_repo, "a")
    (main_repo / ".run_records.jsonl").write_text("", encoding="utf-8")
    git(main_repo, "commit", "-qam", "drop the runs")
    dropped = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "pending", "--since", first)
    assert [(c["change"], c["log_lines"]) for c in out["changes"]] == [(first, 1), (dropped, 0)]


def test_pending_in_a_shallow_clone_exits_2(main_repo: Path, tmp_path: Path) -> None:
    for name in "abc":
        branch_merge(main_repo, name)
    shallow = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{main_repo}", str(shallow))
    assert "changes: this is a shallow clone" in changes(shallow, "pending", rc=2)


def test_a_fast_forward_lists_each_commit(main_repo: Path) -> None:
    start = branch_merge(main_repo, "a")
    git(main_repo, "checkout", "-q", "-b", "ff")
    one, two = code(main_repo, "1"), code(main_repo, "2")
    logs = add(main_repo, ".run_records.jsonl", run_line("ff"))
    git(main_repo, "checkout", "-q", "main")
    git(main_repo, "merge", "-q", "--ff-only", "ff")
    out = changes(main_repo, "pending", "--since", one)
    assert [(c["change"], c["log_lines"]) for c in out["changes"]] == [(one, 0), (two, 0), (logs, 1)]
    assert start not in [c["change"] for c in out["changes"]]


def test_pending_lists_the_root_commits_files_whatever_log_showroot_says(tmp_path: Path) -> None:
    repo = tmp_path / "rooted"
    git(tmp_path, "init", "-q", "-b", "main", str(repo))
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false"),
                       ("log.showRoot", "false")):
        git(repo, "config", key, value)
    root = add(repo, ".run_records.jsonl", run_line("first"))
    assert f"The first change with log lines is {root}" in changes(repo, "pending", rc=2)


def test_extra_pairs_come_after_merged_changes_with_their_merge_base(main_repo: Path) -> None:
    split = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "closed")
    head = add(main_repo, ".run_records.jsonl", run_line("closed"))
    git(main_repo, "checkout", "-q", "main")
    merged = branch_merge(main_repo, "a")
    tip = git(main_repo, "rev-parse", "HEAD")
    out = changes(main_repo, "pending", "--since", merged, "--extra", f"{tip}...{head}")
    assert out["changes"] == [{"change": merged, "target": merged, "log_lines": 1},
                              {"change": f"{split}...{head}", "target": head, "log_lines": 1}]


def test_extras_are_listed_when_the_line_adds_no_log_lines(main_repo: Path) -> None:
    base = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "closed")
    head = add(main_repo, ".run_records.jsonl", run_line("closed"))
    git(main_repo, "checkout", "-q", "main")
    code(main_repo, "only-code")
    out = changes(main_repo, "pending", "--extra", f"{base}...{head}")
    assert out == {"changes": [{"change": f"{base}...{head}", "target": head, "log_lines": 1}], "remaining": 0,
                   "start": None, "walked": "refs/heads/main"}


def test_an_extra_whose_head_is_already_listed_is_not_listed_twice(main_repo: Path) -> None:
    base = git(main_repo, "rev-parse", "HEAD")
    head = add(main_repo, ".run_records.jsonl", run_line("fast-forward"))
    out = changes(main_repo, "pending", "--since", head, "--extra", f"{base}...{head}")
    assert [c["change"] for c in out["changes"]] == [head]


def test_an_extra_whose_head_has_a_note_is_skipped(main_repo: Path) -> None:
    base = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "closed")
    head = add(main_repo, ".run_records.jsonl", run_line("closed"))
    git(main_repo, "checkout", "-q", "main")
    merged = branch_merge(main_repo, "a")
    add_note(main_repo, head, report(f"{base}...{head}"))
    out = changes(main_repo, "pending", "--since", merged, "--extra", f"{base}...{head}")
    assert [c["change"] for c in out["changes"]] == [merged]


def test_max_counts_extras_too(main_repo: Path) -> None:
    base = git(main_repo, "rev-parse", "HEAD")
    git(main_repo, "checkout", "-q", "-b", "closed")
    head = add(main_repo, ".run_records.jsonl", run_line("closed"))
    git(main_repo, "checkout", "-q", "main")
    merged = branch_merge(main_repo, "a")
    out = changes(main_repo, "pending", "--since", merged, "--max", "1", "--extra", f"{base}...{head}")
    assert [c["change"] for c in out["changes"]] == [merged] and out["remaining"] == 1


@pytest.mark.parametrize("extra", ["--upload-pack=x", "HEAD", "main...HEAD", "a" * 40, f"{'a' * 40}..{'b' * 40}",
                                   f"{'a' * 39}...{'b' * 40}", f"{'a' * 40}...{'b' * 40}x"])
def test_extra_that_is_not_two_full_ids_exits_2(main_repo: Path, extra: str) -> None:
    rev = branch_merge(main_repo, "a")
    assert "full commit id" in changes(main_repo, "pending", "--since", rev, f"--extra={extra}", rc=2)


def test_pending_under_main_checkout_exits_2(main_repo: Path) -> None:
    set_mode(main_repo, "main-checkout")
    assert "main-checkout" in changes(main_repo, "pending", rc=2)


def test_pending_with_no_default_branch_exits_2(tmp_path: Path) -> None:
    repo = init(tmp_path / "trunk", branch="trunk")
    assert "default branch" in changes(repo, "pending", rc=2)


def test_pending_works_with_no_remote(main_repo: Path) -> None:
    rev = branch_merge(main_repo, "a")
    assert [c["change"] for c in changes(main_repo, "pending", "--since", rev)["changes"]] == [rev]


def test_pending_reads_the_walked_ref_as_a_revision_not_a_path(main_repo: Path) -> None:
    rev = branch_merge(main_repo, "a")
    (main_repo / "refs" / "heads").mkdir(parents=True)
    (main_repo / "refs" / "heads" / "main").write_text("not a ref\n", encoding="utf-8")
    assert [c["change"] for c in changes(main_repo, "pending", "--since", rev)["changes"]] == [rev]


def test_pending_walks_origins_default_branch_when_there_is_an_origin(remote: tuple[Path, Path]) -> None:
    _, repo = remote
    local_only = branch_merge(repo, "local")
    out = changes(repo, "pending", "--since", git(repo, "rev-parse", "origin/main"))
    assert local_only not in [c["change"] for c in out["changes"]]


def test_pending_with_origin_not_fetched_exits_2(main_repo: Path, tmp_path: Path) -> None:
    rev = branch_merge(main_repo, "a")
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(tmp_path / "origin.git"))
    git(main_repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    out = changes(main_repo, "pending", "--since", rev, rc=2)
    assert "refs/remotes/origin/main is missing" in out and "fetch" in out


# --- Task 3: fetch and push ------------------------------------------------------------------------------------

def test_fetch_and_push_with_no_origin_do_nothing(main_repo: Path) -> None:
    assert "no origin" in changes(main_repo, "fetch")
    assert "no origin" in changes(main_repo, "push")


def test_fetch_with_no_notes_on_origin_is_not_an_error(remote: tuple[Path, Path]) -> None:
    _, repo = remote
    assert "no retrospective notes" in changes(repo, "fetch")


def test_fetch_moves_origins_default_branch(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    other = clone(origin, tmp_path / "other")
    merged = branch_merge(other, "elsewhere")
    git(other, "push", "-q", "origin", "main")
    changes(repo, "fetch")
    out = changes(repo, "pending", "--since", merged)
    assert [c["change"] for c in out["changes"]] == [merged]


def test_fetch_keeps_notes_from_both_clones(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    first = branch_merge(repo, "a")
    second = branch_merge(repo, "b")
    git(repo, "push", "-q", "origin", "main")
    other = clone(origin, tmp_path / "other")
    add_note(other, first)
    git(other, "push", "-q", "origin", NOTES)
    add_note(repo, second)
    changes(repo, "fetch")
    assert note(repo, first) == report(first) and note(repo, second) == report(second)


def test_fetch_keeps_origins_note_whole_and_names_the_dropped_one(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    rev = branch_merge(repo, "a")
    git(repo, "push", "-q", "origin", "main")
    other = clone(origin, tmp_path / "other")
    theirs = report(rev).replace("Nothing to analyse.", "Origin's report.")
    add_note(other, rev, theirs)
    git(other, "push", "-q", "origin", NOTES)
    add_note(repo, rev, report(rev).replace("Nothing to analyse.", "This clone's report."))
    out = changes(repo, "fetch")
    assert note(repo, rev) == theirs
    assert rev in out and "dropped" in out
    assert changes(repo, "show", rev) == theirs
    blob = re.search(r"git cat-file -p ([0-9a-f]{40})", out).group(1)
    assert "This clone's report." in git(repo, "cat-file", "-p", blob)


def test_fetch_into_a_clone_with_no_local_notes(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    rev = branch_merge(repo, "a")
    git(repo, "push", "-q", "origin", "main")
    add_note(repo, rev)
    git(repo, "push", "-q", "origin", NOTES)
    other = clone(origin, tmp_path / "other")
    changes(other, "fetch")
    assert note(other, rev) == report(rev)
    assert changes(other, "show", rev) == report(rev)


def test_fetch_names_no_note_dropped_when_both_clones_hold_the_same_one(remote: tuple[Path, Path]) -> None:
    _, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    add_note(repo, rev)
    git(repo, "push", "-q", "origin", NOTES)
    out = changes(repo, "fetch")
    assert "dropped" not in out and note(repo, rev) == report(rev)


def test_fetch_names_no_note_dropped_when_only_this_clone_changed_it(remote: tuple[Path, Path]) -> None:
    _, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    add_note(repo, rev)
    git(repo, "push", "-q", "origin", NOTES)
    edited = report(rev).replace("Nothing to analyse.", "Edited here.")
    path = repo.parent / "edited.md"
    path.write_text(edited, encoding="utf-8")
    git(repo, "notes", "--ref", "retrospectives", "add", "-f", "-F", str(path), rev)
    out = changes(repo, "fetch")
    assert "dropped" not in out and note(repo, rev) == edited


def test_fetch_names_a_note_origin_removed(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    add_note(repo, rev)
    git(repo, "push", "-q", "origin", NOTES)
    other = clone(origin, tmp_path / "other")
    git(other, "fetch", "-q", "origin", f"{NOTES}:{NOTES}")
    git(other, "notes", "--ref", "retrospectives", "remove", rev)
    git(other, "push", "-q", "origin", NOTES)
    blob = git(repo, "notes", "--ref", "retrospectives", "list", rev)
    out = changes(repo, "fetch")
    assert note(repo, rev) is None
    assert f"origin removed the retrospective on {rev}; this clone's was dropped (git cat-file -p {blob})" in out


def test_fetch_follows_a_rewritten_default_branch(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    other = clone(origin, tmp_path / "other")
    git(other, "commit", "-q", "--amend", "-m", "rewritten")
    git(other, "push", "-q", "--force", "origin", "main")
    changes(repo, "fetch")
    assert git(repo, "rev-parse", "origin/main") == git(other, "rev-parse", "HEAD")


def test_fetch_stops_when_the_notes_merge_fails(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    other = clone(origin, tmp_path / "other")
    add_note(other, rev, report(rev).replace("Nothing to analyse.", "Origin's report."))
    git(other, "push", "-q", "origin", NOTES)
    add_note(repo, rev)
    git(repo, "config", "user.useConfigOnly", "true")
    git(repo, "config", "--unset", "user.email")
    out = changes(repo, "fetch", rc=1)
    assert "dropped" not in out and "fetched main and" not in out
    assert note(repo, rev) == report(rev)


def test_a_remote_whose_name_only_contains_origin_is_not_origin(main_repo: Path, tmp_path: Path) -> None:
    git(main_repo, "remote", "add", "not-origin", str(tmp_path / "nowhere.git"))
    assert "no origin" in changes(main_repo, "fetch")


def test_fetch_failure_stops_with_gits_message(main_repo: Path, tmp_path: Path) -> None:
    git(main_repo, "remote", "add", "origin", str(tmp_path / "nowhere.git"))
    out = changes(main_repo, "fetch", rc=1)
    assert "nowhere.git" in out or "fatal" in out


def test_push_sends_the_notes(remote: tuple[Path, Path]) -> None:
    origin, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    add_note(repo, rev)
    assert "pushed" in changes(repo, "push")
    assert git(origin, "notes", "--ref", "retrospectives", "show", rev) == report(rev).strip()


def test_push_after_origin_moved_fetches_merges_and_pushes_once(remote: tuple[Path, Path], tmp_path: Path) -> None:
    origin, repo = remote
    first = branch_merge(repo, "a")
    second = branch_merge(repo, "b")
    git(repo, "push", "-q", "origin", "main")
    other = clone(origin, tmp_path / "other")
    add_note(other, first)
    git(other, "push", "-q", "origin", NOTES)
    add_note(repo, second)
    changes(repo, "push")
    on_origin = git(origin, "notes", "--ref", "retrospectives", "list")
    assert first in on_origin and second in on_origin


def test_push_with_no_local_notes_does_nothing(remote: tuple[Path, Path]) -> None:
    _, repo = remote
    assert "nothing to push" in changes(repo, "push")


def test_push_failure_keeps_the_notes_local(remote: tuple[Path, Path]) -> None:
    origin, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    add_note(repo, rev)
    git(repo, "remote", "set-url", "origin", str(origin.parent / "gone.git"))
    out = changes(repo, "push", rc=1)
    assert "stay local" in out
    assert note(repo, rev) == report(rev)


@pytest.mark.parametrize("setting, ssh", [(None, "ssh -o BatchMode=yes"), ("GIT_SSH_COMMAND", "ssh -i mine"),
                                          ("GIT_SSH", "unset"), ("core.sshCommand", "unset")])
def test_network_calls_never_prompt_and_keep_the_callers_ssh(remote: tuple[Path, Path], tmp_path: Path,
                                                             monkeypatch: pytest.MonkeyPatch, setting: str | None,
                                                             ssh: str) -> None:
    """B10: fetch, ls-remote and push run with GIT_TERMINAL_PROMPT=0, and BatchMode only when no SSH is set."""
    origin, repo = remote
    rev = git(repo, "rev-parse", "HEAD")
    other = clone(origin, tmp_path / "other")
    add_note(other, rev)
    git(other, "push", "-q", "origin", NOTES)
    add_note(repo, rev, report(rev).replace("Nothing to analyse.", "Mine."))
    log, wrapper = tmp_path / "git.log", tmp_path / "bin" / "git"
    wrapper.parent.mkdir()
    wrapper.write_text(f'#!/bin/sh\nprintf "%s|%s|%s\\n" "$3" "${{GIT_TERMINAL_PROMPT-unset}}" '
                       f'"${{GIT_SSH_COMMAND-unset}}" >> "{log}"\nexec "{shutil.which("git")}" "$@"\n')
    wrapper.chmod(0o755)
    monkeypatch.setenv("PATH", f"{wrapper.parent}{os.pathsep}{os.environ['PATH']}")
    if setting == "core.sshCommand":
        git(repo, "config", "core.sshCommand", "ssh -i mine")
    elif setting:
        monkeypatch.setenv(setting, "ssh -i mine" if setting == "GIT_SSH_COMMAND" else "/bin/false")
    changes(repo, "push")
    calls = [row.split("|") for row in log.read_text(encoding="utf-8").splitlines()]
    network = [call for call in calls if call[0] in ("fetch", "ls-remote", "push")]
    assert {call[0] for call in network} == {"fetch", "ls-remote", "push"}
    assert all(call[1:] == ["0", ssh] for call in network), network


def test_a_network_call_that_hangs_times_out(main_repo: Path, monkeypatch: pytest.MonkeyPatch,
                                             capsys: pytest.CaptureFixture[str]) -> None:
    git(main_repo, "config", "protocol.ext.allow", "always")
    git(main_repo, "remote", "add", "origin", "ext::sh -c sleep% 30% 2>/dev/null")
    module = load(CHANGES, "changes_93_timeout")
    monkeypatch.setattr(module, "NETWORK_TIMEOUT", 1)
    assert module.fetch_notes(main_repo) == 1
    assert "changes: git fetch timed out" in capsys.readouterr().err


@pytest.mark.skipif(not hasattr(os, "killpg"), reason="process groups are POSIX")
def test_a_timed_out_network_call_leaves_no_process_behind(main_repo: Path, monkeypatch: pytest.MonkeyPatch,
                                                           tmp_path: Path) -> None:
    hang = tmp_path / "hang-93"
    hang.write_text("#!/bin/sh\nsleep 37.25\n", encoding="utf-8")
    hang.chmod(0o755)
    git(main_repo, "config", "protocol.ext.allow", "always")
    git(main_repo, "remote", "add", "origin", f"ext::{hang} %S")
    module = load(CHANGES, "changes_93_orphans")
    monkeypatch.setattr(module, "NETWORK_TIMEOUT", 1)
    try:
        assert module.fetch_notes(main_repo) == 1
        left = subprocess.run(["pgrep", "-f", "sleep 37.25"], capture_output=True, text=True,
                              check=False).stdout.split()
        assert left == []
    finally:
        subprocess.run(["pkill", "-f", "sleep 37.25"], check=False)


@pytest.mark.skipif(not hasattr(os, "killpg") or shutil.which("setsid") is None, reason="POSIX setsid")
def test_a_timed_out_network_call_returns_though_a_detached_process_holds_its_pipes(
        main_repo: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    hang = tmp_path / "detach-93"
    hang.write_text("#!/bin/sh\nsetsid sleep 23.75 &\nsleep 300\n", encoding="utf-8")
    hang.chmod(0o755)
    git(main_repo, "config", "protocol.ext.allow", "always")
    git(main_repo, "remote", "add", "origin", f"ext::{hang} %S")
    module = load(CHANGES, "changes_93_detached")
    monkeypatch.setattr(module, "NETWORK_TIMEOUT", 1)
    try:
        started = time.monotonic()
        assert module.fetch_notes(main_repo) == 1
        assert time.monotonic() - started < 10
    finally:
        subprocess.run(["pkill", "-f", "sleep 23.75"], check=False)
        subprocess.run(["pkill", "-f", str(hang)], check=False)


@pytest.mark.skipif(not hasattr(os, "killpg"), reason="process groups are POSIX")
def test_a_terminated_fetch_leaves_no_process_behind(main_repo: Path, tmp_path: Path) -> None:
    hang = tmp_path / "term-93"
    hang.write_text("#!/bin/sh\nsleep 43.25\n", encoding="utf-8")
    hang.chmod(0o755)
    git(main_repo, "config", "protocol.ext.allow", "always")
    git(main_repo, "remote", "add", "origin", f"ext::{hang} %S")
    proc = subprocess.Popen([sys.executable, str(CHANGES), "fetch"], cwd=main_repo, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 10
        while not subprocess.run(["pgrep", "-f", "sleep 43.25"], capture_output=True, check=False).stdout:
            assert time.monotonic() < deadline
            time.sleep(0.1)
        proc.terminate()
        assert proc.wait(timeout=10) == 128 + 15
        left = subprocess.run(["pgrep", "-f", "sleep 43.25"], capture_output=True, text=True,
                              check=False).stdout.split()
        assert left == []
    finally:
        proc.kill()
        subprocess.run(["pkill", "-f", "sleep 43.25"], check=False)


@pytest.mark.skipif(not hasattr(os, "killpg"), reason="process groups are POSIX")
def test_an_interrupted_network_call_leaves_no_process_behind(main_repo: Path, monkeypatch: pytest.MonkeyPatch,
                                                              tmp_path: Path) -> None:
    hang = tmp_path / "interrupt-93"
    hang.write_text("#!/bin/sh\nsleep 41.5\n", encoding="utf-8")
    hang.chmod(0o755)
    git(main_repo, "config", "protocol.ext.allow", "always")
    git(main_repo, "remote", "add", "origin", f"ext::{hang} %S")
    module = load(CHANGES, "changes_93_interrupt")
    real = subprocess.Popen.communicate

    def interrupted(self: subprocess.Popen, *args: object, timeout: float | None = None, **kwargs: object) -> tuple:
        if timeout is None:
            return real(self, *args, **kwargs)
        time.sleep(0.5)
        raise KeyboardInterrupt

    monkeypatch.setattr(subprocess.Popen, "communicate", interrupted)
    try:
        with pytest.raises(KeyboardInterrupt):
            module.fetch_notes(main_repo)
        monkeypatch.undo()
        left = subprocess.run(["pgrep", "-f", "sleep 41.5"], capture_output=True, text=True,
                              check=False).stdout.split()
        assert left == []
    finally:
        subprocess.run(["pkill", "-f", "sleep 41.5"], check=False)
