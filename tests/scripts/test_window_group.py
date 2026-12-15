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
    assert out["call"] == 1 and out["attempt"] == 1 and out["model"] == "haiku" and out["texts"] == 3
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
