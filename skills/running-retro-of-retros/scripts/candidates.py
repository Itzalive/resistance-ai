"""The retro of retros' selection (#132 step 3, K3, D5, D32): the noted changes, the covered set and the two windows.

A noted change is a note under `refs/notes/retrospectives`, keyed by the commit it sits on (its target); its change
is the one its marker names. A note whose report `summary.py` rejects, or whose marker names a change that doesn't
sit on that commit, is a failed block: never covered, reported on every run (K3).

The covered set is every run file on the local proposals branch, pushed or not, read whole by `store.read_branch`
(a run with a bad part covers nothing, D32). This window is every good block no run covers; the previous window is
what the newest run by its `date` covered. A covered change whose note's blob is no longer the one the run recorded
is a changed note: reported, never counted again.

No function here prints; the note texts are read into memory and never leave it except as the checked block.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import store
from store import changes  # store puts running-retrospectives' scripts on the path
import gather  # noqa: E402
import summary  # noqa: E402


@dataclass
class Noted:
    target: str
    change: str
    blob: str
    block: dict | None
    problem: str | None


def _block(root: Path, target: str, blob: str) -> Noted:
    """One note, checked as `changes.py show` checks it, on a private copy; its summary block when it passes."""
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
        # Both report the note's own values on a failure; they go nowhere (select prints ids only).
        with contextlib.redirect_stderr(io.StringIO()):
            code = changes.check_report(copy, change)
            if code is None:
                with contextlib.redirect_stdout(printed):
                    code = summary.main([copy]) or None
    finally:
        os.unlink(copy)
    if code is not None:
        return Noted(target, change, blob, None, "summary.py rejects the report")
    return Noted(target, change, blob, json.loads(printed.getvalue()), None)


def noted_changes(root: Path) -> list[Noted]:
    """Every note under refs/notes/retrospectives, by target."""
    return [_block(root, target, blob) for target, blob in sorted(changes.note_blobs(root, "retrospectives").items())]


def covered(branch: store.Branch) -> dict[str, dict]:
    """target -> {"change", "blob", "run"} over every run the branch kept; a target two runs cover takes the newest
    run's entry (by `date`, then name)."""
    out: dict[str, dict] = {}
    for name, run in sorted(branch.runs.items(), key=lambda item: (item[1]["date"], item[0])):
        for entry in run["covered"]:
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


def windows(noted: list[Noted], branch: store.Branch,
            line: list[str] | None = None) -> tuple[list[str], list[str], list[str], list[str]]:
    """(this window, the previous window, failed blocks, changed notes), each a list of targets.

    This window has no cap (D32: `record` splits the run record into parts)."""
    line = line or []
    cover = covered(branch)
    good = {n.target for n in noted if n.block is not None}
    failed = sorted(n.target for n in noted if n.block is None)
    this = ordered(good - set(cover), line)
    newest = newest_run(branch)
    previous = ordered({e["target"] for e in branch.runs[newest]["covered"]}, line) if newest else []
    changed = ordered({n.target for n in noted if n.target in cover and cover[n.target]["blob"] != n.blob}, line)
    return this, previous, failed, changed


def finished(root: Path, target: str) -> str:
    """The target commit's committer time, ISO 8601 UTC with a `Z` (P4-A4, K13)."""
    stamp = gather.git(root, "show", "-s", "--no-show-signature", "--format=%ct", target, "--")
    when = datetime.fromtimestamp(int(stamp), tz=timezone.utc)
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")
