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
