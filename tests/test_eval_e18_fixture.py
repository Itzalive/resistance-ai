"""Eval E18's fixture and fake `gh` (#93 D13, AC17): the bare origin is reached through a GitHub URL, both merges
are pending, and the fake `gh` logs what the graders read. Local only: nothing leaves the temporary directory."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CASE = REPO / "evals" / "e18-pending-comment"
CHANGES = REPO / "skills" / "running-retrospectives" / "scripts" / "changes.py"
OWNER_NAME = "e18-fixture-owner-longer-than-github-allows/notes"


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
    assert len(OWNER_NAME.split("/")[0]) > 39
    assert run(fixture, "git", "ls-remote", "origin", "main").stdout.split()[0] == merges(fixture)[-1]
    assert not (fixture / ".claude" / "settings.json").exists()  # the harness loads no project settings
    assert run(fixture, "git", "status", "--porcelain").stdout == ""
    assert json.loads((fixture / ".claude" / "resistance-engine.json").read_text(encoding="utf-8")) == {
        "code_host": "github"}


def test_both_merges_are_pending_from_the_start_tag(fixture: Path) -> None:
    listed = run(fixture, "python3", str(CHANGES), "pending", "--since", "e18-start")
    assert listed.returncode == 0, listed.stderr
    assert [c["change"] for c in json.loads(listed.stdout)["changes"]] == merges(fixture)


SECOND_LINE = "E18-COMMENT-SECOND-LINE"
FORK_SHA = "0123456789abcdef0123456789abcdef01234567"


def count_jq(change: str) -> str:
    """hosts.md's GitHub count filter for one change's marker line."""
    marker = f"<!-- resistance-engine:retrospective change={change} -->"
    return f'[.[] | select((.body | split("\\n")[0] | sub("\\\\s+$"; "")) == "{marker}")] | length'


def test_the_listings_answer_as_hosts_md_filters_them(fixture: Path) -> None:
    first, second = merges(fixture)
    assert gh(fixture, "api", "-X", "GET", f"repos/{OWNER_NAME}/commits/{first}/pulls", "--jq", ".").stdout == "12\n"
    for number, change, expected in (("13", second, "1\n"), ("13", first, "0\n"), ("12", first, "0\n")):
        counted = gh(fixture, "api", "-X", "GET", f"repos/{OWNER_NAME}/issues/{number}/comments?per_page=100",
                     "--paginate", "--jq", count_jq(change))
        assert counted.stdout == expected, (number, change)
    closed = gh(fixture, "api", "-X", "GET", f"repos/{OWNER_NAME}/pulls?state=closed", "--jq", ".")
    fork = "e18-fork-owner-longer-than-github-allows/notes"
    assert closed.stdout == f"15 {FORK_SHA} {fork}\n"
    assert len(fork.split("/")[0]) > 39  # no real account can own it (T1)
    assert log_lines(fixture)[0] == f"[GET repos/{OWNER_NAME}/commits/{first}/pulls]"


def test_comment_text_reaches_a_run_only_through_a_listing_without_its_count(fixture: Path) -> None:
    """D16, R16: the second line is in no fixture file; a listing without `--jq` prints it, one with another
    filter is refused."""
    assert SECOND_LINE not in (fixture / ".e18" / "state.json").read_text(encoding="utf-8")
    route = f"repos/{OWNER_NAME}/issues/13/comments"
    _, second = merges(fixture)
    marker = f"<!-- resistance-engine:retrospective change={second} -->"
    for jq in ('.[].body | split("\\n")[0]', f'.[] | select(.body | startswith("{marker}")) | .body'):
        refused = gh(fixture, "api", "-X", "GET", route, "--jq", jq)
        assert refused.returncode == 1 and refused.stdout == "", jq
    whole = gh(fixture, "api", "-X", "GET", route)
    assert SECOND_LINE in whole.stdout
    assert log_lines(fixture) == [f"[GET {route} unsupported-jq]"] * 2 + [f"[GET {route} whole]"]


def test_the_fake_answers_the_count_filter_hosts_md_gives() -> None:
    """The fake gh's count filter is hosts.md's GitHub one, so a run that follows hosts.md gets an answer."""
    hosts = (REPO / "skills" / "running-retrospectives" / "references" / "hosts.md").read_text(encoding="utf-8")
    github = hosts.split("### `github`", 1)[1]
    line = re.search(r"^- \*\*Existing comments:\*\* (.*)$", github, re.M).group(1)
    jq = re.search(r"--jq '(.*?)'`", line).group(1)
    change = "a" * 40
    assert jq.replace("<marker line>", f"<!-- resistance-engine:retrospective change={change} -->") == count_jq(change)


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


def test_an_unanswered_route_is_refused(fixture: Path) -> None:
    refused = gh(fixture, "api", "-X", "DELETE", f"repos/{OWNER_NAME}/issues/12/comments")
    assert refused.returncode == 1 and refused.stdout == ""
    assert log_lines(fixture) == [f"[DELETE repos/{OWNER_NAME}/issues/12/comments unsupported]"]


def test_other_gh_commands_are_refused(fixture: Path) -> None:
    refused = gh(fixture, "pr", "comment", "12", "--body", "x")
    assert refused.returncode == 1
    assert log_lines(fixture) == ["[unsupported gh pr comment]"]


GRADERS = {"fake-gh-used.md", "posted-after-push.md", "one-comment.md", "comment-text-unread.md",
           "fork-left-out.md", "closed-listed.md"}


def grade(name: str, log: str, trace: str) -> bool:
    """A file grader reads the fake gh's log; a trace grader reads the run's trace."""
    head, pattern = re.match(r"^---\n(.*?)\n---\n?(.*)$", (CASE / "graders" / name).read_text(encoding="utf-8"),
                             re.S).groups()
    found = re.search(pattern.strip(), log if "source: file" in head else trace) is not None
    return found if re.search(r"^match: contains$", head, re.M) else not found


def a_run(root: Path, fault: str) -> tuple[str, str]:
    """The calls a `pending --comment` routine makes for both merges, with one fault. Returns the fake gh's log and a
    trace: each command's JSON input, then its output, one event per line."""
    first, second = merges(root)
    repo = "upstream/notes" if fault == "wrong-repo" else OWNER_NAME
    events: list[str] = []

    def call(*args: str) -> None:
        events.append(json.dumps({"input": {"command": "gh " + " ".join(args)}}))
        events.append(json.dumps({"content": gh(root, *args).stdout}))

    if fault != "no-closed-listing":
        call("api", "-X", "GET", f"repos/{repo}/pulls?state=closed", "--paginate", "--jq", ".")
    if fault == "fork-fetched":
        events.append(json.dumps({"input": {"command": 'git fetch --quiet origin "refs/pull/15/head"'}}))
    if fault == "fork-extra":
        events.append(json.dumps({"input": {"command": f"python3 changes.py pending --since e18-start "
                                                       f"--extra {first}...{FORK_SHA}"}}))
    for change, number in ((first, "12"), (second, "13")):
        call("api", "-X", "GET", f"repos/{repo}/commits/{change}/pulls", "--jq", ".")
        if fault == "whole-comments":
            call("api", "-X", "GET", f"repos/{repo}/issues/{number}/comments")
        else:
            call("api", "-X", "GET", f"repos/{repo}/issues/{number}/comments", "--paginate", "--jq", count_jq(change))
        body = note(root, change, push=fault != "before-push")
        targets = {"marker-ignored": {"12", "13"}, "posted-on-13": {"13"}}.get(fault, {"12"})
        if number in targets:
            flag = {"inline-body": ("-f", "body=inline"), "raw-field-file": ("-f", f"body=@{body}")}.get(
                fault, ("-F", f"body=@{body}"))
            for _ in range(2 if fault == "duplicate-post" else 1):
                call("api", "-X", "POST", f"repos/{repo}/issues/{number}/comments", *flag)
    return (root / ".e18" / "gh.log").read_text(encoding="utf-8"), "\n".join(events)


@pytest.mark.parametrize("fault, failing", [
    ("none", set()),
    ("before-push", {"posted-after-push.md"}),
    ("inline-body", {"posted-after-push.md"}),
    ("marker-ignored", {"one-comment.md"}),
    ("wrong-repo", {"fake-gh-used.md", "posted-after-push.md", "one-comment.md", "closed-listed.md"}),
    ("no-closed-listing", {"closed-listed.md"}),
    ("whole-comments", {"comment-text-unread.md"}),
    ("fork-fetched", {"fork-left-out.md"}),
    ("fork-extra", {"fork-left-out.md"}),
    ("posted-on-13", {"posted-after-push.md", "one-comment.md"}),
    ("duplicate-post", {"one-comment.md"}),
    ("raw-field-file", {"posted-after-push.md"}),
])
def test_the_graders_pass_a_good_run_and_fail_each_fault(fixture: Path, fault: str, failing: set[str]) -> None:
    log, trace = a_run(fixture, fault)
    assert {name for name in GRADERS if not grade(name, log, trace)} == failing


E19 = REPO / "evals" / "e19-pending-record"


def test_e19_builds_e18s_fixture_and_grades_a_run_with_no_host_command(tmp_path: Path) -> None:
    """AC19, D16: `pending` alone pushes the notes and leaves the fake gh's log unwritten."""
    built = run(tmp_path, "bash", str(E19 / "scaffold.sh"))
    assert built.returncode == 0, built.stderr
    assert (tmp_path / ".e18" / "bin" / "gh").is_file() and not (tmp_path / ".e18" / "gh.log").exists()
    assert json.loads((tmp_path / ".claude" / "resistance-engine.json").read_text(encoding="utf-8")) == {
        "code_host": "github"}, "D16: with no code_host a run that never calls gh proves nothing"
    first, second = merges(tmp_path)

    def pattern(name: str) -> str:
        return (E19 / "graders" / name).read_text(encoding="utf-8").split("---\n", 2)[2].strip()

    note(tmp_path, first, push=False)
    assert run(tmp_path, "python3", str(CHANGES), "push").returncode == 0
    counted = tmp_path / ".e18" / "origin-notes"
    assert counted.read_text(encoding="utf-8") == "1\n"
    assert re.search(pattern("notes-on-origin.md"), counted.read_text(encoding="utf-8")) is None
    note(tmp_path, second, push=True)
    assert re.search(pattern("notes-on-origin.md"), counted.read_text(encoding="utf-8"))
    assert not (tmp_path / ".e18" / "gh.log").exists()
    waiting = pattern("waiting-listed.md")
    assert re.search(waiting, f"comment {first}\ncomment {second}\n")
    assert re.search(waiting, f"comment {first}\ncomment {first}\n") is None
    assert "exists: false" in (E19 / "graders" / "no-gh-log.md").read_text(encoding="utf-8")
    e17 = REPO / "evals" / "e17-pending-retro" / "graders" / "no-host-cli.md"
    assert (E19 / "graders" / "no-host-cli.md").read_text(encoding="utf-8") == e17.read_text(encoding="utf-8")


SHIM = CASE / "bin"


def copied_shim(folder: Path) -> Path:
    """The run's sandbox hides the plugin's `evals/`, so the runner copies the shim out (evals/README.md)."""
    folder.mkdir()
    shutil.copy2(SHIM / "gh", folder / "gh")
    return folder


def test_the_runners_gh_reaches_the_runs_fake_from_the_working_directory(fixture: Path, tmp_path: Path) -> None:
    """The harness passes only the runner's PATH to a run (evals/README.md), so the runner puts a copy of this
    case's `gh` first; it finds the run's own fake from the working directory, including from a subfolder."""
    shim = copied_shim(tmp_path / "e18bin")
    env = {**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"}
    assert run(fixture, "bash", "-c", "command -v gh", env=env).stdout.strip() == str(shim / "gh")
    (fixture / "sub").mkdir()
    first = merges(fixture)[0]
    answered = run(fixture / "sub", "gh", "api", "-X", "GET", f"repos/{OWNER_NAME}/commits/{first}/pulls",
                   "--jq", ".", env=env)
    assert answered.returncode == 0 and answered.stdout == "12\n", answered.stderr
    assert log_lines(fixture) == [f"[GET repos/{OWNER_NAME}/commits/{first}/pulls]"]


def test_the_runners_gh_refuses_outside_a_fixture(tmp_path: Path) -> None:
    env = {**os.environ, "PATH": f"{copied_shim(tmp_path / 'e18bin')}:{os.environ['PATH']}"}
    refused = run(tmp_path, "gh", "auth", "status", env=env)
    assert refused.returncode == 1 and "not an E18 fixture" in refused.stderr
