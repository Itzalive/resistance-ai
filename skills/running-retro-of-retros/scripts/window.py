#!/usr/bin/env python3
"""The retro of retros' mechanical steps (#132): the catch-up count, selection, counts and candidates.

  window.py catch-up [--since <rev>] [--max-catch-up N]
  window.py select [--scheduled]
  window.py group --run <nonce>
  window.py judge --run <nonce> --model <name>   (refuses until group is done)

`select` starts the run's folders (runfolders.create), works out this window and the previous one from the notes and
the proposals branch's run files (candidates.py), and writes `window.json` into the run's state folder; with nothing
new, or when it stops partway, it removes the folders again. It always reports what cleanup left alone (AC55).
`window.json`'s `first_run` means no run file on the branch was read whole (a branch whose only run files are
malformed or missing a part is a first run).

`group` is the grouper's call loop (D29, K15): each run checks the reply to the call printed before, stores it or
retries it once on `sonnet`, then prints the next call's block (relay.py) or, once every call is stored, merges the
groups into `window.json` and prints `done`.

`judge` is the judge's call loop (D25, D29): the same steps with the session's model on both attempts, over the
groups to judge (unjudged, then changed; at most 100 to a call and 500 to a run, a first run included). On `done` it
records in `window.json` the groups the replies named as judged and, as `unjudged`, those past the 500 and those a
reply left out.

Prints JSON of ids, counts and refusals; never a finding text, a note's prose or a block question, apart from the
data block `group` and `judge` print. Exit codes: 0 done, 1 git failed or an agent call failed twice, 2 the routine
can't go on as asked. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
RETRO = HERE.parents[1] / "running-retrospectives" / "scripts"
sys.path.insert(0, str(RETRO))
sys.path.insert(0, str(HERE))

import branchops  # noqa: E402
import candidates  # noqa: E402
import gather  # noqa: E402
import recordplan  # noqa: E402
import relay  # noqa: E402
import runfolders  # noqa: E402
import store  # noqa: E402
import summary  # noqa: E402

CHANGES = RETRO / "changes.py"
WINDOW_JSON = "window.json"
GROUPER_MODELS = ("sonnet", "sonnet")   # attempt 1, attempt 2: Haiku missed the e21 bar (K15, A22)
MODEL = re.compile(r"[A-Za-z0-9._\[\]-]{1,64}")   # the judge's --model, printed back as given


def fail(code: int, *lines: str) -> int:
    for line in lines:
        print(line, file=sys.stderr)
    return code


def parse_positive(text: str, name: str) -> tuple[int | None, str | None]:
    """A whole number of at least 1 from a flag: (value, None), or (None, the refusal)."""
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        return None, f"window: {name} must be a whole number of at least 1"
    return value, None


def catch_up(root: Path, since: str | None, max_catch_up: str | None) -> int:
    if max_catch_up is not None:
        cap, problem = parse_positive(max_catch_up, "--max-catch-up")
        if problem:
            return fail(2, problem)
    else:
        cap, problem = gather.positive_int_setting(root, "retro_catch_up_max", 25)
        if problem:
            return fail(2, f"window: {problem}")
    args = [sys.executable, str(CHANGES), "pending", "--max", "1"] + (["--since", since] if since else [])
    result = subprocess.run(args, cwd=root, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        return result.returncode
    batch, problem = gather.positive_int_setting(root, "retro_pending_max", 5)
    if problem:
        return fail(2, f"window: {problem}")
    if batch > cap:
        return fail(2, f"window: retro_pending_max ({batch}) is larger than the catch-up cap ({cap}), so no batch "
                       f"could start; set retro_pending_max to at most {cap}")
    out = json.loads(result.stdout)
    print(json.dumps({"cap": cap, "pending": len(out["changes"]) + out["remaining"], "batch": batch}))
    return 0


def write_window(run: runfolders.Run, data: dict) -> None:
    """Write window.json into the run's fresh state folder: a new regular file, never through a link."""
    fd = os.open(run.state / WINDOW_JSON, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1, sort_keys=True)
        handle.write("\n")


SelectFailed = candidates.SelectFailed   # raised here and in candidates.py; the message names no value


def select_json(root: Path, scheduled: bool = False) -> dict:
    """Start the run, record who ran it in run.json (`ran_by`, P2-A16), work out the two windows and write
    window.json; the object `select` prints (ids only). Any failure after the run starts removes its folders and
    raises SelectFailed, naming only the error's type."""
    run = runfolders.create(root)
    try:
        state = runfolders.load_state(run)
        state["ran_by"] = "schedule" if scheduled else "person"
        runfolders.save_state(run, state)
        return _select(root, run)
    except SelectFailed:
        runfolders.finish(run)
        raise
    except Exception as error:
        runfolders.finish(run)
        raise SelectFailed(f"select stopped ({type(error).__name__}); the run's folders were removed") from None


def counted(root: Path, change_ids: list[str], block_of: dict[str, dict | None]) -> dict:
    """The trend counts over some changes (given in first-parent order), from each change's own log lines (A5)."""
    per_change = []
    for change in change_ids:
        report, problem = gather.gather_change(change)
        if report is None:
            raise SelectFailed("a change's log lines can't be read")
        block = block_of.get(change)
        per_change.append({"counts": report["counts"], "items": report["items"],
                           "missed": block["missed"] if block else []})
    return candidates.window_counts(per_change, candidates.reverts(root, change_ids))


def cited(texts: set[str], items_of: dict[str, dict], text_changes: dict[str, list[str]]) -> tuple[list, list]:
    """(items, changes) of some texts: the changes they came from, and those changes' items."""
    changes = sorted({c for t in texts for c in text_changes.get(t, [])})
    return list(dict.fromkeys(i for c in changes for i in items_of[c]["items"])), changes


def group_entry(group: store.Group, items_of: dict[str, dict], text_changes: dict[str, list[str]]) -> dict:
    """A stored group as window.json holds it: its changes are those its texts came from, its items theirs."""
    items, changes = cited(group.texts, items_of, text_changes)
    return {"label": group.label, "texts": sorted(group.texts), "new": False, "changed": False,
            "items": items, "changes": changes, "unjudged": group.unjudged}


# The count keys select may print: anything else in a log line's friction kind or phase is the line's own text.
PRINTABLE = {"friction", "rejections", "missed_later", "rounds_per_item", "reverts", *gather.LAYER_OF,
             *gather.LAYER_OF.values(), *summary.FRICTION_KINDS}


def printable(numbers: dict) -> dict:
    """numbers with every key outside PRINTABLE left out (window.json keeps them all)."""
    return {k: printable(v) if isinstance(v, dict) else v for k, v in numbers.items() if k in PRINTABLE}


def proposal_entry(proposal: store.Proposal) -> dict:
    meta = proposal.meta
    return {"id": meta["id"], "state": meta["state"], "kind": meta["kind"], "target": meta["target"],
            "items": len(meta["items"]), "changes": len(meta["changes"]), "excerpt": proposal.body[:300]}


def _select(root: Path, run: runfolders.Run) -> dict:
    branch = store.read_branch(root, f"refs/heads/{store.BRANCH}")
    noted = candidates.noted_changes(root)
    cover = candidates.covered(branch)          # each run's effective entries (D30, D32)
    newest = candidates.newest_run(branch)
    this, previous, failed, changed = candidates.windows(noted, cover, newest, candidates.line_order(root))
    report = {"nonce": run.nonce, "window": this, "failed_blocks": failed, "changed_notes": changed,
              "problems": branch.problems, "left_alone": run.left_alone}
    if not this:
        runfolders.finish(run)
        return {**report, "nothing_new": True}
    by_target = {n.target: n for n in noted}
    good = [n for n in noted if n.block is not None]
    times = candidates.finished(root, [n.target for n in good])
    if any(n.target not in times for n in good):
        raise SelectFailed("a noted commit's time can't be read")
    block_of = {n.change: n.block for n in good}
    now_changes = [by_target[t].change for t in this]
    before_changes = [cover[t]["change"] for t in previous]
    counts_now = counted(root, now_changes, block_of)
    counts_before = counted(root, before_changes, block_of) if before_changes else None   # no changes, no trend
    now_rates = candidates.rates(counts_now, len(now_changes))
    now_trends = candidates.trends(now_rates, candidates.rates(counts_before, len(before_changes))
                                   if counts_before is not None else None)
    found = candidates.block_candidates(block_of)
    texts, text_changes = candidates.all_texts(root, good, not branch.runs)
    groups = {gid: group_entry(group, found["changes"], text_changes) for gid, group in sorted(branch.groups.items())}
    stored = [proposal_entry(p) for _, p in sorted(branch.proposals.items())]
    questions = list(dict.fromkeys(q for gap in found["lens_gaps"].values() for q in gap["questions"]))
    write_window(run, {
        "version": 1, "nonce": run.nonce, "first_run": not branch.runs,
        "covered": [{"change": by_target[t].change, "target": t, "blob": by_target[t].blob} for t in this],
        "previous": newest or "",
        "counts": counts_now, "rates": now_rates, "trends": now_trends,
        "changes": {n.change: {"items": found["changes"][n.change]["items"], "finished": times[n.target]}
                    for n in good},
        "texts": texts, "questions": questions, "text_changes": text_changes, "groups": groups, "proposals": stored,
        "judged": [], "unjudged": [], "unsent": [], "failed_blocks": failed, "changed_notes": changed,
        "left_out": {"groups": 0, "proposals": 0}, "catch_up": {"done": 0, "remaining": 0},
        "candidates": found,
    })
    return {**report, "previous": previous, "remaining": 0, "nothing_new": False, "rates": printable(now_rates),
            "trends": printable(now_trends), "counted": {"window": len(now_changes), "previous": len(before_changes)},
            "found": {"texts": len(texts), "questions": len(questions), "groups": len(groups),
                      "proposals": len(stored), "changes": len(found["changes"])}}


def select(root: Path, scheduled: bool = False) -> int:
    stops = branchops.d30_stops(root)          # before any folder is made (P2-A17)
    if stops:
        return fail(2, *(f"window: D30 stop: {line}" for line in stops),
                    "window: resolve it with proposals.py drop-run <run file> (a person runs it), then run "
                    "proposals.py fetch again")
    try:
        out = select_json(root, scheduled)
    except (runfolders.RunError, SelectFailed) as error:
        return fail(2, f"window: {error}")
    print(json.dumps(out))
    return 0


# ---- the call loop (D29) -----------------------------------------------------------------------------------------

class Stopped(Exception):
    """A call failed on both attempts: the run stops, with nothing written to the branch."""


class BlockError(Exception):
    """relay couldn't build a block; the message is relay's reason, which names no value."""


def write_state(run: runfolders.Run, name: str, data: object) -> None:
    """Write a file in the run's state folder through a temporary file and os.replace, never through a link."""
    runfolders.load_state(run)                       # checks the run's folders are still safe
    temp = run.state / f".{name}.{os.urandom(4).hex()}.tmp"
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=1, sort_keys=True)
            handle.write("\n")
        os.replace(temp, run.state / name)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def read_state(run: runfolders.Run, name: str) -> object | None:
    """A JSON file of the run's state folder (a regular file, never a link), or None when it is missing."""
    text = runfolders.read_regular(run.state / name, name)
    return None if text is None else json.loads(text)


def call_loop(run: runfolders.Run, kind: str, blocks: list[relay.Block],
              check: Callable[[str, list[str]], tuple[dict | None, str | None]]) -> tuple[int, int] | list[dict]:
    """One step of a kind's call loop: check the reply to the last call printed, store it or retry, then name the
    call to print next as (call, attempt), or return every stored reply in call order once all are stored.

    A good reply is stored as `<kind>-<n>.json` in the state folder; a missing, unreadable or refused one is a
    failed attempt: attempt 1 is followed by the same call as attempt 2, attempt 2 raises Stopped."""
    calls = runfolders.load_state(run).get("calls", {}).get(kind, {})
    stored: list[dict] = []
    for n, call in enumerate(blocks, start=1):
        copy = read_state(run, f"{kind}-{n}.json")
        if copy is not None:
            stored.append(copy)
            continue
        if str(n) not in calls:
            runfolders.record_call(run, kind, n, sent=call.sent, attempt=1)
            return n, 1
        attempt = max(calls[str(n)]["attempts"])
        try:
            text = runfolders.read_reply(run, kind, n, attempt)
        except runfolders.RunError as error:
            text, problem = None, str(error)
        else:
            problem = "the reply is missing"
        reply, problem = check(text, call.sent) if text is not None else (None, problem)
        if reply is None:
            if attempt == 2:
                raise Stopped(f"stopped: {kind} call {n} failed twice ({problem}); nothing was written to the branch")
            runfolders.record_call(run, kind, n, sent=call.sent, attempt=2)
            return n, 2
        write_state(run, f"{kind}-{n}.json", reply)
        stored.append(reply)
    return stored


def merge_groups(window: dict, replies: list[dict], sent: list[str]) -> dict:
    """Fold the grouper's stored replies into window.json's groups (D27, P5-A2); the counts `group` prints.

    A reply group names an existing group or is new. New groups are taken in reply order (replies in call order,
    groups in list order, P5-A8): a new group's id is `store.group_id` of its text ids that no earlier new group
    listed, so two new groups never share an id; a new group with no such text gets no id and claims nothing (its
    texts stay with the earlier groups). Every group with an id claims all its texts; a text in two groups goes to
    the lower group id, and a group beats `ungrouped`; each `ungrouped` text becomes a one-text group labelled
    `ungrouped`. A group left with no text is not stored. A sent text the replies leave out is unsent: it stays out
    of every group."""
    groups = window["groups"]
    claims: dict[str, set[str]] = {}
    labels: dict[str, str] = {}
    listed: set[str] = set()                 # the texts earlier new groups listed
    for reply in replies:
        for g in reply["groups"]:
            if g["id"] in groups:
                gid = g["id"]
            else:
                own = [t for t in g["texts"] if t not in listed]
                listed.update(g["texts"])
                if not own:
                    continue
                gid = store.group_id(own)
                if gid not in groups:
                    labels.setdefault(gid, g["label"])
            for t in g["texts"]:
                claims.setdefault(t, set()).add(gid)
    for t in dict.fromkeys(t for reply in replies for t in reply["ungrouped"]):
        if t not in claims:
            gid = store.group_id([t])
            if gid not in groups:
                labels.setdefault(gid, relay.UNGROUPED)
            claims[t] = {gid}
    gained: dict[str, set[str]] = {}
    for t, gids in claims.items():
        gained.setdefault(min(gids), set()).add(t)
    for gid, texts in sorted(gained.items()):
        group = groups.get(gid) or {"label": labels[gid], "texts": [], "new": True, "unjudged": False}
        group["texts"] = sorted(set(group["texts"]) | texts)
        group["changed"] = True
        group["items"], group["changes"] = cited(set(group["texts"]), window["changes"], window["text_changes"])
        groups[gid] = group
    window["unsent"] = sorted(set(sent) - set(claims))
    return {"groups": len(groups), "new_groups": len([g for g in gained if g in labels]),
            "unsent": len(window["unsent"])}


def grouper_blocks(run: runfolders.Run, window: dict) -> list[relay.Block]:
    """The grouper's blocks, built on the first call from the texts in no group and kept in the state folder."""
    saved = read_state(run, "grouper-blocks.json")
    if saved is not None:
        return [relay.Block(**b) for b in saved]
    grouped = {t for g in window["groups"].values() for t in g["texts"]}
    existing = [{"id": gid, "label": g["label"], "items": len(g["items"]),
                 "ungrouped": g["label"] == relay.UNGROUPED and len(g["texts"]) == 1}
                for gid, g in window["groups"].items()]
    try:
        blocks = relay.grouper_blocks(run.nonce, {t: v for t, v in window["texts"].items() if t not in grouped},
                                      existing)
    except ValueError as error:
        raise BlockError(str(error)) from None
    write_state(run, "grouper-blocks.json", [vars(b) for b in blocks])
    return blocks


def group(root: Path, nonce: str) -> int:
    """`group --run <nonce>`: print the grouper's next call, or merge its replies and print done (ids and counts
    only; the block is the printed JSON's only free text)."""
    try:
        run = runfolders.open_run(root, nonce)
        state = runfolders.load_state(run)
        if state.get("grouping_done"):
            print(json.dumps({"done": True, **state["grouping"]}))
            return 0
        window = read_state(run, WINDOW_JSON)
        if window is None or recordplan.check_window(window):
            return fail(2, "window: the run's window.json is missing or fails its check; run select again")
        blocks = grouper_blocks(run, window)
        existing = set(window["groups"])
        step = call_loop(run, "grouper", blocks, lambda text, sent: relay.check_grouper_reply(text, sent, existing))
        if isinstance(step, tuple):
            n, attempt = step
            print(json.dumps({"call": n, "attempt": attempt, "model": GROUPER_MODELS[attempt - 1],
                              "texts": len(blocks[n - 1].sent), "block": blocks[n - 1].text}))
            return 0
        counts = merge_groups(window, step, [t for b in blocks for t in b.sent])
        left_out = max((b.left_out for b in blocks), default=0)
        window["left_out"]["groups"] = left_out
        write_state(run, WINDOW_JSON, window)
        state = runfolders.load_state(run)
        state["grouping_done"] = True
        state["grouping"] = {**counts, "left_out": left_out}
        runfolders.save_state(run, state)
    except Stopped as error:
        return fail(1, f"window: {error}")
    except BlockError as error:
        return fail(2, f"window: group: a block can't be built: {error}")
    except runfolders.RunError as error:
        return fail(2, f"window: {error}")
    except ValueError:
        return fail(2, "window: a file in the run's state folder isn't JSON")
    print(json.dumps({"done": True, **state["grouping"]}))
    return 0


def judge_order(groups: dict[str, dict]) -> list[str]:
    """The groups to judge (D25, D27): groups marked unjudged by an earlier run, then groups that changed this run;
    within each by item count (most first), then group id (spec step 7)."""
    chosen = [gid for gid, g in groups.items() if g["unjudged"] or g["changed"]]
    return sorted(chosen, key=lambda gid: (not groups[gid]["unjudged"], -len(groups[gid]["items"]), gid))


def judge_blocks(run: runfolders.Run, window: dict) -> tuple[list[relay.Block], list[str], int]:
    """The judge's blocks, the groups past the run cap and the candidates left out, built on the first call and
    kept in the state folder. The first JUDGE_RUN_MAX groups of `judge_order` are sent and the rest are unjudged; a
    first run is cut the same way and no further (K14's 20 is `record`'s cap on drafts, P5-A1). The candidates are
    cut by `relay.judge_candidates` (P5-A9)."""
    saved = read_state(run, "judge-blocks.json")
    if saved is not None:
        return [relay.Block(**b) for b in saved["blocks"]], saved["past_cap"], saved["candidates_left_out"]
    order = judge_order(window["groups"])
    chosen, past_cap = order[:relay.JUDGE_RUN_MAX], order[relay.JUDGE_RUN_MAX:]
    candidates, candidates_left_out = relay.judge_candidates(window["candidates"])
    try:
        blocks = relay.judge_blocks(run.nonce, [relay.judge_entry(gid, window["groups"][gid], window["texts"])
                                                for gid in chosen], window["proposals"], candidates)
    except ValueError as error:
        raise BlockError(str(error)) from None
    write_state(run, "judge-blocks.json", {"blocks": [vars(b) for b in blocks], "past_cap": past_cap,
                                           "candidates_left_out": candidates_left_out})
    return blocks, past_cap, candidates_left_out


def grouper_call_left(run: runfolders.Run) -> str:
    """The grouper call `group` would print next, from the same state its call loop reads, starting nothing."""
    saved = read_state(run, "grouper-blocks.json")
    if saved is None:
        return "grouper call 1 is next"
    for n in range(1, len(saved) + 1):
        if read_state(run, f"grouper-{n}.json") is None:
            return f"grouper call {n} of {len(saved)} is next"
    return "every grouper call is stored"


def judge(root: Path, nonce: str, model: str) -> int:
    """`judge --run <nonce> --model <name>`: after `group` is done, print the judge's next call, or record which
    groups were judged and which wait as unjudged in window.json and print done (ids and counts only; the block is
    the printed JSON's only free text)."""
    if not MODEL.fullmatch(model):
        return fail(2, "window: judge: --model must be 1 to 64 letters, digits, '.', '_', '-', '[' or ']'")
    try:
        run = runfolders.open_run(root, nonce)
        state = runfolders.load_state(run)
        if state.get("grouping_done") is not True:
            return fail(2, f"window: judge: grouping isn't done: {grouper_call_left(run)}; "
                           f"run window.py group --run {run.nonce} until it prints done")
        if state.get("judging_done"):
            print(json.dumps({"done": True, **state["judging"]}))
            return 0
        window = read_state(run, WINDOW_JSON)
        if window is None or recordplan.check_window(window):
            return fail(2, "window: the run's window.json is missing or fails its check; run select again")
        blocks, past_cap, candidates_left_out = judge_blocks(run, window)
        step = call_loop(run, "judge", blocks, relay.check_judge_reply)
        if isinstance(step, tuple):
            n, attempt = step
            print(json.dumps({"call": n, "attempt": attempt, "model": model, "groups": len(blocks[n - 1].sent),
                              "left_out": {"proposals": blocks[n - 1].left_out, "candidates": candidates_left_out},
                              "block": blocks[n - 1].text}))
            return 0
        sent = [gid for b in blocks for gid in b.sent]
        named = {gid for reply in step for gid in reply["judged"] if isinstance(gid, str)}
        window["judged"] = [gid for gid in sent if gid in named]
        window["unjudged"] = sorted([*past_cap, *(gid for gid in sent if gid not in named)])
        left_out = {"proposals": max((b.left_out for b in blocks), default=0), "candidates": candidates_left_out}
        window["left_out"].update(left_out)
        write_state(run, WINDOW_JSON, window)
        state = runfolders.load_state(run)
        state["judging_done"] = True
        state["judging"] = {"judged": len(window["judged"]), "unjudged": len(window["unjudged"]),
                            "left_out": left_out}
        runfolders.save_state(run, state)
    except Stopped as error:
        return fail(1, f"window: {error}")
    except BlockError as error:
        return fail(2, f"window: judge: a block can't be built: {error}")
    except runfolders.RunError as error:
        return fail(2, f"window: {error}")
    except ValueError:
        return fail(2, "window: a file in the run's state folder isn't JSON")
    print(json.dumps({"done": True, **state["judging"]}))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The retro of retros' mechanical steps.")
    commands = parser.add_subparsers(dest="command", required=True)
    up = commands.add_parser("catch-up", allow_abbrev=False)
    up.add_argument("--since")
    up.add_argument("--max-catch-up")
    choose = commands.add_parser("select", allow_abbrev=False)
    choose.add_argument("--scheduled", action="store_true")
    grouping = commands.add_parser("group", allow_abbrev=False)
    grouping.add_argument("--run", required=True)
    judging = commands.add_parser("judge", allow_abbrev=False)
    judging.add_argument("--run", required=True)
    judging.add_argument("--model", required=True)
    args = parser.parse_args(argv)
    root = gather.checkout_root(Path.cwd())
    if root is None:
        return fail(2, "window: needs a git repository")
    if args.command == "select":
        return select(root, args.scheduled)
    if args.command == "group":
        return group(root, args.run)
    if args.command == "judge":
        return judge(root, args.run, args.model)
    return catch_up(root, args.since, args.max_catch_up)


if __name__ == "__main__":
    sys.exit(main())
