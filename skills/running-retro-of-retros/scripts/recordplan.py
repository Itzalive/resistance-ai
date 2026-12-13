"""What `record` may write, decided from the judge's replies, `window.json` and the branch (#132 step 8, D7, K10,
K13, K14, A15, A18, P2-A5, P2-A6, P2-A9, P2-A10).

The judge read untrusted text, so its replies are checked here in code, never followed. Pure: inputs in, an
`Outcome` out; no git and no file writes (task 7's `record` writes the outcome as one commit).

`window.json` (P2-A5), written by `window.py select`, `group` and `judge` into the run's state folder, has the shape
of `WINDOW_SCHEMA_EXAMPLE`: every key present, each with the example value's JSON type (so `previous` is `""` on a
first run, never `null`). `check_window` is the one check of that contract; every fixture that writes a
`window.json` starts from a deep copy of the example.

A judge reply (P2-A6, `judge-<n>.json`) has the shape of `JUDGE_SCHEMA_EXAMPLE`: `drafts`, `matches` and `judged`
(group ids) and nothing else. `plan` merges the replies in call order.

The rules, each refusal naming the draft index or proposal id and the rule, never the text it found:

- a reply holding any other top-level key (a `moves` key above all: the routine's only moves are computed here, A18)
  is refused whole;
- every cited `items` id is an item of some change in `window["changes"]` (a change with no items counts as its
  change id, K10), every `changes` id a key of `window["changes"]`, every `texts` id a key of `window["texts"]`,
  every `groups` id a key of `window["groups"]`; every matched proposal and every link is on the branch;
- a draft's changes hold two that share no item (`distinct_changes`, K10, AC14, AC39);
- `checks.draft_problems` (K1, K2, K18, A17, patterns, 20 KB) with the texts, block questions and group labels as
  inputs; then the store's own read check on the proposal as it would be written;
- on a first run, the top 20 `rule` drafts by items, then changes, then lowest group id are kept, the rest listed
  in `over_cap` with counts (K14, P2-A9);
- a target matching a `RISK.md` area (risk-paths.py's `glob_regex`), the overlay itself or
  `.claude/resistance-engine.json` is marked High (A15, P2-A10);
- open proposals gain the evidence; every `deferred` one moves to `proposed` (K13); a `rejected` match reopens only
  past D7's thresholds (more items in total than the rejection's `items_at`, and a cited change finished after it),
  else it is held back; `accepted` matches are reported unchecked; `archived` ones as "the fix didn't hold".
"""
from __future__ import annotations

import copy
import importlib.util
import itertools
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import checks
import store
from store import Proposal, changes  # store puts running-retrospectives' scripts on the path for changes.py

WINDOW_SCHEMA_EXAMPLE = {
    "version": 1, "nonce": "0123456789abcdef", "first_run": False,
    "covered": [{"change": "c1" * 20, "target": "c1" * 20, "blob": "b1" * 20}],
    "previous": "runs/20261205T100000Z-aaaaaa-retro-of-retros.md",
    "counts": {}, "rates": {}, "trends": {},
    "changes": {"c1" * 20: {"items": ["80"], "finished": "2026-12-10T09:00:00Z"}},   # every noted change (K10)
    "texts": {"0123456789ab:1": "full text"},              # every text given to the agents, full (K1)
    "questions": ["Did the lens ask about caches?"],       # block questions given to the judge
    "text_changes": {"0123456789ab:1": ["c1" * 20]},       # which changes each text came from
    "groups": {"g-00000001": {"label": "cache bugs", "texts": ["0123456789ab:1"], "new": True, "changed": True,
                              "items": ["80"], "changes": ["c1" * 20], "unjudged": False}},
    "proposals": [{"id": "20261201-abcdef", "state": "rejected", "kind": "rule", "target": "skills/a/SKILL.md",
                   "items": 2, "changes": 2, "excerpt": "first 300 characters of the body"}],
    "judged": ["g-00000001"], "unjudged": [], "unsent": [], "failed_blocks": [], "changed_notes": [],
    "left_out": {"groups": 0, "proposals": 0}, "catch_up": {"done": 0, "remaining": 0},
    "candidates": {"changes": {}, "lens_gaps": {}, "missed": {}, "friction": {}},
}
JUDGE_SCHEMA_EXAMPLE = {
    "drafts": [{"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
                "evidence": {"items": ["80", "93"], "changes": ["c1" * 20, "c2" * 20],
                             "texts": ["0123456789ab:1"], "groups": ["g-00000001"]},
                "body": "...", "diff": "", "rule": {"rule": "...", "scope": "...", "verified_by": "...",
                                                    "provenance": "..."},
                "links": [], "feedback": None}],
    "matches": [{"proposal": "20261201-abcdef", "evidence": {"items": ["80"], "changes": ["c1" * 20],
                                                             "texts": ["0123456789ab:1"], "groups": ["g-00000001"]}}],
    "judged": ["g-00000001"],
}
WINDOW_KEYS = tuple(WINDOW_SCHEMA_EXAMPLE)
GROUP_KEYS = tuple(WINDOW_SCHEMA_EXAMPLE["groups"]["g-00000001"])
JUDGE_KEYS = frozenset(JUDGE_SCHEMA_EXAMPLE)
DRAFT_KEYS = frozenset(JUDGE_SCHEMA_EXAMPLE["drafts"][0])
EVIDENCE_KEYS = ("items", "changes", "texts", "groups")
FIRST_RUN_CAP = 20                                       # K14, A17
DEFAULTS = ".claude/resistance-engine.json"
RISK_PATHS = Path(__file__).resolve().parents[2] / "assessing-risk" / "scripts" / "risk-paths.py"
KEY_NAME = re.compile(r"[a-z_]{1,20}")                    # an unknown key is named only when it looks like one
LAST_GROUP = "g-~"                                        # sorts after every group id: a draft citing none ranks last


@dataclass
class Outcome:
    added: list[Proposal] = field(default_factory=list)
    updated: list[Proposal] = field(default_factory=list)
    reopened: list[Proposal] = field(default_factory=list)
    held_back: list[dict] = field(default_factory=list)          # {"proposal", "items", "items_at"}
    fix_did_not_hold: list[str] = field(default_factory=list)
    unchecked_accepted: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)
    over_cap: list[dict] = field(default_factory=list)           # {"draft", "items", "changes"}
    judged: list[str] = field(default_factory=list)


# ---- window.json --------------------------------------------------------------------------------------------------

def _str_list(value: object, pattern: re.Pattern[str] | None = None) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and (pattern is None or pattern.fullmatch(v))
                                           for v in value)


_change_id = store._change_ok   # a 40- or 64-hex change id, or a pair of them (changes.FULL, changes.PAIR)


def _window_entries(w: dict) -> list[str]:
    """The checks inside the keys whose types are already right."""
    out = []
    if not store.NONCE.fullmatch(w["nonce"]):
        out.append("nonce: not 16 lowercase hex digits")
    if w["previous"] and not store.RUN_FILE.fullmatch(w["previous"]):
        out.append("previous: not a run file name")
    if not all(isinstance(c, dict) and _change_id(c.get("change")) and isinstance(c.get("target"), str)
               and changes.FULL.fullmatch(c["target"]) and isinstance(c.get("blob"), str)
               and changes.FULL.fullmatch(c["blob"]) for c in w["covered"]):
        out.append("covered: an entry is malformed")
    for cid, entry in w["changes"].items():
        if not _change_id(cid):
            out.append("changes: a change id is malformed")
        elif not (isinstance(entry, dict) and _str_list(entry.get("items"), store.ITEM)):
            out.append("changes: items are missing or malformed")
        elif not (isinstance(entry.get("finished"), str) and store.DATE.fullmatch(entry["finished"])):
            out.append("changes: finished is not an ISO 8601 UTC time")
    if not all(store.TEXT_ID.fullmatch(t) and isinstance(v, str) for t, v in w["texts"].items()):
        out.append("texts: a text id or text is malformed")
    if not _str_list(w["questions"]):
        out.append("questions: not a list of strings")
    if not all(store.TEXT_ID.fullmatch(t) and isinstance(v, list) and all(_change_id(c) for c in v)
               for t, v in w["text_changes"].items()):
        out.append("text_changes: a text id or change id is malformed")
    for gid, group in w["groups"].items():
        if not store.GROUP.fullmatch(gid):
            out.append("groups: a group id is malformed")
            continue
        if not isinstance(group, dict):
            out.append(f"groups.{gid}: not an object")
            continue
        for key in GROUP_KEYS:
            want = type(WINDOW_SCHEMA_EXAMPLE["groups"]["g-00000001"][key])
            if key not in group:
                out.append(f"groups.{gid}: {key}: missing")
            elif type(group[key]) is not want:
                out.append(f"groups.{gid}: {key}: not a {want.__name__}")
        if not (_str_list(group.get("texts", []), store.TEXT_ID) and _str_list(group.get("items", []), store.ITEM)
                and isinstance(group.get("changes", []), list) and all(_change_id(c) for c in group.get("changes", []))):
            out.append(f"groups.{gid}: a cited id is malformed")
    for p in w["proposals"]:
        if not (isinstance(p, dict) and isinstance(p.get("id"), str) and store.ID.fullmatch(p["id"])
                and p.get("state") in store.STATES and p.get("kind") in store.KINDS):
            out.append("proposals: an entry is malformed")
            break
    for key in ("judged", "unjudged"):
        if not _str_list(w[key], store.GROUP):
            out.append(f"{key}: not a list of group ids")
    return out


def check_window(obj: object) -> list[str]:
    """Every problem with a `window.json` object; empty when `record` may read it (P2-A5)."""
    if not isinstance(obj, dict):
        return ["window.json: not an object"]
    out = []
    view = {}   # the example's own value stands in for a missing or mistyped key, so the rest are still checked
    for key in WINDOW_KEYS:
        want = type(WINDOW_SCHEMA_EXAMPLE[key])
        if key not in obj:
            out.append(f"{key}: missing")
        elif type(obj[key]) is not want:
            out.append(f"{key}: not a {want.__name__}")
        else:
            view[key] = obj[key]
            continue
        view[key] = copy.deepcopy(WINDOW_SCHEMA_EXAMPLE[key])
    return out + _window_entries(view)


# ---- evidence -----------------------------------------------------------------------------------------------------

def _item_keys(window: dict, change: str) -> set[str]:
    """A change's items; a change with none counts as its own item, keyed by its change id (K10)."""
    return set(window["changes"][change]["items"]) or {change}


def distinct_changes(window: dict, cited: list[str]) -> bool:
    """Two or more of the cited changes, all in `window["changes"]`, share no item (K10, AC14, AC39)."""
    known = [c for c in dict.fromkeys(cited) if c in window["changes"]]
    return any(_item_keys(window, a).isdisjoint(_item_keys(window, b)) for a, b in itertools.combinations(known, 2))


def _evidence(window: dict, ev: object) -> tuple[dict | None, list[str]]:
    """The evidence with every cited id checked against window.json, or (None, problems)."""
    if not isinstance(ev, dict):
        return None, ["evidence: not an object"]
    unknown = [k for k in ev if k not in EVIDENCE_KEYS]
    if unknown:
        return None, ["evidence: holds a key besides items, changes, texts and groups"]
    out = {k: ev.get(k, []) for k in EVIDENCE_KEYS}
    bad = [k for k in EVIDENCE_KEYS if not _str_list(out[k])]
    if bad:
        return None, [f"evidence.{k}: not a list of ids" for k in bad]
    items = {i for c in window["changes"] for i in _item_keys(window, c)}
    known = {"items": items, "changes": window["changes"], "texts": window["texts"], "groups": window["groups"]}
    problems = [f"evidence.{k}: cites an id not in window.json" for k in EVIDENCE_KEYS
                if any(v not in known[k] for v in out[k])]
    if problems:
        return None, problems
    # D7 and K14 count items from window.json, never from the judge's list (K13): the cited changes' items, a
    # change with none counting as its own item (K10). A cited item outside those is refused.
    reached = list(dict.fromkeys(i for c in dict.fromkeys(out["changes"]) for i in sorted(_item_keys(window, c))))
    if any(i not in reached for i in out["items"]):
        return None, ["evidence.items: K10: cites an item of none of the cited changes"]
    return {**{k: list(dict.fromkeys(v)) for k, v in out.items()}, "items": reached}, []


def _merge_evidence(meta: dict, evidence: dict) -> dict:
    """A copy of meta with the evidence's items, changes and texts added (a union, in order)."""
    merged = copy.deepcopy(meta)
    for key in ("items", "changes", "texts"):
        merged[key] = list(dict.fromkeys([*merged[key], *evidence[key]]))
    return merged


def _when(date: str) -> datetime:
    """An ISO 8601 UTC time as an aware datetime, so finish and rejection times compare as times (K13)."""
    return datetime.strptime(date, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _entry(now: str, old: str | None, new: str, items_at: int) -> dict:
    return {"date": now, "from": old, "to": new, "by": "routine", "reason": None, "items_at": items_at}


# ---- High targets (A15) -------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _risk_paths():
    """risk-paths.py loaded from the plugin, never copied (P2-A10)."""
    spec = importlib.util.spec_from_file_location("risk_paths", RISK_PATHS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def is_high(target: str, risk_paths: list[str], overlay: str) -> bool:
    if target in (overlay, DEFAULTS):
        return True
    return any(_risk_paths().glob_regex(g).match(target) for g in risk_paths)


# ---- drafts -------------------------------------------------------------------------------------------------------

def _feedback_body(fb: dict) -> str:
    """A skill-feedback body written from its four fields only, so no model prose reaches it (K2, P2-A7)."""
    lines = [f"Skill feedback: lens `{fb['lens']}`, kind `{fb['kind']}`.", ""]
    lines += [f"- {name}: {count}" for name, count in sorted(fb["counts"].items())]
    if fb["labels"]:
        lines += ["", "Labels: " + ", ".join(fb["labels"])]
    return "\n".join(lines) + "\n"


def _body(draft: dict) -> str:
    if draft["kind"] == "skill-feedback":
        return _feedback_body(draft["feedback"])
    body = (draft.get("body") or "").rstrip("\n") + "\n"
    diff = draft.get("diff") or ""
    if diff:
        body += "\n```diff\n" + diff.rstrip("\n") + "\n```\n"
    return body


def _draft(draft: object, window: dict, existing: dict[str, Proposal], taken: set[str], *, inputs: list[str],
           tree: set[str], commits: set[str], risk_paths: list[str], overlay: str,
           now: str) -> tuple[Proposal | None, dict | None, list[str]]:
    """One draft as a proposal to add (with its evidence), or (None, None, problems)."""
    if not isinstance(draft, dict):
        return None, None, ["not an object"]
    if any(key not in DRAFT_KEYS for key in draft):
        return None, None, ["holds a key outside the draft's fields"]
    if not isinstance(draft.get("owner"), str):
        return None, None, ["owner: missing"]
    problems = checks.draft_problems(draft, inputs=inputs, tree=tree, commits=commits)
    evidence, ev_problems = _evidence(window, draft.get("evidence"))
    problems += ev_problems
    if evidence is not None and not distinct_changes(window, evidence["changes"]):
        problems.append("evidence.changes: K10: needs two changes that share no item")
    links = draft.get("links", [])
    if not _str_list(links, store.LINK):
        problems.append("links: not a list of proposal ids")
    elif any(link not in existing for link in links):
        problems.append("links: names a proposal not on the branch")
    if problems:
        return None, None, problems
    body = _body(draft)
    pid = store.proposal_id(now, draft["kind"], draft["target"], body)
    if pid in existing:   # the file on the branch is left as it is (task 7)
        return None, None, [f"{pid}: exists with different content"]
    if pid in taken:
        return None, None, [f"proposal {pid}: drafted twice"]
    meta = {"version": store.VERSION, "id": pid, "state": "proposed", "kind": draft["kind"],
            "target": draft["target"], "items": evidence["items"], "changes": evidence["changes"],
            "texts": evidence["texts"], "owner": draft["owner"], "issue": None,
            "high": is_high(draft["target"], risk_paths, overlay), "links": list(dict.fromkeys(links)),
            "rule": draft.get("rule"), "feedback": draft.get("feedback"),
            "history": [_entry(now, None, "proposed", len(evidence["items"]))]}
    proposal = Proposal(meta, body)
    _parsed, problem = store.parse_proposal(f"proposals/{pid}.md", store.render_proposal(proposal))
    if problem:   # the write side applies the read side's checks (checkpoint C1)
        return None, None, [problem]
    return proposal, evidence, []


def _rank(item: tuple[Proposal, dict]) -> tuple[int, int, str]:
    """K14: more items first, then more changes, then the lowest cited group id."""
    proposal, evidence = item
    return -len(proposal.meta["items"]), -len(proposal.meta["changes"]), min(evidence["groups"], default=LAST_GROUP)


# ---- the plan -----------------------------------------------------------------------------------------------------

def _reply_problems(n: int, reply: object) -> list[str]:
    if not isinstance(reply, dict):
        return [f"judge {n}: not an object"]
    out = [f"judge {n}: {key if isinstance(key, str) and KEY_NAME.fullmatch(key) else 'an unknown key'}: "
           "the routine's reply holds only drafts, matches and judged" for key in reply if key not in JUDGE_KEYS]
    out += [f"judge {n}: {key}: not a list" for key in sorted(JUDGE_KEYS) if not isinstance(reply.get(key, []), list)]
    return out


def _proposal_name(pid: object) -> str:
    return f"proposal {pid}" if isinstance(pid, str) and store.ID.fullmatch(pid) else "proposal (a malformed id)"


def plan(window: dict, judges: list[dict], existing: dict[str, Proposal], *, tree: set[str], commits: set[str],
         risk_paths: list[str], overlay: str, now: str) -> Outcome:
    """What `record` may write from the judge replies, in call order. Raises ValueError on a bad window.json."""
    bad = check_window(window)
    if bad:
        raise ValueError("window.json: " + "; ".join(bad))
    out = Outcome()
    inputs = [*window["texts"].values(), *window["questions"], *(g["label"] for g in window["groups"].values())]
    kw = {"inputs": inputs, "tree": tree, "commits": commits, "risk_paths": risk_paths, "overlay": overlay,
          "now": now}
    sent = set(window["judged"]) - set(window["unjudged"])   # a group past D25's cap keeps its unjudged marker
    drafted: list[tuple[int, Proposal, dict]] = []
    matched: dict[str, dict] = {}
    k = m = 0
    for n, reply in enumerate(judges):
        problems = _reply_problems(n, reply)
        if problems:
            out.refused += problems
            continue
        for gid in reply.get("judged", []):
            if isinstance(gid, str) and gid in sent:
                out.judged.append(gid)
            else:
                out.refused.append(f"judge {n}: judged: names a group window.json doesn't list as judged")
        for draft in reply.get("drafts", []):
            taken = {p.meta["id"] for _, p, _ in drafted}
            proposal, evidence, problems = _draft(draft, window, existing, taken, **kw)
            if problems:
                out.refused.append(f"draft {k}: " + "; ".join(problems))
            else:
                drafted.append((k, proposal, evidence))
            k += 1
        for entry in reply.get("matches", []):
            pid = entry.get("proposal") if isinstance(entry, dict) else None
            evidence, problems = _evidence(window, entry.get("evidence") if isinstance(entry, dict) else None)
            if pid not in existing:
                problems = ["not on the branch", *problems]
            if problems:
                out.refused.append(f"match {m}: {_proposal_name(pid)}: " + "; ".join(problems))
            else:
                seen = matched.setdefault(pid, {key: [] for key in EVIDENCE_KEYS})
                for key in EVIDENCE_KEYS:
                    seen[key] = list(dict.fromkeys([*seen[key], *evidence[key]]))
            m += 1
    out.judged = list(dict.fromkeys(out.judged))
    _keep(out, drafted, first_run=window["first_run"])
    _moves(out, window, existing, matched, now)
    return out


def _keep(out: Outcome, drafted: list[tuple[int, Proposal, dict]], *, first_run: bool) -> None:
    """Every draft, but on a first run only the top 20 rule drafts (K14, P2-A9)."""
    over: set[int] = set()
    if first_run:
        rules = sorted(((k, p, e) for k, p, e in drafted if p.meta["kind"] == "rule"), key=lambda x: _rank(x[1:]))
        for k, p, _e in rules[FIRST_RUN_CAP:]:
            over.add(k)
            out.over_cap.append({"draft": k, "items": len(p.meta["items"]), "changes": len(p.meta["changes"])})
    out.added = [p for k, p, _e in drafted if k not in over]


def _moves(out: Outcome, window: dict, existing: dict[str, Proposal], matched: dict[str, dict], now: str) -> None:
    """The routine's own moves (A18, K13, D7) and the matches' reports."""
    for pid, proposal in existing.items():
        state = proposal.meta["state"]
        evidence = matched.get(pid)
        if state in ("proposed", "deferred"):
            meta = _merge_evidence(proposal.meta, evidence) if evidence else copy.deepcopy(proposal.meta)
            if state == "deferred":
                meta["state"] = "proposed"
                meta["history"].append(_entry(now, "deferred", "proposed", len(meta["items"])))
            if meta != proposal.meta:
                out.updated.append(Proposal(meta, proposal.body))
        elif evidence is None:
            continue
        elif state == "rejected":
            _reopen(out, window, proposal, evidence, now)
        elif state == "accepted":
            out.unchecked_accepted.append(pid)
        elif state == "archived":
            out.fix_did_not_hold.append(pid)


def _reopen(out: Outcome, window: dict, proposal: Proposal, evidence: dict, now: str) -> None:
    """D7, recomputed whatever the judge claims: more items in total than the rejection's `items_at`, and a cited
    change finished after the rejection (K13)."""
    pid = proposal.meta["id"]
    rejection = next((h for h in reversed(proposal.meta["history"]) if h["to"] == "rejected"), None)
    if rejection is None:
        out.refused.append(f"{_proposal_name(pid)}: rejected with no rejection entry in its history")
        return
    meta = _merge_evidence(proposal.meta, evidence)
    total = len(meta["items"])
    since = _when(rejection["date"])
    later = any(_when(window["changes"][c]["finished"]) > since for c in evidence["changes"])
    if total > rejection["items_at"] and later:
        meta["state"] = "proposed"
        meta["history"].append(_entry(now, "rejected", "proposed", total))
        out.reopened.append(Proposal(meta, proposal.body))
    else:
        out.held_back.append({"proposal": pid, "items": total, "items_at": rejection["items_at"]})
