# Commit the run logs with the work, plan 1 of 2: the log folder and `review-log.py commit`

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The two run logs live in a log folder found by one rule, and `review-log.py commit` commits them with the work, so a change's runs travel with it (#82). Plan 2 (`2026-12-09-82-commit-run-logs-readers.md`) moves the readers and the skill text.

**Architecture:** No architecture model in this repository. A new module `skills/recording-runs/scripts/log_paths.py` finds the log folder and the default branch; `review-log.py` writes there and gains `commit`. The setting `run_logs` enters `configure/schema.json` first, so `check-defaults.py` accepts it before anything reads it.

**Tech Stack:** Python 3 standard library, git, pytest.

**Spec:** `docs/specs/2026-12-09-82-commit-run-logs.md`. Decisions applied: D1–D3, D5–D8, D10, D11 (D9 superseded). D11 is an amendment the independent audit approved (round 6). It waits for the owner's sign-off, and the work stays on its branch, unmerged, until then.

**Open decisions:** none. Assumptions: A1 and A2 in `## Assumptions`.

**Size:** 6 tasks, 1 entry path (the `review-log.py` CLI), ~650 lines (reported, not a target). The work is split along the spec's own seam, writer then readers (rule 2 against rule 6), because three entry paths (CLI, hook, `gather.py`) would exceed the two-path rule.

**Trust boundary:** unchanged. Paths and git arguments come from fixed names and the repository's own config, and git is called with argument lists.

**Risk:** High (R11, R1, R-RISK). Lenses: data-integrity, test-integrity, agent-actions.

### Risk & Confidence Assessment

**Confidence:** 85%. The git states D11 names were checked by the auditor on git 2.43. Not yet run here: `check-attr` output parsing and `--git-path` in a submodule.

**Complexity Risk:** Medium. `commit` applies five checks in a fixed order (Task 4) before its writes (Task 5).

**Environmental Risk:** Low. Local git only, with no network. The tests isolate git from the caller's environment and global config (`log_support.isolated`).

**Main failure modes:** R1 (wrong folder), R11 (a commit that a checkout orphans), R2 (sweeping in other staged work).

**Unknown variables:**
- `git check-attr merge -- <path>` output is `<path>: merge: <value>`. Task 5 takes the text after the last `": merge: "`. The paths are the two fixed log names.

---

## Risk register

From the plan-stage `risk-assessor` (opus, 2026-12-09) and the alignment review. Highest first.

| id | Risk | Lens | I×L | Class | Mitigation |
|---|---|---|---|---|---|
| R11 (plan R14) | `commit` on a detached HEAD, or while a rebase, cherry-pick, revert, bisect or merge is in progress, puts the lines on a commit that a later checkout orphans | data-integrity | 3×2 | High (data floor) | Spec D11 (audited; owner sign-off pending). Task 4 tests each state |
| R1 | Wrong log folder (subfolder, worktree, `main-checkout`, submodule, bare first entry), or one item's log split in two | data-integrity | 3×2 | High (data floor) | Owner decided at `[SPEC-APPROVED]` 2026-12-09. Tests in Tasks 2 and 3; parity test in plan 2 |
| R-RISK | Task 1 edits `skills/configure/**` (`RISK.md`) | core overlay | floor | High | Owner decided at `[SPEC-APPROVED]`. Task 1 is strong tier |
| R12 | A failed `commit` leaves its own `.gitattributes` edit and its staging behind | data-integrity | 2×2 | Medium | D11 undo. Task 5 `test_a_failed_commit_*` |
| R13 | An untracked `.gitattributes` is committed as if the script wrote it | agent-actions | 2×2 | Medium | D11: `git status --porcelain`. Task 5 `test_an_untracked_gitattributes_is_someone_elses` |
| R15 | Fixtures or the CLI inherit `GIT_*` variables or global config and write to a real checkout | agent-actions / test-integrity | 2×2 | Medium | `log_support.isolated` (autouse) drops every `GIT_*` variable and sets `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CEILING_DIRECTORIES`. The refusing hook sets `core.hooksPath` in its own repository |
| R16 | A union line is joined onto a last line with no newline | data-integrity | 2×2 | Medium | D11. Task 5 `test_a_union_line_goes_on_its_own_line` |
| R17 | An index fallback on an unborn HEAD sweeps in other staged files | agent-actions | 2×2 | Medium | D11: no fallback. Task 5 `test_commit_on_an_unborn_head` stages another file |
| R2 | `commit` sweeps in other staged work, or commits on the default branch | agent-actions | 2×2 | Medium | AC3, AC17 and AC18 tests (Tasks 4–5) |
| R3, R4, R8, R9, R10 | From the spec: union reorder, commit failure, ignored logs, container loss, dirty logs on the default branch | data-integrity | 2×2 / 2×3 | Medium | Spec mitigations. AC14 in Task 4; AC21 text in plan 2 |
| R5 | The existing CLI tests write to a real checkout's log | test-integrity | 2×2 | Medium | Task 2 adds the isolation fixture to `test_review_log_cli.py` and `test_run_records.py` |

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | On an unborn HEAD, `git add -- <paths>` then `git commit -m <msg> -- <paths>` commits only those paths and leaves other staged files staged. There is no fallback (D11) | Low | Checked on git 2.43 by the alignment auditor and the spec auditor | If git refuses, `commit` exits 1 with git's message (rule 3) and Task 5's unborn test fails; nothing else changes |
| A2 | Union lines are written only for the logs that exist when `commit` runs (rule 3's "for each log" read as each log it will commit) | Low | `test_a_union_line_goes_on_its_own_line` and `test_commit_leaves_other_staged_files_out` expect one line when one log exists | The second log's line is added the first time that log is committed. To always write both lines, change `union_lines`' loop |

## Caller and test sweep

| Changed | Caller or test | Moves in |
|---|---|---|
| `review-log.py --log` default (cwd → log folder) | `tests/scripts/test_review_log_cli.py`, `tests/scripts/test_run_records.py` run the CLI in a non-git `tmp_path` | Task 2: each file adds `from log_support import isolated  # noqa: F401`, the autouse isolation fixture. No assertion changes |
| `configure/schema.json` new key | `tests/test_configure.py::KEYS`; the expected set in `test_every_key_with_a_reader_names_one`; `test_each_named_reader_reads_the_key_from_the_defaults_file` | Task 1: both sets gain `"run_logs"`. The description names recording-runs as its reader, and recording-runs names `resistance-engine.json` and `` `run_logs` ``. Plan 2 Task 3 adds running-retrospectives to the description with its text |
| `review-log.py` new subcommand | none: no test lists the subcommands | — |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 0–3 | Task 1 item; Task 2 items 1–2; Task 3 item |
| C2 | 5 | 4–5 | Task 4 items 1–3; Task 5 items 1–4; full suite (cross-cutting: every `commit` path) |

### Task 0: Must-not-change tests

**Tier:** standard. Tests only, with no production code.

**Files:**
- Create: `tests/scripts/test_log_folder_mnc.py` (written in full in the working tree)

- Satisfies Spec: MNC1–MNC4.
- **Test retention:** Permanent.

- [ ] **Step 1:** run `uv run pytest -q tests/scripts/test_log_folder_mnc.py` on today's code. Expected: 8 passed.
- [ ] **Step 2: stop rule.** If any test fails, stop. Fix the test only if it misreads today's behaviour, and say so in the commit. A real difference is a spec question: a High one (MNC1, MNC3: data) amends the spec, and a Low or Medium one becomes an `## Assumptions` row.
- [ ] **Step 3:** commit `test(#82): must-not-change tests (#82 task 0)`.

### Task 1: The `run_logs` setting

**Tier:** strong. It touches `skills/configure/**` (RISK.md).

**Files:**
- Modify: `skills/configure/schema.json`, `skills/configure/SKILL.md` (step 4 table), `skills/recording-runs/SKILL.md` (one rule naming the setting), `tests/test_configure.py`
- Test: `tests/scripts/test_run_logs_setting.py` (written in full in the working tree)

**Reviewer looks at:**
- The schema default. Mutation: `"default": "main-checkout"`. Killed by: `test_check_defaults_reads_run_logs[main-checkout-0-OK]`.

- Satisfies Spec AC: AC11, AC19 (the recording-runs half).
- **Test retention:** Permanent.

- [ ] **Step 1: RED.** Run `uv run pytest -q tests/scripts/test_run_logs_setting.py`. Expected: every test fails (`KeyError: 'run_logs'`, unknown key, no row, no rule).
- [ ] **Step 2: GREEN.**
  - In `schema.json` `keys`, after `friction_threshold`:
    ```json
    "run_logs": {"type": "enum", "values": ["committed", "main-checkout"], "default": "committed",
      "description": "Where the run logs live. `committed`: at the root of the checkout a run works in, committed with the work. `main-checkout`: at the main checkout's root, never committed, so a change's runs don't travel in its diff. Read by recording-runs."}
    ```
  - In the `configure/SKILL.md` step 4 table, after the `friction_threshold` row: ``| `run_logs` | `committed` | the repository can't keep the logs in its history (the cost is in recording-runs) |``.
  - In `tests/test_configure.py`, add `"run_logs"` to `KEYS` and to the set in `test_every_key_with_a_reader_names_one`.
  - In `recording-runs/SKILL.md` under `## Rules`, add: ``- `run_logs` in `.claude/resistance-engine.json` chooses the log folder: `committed` (the default) or `main-checkout`.``
- [ ] **Step 3:** run `uv run pytest -q tests/test_configure.py tests/scripts/test_run_logs_setting.py`. Expected: pass. Then `python3 skills/writing-skills/scripts/check-skill.py skills/configure skills/recording-runs`.
- [ ] **Step 4:** commit `feat(#82): run_logs setting (#82 task 1)`.

### Task 2: The log folder

**Tier:** strong. It moves where every log write lands (R1).

**Files:**
- Create: `skills/recording-runs/scripts/log_paths.py`
- Modify: `skills/recording-runs/scripts/review-log.py`
- Test: `tests/scripts/log_support.py` and `tests/scripts/test_log_folder.py` (written in full in the working tree); `tests/scripts/test_review_log_cli.py` and `tests/scripts/test_run_records.py` (fixture import only)

**Callers that move with this task:** the CLI test files gain the isolation fixture (sweep row 1).

**Reviewer looks at:**
- The mode branch in `folder_for`. Mutation: return the checkout root under `main-checkout`. Killed by: `test_main_checkout_writes_to_the_main_root`.
- `checkout_root`. Mutation: use the cwd instead of `--show-toplevel`. Killed by: `test_append_in_a_worktree_subfolder_writes_to_the_worktree_root`.

- Satisfies Spec AC: AC1, AC7 (writes), AC8, AC15. MNC1 and MNC3 re-run.
- Decisions applied: D2, A5, A6.
- **Test retention:** Permanent.

- [ ] **Step 1: RED.** Run `uv run pytest -q tests/scripts/test_log_folder.py`. Expected: `test_append_in_a_worktree_subfolder…`, `test_main_checkout_writes_to_the_main_root` and `test_unknown_mode_warns…` fail. The other six already pass today, because the cwd is the root in their fixtures; they guard the change.
- [ ] **Step 2: GREEN.** `log_paths.py`, standard library only:
  - `git(cwd, *args, timeout=None) -> str | None`: `subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=timeout)`. Returns the stripped stdout on exit 0, else `None`; `OSError` and `TimeoutExpired` also give `None`.
  - `checkout_root(cwd, timeout=None) -> Path | None`: `rev-parse --show-toplevel`.
  - `run_logs_mode(root) -> tuple[str, str | None]`: reads `root/.claude/resistance-engine.json`. A missing, unreadable or non-object file gives `("committed", None)`. A value other than the two names gives `("committed", "review-log: run_logs '<v>' is not committed or main-checkout; using committed")`.
  - `main_checkout_root(root, timeout=None) -> Path | None`: the first stanza's `worktree <path>` from `git worktree list --porcelain`, or `None` when that stanza has a `bare` line.
  - `folder_for(root, timeout=None) -> tuple[Path, str | None]`: under `main-checkout`, `main_checkout_root(root)` (or `root` when that is `None`); otherwise `root`. The warning is returned too.
  - `log_dir(cwd, timeout=None) -> Path`: `folder_for(checkout_root(cwd))[0]`, or `Path(cwd)` outside git.
  - `review-log.py`: `--log` defaults to `None`. When it is `None`, `folder, warning = folder_for(root)`; print `warning` to stderr when set, and use `folder / name`. Import with `sys.path.insert(0, str(Path(__file__).resolve().parent))`, then `from log_paths import …`.
  - The CLI test files: add the fixture import.
- [ ] **Step 3:** run `uv run pytest -q tests/scripts/test_log_folder.py tests/scripts/test_review_log_cli.py tests/scripts/test_run_records.py tests/scripts/test_log_folder_mnc.py`. Expected: pass.
- [ ] **Step 4: REFACTOR**, rerun, then commit `feat(#82): log folder (#82 task 2)`.

### Task 3: The split-log warning

**Tier:** standard. One read and one message.

**Files:** Modify `skills/recording-runs/scripts/review-log.py`. Test: `tests/scripts/test_log_split_warning.py` (written in full).

**Reviewer looks at:**
- The "this log lacks it" filter. Mutation: warn whenever the other log has the item. Killed by: the third assert of `test_split_warning_only_for_lines_this_log_lacks`.

- Satisfies Spec AC: AC20. **Test retention:** Permanent.

- [ ] **Step 1:** run the test. Expected: it fails (no warning).
- [ ] **Step 2: GREEN.** Under `committed` in a linked worktree (`checkout_root != main_checkout_root`), after a successful write, read the other folder's log of the same name. If it has a line with this `item_id` whose exact text the written log lacks, print `review-log: <other path> also holds lines for <item_id> that this worktree's log lacks (#82)` to stderr. One line; the exit code is unchanged.
- [ ] **Step 3:** run the Task 2–3 tests. Expected: pass. Commit `feat(#82): split-log warning (#82 task 3)`.

### Task 4: When `commit` makes no commit

**Tier:** strong. Its guards decide whether git history is written (R11, R2).

**Files:** Modify `review-log.py`, `log_paths.py`. Test: `tests/scripts/test_log_commit_guards.py` (written in full).

**Reviewer looks at:**
- The default-branch check. Mutation: drop it. Killed by: `test_commit_skips_the_default_branch[main]`.
- The operation markers. Mutation: drop `REVERT_HEAD`. Killed by: `test_commit_makes_no_commit_while_an_operation_is_in_progress[revert-…]`.
- The order. Mutation: run the ignored-log check before the default-branch check. Killed by: `test_the_default_branch_check_comes_before_the_ignored_log_refusal`.

- Satisfies Spec AC: AC7 (commit), AC14 (refusal), AC18 (default branch), AC22 (states). **Test retention:** Permanent.

- [ ] **Step 1:** run the file. Expected: every test fails (`invalid choice: 'commit'`).
- [ ] **Step 2: GREEN.** Add the `commit` subparser with `--message` (default `chore(log): run logs`). Then add the checks in this order. Each prints to stdout with the `review-log: ` prefix and exits 0, unless noted.
  1. Outside git: `not a git repository; nothing to commit`. Under `main-checkout`: `run_logs is main-checkout; nothing to commit`.
  2. The default branch. `log_paths.default_branch(root)` returns:
     - the branch `git symbolic-ref -q --short refs/remotes/origin/HEAD` names, without `origin/`;
     - else `main` when `git rev-parse -q --verify refs/heads/main` succeeds;
     - else `master` the same way;
     - else `None`.

     When `git symbolic-ref -q --short HEAD` equals it, print `on the default branch; the logs stay uncommitted and go into the next branch's commit`.
  3. An operation in progress. Check `Path(root) / git(root, "rev-parse", "--git-path", name)` for these markers: `rebase-merge` and `rebase-apply` (rebase), `CHERRY_PICK_HEAD` (cherry-pick), `REVERT_HEAD` (revert), `BISECT_LOG` (bisect) and `MERGE_HEAD` (merge). The first one present gives `a <operation> is in progress; the logs stay uncommitted`.
  4. A detached HEAD. When `git symbolic-ref -q HEAD` fails: `HEAD is detached; the logs stay uncommitted`.
  5. An ignored log. When an untracked log is one `git check-ignore -q -- <log>` reports as ignored, exit 1 with this on stderr: `review-log: <log> is ignored by .gitignore; remove the entry, or set run_logs: main-checkout in .claude/resistance-engine.json`.
- [ ] **Step 3:** run the file. Expected: pass. Commit `feat(#82): commit's guards (#82 task 4)`.

### Task 5: `commit`'s writes: the union lines, the scoped commit and the undo

**Tier:** strong. It writes git history and undoes on failure (R12, R13, R16, R17).

This is one atomic task, an exception to the one-behaviour rule. The undo restores the union edit, and every test of either write observes the commit that follows it. Splitting would leave a task whose tests can't pass.

**Files:** Modify `review-log.py`. Tests: `tests/scripts/test_log_commit_union.py` and `tests/scripts/test_log_commit_scope.py` (written in full).

**Reviewer looks at:**
- The check that `.gitattributes` has no uncommitted changes. Mutation: write the line anyway. Killed by: `test_commit_never_commits_someone_elses_gitattributes_edit`.
- The newline guard. Mutation: drop it. Killed by: `test_a_union_line_goes_on_its_own_line`.
- The pathspec. Mutation: `git commit -m msg` without `-- <paths>`. Killed by: `test_commit_leaves_other_staged_files_out` and `test_commit_on_an_unborn_head`.
- The undo. Mutation: skip `git reset`. Killed by: `test_a_failed_commit_undoes_its_own_steps`.

- Satisfies Spec AC: AC2, AC3, AC4, AC5, AC6, AC14 (adds), AC17, AC18 (unborn), AC22 (failure, untracked file, newline). Decisions: D3, D5, D7 (no push), D11, A1, A2. **Test retention:** Permanent.

- [ ] **Step 1:** run both files. Expected: every test fails at `commit`, which so far stops after Task 4's checks with no commit.
- [ ] **Step 2: GREEN, union lines.** Add a function `union_lines(root, logs) -> tuple[bool, bytes | None]`:
  - Save `before = (root / ".gitattributes").read_bytes()`, or `None` when the file is missing.
  - If `git status --porcelain -- .gitattributes` prints anything, add nothing. Print `review-log: .gitattributes has uncommitted changes; union lines not added` to stderr, and leave the file out of the commit.
  - Otherwise, for each existing log, run `git check-attr merge -- <log>` and act on the value:
    - `unspecified`: append `<log> merge=union\n`. If the file is non-empty and doesn't end in `\n`, add one first.
    - `union`: add nothing.
    - any other value: print `review-log: <log> has merge=<value> in .gitattributes; left as it is` to stderr.
  - Return whether the file changed, and `before`.
- [ ] **Step 3: GREEN, commit and undo.**
  - The paths are the existing logs, plus `.gitattributes` when `union_lines` changed it.
  - If `git status --porcelain -- <paths>` is empty, print `review-log: nothing to commit` and exit 0.
  - Otherwise run `git add -- <paths>`, then `git commit -q -m <message> -- <paths>`. On success, print `review-log: committed the run logs` and exit 0.
  - When either git call fails:
    - restore `.gitattributes` (write `before` back, or unlink the file when `before` is `None`);
    - run `git reset -q -- <paths>`;
    - print git's stderr, plus the undo's stderr if the undo failed;
    - exit 1.
  - Never push.
- [ ] **Step 4:** run every plan-1 test file (`tests/scripts/test_log_*.py` except `test_log_hook_folder.py`, `test_log_gather_folder.py` and `test_log_folder_contract.py`), plus `test_run_logs_setting.py`, `test_review_log_cli.py` and `test_run_records.py`. Expected: pass.
- [ ] **Step 5: REFACTOR** the command into a sequence of small checks, rerun, then commit `feat(#82): commit the logs, union lines, undo on failure (#82 task 5)`.
