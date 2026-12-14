"""The retro of retros' selection (#132 step 3, K3, D5, D32): the noted changes, the covered set and the two windows.

A noted change is a note under `refs/notes/retrospectives`, keyed by the commit it sits on (its target); its change
is the one its marker names. A note on anything but a commit in this clone, one whose report `summary.py` rejects,
or one whose marker names a change that doesn't sit on that commit, is a failed block: never covered, reported on
every run (K3).

The covered set is every run file on the local proposals branch, pushed or not, read whole by `store.read_branch`
(a run with a bad part covers nothing, D32), each run through `store.effective_covered` (a change a person's run
supersedes is that run's, D30). This window is every good block no run covers; the previous window is what the
newest run by its `date` still covers. A covered change whose note's blob is no longer the one the run recorded
is a changed note: reported, never counted again.

No function here prints; the note texts are read into memory and never leave it except as the checked block.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import recordplan
import store
from store import changes  # store puts running-retrospectives' scripts on the path
import gather  # noqa: E402
import summary  # noqa: E402


GIT_TIMEOUT = 120   # seconds for the one batch-check over every note's target
LIST_FAILED = "git couldn't list the noted commits"


class SelectFailed(Exception):
    """select stopped after starting the run; window.py removes its folders. The message names no value."""


@dataclass
class Noted:
    target: str
    change: str
    blob: str
    block: dict | None
    problem: str | None


def commits(root: Path, targets: list[str]) -> set[str]:
    """The targets that are commits in this clone, from one `git cat-file --batch-check` on each plain id: a blob, a
    tree, an annotated tag (never peeled) or a commit never fetched is not. Run in `gather.git`'s environment, with
    stdin, which `gather.git` can't pass, and a timeout. A git fault (a timeout, an OSError, a non-zero exit, or a
    row count that isn't one per target) raises SelectFailed: it must never read as every note having failed."""
    if not targets:
        return set()
    query = "".join(f"{t}\n" for t in targets)
    try:
        result = subprocess.run(["git", "-C", str(root), "cat-file", "--batch-check"], input=query,
                                capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        raise SelectFailed(LIST_FAILED) from None
    rows = result.stdout.splitlines()
    if result.returncode != 0 or len(rows) != len(targets):
        raise SelectFailed(LIST_FAILED)
    return {t for t, row in zip(targets, rows) if row.split()[1:2] == ["commit"]}


def _block(root: Path, target: str, blob: str, is_commit: bool) -> Noted:
    """One note, checked as `changes.py show` checks it (the marker names a change on this commit, and summary.py
    accepts the report), on a private copy and in process; its summary block when it passes."""
    if not is_commit:
        return Noted(target, "", blob, None, "the note is not on a commit in this clone")
    text = changes.note_text(root, target)
    if text is None:
        return Noted(target, "", blob, None, "the note can't be read")
    marker = changes.MARKER.fullmatch(text.split("\n", 1)[0].removesuffix("\r"))
    change = marker.group(1) if marker else ""
    if not marker or changes.target_of(change) != target:
        return Noted(target, change if changes.target_of(change) else "", blob, None,
                     "the marker doesn't name a change on this commit")
    copy = changes.private_copy(text.encode("utf-8"))
    printed = io.StringIO()
    try:
        # summary.py names the note's own values on a failure; they go nowhere (select prints ids only). It also
        # checks that the block's change is the marker's, so the marker check above is all check_report adds.
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(printed):
            code = summary.main([copy])
    finally:
        os.unlink(copy)
    if code != 0:
        return Noted(target, change, blob, None, "summary.py rejects the report")
    return Noted(target, change, blob, json.loads(printed.getvalue()), None)


def noted_changes(root: Path) -> list[Noted]:
    """Every note under refs/notes/retrospectives, by target."""
    notes = sorted(changes.note_blobs(root, "retrospectives").items())
    real = commits(root, [target for target, _ in notes])
    return [_block(root, target, blob, target in real) for target, blob in notes]


def covered(branch: store.Branch) -> dict[str, dict]:
    """target -> {"change", "blob", "run"} over every run the branch kept, each read through its effective entries
    (D30, D32: a change a person's run supersedes belongs to that run); a target two runs still cover takes the
    newest run's entry (by `date`, then name)."""
    effective = store.effective_covered(branch.runs)
    out: dict[str, dict] = {}
    for name, run in sorted(branch.runs.items(), key=lambda item: (item[1]["date"], item[0])):
        for entry in effective[name]:
            out[entry["target"]] = {"change": entry["change"], "blob": entry["blob"], "run": name}
    return out


def newest_run(branch: store.Branch) -> str | None:
    """The name of the run with the latest `date` among those read whole (D32: a skipped run never counts)."""
    if not branch.runs:
        return None
    return max(branch.runs.items(), key=lambda item: (item[1]["date"], item[0]))[0]


def line_order(root: Path) -> list[str]:
    """The default branch's first-parent commits, oldest first; empty when they can't be read."""
    default = changes.default_branch(root)
    walked = changes.walked_ref(root, default) if default else None
    if walked is None:
        return []
    with contextlib.redirect_stderr(io.StringIO()):
        walk = changes.first_parent_line(root, walked)
    return [] if isinstance(walk, int) else walk[0]


def ordered(targets: set[str], line: list[str]) -> list[str]:
    """targets in first-parent order, then the rest by target."""
    on_line = [sha for sha in line if sha in targets]
    return on_line + sorted(targets - set(on_line))


def windows(noted: list[Noted], cover: dict[str, dict], newest: str | None,
            line: list[str] | None = None) -> tuple[list[str], list[str], list[str], list[str]]:
    """(this window, the previous window, failed blocks, changed notes), each a list of targets, from `covered`'s
    map and `newest_run`'s name. The previous window is the newest run's effective entries: the newest run sorts
    last in `covered`, so every target it still covers maps to it.

    This window has no cap (D32: `record` splits the run record into parts)."""
    line = line or []
    good = {n.target for n in noted if n.block is not None}
    failed = sorted(n.target for n in noted if n.block is None)
    this = ordered(good - set(cover), line)
    previous = ordered({t for t, e in cover.items() if e["run"] == newest}, line) if newest else []
    changed = ordered({n.target for n in noted if n.target in cover and cover[n.target]["blob"] != n.blob}, line)
    return this, previous, failed, changed


def finished(root: Path, targets: list[str]) -> dict[str, str]:
    """Each target commit's committer time, ISO 8601 UTC with a `Z` (P4-A4, K13), from one `git log --no-walk`. A
    target whose time can't be read is left out: the caller treats a missing one as an error."""
    if not targets:
        return {}
    listing = gather.git(root, "log", "--no-walk=unsorted", "--no-show-signature", "--format=%H %ct",
                         "--end-of-options", *targets, "--") or ""
    out: dict[str, str] = {}
    wanted = set(targets)
    for row in listing.splitlines():
        sha, _, stamp = row.partition(" ")
        if sha in wanted and stamp.isdigit():
            out[sha] = datetime.fromtimestamp(int(stamp), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return out


REVERT = re.compile(r"^This reverts commit ([0-9a-f]{40}|[0-9a-f]{64})\.?$", re.MULTILINE)


def reverts(root: Path, changes_in_first_parent_order: list[str]) -> dict[str, int]:
    """Each change's count of commits that revert an earlier one (K11). A change's commits are `git rev-list
    <base>..<head>` from `gather.change_range`; a commit counts once, against the first change in the given order
    whose range holds it, and only when a whole line of its message is `This reverts commit <40 or 64 hex>.`"""
    seen: set[str] = set()
    out: dict[str, int] = {}
    for change in changes_in_first_parent_order:
        out[change] = 0
        try:
            span = gather.change_range(root, change)
        except gather.ChangeError:
            continue
        rev = span["head"] if span.get("parents") == 0 else f"{span['base']}..{span['head']}"
        listing = gather.git(root, "log", "--no-show-signature", "--format=%H%x00%B%x01", rev, "--") or ""
        for record in listing.split("\x01"):
            sha, _, message = record.strip("\n").partition("\x00")
            if not sha or sha in seen:
                continue
            seen.add(sha)
            if REVERT.search(message):
                out[change] += 1
    return out


def window_counts(per_change: list[dict], reverts: dict[str, int]) -> dict:
    """The five trend counts over a window (P4-A5): friction by kind, rejections per review phase, the blocks' missed
    entries a later layer caught (by `missed_by`), review rounds per distinct work item, and reverts. Each
    `per_change` entry holds gather_change's `counts` and `items` and the block's `missed`."""
    friction: dict[str, int] = {}
    rejections: dict[str, int] = {}
    missed_later: dict[str, int] = {}
    entries = 0
    items: set[str] = set()
    for number, change in enumerate(per_change):
        for kind, count in change["counts"].get("friction", {}).items():
            friction[kind] = friction.get(kind, 0) + count
        for phase, rounds in change["counts"].get("rounds", {}).items():
            entries += rounds["entries"]
            if rounds["rejected"]:
                rejections[phase] = rejections.get(phase, 0) + rounds["rejected"]
        for entry in change.get("missed", []):
            if entry.get("missed_by") is not None:
                missed_later[entry["missed_by"]] = missed_later.get(entry["missed_by"], 0) + 1
        items.update(change["items"] or [f"change#{number}"])   # '#' is never in an item id
    return {"friction": friction, "rejections": rejections, "missed_later": missed_later,
            "rounds_per_item": entries / len(items) if items else 0.0, "reverts": sum(reverts.values())}


def _map_numbers(current: dict, previous: dict | None, fn) -> dict:
    """Walk current's nested dicts (and previous's keys too, when given), calling fn(current number, previous number)
    on each leaf; a number missing on one side is 0."""
    out: dict = {}
    for key in current.keys() | (previous or {}).keys():
        here, there = current.get(key), (previous or {}).get(key)
        if isinstance(here, dict) or isinstance(there, dict):
            out[key] = _map_numbers(here if isinstance(here, dict) else {},
                                    there if isinstance(there, dict) else ({} if previous is not None else None), fn)
        else:
            out[key] = fn(here or 0, there or 0)
    return out


def rates(counts: dict, n: int) -> dict:
    """Every count divided by the window's change count n, rounded to 3 places (K11); no changes, no rates.
    `rounds_per_item` is already a rate and is only rounded."""
    if n == 0:
        return {}
    out = _map_numbers(counts, None, lambda value, _: round(value / n, 3))
    if "rounds_per_item" in counts:
        out["rounds_per_item"] = round(counts["rounds_per_item"], 3)
    return out


def trends(current: dict, previous: dict | None) -> dict:
    """Current rates minus the previous window's, for each key in either; none without a previous window."""
    if previous is None:
        return {}
    return _map_numbers(current, previous, lambda now, before: round(now - before, 3))


def block_candidates(blocks: dict[str, dict]) -> dict:
    """The candidates over every noted change's block, not only this window's (K10, K14): each change's items (the
    across-items marker `all` is not an item, K9), and the lens gaps, missed entries and friction classes, each with
    the changes that raised it and `repeat`: two of them share no item (`recordplan.distinct_changes`, K10)."""
    view = {"changes": {c: {"items": [i for i in b["items"] if i != "all"]} for c, b in blocks.items()}}
    raised: dict[str, dict[str, dict]] = {"lens_gaps": {}, "missed": {}, "friction": {}}

    def raise_(group: str, key: str, change: str, count: int = 1, **extra) -> None:
        entry = raised[group].setdefault(key, {"changes": [], "count": 0, **extra})
        if change not in entry["changes"]:
            entry["changes"].append(change)
        entry["count"] += count

    for change, b in blocks.items():
        for gap in b["lens_gaps"]:
            raise_("lens_gaps", gap["lens"], change)
            questions = raised["lens_gaps"][gap["lens"]].setdefault("questions", [])
            if gap["question"] not in questions:
                questions.append(gap["question"])
        for entry in b["missed"]:
            raise_("missed", f"{entry['kind']}|{entry['missed_by']}", change, kind=entry["kind"],
                   missed_by=entry["missed_by"])
        for name, count in b["classes"].items():
            raise_("friction", name, change, count)
    for group in raised.values():
        for entry in group.values():
            entry["repeat"] = recordplan.distinct_changes(view, entry["changes"])
    return {"changes": view["changes"], **raised}


def texts_from_lines(review_lines: list[str], run_lines: list[str]) -> dict[str, str]:
    """Each finding's `text` in a review entry and each friction note's `note` in a run record, by id (P4-A6): the
    first 12 hex digits of the sha256 of the entry's raw line, then `:<index>` (a finding) or `:n<index>` (a note),
    the index being its place in that entry's list. The same line read twice gets the same ids. A line that isn't a
    JSON object, or an item that isn't text, gives none."""
    out: dict[str, str] = {}
    for lines, field, key, prefix in ((review_lines, "findings", "text", ""), (run_lines, "friction", "note", "n")):
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            entries = row.get(field) if isinstance(row, dict) else None
            if not isinstance(entries, list):
                continue
            digest = hashlib.sha256(line.encode("utf-8")).hexdigest()[:12]
            for index, entry in enumerate(entries):
                text = entry.get(key) if isinstance(entry, dict) else None
                if isinstance(text, str) and text.strip():
                    out[f"{digest}:{prefix}{index}"] = text
    return out


def _whole_review_log(root: Path) -> list[str]:
    """The default branch's committed .review_log.jsonl, line by line (P4-A7): `origin/<default>` when there is an
    origin, else the local branch. Empty when there is no default branch or no log on it."""
    default = changes.default_branch(root)
    walked = changes.walked_ref(root, default) if default else None
    text = gather.git(root, "show", f"{walked}:.review_log.jsonl") if walked else None
    return [line for line in (text or "").split("\n") if line.strip()]


def all_texts(root: Path, noted: list[Noted], first_run: bool) -> tuple[dict[str, str], dict[str, list[str]]]:
    """(texts, text_changes) over every noted change's added log lines (K14); on a first run also over the whole
    committed review log, a text from only there mapping to []. A log that can't be read raises SelectFailed."""
    texts: dict[str, str] = {}
    text_changes: dict[str, list[str]] = {}
    for n in noted:
        if n.block is None:
            continue
        try:
            span = gather.change_range(root, n.change)
            run_lines, _ = gather.changed_lines(root, span["base"], span["head"], ".run_records.jsonl")
            review_lines, _ = gather.changed_lines(root, span["base"], span["head"], ".review_log.jsonl")
        except gather.ChangeError:
            raise SelectFailed("a change's log lines can't be read") from None
        for tid, text in texts_from_lines(review_lines, run_lines).items():
            texts[tid] = text
            text_changes.setdefault(tid, [])
            if n.change not in text_changes[tid]:
                text_changes[tid].append(n.change)
    if first_run:
        for tid, text in texts_from_lines(_whole_review_log(root), []).items():
            texts.setdefault(tid, text)
            text_changes.setdefault(tid, [])
    return texts, text_changes
