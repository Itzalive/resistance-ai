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
    early = window()
    early["changes"][C2]["items"] = ["93", "99"]          # 3 items, none from a change finished after the rejection
    out = plan(match(["80", "93", "99"], [C1, C2]), w=early, existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert out.reopened == [] and out.held_back == [{"proposal": "20261201-abcdef", "items": 3, "items_at": 2}]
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


SHARED = "one two three four five six seven eight"


@pytest.mark.parametrize("where", ["texts", "questions", "label"])
def test_k1_checks_drafts_against_texts_questions_and_labels(where: str) -> None:
    w = window()
    if where == "texts":
        w["texts"]["0123456789ab:2"] = f"we saw {SHARED} today"
    elif where == "questions":
        w["questions"] = [f"Did {SHARED}?"]
    else:
        w["groups"]["g-00000001"]["label"] = SHARED
    out = plan({"drafts": [d(body=f"Fresh: {SHARED}.")], "matches": [], "judged": []}, w=w)
    assert out.added == [] and any("K1" in r for r in out.refused), out.refused


def test_d7_counts_the_union_of_old_and_new_items() -> None:
    out = plan(match(["99"], [C3]), existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert [p.meta["id"] for p in out.reopened] == ["20261201-abcdef"]
    assert out.reopened[0].meta["history"][-1]["items_at"] == 3


def test_d7_uses_the_last_rejection_and_reports_the_held_back_count() -> None:
    r = rejected(2, date="2026-12-11T12:00:00Z")
    r.meta["history"][1:1] = [
        {"date": "2026-12-02T00:00:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "no", "items_at": 9},
        {"date": "2026-12-03T00:00:00Z", "from": "rejected", "to": "proposed", "by": "routine", "reason": None, "items_at": 9}]
    assert [p.meta["id"] for p in plan(match(["99"], [C3]), existing=[r]).reopened] == ["20261201-abcdef"]
    out = plan(match(["93"], [C2]), existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert out.held_back == [{"proposal": "20261201-abcdef", "items": 2, "items_at": 2}]


def test_a_change_finished_at_the_rejection_time_is_not_after_it() -> None:
    out = plan(match(["99"], [C3]), existing=[rejected(2, date="2026-12-12T09:00:00Z")])
    assert out.reopened == [] and [h["proposal"] for h in out.held_back] == ["20261201-abcdef"]


def test_a_rejected_proposal_with_no_rejection_entry_is_refused_not_reopened() -> None:
    r = rejected(2)
    r.meta["history"] = r.meta["history"][:1]
    out = plan(match(["99"], [C3]), existing=[r])
    assert out.reopened == [] and any("20261201-abcdef" in x for x in out.refused)


def test_the_deferred_move_is_in_history_and_evidence_merges_every_field() -> None:
    deferred = store.Proposal(meta(id="20261201-dddddd", state="deferred"), "")
    out = plan({"drafts": [], "judged": [], "matches": [{"proposal": "20261201-dddddd",
                "evidence": {"items": ["99"], "changes": [C3], "texts": ["0123456789ab:2"], "groups": []}}]},
               existing=[deferred])
    m = out.updated[0].meta
    assert {k: m["history"][-1][k] for k in ("from", "to", "by", "items_at")} == \
        {"from": "deferred", "to": "proposed", "by": "routine", "items_at": 3}
    assert C3 in m["changes"] and "0123456789ab:2" in m["texts"]


def test_a_match_cites_only_known_ids() -> None:
    proposed = store.Proposal(meta(id="20261201-dddddd"), "")
    out = plan({"drafts": [], "judged": [], "matches": [{"proposal": "20261201-dddddd",
                "evidence": {"items": [], "changes": [], "texts": ["ffffffffffff:9"], "groups": []}}]},
               existing=[proposed])
    assert out.updated == [] and any("texts" in r for r in out.refused)


@pytest.mark.parametrize("links", [["20261201-ffffff"], ["../x"]])
def test_a_link_must_name_a_proposal_on_the_branch(links: list) -> None:
    out = plan({"drafts": [d(links=links)], "matches": [], "judged": []})
    assert out.added == [] and any("links" in r for r in out.refused)


def test_one_pair_of_changes_sharing_no_item_is_enough() -> None:
    w = window()
    w["changes"] = {C1: {"items": ["A", "B"], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": ["B"], "finished": "2026-12-11T09:00:00Z"},
                    C3: {"items": ["C"], "finished": "2026-12-12T09:00:00Z"}}
    draft = d(evidence={"items": ["A", "B", "C"], "changes": [C1, C2, C3], "texts": [], "groups": []})
    assert len(plan({"drafts": [draft], "matches": [], "judged": []}, w=w).added) == 1


def _many(w: dict, n: int, kind: str = "rule") -> list[dict]:
    w["changes"] = {f"{i:040x}": {"items": [f"i{i}"], "finished": "2026-12-10T09:00:00Z"} for i in range(1, 4)}
    ids = list(w["changes"])
    return [d(kind=kind, body=f"Rule number {i} is written fresh here",
              evidence={"items": ["i1", "i2"], "changes": ids[:2], "texts": [], "groups": []},
              rule=dict(d()["rule"], provenance=f"draft {i}") if kind == "rule" else None,
              feedback=None) for i in range(n)]


def test_the_cap_is_for_a_first_run_and_for_rule_drafts_only() -> None:
    w = window()
    assert len(plan({"drafts": _many(w, 21), "matches": [], "judged": []}, w=w).added) == 21
    w = window(first_run=True)
    out = plan({"drafts": _many(w, 21, kind="friction"), "matches": [], "judged": []}, w=w)
    assert len(out.added) == 21 and out.over_cap == []


def test_first_run_ties_rank_by_changes_then_lowest_group() -> None:
    w = window(first_run=True)
    w["changes"] = {f"{i:040x}": {"items": [f"i{i}"], "finished": "2026-12-10T09:00:00Z"} for i in range(1, 8)}
    w["changes"]["9" * 40] = {"items": ["x1", "x2"], "finished": "2026-12-10T09:00:00Z"}
    ids = list(w["changes"])
    big = ids[-1]

    def rule(i: int, items: list, changes: list, group: str) -> dict:
        w["groups"][group] = {"label": f"l{i}", "texts": [], "new": True, "changed": True, "items": items,
                              "changes": changes, "unjudged": False}
        return d(body=f"Rule number {i} is written fresh here", rule=dict(d()["rule"], provenance=f"draft {i}"),
                 evidence={"items": items, "changes": changes, "texts": [], "groups": [group]})

    fill = [rule(i, [f"i{j}" for j in range(1, 6)], ids[:5], f"g-{i:08x}") for i in range(18)]
    ties = [rule(100, ["i5", "i6", "i7"], ids[4:7], "g-00000060"),            # 3 items, 3 changes, highest group
            rule(101, ["i5", "i6", "i7"], ids[4:7], "g-00000050"),            # kept
            rule(102, ["x1", "x2", "i1"], [big, ids[0]], "g-00000001"),       # 3 items, 2 changes: lowest group, out
            rule(103, ["i5", "i6", "i7"], ids[4:7], "g-00000040")]            # kept
    out = plan({"drafts": fill + ties, "matches": [], "judged": []}, w=w)
    kept = {p.meta["rule"]["provenance"] for p in out.added}
    assert {"draft 101", "draft 103"} <= kept and not {"draft 100", "draft 102"} & kept
    assert sorted(out.over_cap, key=lambda e: e["draft"]) == [{"draft": 18, "items": 3, "changes": 3},
                                                               {"draft": 20, "items": 3, "changes": 2}]


def test_a_reply_with_an_unknown_key_writes_none_of_its_drafts() -> None:
    out = plan({"drafts": [d()], "matches": [], "judged": [], "notes": "x"})
    assert out.added == [] and out.refused


@pytest.mark.parametrize("bad", [{"extra": 1}, {"owner": None}, {"evidence": {**d()["evidence"], "extra": []}}])
def test_a_draft_with_an_unknown_key_or_no_owner_is_refused(bad: dict) -> None:
    draft = d(kind="friction", rule=None, **bad)
    out = plan({"drafts": [draft], "matches": [], "judged": []})
    assert out.added == [] and out.refused


def test_the_same_draft_twice_is_written_once() -> None:
    out = plan({"drafts": [d(), d()], "matches": [], "judged": []})
    assert len(out.added) == 1 and any("twice" in r for r in out.refused)


def test_the_body_holds_the_diff_fenced_and_feedback_is_written_from_its_fields() -> None:
    out = plan({"drafts": [d(diff="-a\n+b")], "matches": [], "judged": []})
    assert out.added[0].body == "Invalidate on write.\n\n```diff\n-a\n+b\n```\n"
    fb = {"lens": "data-integrity", "kind": "lens-gap", "counts": {"items": 2}, "labels": ["item-1"]}
    out = plan({"drafts": [d(kind="skill-feedback", body="", rule=None, feedback=fb)], "matches": [], "judged": []})
    assert "`data-integrity`" in out.added[0].body and "item-1" in out.added[0].body


def test_a_path_under_a_high_folder_elsewhere_is_not_high() -> None:
    out = plan({"drafts": [d(target="docs/hooks/x", rule=dict(d()["rule"], scope="docs"))], "matches": [], "judged": []})
    assert out.added[0].meta["high"] is False


@pytest.mark.parametrize("key, value", [
    ("nonce", "XYZ"), ("previous", "runs/bad.md"), ("covered", [{"change": "x", "target": "y", "blob": "z"}]),
    ("changes", {"not-hex": {"items": [], "finished": "2026-12-10T09:00:00Z"}}),
    ("changes", {"c1" * 20: {"items": ["a b"], "finished": "2026-12-10T09:00:00Z"}}),
    ("changes", {"c1" * 20: {"items": [], "finished": "yesterday"}}), ("texts", {"bad": "x"}),
    ("questions", [1]), ("text_changes", {"0123456789ab:1": ["x"]}),
    ("groups", {"bad": recordplan.WINDOW_SCHEMA_EXAMPLE["groups"]["g-00000001"]}),
    ("groups", {"g-00000001": {**recordplan.WINDOW_SCHEMA_EXAMPLE["groups"]["g-00000001"], "label": 5}}),
    ("groups", {"g-00000001": {**recordplan.WINDOW_SCHEMA_EXAMPLE["groups"]["g-00000001"], "texts": ["bad"]}}),
    ("proposals", [{"id": "x", "state": "proposed", "kind": "rule"}]), ("judged", ["x"]), ("unjudged", ["x"]),
    ("first_run", 0), ("version", True)])
def test_each_window_entry_is_checked(key: str, value: object) -> None:
    w = window(**{key: value})
    assert any(p.startswith(key) for p in recordplan.check_window(w)), key
    with pytest.raises(ValueError):
        plan({"drafts": [], "matches": [], "judged": []}, w=w)


def test_more_items_outrank_more_changes_on_a_first_run() -> None:
    w = window(first_run=True)
    w["changes"] = {f"{i:040x}": {"items": [f"i{i}"], "finished": "2026-12-10T09:00:00Z"} for i in range(1, 6)}
    w["changes"]["8" * 40] = {"items": ["x1", "x2"], "finished": "2026-12-10T09:00:00Z"}
    w["changes"]["9" * 40] = {"items": ["y1", "y2"], "finished": "2026-12-10T09:00:00Z"}
    ids = list(w["changes"])
    fill = [d(body=f"Rule number {i} is written fresh here", rule=dict(d()["rule"], provenance=f"draft {i}"),
              evidence={"items": [f"i{j}" for j in range(1, 6)], "changes": ids[:5], "texts": [], "groups": []})
            for i in range(19)]
    wide = d(body="Wide rule is written fresh here", rule=dict(d()["rule"], provenance="wide"),
             evidence={"items": ["i1", "i2", "i3"], "changes": ids[:3], "texts": [], "groups": []})
    deep = d(body="Deep rule is written fresh here", rule=dict(d()["rule"], provenance="deep"),
             evidence={"items": ["x1", "x2", "y1", "y2"], "changes": ids[5:], "texts": [], "groups": []})
    out = plan({"drafts": fill + [wide, deep], "matches": [], "judged": []}, w=w)
    kept = {p.meta["rule"]["provenance"] for p in out.added}
    assert "deep" in kept and "wide" not in kept


def test_judged_names_only_window_groups_once() -> None:
    out = plan({"drafts": [], "matches": [], "judged": ["g-00000001", "g-00000001", "g-ffffffff"]})
    assert out.judged == ["g-00000001"] and any("judged" in r for r in out.refused)


def test_a_draft_the_store_would_not_read_back_is_refused() -> None:
    w = window()
    w["changes"] = {C1: {"items": ["a--b"], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": ["c"], "finished": "2026-12-11T09:00:00Z"}}
    out = plan({"drafts": [d(evidence={"items": ["a--b", "c"], "changes": [C1, C2], "texts": [], "groups": []})],
                "matches": [], "judged": []}, w=w)
    assert out.added == [] and out.refused
def test_the_judge_cannot_raise_d7s_count_with_items_of_uncited_changes() -> None:
    w = window()
    w["changes"]["c4" * 20] = {"items": ["42"], "finished": "2026-12-01T09:00:00Z"}
    w["changes"][C3]["items"] = ["93"]
    out = plan(match(["93", "42"], [C3]), w=w, existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert out.reopened == [] and any("items" in r for r in out.refused)
    out = plan(match([], [C3]), w=w, existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert out.reopened == [] and out.held_back == [{"proposal": "20261201-abcdef", "items": 2, "items_at": 2}]


PAIR = "c1" * 20 + "..." + "c2" * 20


@pytest.mark.parametrize("ids", [[C1, C2], [PAIR, C2]])
def test_an_item_less_change_counts_as_one_item_in_every_count(ids: list) -> None:
    w = window()
    w["changes"] = {i: {"items": [], "finished": "2026-12-10T09:00:00Z"} for i in ids}
    out = plan({"drafts": [d(evidence={"items": [], "changes": ids, "texts": [], "groups": []})],
                "matches": [], "judged": []}, w=w)
    assert out.refused == [] and out.added[0].meta["items"] == ids
    assert out.added[0].meta["history"][0]["items_at"] == 2
    assert len(plan({"drafts": [d(evidence={"items": ids, "changes": ids, "texts": [], "groups": []})],
                     "matches": [], "judged": []}, w=w).added) == 1


def test_a_rejected_item_less_proposal_reopens_on_a_new_item_less_change() -> None:
    w = window()
    w["changes"] = {C1: {"items": [], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": [], "finished": "2026-12-10T10:00:00Z"},
                    C3: {"items": [], "finished": "2026-12-12T09:00:00Z"}}
    r = rejected(2, date="2026-12-11T12:00:00Z")
    r.meta.update(items=[C1, C2], changes=[C1, C2])
    out = plan(match([], [C3]), w=w, existing=[r])
    assert [p.meta["history"][-1]["items_at"] for p in out.reopened] == [3]


def test_judged_never_clears_a_group_window_json_left_unjudged() -> None:
    w = window()
    w["groups"]["g-00000002"] = copy.deepcopy(w["groups"]["g-00000001"])
    w["judged"], w["unjudged"] = ["g-00000001"], ["g-00000002"]
    out = plan({"drafts": [], "matches": [], "judged": ["g-00000001", "g-00000002"]}, w=w)
    assert out.judged == ["g-00000001"] and any("judged" in r for r in out.refused)
