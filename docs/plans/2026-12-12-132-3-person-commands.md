# Retro of retros, plan 3 of 5: the person-run commands Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give a person the commands that move proposals and file them: `decide`, `resolve`, `file` (with `references/issues.md`) and `sync`, and `drop-run`, which clears a D30 stop. None is ever granted (K6, D18).

**Architecture:** No architecture model. Adds subcommands to `skills/running-retro-of-retros/scripts/proposals.py`, a pure state table in `store.py`, and `skills/running-retro-of-retros/references/issues.md`. Builds on plan 2's `store.py`, `branchops.py` and `checks.py`.

**Tech Stack:** Python 3 standard library, git, pytest.

**Spec:** `docs/specs/2026-12-11-132-retro-of-retros.md` — decisions applied: D9, D15, D16, D18, D24, D30, K6, K7, K13, A18, A19 (as amended by D30), A26.

**Open decisions:** none High — assumptions: P3-A1 to P3-A7 in `## Assumptions`.

**Size:** 5 tasks, 1 entry path (the person-run `proposals.py` commands, `drop-run` among them), 828 lines (reported, not a target).

**Trust boundary:** changed — see `## Trust-boundary table`.

**Risk:** High — lenses: data-integrity, external-contracts, privacy, agent-actions.

### Risk & Confidence Assessment

**Confidence:** 85% — the moves are a small table; filing and syncing reach a tracker only through commands the person runs.

**Complexity Risk:** Medium — driving variable: `resolve` redoes a D9 merge and must keep both sides' moves in `history`.

**Environmental Risk:** Medium — driving variable: tracker CLIs and credentials are absent in tests; the tracker commands in `issues.md` are checked by a contract test, not run.

**Main failure modes:** P3-R1, P3-R2, P3-R3, P3-R4.

**Unknown variables:**
- The exact output of each tracker's create command when its CLI version differs (each `issues.md` command prints only the new id through its own filter, so the format is fixed there).

---

## Spec ingestion

Plan 1's `## Spec ingestion` holds the command and output (spec at `4a17b98`). Task 5 (`drop-run`, D30) was written from the re-ingestion recorded there for amendment D30 (spec at `e1f12b5`, sha256 `bbc14c3b…`).

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| P3-A1 | `decide` takes the reason with `--reason-file <path>`; the file's text, cut at 2,000 characters, goes into the `history` entry's `reason` after K18 (a reason with a secret-shaped token is refused). `accepted` takes no reason | Medium | spec A19 ("takes every text field from a file"), D16 (a reason stays in history for good) | Task 1 |
| P3-A2 | Filing is two person-run calls around one tracker command: `file <id> --draft <out file>` writes the issue body (the allowlist: id, target, item and change counts, the proposal file's path on the branch) and prints the title; the person runs `issues.md`'s create command, which prints only the new issue id; then `file <id> --issue <new id>` records it and pushes. Both calls refuse when `issue_tracker` is unset or `none`, when `tracker_comments` isn't `true` (K7's opt-in), when the proposal isn't `accepted`, or when `issue` is already set | Medium | spec K6, K7, AC32 | Task 3; `issues.md` |
| P3-A3 | `sync` is likewise two calls: `sync --list` prints each `accepted` proposal with an `issue` as `<proposal id> <issue id>`; the person runs `issues.md`'s state command for each, which prints only `open` or `closed`; `sync --closed <proposal id> ...` archives those, with reason `issue closed` | Medium | spec A18, AC34 | Task 4 |
| P3-A4 | A link to the proposal file is the branch path `retrospective-proposals:proposals/<id>.md`, not a host URL, so no host is assumed | Low | spec K6 ("a link to the proposal file") | Task 3 |
| P3-A6 | Every command here (`decide`, `resolve`, `file`, `sync`, `drop-run`) commits through `branchops.commit_checked(wt, message, tracker=branchops.tracker(root))` (plan 2's P2-A14; the tracker is read from the main checkout's `.claude/resistance-engine.json`, never the worktree's, so a proposal with an `issue` passes the same check reads make), so a file a later read would skip is never committed; it reads only the files the commit changes (for `resolve`'s merge, those differing from both parents), so a malformed file someone else pushed never blocks a command (`test_a_skipped_file_from_origin_does_not_block_resolve`). `decide` reads the reason file as UTF-8, turns CRLF and lone CR into LF, then cuts it at 2,000 characters (`store.REASON_LIMIT`), so the reader accepts what is written (checkpoint C1 of plan 2) | Low | plan 2 P2-A14, P2-A15 | Tasks 1, 2 and 4 |
| P3-A7 | `drop-run <run file>` checks its argument against `store.RUN_FILE` as an argparse `type`, so a bad name exits 2 before `proposals.py` finds the checkout or runs any git command. It then fetches origin's branch into the remote-tracking ref (`branchops.fetch_ref`, with an origin), refuses with exit 2 a run file origin's tip holds or the local branch lacks, reverts a local-only run's commit with plan 2's `branchops.revert_run` whoever ran it, and for a run file origin once held but no longer holds commits only that file's removal. It moves the local ref with a conditional `update-ref` and doesn't push: the next `push` sends it (P2-A23) | Low | spec D30, `drop-run` trust row, AC59 "A stop has a way out" | Task 5 |
| P3-A5 | `resolve` fetches, redoes the merge in a fresh worktree and, for each named proposal, takes the chosen side's file and appends the other side's last `history` entry with its own `to` kept and a field `superseded: true`, so the entry still names the move that lost. States stay one of the five | Medium | spec A26, D24 ("appends the other side's move to `history` as `superseded`") | Task 2's history entry shape |

## Risk register

| Id | Risk | Lens | I × L | Class | Mitigation | Test |
|---|---|---|---|---|---|---|
| P3-R1 | A person's move is lost or rewritten by `resolve` | data-integrity | 3 × 2 | High | Both sides' moves stay in `history`; `resolve` aborts unless every conflict has a choice | `test_proposals_resolve.py::test_resolve_needs_a_choice_for_every_conflict` |
| P3-R2 | An issue is filed twice, to the wrong tracker, or with proposal text | external-contracts, privacy | 3 × 2 | High | `file` refuses a second filing; the body is the allowlist; `issues.md` checks the repository and takes the body from a file | `test_proposals_file.py::test_a_second_file_is_refused`, `test_issues_contract.py` |
| P3-R3 | A tracker reply steers the session or reaches a command | security | 3 × 1 | High | Only the id or `open`/`closed` is read, each checked against a pattern | `test_proposals_file.py::test_a_bad_issue_id_is_refused`, `test_proposals_sync.py::test_only_listed_accepted_ids_are_archived` |
| P3-R4 | `drop-run` removes what `origin` holds, reverts a run origin still has, or a crafted name reaches git | data-integrity, security | 3 × 2 | High | Pattern check before any git call; refuse a run file origin's tip holds; a once-pushed run file loses only its own file; the revert follows plan 2's path-safe rule | `test_proposals_drop_run.py::test_a_bad_name_exits_2_before_any_git_call`, `::test_a_run_file_on_origin_is_refused`, `::test_a_pushed_once_run_file_loses_only_itself` |

## Caller and test sweep

Searched `skills/`, `tests/`, `evals/` with `rg -n "decide|resolve|sync|issues\.md" skills/running-retro-of-retros tests/scripts`: only plan 2's `proposals.py` (its `argparse` subparsers) moves.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `proposals.py` gains subcommands | `proposals.py` `parser_for()` | caller | 1–5 | one `commands.add_parser(...)` per task |

## Trust-boundary table

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| `decide --reason-file` | `history.reason`, pushed | a person's reason | the person (D16: stays for good) | 1 | `test_proposals_decide.py::test_a_reason_with_a_secret_is_refused` |
| `decide <id>` | a file path on the branch | the id argument | the person or a steered session | 1 | `::test_a_bad_id_is_refused_before_any_read` |
| `file <id> --issue <n>` | the proposal's `issue`, later commands | the tracker's new id | the tracker | 3 | `test_proposals_file.py::test_a_bad_issue_id_is_refused` |
| `issues.md` create and state commands | the tracker CLI and `curl` | the body file, the repository from `origin` | the proposal (allowlist only), repository config | 3, 4 | `test_issues_contract.py` |
| `sync --closed <ids>` | archive moves | proposal ids | the person's reading of tracker state | 4 | `test_proposals_sync.py::test_only_listed_accepted_ids_are_archived` |
| `drop-run <run file>` | `git log`/`git rm` paths, the branch | the run file name a person passes | the person or a steered session | 5 | `test_proposals_drop_run.py::test_a_bad_name_exits_2_before_any_git_call`, `::test_a_run_file_on_origin_is_refused` |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 1 items 1–3; Task 2 items 1–3 (strong); trust rows 1–2 |
| C2 | 4 | 3–4 | Task 3 items 1–3; Task 4 items 1–2; trust rows 3–5; full suite |
| C3 | 5 | 5 | Task 5 items 1–5 (strong); trust row 6; focused tests (`test_proposals_drop_run.py`, `test_proposals_stale.py`, `test_proposals_revert.py`) |

---

### Task 1: `decide <id> <state>`

**Tier:** standard — a fixed table and file writes through plan 2's worktree.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/store.py` (`PERSON_MOVES`, `allowed_person_move`), `proposals.py` (`decide`)
- Test: `tests/scripts/test_proposals_decide.py`

**Callers that move with this task:** the `parser_for` row.

**Reviewer looks at:**
- The move table — mutation: allow `rejected` → `accepted` — killed by: `test_proposals_decide.py::test_exactly_the_section_1_moves_are_allowed[rejected-accepted]`.
- Reason required — mutation: make the reason optional for `rejected` — killed by: `::test_every_move_but_accepted_needs_a_reason_file`.
- Accepted files nothing — mutation: call a tracker — killed by: `::test_accepted_prints_the_draft_and_files_nothing`.

- Satisfies Spec AC: AC31.
- Decisions applied: A18, K6, K13, D18, P3-A1.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_decide.py`:

```python
"""#132 decide <id> <state>: the person's moves (AC31, K6, K13)."""
from __future__ import annotations

import itertools
from pathlib import Path

import pytest

from retro_support import BRANCH, branch_files, commit_files, front, init_repo, meta, proposal_text, proposals

STATES = ["proposed", "deferred", "rejected", "accepted", "archived"]
ALLOWED = {("proposed", "accepted"), ("proposed", "rejected"), ("proposed", "deferred"),
           ("deferred", "accepted"), ("deferred", "rejected"), ("deferred", "deferred")} | \
          {(s, "archived") for s in STATES}
PID = "20261212-abcdef"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    return r


def put(repo: Path, state: str) -> None:
    commit_files(repo, {f"proposals/{PID}.md": proposal_text(meta(state=state))}, f"set {state}")


def reason(tmp_path: Path, text: str = "Not worth it now.") -> Path:
    path = tmp_path / "reason.txt"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("start, to", list(itertools.product(STATES, STATES)))
def test_exactly_the_section_1_moves_are_allowed(repo: Path, tmp_path: Path, start: str, to: str) -> None:
    put(repo, start)
    args = ["decide", PID, to] + ([] if to == "accepted" else ["--reason-file", str(reason(tmp_path))])
    result = proposals(repo, *args, rc=None)
    state = front(branch_files(repo)[f"proposals/{PID}.md"])["state"]
    if (start, to) in ALLOWED:
        assert result.returncode == 0, result.stderr
        assert state == to
    else:
        assert result.returncode == 2 and state == start


@pytest.mark.parametrize("to", ["rejected", "deferred", "archived"])
def test_every_move_but_accepted_needs_a_reason_file(repo: Path, to: str) -> None:
    put(repo, "proposed")
    result = proposals(repo, "decide", PID, to, rc=2)
    assert "reason" in result.stderr


def test_the_move_is_appended_to_history(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    proposals(repo, "decide", PID, "rejected", "--reason-file", str(reason(tmp_path)))
    history = front(branch_files(repo)[f"proposals/{PID}.md"])["history"]
    assert history[-1]["from"] == "proposed" and history[-1]["to"] == "rejected" and history[-1]["by"] == "person"
    assert history[-1]["reason"] == "Not worth it now." and history[-1]["items_at"] == 2
    assert len(history) == 2


def test_a_crlf_reason_is_stored_with_plain_newlines(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    path = tmp_path / "crlf.txt"
    path.write_bytes(b"First line.\r\nSecond line.\rThird." + b"x" * 2100)
    proposals(repo, "decide", PID, "rejected", "--reason-file", str(path))
    text = front(branch_files(repo)[f"proposals/{PID}.md"])["history"][-1]["reason"]
    assert text.startswith("First line.\nSecond line.\nThird.") and "\r" not in text and len(text) == 2000


def test_accepted_prints_the_draft_and_files_nothing(repo: Path, monkeypatch) -> None:
    put(repo, "proposed")
    out = proposals(repo, "decide", PID, "accepted").stdout
    assert PID in out and "skills/a/SKILL.md" in out and "Body" not in out
    assert front(branch_files(repo)[f"proposals/{PID}.md"])["issue"] is None


def test_a_reason_with_a_secret_is_refused(repo: Path, tmp_path: Path) -> None:
    put(repo, "proposed")
    result = proposals(repo, "decide", PID, "rejected", "--reason-file",
                       str(reason(tmp_path, "see ghp_" + "a1" * 18)), rc=2)
    assert "K18" in result.stderr and "ghp_" not in result.stderr


@pytest.mark.parametrize("bad", ["../x", "20261212-ABCDEF", "x"])
def test_a_bad_id_is_refused_before_any_read(repo: Path, bad: str) -> None:
    result = proposals(repo, "decide", bad, "archived", "--reason-file", "/dev/null", rc=2)
    assert "id" in result.stderr


def test_a_missing_proposal_is_reported(repo: Path, tmp_path: Path) -> None:
    result = proposals(repo, "decide", PID, "archived", "--reason-file", str(reason(tmp_path)), rc=2)
    assert "no proposal" in result.stderr
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_decide.py` — Expected: FAIL (`decide` is not a command).

- [ ] **Step 3: GREEN.** `store.PERSON_MOVES` is the `ALLOWED` set above, written in `store.py` as a frozenset; `proposals.py decide <id> <state> [--reason-file F]`: check `id` against `store.ID` first; `read_branch`, refuse on `newer`; refuse moves outside `PERSON_MOVES` (exit 2); read the reason file (required unless `accepted`) as UTF-8, turn CRLF and lone CR into LF, cut it at 2,000 characters (P3-A6), run `checks.secret_tokens` on it (refuse with "K18" and no token); append `{date: now(), from, to, by: "person", reason, items_at: len(items)}`; write through `branchops.worktree`, regenerate `INDEX.md`, commit `decide <id> <to>` with `branchops.commit_checked(wt, f"decide {id} {to}", tracker=branchops.tracker(root))` (P3-A6); `branchops.push(root, before=None)`; for `accepted`, print the issue draft: id, kind, target, item and change counts, and the branch path.

- [ ] **Step 4: run the task's tests and the store's.** `uv run pytest -q tests/scripts/test_proposals_decide.py tests/scripts/test_proposals_store.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** The "write one proposal, regenerate the index, commit, push" sequence is shared with `record`; keep it as `branchops.commit_proposals(root, proposals, message)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/store.py skills/running-retro-of-retros/scripts/proposals.py tests/scripts/test_proposals_decide.py
git commit -m "feat(132): decide, the person's moves with a reason from a file (#132 A18 K13)"
```

---

### Task 2: `resolve <id> --take local|origin`

**Tier:** strong — it completes a merge a conflict stopped, and must keep both moves.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`resolve`), `branchops.py` (`merge_with_choices`)
- Test: `tests/scripts/test_proposals_resolve.py`

**Callers that move with this task:** the `parser_for` row.

**Reviewer looks at:**
- Every conflict needs a choice — mutation: resolve unnamed conflicts with origin's side — killed by: `test_proposals_resolve.py::test_resolve_needs_a_choice_for_every_conflict`.
- The losing move is kept — mutation: drop it — killed by: `::test_take_origin_keeps_the_local_move_as_superseded`.
- It pushes only when the merge commits — mutation: push after abort — killed by: `::test_resolve_needs_a_choice_for_every_conflict` (origin unchanged).

- Satisfies Spec AC: AC44, AC49.
- Decisions applied: D9, D24, A26, P3-A5.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_resolve.py`:

```python
"""#132 resolve <id> --take local|origin (AC44, AC49, D24)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text, proposals, with_origin

A, B = "20261212-aaaaaa", "20261212-bbbbbb"


@pytest.fixture
def conflict(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A)), f"proposals/{B}.md": proposal_text(meta(id=B))}, "two")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    for pid in (A, B):
        m = meta(id=pid, state="rejected")
        m["history"].append({"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "o", "items_at": 2})
        commit_files(a, {f"proposals/{pid}.md": proposal_text(m)}, "origin rejects")
    git(a, "push", "-q", "origin", BRANCH)
    for pid in (A, B):
        m = meta(id=pid, state="deferred")
        m["history"].append({"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l", "items_at": 2})
        commit_files(b, {f"proposals/{pid}.md": proposal_text(m)}, "local defers")
    proposals(b, "push", rc=1)
    return origin, b


def test_resolve_needs_a_choice_for_every_conflict(conflict) -> None:
    origin, b = conflict
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "resolve", A, "--take", "origin", rc=1)
    assert B in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_take_origin_keeps_the_local_move_as_superseded(conflict) -> None:
    origin, b = conflict
    proposals(b, "resolve", A, "--take", "origin", B, "--take", "local")
    files = branch_files(origin)
    a_meta, b_meta = front(files[f"proposals/{A}.md"]), front(files[f"proposals/{B}.md"])
    assert a_meta["state"] == "rejected" and b_meta["state"] == "deferred"
    assert a_meta["history"][-1]["to"] == "deferred" and a_meta["history"][-1]["superseded"] is True
    assert b_meta["history"][-1]["to"] == "rejected" and b_meta["history"][-1]["superseded"] is True
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)
    assert "history" not in proposals(b, "list").stderr      # a resolve is not reported as a rewrite (plan 2 task 9)


def test_a_skipped_file_from_origin_does_not_block_resolve(tmp_path: Path) -> None:
    # P3-A6: commit_checked reads only what the merge changes against both parents, so a malformed file that
    # someone else pushed is skipped and reported by reads, never a reason the resolve can't finish.
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A))}, "one")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    m = meta(id=A, state="rejected")
    m["history"].append({"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "o", "items_at": 2})
    commit_files(a, {f"proposals/{A}.md": proposal_text(m), "proposals/20261212-bad000.md": "not a proposal"}, "origin")
    git(a, "push", "-q", "origin", BRANCH)
    m = meta(id=A, state="deferred")
    m["history"].append({"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l", "items_at": 2})
    commit_files(b, {f"proposals/{A}.md": proposal_text(m)}, "local")
    proposals(b, "push", rc=1)
    proposals(b, "resolve", A, "--take", "origin")
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)
    assert "20261212-bad000" in proposals(b, "list").stderr


def test_the_next_push_succeeds(conflict) -> None:
    origin, b = conflict
    proposals(b, "resolve", A, "--take", "local", B, "--take", "local")
    assert proposals(b, "push").returncode == 0


def test_resolve_with_no_conflict_says_so(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "solo")
    proposals(a, "fetch")
    result = proposals(a, "resolve", A, "--take", "local", rc=2)
    assert "no conflict" in result.stderr
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_resolve.py` — Expected: FAIL (`resolve` is not a command).

- [ ] **Step 3: GREEN.** `proposals.py resolve (<id> --take local|origin)+` (argparse: positional ids and repeated `--take`, paired in order; each id checked against `store.ID`): `branchops.fetch_ref`; in a fresh worktree on the local branch, `git merge --no-ff --no-commit refs/remotes/origin/<BRANCH>`; list the conflicting `proposals/*.md`; if none, abort and exit 2 "no conflict"; if any lacks a choice, `git merge --abort`, exit 1 naming each id without one; for each, read both sides (`git show :2:<path>` local, `:3:<path>` origin), take the chosen side's file and append the other side's last `history` entry with `superseded: true` (P3-A5); label and `INDEX.md` conflicts as in `fetch`; commit `resolve <ids>` with `branchops.commit_checked(wt, f"resolve {' '.join(ids)}", tracker=branchops.tracker(root))` (P3-A6); `branchops.push(root, before=None)`.

- [ ] **Step 4: run the task's tests and plan 2's push tests.** `uv run pytest -q tests/scripts/test_proposals_resolve.py tests/scripts/test_proposals_push.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `resolve`'s label and index handling repeats `merge_origin`'s; call one helper. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/proposals.py skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_resolve.py
git commit -m "feat(132): resolve completes a D9 merge and keeps both moves (#132 D24 A26)"
```

---

### Task 3: `file <id>`, and `references/issues.md`

**Tier:** standard — the commands are written out; `proposals.py` only drafts and records.

**Files:**
- Create: `skills/running-retro-of-retros/references/issues.md`
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`file`); it uses plan 2's `store.ISSUE`
- Test: `tests/scripts/test_proposals_file.py`, `tests/scripts/test_issues_contract.py`

**Callers that move with this task:** the `parser_for` row.

**Reviewer looks at:**
- One filing — mutation: allow `--issue` when `issue` is set — killed by: `test_proposals_file.py::test_a_second_file_is_refused`.
- The allowlist body — mutation: include the body — killed by: `::test_the_draft_holds_only_the_allowlist`.
- Opt-in — mutation: ignore `tracker_comments` — killed by: `::test_file_refuses_without_a_tracker_or_opt_in[comments-off]`.

- Satisfies Spec AC: AC32, AC33.
- Decisions applied: K6, K7, P3-A2, P3-A4.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_file.py`:

```python
"""#132 file <id>: one filing, an allowlist body, opt-in by tracker_comments (AC32, K6, K7)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import branch_files, commit_files, front, init_repo, meta, proposal_text, proposals

PID = "20261212-abcdef"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    (r / ".claude").mkdir()
    (r / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "github", "tracker_comments": True}))
    proposals(r, "fetch")
    commit_files(r, {f"proposals/{PID}.md": proposal_text(meta(state="accepted"), "PRIVATE BODY\n")}, "accepted")
    return r


def test_the_draft_holds_only_the_allowlist(repo: Path, tmp_path: Path) -> None:
    out_file = tmp_path / "issue.md"
    out = proposals(repo, "file", PID, "--draft", str(out_file)).stdout
    body = out_file.read_text()
    assert body.splitlines() == [f"id: {PID}", "kind: rule", "target: skills/a/SKILL.md", "items: 2", "changes: 2",
                                 f"proposal: retrospective-proposals:proposals/{PID}.md"]
    assert "retrospective-proposals:proposals/20261212-abcdef.md" in body
    assert "PRIVATE" not in body + out and "maintainer" not in body


def test_recording_the_issue_sets_it_once(repo: Path) -> None:
    proposals(repo, "file", PID, "--issue", "123")
    assert front(branch_files(repo)[f"proposals/{PID}.md"])["issue"] == "123"


def test_a_second_file_is_refused(repo: Path, tmp_path: Path) -> None:
    proposals(repo, "file", PID, "--issue", "123")
    assert "already" in proposals(repo, "file", PID, "--issue", "124", rc=2).stderr
    assert "already" in proposals(repo, "file", PID, "--draft", str(tmp_path / "x.md"), rc=2).stderr


@pytest.mark.parametrize("bad", ["12a", "1;rm", "../1", ""])
def test_a_bad_issue_id_is_refused(repo: Path, bad: str) -> None:
    assert "pattern" in proposals(repo, "file", PID, "--issue", bad, rc=2).stderr


@pytest.mark.parametrize("case", ["no-tracker", "none", "comments-off"])
def test_file_refuses_without_a_tracker_or_opt_in(repo: Path, tmp_path: Path, case: str) -> None:
    config = {"no-tracker": {}, "none": {"issue_tracker": "none", "tracker_comments": True},
              "comments-off": {"issue_tracker": "github"}}[case]
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps(config))
    assert proposals(repo, "file", PID, "--draft", str(tmp_path / "x.md"), rc=2).returncode == 2


def test_only_accepted_proposals_are_filed(repo: Path, tmp_path: Path) -> None:
    commit_files(repo, {f"proposals/{PID}.md": proposal_text(meta(state="proposed"))}, "back")
    assert "accepted" in proposals(repo, "file", PID, "--draft", str(tmp_path / "x.md"), rc=2).stderr


def test_jira_ids_follow_the_tracker_pattern(repo: Path) -> None:
    (repo / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "jira", "tracker_comments": True}))
    proposals(repo, "file", PID, "--issue", "RE-42")
    assert front(branch_files(repo)[f"proposals/{PID}.md"])["issue"] == "RE-42"
```

And `tests/scripts/test_issues_contract.py` (AC33):

```python
"""#132 AC33: references/issues.md inherits hosts.md's rules for every tracker entry (K7)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REF = Path(__file__).resolve().parents[2] / "skills" / "running-retro-of-retros" / "references" / "issues.md"
TRACKERS = ["github", "gitlab", "jira", "linear", "beads", "none"]


def section(name: str) -> str:
    text = REF.read_text(encoding="utf-8")
    match = re.search(rf"^### `{name}`\n(.*?)(?=^### |\Z)", text, re.DOTALL | re.MULTILINE)
    assert match, name
    return match.group(1)


def test_the_rules_cover_the_repository_credentials_body_and_grants() -> None:
    rules = REF.read_text(encoding="utf-8").split("## ", 2)[1]
    assert "git config --get remote.origin.url" in rules
    assert "environment" in rules and "never on a command line" in rules
    assert "No grants" in rules and "tracker_comments" in rules


@pytest.mark.parametrize("name", ["github", "gitlab", "jira", "linear"])
def test_each_tracker_creates_from_a_file_and_prints_only_the_id(name: str) -> None:
    text = section(name)
    assert "**Create:**" in text and "<file>" in text and "**State:**" in text
    assert "--jq" in text or "python3 -I -c" in text


@pytest.mark.parametrize("name", ["beads", "none"])
def test_beads_and_none_file_nothing(name: str) -> None:
    assert "No issue is filed" in section(name)


def test_every_tracker_has_an_entry() -> None:
    for name in TRACKERS:
        section(name)
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_file.py tests/scripts/test_issues_contract.py` — Expected: FAIL (`file` missing; `issues.md` missing).

- [ ] **Step 3: GREEN.** `proposals.py file <id> (--draft <out> | --issue <id>)` per P3-A2 (`--issue` sets the proposal's `issue`, regenerates `INDEX.md` and commits `file <id> <issue>` with `branchops.commit_checked(wt, message, tracker=branchops.tracker(root))`, P3-A6, then pushes): reads `issue_tracker` and `tracker_comments` with `gather.read_config`; the id pattern per tracker is plan 2's `store.ISSUE` (the table in `hosts.md`). The draft's title is `retro proposal <id>: <kind> for <target>`, and its body is exactly these lines: `id: <id>`, `kind: <kind>`, `target: <target>`, `items: <n>`, `changes: <n>`, `proposal: retrospective-proposals:proposals/<id>.md`. Write `references/issues.md`:

```markdown
# Filing an accepted proposal

How a person files an `accepted` proposal as a tracker issue with `proposals.py file`, and checks it with `sync`. Use only the entry for `issue_tracker` in `.claude/resistance-engine.json`, and only when `tracker_comments` is `true`.

## Rules for every entry

- **Only when a person runs it.** No schedule and no skill grant runs a command from this file. **No grants:** each command goes through the person's permission prompt.
- **Opt-in:** only when `issue_tracker` is set to a tracker below and `tracker_comments` is `true` (K7); otherwise file nothing.
- **The repository** comes from `git config --get remote.origin.url`, checked as `running-retrospectives/references/hosts.md` says for the same host; with no match, file nothing and report it without printing the URL.
- **Credentials** come only from the environment variables an entry names, fed with `printf` to `curl --config -`.
- **The body** is the file `proposals.py file <id> --draft <file>` wrote: the allowlist only. Pass it as a file, never on a command line, and never build a command from its text.
- **What comes back** is data: each command prints only the new issue's id, or `open` or `closed`, through its own filter. Record the id with `proposals.py file <id> --issue <id>`; it checks the id against the tracker's pattern.

### `github`

- **Create:** `gh api -X POST repos/<owner>/<name>/issues -F title=@<title file> -F body=@<file> --jq .number`.
- **State:** `gh api repos/<owner>/<name>/issues/<id> --jq .state`.

### `gitlab`

- **Create:** `glab api --method POST projects/<project>/issues --field title=@<title file> --field description=@<file> | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["iid"])'`.
- **State:** `glab api projects/<project>/issues/<id> | python3 -I -c 'import json, sys; s = json.load(sys.stdin)["state"]; print("open" if s == "opened" else "closed")'`.

### `jira`

`JIRA_BASE_URL`, `JIRA_API_TOKEN` and `JIRA_EMAIL` as in `hosts.md`; the project key is `JIRA_PROJECT`, matching `^[A-Z][A-Z0-9]+$`.

- **Create:** write the JSON body with `python3 -I -c 'import json, os, sys; json.dump({"fields": {"project": {"key": os.environ["JIRA_PROJECT"]}, "summary": open(sys.argv[1]).read().strip(), "description": open(sys.argv[2]).read(), "issuetype": {"name": "Task"}}}, open(sys.argv[3], "w"))' <title file> <file> <json file>`, then `… | curl --config - --fail --silent --show-error -H "Content-Type: application/json" --data-binary @<json file> "$JIRA_BASE_URL/rest/api/2/issue" | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["key"])'`.
- **State:** `… | curl --config - --fail --silent --show-error "$JIRA_BASE_URL/rest/api/2/issue/<id>?fields=status" | python3 -I -c 'import json, sys; c = json.load(sys.stdin)["fields"]["status"]["statusCategory"]["key"]; print("closed" if c == "done" else "open")'`.

### `linear`

`LINEAR_API_KEY` as in `hosts.md`; the team is `LINEAR_TEAM_ID`.

- **Create:** write the JSON body with `python3 -I -c 'import json, os, sys; json.dump({"query": "mutation($t: String!, $d: String!, $team: String!) { issueCreate(input: {title: $t, description: $d, teamId: $team}) { issue { identifier } } }", "variables": {"t": open(sys.argv[1]).read().strip(), "d": open(sys.argv[2]).read(), "team": os.environ["LINEAR_TEAM_ID"]}}, open(sys.argv[3], "w"))' <title file> <file> <json file>`, then post it as `hosts.md` does, piped into `python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["issueCreate"]["issue"]["identifier"])'`.
- **State:** query `issue(id: $id) { state { type } }` the same way, piped into `python3 -I -c 'import json, sys; t = json.load(sys.stdin)["data"]["issue"]["state"]["type"]; print("closed" if t in ("completed", "canceled") else "open")'`.

### `beads`

No issue is filed: the proposal on the branch is the record. Archive it with `decide <id> archived` when its work is done.

### `none`

No issue is filed.
```

`proposals.py file --draft` also writes the title to `<out>.title` beside the body, for the create command's `<title file>`.

- [ ] **Step 4: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_file.py tests/scripts/test_issues_contract.py tests/scripts/test_proposals_store.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `store.ISSUE` and `hosts.md`'s table must agree: add to `test_issues_contract.py` a check that each pattern in `store.ISSUE` appears verbatim in `running-retrospectives/references/hosts.md`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/references/issues.md skills/running-retro-of-retros/scripts/proposals.py tests/scripts/test_proposals_file.py tests/scripts/test_issues_contract.py
git commit -m "feat(132): file an accepted proposal as one issue, with an allowlist body (#132 K6 K7)"
```

---

### Task 4: `sync`

**Tier:** standard — two thin commands over `decide`'s write path; GREEN is given against the interfaces.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`sync`)
- Test: `tests/scripts/test_proposals_sync.py`

**Callers that move with this task:** the `parser_for` row.

**Reviewer looks at:**
- Only accepted with an issue — mutation: archive any listed id — killed by: `test_proposals_sync.py::test_only_listed_accepted_ids_are_archived`.
- List prints ids only — mutation: print the body — killed by: `::test_list_prints_proposal_and_issue_ids_only`.

- Satisfies Spec AC: AC34.
- Decisions applied: A18, P3-A3.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_sync.py`:

```python
"""#132 sync: archive accepted proposals whose issue is closed; only ids are read (AC34, A18)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import branch_files, commit_files, front, init_repo, meta, proposal_text, proposals


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    (r / ".claude").mkdir()
    (r / ".claude" / "resistance-engine.json").write_text(json.dumps({"issue_tracker": "github", "tracker_comments": True}))
    proposals(r, "fetch")
    commit_files(r, {
        "proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa", state="accepted", issue="7"), "BODY A\n"),
        "proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb", state="accepted"), "BODY B\n"),
        "proposals/20261212-cccccc.md": proposal_text(meta(id="20261212-cccccc", state="proposed", issue="8"), "BODY C\n")}, "three")
    return r


def test_list_prints_proposal_and_issue_ids_only(repo: Path) -> None:
    out = proposals(repo, "sync", "--list").stdout
    assert out.split() == ["20261212-aaaaaa", "7"]


def test_only_listed_accepted_ids_are_archived(repo: Path) -> None:
    result = proposals(repo, "sync", "--closed", "20261212-aaaaaa", "20261212-cccccc", rc=2)
    assert "20261212-cccccc" in result.stderr
    files = branch_files(repo)
    assert front(files["proposals/20261212-aaaaaa.md"])["state"] == "accepted"
    proposals(repo, "sync", "--closed", "20261212-aaaaaa")
    m = front(branch_files(repo)["proposals/20261212-aaaaaa.md"])
    assert m["state"] == "archived" and m["history"][-1]["reason"] == "issue closed"


def test_with_no_tracker_sync_says_to_archive_by_hand(repo: Path) -> None:
    (repo / ".claude" / "resistance-engine.json").write_text("{}")
    assert "decide" in proposals(repo, "sync", "--list", rc=2).stderr
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_sync.py` — Expected: FAIL (`sync` is not a command).

- [ ] **Step 3: GREEN.** `proposals.py sync (--list | --closed <id>...)`: with no tracker set (or `none`), exit 2 "no tracker: archive with decide <id> archived"; `--list` prints `<proposal id> <issue id>` for each `accepted` proposal with an `issue`; `--closed` checks every id first (pattern, exists, `accepted`, has an `issue`), refusing the whole call naming each bad id, then archives each with reason `issue closed` in one commit through task 1's helper (which calls `branchops.commit_checked(wt, message, tracker=branchops.tracker(root))`, P3-A6), and pushes.

- [ ] **Step 4: run the task's tests and the plan's.** `uv run pytest -q tests/scripts/test_proposals_*.py tests/scripts/test_issues_contract.py` then `uv run pytest -q` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** None expected. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/proposals.py tests/scripts/test_proposals_sync.py
git commit -m "feat(132): sync archives accepted proposals whose issue is closed (#132 A18)"
```

---

### Task 5: `drop-run <run file>`, the way out of a D30 stop

**Tier:** strong — it removes branch content on a person's word, and its argument reaches git.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`drop-run`, `run_file_arg`), `skills/running-retro-of-retros/scripts/branchops.py` (`drop_run`)
- Test: `tests/scripts/test_proposals_drop_run.py`

**Callers that move with this task:** the `parser_for` row.

**Reviewer looks at:**
- The pattern first — mutation: check the name after finding the checkout — killed by: `test_proposals_drop_run.py::test_a_bad_name_exits_2_before_any_git_call`.
- Origin's tip holds it — mutation: skip that refusal — killed by: `::test_a_run_file_on_origin_is_refused`.
- Pushed once — mutation: revert the run commit of a once-pushed run file — killed by: `::test_a_pushed_once_run_file_loses_only_itself` (its proposal stays).
- The revert rule is plan 2's — mutation: `git revert` the run commit whole — killed by: `::test_a_revert_that_cant_be_made_names_the_paths`.
- No push — mutation: push after the commit — killed by: `::test_a_stop_has_a_way_out` (origin unchanged after `drop-run`).

- Satisfies Spec AC: AC59 "A stop has a way out", "A way out after an append", "Pushed once counts as pushed", "Paths are checked first" (the `drop-run` half); AC3's never-granted `drop-run` is plan 5 task 4.
- Decisions applied: D30, K6, D18, A19 (as amended), P2-A21, P2-A22, P2-A23, P3-A7.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_drop_run.py`:

```python
"""#132 drop-run <run file>: the person's way out of a D30 stop (AC59)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals,
                           with_origin)

import branchops  # noqa: E402
import store  # noqa: E402

D, E = "d" * 40, "e" * 40
Y = "20261212-bbbbbb"


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def run_file(nonce: str, covered: list[str], ran_by: str = "schedule") -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW, "ran_by": ran_by,
            "covered": [{"change": c, "target": c, "blob": "f" * 40} for c in covered]}
    return store.run_file_name(NOW, nonce), store.render_run(data)


R_NAME, R = run_file("1" * 16, [D, E])
P_NAME, P = run_file("2" * 16, [D, E], "person")
S_NAME, S = run_file("3" * 16, [D])
Q_NAME, Q = run_file("4" * 16, [D], "person")
QE_NAME, QE = run_file("5" * 16, [E], "person")


def origin_gets(a: Path, name: str, text: str) -> None:
    commit_files(a, {name: text}, "origin's run")
    git(a, "push", "-q", "origin", BRANCH)


def covering(repo: Path, change: str) -> list[str]:
    runs = store.read_branch(repo, BRANCH).runs
    return sorted(n for n, entries in store.effective_covered(runs).items() if change in [e["change"] for e in entries])


@pytest.mark.parametrize("bad", ["../x", "runs/x.md", "runs/../proposals/20261212-abcdef.md", ""])
def test_a_bad_name_exits_2_before_any_git_call(bad: str, monkeypatch, tmp_path: Path) -> None:
    import proposals as cli
    calls: list = []
    real = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: calls.append(a) or real(*a, **k))
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as stop:
        cli.main(["drop-run", bad])
    assert stop.value.code == 2 and calls == []


def test_a_stop_has_a_way_out(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    proposals(b, "push", rc=1)
    before_origin = git(origin, "rev-parse", BRANCH)
    out = proposals(b, "drop-run", P_NAME).stdout
    assert P_NAME not in branch_files(b) and "push" in out
    assert git(origin, "rev-parse", BRANCH) == before_origin             # drop-run pushes nothing
    proposals(b, "push")
    assert covering(origin, D) == [Q_NAME] and branchops.d30_stops(b) == []


def test_a_way_out_after_an_append(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "a person's record")
    origin_gets(a, S_NAME, S)
    proposals(b, "fetch")                                                # merges S and appends P's supersedes
    assert store.read_branch(b, BRANCH).runs[P_NAME]["supersedes"] == [{"run": S_NAME, "changes": [D]}]
    origin_gets(a, QE_NAME, QE)
    proposals(b, "push", rc=1)                                           # P against a person run on E
    proposals(b, "drop-run", P_NAME)
    files = branch_files(b)
    assert P_NAME not in files and f"proposals/{Y}.md" not in files and S_NAME in files
    proposals(b, "push")
    assert covering(origin, D) == [S_NAME] and covering(origin, E) == [QE_NAME]


def test_a_pushed_once_run_file_loses_only_itself(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "a person's record")
    proposals(b, "push")
    proposals(a, "fetch")
    commit_files(a, {P_NAME: None}, "someone deletes the run file on origin")
    git(a, "push", "-q", "origin", BRANCH)
    tip = git(b, "rev-parse", BRANCH)
    proposals(b, "drop-run", P_NAME)
    assert git(b, "rev-parse", f"{BRANCH}^") == tip
    changed = git(b, "diff-tree", "--no-commit-id", "--name-only", "-r", BRANCH).splitlines()
    assert changed == [P_NAME]
    proposals(b, "push")
    files = branch_files(origin)
    assert P_NAME not in files and f"proposals/{Y}.md" in files


def test_a_run_file_on_origin_is_refused(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    proposals(b, "push")
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "drop-run", P_NAME, rc=2)
    assert "origin" in result.stderr and git(b, "rev-parse", BRANCH) == before


def test_a_run_file_the_branch_lacks_is_refused(pair) -> None:
    _, _, b = pair
    assert "no run file" in proposals(b, "drop-run", P_NAME, rc=2).stderr


def test_a_revert_that_cant_be_made_names_the_paths(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "a person's record")
    commit_files(b, {f"proposals/{Y}.md": proposal_text(meta(id=Y, state="deferred"))}, "decide Y deferred")
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "drop-run", P_NAME, rc=1)
    assert Y in result.stderr and ("decide" in result.stderr or "resolve" in result.stderr)
    assert git(b, "rev-parse", BRANCH) == before


def test_a_schedule_run_is_dropped_too(pair) -> None:
    _, _, b = pair
    commit_files(b, {R_NAME: R}, "a schedule record, unpushed")
    proposals(b, "drop-run", R_NAME)
    assert R_NAME not in branch_files(b)
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_drop_run.py` — Expected: FAIL (`drop-run` is not a command).

- [ ] **Step 3: GREEN.**

```python
# proposals.py
def run_file_arg(value: str) -> str        # argparse type: store.RUN_FILE.fullmatch, else ArgumentTypeError (exit 2)
def cmd_drop_run(root: Path, run_file: str) -> int
# branchops.py
def drop_run(root, run_file: str) -> list[str]   # the messages; BranchError(2) refusals, BranchError(1) stops
```

`drop-run`'s subparser declares `run_file` with `type=run_file_arg`, so argparse refuses a bad name (exit 2, `proposals: drop-run takes a run file name runs/<YYYYMMDDTHHMMSSZ>-<6 hex>-retro-of-retros.md`, never echoing the value) before `main` finds the checkout. `branchops.drop_run`: `remove_leftover_worktrees`; the local branch must exist and hold the marker (else `BranchError(2)`); `read_branch(REF)` must list `run_file` under `runs` or as a skipped run file (`git cat-file -e <REF>:<run_file>`), else `BranchError(2, "no run file <name> on the local branch")`; with an origin, `fetch_ref`; if `ORIGIN_REF` holds the file, `BranchError(2, "origin's branch holds <name>; drop-run takes only a run file origin lacks (D30)")`. If `local_only(root, run_file)`: `new = revert_run(root, local, run_file, origin_ref=<ORIGIN_REF if it resolves, else None>, message=f"drop-run {run_file} (D30)")`, so its stops name the paths and say to run `decide` or `resolve` on them first. Else (pushed once, origin no longer holds it): in a `worktree(root, local)`, `git rm -q -- <run_file>`, regenerate nothing else, `commit_checked(wt, f"drop-run {run_file}: origin once held it (D30)", tracker=tracker(root))`. Move the ref with `update-ref -m "proposals: drop-run" REF new local` (conditional), and return `dropped <name>; run proposals.py push to send it`. It never pushes and never runs from the routine (never granted, plan 5 task 4).

- [ ] **Step 4: run the task's tests and plan 2's D30 tests.** `uv run pytest -q tests/scripts/test_proposals_drop_run.py tests/scripts/test_proposals_stale.py tests/scripts/test_proposals_revert.py` then `uv run pytest -q` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `drop_run`'s once-pushed removal and `revert_run` both end with "commit in a worktree, return the id"; keep one `_commit_in(root, base, edit, message)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/proposals.py skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_drop_run.py
git commit -m "feat(132): drop-run, a person's way out of a D30 stop (#132 D30)"
```
