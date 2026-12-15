# Retro of retros, plan 3 of 5: the person-run commands Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give a person the commands that move proposals and file them: `decide`, `resolve`, `file` (with `references/issues.md`) and `sync`, and `drop-run`, which clears a D30 stop. None is ever granted (K6, D18). After plan 3's checkpoint C1, D31 makes `resolve` take a deleted or unreadable side (task 6) and makes `fetch`, `resolve` and `push` fail closed after a purge (task 7); `decide` refuses a blank reason (task 5). After task 8, D32 splits a run record into part files so a run covers every uncovered change under K12's 20 KB cap: task 9 reads it all or nothing and makes `supersedes` name a run, task 10 writes it and takes it whole in D30's revert and `drop-run`.

**Architecture:** No architecture model. Adds subcommands to `skills/running-retro-of-retros/scripts/proposals.py`, a pure state table in `store.py`, and `skills/running-retro-of-retros/references/issues.md`. Builds on plan 2's `store.py`, `branchops.py` and `checks.py`.

**Tech Stack:** Python 3 standard library, git, pytest.

**Spec:** `docs/specs/2026-12-11-132-retro-of-retros.md` — decisions applied: D9, D15, D16, D18, D24, D30 (as amended by D32), D31, D32, K5 (as amended by D31), K6, K7, K12, K13, A18, A19 (as amended by D30), A26 (as amended by D31).

**Open decisions:** none High — assumptions: P3-A1 to P3-A16 in `## Assumptions`. D31's spec gaps found while planning are listed for the owner in the hand-off; the plan applies P3-A9 to P3-A11 meanwhile.

**Size:** 10 tasks, 2 entry paths (the person-run `proposals.py` commands, `drop-run` among them; and, in tasks 7, 9 and 10, plan 2's routine commands `fetch`, `push` and `record`, which D31 (d) and D32 change), about 1,800 lines (reported, not a target). Tasks 1–4 are built; tasks 6, 7 and 8 describe GREEN against interfaces (signatures and rules in prose), with their RED tests in full. Task 7 sits here, not in a plan of its own: it changes `branchops.fetch_ref`, which `resolve` (task 6) and `drop-run` (task 8) call, so it has to land between them. Tasks 9 and 10 (D32) come after task 8 because task 10 extends `drop-run`, and before plan 4, whose `select` reads runs through `store.read_branch` and so gets whole run records with no change of its own.

**Trust boundary:** changed — see `## Trust-boundary table`.

**Risk:** High — lenses: data-integrity, external-contracts, privacy, agent-actions.

### Risk & Confidence Assessment

**Confidence:** 85% — the moves are a small table; filing and syncing reach a tracker only through commands the person runs.

**Complexity Risk:** High — driving variable: `resolve` redoes a D9 merge and must keep both sides' moves in `history`, and D31 adds deleted and unreadable sides and a fail-closed check on the remote-tracking ref that every command shares.

**Environmental Risk:** Medium — driving variable: tracker CLIs and credentials are absent in tests; the tracker commands in `issues.md` are checked by a contract test, not run.

**Main failure modes:** P3-R1, P3-R2, P3-R3, P3-R4, P3-R6.

**Unknown variables:**
- The exact output of each tracker's create command when its CLI version differs (each `issues.md` command prints only the new id through its own filter, so the format is fixed there).
- How `git merge` stages a modify/delete conflict (stages 1 and 2 or 3, one of them missing) across git versions; task 6's tests pin what it needs on the version CI runs.

---

## Spec ingestion

Plan 1's `## Spec ingestion` holds the command and output (spec at `4a17b98`). Task 8 (`drop-run`, D30) was written from the re-ingestion recorded there for amendment D30 (spec at `e1f12b5`, sha256 `bbc14c3b…`). Tasks 5–7 and the checkpoint C1 notes were written from the re-ingestion for amendment D31 (spec at `99a10e1`, 1,187 lines, sha256 `37d5d3c1…`); task 7's self-review fixes follow the owner's two D31 (d) answers recorded in the spec at `442dc7f` (`wc -lc`: 1187 lines, 167067 bytes; sha256 `a67f518b0b149464a2c6013257a888d6cec9d7a9217375d9273f59a01cef08a2`), which changed only the D31 row, after reading the built code of tasks 1–4 (`branchops.merge_with_choices`, `_start_merge`, `_conflict_line`, `_settle`, `_side`, `_superseded`, `commit_proposals`, `fetch_ref`, `push`; `proposals.cmd_resolve`, `_reason`). The latest re-ingestion, at `d623b65` (D31 (d) as extended, AC60 "The purge docs" and "A deleted origin branch"), is in plan 1 and is the spec tasks 1–8 follow. Tasks 9 and 10 were written from the spec at `cb7607f` (D32 signed off; `wc -lc`: 1259 lines, 183252 bytes; sha256 `7e46e7126fca3508c0ddfa824792edcf3d435ab8416282c7847a763614320de7`), after reading the built `store.parse_run`, `_bad_run`, `_bad_supersedes`, `read_branch`, `check_supersedes`, `effective_covered`, `render_run`, `branchops.commit_problems`, `LAYOUT`, `run_commit`, `later_changes`, `revert_run`, `_overlaps`, `resolve_stale`, `_append_supersedes` and `proposals.cmd_record`.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| P3-A1 | `decide` takes the reason with `--reason-file <path>`; the file's text, cut at 2,000 characters, goes into the `history` entry's `reason` after K18 (a reason with a secret-shaped token is refused). `accepted` takes no reason | Medium | spec A19 ("takes every text field from a file"), D16 (a reason stays in history for good) | Task 1 |
| P3-A2 | Filing is two person-run calls around one tracker command: `file <id> --draft <out file>` writes the issue body (the allowlist: id, target, item and change counts, the proposal file's path on the branch) and prints the title; the person runs `issues.md`'s create command, which prints only the new issue id; then `file <id> --issue <new id>` records it and pushes. Both calls refuse when `issue_tracker` is unset or `none`, when `tracker_comments` isn't `true` (K7's opt-in), when the proposal isn't `accepted`, or when `issue` is already set | Medium | spec K6, K7, AC32 | Task 3; `issues.md` |
| P3-A3 | `sync` is likewise two calls: `sync --list` prints each `accepted` proposal with an `issue` as `<proposal id> <issue id>`; the person runs `issues.md`'s state command for each, which prints only `open` or `closed`; `sync --closed <proposal id> ...` archives those, with reason `issue closed` | Medium | spec A18, AC34 | Task 4 |
| P3-A4 | A link to the proposal file is the branch path `retrospective-proposals:proposals/<id>.md`, not a host URL, so no host is assumed | Low | spec K6 ("a link to the proposal file") | Task 3 |
| P3-A6 | Every command here (`decide`, `resolve`, `file`, `sync`, `drop-run`) commits through `branchops.commit_checked(wt, message, tracker=branchops.tracker(root))` (plan 2's P2-A14; the tracker is read from the main checkout's `.claude/resistance-engine.json`, never the worktree's, so a proposal with an `issue` passes the same check reads make), so a file a later read would skip is never committed; it reads only the files the commit changes (for `resolve`'s merge, those differing from both parents), so a malformed file someone else pushed never blocks a command (`test_a_skipped_file_from_origin_does_not_block_resolve`). `decide` reads the reason file as UTF-8, turns CRLF and lone CR into LF, then cuts it at 2,000 characters (`store.REASON_LIMIT`), so the reader accepts what is written (checkpoint C1 of plan 2) | Low | plan 2 P2-A14, P2-A15 | Tasks 1, 2 and 4 |
| P3-A7 | `drop-run <run file>` checks its argument against `store.RUN_FILE` as an argparse `type`, so a bad name exits 2 before `proposals.py` finds the checkout or runs any git command. It then fetches origin's branch into the remote-tracking ref (`branchops.fetch_ref`, with an origin), refuses with exit 2 a run file origin's tip holds or the local branch lacks, reverts a local-only run's commit with plan 2's `branchops.revert_run` whoever ran it, and for a run file origin once held but no longer holds commits only that file's removal. It moves the local ref with a conditional `update-ref` and doesn't push: the next `push` sends it (P2-A23). Its `fetch_ref` carries task 7's fail-closed check, so `drop-run` refuses after a purge too (P3-A10) | Low | spec D30, `drop-run` trust row, AC59 "A stop has a way out" | Task 8 |
| P3-A5 | `resolve` fetches, redoes the merge in a fresh worktree and, for each named proposal, takes the chosen side's file and appends every entry the losing side has after the shared history, each `superseded: true` with its own `to` kept, so each entry still names a move that lost. States stay one of the five. (Reworded at checkpoint C1 to what `branchops._superseded` does; the C1 reviewer approved it.) | Medium | spec A26, D24 ("appends the other side's move to `history` as `superseded`"); `branchops._superseded`; `test_proposals_resolve.py::test_every_losing_move_after_the_shared_history_is_kept` | Task 2's history entry shape |
| P3-A8 | `decide` refuses a reason that is blank or only white space after the CRLF fix and the 2,000-character cut (exit 2, "the reason is blank: every move but accepted needs a reason (A18); nothing was written"), since A18 says every move but `accepted` takes "a reason" | Low | spec A18; checkpoint C1 (an empty file was accepted) | Task 5; a revert lets an empty reason into `history` for good (D16) |
| P3-A9 | D31 (a)–(c) in `resolve`, per conflicting proposal, read from the merge's index stages (1 base, 2 local, 3 origin): a side is **deleted** when its stage is missing, **unreadable** when `store.parse_proposal` (with the main checkout's tracker) skips it, else readable. The chosen side decides: unreadable → refuse, exit 2, after `git merge --abort` (this wins over a deletion on the other side, D31 (b)); both unreadable with `--take origin` → `git checkout --theirs` keeps origin's file byte for byte; deleted → `git rm`; readable and the other side deleted or unreadable → `git checkout --ours|--theirs` keeps the chosen file byte for byte, with no `history` append; both readable → D24 as before, and a file past 20 KB is refused by `commit_checked`, exit 1 (D31 (c)). The moves **not kept** are the entries the side not taken has after the base's `history` (`_superseded(base, other)`; the whole list when the base lacks the file), each printed as `not kept: <id> <date> <from> -> <to> (<side>'s move)`; a deletion as `not kept: <id> deleted on <side>`; an unreadable side as `not kept: <id> <side>'s side is unreadable`; both unreadable as `not kept: both sides of <id> are unreadable and not kept; origin's file stays as it is`. No reason, body or other field is printed | Medium | spec D31, AC60, A26 (as amended); the built `merge_with_choices` and `_superseded` | Task 6; the report format is read by a person only |
| P3-A10 | D31 (d) lives in `branchops.fetch_ref` (fetching with `--refmap=` so the configured refspec never moves `refs/remotes/origin/<branch>`), which every caller (`fetch`, `push`, `resolve`, `drop-run`) already uses before it writes: it fetches origin's tip into a temporary ref `refs/retro-proposals/fetch-<pid>-<16 hex>` (the command's own process id, then random hex), deleted in a `finally`, and when `refs/remotes/origin/retrospective-proposals` exists and isn't an ancestor of the new tip it raises `BranchError(1, PURGE_REFUSAL)` and leaves the remote-tracking ref alone; otherwise it moves the remote-tracking ref with a conditional `update-ref`. **Leftover temporary refs:** `remove_leftover_worktrees` deletes a `refs/retro-proposals/fetch-<pid>-<hex>` ref only when its pid is not a running process (`os.kill(pid, 0)` raises `ProcessLookupError`), so a second command running in the same clone never loses its ref mid-check; a name that doesn't match the pattern is left alone. A pid reused by an unrelated process keeps a dead command's ref until that process ends: harmless, since nothing reads those refs. **`push` checks first:** it calls `fetch_ref` before its first `push_once` when the remote-tracking ref exists and `remote_state(root)` is `"present"`, because a purge that rewound `origin` to an ancestor of the local tip would otherwise accept the push and republish what the purge removed ("A push refuses first", step 8). **A deleted origin branch** is not a rewrite (owner, 2026-12-14, "Recreate it", spec D31 at `442dc7f`): when `remote_state` is `"absent"`, `push` skips the fetch and the check and its `push_once` recreates the branch from the local one; `fetch` already skips `fetch_ref` then and keeps its "origin has no proposals branch yet; push sends the local one" line. **Accepted residual** (owner, 2026-12-14, "If it's ahead it's ahead", spec D31 at `442dc7f`: "any other command that moves `refs/remotes/origin/<branch>` to the rewritten tip (a plain `git fetch`, `git pull`, or an editor's background fetch) disarms (d) the same way, and the next run merges the old history back"): the check stays on the remote-tracking ref and the plan adds no ref of its own to remember the last tip seen. `drop-run` refusing after a purge goes beyond the spec's three commands; it is the same check on the same ref | Medium | spec D31 (d) (as recorded at `442dc7f`), step 1, step 8, AC60 "A purge fails closed", "No earlier fetch" | Task 7. `push` makes two more network calls per run (`ls-remote`, then the fetch) |
| P3-A12 | The pid-liveness cleanup of `refs/retro-proposals/fetch-*` runs only on POSIX (`os.name == "posix"`); elsewhere those refs are left alone, which is harmless since nothing reads them. On Windows `os.kill(pid, 0)` would terminate the process holding that pid | Low | no Windows handling in `skills/*/scripts`, no Windows CI | Task 7 |
| P3-A13 | A run file's `covered` entries take exactly the keys `change`, `target`, `blob`, as D32 requires of a part's, through one `store._covered_ok`; today's run-file check accepts an extra key. No writer adds one (`recordplan`'s window check and plan 4's `select` emit the three keys) | Low | spec D32 ("exactly the run file's entry shape and checks … no other key"); `store._bad_run`, `recordplan.py:116-121` | Task 9 |
| P3-A14 | D32 is built in plan 3 (tasks 9 and 10), after `drop-run` and before plan 4. The loader is `store.read_branch`, which every reader already uses (`covered_changes`, `overlap`, `_stale_state`, `d30_stops`, plan 4's `select`), so "one loader" (D32) needs no new entry point. A `supersedes` entry naming a run that is missing or skipped is looked up in the runs as parsed and assembled before `check_supersedes`, so no run's status depends on another's `supersedes` (D32: "decided without reading its own `supersedes`") | Low | spec D32; the built readers listed in `## Spec ingestion` | Tasks 9, 10; plan 4 task 5's `supersedes` fixtures (plan 4 rows) |
| P3-A15 | `record` fills parts in order, each taking entries while `render_part` stays at most 20,000 bytes (`store.MAX_BYTES`, K12's cap as the reader applies it); the run file keeps `covered` only at or under `store.RUN_KEEP = 16_000` bytes. about 85 covered entries fit under 16 KB, so a first run of about 29 changes stays whole; a window of 250 makes about 3 parts | Low | spec D32, A29 (16 KB, 4 KB reserve); `4044f7f`'s measure (about 100 entries per run file) | Task 10 |
| P3-A16 | `push` checks the record commit of every local-only run file (well-formed or skipped) with `run_commit` before it pushes, only when the remote-tracking ref resolves (as today's D30 checks are), not only the stale runs that overlap: a run skipped for an uncounted part covers nothing and never overlaps, yet D32 says such a commit "stops the push and is reported" (AC61 "A mismatched record commit") | Low | spec D32, AC61 | Task 10; one `git log` per local-only run file per push |
| P3-A11 | `branchops.commit_proposals(root, proposals, message, *, before)` writes into `before`'s `proposals/` folder and doesn't create it: on a tip with no `proposals/` folder it raises `FileNotFoundError`. Every caller (`decide`, `file`, `sync`) writes a proposal it has just read from `before`, so the folder exists; the contract is stated in its docstring in task 5's REFACTOR rather than changed | Low | `branchops.commit_proposals` (built, plan 3 task 1); checkpoint C1 | Task 5's REFACTOR; a caller that adds a first proposal would need the folder created |

## Risk register

| Id | Risk | Lens | I × L | Class | Mitigation | Test |
|---|---|---|---|---|---|---|
| P3-R1 | A person's move is lost or rewritten by `resolve` | data-integrity | 3 × 2 | High | Both sides' moves stay in `history`; `resolve` aborts unless every conflict has a choice | `test_proposals_resolve.py::test_resolve_needs_a_choice_for_every_conflict` |
| P3-R2 | An issue is filed twice, to the wrong tracker, or with proposal text | external-contracts, privacy | 3 × 2 | High | `file` refuses a second filing; the body is the allowlist; `issues.md` checks the repository and takes the body from a file | `test_proposals_file.py::test_a_second_file_is_refused`, `test_issues_contract.py` |
| P3-R3 | A tracker reply steers the session or reaches a command | security | 3 × 1 | High | Only the id or `open`/`closed` is read, each checked against a pattern | `test_proposals_file.py::test_a_bad_issue_id_is_refused`, `test_proposals_sync.py::test_only_listed_accepted_ids_are_archived` |
| P3-R4 | `drop-run` removes what `origin` holds, reverts a run origin still has, or a crafted name reaches git | data-integrity, security | 3 × 2 | High | Pattern check before any git call; refuse a run file origin's tip holds; a once-pushed run file loses only its own file; the revert follows plan 2's path-safe rule | `test_proposals_drop_run.py::test_a_bad_name_exits_2_before_any_git_call`, `::test_a_run_file_on_origin_is_refused`, `::test_a_pushed_once_run_file_loses_only_itself` |
| P3-R5 | A proposal near 20 KB can't take a 2,000-character `decide` reason or a `resolve` `superseded` entry: the write is refused (K12, `commit_checked`) and the refusal is the only report, so the person's move or the losing side's record can't be kept on the branch | data-integrity | 2 × 2 | Medium | The refusal names the proposal and "over 20 KB" and writes nothing (D31 (c)); the person shortens the reason, or resolves by hand in git (A26's undo); accepted as D31 (c)'s residual | `test_proposals_resolve.py::test_a_resolved_file_a_read_would_skip_is_never_committed` (exit 1, "over 20 KB", nothing committed) |
| P3-R7 | D32 goes wrong: a split run is half-counted, an uncounted part covers changes, a revert or `drop-run` leaves a part behind, or `supersedes` counts a change twice or for the wrong run | data-integrity | 3 × 2 | High | All or nothing on read; a part's name, fields and entries checked before use; the record commit's parts must match `parts`; the revert and `drop-run` remove every part; the overlap is computed from whole covered sets, and a missing or skipped superseded run is ignored. **Accepted residual** (A29, D15): a branch edit that breaks a part reopens the run's changes | `test_proposals_parts_read.py` (all), `test_proposals_parts_write.py` (all) |
| P3-R6 | D31 goes wrong: a purged proposal comes back unseen, a person's move is lost silently, a clone republishes a purge, or a refusal moves the remote-tracking ref so the next command no longer refuses | data-integrity, privacy | 3 × 2 | High | Every move not kept is printed by id, date, from and to; an unreadable side can't be taken; `fetch_ref` checks ancestry on a temporary ref and leaves `refs/remotes/origin/<branch>` alone on a refusal; `push` fetches first. **Accepted residual** (owner, 2026-12-14, "If it's ahead it's ahead", spec D31 at `442dc7f`): a plain `git fetch`, `git pull` or an editor's background fetch moves the remote-tracking ref to the rewritten tip and disarms (d), and the next run merges the old history back; the check is not moved to a ref of its own (P3-A10) | `test_proposals_resolve_d31.py` (all), `test_proposals_purge.py::test_a_purge_fails_closed_in_fetch_resolve_and_push`, `::test_fetch_keeps_refusing_and_the_old_tip_stays` |

## Caller and test sweep

Searched `skills/`, `tests/`, `evals/` with `rg -n "decide|resolve|sync|issues\.md" skills/running-retro-of-retros tests/scripts`: only plan 2's `proposals.py` (its `argparse` subparsers) moves.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `proposals.py` gains subcommands | `proposals.py` `parser_for()` | caller | 1–4, 8 | one `commands.add_parser(...)` per task |
| `_reason` refuses a blank reason (task 5) | `tests/scripts/test_proposals_decide.py:34` `reason()` helper (default "Not worth it now.") and every caller of it; `:94`, `:108` pass `/dev/null` with a bad id | fixture | 5 | none: the default reason isn't blank, and the `/dev/null` calls are refused for their id before the reason is read |
| `merge_with_choices` takes a deleted or unreadable side (task 6, D31) | `tests/scripts/test_proposals_resolve.py:137-155` `test_a_side_that_deleted_the_proposal_stops_resolve` (asserts exit 1 and "deleted" for `--take local` after origin deleted the proposal) | assert | 6 | replace the test with `test_take_local_keeps_the_file_and_reports_origins_deletion`, given in full in task 6's step 1 (exit 0; the local file is kept byte for byte; `not kept: <id> deleted on origin` printed; the push lands) |
| same | `branchops._side` (raises `BranchError(1)` for a deleted or unreadable side) | caller | 6 | replaced by `_side_state(wt, path, stage, tracker_name) -> store.Proposal \| str` returning the proposal, `"deleted"` or `"unreadable"` |
| same | unreadable-side refusals | assert | 6 | none: no test asserts today's exit 1 for an unreadable side (`test_a_skipped_file_from_origin_does_not_block_resolve` is about a different file and still holds) |
| `branchops.fetch_ref(root)` checks ancestry on a temporary ref (task 7, D31 (d)) | `branchops.py:259` (`fetch`), `branchops.py:1106` (`push`, after a rejection), `proposals.py:443` (`cmd_resolve`), task 8's `drop_run` | caller | 7 | none: the signature and return value don't change; each caller already calls it before it writes, and a refusal is the `BranchError(1)` they already pass on |
| same: `push` fetches before its first `push_once` | `branchops.py:1102-1103` (`if ref(root, ORIGIN_REF) is not None: local = _checks_before_push(...)`) | caller | 7 | `if ref(root, ORIGIN_REF) is not None:` then, only when `remote_state(root) == "present"`, `fetch_ref(root)` and the marker check on `ORIGIN_REF`; then `local = _checks_before_push(...)` (with `"absent"` the fetch is skipped and `push_once` recreates the branch, P3-A10) |
| same | `tests/scripts/test_proposals_stale.py:235` `branchops.fetch_ref(b)` | caller | 7 | none: no purge in that test |
| same | `test_proposals_push.py`, `test_proposals_stale.py` tests that make a push after `origin` moved | assert | 7 | none: they now see `origin`'s tip before the first `push_once` instead of after a rejection; the merge, K5 and D30 outcomes they assert are the same (task 7's step 4 runs them) |
| `remove_leftover_worktrees` also deletes leftover `refs/retro-proposals/fetch-<pid>-<hex>` refs whose pid is no longer running (task 7, P3-A10) | `fetch`, `push`, `resolve`, `drop-run` (each calls it first) | caller | 7 | none |
| `fetch`'s "absent" path (`remote_state` is `"absent"`: origin's branch deleted or never pushed) | `branchops.py:250-257` (`if state != "present": ... "origin has no proposals branch yet; push sends the local one"`) | caller | 7 | none: it already skips `fetch_ref`, so D31 (d) doesn't apply there (owner: "Recreate it"); pinned by `test_proposals_purge.py::test_a_deleted_origin_branch_is_recreated_by_push` |
| same: `push`'s new fetch before the first `push_once` | `branchops.py:1102-1103` | caller | 7 | the fetch runs only when `remote_state(root) == "present"`; with `"absent"` it is skipped and `push_once` recreates the branch |
| same: every `branchops.push` caller | `proposals.py:83` (`push`), `:316` (`record`), `:403` (`decide`), `:450` (`resolve`), `:514` (`file`), `:546` (`sync`) | caller | 7 | none: after a purge each now refuses at push time and keeps its local commit, which the purge steps then drop; a failed `ls-remote` in `push` now raises "fetch failed…; nothing was created" before any push |
| `store.parse_run`/`_bad_supersedes` take `{run}` entries (task 9, D32) | `tests/scripts/test_proposals_runfields.py:28` (`P`'s `supersedes`), `:46-55` (parametrized entries), `:62` (schedule run), `:86-96` (`"missing"` case) | fixture, assert | 9 | `{"run": S_NAME}` entries; drop the "not in own covered" and empty-`changes` cases; move `"missing"` to `test_proposals_parts_read.py` (it is now kept and reported) |
| same | `tests/scripts/test_proposals_stale.py:93` (`after["supersedes"] == [{"run": S_NAME, "changes": [D]}]`) | assert | 9 | `== [{"run": S_NAME}]` |
| same | `tests/scripts/test_proposals_stale.py:266` (`test_fetch_appends_a_person_runs_supersedes_locally`: `{"run": S_NAME, "changes": [D]}`) | assert | 9 | `[{"run": S_NAME}]` |
| same | `tests/scripts/test_proposals_revert.py:128` (`supersedes=[{"run": other, "changes": [D]}]`) | fixture | 9 | `supersedes=[{"run": other}]` |
| same | plan 4 task 5's fixtures (`docs/plans/2026-12-12-132-4-window.md`, the two `supersedes=[{"run": …, "changes": …}]` lines) and its "missing" case | fixture | 9 (plan 4 edit) | `{run}` entries; the missing-run case expects the person run kept and reported |
| `store.read_branch` assembles parts (task 9) | `branchops.covered_changes`, `overlap`, `_stale_state`, `_overlaps`, `d30_stops`; plan 4's `select` | caller | 9 | none: each reads `read_branch(...).runs`, whose `covered` is now the whole set |
| same | `branchops.commit_problems` (`parse_run` for every staged `runs/` path) | caller | 9 | a `PART_FILE` path goes to `parse_part` |
| `_append_supersedes` appends `{run}` once, and refuses past 20 KB (task 9) | `branchops.resolve_stale` | caller | 9 | none: same signature; an unchanged head means no commit |
| `record` splits (task 10) | `tests/scripts/test_proposals_record.py:741` `test_a_run_file_over_20_kb_is_refused_before_any_commit` (grows `unsent`) | assert | 10 | none: a field other than `covered` still refuses; the hint text it doesn't assert changes |
| same | plan 4's cover cap (`COVER_MAX`, its second P4-A8, task 2's `windows(..., cover_max=COVER_MAX)` and its two tests) | plan text | 10 (plan 4 edit) | dropped: D32 removes the cap |
| `run_commit` counts parts; `LAYOUT` gains `PART_FILE` (task 10) | `revert_checks`, `revert_run`, `drop_run` | caller | 10 | none |
| `push` checks every local-only record commit's shape (task 10, P3-A16) | tests that push a hand-made local commit adding two run files, or a run file with paths outside the layout (none known: `test_proposals_stale.py` and `test_proposals_parts_*.py` add one run file per commit) | assert | 10 | none expected; step 4's full run finds any, and each is split into one commit per run file |
| `drop_run` removes a once-held run's parts (task 10) | `tests/scripts/test_proposals_drop_run.py::test_a_pushed_once_run_file_loses_only_itself` | assert | 10 | none: that run has no parts |

## Trust-boundary table

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| `decide --reason-file` | `history.reason`, pushed | a person's reason | the person (D16: stays for good) | 1 | `test_proposals_decide.py::test_a_reason_with_a_secret_is_refused` |
| `decide <id>` | a file path on the branch | the id argument | the person or a steered session | 1 | `::test_a_bad_id_is_refused_before_any_read` |
| `file <id> --issue <n>` | the proposal's `issue`, later commands | the tracker's new id | the tracker | 3 | `test_proposals_file.py::test_a_bad_issue_id_is_refused` |
| `issues.md` create and state commands | the tracker CLI and `curl` | the body file, the repository from `origin` | the proposal (allowlist only), repository config | 3, 4 | `test_issues_contract.py` |
| `sync --closed <ids>` | archive moves | proposal ids | the person's reading of tracker state | 4 | `test_proposals_sync.py::test_only_listed_accepted_ids_are_archived` |
| `resolve`'s not-kept report | stdout | the side not taken's `history` dates, `from` and `to`, from a proposal file anyone could push | anyone with push access (D15) | 6 | `test_proposals_resolve_d31.py::test_take_origin_accepts_origins_deletion_and_reports_the_local_move` (no reason or body printed), `::test_an_unreadable_origin_side` (an unreadable side is named, its bytes never printed) |
| `fetch_ref`'s ancestry check | whether `fetch`, `resolve`, `push`, `drop-run` go on | `origin`'s new tip | anyone with push access, including a force-push (D15, D16) | 7 | `test_proposals_purge.py::test_a_purge_fails_closed_in_fetch_resolve_and_push`, `::test_fetch_keeps_refusing_and_the_old_tip_stays` |
| `drop-run <run file>` | `git log`/`git rm` paths, the branch | the run file name a person passes | the person or a steered session | 8 | `test_proposals_drop_run.py::test_a_bad_name_exits_2_before_any_git_call`, `::test_a_run_file_on_origin_is_refused` |
| `store.read_branch` on part files | every covered set, D30's checks, the record commit's shape | a `runs/` name and a part's fields and entries | anyone with push access (D15) | 9, 10 | `test_proposals_parts_read.py::test_a_bad_part_name_is_reported_and_covers_nothing`, `::test_a_part_s_fields_and_entries_are_checked`, `test_proposals_parts_write.py::test_a_record_commit_with_an_uncounted_part_is_not_found` |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 1 items 1–3; Task 2 items 1–3 (strong); trust rows 1–2 |
| C2 | 4 | 3–4 | Task 3 items 1–3; Task 4 items 1–2; trust rows 3–5; full suite |
| C3 | 6 | 5–6 | Task 5 items 1–2; Task 6 items 1–7 (strong); trust row 6; focused tests (`test_proposals_decide.py`, `test_proposals_resolve.py`, `test_proposals_resolve_d31.py`) |
| C4 | 8 | 7–8 | Task 7 items 1–8 (strong); Task 8 items 1–5 (strong); trust rows 7–8; full suite (task 7 changes `fetch_ref` and `push`, which every plan calls) |
| C5 | 10 | 9–10 | Task 9 items 1–7 (strong); Task 10 items 1–8 (strong); trust row 9; full suite (task 9 changes `read_branch`, which every reader calls) |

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

### Task 5: `decide` refuses a blank reason (checkpoint C1)

**Tier:** fast — one check in `_reason` and its test, written out in full.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`_reason`), `skills/running-retro-of-retros/scripts/branchops.py` (`commit_proposals`'s docstring, REFACTOR only)
- Test: `tests/scripts/test_proposals_decide.py`

**Callers that move with this task:** the `_reason` sweep row (no literal edit).

**Reviewer looks at:**
- White space counts as blank — mutation: `if not text:` (no `strip()`) — killed by: `test_proposals_decide.py::test_a_blank_reason_is_refused[spaces]`.
- Nothing is written — mutation: check the reason after `commit_proposals` — killed by: `::test_a_blank_reason_is_refused[empty]` (the branch's tip is unchanged).

- Satisfies Spec AC: AC31 (every move but `accepted` takes a reason).
- Decisions applied: A18, P3-A8, P3-A11.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED test**, appended to `tests/scripts/test_proposals_decide.py`:

```python
@pytest.mark.parametrize("text", ["", "   ", " \n\t\r\n "], ids=["empty", "spaces", "mixed"])
def test_a_blank_reason_is_refused(repo: Path, tmp_path: Path, text: str) -> None:
    put(repo, "proposed")
    before = git(repo, "rev-parse", BRANCH)
    result = proposals(repo, "decide", PID, "rejected", "--reason-file", str(reason(tmp_path, text)), rc=2)
    assert "blank" in result.stderr
    assert git(repo, "rev-parse", BRANCH) == before
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_decide.py -k blank` — Expected: FAIL (exit 0: the blank reason is committed).

- [ ] **Step 3: GREEN.** In `proposals._reason`, right after the line that cuts the text at `store.REASON_LIMIT`:

```python
    if not text.strip():
        raise branchops.BranchError(2, "the reason is blank: every move but accepted needs a reason (A18); "
                                       "nothing was written")
```

- [ ] **Step 4: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_decide.py tests/scripts/test_proposals_sync.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR** (checkpoint C1, P3-A11). State `commit_proposals`'s contract in its docstring, with no behaviour change; add this sentence at its end: `"before" must hold a proposals/ folder (every caller writes a proposal it has just read from it); on a tip without one the write raises FileNotFoundError and nothing is committed.` Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/proposals.py skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_decide.py
git commit -m "fix(132): decide refuses a blank reason; commit_proposals states its contract (#132 A18 plan 3 C1)"
```

---

### Task 6: `resolve` takes a deleted or unreadable side (D31 (a)–(c))

**Tier:** strong — it decides what survives a conflict, and a mistake loses a person's move or brings back a purged file unseen.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/branchops.py` (`merge_with_choices`; `_side` becomes `_side_state`; new `_not_kept`, `_resolve_one`)
- Test: `tests/scripts/test_proposals_resolve_d31.py` (new); `tests/scripts/test_proposals_resolve.py` (one test replaced, one assert added)

**Callers that move with this task:** the `merge_with_choices` and `_side` sweep rows; `test_proposals_resolve.py:137-155` (replaced) and `:240-262` (one assert added), both written out in step 1.

**Reviewer looks at:**
- Taking the deleting side deletes — mutation: keep the file — killed by: `test_proposals_resolve_d31.py::test_take_origin_accepts_origins_deletion_and_reports_the_local_move`.
- Taking the kept side keeps it byte for byte and reports the deletion — mutation: drop the `not kept` line — killed by: `test_proposals_resolve.py::test_take_local_keeps_the_file_and_reports_origins_deletion`.
- An unreadable side can't be taken — mutation: take it — killed by: `test_proposals_resolve_d31.py::test_an_unreadable_origin_side` (exit 2, nothing written).
- Both unreadable — mutation: `--take local` keeps the local file — killed by: `::test_both_sides_unreadable`.
- (b) wins over (a) — mutation: taking the unreadable local side when origin deleted deletes the file — killed by: `::test_a_deletion_and_an_unreadable_side`.
- Only the moves after the base — mutation: report the side's whole `history` — killed by: `::test_take_origin_accepts_origins_deletion_and_reports_the_local_move` (exactly one `not kept:` line).
- No text — mutation: print each move's `reason` — killed by: `::test_take_origin_accepts_origins_deletion_and_reports_the_local_move` (`shows_no_text`).

**Pinned by:** D31 (c), over 20 KB, keeps today's behaviour: `test_proposals_resolve.py::test_a_resolved_file_a_read_would_skip_is_never_committed` asserts exit 1, `"over 20 KB" in result.stderr`, `"nothing was committed"` and both refs unchanged; step 1 adds `assert A in result.stderr` so it also names P (AC60).

- Satisfies Spec AC: AC60 "A deleted side", "A local deletion", "An unreadable side", "Both unreadable", "Over 20 KB", "Deleted and unreadable", "No text" (for `resolve`); AC44 and AC49 still hold.
- Decisions applied: D31 (a)–(c), D24, A26 (as amended), K12, P3-A5, P3-A9.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests.** In `tests/scripts/test_proposals_resolve.py`, replace `test_a_side_that_deleted_the_proposal_stops_resolve` (lines 137–155) with:

```python
def test_take_local_keeps_the_file_and_reports_origins_deletion(tmp_path: Path) -> None:
    # D31 (a): the local file is kept byte for byte, and origin's deletion is reported as not kept.
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{A}.md": proposal_text(meta(id=A))}, "one")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(a, {f"proposals/{A}.md": None}, "origin purges")
    git(a, "push", "-q", "origin", BRANCH)
    m = meta(id=A, state="deferred")
    m["history"].append(_move(A, "deferred", "2026-12-12T11:30:00Z", "l"))
    local_text = proposal_text(m)
    commit_files(b, {f"proposals/{A}.md": local_text}, "local defers")
    proposals(b, "push", rc=1)
    out = proposals(b, "resolve", A, "--take", "local").stdout
    assert f"not kept: {A} deleted on origin" in out
    assert branch_files(origin)[f"proposals/{A}.md"] == local_text.strip()
    assert git(b, "rev-parse", BRANCH) == git(origin, "rev-parse", BRANCH)
```

and in `test_a_resolved_file_a_read_would_skip_is_never_committed`, after `assert "over 20 KB" in result.stderr and "nothing was committed" in result.stderr`, add:

```python
    assert A in result.stderr                       # AC60: the refusal names the proposal
```

Then create `tests/scripts/test_proposals_resolve_d31.py`:

```python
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
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_resolve_d31.py tests/scripts/test_proposals_resolve.py` — Expected: FAIL (today a deleted or unreadable side stops `resolve` with exit 1, and no `not kept:` line is printed); `test_a_resolved_file_a_read_would_skip_is_never_committed` passes already (its new assert is a guard).

- [ ] **Step 3: GREEN** — `branchops.py` (P3-A9):

```python
def _side_state(wt: Path, path: str, stage: int, tracker_name: str | None) -> store.Proposal | str
    # "deleted" when `git cat-file blob :<stage>:<path>` fails, "unreadable" when store.parse_proposal skips it
def _not_kept(pid: str, side: str, entries: list[dict]) -> list[str]
    # one line per entry: f"not kept: {pid} {date} {from or 'none'} -> {to} ({side}'s move)"; nothing else of it
def _resolve_one(root, wt: Path, pid: str, path: str, side: str, tracker_name: str | None) -> list[str]
    # D31 (a)-(c) and D24 for one conflicting proposal; stages the result; returns its report lines
```

`_resolve_one`: `chosen`, `other` and `base` are `_side_state` at stages 2/3 (by `SIDES[side]` and the other side) and 1. If `chosen == "unreadable"`: raise `_abort(wt, [f"{pid}: {side}'s side is unreadable and can't be taken (D31 (b)); take the other side; nothing was resolved and the local branch is unchanged"])` with code 2, except when `other == "unreadable"` too and `side == "origin"`: then `git checkout --theirs -- <path>`, `git add`, and report `not kept: both sides of {pid} are unreadable and not kept; origin's file stays as it is`. If `chosen == "deleted"`: `git rm --quiet -- <path>`; report the other side as `_not_kept(pid, other, _superseded(base_history, other.meta["history"]))` when it is readable (`base_history` is `base.meta["history"]` when the base parses, else `[]`), or `not kept: {pid} {other}'s side is unreadable` when it isn't. If `chosen` is readable and `other` is `"deleted"`: `git checkout --ours|--theirs -- <path>` (the chosen side, byte for byte), `git add`, report `not kept: {pid} deleted on {other}`. If `other` is `"unreadable"`: the same checkout, report `not kept: {pid} {other}'s side is unreadable`. Both readable: today's D24 code (the chosen file with `_superseded(chosen, other)` appended), unchanged; past 20 KB `commit_checked` refuses, exit 1 (D31 (c)). `merge_with_choices` calls `_resolve_one` for each conflict in id order, then `_settle`; its docstring's stops lose "a side deleted or unreadable (BranchError(1))" and gain "an unreadable chosen side (BranchError(2))". `_abort` gains a `code` argument (default 1). `cmd_resolve` prints the lines as now. No line ever holds a reason, a body or a file's bytes.

- [ ] **Step 4: run the task's tests and every resolve and push test.** `uv run pytest -q tests/scripts/test_proposals_resolve_d31.py tests/scripts/test_proposals_resolve.py tests/scripts/test_proposals_push.py tests/scripts/test_proposals_fetch.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `_resolve_one`'s "check out the chosen side, add" appears in three branches; keep one `_keep_side(wt, path, side)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_resolve.py tests/scripts/test_proposals_resolve_d31.py
git commit -m "feat(132): resolve takes a deleted or unreadable side and reports every move it can't keep (#132 D31)"
```

---

### Task 7: `fetch`, `resolve` and `push` fail closed after a purge (D31 (d))

**Tier:** strong — a missed check republishes what a purge removed, and the check moves a remote-tracking ref.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/branchops.py` (`fetch_ref`, `PURGE_REFUSAL`, `TEMP_PREFIX`, `remove_leftover_worktrees`, `push`)
- Test: `tests/scripts/test_proposals_purge.py` (new)

**Callers that move with this task:** the `fetch_ref` rows (`branchops.py:259`, `:1106`, `proposals.py:443`, task 8's `drop_run`, `test_proposals_stale.py:235`: no literal edit), the `push` row (`branchops.py:1102-1103`, literal edit in the sweep table) and the `remove_leftover_worktrees` row.

**Reviewer looks at:**
- The ancestry check — mutation: skip it — killed by: `test_proposals_purge.py::test_a_purge_fails_closed_in_fetch_resolve_and_push[fetch]`.
- The old tip stays — mutation: fetch straight into `refs/remotes/origin/<branch>` — killed by: `::test_fetch_keeps_refusing_and_the_old_tip_stays`.
- `push` checks first — mutation: check only after a rejected push — killed by: `::test_a_purge_that_rewinds_origin_is_refused_before_the_push`.
- No earlier fetch — mutation: refuse when there is no remote-tracking ref — killed by: `::test_with_no_earlier_fetch_the_check_does_not_apply`.
- A deleted origin branch is recreated — mutation: `push` calls `fetch_ref` whenever the tracking ref exists, whatever `remote_state` says — killed by: `::test_a_deleted_origin_branch_is_recreated_by_push` (the fetch of an absent branch fails, exit 1).
- Only a finished command's temporary ref is removed — mutation: delete every `refs/retro-proposals/` ref — killed by: `::test_only_a_finished_commands_fetch_ref_is_removed`.
- No opportunistic update — mutation: drop `--refmap=` — killed by: `::test_fetch_keeps_refusing_and_the_old_tip_stays` and `::test_a_purge_fails_closed_in_fetch_resolve_and_push` (the tracking ref stays at the old tip).
- The steps, in order, and what they drop — mutation: name only the first step — killed by: `::test_a_purge_fails_closed_in_fetch_resolve_and_push[fetch]` (both steps, in order, and the run-record note).

- Satisfies Spec AC: AC60 "A purge fails closed", "The purge steps work", "No earlier fetch", "No text" (the refusal names no proposal text).
- Decisions applied: D31 (d), D15, D16, K5 (as amended), Q9 (as amended), P3-A10, P3-A12.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_purge.py`:

```python
"""#132 D31 (d): after a purge rewrites origin, fetch, resolve and push fail closed (AC60)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin

import branchops  # noqa: E402

P, Q, C = "20261212-aaaaaa", "20261212-bbbbbb", "20261212-cccccc"
STEPS = ("git fetch origin +retrospective-proposals:refs/remotes/origin/retrospective-proposals",
         "git branch -f retrospective-proposals origin/retrospective-proposals")


def force(origin: Path, a: Path, refspec: str) -> None:
    """The person's purge push (D16), the one force-push; the fixture origin refuses it unless allowed."""
    git(origin, "config", "receive.denyNonFastForwards", "false")
    git(a, "push", "-q", "--force", "origin", refspec)
    git(origin, "config", "receive.denyNonFastForwards", "true")


def two_clones(tmp_path: Path) -> tuple[Path, Path, Path, str]:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{P}.md": proposal_text(meta(id=P))}, "P")
    leak = commit_files(a, {f"proposals/{Q}.md": proposal_text(meta(id=Q))}, "Q, which a purge removes")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b, leak


@pytest.fixture
def purged(tmp_path: Path) -> tuple[Path, Path, str]:
    """b fetched P and Q; then a rewrites the branch without Q's commit, adds one, and force-pushes."""
    origin, a, b, leak = two_clones(tmp_path)
    git(a, "update-ref", f"refs/heads/{BRANCH}", git(a, "rev-parse", f"{leak}~1"))
    commit_files(a, {f"proposals/{C}.md": proposal_text(meta(id=C))}, "after the purge")
    force(origin, a, BRANCH)
    return origin, b, leak


@pytest.mark.parametrize("command", [("fetch",), ("push",), ("resolve", P, "--take", "local")],
                         ids=["fetch", "push", "resolve"])
def test_a_purge_fails_closed_in_fetch_resolve_and_push(purged, command: tuple) -> None:
    origin, b, leak = purged
    commit_files(b, {f"proposals/{P}.md": proposal_text(meta(id=P, state="deferred"))}, "an unpushed move")
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, *command, rc=1)
    assert result.stderr.index(STEPS[0]) < result.stderr.index(STEPS[1])
    assert "redo any unpushed decide" in result.stderr and "unpushed run records" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin
    assert git(b, "rev-parse", branchops.ORIGIN_REF) == leak


def test_fetch_keeps_refusing_and_the_old_tip_stays(purged) -> None:
    origin, b, leak = purged
    proposals(b, "fetch", rc=1)
    proposals(b, "fetch", rc=1)
    assert git(b, "rev-parse", branchops.ORIGIN_REF) == leak
    assert git(b, "for-each-ref", "refs/retro-proposals/") == ""        # no temporary ref is left behind


def test_the_purge_steps_work(purged) -> None:
    origin, b, leak = purged
    proposals(b, "fetch", rc=1)
    git(b, "fetch", "-q", "origin", f"+{BRANCH}:refs/remotes/origin/{BRANCH}")
    git(b, "branch", "-f", BRANCH, f"origin/{BRANCH}")
    proposals(b, "fetch")
    assert not branchops._ancestor(b, leak, branchops.REF)
    files = branch_files(b)
    assert f"proposals/{Q}.md" not in files and f"proposals/{C}.md" in files


def test_with_no_earlier_fetch_the_check_does_not_apply(purged) -> None:
    origin, b, leak = purged
    git(b, "update-ref", "-d", branchops.ORIGIN_REF)
    git(b, "update-ref", "-d", f"refs/heads/{BRANCH}")
    out = proposals(b, "fetch").stdout
    assert "fetched origin's proposals branch" in out and f"proposals/{Q}.md" not in branch_files(b)


def test_a_purge_that_rewinds_origin_is_refused_before_the_push(tmp_path: Path) -> None:
    # The purge only drops Q's commit, so origin's new tip is an ancestor of b's: a plain push would be accepted
    # and would publish Q again. push must fetch and check first (step 8, P3-A10).
    origin, a, b, leak = two_clones(tmp_path)
    force(origin, a, f"{leak}~1:refs/heads/{BRANCH}")
    commit_files(b, {f"proposals/{P}.md": proposal_text(meta(id=P, state="deferred"))}, "a local move")
    result = proposals(b, "push", rc=1)
    assert STEPS[0] in result.stderr
    assert git(origin, "rev-parse", BRANCH) == git(a, "rev-parse", f"{leak}~1")


def test_a_deleted_origin_branch_is_recreated_by_push(tmp_path: Path) -> None:
    # A deleted branch is not a rewrite (owner, 2026-12-14: "Recreate it"): (d) doesn't apply.
    origin, a, b, leak = two_clones(tmp_path)
    assert git(b, "rev-parse", branchops.ORIGIN_REF) == leak            # an earlier fetch set the tracking ref
    git(origin, "config", "receive.denyDeletes", "false")
    git(a, "push", "-q", "origin", f":refs/heads/{BRANCH}")
    git(origin, "config", "receive.denyDeletes", "true")
    assert "push sends the local one" in proposals(b, "fetch").stdout
    proposals(b, "push")
    assert git(origin, "rev-parse", BRANCH) == git(b, "rev-parse", BRANCH)


def test_only_a_finished_commands_fetch_ref_is_removed(tmp_path: Path) -> None:
    import os
    import subprocess
    import sys
    origin, a, b, leak = two_clones(tmp_path)
    done = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    dead = f"refs/retro-proposals/fetch-{done.stdout.strip()}-{'d' * 16}"
    live = f"refs/retro-proposals/fetch-{os.getpid()}-{'e' * 16}"            # this test's own process is running
    other = "refs/retro-proposals/not-a-fetch-ref"
    for name in (dead, live, other):
        git(b, "update-ref", name, leak)
    proposals(b, "fetch")
    refs = git(b, "for-each-ref", "--format=%(refname)", "refs/retro-proposals/").splitlines()
    assert dead not in refs and live in refs and other in refs
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_purge.py` — Expected: FAIL (`fetch` merges the old history back; `push` sends Q again; no purge steps are printed). `test_with_no_earlier_fetch_the_check_does_not_apply` and `test_a_deleted_origin_branch_is_recreated_by_push` pass already: guards, not RED tests (the second keeps GREEN's new fetch from running against an absent branch).

- [ ] **Step 3: GREEN** — `branchops.py` (P3-A10):

```python
TEMP_PREFIX = "refs/retro-proposals/fetch-"
TEMP_REF = re.compile(r"refs/retro-proposals/fetch-([1-9][0-9]*)-[0-9a-f]{16}")   # <pid>-<16 hex> (P3-A10)
PURGE_REFUSAL = (
    "origin's retrospective-proposals history was rewritten (a purge, D16): the tip this clone last fetched is not "
    "an ancestor of origin's new tip. Nothing was written or pushed, and refs/remotes/origin/retrospective-proposals "
    "keeps its old value, so fetch, resolve and push refuse until you run, in order:\n"
    "  1. git fetch origin +retrospective-proposals:refs/remotes/origin/retrospective-proposals\n"
    "  2. git branch -f retrospective-proposals origin/retrospective-proposals\n"
    "  3. redo any unpushed decide.\n"
    "Step 2 drops every unpushed commit on the local proposals branch: unpushed decide moves (redo them) and "
    "unpushed run records too, whose changes the next run covers again (D31 (d))")
def fetch_ref(root) -> str      # unchanged signature and return value
```

`fetch_ref`: `temp = f"{TEMP_PREFIX}{os.getpid()}-{secrets.token_hex(8)}"`; `old = ref(root, ORIGIN_REF)` read **before** the fetch; `git fetch --quiet --no-tags --refmap= origin +<REF>:<temp>` (network; `--refmap=` (empty) stops git's opportunistic update of `refs/remotes/origin/<branch>` from the configured refspec, which would otherwise move it to the rewritten tip and disarm the check); a failure is `BranchError(1, "fetch failed...")` as now; `new = ref(root, temp)`; in a `try`/`finally` that runs `git update-ref -d <temp>`: if `old` is not `None` and not `_ancestor(root, old, new)`, raise `BranchError(1, PURGE_REFUSAL)` (the remote-tracking ref isn't touched); else `git update-ref -m "proposals: fetch" <ORIGIN_REF> <new> <old or "">` (conditional; a failure is `BranchError(1, "origin's tracking ref moved during the fetch; run the command again")`); return `new`. `remove_leftover_worktrees` also lists `git for-each-ref --format=%(refname) refs/retro-proposals/` and runs `git update-ref -d` on each name that fully matches `TEMP_REF` and whose pid is not running, checked only when `os.name == "posix"` (`os.kill(pid, 0)` raises `ProcessLookupError`; `PermissionError` means it runs); on any other system every `fetch-*` ref is left alone, since on Windows `os.kill` would terminate the process (P3-A12), so another command's ref in the same clone is never deleted mid-check; any other name is left alone (P3-A10). `push`: when `ref(root, ORIGIN_REF)` is not `None` and `remote_state(root)` is `"present"`, call `fetch_ref(root)` and check origin's marker before `_checks_before_push`, so a rewritten `origin` is refused before the first `push_once` (the literal edit in the sweep table). With `"absent"` (origin's branch deleted), skip the fetch and the check: it isn't a rewrite, and `push_once` recreates the branch from the local one (owner, "Recreate it", spec D31 at `442dc7f`). `fetch`'s `"absent"` path doesn't change: it never calls `fetch_ref` and still prints "origin has no proposals branch yet; push sends the local one". A plain `git fetch` or `git pull` that moved the tracking ref disarms the check: the accepted residual in P3-A10 and P3-R6.

- [ ] **Step 4: run the task's tests and every test that fetches or pushes.** `uv run pytest -q tests/scripts/test_proposals_purge.py tests/scripts/test_proposals_fetch.py tests/scripts/test_proposals_push.py tests/scripts/test_proposals_stale.py tests/scripts/test_proposals_resolve.py tests/scripts/test_proposals_resolve_d31.py` then `uv run pytest -q` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `push` now fetches at two points; keep one `_fetch_checked(root) -> str` that calls `fetch_ref` and the marker check. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_purge.py
git commit -m "feat(132): fetch, resolve and push fail closed after a purge, naming its steps (#132 D31)"
```

---

### Task 8: `drop-run <run file>`, the way out of a D30 stop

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


@pytest.mark.parametrize("bad", ["../x", "runs/x.md", "runs/../proposals/20261212-abcdef.md", "",
                                 "runs/20261212T100000Z-abcdef-retro-of-retros.part-1.md"])   # D32: a part name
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

### Task 9: reading a split run record, and `supersedes` as `{run}` (D32)

**Tier:** strong — every reader of the covered set changes, and the D30 format changes under built code.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/store.py` (`PART_FILE`, `parse_part`, `_covered_ok`, `_bad_run`, `_bad_supersedes`, `read_branch`, `check_supersedes`, `effective_covered`, `shared`), `skills/running-retro-of-retros/scripts/branchops.py` (`commit_problems`, `_append_supersedes`)
- Test: `tests/scripts/test_proposals_parts_read.py`

**Callers that move with this task:** the D32 rows of `## Caller and test sweep` marked task 9.

**Reviewer looks at:**
- All or nothing — mutation: keep a run's readable parts when one is missing — killed by: `test_proposals_parts_read.py::test_a_run_with_a_bad_part_is_skipped_whole`.
- Part names first — mutation: parse a part's bytes before matching its name — killed by: `::test_a_bad_part_name_is_reported_and_covers_nothing`.
- Part fields — mutation: accept an extra key, or a `part` that differs from the name — killed by: `::test_a_part_s_fields_and_entries_are_checked`.
- `{run}` overlap — mutation: take the whole superseded run, not the overlap — killed by: `::test_supersedes_names_a_run_and_the_overlap_counts_once`.
- Missing or skipped superseded run — mutation: skip the person run (D30's old rule) — killed by: `::test_a_missing_or_skipped_superseded_run_is_ignored`.
- Overlap through a part — mutation: compare run files' `covered` only — killed by: `::test_a_stale_schedule_run_overlapping_through_a_part_is_reverted`.
- Append limits — mutation: append a run already listed, or commit an append over 20 KB — killed by: `::test_an_append_adds_a_run_once`, `::test_an_append_over_20_kb_stops_the_push`.

- Satisfies Spec AC: AC61 "All or nothing", "Part names are checked first", "A part naming another run", "No `parts` field", "A change listed twice", "`supersedes` names a run", "A missing or skipped superseded run", "Appends don't repeat", "A schedule run can't supersede", "A part's entry shape", "A part's fields", "Overlap through a part", "An append over 20 KB"; AC59 "A person's run supersedes" and "Fields" as D32 amends them.
- Decisions applied: D32, D30 (as amended by D32), D15, K3, K12, A29, P3-A13, P3-A14.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_parts_read.py`:

```python
"""#132 D32: a run record split into part files, read all or nothing; `supersedes` names a run (AC61)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, proposals,
                           with_origin)

import store  # noqa: E402

A, B, C, D = "a" * 40, "b" * 40, "c" * 40, "d" * 40


def entry(change: str) -> dict:
    return {"change": change, "target": change, "blob": "f" * 40}


def run(nonce: str, covered: list[str], parts: list[list[str]] = (), **fields: object) -> dict[str, str]:
    """A run file and its part files, as `record` would write them: with parts, the run file's covered is empty."""
    name = store.run_file_name(NOW, nonce)
    data = {"version": 1, "nonce": nonce, "date": NOW, "covered": [entry(c) for c in covered], **fields}
    if parts:
        data["parts"] = len(parts)
    out = {name: store.render_run(data)}
    for n, changes in enumerate(parts, 1):
        out[part_name(name, n)] = store.render_part({"version": 1, "run": name, "part": n,
                                                     "covered": [entry(c) for c in changes]})
    return out


def part_name(name: str, n: int) -> str:
    return name.removesuffix(".md") + f".part-{n}.md"


S = run("1" * 16, [], [[A], [B]], ran_by="schedule")          # a schedule run, all in parts
S_NAME = next(iter(S))
P = run("2" * 16, [A, C], ran_by="person", supersedes=[{"run": S_NAME}])
P_NAME = next(iter(P))
Q = run("3" * 16, [A], ran_by="person")
Q_NAME = next(iter(Q))


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    return r


def covered(repo: Path) -> dict[str, list[str]]:
    runs = store.read_branch(repo, BRANCH).runs
    return {n: sorted(e["change"] for e in es) for n, es in store.effective_covered(runs).items()}


def test_a_run_is_its_file_and_its_parts(repo: Path) -> None:
    commit_files(repo, S, "a split run")
    branch = store.read_branch(repo, BRANCH)
    assert branch.problems == [] and covered(repo) == {S_NAME: [A, B]}


def test_no_parts_field_reads_as_zero(repo: Path) -> None:
    commit_files(repo, Q, "a whole run")
    parsed, problem = store.parse_run(Q_NAME, Q[Q_NAME].encode())
    assert problem is None and parsed.get("parts", 0) == 0 and covered(repo) == {Q_NAME: [A]}


@pytest.mark.parametrize("case", ["missing", "malformed", "over-20-kb", "other-run", "past-parts"])
def test_a_run_with_a_bad_part_is_skipped_whole(repo: Path, case: str) -> None:
    files = dict(S)
    second = part_name(S_NAME, 2)
    if case == "missing":
        files.pop(second)
    elif case == "malformed":
        files[second] = "---\nnot json\n---\n"
    elif case == "over-20-kb":
        files[second] = store.render_part({"version": 1, "run": S_NAME, "part": 2,
                                           "covered": [entry(f"{i:040x}") for i in range(200)]})
    elif case == "other-run":
        files[second] = files[second].replace(S_NAME, Q_NAME)
        files.update(Q)
    else:
        files[part_name(S_NAME, 3)] = store.render_part({"version": 1, "run": S_NAME, "part": 3, "covered": [entry(C)]})
    commit_files(repo, files, case)
    branch = store.read_branch(repo, BRANCH)
    assert S_NAME not in branch.runs
    assert any(S_NAME.removesuffix(".md") in p for p in branch.problems)


def test_a_part_with_no_run_file_is_reported_and_covers_nothing(repo: Path) -> None:
    commit_files(repo, {part_name(S_NAME, 1): S[part_name(S_NAME, 1)]}, "an orphan part")
    branch = store.read_branch(repo, BRANCH)
    assert branch.runs == {} and any("part-1" in p for p in branch.problems)


@pytest.mark.parametrize("name", [S_NAME.removesuffix(".md") + f".{bad}.md"
                                  for bad in ("part-0", "part-01", "part-100", "part-x")]
                         + ["runs/x-retro-of-retros.part-1.md"])          # a stem matching no run pattern
def test_a_bad_part_name_is_reported_and_covers_nothing(repo: Path, name: str, monkeypatch) -> None:
    commit_files(repo, {**Q, name: S[part_name(S_NAME, 1)]}, "good part bytes under a bad name")
    blob = git(repo, "rev-parse", f"{BRANCH}:{name}")
    read: list[tuple] = []
    real = store._git_bytes
    monkeypatch.setattr(store, "_git_bytes", lambda root, *args: (read.append(args), real(root, *args))[1])
    branch = store.read_branch(repo, BRANCH)
    assert set(branch.runs) == {Q_NAME}
    assert any(store.safe(name) in p and "name" in p for p in branch.problems)
    assert ("cat-file", "blob", blob) not in read                       # the name is checked before any read


@pytest.mark.parametrize("change", [
    {"part": 2},                                                    # differs from its name's n
    {"extra": 1},                                                   # a key other than the four
    {"covered": [{"change": A, "target": A}]},                      # no blob
    {"covered": [{**entry(A), "note": "x"}]},                       # an extra entry key
    {"covered": [{"change": A, "target": "a" * 12, "blob": "f" * 40}]},   # a short target
])
def test_a_part_s_fields_and_entries_are_checked(repo: Path, change: dict) -> None:
    first = part_name(S_NAME, 1)
    data = {"version": 1, "run": S_NAME, "part": 1, "covered": [entry(A)], **change}
    commit_files(repo, {**S, first: store.render_part(data)}, "a bad part")
    assert S_NAME not in store.read_branch(repo, BRANCH).runs


@pytest.mark.parametrize("covered, parts", [([], [[A], [A]]), ([A], [[A]])])   # part and part; run file and part
def test_a_change_listed_twice_skips_the_run(repo: Path, covered: list, parts: list) -> None:
    files = run("4" * 16, covered, parts)
    commit_files(repo, files, "A twice")
    branch = store.read_branch(repo, BRANCH)
    assert branch.runs == {} and any(next(iter(files)).removesuffix(".md") in p for p in branch.problems)


def test_supersedes_names_a_run_and_the_overlap_counts_once(repo: Path) -> None:
    commit_files(repo, {**S, **P}, "a person run superseding a split schedule run")
    assert covered(repo) == {S_NAME: [B], P_NAME: [A, C]}


@pytest.mark.parametrize("entries", [
    [{"run": S_NAME, "changes": [A]}],          # D30's old form
    [{"run": S_NAME}, {"run": S_NAME}],         # one run twice
    [{"run": Q_NAME}],                          # a person run
    [{"run": "../x"}],
])
def test_bad_supersedes_entries_skip_the_run(repo: Path, entries: list) -> None:
    person = run("2" * 16, [A, C], ran_by="person", supersedes=entries)
    commit_files(repo, {**S, **Q, **person}, "bad supersedes")
    branch = store.read_branch(repo, BRANCH)
    assert P_NAME not in branch.runs and not any("../x" in p for p in branch.problems)


def test_supersedes_naming_a_run_that_shares_nothing_skips_the_run(repo: Path) -> None:
    other = run("5" * 16, [D], ran_by="schedule")
    person = run("2" * 16, [A, C], ran_by="person", supersedes=[{"run": next(iter(other))}])
    commit_files(repo, {**other, **person}, "nothing shared")
    assert P_NAME not in store.read_branch(repo, BRANCH).runs


@pytest.mark.parametrize("case", ["missing", "skipped"])
def test_a_missing_or_skipped_superseded_run_is_ignored(repo: Path, case: str) -> None:
    files = dict(P) if case == "missing" else {**S, **P, part_name(S_NAME, 2): None}
    commit_files(repo, {k: v for k, v in files.items() if v is not None}, case)
    branch = store.read_branch(repo, BRANCH)
    assert covered(repo) == {P_NAME: [A, C]}
    assert any(P_NAME in p and "supersedes" in p for p in branch.problems)


def test_a_schedule_run_cant_supersede(repo: Path) -> None:
    one = run("6" * 16, [A], ran_by="schedule")
    two = run("7" * 16, [A], ran_by="schedule", supersedes=[{"run": next(iter(one))}])
    one = run("6" * 16, [A], ran_by="schedule", supersedes=[{"run": next(iter(two))}])
    commit_files(repo, {**one, **two}, "two schedule runs naming each other")
    branch = store.read_branch(repo, BRANCH)
    assert branch.runs == {} and len([p for p in branch.problems if "supersedes" in p]) == 2


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def test_a_stale_schedule_run_overlapping_through_a_part_is_reverted(pair) -> None:
    origin, a, b = pair
    mine = run("8" * 16, [B], ran_by="schedule")
    commit_files(b, mine, "a schedule record (its push failed)")
    commit_files(a, run("9" * 16, [], [[A], [C], [B]], ran_by="schedule"), "origin's split run")
    git(a, "push", "-q", "origin", BRANCH)
    out = proposals(b, "push").stdout
    assert "reverted" in out and next(iter(mine)) not in branch_files(origin)


def test_an_append_adds_a_run_once(pair) -> None:
    origin, a, b = pair
    commit_files(b, P | {P_NAME: run("2" * 16, [A, C], ran_by="person")[P_NAME]}, "a person record")
    commit_files(a, S, "origin's schedule run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    assert front(branch_files(origin)[P_NAME])["supersedes"] == [{"run": S_NAME}]
    import branchops
    head = git(b, "rev-parse", BRANCH)                           # b's tree now holds S and P with [{run: S}]
    assert branchops._append_supersedes(b, head, P_NAME, {S_NAME: [A]}) == head    # nothing new: no commit


def test_an_append_over_20_kb_stops_the_push(pair) -> None:
    origin, a, b = pair
    full = [{"run": store.run_file_name(NOW, f"{i:016x}")} for i in range(1000, 1000 + 281)]
    person = run("2" * 16, [A, C], ran_by="person")
    data = front(person[P_NAME]) | {"supersedes": full}
    text = store.render_run(data)
    assert len(text.encode()) <= store.MAX_BYTES < len(text.encode()) + 80
    commit_files(b, {P_NAME: text}, "a person record near 20 KB")
    commit_files(a, S, "origin's schedule run")
    git(a, "push", "-q", "origin", BRANCH)
    before = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert P_NAME in result.stderr and "20 KB" in result.stderr and "drop-run" in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before
```

The `supersedes` list in the last test names runs that don't exist: each is reported and ignored on read (D32), so the run file itself is kept; the fixture's 281 entries are tuned so one more entry passes 20 KB (measured at review: 19,949 bytes, 20,018 with one more), and the test asserts that before it relies on it. If `render_run`'s layout makes 281 miss that window, the executor adjusts only the count, keeping the assert.

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_parts_read.py` — Expected: FAIL (`store.render_part` doesn't exist).

- [ ] **Step 3: GREEN.**

```python
# store.py
PART_FILE = re.compile(r"runs/([0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}-retro-of-retros)\.part-([1-9][0-9]?)\.md")
PARTS_MAX = 99
def _covered_ok(covered: object) -> bool          # a list of dicts with exactly {change, target, blob}, checked as today
def parse_part(name: str, data: bytes) -> tuple[dict | None, str | None]
def render_part(data: dict) -> str                # front matter, then "# Run part <n>" and "- covered: <count>"
def part_file_name(run_file: str, n: int) -> str
def shared(one: dict, two: dict) -> set[str]      # change ids in both runs' covered (already whole)
```

- `parse_part`: the name must match `PART_FILE` in full before the bytes are read (else `(None, "<name>: file name is not a run part name")`); the front matter must have exactly the keys `version`, `run`, `part`, `covered`; `run` must equal `runs/<group 1>.md`; `part` must equal `int(group 2)`; `covered` must pass `_covered_ok`. `version` is checked as `parse_run` checks it (a newer version is `NEWER_VERSION`).
- `_bad_run` uses `_covered_ok` (exact keys, so a run file's entries also refuse an extra key: P3-A13); `parts` is absent or an `int` (not `bool`) from 0 to `PARTS_MAX`; `_bad_supersedes` takes entries with exactly the key `run`, matching `RUN_FILE`, not its own name, no run listed twice, at most `SUPERSEDES_MAX`, and a non-empty list only on a `person` run.
- `read_branch`: a `runs/` name matching `PART_FILE` goes to `parse_part` (collected by run file name); one matching `RUN_FILE` to `parse_run`; any other is reported as "<safe name>: file name is not a run file or part name" and never read. After the loop, `_assemble(runs, parts)` turns each run's `covered` into the run file's entries plus parts 1…`parts`, in order. A run is skipped whole and reported ("<stem>: part <n> is missing, malformed or over 20 KB; the run is skipped whole (D32)" or "… lists a change twice …") when any of parts 1…N didn't parse, a part numbered past N exists (parsed or not), or a change id appears twice across them. A part whose run file is missing or skipped is reported once and covers nothing. A part file that failed `parse_part` or the size check is remembered by its run so the run is skipped; its bytes are never printed.
- `check_supersedes(runs)`: for a `person` run, each entry's `run` is looked up in the runs **as parsed and assembled, before this check** (so a named run's skip status never depends on its own `supersedes`, which a `schedule` run can't have): missing → reported ("<name>: supersedes names a run that is missing or skipped; ignored (D32)", never naming that run, as today's message doesn't) and ignored; `person` → the run is skipped and reported; a `schedule` run with `shared(...)` empty → skipped and reported.
- `effective_covered(runs)`: `taken = {(e["run"], c) for name, obj in runs.items() for e in supersedes(obj) if e["run"] in runs for c in shared(obj, runs[e["run"]])}`; the rest is as today.
- `branchops.commit_problems`: a staged `runs/` path matching `PART_FILE` is checked with `store.parse_part`, not `parse_run`.
- `branchops._append_supersedes(root, head, name, pairs)`: appends `{"run": other}` for each `other` in `pairs` not already in the run's `supersedes`; when nothing is new it returns `head` unchanged, with no commit. Before writing, if the rendered run file is over `store.MAX_BYTES`, `BranchError(1, f"{name}: a supersedes append would take it past 20 KB; remove a run with `proposals.py drop-run <run file>` (D30, D32); nothing was pushed")`. The message line in `resolve_stale` is unchanged.

- [ ] **Step 4: update the moved tests** (the task 9 rows of the sweep): `test_proposals_runfields.py`'s `P` takes `supersedes=[{"run": S_NAME}]` and its parametrized entries become exactly `"all"`, `[{"run": "../x"}]`, `[{"run": "runs/x.md"}]`, `[{"run": P_NAME}]` (its own name) and `[{"run": S_NAME, "extra": 1}]` (drop "B is not in P's own covered", `"changes": ["abc"]` and `"changes": []`, which no longer apply); `test_a_schedule_run_never_supersedes` (`:62`) writes `[{"run": Q_NAME}]`; the `"person"` case writes `[{"run": Q_NAME}]`; its `"missing"` case moves to `test_proposals_parts_read.py::test_a_missing_or_skipped_superseded_run_is_ignored` (delete it there; keep `"person"` and `"not-covered"`); `test_proposals_stale.py::test_a_person_run_supersedes_a_schedule_run` (`:93`) and `::test_fetch_appends_a_person_runs_supersedes_locally` (`:266`) assert `[{"run": S_NAME}]`; `test_proposals_revert.py:128` writes `supersedes=[{"run": other}]`. Then `uv run pytest -q tests/scripts/test_proposals_parts_read.py tests/scripts/test_proposals_runfields.py tests/scripts/test_proposals_stale.py tests/scripts/test_proposals_revert.py tests/scripts/test_proposals_record.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `parse_run` and `parse_part` share the name check, `_front` and the version check; keep one `_parse_front(name, data, pattern, kind)`. Rerun step 4, then `uv run pytest -q`.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/store.py skills/running-retro-of-retros/scripts/branchops.py tests/scripts/
git commit -m "feat(132): read a split run record all or nothing; supersedes names a run (#132 D32)"
```

### Task 10: writing a split run record, and D30's revert and `drop-run` with parts (D32)

**Tier:** strong — `record` decides what the branch keeps, and the revert removes paths.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`cmd_record`), `skills/running-retro-of-retros/scripts/store.py` (`RUN_KEEP`), `skills/running-retro-of-retros/scripts/branchops.py` (`LAYOUT`, `run_commit`, `later_changes`, `drop_run`, `commit_problems`)
- Test: `tests/scripts/test_proposals_parts_write.py`

**Callers that move with this task:** the D32 rows of `## Caller and test sweep` marked task 10.

**Reviewer looks at:**
- Every change covered — mutation: cut the covered list at what fits — killed by: `test_proposals_parts_write.py::test_250_changes_are_covered_in_one_commit`.
- The reserve — mutation: keep `covered` in the run file up to 20 KB — killed by: `::test_a_run_file_keeps_a_4_kb_reserve`.
- Over 99 parts — mutation: write the first 99 — killed by: `::test_more_than_99_parts_refuses_and_writes_nothing`.
- Reverted whole — mutation: revert the run file only — killed by: `::test_a_stale_split_run_is_reverted_with_its_parts`.
- The record commit's shape — mutation: accept a part its `parts` doesn't count, or skip the shape check in `push` — killed by: `::test_a_record_commit_with_an_uncounted_part_is_not_found`.
- The reserve takes an append (an AC check, AC61 "A whole run keeps room"; the reserve mutation itself is killed by `::test_a_run_file_keeps_a_4_kb_reserve`) — `::test_a_whole_person_run_near_16_kb_takes_an_append`.
- A deleted origin branch — mutation: run the shape check with no remote-tracking ref — killed by: `::test_a_deleted_origin_branch_is_recreated_with_a_merged_run`.
- `drop-run` with parts — mutation: remove the run file only — killed by: `::test_drop_run_removes_a_once_held_run_and_its_parts`.

- Satisfies Spec AC: AC61 "Every change is covered", "Reverted and dropped whole", "Other fields still capped", "A mismatched record commit", "Dropping a once-held run", "Over 99 parts", "A whole run keeps room"; AC59 "Pushed once counts as pushed" as D32 amends it.
- Decisions applied: D32, D30, K5, K12, A29, P3-A14, P3-A15, P3-A16.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_parts_write.py`. `record` is driven as `test_proposals_record.py::test_a_run_file_over_20_kb_is_refused_before_any_commit` drives it: its `ready` fixture (imported, not copied) gives a checkout and a judged run, and the test rewrites the run's `window.json` before `proposals.py record`.

```python
"""#132 D32: record writes a split run record in one commit; D30's revert and drop-run take it whole (AC61)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
import json

from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text,
                           proposals, with_origin)
from test_proposals_record import ready  # noqa: F401  (fixture: a checkout and a judged run)

import branchops  # noqa: E402
import store  # noqa: E402


def entries(count: int, start: int = 0) -> list[dict]:
    return [{"change": f"{i:040x}", "target": f"{i:040x}", "blob": "f" * 40} for i in range(start, start + count)]


def runs_of(repo: Path) -> dict[str, str]:
    return {n: t for n, t in branch_files(repo).items() if n.startswith("runs/")}


def recorded(ready, *, covered: list[dict], rc: int = 0, **fields: object):
    repo, run = ready
    w = json.loads((run.state / "window.json").read_text())
    w["covered"] = covered
    w.update(fields)
    (run.state / "window.json").write_text(json.dumps(w))
    return proposals(repo, "record", "--run", run.nonce, rc=rc)


def test_250_changes_are_covered_in_one_commit(ready) -> None:
    repo = ready[0]
    before = git(repo, "rev-parse", BRANCH)
    recorded(ready, covered=entries(250))
    files = runs_of(repo)
    run_name = next(n for n in files if store.RUN_FILE.fullmatch(n))
    run = front(files[run_name])
    assert run["covered"] == [] and run["parts"] == len(files) - 1 >= 3
    assert all(len(t.encode()) <= store.MAX_BYTES for t in files.values())
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
    got = store.read_branch(repo, BRANCH).runs[run_name]["covered"]
    assert sorted(e["change"] for e in got) == sorted(e["change"] for e in entries(250))


def test_a_run_file_keeps_a_4_kb_reserve(ready) -> None:
    repo = ready[0]
    count = 90
    bare = store.render_run({"version": 1, "nonce": "0" * 16, "date": NOW, "covered": entries(count)})
    assert store.RUN_KEEP < len(bare.encode()) <= store.MAX_BYTES - 2000   # whole, it would fit 20 KB but not 16 KB
    recorded(ready, covered=entries(count))
    files = runs_of(repo)
    run_name = next(n for n in files if store.RUN_FILE.fullmatch(n))
    run = front(files[run_name])
    assert run["parts"] >= 1 and run["covered"] == []


def test_more_than_99_parts_refuses_and_writes_nothing(ready) -> None:
    repo = ready[0]
    before = git(repo, "rev-parse", BRANCH)
    result = recorded(ready, covered=entries(99 * 120), rc=2)
    assert "99" in result.stderr and git(repo, "rev-parse", BRANCH) == before


def test_other_fields_still_capped(ready) -> None:
    repo = ready[0]
    before = git(repo, "rev-parse", BRANCH)
    result = recorded(ready, covered=entries(3), unsent=[f"0123456789ab:{n}" for n in range(1, 1501)], rc=2)
    assert "20 KB" in result.stderr and git(repo, "rev-parse", BRANCH) == before


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def split(nonce: str, parts: list[list[dict]], ran_by: str = "schedule") -> dict[str, str]:
    name = store.run_file_name(NOW, nonce)
    out = {name: store.render_run({"version": 1, "nonce": nonce, "date": NOW, "ran_by": ran_by, "covered": [],
                                   "parts": len(parts)})}
    for n, covered in enumerate(parts, 1):
        out[store.part_file_name(name, n)] = store.render_part({"version": 1, "run": name, "part": n,
                                                                "covered": covered})
    return out


def test_a_stale_split_run_is_reverted_with_its_parts(pair) -> None:
    origin, a, b = pair
    mine = split("1" * 16, [entries(1), entries(1, 1)])
    commit_files(b, mine, "a split schedule record (its push failed)")
    commit_files(a, split("2" * 16, [entries(1, 1)]), "origin's run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    assert not set(mine) & set(branch_files(origin))


@pytest.mark.parametrize("case", ["uncounted", "another-run"])
def test_a_record_commit_with_an_uncounted_part_is_not_found(pair, case: str) -> None:
    origin, a, b = pair
    mine = split("1" * 16, [entries(1)])
    name = next(iter(mine))
    owner, n = (name, 2) if case == "uncounted" else (store.run_file_name(NOW, "9" * 16), 1)
    mine[store.part_file_name(owner, n)] = store.render_part({"version": 1, "run": owner, "part": n,
                                                              "covered": entries(1, 5)})
    commit_files(b, mine, f"a record commit with {case} part")
    with pytest.raises(branchops.BranchError) as caught:
        branchops.run_commit(b, git(b, "rev-parse", BRANCH), name, None)
    assert "parts field doesn't count" in caught.value.message
    before = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)                          # the shape stops the push, overlap or not
    assert name in result.stderr and "can't be found" in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before


def test_drop_run_removes_a_once_held_run_and_its_parts(pair) -> None:
    origin, a, b = pair
    mine = split("1" * 16, [entries(1), entries(1, 1)], ran_by="person")
    commit_files(b, mine, "a person record")
    proposals(b, "push")
    proposals(a, "fetch")
    commit_files(a, {n: None for n in mine}, "someone deletes the run and its parts on origin")
    git(a, "push", "-q", "origin", BRANCH)
    tip = git(b, "rev-parse", BRANCH)                            # no fetch: b still holds them
    proposals(b, "drop-run", next(iter(mine)))
    assert git(b, "rev-parse", f"{BRANCH}^") == tip
    changed = git(b, "diff-tree", "--no-commit-id", "--name-only", "-r", BRANCH).splitlines()
    assert changed == sorted(mine)                               # the run file and both parts, nothing else


def test_a_deleted_origin_branch_is_recreated_with_a_merged_run(pair) -> None:
    # D31 "Recreate it" with D32's shape check: a run merged in from another clone must not stop the push.
    origin, a, b = pair
    theirs = split("5" * 16, [entries(1)])
    commit_files(a, theirs, "a's run")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b's own move")
    proposals(b, "fetch")                                        # a merge brings a's run in
    git(origin, "branch", "-D", BRANCH)                          # origin's branch deleted
    git(b, "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")  # and the tracking ref pruned
    proposals(b, "push")
    assert set(theirs) | {"proposals/20261212-bbbbbb.md"} <= set(branch_files(origin))


def test_a_whole_person_run_near_16_kb_takes_an_append(pair) -> None:
    # AC61 "A whole run keeps room", first half: the 4 KB reserve holds a supersedes append.
    origin, a, b = pair
    nonce = "3" * 16
    name = store.run_file_name(NOW, nonce)

    def text(n: int) -> str:
        return store.render_run({"version": 1, "nonce": nonce, "date": NOW, "ran_by": "person",
                                 "covered": entries(n)})
    n = max(k for k in range(1, 200) if len(text(k).encode()) <= store.RUN_KEEP)
    commit_files(b, {name: text(n)}, "a whole person record just under 16 KB (its push failed)")
    s = split("4" * 16, [entries(1)])                            # shares entries(1)[0] with it
    commit_files(a, s, "origin's schedule run")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "push")
    after = branch_files(origin)[name]
    assert front(after)["supersedes"] == [{"run": next(iter(s))}] and len(after.encode()) <= store.MAX_BYTES
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_parts_write.py` — Expected: FAIL (`record` refuses past 20 KB; `store.RUN_KEEP` doesn't exist).

- [ ] **Step 3: GREEN.**

```python
# store.py
RUN_KEEP = 16_000          # a run file keeps its covered entries only at or under this (D32's 4 KB reserve)
# branchops.py
LAYOUT = (store.RUN_FILE, store.PART_FILE, ...)          # as today, plus part files
def run_parts(root, sha: str, run_file: str) -> int      # `parts` of the run file as `sha` holds it (0 when absent)
```

- `cmd_record`: render the run file with every covered entry; if it is at most `store.RUN_KEEP` bytes, write it as today. Otherwise set `covered: []`, then fill parts in order: each part takes entries while `render_part` stays at most `store.MAX_BYTES`; `parts` is the count. More than `store.PARTS_MAX` parts → `BranchError(2, f"{run_name}: the window would need {n} part files, more than 99 (D32); nothing was written")` before any file is written. The run file with `covered: []` and `parts` set still over `store.MAX_BYTES` → today's exit 2 ("the run file would be over 20 KB …; nothing was written"), its "cover fewer changes" hint replaced by "a field other than covered is too long". Every part path is refused if it exists, as the run file is. All files are written in the one worktree and committed by the one `commit_checked`.
- `commit_problems` also re-reads, for each run file or part file the commit changes, that run as `store.read_branch` assembles it on the staged tree (`write-tree`), so a commit that would leave a run skipped is refused (P2-A14's rule, whole runs).
- `run_commit`: besides today's rules, the commit's added part files must be exactly `part_file_name(run_file, 1)` … `part_file_name(run_file, N)` with `N = run_parts(root, sha, run_file)`; any other added `runs/` path (another run's part, a part past N, a missing one) → `_not_found(run_file, "its commit adds part files its parts field doesn't count")`.
- `later_changes`: the run file's own part files are not watched (removed whole with it, as the run file is).
- `push` (D32: "any other added `runs/` file, or a count that disagrees, stops the push"): inside `_checks_before_push`, so only when `ORIGIN_REF` resolves (with no remote-tracking ref every run is local-only and a merged-in run would read as "a merge adds it", which would stop D31's recreation of a deleted branch for good), for every run file name on the local tip that origin's tip lacks and that `local_only` says never reached origin (well-formed or skipped on read: names from `_runs_on`, matched by `store.RUN_FILE`), it calls `run_commit(root, tip, run_file, ORIGIN_REF)`; a `BranchError` stops the push with exit 1 and nothing pushed, whatever the overlap. A run skipped for an uncounted part covers nothing, so without this check its commit would be pushed silently (P3-A16).
- `drop_run` (task 8), once-held branch: in the worktree, `git rm -q --ignore-unmatch -- <run_file> <stem>.part-1.md … <stem>.part-99.md`, each name built by `store.part_file_name` and so in the layout; the commit message is unchanged.

- [ ] **Step 4: run the tests.** `uv run pytest -q tests/scripts/test_proposals_parts_write.py tests/scripts/test_proposals_record.py tests/scripts/test_proposals_stale.py tests/scripts/test_proposals_revert.py tests/scripts/test_proposals_drop_run.py` then `uv run pytest -q` — Expected: PASS. `test_proposals_record.py`'s over-20 KB test (`4044f7f`) moves: its many-covered case now records (a sweep row), and its other-field case stays.

- [ ] **Step 5: REFACTOR.** `cmd_record`'s split is a pure function `store.split_covered(run_data, covered) -> (run_text, [part_text, ...])`; move it there and test it through the same file. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/ tests/scripts/
git commit -m "feat(132): record writes a split run record; D30's revert and drop-run take it whole (#132 D32)"
```
