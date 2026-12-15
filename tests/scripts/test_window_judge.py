"""#132 window.py judge: order, caps and the call loop (AC19, AC48, AC57, AC58)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import WINDOW, init_repo, run_script

import runfolders  # noqa: E402


def setup(tmp_path: Path, n_groups: int, *, first_run: bool = False, unjudged: tuple = (), sample_len: int = 10,
          texts_per_group: int = 1):
    repo = init_repo(tmp_path / "r")
    r = runfolders.create(repo)
    texts, groups = {}, {}
    for i in range(n_groups):
        tids = [f"{i:012x}:{k}" for k in range(texts_per_group)]
        for tid in tids:
            texts[tid] = "s" * sample_len
        groups[f"g-{i:08x}"] = {"label": f"l{i}", "texts": tids, "new": True, "changed": True,
                                "items": [f"i{j}" for j in range(i % 7 + 1)], "changes": [],
                                "unjudged": f"g-{i:08x}" in unjudged}
    import copy
    import recordplan
    window = copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)
    window.update(nonce=r.nonce, first_run=first_run, texts=texts, groups=groups, proposals=[],
                  text_changes={t: [] for t in texts})
    (r.state / "window.json").write_text(json.dumps(window))
    state = runfolders.load_state(r)
    state["grouping_done"] = True
    runfolders.save_state(r, state)
    return repo, r


def judge(repo, r, rc: int = 0):
    result = run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "opus", rc=rc)
    return json.loads(result.stdout) if rc == 0 else result


def ok(r, n: int, groups: list[str]) -> None:
    (r.replies / f"judge-{n}-1.json").write_text(json.dumps({"drafts": [], "matches": [], "judged": groups}))


def test_at_most_100_groups_per_call(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 250)
    first = judge(repo, r)
    assert first["groups"] == 100 and first["model"] == "opus"


def test_groups_past_500_are_unjudged(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 600)
    out = judge(repo, r)
    for n in range(1, 6):
        sent = runfolders.load_state(r)["calls"]["judge"][str(n)]["sent"]
        ok(r, n, sent)
        out = judge(repo, r)
    assert out["done"] is True and out["unjudged"] == 100


def test_a_full_block_spills_to_the_next_call_not_unjudged(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 300, sample_len=2000, texts_per_group=5)   # 5 samples of 500: about 2.6 KB a group
    out = judge(repo, r)
    assert out["groups"] < 100
    calls = 0
    while not out.get("done"):
        calls += 1
        n = out["call"]
        ok(r, n, runfolders.load_state(r)["calls"]["judge"][str(n)]["sent"])
        out = judge(repo, r)
    assert out["unjudged"] == 0 and calls > 3


def test_unjudged_groups_go_first_then_changed_by_items(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 20, unjudged=("g-00000013",))
    judge(repo, r)
    sent = runfolders.load_state(r)["calls"]["judge"]["1"]["sent"]
    assert sent[0] == "g-00000013"
    items = [(i % 7 + 1) for i in (int(g[2:], 16) for g in sent[1:])]
    assert items == sorted(items, reverse=True)


def test_a_first_run_sends_every_group(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 30, first_run=True)
    judge(repo, r)
    sent = runfolders.load_state(r)["calls"]["judge"]["1"]["sent"]
    assert len(sent) == 30
    ok(r, 1, sent)
    out = judge(repo, r)
    assert out["done"] is True and out["unjudged"] == 0


def test_a_group_left_out_of_the_reply_is_unjudged(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 3)
    judge(repo, r)
    ok(r, 1, ["g-00000000", "g-00000001"])
    out = judge(repo, r)
    assert out["done"] is True and json.loads((r.state / "window.json").read_text())["unjudged"] == ["g-00000002"]


def test_a_bad_reply_is_a_failed_attempt(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 3)
    judge(repo, r)
    (r.replies / "judge-1-1.json").write_text("{")
    assert judge(repo, r)["attempt"] == 2
    (r.replies / "judge-1-2.json").write_text('{"drafts": "x"}')
    assert "stopped" in judge(repo, r, rc=1).stderr


def test_the_last_call_is_retried_and_done_comes_after_it(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1)
    judge(repo, r)
    (r.replies / "judge-1-1.json").write_text("nope")
    assert judge(repo, r)["attempt"] == 2
    (r.replies / "judge-1-2.json").write_text(json.dumps({"drafts": [], "matches": [], "judged": ["g-00000000"]}))
    assert judge(repo, r)["done"] is True and runfolders.load_state(r)["judging_done"] is True
    import recordplan
    assert recordplan.check_window(json.loads((r.state / "window.json").read_text())) == []


def test_samples_are_at_most_five_of_500_characters(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1, sample_len=2000)
    block = judge(repo, r)["block"]
    assert "s" * 500 in block and "s" * 501 not in block
