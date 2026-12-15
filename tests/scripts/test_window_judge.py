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


# ---- checkpoint C1 additions -------------------------------------------------------------------------------------

def _rewrite(r, edit) -> None:
    path = r.state / "window.json"
    window = json.loads(path.read_text())
    edit(window)
    path.write_text(json.dumps(window))


def test_only_unjudged_and_changed_groups_are_sent(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 3)

    def edit(w):
        w["groups"]["g-00000000"].update(changed=False, unjudged=False)
        w["groups"]["g-00000001"].update(changed=False, unjudged=True)
    _rewrite(r, edit)
    judge(repo, r)
    assert runfolders.load_state(r)["calls"]["judge"]["1"]["sent"] == ["g-00000001", "g-00000002"]


def test_ties_on_items_go_by_group_id(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 3)

    def edit(w):
        for gid, changes in (("g-00000000", []), ("g-00000001", ["c1" * 20]), ("g-00000002", [])):
            w["groups"][gid].update(items=["1"], changes=changes)
        w["changes"] = {"c1" * 20: {"items": ["1"], "finished": "2026-12-10T09:00:00Z"}}
    _rewrite(r, edit)
    judge(repo, r)
    assert runfolders.load_state(r)["calls"]["judge"]["1"]["sent"] == ["g-00000000", "g-00000001", "g-00000002"]


@pytest.mark.parametrize("model", ["opus; rm -rf /", "a" * 65, "", "op\nus"])
def test_a_malformed_model_is_refused(tmp_path: Path, model: str) -> None:
    repo, r = setup(tmp_path, 1)
    result = run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", model, rc=2)
    assert "--model" in result.stderr and not runfolders.load_state(r).get("calls", {}).get("judge")


def test_a_bracketed_model_name_is_accepted(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1)
    out = json.loads(run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "claude-opus-4-5[1m]").stdout)
    assert out["model"] == "claude-opus-4-5[1m]"


def test_a_reply_rewritten_after_its_check_is_not_read_again(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 150)
    judge(repo, r)
    ok(r, 1, runfolders.load_state(r)["calls"]["judge"]["1"]["sent"])
    assert judge(repo, r)["call"] == 2
    (r.replies / "judge-1-1.json").write_text("{")
    ok(r, 2, runfolders.load_state(r)["calls"]["judge"]["2"]["sent"])
    out = judge(repo, r)
    assert out["done"] is True and out["judged"] == 150


def test_a_group_the_reply_names_but_was_not_sent_is_not_judged(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 2)
    judge(repo, r)
    ok(r, 1, ["g-00000000", "g-00000001", "g-ffffffff"])
    judge(repo, r)
    assert json.loads((r.state / "window.json").read_text())["judged"] == ["g-00000001", "g-00000000"]


def test_proposals_past_75_kb_are_counted_as_left_out(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1)
    proposals = [{"id": f"20261201-{i:06x}", "state": "proposed", "kind": "rule", "target": "a", "items": 1,
                  "changes": 1, "excerpt": "e" * 300} for i in range(400)]
    _rewrite(r, lambda w: w.update(proposals=proposals))
    judge(repo, r)
    ok(r, 1, ["g-00000000"])
    out = judge(repo, r)
    window = json.loads((r.state / "window.json").read_text())
    assert out["left_out"]["proposals"] > 0 and window["left_out"]["proposals"] == out["left_out"]["proposals"]


def test_large_candidates_still_give_blocks_of_at_most_150_kb(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1)
    friction = {f"class-{i}": {"changes": [f"{i:040x}"] * 1, "count": 1, "repeat": False} for i in range(4000)}
    _rewrite(r, lambda w: w["candidates"].update(friction=friction))
    out = json.loads(run_script(WINDOW, repo, "judge", "--run", r.nonce, "--model", "opus").stdout)
    assert len(out["block"].encode()) <= 150_000


def test_candidates_left_out_are_counted_in_the_call_and_done(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1)
    friction = {f"class-{i}": {"changes": [f"{i:040x}"], "count": 1, "repeat": False} for i in range(4000)}
    _rewrite(r, lambda w: w["candidates"].update(friction=friction))
    call = judge(repo, r)
    sent = len(json.loads(call["block"].split("\n", 1)[1].rsplit("\n", 1)[0])["candidates"]["friction"])
    assert call["left_out"]["candidates"] == 4000 - sent > 0
    ok(r, 1, ["g-00000000"])
    done = judge(repo, r)
    assert done["left_out"]["candidates"] == call["left_out"]["candidates"]
    window = json.loads((r.state / "window.json").read_text())
    assert window["left_out"]["candidates"] == done["left_out"]["candidates"]


def test_a_block_that_cant_be_built_is_named_not_called_bad_json(tmp_path: Path, monkeypatch, capsys) -> None:
    import relay
    import window as window_py
    from retro_support import ENV
    repo, r = setup(tmp_path, 1)
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)

    def boom(*args, **kwargs):
        raise ValueError("a group can't fit in a block")
    monkeypatch.setattr(relay, "judge_blocks", boom)
    assert window_py.judge(repo, r.nonce, "opus") == 2
    err = capsys.readouterr().err
    assert "judge: a block can't be built: a group can't fit in a block" in err and "isn't JSON" not in err


# ---- checkpoint C1 round 2 additions -----------------------------------------------------------------------------

def test_each_call_names_the_proposals_left_out(tmp_path: Path) -> None:
    repo, r = setup(tmp_path, 1)
    proposals = [{"id": f"20261201-{i:06x}", "state": "proposed", "kind": "rule", "target": "a", "items": 1,
                  "changes": 1, "excerpt": "e" * 300} for i in range(400)]
    _rewrite(r, lambda w: w.update(proposals=proposals))
    call = judge(repo, r)
    sent = len(json.loads(call["block"].split("\n", 1)[1].rsplit("\n", 1)[0])["proposals"])
    assert call["left_out"]["proposals"] == 400 - sent > 0
