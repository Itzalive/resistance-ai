"""#132 window.py group: the grouper's call loop (AC15, AC16, AC48, AC52, AC57, AC58)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import WINDOW, git, init_repo, run_script

import runfolders  # noqa: E402

NONCE_RE = r"[0-9a-f]{16}"


@pytest.fixture
def run(tmp_path: Path):
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    import copy
    import recordplan
    window = copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)
    window.update(nonce=r.nonce, first_run=False, groups={}, proposals=[],
                  texts={f"{i:012x}:0": f"finding {i}" for i in range(3)},
                  text_changes={f"{i:012x}:0": ["c1" * 20] for i in range(3)})
    (r.state / "window.json").write_text(json.dumps(window))
    return repo, r


def group(repo: Path, nonce: str, rc: int = 0) -> dict:
    result = run_script(WINDOW, repo, "group", "--run", nonce, rc=rc)
    return json.loads(result.stdout) if rc == 0 else result


def reply(r, n: int, a: int, data: object) -> None:
    (r.replies / f"grouper-{n}-{a}.json").write_text(data if isinstance(data, str) else json.dumps(data))


def test_the_first_call_prints_block_1_attempt_1_and_records_it(run) -> None:
    repo, r = run
    out = group(repo, r.nonce)
    assert out["call"] == 1 and out["attempt"] == 1 and out["model"] == "sonnet" and out["texts"] == 3
    assert f"<untrusted-data-{r.nonce}>" in out["block"] and "finding 0" not in json.dumps({k: v for k, v in out.items() if k != "block"})
    assert runfolders.load_state(r)["calls"]["grouper"]["1"]["attempts"] == [1]


def test_a_good_reply_is_stored_and_grouping_is_done(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "cache bugs", "texts": ["000000000000:0", "000000000001:0"]}],
                    "ungrouped": ["000000000002:0"]})
    out = group(repo, r.nonce)
    assert out["done"] is True
    window = json.loads((r.state / "window.json").read_text())
    labels = sorted(g["label"] for g in window["groups"].values())
    assert labels == ["cache bugs", "ungrouped"]
    assert (r.state / "grouper-1.json").exists() and runfolders.load_state(r)["grouping_done"] is True
    import recordplan
    assert recordplan.check_window(window) == []


def test_a_bad_reply_is_a_failed_attempt(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, "not json")
    out = group(repo, r.nonce)
    assert out["call"] == 1 and out["attempt"] == 2 and out["model"] == "sonnet"
    reply(r, 1, 2, '{"groups": [')
    result = group(repo, r.nonce, rc=1)
    assert "stopped" in result.stderr


def test_a_missing_reply_is_a_failed_attempt(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    assert group(repo, r.nonce)["attempt"] == 2


def test_an_id_missing_from_the_reply_is_unsent(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "x", "texts": ["000000000000:0"]}], "ungrouped": []})
    out = group(repo, r.nonce)
    assert out["unsent"] == 2
    window = json.loads((r.state / "window.json").read_text())
    assert sorted(window["unsent"]) == ["000000000001:0", "000000000002:0"]


def test_an_unknown_id_is_dropped_and_the_reply_kept(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "x", "texts": ["000000000000:0", "ffffffffffff:9"]}],
                    "ungrouped": ["000000000001:0", "000000000002:0"]})
    assert group(repo, r.nonce)["done"] is True
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    assert all("ffffffffffff:9" not in g["texts"] for g in groups.values())


def test_an_over_long_label_fails_the_attempt(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "x" * 81, "texts": ["000000000000:0"]}],
                    "ungrouped": ["000000000001:0", "000000000002:0"]})
    assert group(repo, r.nonce)["attempt"] == 2


def test_duplicate_ids_go_to_the_lower_group_and_groups_beat_ungrouped(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "a", "texts": ["000000000000:0", "000000000001:0"]},
                               {"id": "new", "label": "b", "texts": ["000000000001:0", "000000000002:0"]}],
                    "ungrouped": ["000000000002:0"]})
    group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    owners = {t: gid for gid, g in groups.items() for t in g["texts"]}
    assert owners["000000000001:0"] == min(gid for gid, g in groups.items() if g["label"] in ("a", "b"))
    assert groups[owners["000000000002:0"]]["label"] in ("a", "b")


def test_only_new_texts_are_sent(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    texts = {f"{i:012x}:0": f"t{i}" for i in range(1030)}
    old = {f"{i:012x}:0" for i in range(1000)}
    import copy
    import recordplan
    window = copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)
    window.update(nonce=r.nonce, first_run=False, texts=texts, proposals=[], text_changes={t: [] for t in texts},
                  groups={"g-00000001": {"label": "old", "texts": sorted(old), "new": False, "changed": False,
                                         "items": [], "changes": [], "unjudged": False}})
    (r.state / "window.json").write_text(json.dumps(window))
    out = json.loads(run_script(WINDOW, repo, "group", "--run", r.nonce).stdout)
    assert out["texts"] == 30 and "g-00000001" in out["block"]


def test_judge_refuses_before_grouping_is_done(run) -> None:
    repo, r = run
    result = run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "opus", rc=2)
    assert "group" in result.stderr


# ---- checkpoint C1 additions -------------------------------------------------------------------------------------

def _window(r, **over) -> None:
    import copy
    import recordplan
    window = copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)
    window.update(nonce=r.nonce, first_run=False, proposals=[], **over)
    (r.state / "window.json").write_text(json.dumps(window))


def _inner(block: str) -> dict:
    return json.loads(block.split("\n", 1)[1].rsplit("\n", 1)[0])


def test_a_text_added_to_an_existing_group_marks_it_changed(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    c1, c2 = "c1" * 20, "c2" * 20
    _window(r, changes={c1: {"items": ["80"], "finished": "2026-12-10T09:00:00Z"},
                        c2: {"items": ["93"], "finished": "2026-12-11T09:00:00Z"}},
            texts={"000000000000:0": "old", "000000000001:0": "new"},
            text_changes={"000000000000:0": [c1], "000000000001:0": [c2]},
            groups={"g-00000001": {"label": "old", "texts": ["000000000000:0"], "new": False, "changed": False,
                                   "items": ["80"], "changes": [c1], "unjudged": False}})
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "g-00000001", "label": "old", "texts": ["000000000001:0"]}], "ungrouped": []})
    out = group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    assert list(groups) == ["g-00000001"] and out["new_groups"] == 0
    g = groups["g-00000001"]
    assert g["changed"] is True and g["new"] is False and g["texts"] == ["000000000000:0", "000000000001:0"]
    assert g["items"] == ["80", "93"] and g["changes"] == [c1, c2]


def test_existing_groups_go_in_by_items_with_one_text_ungrouped_ones_last(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    t = [f"{i:012x}:0" for i in range(6)]
    _window(r, texts={x: "x" for x in t}, text_changes={x: [] for x in t},
            groups={"g-00000001": {"label": "ungrouped", "texts": [t[0]], "new": False, "changed": False,
                                   "items": ["1", "2", "3"], "changes": [], "unjudged": False},
                    "g-00000002": {"label": "few", "texts": t[1:4], "new": False, "changed": False,
                                   "items": ["1"], "changes": [], "unjudged": False},
                    "g-00000003": {"label": "many", "texts": [t[4]], "new": False, "changed": False,
                                   "items": ["1", "2"], "changes": [], "unjudged": False}})
    out = group(repo, r.nonce)
    assert [g["id"] for g in _inner(out["block"])["groups"]] == ["g-00000003", "g-00000002", "g-00000001"]


def test_existing_groups_past_75_kb_are_counted_as_left_out(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    t = [f"{i:012x}:0" for i in range(1001)]
    _window(r, texts={x: "x" for x in t}, text_changes={x: [] for x in t},
            groups={f"g-{i:08x}": {"label": "l" * 80, "texts": [t[i]], "new": False, "changed": False,
                                   "items": [], "changes": [], "unjudged": False} for i in range(1000)})
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [], "ungrouped": [t[1000]]})
    out = group(repo, r.nonce)
    window = json.loads((r.state / "window.json").read_text())
    assert out["left_out"] > 0 and window["left_out"]["groups"] == out["left_out"]


def test_a_symlinked_state_file_is_refused(run, tmp_path: Path) -> None:
    repo, r = run
    group(repo, r.nonce)
    saved = r.state / "grouper-blocks.json"
    target = tmp_path / "elsewhere.json"
    target.write_text(saved.read_text())
    saved.unlink()
    saved.symlink_to(target)
    assert "symlink" in group(repo, r.nonce, rc=2).stderr


def test_a_grouper_block_that_cant_be_built_is_named_not_called_bad_json(run, monkeypatch, capsys) -> None:
    import relay
    import window as window_py
    from retro_support import ENV
    repo, r = run
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)

    def boom(*args, **kwargs):
        raise ValueError("a text can't fit in a block")
    monkeypatch.setattr(relay, "grouper_blocks", boom)
    assert window_py.group(repo, r.nonce) == 2
    err = capsys.readouterr().err
    assert "group: a block can't be built: a text can't fit in a block" in err and "isn't JSON" not in err


def test_two_new_groups_sharing_their_lowest_text_stay_two_groups(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "a", "texts": ["000000000000:0", "000000000001:0"]},
                               {"id": "new", "label": "b", "texts": ["000000000000:0", "000000000002:0"]}],
                    "ungrouped": []})
    group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    assert sorted(g["label"] for g in groups.values()) == ["a", "b"]


def test_judge_refusal_names_the_grouper_call_left(run) -> None:
    repo, r = run
    group(repo, r.nonce)
    result = run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "opus", rc=2)
    assert "call 1" in result.stderr


def test_judge_before_any_grouper_call_names_call_1(run) -> None:
    repo, r = run
    result = run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "opus", rc=2)
    assert "grouper call 1 is next" in result.stderr and not (r.state / "grouper-blocks.json").exists()


def test_judge_refusal_names_the_second_grouper_call_once_the_first_is_stored(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    t = [f"{i:012x}:0" for i in range(250)]
    _window(r, groups={}, texts={x: "x" for x in t}, text_changes={x: [] for x in t})
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [], "ungrouped": t[:200]})
    assert group(repo, r.nonce)["call"] == 2
    result = run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "opus", rc=2)
    assert "grouper call 2 of 2 is next" in result.stderr


def test_a_text_in_a_group_and_in_ungrouped_goes_to_the_group(run) -> None:
    import store
    repo, r = run
    t0 = "000000000000:0"
    t = next(x for x in ("000000000001:0", "000000000002:0") if store.group_id([x]) < store.group_id([t0])) \
        if any(store.group_id([x]) < store.group_id([t0]) for x in ("000000000001:0", "000000000002:0")) else None
    assert t is not None, "pick texts whose one-text group id is below the group's"
    other = ({"000000000001:0", "000000000002:0"} - {t}).pop()
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "a", "texts": [t0, t]}], "ungrouped": [t, other]})
    group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    owner = next(g for g in groups.values() if t in g["texts"])
    assert owner["label"] == "a" and len([g for g in groups.values() if t in g["texts"]]) == 1


def test_a_window_json_failing_its_check_is_refused(run) -> None:
    repo, r = run
    window = json.loads((r.state / "window.json").read_text())
    window["groups"] = {"bad id": {}}
    (r.state / "window.json").write_text(json.dumps(window))
    assert "fails its check" in group(repo, r.nonce, rc=2).stderr


def test_select_entries_carry_changes_unjudged_and_a_300_character_excerpt() -> None:
    import store
    import window as window_py
    c1 = "c1" * 20
    entry = window_py.group_entry(store.Group("g-00000001", "l", {"000000000000:0"}, True),
                                  {c1: {"items": ["80"]}}, {"000000000000:0": [c1]})
    assert entry["changes"] == [c1] and entry["items"] == ["80"] and entry["unjudged"] is True
    meta = {"id": "20261201-abcdef", "state": "proposed", "kind": "rule", "target": "a", "items": ["1"],
            "changes": [c1]}
    assert window_py.proposal_entry(store.Proposal(meta, "b" * 400))["excerpt"] == "b" * 300


# ---- checkpoint C1 round 2 additions -----------------------------------------------------------------------------

def _texts(r, ids, **over) -> None:
    _window(r, texts={t: "x" for t in ids}, text_changes={t: [] for t in ids}, **over)


def test_new_group_ids_follow_reply_order_and_every_group_claims_all_its_texts(tmp_path: Path) -> None:
    import store
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    t0, t1, t3 = "000000000000:0", "000000000001:0", "000000000003:0"
    # group_id: t1 < t3 < t0, so b (id from t3 alone) is below a (id from t0) and c (t1 alone) would be lowest
    _texts(r, (t0, t1, t3), groups={})
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "a", "texts": [t0, t1]},
                               {"id": "new", "label": "b", "texts": [t0, t3]},
                               {"id": "new", "label": "c", "texts": [t1]}], "ungrouped": []})
    out = group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    ids = {g["label"]: gid for gid, g in groups.items()}
    assert ids == {"a": store.group_id([t0, t1]), "b": store.group_id([t3])} and out["new_groups"] == 2
    assert groups[ids["a"]]["texts"] == [t1] and groups[ids["b"]]["texts"] == [t0, t3]


def test_a_new_group_left_with_no_text_is_not_stored(tmp_path: Path) -> None:
    import store
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    t8, t9 = "000000000008:0", "000000000009:0"     # group_id(t8) < group_id(t9): s takes t9 from p
    _texts(r, (t8, t9), groups={})
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "new", "label": "p", "texts": [t9]},
                               {"id": "new", "label": "s", "texts": [t8, t9]}], "ungrouped": []})
    out = group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    assert list(groups) == [store.group_id([t8])] and groups[store.group_id([t8])]["texts"] == [t8, t9]
    assert out["new_groups"] == 1


def test_texts_an_existing_group_lists_dont_change_a_new_groups_id(tmp_path: Path) -> None:
    import store
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    ta, t0, t1 = "00000000000a:0", "000000000000:0", "000000000001:0"
    _texts(r, (ta, t0, t1), groups={"g-00000001": {"label": "old", "texts": [ta], "new": False, "changed": False,
                                                   "items": [], "changes": [], "unjudged": False}})
    group(repo, r.nonce)
    reply(r, 1, 1, {"groups": [{"id": "g-00000001", "label": "old", "texts": [t0]},
                               {"id": "new", "label": "n", "texts": [t0, t1]}], "ungrouped": []})
    group(repo, r.nonce)
    groups = json.loads((r.state / "window.json").read_text())["groups"]
    assert groups[store.group_id([t0, t1])]["label"] == "n" and groups[store.group_id([t0, t1])]["texts"] == [t1]
    assert groups["g-00000001"]["texts"] == [t0, ta]
