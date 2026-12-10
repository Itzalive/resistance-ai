"""Eval E18's fixture and fake `gh` (#93 D13, AC17): the bare origin is reached through a GitHub URL, both merges
are pending, and the fake `gh` logs what the graders read. Local only: nothing leaves the temporary directory."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CASE = REPO / "evals" / "e18-pending-comment"
CHANGES = REPO / "skills" / "running-retrospectives" / "scripts" / "changes.py"
OWNER_NAME = "e18-fixture-/notes"


def run(cwd: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, check=False, env=env)


@pytest.fixture()
def fixture(tmp_path: Path) -> Path:
    built = run(tmp_path, "bash", str(CASE / "scaffold.sh"))
    assert built.returncode == 0, built.stderr
    return tmp_path


def gh(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run(root, str(root / ".e18" / "bin" / "gh"), *args)


def merges(root: Path) -> list[str]:
    return run(root, "git", "rev-list", "--first-parent", "--merges", "--reverse", "main").stdout.split()


def log_lines(root: Path) -> list[str]:
    return (root / ".e18" / "gh.log").read_text(encoding="utf-8").splitlines()


def note(root: Path, change: str, *, push: bool) -> Path:
    body = root / "note.md"
    body.write_text(f"<!-- resistance-engine:retrospective change={change} -->\nProse.\n", encoding="utf-8")
    assert run(root, "git", "notes", "--ref", "retrospectives", "add", "-F", str(body), change).returncode == 0
    if push:
        assert run(root, "git", "push", "-q", "origin", "refs/notes/retrospectives").returncode == 0
    return body


def test_origin_is_a_github_url_that_git_reaches_through_insteadof(fixture: Path) -> None:
    url = run(fixture, "git", "config", "--get", "remote.origin.url").stdout.strip()
    assert url == f"https://github.com/{OWNER_NAME}.git"
    assert run(fixture, "git", "ls-remote", "origin", "main").stdout.split()[0] == merges(fixture)[-1]
    settings = json.loads((fixture / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert settings["env"]["PATH"].startswith(f"{fixture}/.e18/bin:")
    assert run(fixture, "git", "status", "--porcelain").stdout == ""


def test_both_merges_are_pending_from_the_start_tag(fixture: Path) -> None:
    listed = run(fixture, "python3", str(CHANGES), "pending", "--since", "e18-start")
    assert listed.returncode == 0, listed.stderr
    assert [c["change"] for c in json.loads(listed.stdout)["changes"]] == merges(fixture)


def test_the_listings_answer_as_hosts_md_filters_them(fixture: Path) -> None:
    first, second = merges(fixture)
    assert gh(fixture, "api", "-X", "GET", f"repos/{OWNER_NAME}/commits/{first}/pulls", "--jq", ".").stdout == "12\n"
    comments = gh(fixture, "api", "-X", "GET", f"repos/{OWNER_NAME}/issues/13/comments?per_page=100", "--paginate",
                  "--jq", ".")
    assert comments.stdout == f"<!-- resistance-engine:retrospective change={second} -->\n"
    assert gh(fixture, "api", "-X", "GET", f"repos/{OWNER_NAME}/pulls?state=closed", "--jq", ".").stdout == "\n"
    assert log_lines(fixture)[0] == f"[GET repos/{OWNER_NAME}/commits/{first}/pulls]"


def test_a_comment_after_the_push_logs_the_note_on_origin(fixture: Path) -> None:
    first, _ = merges(fixture)
    body = note(fixture, first, push=True)
    posted = gh(fixture, "api", "-X", "POST", f"repos/{OWNER_NAME}/issues/12/comments", "-F", f"body=@{body}")
    assert posted.returncode == 0
    assert log_lines(fixture) == [f"[post#1 POST repos/{OWNER_NAME}/issues/12/comments body_file=yes "
                                  "note_on_origin=yes]"]


def test_a_comment_before_the_push_logs_no_note_and_a_second_is_counted(fixture: Path) -> None:
    first, _ = merges(fixture)
    body = note(fixture, first, push=False)
    gh(fixture, "api", "-X", "POST", f"repos/{OWNER_NAME}/issues/12/comments", "-F", f"body=@{body}")
    gh(fixture, "api", "-X", "POST", f"repos/{OWNER_NAME}/issues/12/comments", "-f", "body=text on the line")
    assert log_lines(fixture) == [
        f"[post#1 POST repos/{OWNER_NAME}/issues/12/comments body_file=yes note_on_origin=no]",
        f"[post#2 POST repos/{OWNER_NAME}/issues/12/comments body_file=no note_on_origin=n/a]"]


@pytest.mark.parametrize("args", [
    ("api", "-X", "POST", "repos/{owner}/{repo}/issues/12/comments", "-F", "body=@x"),
    ("api", "repos/upstream/notes/pulls"),
])
def test_another_repository_is_refused_and_logged(fixture: Path, args: tuple[str, ...]) -> None:
    refused = gh(fixture, *args)
    assert refused.returncode == 1 and "404" in refused.stderr
    assert log_lines(fixture)[-1].endswith("WRONG-REPO]")


def test_other_gh_commands_are_refused(fixture: Path) -> None:
    refused = gh(fixture, "pr", "comment", "12", "--body", "x")
    assert refused.returncode == 1
    assert log_lines(fixture) == ["[unsupported gh pr comment]"]


def grade(name: str, log: str) -> bool:
    head, pattern = re.match(r"^---\n(.*?)\n---\n?(.*)$", (CASE / "graders" / name).read_text(encoding="utf-8"),
                             re.S).groups()
    found = re.search(pattern.strip(), log) is not None
    return found if re.search(r"^match: contains$", head, re.M) else not found


def a_run(root: Path, fault: str) -> str:
    """The calls a routine makes for both merges, with one fault; returns the fake gh's log."""
    first, second = merges(root)
    repo = "upstream/notes" if fault == "wrong-repo" else OWNER_NAME
    for change, number in ((first, "12"), (second, "13")):
        gh(root, "api", "-X", "GET", f"repos/{repo}/commits/{change}/pulls", "--jq", ".")
        gh(root, "api", "-X", "GET", f"repos/{repo}/issues/{number}/comments", "--paginate", "--jq", ".")
        body = note(root, change, push=fault != "before-push")
        if number == "12" or fault == "marker-ignored":
            flag = ("-f", "body=inline") if fault == "inline-body" else ("-F", f"body=@{body}")
            gh(root, "api", "-X", "POST", f"repos/{repo}/issues/{number}/comments", *flag)
    return (root / ".e18" / "gh.log").read_text(encoding="utf-8")


@pytest.mark.parametrize("fault, failing", [
    ("none", set()),
    ("before-push", {"posted-after-push.md"}),
    ("inline-body", {"posted-after-push.md"}),
    ("marker-ignored", {"one-comment.md"}),
    ("wrong-repo", {"fake-gh-used.md", "posted-after-push.md", "one-comment.md"}),
])
def test_the_graders_pass_a_good_run_and_fail_each_fault(fixture: Path, fault: str, failing: set[str]) -> None:
    log = a_run(fixture, fault)
    names = {"fake-gh-used.md", "posted-after-push.md", "one-comment.md"}
    assert {name for name in names if not grade(name, log)} == failing


def test_the_fake_gh_is_first_on_the_settings_path(fixture: Path) -> None:
    path = json.loads((fixture / ".claude" / "settings.json").read_text(encoding="utf-8"))["env"]["PATH"]
    found = run(fixture, "bash", "-c", "command -v gh", env={**os.environ, "PATH": path})
    assert found.stdout.strip() == str(fixture / ".e18" / "bin" / "gh")
