# Find finished changes without a retrospective, plan 1: `changes.py` Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `running-retrospectives/scripts/changes.py` finds finished changes with no retrospective note, records a checked report as a git note, and fetches and pushes the notes ref, using git only (#93).

**Architecture:** No architecture model. One new script beside #80's `gather.py` and `summary.py`. It imports `gather.py`'s change reading (`change_range`, `changed_lines`, `checkout_root`, `run_logs_mode`) and runs `summary.py` as a subprocess. It copies `log_paths.default_branch` (#82 rule 3) with a parity test, as `gather.py` copies the log folder rule.

**Tech Stack:** Python 3 standard library, git (notes, rev-list, fetch, push), pytest.

**Spec:** `docs/specs/2026-12-09-93-find-changes-without-retro.md` — decisions applied: D1, D2, D4, D5, D6; assumptions A4–A8. **Plan 2** (`docs/plans/2026-12-09-93-find-changes-without-retro-skill.md`) carries the skill text, `references/hosts.md`, `ship`, the `code_host` key and eval E17 (D7, D8, A9–A13), and depends on this plan. **Must not change:** MNC1 is kept here (`changes.py` imports `gather.py` and changes none of it; see **Pinned by** below) and again in plan 2, which edits the skill's scope text; MNC2 is plan 2's.

**Pinned by (MNC1):** `tests/scripts/test_retrospective_gather.py::test_one_item_reads_only_that_items_records`, `::test_across_items_starts_after_the_last_retrospective` and `::test_all_runs_ignores_the_marker`, which assert the item, since-last and `--all` scopes' records and counts. Each task's Step 3 runs that file.

**Open decisions:** none — assumptions: B1–B10 in `## Assumptions`.

**Test drafts:** the RED tests are drafted in full in `docs/plans/2026-12-09-93-tests/test_retrospective_changes.py`, outside pytest's `testpaths`, so every commit stays green. Task 1 moves the file into `tests/scripts/` with `git mv` and marks the Task 2 and Task 3 sections `xfail(strict=True)`. Each later task removes its own section's marks.

**Size:** 3 tasks, 1 entry path (the `changes.py` CLI and its five subcommands), ~1,000 lines including the 560-line test draft (reported, not a target).

**Trust boundary:** changed — see Trust-boundary table.

**Risk:** High (R1, R2; spec D1, D2) — lenses: agent-actions, data-integrity, test-integrity, correctness, availability-and-cost, external-contracts.

**Rule for every task, checkpoint and survivability probe:** `changes.py fetch` and `push` run only against the bare repositories the tests build under `tmp_path` (the autouse `isolated` fixture in `tests/scripts/log_support.py`), never from this checkout against its real `origin`. The notes ref first reaches `origin` through `ship`, after plan 2 (R2).

### Risk & Confidence Assessment

**Confidence:** 85% — the git notes behaviour was probed on git 2.43 (add refuses an existing note, merge into an empty ref, non-fast-forward push of a notes ref). The merge `-s theirs` naming of dropped notes is computed before the merge and is the least tested part.

**Complexity Risk:** Medium — the start point has three rules (`--since`, the oldest noted commit, the first log-adding commit), and the first run must refuse.

**Environmental Risk:** Low — every test runs on local and bare repositories, with no network.

**Main failure modes:** register R1 (a fetch drops a note), R2 (a push publishes to `origin`), R3 (an id test weakened to go green); spec R3 (selection redoes or misses a change) and R5 (a note on the wrong commit).

**Unknown variables:**
- `git notes merge -s theirs` into a local ref that doesn't exist yet: probed to work (it fast-forwards). Task 3's `test_fetch_keeps_notes_from_both_clones` covers the case where both exist.
- A push of the notes ref that is rejected: git prints `[rejected]` with `(fetch first)` or `(non-fast-forward)`. B5 keys on `[rejected]`.

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| B1 | `pending` prints an extra's `change` as `<merge base>...<head>` (full ids), the pair `gather.py --change` resolves to, so the marker #80 writes for it equals `record`'s argument | Medium | `gather.py` `change_range`: the marker's change is `change.base...change.head` (#80 SKILL.md) | Task 2's extra test and plan 2's skill text; a note already recorded keeps its pair |
| B2 | Notes are stored with git's default cleanup: trailing spaces are removed and runs of blank lines collapse to one. `--no-stripspace` needs git 2.42 | Low | probed on git 2.43: headings and `<!-- -->` lines are kept | Task 1 adds `--no-stripspace` and a git version floor |
| B3 | Messages and exit codes: 0 done (also `fetch` or `push` with no `origin`, and `push` with no local notes), 1 a git write refused or failed (an existing note, a failed fetch or push, a failed `git log`), 2 the routine can't go on as asked (an id, `--max`, `--report -`, an unknown `--since`, a report `summary.py` rejects, no default branch, main-checkout, a shallow clone, `refs/remotes/origin/<default>` missing before a fetch, the first run with no `--since`). Every message starts `changes:`, apart from `summary.py`'s and `gather.py`'s lines, which are passed through as they are | Low | `gather.py` and `review-log.py` use the same split | the tests' `rc` and message asserts |
| B4 | `--since <rev>` is resolved with `rev-parse --verify --end-of-options <rev>^{commit}` and must be on the walked ref's first-parent line, else exit 2 | Low | spec: "the list starts at `<rev>`" | Task 2's since test |
| B5 | `push` retries once when git's output contains `[rejected]`; any other failure is reported at once | Low | probed: a non-fast-forward notes push prints `! [rejected] … (fetch first)` | Task 3's push code |
| B6 | A commit that adds lines only to the logs is "marker-only" when every added `.run_records.jsonl` line parses as an object with `item_id` `all` and `skill` `running-retrospectives`, no `.review_log.jsonl` line is added, at least one line is added, and `git diff-tree --name-only` lists no file but the two logs | Medium | A4; `gather.py` `is_marker` | Task 2's marker tests; a commit wrongly skipped is never retrospected unless `--since` reaches it again |
| B7 | `fetch` names each dropped note with its blob, `(git cat-file -p <blob>)`, so this clone's report can be read back after `-s theirs` drops it from the ref | Medium | the blob stays reachable from the notes ref's earlier commit (risk register R1) | Task 3's dropped-note line and test; the text is shown only to the person running it |
| B8 | `pending`'s JSON also carries `start` (the start point's commit: the `--since` commit, the oldest noted commit, or the first log-adding commit; `null` only when no commit adds log lines) and `walked` (the ref walked), so the report can say where the list began. Spec step 2 names `changes` and `remaining`; these two are added beside them | Medium | risk register R7 | Task 2's JSON and two tests; plan 2's skill text reads them |
| B9 | `pending` lists the first-parent line and each commit's changed files in one call, `git log --first-parent --diff-merges=first-parent --root --name-only --format=%x00%H <walked>` (git 2.31+), and reads `gather.change_range`/`changed_lines` only for commits that touch a log, and `log_lines` only for the entries it prints and for the first-run search. Every other commit has `log_lines` 0 | Low | risk register R4; probed: git 2.43 | Task 2's listing code; on an older git the call exits non-zero and `pending` exits 1 with git's message |
| B10 | `fetch`, `ls-remote` and `push` run with `GIT_TERMINAL_PROMPT=0` and a 120-second timeout. `GIT_SSH_COMMAND=ssh -o BatchMode=yes` is set only when `GIT_SSH_COMMAND` and `GIT_SSH` are both unset and `git config core.sshCommand` prints nothing, so a deploy key set through any of them still works; otherwise SSH is left alone and the timeout bounds it; a timeout exits 1 with `changes: git <command> timed out` | Low | risk register R5; AGENTS.md "Non-interactive shell commands" | Task 3's `run` calls; survivability's chaos lane probes the timeout |

## Caller and test sweep

| Changed | Caller or test | Moves in |
|---|---|---|
| none: `changes.py` is new, and `gather.py` and `summary.py` are imported or run unchanged | `tests/scripts/test_retrospective_change.py`, `test_retrospective_summary.py`, `test_retrospective_gather.py` (MNC1) and `test_log_gather_folder.py` must still pass | — |

## Trust-boundary table

| Input | Source | Reaches | Control | Test |
|---|---|---|---|---|
| `record`/`show` `<change>` | the skill, from `pending`'s output or a person (`comment <change>`) | `git rev-parse`, `git notes` | Only `[0-9a-f]{40}([0-9a-f]{24})?` or two such joined by `...` (`fullmatch`), else exit 2 before any git call; the target is then checked with `rev-parse --verify --end-of-options <id>^{commit}` | `test_record_refuses_ids_that_are_not_full_hex`, `test_show_refuses_ids_that_are_not_full_hex` |
| `pending --extra` | the skill, from a code host's listing (plan 2) | `gather.change_range`, `git merge-base`, `git diff` | The same pattern as a pair only, else exit 2 | `test_extra_that_is_not_two_full_ids_exits_2` |
| `pending --since` | the owner | `git rev-parse` | `--end-of-options`; on the first-parent line (B4) | `test_since_off_the_first_parent_line_exits_2` |
| `<default>`, the default branch's name | `origin/HEAD`, which the remote sets | the fetch refspec, `git log` | git's refname rules (no `:`, no leading `-`, no `..`); `git log … <walked> --` ends the revisions | `test_its_default_branch_matches_log_paths` (the copy behaves as `log_paths`) |
| The report file | a model's report (#80) | the note, later posted by plan 2 | `summary.py` passes it, and the marker's change equals `<change>` (AC7) | `test_record_refuses_a_report_summary_rejects`, `test_record_refuses_a_report_for_another_change` |
| Notes fetched from `origin` | another clone | the local notes ref, then `show` | `fetch` merges them (`-s theirs`); `show` passes a note through `summary.py` before printing it | `test_fetch_keeps_origins_note_whole_and_names_the_dropped_one`, `test_show_refuses_a_note_summary_rejects` |

## Risk register

From the `risk-assessor` (opus), 2026-12-09. **Risk: High (R1, R2).** Same class as triage. No path matches `RISK.md`.

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | Task 3 `fetch` (`notes merge -s theirs`) drops this clone's note on every commit both clones noted | data-integrity | 3 × 3 = 9 | High (floor: data overwritten) | Owner decision D2/AC8 (origin's record wins whole); B7 prints the dropped blob so it can be read back |
| R2 | Task 3 `push` publishes `refs/notes/retrospectives` and the note format to the shared `origin` | agent-actions, external-contracts | 3 × 2 = 6 | High (one-way door) | Owner decisions D1/D2; the header's rule: no `fetch`/`push` against the real `origin` before `ship` |
| R3 | `record --upload-pack=x` fails in argparse before `full_ids`, so the id test can't go green as drafted, and an executor may weaken it | test-integrity, security | 1 × 3 = 3 | Medium | Task 1 Step 2's argument handling; Task 1's "Reviewer looks at" item 1 |
| R4 | `pending` runs 6–8 git calls per first-parent commit over the whole history | availability-and-cost | 2 × 3 = 6 | Medium (impact 2 cap) | B9 |
| R5 | `fetch`/`push` can hang on a credential prompt in a scheduled run | availability-and-cost | 2 × 2 = 4 | Medium | B10 |
| R6 | In a shallow clone `pending` fails part-way or treats the first run wrongly | correctness | 2 × 2 = 4 | Medium | Task 2 exits 2 first; `test_pending_in_a_shallow_clone_exits_2` |
| R7 | D6's start point skips earlier changes with no sign of where the list began | correctness | 2 × 2 = 4 | Medium | B8 |
| R8 | Untested: `fetch` into a clone with no local notes; a marker commit that also adds a review line; a commit that only removes log lines | test-integrity, correctness | 2 × 2 = 4 | Medium | Three tests added to the draft |
| R9 | Task 1's strict xfail XPASSes when argparse rejects `--max`, and the `--max` assert accepts any argparse error | test-integrity | 1 × 3 = 3 | Medium | Task 1 gives `pending` its full arguments; the test asserts the plan's message |
| R10 | `record` checks the report file and then reads it again to write it; `--report -` would be read twice | data-integrity | 2 × 1 = 2 | Low | Task 1 reads it once into a private copy and refuses `-` |
| R11 | `gather.git` drops stderr, so the push can't see `[rejected]` | correctness | 2 × 1 = 2 | Low | Task 1's `run` helper for every git call whose stderr is reported |
| R12 | An xfail mark survives Task 3 and hides a test | test-integrity | 1 × 2 = 2 | Low | Task 3 Step 3 and C1 check no `xfail` is left |

Closed: a forced push (`test_push_after_origin_moved_fetches_merges_and_pushes_once`), a note overwritten (`test_record_writes_the_note_once`), tests reaching the real `origin` (the autouse `isolated` fixture sets `GIT_CEILING_DIRECTORIES` and `GIT_CONFIG_GLOBAL`).

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–4; Task 2 items 1–7; Task 3 items 1–4; the focused tests (`test_retrospective_changes.py`, `test_retrospective_change.py`, `test_retrospective_summary.py`, `test_retrospective_gather.py`, `test_log_gather_folder.py`); `grep -c xfail tests/scripts/test_retrospective_changes.py` prints 0 |

### Task 1: `changes.py` with `record`, `show` and the id checks

**Tier:** strong — trust boundary: ids reach git, and `record` is the only writer of the notes.

**Files:**
- Create: `skills/running-retrospectives/scripts/changes.py`
- Test: `tests/scripts/test_retrospective_changes.py` (moved from `docs/plans/2026-12-09-93-tests/`)

**Callers that move with this task:** none.

**Reviewer looks at:**
- The full-id check. Mutation: `FULL.match` in place of `fullmatch`, or accept `HEAD`. Killed by: the `"a" * 41` and `"a" * 40 + "--upload-pack=x"` cases of `test_record_refuses_ids_that_are_not_full_hex` and the `"a" * 41` case of `test_show_refuses_ids_that_are_not_full_hex` (under `match` they reach `rev-parse` and say "unknown commit"); accepting `HEAD` is killed by the `HEAD` cases. The 64-hex form is accepted: `test_record_accepts_a_sha256_id`. The `[--upload-pack=x]` cases of both id tests keep their `"full commit id"` assert unchanged: an executor that can't reach it stops with PLAN_HOLE (register R3).
- Never overwrite. Mutation: drop step 3's existing-note check (git's own refusal without `-f` doesn't say "already"). Killed by: `test_record_writes_the_note_once`. Adding `-f` as well is checked by reading `record` at C1.
- The marker's change equals the argument. Mutation: drop the comparison. Killed by: `test_record_refuses_a_report_for_another_change`.
- `--report -` refused. Mutation: accept `-`. Killed by: `test_record_refuses_a_report_on_stdin`.

**Pinned by:** writing the note from the checked copy, not from `--report`'s path, can't be tested (no test can swap the file between the check and the write); C1 confirms it by reading `record`.

- Satisfies Spec AC: AC6, AC7; AC16's `show` half; AC5's `record` half.
- Decisions applied: A7, B2, B3.
- **Test retention:** Permanent.

- [ ] **Step 1: move the draft and run it (RED).**

```bash
git mv docs/plans/2026-12-09-93-tests/test_retrospective_changes.py tests/scripts/test_retrospective_changes.py
```

Then mark every test in the `# --- Task 2` and `# --- Task 3` sections with `@pytest.mark.xfail(strict=True, reason="#93 plan 1 task 2")` (task 3 for the Task 3 section), above any `parametrize`. Use the Edit tool, one decorator line per test.

Run: `uv run pytest -q -p no:cacheprovider tests/scripts/test_retrospective_changes.py`
Expected: the Task 1 section fails (`can't open file … changes.py`), and every Task 2 and Task 3 test xfails.

- [ ] **Step 2: GREEN.** Write `changes.py`:
  - **Module.** A docstring naming the five subcommands and the exit codes (B3), then:
    `sys.path.insert(0, str(Path(__file__).resolve().parent))` and `import gather`.
  - **Constants.**
    - `NOTES = "refs/notes/retrospectives"` and `ORIGIN_NOTES = "refs/notes/origin-retrospectives"`.
    - `LOGS = (".run_records.jsonl", ".review_log.jsonl")`.
    - `FULL = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")` and `PAIR = re.compile(rf"({FULL.pattern})\.\.\.({FULL.pattern})")`.
    - `SUMMARY = Path(__file__).resolve().parent / "summary.py"`.
  - **`default_branch(root, timeout=None)`.** Copied from `skills/recording-runs/scripts/log_paths.py` `default_branch`, calling `gather.git`.
  - **`run(root, *args, network=False) -> subprocess.CompletedProcess`.** `git -C <root> <args>` with stdout and stderr captured as UTF-8 text. Use it for every git call whose failure or stderr is reported (`notes add`, and in Task 3 `fetch`, `ls-remote`, `notes merge`, `push`); keep `gather.git` for reads. With `network=True` (Task 3, B10) it sets `GIT_TERMINAL_PROMPT=0`, sets `GIT_SSH_COMMAND=ssh -o BatchMode=yes` only when the environment has neither `GIT_SSH_COMMAND` nor `GIT_SSH` and `gather.git(root, "config", "core.sshCommand")` is empty, and passes `timeout=120`; `subprocess.TimeoutExpired` becomes a `CompletedProcess` with return code 1 and stderr `changes: git <args[0]> timed out`.
  - **`target_of(change) -> str | None`.** `change` when `FULL.fullmatch(change)`; else group 2 when `PAIR.fullmatch(change)`; else `None`.
  - **`full_ids(change)`.** Exit 2 with `changes: <change> is not a full commit id or a <base>...<head> pair of them` when `target_of` is `None`. For each id in the change, run `gather.git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{id}^{{commit}}")`; a miss exits 2 with `changes: unknown commit <id>`.
  - **`check_report(text_path, change)`.**
    - Run `[sys.executable, str(SUMMARY), "--", str(text_path)]` (`--` so a path like `--help` is read as a file) with stdout and stderr captured. Discard its stdout (the block it prints on success). A non-zero exit prints its stderr and exits 2.
    - Then read the file's first line. Its marker change (`summary.MARKER` is not imported; match `<!-- resistance-engine:retrospective change=(\S+) -->` here) must equal `change`. Otherwise exit 2 with `changes: the report is for <marker change>, not <change>`.
    - `summary.py` already holds the block's `change` equal to the marker's.
  - **`note_text(root, target) -> str | None`.** `git notes --ref retrospectives show <target>` through `gather.git_utf8`.
  - **`record`.**
    1. `full_ids`. `--report -` exits 2 with `changes: --report - is not accepted; pass a file` (register R10).
    2. Read the report's bytes once and write them to a private copy (`tempfile.mkstemp`, outside the repository). An unreadable report passes its path to `summary.py` unchanged instead, so `summary.py` prints `summary: cannot read …` and the exit is 2. Run `check_report` on the copy.
    3. If `note_text` is not `None`, exit 1 with `changes: <target> already has a retrospective note; not overwritten`.
    4. Run `run(root, "notes", "--ref", "retrospectives", "add", "-F", <copy>, <target>)`. A failure exits 1 with git's stderr. Remove the copy in a `finally`.
    5. Print `recorded retrospective <change> on <target>`.
  - **`show`.**
    1. `full_ids`.
    2. If there is no note, exit 1 with `changes: no retrospective recorded on <target>`.
    3. Write the note to a temporary file (`tempfile.mkstemp`, written and closed before `summary.py` reads it, removed in a `finally`) and run `check_report` on it against `change`.
    4. Print the note with `end=""`.
  - **The root.** Every subcommand starts with `root = gather.checkout_root(Path.cwd())`. `None` exits 2 with `changes: needs a git repository`.
  - **The entry point.** `def main(argv=None) -> int`, and at the end `if __name__ == "__main__": sys.exit(main())`, so the parity test can import the module with `load()`.
  - **Argument parsing.** argparse subparsers `fetch`, `pending`, `record`, `push` and `show`.
    - `pending` gets its whole argument list now (register R9): `--since`, `--max` as a string with default `"5"`, and `--extra` with `action="append"`. `pending`, `fetch` and `push` print `changes: not implemented yet` and exit 2 until Tasks 2–3; the xfail marks hold their tests.
    - A change that starts with `-` (`--upload-pack=x`) must reach `full_ids` and get its message (register R3). Parse with `parser.parse_known_args(argv)`. For `record` and `show`, the `change` positional is `nargs="?"`; when it is missing, take the first leftover argument that starts with `-` as the change, and pass it to `full_ids`, which exits 2 with the `full commit id` message. Any other leftover argument, or a missing change with none left over, exits 2 through `parser.error`. Never rewrite the id tests to pass `--` first.
- [ ] **Step 3: run the task's tests and the tests of the modules it imports.**

Run: `uv run pytest -q -p no:cacheprovider tests/scripts/test_retrospective_changes.py tests/scripts/test_retrospective_change.py tests/scripts/test_retrospective_summary.py tests/scripts/test_retrospective_gather.py`
Expected: PASS. The 25 Task 1 tests pass, among them `test_outside_git_exits_2`, which also runs `pending`, `fetch` and `push` and passes because the git-repository check comes before the not-implemented line. The 33 Task 2 and 11 Task 3 tests xfail. An XPASS is a plan hole: report it, never remove the mark early or loosen the test.

- [ ] **Step 4: REFACTOR.** One `fail(code, *lines)` helper prints to stderr and returns the code. Keep `default_branch` a verbatim copy, and keep the parity test. Rerun Step 3's command.
- [ ] **Step 5: commit.**

```bash
git add skills/running-retrospectives/scripts/changes.py tests/scripts/test_retrospective_changes.py
git commit -m "feat(#93): changes.py records and shows a change's retrospective note (#93 plan 1 task 1)"
```

### Task 2: `pending`

**Tier:** strong — selection decides which changes get a model run and which never do (R3, R7).

**Files:**
- Modify: `skills/running-retrospectives/scripts/changes.py`
- Test: `tests/scripts/test_retrospective_changes.py` (remove the Task 2 section's xfail marks)

**Callers that move with this task:** none.

**Reviewer looks at:**
- The first-run refusal. Mutation: on no note and no `--since`, start at the first log-adding commit. Killed by: `test_the_first_run_asks_for_a_start_point`.
- The noted start point (D6). Mutation: start at the first log-adding commit even when a note exists. Killed by: `test_after_the_first_run_it_starts_at_the_oldest_noted_commit`.
- The marker-only rule (B6). Mutation: drop the "no file but the two logs" check. Killed by: `test_a_marker_commit_that_also_changes_code_is_a_change`.
- The pair check. Mutation: `PAIR.match` in place of `fullmatch`. Killed by: the `{'a' * 40}...{'b' * 40}x` cases of `test_extra_that_is_not_two_full_ids_exits_2` and (for `record`, Task 1's code) `test_record_refuses_ids_that_are_not_full_hex`.
- An unknown `--since`. Mutation: let a `--since` that doesn't resolve fall through to the first-run rule. Killed by: `test_since_that_does_not_resolve_exits_2`.
- The cap. Mutation: `remaining` counts only merged changes, or `--max` doesn't count extras. Killed by: `test_max_counts_extras_too`.
- The log-touching shortcut (B9). Mutation: give every commit `log_lines` 0 without reading the ones that touch a log, or treat a commit whose files include a log and code as log-only. Killed by: `test_pending_lists_changes_without_a_note_oldest_first` and `test_a_marker_commit_that_also_changes_code_is_a_change`.

- Satisfies Spec AC: AC1–AC4, AC5 (`pending` and the extra skip), AC12–AC14.
- Decisions applied: D4, D5, D6, A4, A5, A6, B1, B4, B6, B8, B9.
- **Test retention:** Permanent.

- [ ] **Step 1: remove the Task 2 xfail marks (RED).**

Run: `uv run pytest -q -p no:cacheprovider tests/scripts/test_retrospective_changes.py`
Expected: the 33 Task 2 tests FAIL (`not implemented yet`), the Task 1 tests pass, the Task 3 tests xfail.

- [ ] **Step 2: GREEN.** `pending [--since REV] [--max N] [--extra PAIR ...]`, `--extra` with `action="append"`. In order:
  1. Exit 2 with `changes: --max must be a whole number of at least 1` when `--max` doesn't parse as an int ≥ 1 (parse it as a string yourself, not with argparse's `type=int`, so the message is this one). Each `--extra` that isn't `PAIR.fullmatch` exits 2 with the `full_ids` message.
  2. `gather.run_logs_mode(root)[0] == "main-checkout"` exits 2 with `changes: run_logs is main-checkout, so changes hold no logs; pending can't read them`.
  3. `gather.git(root, "rev-parse", "--is-shallow-repository") == "true"` exits 2 with `changes: this is a shallow clone, so older changes and their notes can't be read; run git fetch --unshallow` (register R6).
  4. `default = default_branch(root)`; `None` exits 2 with `changes: no default branch (origin/HEAD, main or master)`.
  5. The walked ref:
     - when `gather.git(root, "remote")` lists `origin` (one name per line): `refs/remotes/origin/<default>`, which must resolve, else exit 2 with `changes: refs/remotes/origin/<default> is missing; run changes.py fetch first`;
     - else `refs/heads/<default>`.
  6. **The line, in one call (B9).** `run(root, "log", "--first-parent", "--diff-merges=first-parent", "--root", "--name-only", "--format=%x00%H", "--reverse", walked, "--")` (`--` ends the revisions; `--root` so a `log.showRoot=false` config still lists the root commit's files). A non-zero exit exits 1 with git's stderr. Split stdout on `"\x00"` and skip empty chunks; each chunk's first line is the commit, the other non-empty lines are its changed files. `line` is the commits in order; `files[sha]` is the set of its files. `noted` is the set of the second fields of `git notes --ref retrospectives list` (empty when it fails).
  7. **`log_lines(spec)`**, memoised per spec. Through `gather.change_range(root, spec)` and `gather.changed_lines` on both logs: the number of added lines and the two added-line lists. A `gather.ChangeError` exits 2 with its message. For a commit of `line` whose `files` holds neither log, it is 0 lines without any call.
  8. **Marker-only (B6):** `files[sha]` is non-empty and a subset of the two logs, and its added lines (step 7) are at least one, none in `.review_log.jsonl`, and every `.run_records.jsonl` line a retrospective marker.
  9. **The start index:**
     - `--since` resolves (B4), else exit 2 with `changes: unknown commit <since>`; it must be in `line`, else exit 2 with `changes: <since> is not on <walked>'s first-parent line`;
     - else the index of the first commit of `line` in `noted`;
     - else the index of the first commit whose `log_lines` > 0, reading only commits that touch a log. If none, print `{"changes": [], "remaining": 0, "start": null, "walked": <walked>}` and exit 0. Otherwise exit 2 with `changes: no retrospective is recorded on <walked> yet. The first change with log lines is <sha>, with <n> candidates from it; pass --since <rev> to choose where to start (D4)`, where n is the candidate count from that index on (step 10's filter, which reads lines only for log-only commits).
  10. **Candidates** are `line[start:]` minus `noted`, minus marker-only commits. Each is `{"change": sha, "target": sha}`.
  11. Then each `--extra`, in the order given:
      - skip it when its head is in `noted`;
      - `change_range` gives the merge base;
      - the entry is `{"change": f"{base}...{head}", "target": head}` (B1).
  12. Fill `log_lines` for the first `max` entries only (step 7), and print `json.dumps({"changes": shown, "remaining": max(0, len(all) - max), "start": line[start], "walked": walked})`, each entry's keys in the order `change`, `target`, `log_lines`. `--max` defaults to 5 (D5).
- [ ] **Step 3:** run Step 1's command, then `tests/scripts/test_retrospective_change.py` and `tests/scripts/test_retrospective_gather.py`. Expected: PASS, the 11 Task 3 tests still xfailing.
- [ ] **Step 4: REFACTOR.**
  - Move the start-point rules into one `start_index(...)`.
  - Keep `log_lines` memoised: the first-run search, the marker filter and the printed entries share it.
  - Rerun Step 3's commands.
- [ ] **Step 5: commit.**

```bash
git add skills/running-retrospectives/scripts/changes.py tests/scripts/test_retrospective_changes.py
git commit -m "feat(#93): changes.py pending lists finished changes with no note (#93 plan 1 task 2)"
```

### Task 3: `fetch` and `push`

**Tier:** strong — both write to shared refs: a forced push or a dropped merge loses other clones' records (R2).

**Files:**
- Modify: `skills/running-retrospectives/scripts/changes.py`
- Test: `tests/scripts/test_retrospective_changes.py` (remove the Task 3 section's xfail marks)

**Callers that move with this task:** none.

**Reviewer looks at:**
- No forced push. Mutation: push `+refs/notes/retrospectives`, or add `--force`. Killed by: `test_push_after_origin_moved_fetches_merges_and_pushes_once`.
- The merge keeps both clones' notes. Mutation: replace the merge with `update-ref refs/notes/retrospectives refs/notes/origin-retrospectives`. Killed by: `test_fetch_keeps_notes_from_both_clones`.
- The dropped notes are named with this clone's blob (B7). Mutation: skip the before-merge comparison, or print origin's blob. Killed by: `test_fetch_keeps_origins_note_whole_and_names_the_dropped_one`.
- The first fetch into a clone with no local notes. Mutation: skip the merge when `refs/notes/retrospectives` doesn't exist yet. Killed by: `test_fetch_into_a_clone_with_no_local_notes`.

- Satisfies Spec AC: AC5 (`fetch`), AC8, AC9, AC15.
- Decisions applied: D2, B3, B5, B7, B10.
- **Test retention:** Permanent.

- [ ] **Step 1: remove the Task 3 xfail marks (RED).**

Run: `uv run pytest -q -p no:cacheprovider tests/scripts/test_retrospective_changes.py -k "fetch or push"`
Expected: FAIL (`not implemented yet`).

- [ ] **Step 2: GREEN.** Every `fetch`, `ls-remote` and `push` goes through `run(..., network=True)` (B10); `notes merge` through `run`.
  - **`has_origin(root)`:** `origin` in `gather.git(root, "remote").split()`.
  - **`fetch`:**
    1. With no origin, print `changes: no origin; nothing fetched` and exit 0.
    2. `default = default_branch(root)`; `None` exits 2 as in `pending`.
    3. Run `git fetch --quiet origin +refs/heads/<default>:refs/remotes/origin/<default>`. A failure exits 1 with git's stderr.
    4. Run `git ls-remote origin refs/notes/retrospectives`. A failure exits 1. Empty output prints `changes: fetched <default>; origin has no retrospective notes yet` and exits 0.
    5. Run `git fetch --quiet origin +refs/notes/retrospectives:refs/notes/origin-retrospectives`. A failure exits 1.
    6. **Dropped:** each object in both `git notes --ref retrospectives list` and `git notes --ref origin-retrospectives list` (each line `<note blob> <object>`) with different note blobs, in object order, kept with this clone's blob. With no local notes ref, nothing is dropped.
    7. Run `git notes --ref retrospectives merge -s theirs refs/notes/origin-retrospectives` (into a missing local ref it fast-forwards). A failure (no identity included) exits 1 with git's stderr.
    8. Print `changes: kept origin's retrospective on <object>; this clone's was dropped (git cat-file -p <this clone's blob>)` per dropped object (B7), then `changes: fetched <default> and the retrospective notes`.
  - **`push`:**
    1. With no origin, print `changes: no origin; nothing pushed` and exit 0.
    2. When `rev-parse --verify --quiet refs/notes/retrospectives` fails, print `changes: no retrospective notes; nothing to push` and exit 0.
    3. Run `git push --quiet origin refs/notes/retrospectives:refs/notes/retrospectives`.
    4. On failure with `[rejected]` in its stderr (B5), run `fetch` once (its failure exits 1) and push again.
    5. A failure after that, or any other failure, exits 1 with git's stderr and `changes: the push failed; the notes stay local and the next run pushes them`.
    6. On success, print `changes: pushed the retrospective notes`.
- [ ] **Step 3:** run the whole file, `tests/scripts/test_retrospective_change.py`, `tests/scripts/test_retrospective_gather.py` and `tests/scripts/test_log_gather_folder.py`. Expected: PASS, the file's 69 tests passing and none xfailed. Then `grep -c xfail tests/scripts/test_retrospective_changes.py` prints 0 (register R12).
- [ ] **Step 4: REFACTOR.**
  - `fetch`'s steps become a function, `fetch_notes(root) -> int`, which `push` reuses.
  - Remove the `not implemented yet` branch.
  - Rerun Step 3's command.
- [ ] **Step 5: commit.**

```bash
git add skills/running-retrospectives/scripts/changes.py tests/scripts/test_retrospective_changes.py
git commit -m "feat(#93): changes.py fetches and pushes the retrospective notes (#93 plan 1 task 3)"
```

- [ ] **Plan end:** the full suite, `reviewing-code`, `survivability` (High: both lanes; the chaos lane on git, in the tests' `tmp_path` repositories only, with one probe an `origin` that never answers to check B10's timeout) and then plan 2. `ship` runs once, after plan 2.
