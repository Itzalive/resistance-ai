"""#132 D31 (a)-(c): resolve takes a deleted or unreadable side and reports every move it can't keep (AC60)."""
from __future__ import annotations

import re
from pathlib import Path

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin

P = "20261212-aaaaaa"
PATH = f"proposals/{P}.md"
BODY = "BODY-TEXT-OF-P\n"
JUNK_ORIGIN, JUNK_LOCAL = "origin junk, not a proposal\n", "local junk, not a proposal\n"
LOCAL_MOVE = {"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "deferred", "by": "person",
              "reason": "LOCAL-REASON-TEXT", "items_at": 2}
ORIGIN_MOVE = {"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "rejected", "by": "person",
               "reason": "ORIGIN-REASON-TEXT", "items_at": 2}


def moved(entry: dict) -> str:
    m = meta(id=P, state=entry["to"])
    m["history"].append(entry)
    return proposal_text(m, BODY)


def conflict(tmp_path: Path, origin_side: str | None, local_side: str | None) -> tuple[Path, Path]:
    """P on both clones, then origin's side and the local side (None deletes P); the local push stops on D9."""
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {PATH: proposal_text(meta(id=P), BODY)}, "P")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(a, {PATH: origin_side}, "origin's side")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {PATH: local_side}, "the local side")
    proposals(b, "push", rc=1)
    return origin, b


def heads(origin: Path, b: Path) -> tuple[str, str]:
    return git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)


def shows_no_text(out: str) -> None:
    for text in ("BODY-TEXT-OF-P", "LOCAL-REASON-TEXT", "ORIGIN-REASON-TEXT", "junk"):
        assert text not in out, text


def test_take_origin_accepts_origins_deletion_and_reports_the_local_move(tmp_path: Path) -> None:
    origin, b = conflict(tmp_path, None, moved(LOCAL_MOVE))
    result = proposals(b, "resolve", P, "--take", "origin")
    out = result.stdout + result.stderr
    assert PATH not in branch_files(origin)
    assert re.search(rf"not kept: {P} 2026-12-12T11:30:00Z proposed -> deferred", out)
    assert out.count("not kept:") == 1                     # only the move after the shared history
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)
    shows_no_text(out)


def test_a_local_deletion_taken_deletes_and_reports_origins_move(tmp_path: Path) -> None:
    origin, b = conflict(tmp_path, moved(ORIGIN_MOVE), None)
    out = proposals(b, "resolve", P, "--take", "local").stdout
    assert PATH not in branch_files(origin)
    assert re.search(rf"not kept: {P} 2026-12-12T11:00:00Z proposed -> rejected", out)
    shows_no_text(out)


def test_take_origin_after_a_local_deletion_keeps_origins_file(tmp_path: Path) -> None:
    origin_text = moved(ORIGIN_MOVE)
    origin, b = conflict(tmp_path, origin_text, None)
    out = proposals(b, "resolve", P, "--take", "origin").stdout
    assert branch_files(origin)[PATH] == origin_text.strip()
    assert f"not kept: {P} deleted on local" in out


def test_an_unreadable_origin_side(tmp_path: Path) -> None:
    local_text = moved(LOCAL_MOVE)
    origin, b = conflict(tmp_path, JUNK_ORIGIN, local_text)
    before = heads(origin, b)
    refused = proposals(b, "resolve", P, "--take", "origin", rc=2)
    assert "unreadable" in refused.stderr and heads(origin, b) == before
    out = proposals(b, "resolve", P, "--take", "local").stdout
    assert branch_files(origin)[PATH] == local_text.strip()
    assert f"not kept: {P} origin's side is unreadable" in out
    shows_no_text(out + refused.stderr)


def test_an_unreadable_local_side(tmp_path: Path) -> None:
    origin_text = moved(ORIGIN_MOVE)
    origin, b = conflict(tmp_path, origin_text, JUNK_LOCAL)
    before = heads(origin, b)
    proposals(b, "resolve", P, "--take", "local", rc=2)
    assert heads(origin, b) == before
    out = proposals(b, "resolve", P, "--take", "origin").stdout
    assert branch_files(origin)[PATH] == origin_text.strip()
    assert f"not kept: {P} local's side is unreadable" in out


def test_both_sides_unreadable(tmp_path: Path) -> None:
    origin, b = conflict(tmp_path, JUNK_ORIGIN, JUNK_LOCAL)
    before = heads(origin, b)
    proposals(b, "resolve", P, "--take", "local", rc=2)
    assert heads(origin, b) == before
    out = proposals(b, "resolve", P, "--take", "origin").stdout
    assert branch_files(origin)[PATH] == JUNK_ORIGIN.strip()           # origin's file, as it was
    assert re.search(rf"both sides of {P} .*unreadable and not kept", out)   # D31's wording (self-review advisory)
    shows_no_text(out)


def test_a_deletion_and_an_unreadable_side(tmp_path: Path) -> None:
    origin, b = conflict(tmp_path, None, JUNK_LOCAL)
    before = heads(origin, b)
    proposals(b, "resolve", P, "--take", "local", rc=2)
    assert heads(origin, b) == before
    out = proposals(b, "resolve", P, "--take", "origin").stdout
    assert PATH not in branch_files(origin)
    assert f"not kept: {P} local's side is unreadable" in out
