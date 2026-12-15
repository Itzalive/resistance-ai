"""#132 store.py: the proposals branch's formats and field patterns (K12, D27, D28, trust rules)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import NOW, front, meta, proposal_text

import store  # noqa: E402  (retro_support puts the scripts folder on sys.path)


def test_a_proposal_round_trips() -> None:
    text = proposal_text(meta(), "## Change\n\nDo x.\n")
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", text.encode())
    assert problem is None and parsed.meta["id"] == "20261212-abcdef" and parsed.body == "## Change\n\nDo x.\n"
    assert store.parse_proposal("proposals/20261212-abcdef.md", store.render_proposal(parsed))[0].meta == parsed.meta


@pytest.mark.parametrize("bad_id", ["../x", "20261212-ABCDEF", "2026121-abcdef", "20261212-abcdef/../y", ""])
def test_bad_ids_reach_no_path(bad_id: str) -> None:
    parsed, problem = store.parse_proposal(f"proposals/{bad_id or 'x'}.md", proposal_text(meta(id=bad_id)).encode())
    assert parsed is None and "id" in problem


def test_the_file_name_must_match_the_id() -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-000000.md", proposal_text(meta()).encode())
    assert parsed is None and "file name" in problem


@pytest.mark.parametrize("field, value", [
    ("state", "approved"), ("kind", "idea"), ("target", "../etc/passwd"), ("target", "/abs/path"),
    ("target", "a/../b"), ("target", "x" * 201), ("target", "has space"), ("owner", "me@example.com"),
    ("owner", "o" * 41), ("changes", ["abc"]), ("items", ["has space"]), ("texts", ["xyz:1"]), ("issue", "1;rm"),
    ("history", [{"date": "yesterday", "from": None, "to": "proposed", "by": "routine", "reason": None,
                  "items_at": 1}]),
])
def test_every_field_pattern_is_checked_on_read(field: str, value: object) -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(meta(**{field: value})).encode())
    assert parsed is None and field in problem


@pytest.mark.parametrize("size, ok", [(20000, True), (20001, False)])
def test_a_file_over_20_kb_is_skipped_and_reported(size: int, ok: bool) -> None:
    head = proposal_text(meta(), "")
    text = head + "x" * (size - len(head.encode()))
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", text.encode())
    assert (parsed is not None) is ok
    if not ok:
        assert "20 KB" in problem


def test_a_newer_version_stops_every_write() -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(meta(version=2)).encode())
    assert parsed is None and problem.startswith(store.NEWER_VERSION)


def test_malformed_front_matter_is_reported() -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", b"---\n{not json\n---\nx")
    assert parsed is None and "front matter" in problem


@pytest.mark.parametrize("tid, name", [("0123456789ab:3", "0123456789ab-3"), ("0123456789ab:n12", "0123456789ab-n12")])
def test_text_ids_round_trip_through_file_names(tid: str, name: str) -> None:
    assert store.text_file(tid) == name and store.text_id(name) == tid


@pytest.mark.parametrize("name", ["0123456789ab:3", "0123456789AB-3", "0123456789ab-x", "../0123456789ab-3"])
def test_bad_text_file_names_are_refused(name: str) -> None:
    assert store.text_id(name) is None


def test_group_ids_come_from_the_lowest_text_id() -> None:
    import hashlib
    gid = store.group_id(["0123456789ab:3", "0123456789ab:10"])
    assert gid == "g-" + hashlib.sha256(b"0123456789ab:10").hexdigest()[:8]  # byte order: "1" < "3"


def test_a_bad_group_folder_is_skipped_and_reported() -> None:
    files = {"groups/g-0000000z/label": "x", "groups/g-00000001/label": "ok label",
             "groups/g-00000001/0123456789ab-1": "", "groups/g-00000002/label": "bad\x07label",
             "groups/g-00000003/label": "y" * 81, "groups/g-00000004/label": "fine",
             "groups/g-00000004/not-a-text": ""}
    groups, problems = store.parse_groups(files)
    assert list(groups) == ["g-00000001"]
    assert len(problems) == 4


def test_a_text_in_two_groups_belongs_to_the_lower_group_id() -> None:
    files = {"groups/g-00000002/label": "b", "groups/g-00000002/0123456789ab-1": "",
             "groups/g-00000001/label": "a", "groups/g-00000001/0123456789ab-1": ""}
    groups, _ = store.parse_groups(files)
    assert groups["g-00000001"].texts == {"0123456789ab:1"} and groups["g-00000002"].texts == set()


def test_ids_are_date_and_content_hash() -> None:
    pid = store.proposal_id(NOW, "rule", "skills/a/SKILL.md", "body")
    assert pid.startswith("20261212-") and len(pid) == 15
    assert pid != store.proposal_id(NOW, "rule", "skills/a/SKILL.md", "other body")


def test_index_lists_proposals_by_state() -> None:
    a = store.Proposal(meta(id="20261212-aaaaaa", state="rejected"), "")
    b = store.Proposal(meta(id="20261212-bbbbbb", state="proposed"), "")
    index = store.render_index([a, b])
    assert index.index("20261212-bbbbbb") < index.index("20261212-aaaaaa")
    line = next(l for l in index.splitlines() if "20261212-bbbbbb" in l)
    assert line == "- `20261212-bbbbbb` rule `skills/a/SKILL.md` items=2 changes=2"
    assert "Body." not in index


def test_a_run_file_round_trips_and_its_name_is_unique() -> None:
    name1 = store.run_file_name(NOW, "0123456789abcdef")
    name2 = store.run_file_name(NOW, "fedcba9876543210")
    assert name1 != name2 and name1.startswith("runs/20261212T100000Z-") and name1.endswith("-retro-of-retros.md")
    data = {"version": 1, "nonce": "0123456789abcdef", "date": NOW, "covered": [{"change": "a" * 40, "target": "a" * 40, "blob": "c" * 40}]}
    text = store.render_run(data)
    parsed, problem = store.parse_run(name1, text.encode())
    assert problem is None and parsed["covered"] == data["covered"]
    assert front(text)["nonce"] == "0123456789abcdef"


# --- checkpoint C1 additions: every field and every read_branch skip, proven by mutation ---

import os
import subprocess

from retro_support import BRANCH, ENV, git, init_repo


def hist(**fields: object) -> dict:
    return {"date": NOW, "from": None, "to": "proposed", "by": "routine", "reason": None, "items_at": 2, **fields}


RULE = {"rule": "x", "scope": "y", "verified_by": "z", "provenance": "p"}
FEEDBACK = {"lens": "data-integrity", "kind": "lens-gap", "counts": {"items": 2}, "labels": ["item-1"]}


@pytest.mark.parametrize("field, value", [
    ("links", ["../x"]), ("links", "20261201-aaaaaa"), ("high", "yes"), ("items", ["a--b"]),
    ("rule", {k: v for k, v in RULE.items() if k != "provenance"}), ("rule", {**RULE, "extra": "x"}),
    ("rule", {**RULE, "scope": "y\x1b[2J"}), ("rule", "x"),
    ("feedback", {**FEEDBACK, "counts": {"items": -1}}), ("feedback", {**FEEDBACK, "labels": ["acme-client"]}),
    ("feedback", {**FEEDBACK, "lens": "Data Integrity"}), ("feedback", {**FEEDBACK, "question": "What breaks?"}),
    ("history", [hist(by="me@example.com")]), ("history", [hist(reason="no\x07")]),
    ("history", [hist(items_at=-1)]), ("history", [hist(items_at=True)]), ("history", [hist(to="superseded")]),
    ("history", [hist(**{"from": "maybe"})]), ("history", "proposed"),
])
def test_every_other_field_is_checked_on_read(field: str, value: object) -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md",
                                           proposal_text(meta(**{field: value})).encode())
    assert parsed is None and field in problem


def test_the_other_field_shapes_are_accepted() -> None:
    good = meta(kind="skill-feedback", rule=None, feedback=FEEDBACK, links=["20261201-aaaaaa"], high=True,
                history=[hist(), hist(**{"from": "proposed", "to": "rejected", "by": "person", "reason": "no\nreally"})])
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(good).encode())
    assert problem is None and parsed.meta == good


@pytest.mark.parametrize("field", store.PROPOSAL_FIELDS[1:])
def test_a_missing_field_is_reported(field: str) -> None:
    fields = meta()
    del fields[field]
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(fields).encode())
    assert parsed is None and field in problem


@pytest.mark.parametrize("version", [True, 0, "1", 1.0, None])
def test_a_malformed_version_is_reported(version: object) -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(meta(version=version)).encode())
    assert parsed is None and "version" in problem and not problem.startswith(store.NEWER_VERSION)


@pytest.mark.parametrize("tracker, issue, ok", [
    ("github", "123", True), ("github", "1;rm", False), ("github", 123, False), ("jira", "ABC-12", True),
    ("jira", "abc-12", False), (None, "123", False), ("unknown", "123", False), (None, None, True),
])
def test_issue_follows_the_trackers_pattern(tracker: str | None, issue: object, ok: bool) -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(meta(issue=issue)).encode(),
                                           tracker)
    assert (parsed is not None) is ok
    if not ok:
        assert "issue" in problem


RUN = {"version": 1, "nonce": "0123456789abcdef", "date": NOW,
       "covered": [{"change": "a" * 40, "target": "a" * 40, "blob": "c" * 40}]}


@pytest.mark.parametrize("field, value", [
    ("nonce", "0123456789abcde"), ("nonce", "0123456789abcdef0"), ("nonce", "0123456789ABCDEF"), ("nonce", 7),
    ("date", "yesterday"), ("covered", "all"), ("covered", [{"change": "x", "target": "a" * 40, "blob": "c" * 40}]),
    ("covered", [{"change": "a" * 40, "target": "../x", "blob": "c" * 40}]),
    ("covered", [{"change": "a" * 40, "target": "a" * 40, "blob": "zz"}]),
])
def test_every_run_field_is_checked_on_read(field: str, value: object) -> None:
    name = store.run_file_name(NOW, "0123456789abcdef")
    parsed, problem = store.parse_run(name, store.render_run({**RUN, field: value}).encode())
    assert parsed is None and field in problem


def test_a_pair_change_is_a_covered_change() -> None:
    covered = [{"change": "a" * 40 + "..." + "b" * 40, "target": "b" * 40, "blob": "c" * 40}]
    parsed, problem = store.parse_run(store.run_file_name(NOW, RUN["nonce"]),
                                      store.render_run({**RUN, "covered": covered}).encode())
    assert problem is None and parsed["covered"] == covered


@pytest.mark.parametrize("name", ["runs/x.md", "runs/../proposals/20261212-abcdef.md", "proposals/x.md",
                                  "runs/20261212T100000Z-abcdef-retro-of-retros.md.bak"])
def test_a_misnamed_run_file_is_reported(name: str) -> None:
    parsed, problem = store.parse_run(name, store.render_run(RUN).encode())
    assert parsed is None and "run file name" in problem


def test_a_group_folder_without_a_label_is_skipped() -> None:
    groups, problems = store.parse_groups({"groups/g-00000001/0123456789ab-1": ""})
    assert groups == {} and len(problems) == 1 and "label" in problems[0]


@pytest.mark.parametrize("stray", ["groups/stray", "groups/g-00000002/sub/0123456789ab-1"])
def test_a_stray_group_path_is_reported_and_the_rest_kept(stray: str) -> None:
    groups, problems = store.parse_groups({stray: "", "groups/g-00000001/label": "a",
                                           "groups/g-00000001/0123456789ab-1": ""})
    assert list(groups) == ["g-00000001"] and groups["g-00000001"].texts == {"0123456789ab:1"}
    assert len(problems) == 1 and "not a group file" in problems[0]


def branch_with(repo: Path, files: dict[str, tuple[str, bytes]]) -> None:
    """Point the proposals branch at one commit holding exactly these (mode, bytes) files."""
    env = {**os.environ, **ENV, "GIT_INDEX_FILE": str(repo.parent / "branch-index")}
    lines = []
    for name, (mode, data) in files.items():
        blob = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"], input=data,
                              capture_output=True, check=True).stdout.decode().strip()
        lines.append(f"{mode} {blob}\t{name}")
    subprocess.run(["git", "-C", str(repo), "read-tree", "--empty"], env=env, check=True)
    subprocess.run(["git", "-C", str(repo), "update-index", "--index-info"], input="\n".join(lines) + "\n",
                   text=True, env=env, check=True)
    tree = subprocess.run(["git", "-C", str(repo), "write-tree"], env=env, capture_output=True, text=True,
                          check=True).stdout.strip()
    git(repo, "update-ref", f"refs/heads/{BRANCH}", git(repo, "commit-tree", tree, "-m", "branch"))


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return init_repo(tmp_path / "repo")


GOOD = proposal_text(meta()).encode()
RUN_NAME = store.run_file_name(NOW, RUN["nonce"])


def test_read_branch_reads_every_kind_of_file(repo: Path) -> None:
    branch_with(repo, {store.MARKER: ("100644", b""), "INDEX.md": ("100644", b"# Proposals\n"),
                       "proposals/20261212-abcdef.md": ("100644", GOOD),
                       RUN_NAME: ("100644", store.render_run(RUN).encode()),
                       "groups/g-00000001/label": ("100644", b"a label\n"),
                       "groups/g-00000001/0123456789ab-1": ("100644", b"")})
    branch = store.read_branch(repo, BRANCH)
    assert branch.ok and branch.marker and not branch.newer and branch.problems == []
    assert list(branch.proposals) == ["20261212-abcdef"] and list(branch.runs) == [RUN_NAME]
    assert branch.groups["g-00000001"].label == "a label"


@pytest.mark.parametrize("name, mode, data, problem", [
    ("proposals/20261212-abcdef.md", "120000", GOOD, "not a regular file"),
    ("groups/g-00000001/label", "120000", b"a", "not a regular file"),
    ("notes/20261212-abcdef.md", "100644", GOOD, "outside the branch's layout"),
    ("README.md", "100644", b"x", "outside the branch's layout"),
    ("proposals/20261212-abcdef.md", "100644", GOOD + b"x" * 20_001, "over 20 KB"),
    ("groups/g-00000001/label", "100644", b"a" * 20_001, "over 20 KB"),
])
def test_read_branch_skips_and_reports_a_bad_entry(repo: Path, name: str, mode: str, data: bytes,
                                                   problem: str) -> None:
    branch_with(repo, {store.MARKER: ("100644", b""), name: (mode, data)})
    branch = store.read_branch(repo, BRANCH)
    assert not branch.proposals and not branch.runs and not branch.groups
    assert len(branch.problems) == 1 and problem in branch.problems[0]


@pytest.mark.parametrize("name, text", [
    ("proposals/20261212-abcdef.md", proposal_text(meta(version=2))),
    (RUN_NAME, store.render_run({**RUN, "version": 2})),
])
def test_read_branch_marks_a_newer_file(repo: Path, name: str, text: str) -> None:
    branch_with(repo, {store.MARKER: ("100644", b""), name: ("100644", text.encode())})
    branch = store.read_branch(repo, BRANCH)
    assert branch.newer and branch.problems[0].startswith(store.NEWER_VERSION)


def test_read_branch_checks_issue_against_the_given_tracker(repo: Path) -> None:
    branch_with(repo, {"proposals/20261212-abcdef.md": ("100644", proposal_text(meta(issue="123")).encode())})
    assert list(store.read_branch(repo, BRANCH, "github").proposals) == ["20261212-abcdef"]
    assert not store.read_branch(repo, BRANCH).proposals
    assert not store.read_branch(repo, BRANCH, "jira").proposals


def test_read_branch_without_the_marker_or_the_ref(repo: Path) -> None:
    branch_with(repo, {"proposals/20261212-abcdef.md": ("100644", GOOD)})
    assert store.read_branch(repo, BRANCH).marker is False
    missing = store.read_branch(repo, "refs/heads/no-such-branch")
    assert missing.ok is False and missing.problems


@pytest.mark.parametrize("length, ok", [(2000, True), (2001, False)])
def test_a_reason_holds_up_to_2000_characters(length: int, ok: bool) -> None:
    # plan 3's decide cuts a person's reason at 2,000 characters (P3-A1); the reader must take what it writes
    good = meta(history=[hist(), hist(**{"from": "proposed", "to": "rejected", "by": "person", "reason": "r" * length})])
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(good).encode())
    assert (problem is None) is ok


@pytest.mark.parametrize("extra, ok", [({"superseded": True}, True), ({"superseded": False}, False),
                                       ({"note": "x"}, False)])
def test_a_history_entry_takes_only_its_keys_and_superseded(extra: dict, ok: bool) -> None:
    good = meta(history=[hist(**extra)])
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(good).encode())
    assert (problem is None) is ok, problem


def test_a_group_file_that_is_not_utf8_is_skipped(repo: Path) -> None:
    branch_with(repo, {store.MARKER: ("100644", b""), "groups/g-00000001/label": ("100644", b"caf\xff"),
                       "groups/g-00000001/0123456789ab-1": ("100644", b"")})
    branch = store.read_branch(repo, f"refs/heads/{BRANCH}")
    assert branch.groups == {} and any("g-00000001" in p for p in branch.problems)


# --- checkpoint C1 round 2 additions ---

@pytest.mark.parametrize("value", [1, "yes", "true", None, {}])
def test_superseded_is_only_ever_true(value: object) -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md",
                                           proposal_text(meta(history=[hist(superseded=value)])).encode())
    assert parsed is None and "history" in problem


def test_a_group_with_a_non_utf8_text_file_is_skipped_whole(repo: Path) -> None:
    branch_with(repo, {"groups/g-00000001/label": ("100644", b"a label"),
                       "groups/g-00000001/0123456789ab-1": ("100644", b""),
                       "groups/g-00000001/0123456789ab-2": ("100644", b"\xff"),
                       "groups/g-00000002/label": ("100644", b"other"),
                       "groups/g-00000002/0123456789ab-3": ("100644", b"")})
    branch = store.read_branch(repo, BRANCH)
    assert list(branch.groups) == ["g-00000002"]
    assert len(branch.problems) == 1 and "0123456789ab-2" in branch.problems[0] and "UTF-8" in branch.problems[0]


@pytest.mark.parametrize("name, data", [("groups", b"x"), ("groups", b"\xff")])
def test_a_bare_groups_file_is_reported_not_a_crash(repo: Path, name: str, data: bytes) -> None:
    # git can't hold a file "groups" beside a "groups/" folder, so the bare file stands alone
    branch_with(repo, {name: ("100644", data), "proposals/20261212-abcdef.md": ("100644", GOOD)})
    branch = store.read_branch(repo, BRANCH)
    assert list(branch.proposals) == ["20261212-abcdef"] and branch.groups == {} and len(branch.problems) == 1
