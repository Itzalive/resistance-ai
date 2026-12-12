"""#132 record: validation against window.json and the branch (AC17-AC19, AC38, AC42), then the write (AC22...)."""
from __future__ import annotations

import copy
import pytest

from retro_support import NOW, meta  # (first: puts the scripts folder on sys.path)

import recordplan  # noqa: E402
import store  # noqa: E402

C1, C2, C3 = "c1" * 20, "c2" * 20, "c3" * 20
TREE = {"skills/a/SKILL.md", "RISK.md", "hooks/x"}


def window(**over) -> dict:
    w = copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)
    w["changes"] = {C1: {"items": ["80"], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": ["93"], "finished": "2026-12-11T09:00:00Z"},
                    C3: {"items": ["99"], "finished": "2026-12-12T09:00:00Z"}}
    w["texts"] = {"0123456789ab:1": "the cache was stale", "0123456789ab:2": "cache again"}
    w.update(over)
    return w


def d(**over) -> dict:
    base = {"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
            "evidence": {"items": ["80", "93"], "changes": [C1, C2], "texts": ["0123456789ab:1"], "groups": ["g-00000001"]},
            "body": "Invalidate on write.", "diff": "",
            "rule": {"rule": "Writes invalidate.", "scope": "skills/a/SKILL.md", "verified_by": "a test",
                     "provenance": "items 80 and 93"}, "links": [], "feedback": None}
    base.update(over)
    return base


def plan(judge: dict, *, w: dict | None = None, existing: list | None = None, first_run: bool = False):
    w = w or window(first_run=first_run)
    props = {p.meta["id"]: p for p in (existing or [])}
    return recordplan.plan(w, [judge], props, tree=TREE, commits={C1, C2, C3}, risk_paths=["hooks/**"],
                           overlay="RISK.md", now=NOW)


def test_the_window_example_passes_its_own_check_and_a_bad_one_fails() -> None:
    assert recordplan.check_window(window()) == []
    bad = window()
    bad["changes"]["not-hex"] = {"items": [], "finished": "x"}
    del bad["texts"]
    assert len(recordplan.check_window(bad)) >= 2
    for key in recordplan.WINDOW_KEYS:
        missing = window()
        del missing[key]
        assert any(key in p for p in recordplan.check_window(missing)), key
    group = window()
    del group["groups"]["g-00000001"]["items"]
    assert any("items" in p for p in recordplan.check_window(group))


def test_a_first_run_window_has_an_empty_previous_and_null_is_refused() -> None:
    first = window(first_run=True)
    first["previous"] = ""
    assert recordplan.check_window(first) == []
    first["previous"] = None
    assert any("previous" in p for p in recordplan.check_window(first))


def test_a_valid_draft_is_added_as_proposed() -> None:
    out = plan({"drafts": [d()], "matches": [], "judged": ["g-00000001"]})
    assert out.refused == [] and [p.meta["state"] for p in out.added] == ["proposed"]
    assert out.added[0].meta["history"][0]["items_at"] == 2


@pytest.mark.parametrize("field, bad", [("texts", "ffffffffffff:9"), ("changes", "f" * 40), ("items", "nope"),
                                        ("groups", "g-ffffffff")])
def test_unknown_cited_ids_are_refused(field: str, bad: str) -> None:
    ev = dict(d()["evidence"])
    ev[field] = ev[field] + [bad]
    out = plan({"drafts": [d(evidence=ev)], "matches": [], "judged": []})
    assert out.added == [] and any(field in r for r in out.refused)


def test_a_match_to_a_missing_proposal_is_refused() -> None:
    out = plan({"drafts": [], "matches": [{"proposal": "20261201-ffffff", "evidence": d()["evidence"]}], "judged": []})
    assert any("20261201-ffffff" in r for r in out.refused)


def test_the_routine_may_not_accept() -> None:
    out = plan({"drafts": [], "matches": [], "judged": [], "moves": [{"proposal": "x", "to": "accepted"}]})
    assert any("moves" in r for r in out.refused)


def rejected(items_at: int, date: str = "2026-12-10T12:00:00Z") -> store.Proposal:
    m = meta(id="20261201-abcdef", state="rejected", items=["80", "93"],
             history=[{"date": "2026-12-01T00:00:00Z", "from": None, "to": "proposed", "by": "routine", "reason": None, "items_at": 2},
                      {"date": date, "from": "proposed", "to": "rejected", "by": "person", "reason": "no", "items_at": items_at}])
    return store.Proposal(m, "")


def match(items, changes) -> dict:
    return {"drafts": [], "judged": [], "matches": [{"proposal": "20261201-abcdef",
            "evidence": {"items": items, "changes": changes, "texts": [], "groups": []}}]}


def test_d7_is_recomputed_whatever_the_judge_claims() -> None:
    out = plan(match(["80", "93"], [C1, C2]), existing=[rejected(2)])
    assert out.reopened == [] and [h["proposal"] for h in out.held_back] == ["20261201-abcdef"]


def test_a_reopen_needs_a_change_finished_after_the_rejection() -> None:
    out = plan(match(["80", "93", "99"], [C1, C2]), existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert out.reopened == []
    out = plan(match(["80", "93", "99"], [C1, C2, C3]), existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert [p.meta["id"] for p in out.reopened] == ["20261201-abcdef"]
    assert out.reopened[0].meta["state"] == "proposed" and out.reopened[0].meta["history"][-1]["items_at"] == 3


def test_open_proposals_gain_evidence_and_deferred_ones_come_back() -> None:
    deferred = store.Proposal(meta(id="20261201-dddddd", state="deferred"), "")
    other = store.Proposal(meta(id="20261201-eeeeee", state="deferred"), "")
    out = plan({"drafts": [], "judged": [], "matches": [{"proposal": "20261201-dddddd",
                "evidence": {"items": ["99"], "changes": [C3], "texts": [], "groups": []}}]},
               existing=[deferred, other])
    states = {p.meta["id"]: p.meta["state"] for p in out.updated}
    assert states == {"20261201-dddddd": "proposed", "20261201-eeeeee": "proposed"}
    assert "99" in next(p for p in out.updated if p.meta["id"] == "20261201-dddddd").meta["items"]


def test_an_archived_match_is_reported_as_the_fix_did_not_hold() -> None:
    archived = store.Proposal(meta(id="20261201-aaaaaa", state="archived"), "")
    out = plan({"drafts": [d(links=["20261201-aaaaaa"])], "judged": [], "matches": [
        {"proposal": "20261201-aaaaaa", "evidence": d()["evidence"]}]}, existing=[archived])
    assert out.fix_did_not_hold == ["20261201-aaaaaa"]
    assert out.added[0].meta["links"] == ["20261201-aaaaaa"]


def test_an_accepted_match_is_reported_unchecked() -> None:
    accepted = store.Proposal(meta(id="20261201-cccccc", state="accepted"), "")
    out = plan({"drafts": [], "judged": [], "matches": [{"proposal": "20261201-cccccc", "evidence": d()["evidence"]}]},
               existing=[accepted])
    assert out.unchecked_accepted == ["20261201-cccccc"] and out.updated == []


@pytest.mark.parametrize("target, high", [("hooks/x", True), ("RISK.md", True), (".claude/resistance-engine.json", True),
                                          ("skills/a/SKILL.md", False)])
def test_a_high_target_is_marked_high(target: str, high: bool) -> None:
    out = plan({"drafts": [d(target=target, rule=dict(d()["rule"], scope=target))], "matches": [], "judged": []})
    assert out.added[0].meta["high"] is high


def test_a_first_run_keeps_the_top_20_rule_drafts_and_lists_the_rest() -> None:
    w = window(first_run=True)
    w["changes"] = {f"{i:040x}": {"items": [f"i{i}"], "finished": "2026-12-10T09:00:00Z"} for i in range(1, 6)}
    ids = list(w["changes"])
    drafts = []
    for i in range(30):
        n_items = 2 + i % 3                                   # ties: ten drafts each with 2, 3 and 4 items
        ev = {"items": [f"i{j}" for j in range(1, n_items + 1)], "changes": ids[:n_items], "texts": [],
              "groups": [f"g-{i:08x}"]}
        w["groups"][f"g-{i:08x}"] = {"label": f"l{i}", "texts": [], "new": True, "changed": True,
                                      "items": ev["items"], "changes": ev["changes"], "unjudged": False}
        drafts.append(d(body=f"Rule number {i} is written fresh here", evidence=ev,
                        rule=dict(d()["rule"], provenance=f"draft {i}")))
    out = plan({"drafts": drafts, "matches": [], "judged": []}, w=w)
    assert len(out.added) == 20 and len(out.over_cap) == 10
    assert min(len(p.meta["items"]) for p in out.added) == 3            # all 4s and 3s kept, all 2s listed
    assert all(entry["items"] == 2 for entry in out.over_cap)


def test_a_draft_needs_two_changes_that_share_no_item() -> None:
    w = window()
    w["changes"] = {C1: {"items": ["A", "B"], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": ["B"], "finished": "2026-12-11T09:00:00Z"},
                    C3: {"items": ["C"], "finished": "2026-12-12T09:00:00Z"}}
    shared = d(evidence={"items": ["A", "B"], "changes": [C1, C2], "texts": [], "groups": []})
    out = plan({"drafts": [shared], "matches": [], "judged": []}, w=w)
    assert out.added == [] and any("share" in r for r in out.refused)
    apart = d(evidence={"items": ["A", "C"], "changes": [C1, C3], "texts": [], "groups": []})
    assert len(plan({"drafts": [apart], "matches": [], "judged": []}, w=w).added) == 1


def test_changes_with_no_items_each_count_as_their_own_item() -> None:
    w = window()
    w["changes"] = {C1: {"items": [], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": [], "finished": "2026-12-11T09:00:00Z"}}
    draft = d(evidence={"items": [], "changes": [C1, C2], "texts": [], "groups": []})
    assert len(plan({"drafts": [draft], "matches": [], "judged": []}, w=w).added) == 1


def test_a_draft_failing_k1_or_k18_is_refused_and_the_rest_written() -> None:
    bad = d(body="the cache was stale")   # 4 words: allowed by K1's 8-word rule
    bad2 = d(body="ghp_" + "a1" * 18, target="skills/a/SKILL.md")
    out = plan({"drafts": [bad, bad2], "matches": [], "judged": []})
    assert len(out.added) == 1 and len(out.refused) == 1 and "ghp_" not in " ".join(out.refused)
