# Commit the run logs with the work, plan 1 of 2: the log folder and `review-log.py commit`

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The two run logs live in a log folder found by one rule, and `review-log.py commit` commits them with the work, so a change's runs travel with it (#82). Plan 2 (`2026-12-09-82-commit-run-logs-readers.md`) moves the readers and the skill text.

**Architecture:** No architecture model in this repository. A new module `skills/recording-runs/scripts/log_paths.py` finds the log folder and the default branch; `review-log.py` writes there and gains `commit`. The setting `run_logs` enters `configure/schema.json` first, so `check-defaults.py` accepts it before anything reads it.

**Tech Stack:** Python 3 standard library, git, pytest.

**Spec:** `docs/specs/2026-12-09-82-commit-run-logs.md`. Decisions applied: D1–D3, D5–D8, D10, D12–D14 (D9 and D11 superseded). D12 is the owner's (2026-12-09): `commit` doesn't special-case a detached HEAD, an operation in progress or a failed commit's leftovers; the agent handles them from context.

**Open decisions:** none. Assumptions: A1 and A2 in `## Assumptions`.

**Test drafts:** the RED tests are drafted in full in `docs/plans/2026-12-09-82-tests/`, outside pytest's `testpaths`, so every commit on the branch stays green. Each task's first step moves its own files into `tests/scripts/` with `git mv`, and the task's commit carries them. `tests/scripts/log_support.py` (helpers, no tests) and Task 0's must-not-change file are already in `tests/scripts/`, since both pass today.

**Size:** 6 tasks, 1 entry path (the `review-log.py` CLI), ~650 lines (reported, not a target). The work is split along the spec's own seam, writer then readers (rule 2 against rule 6), because three entry paths (CLI, hook, `gather.py`) would exceed the two-path rule.

**Trust boundary:** unchanged. Paths and git arguments come from fixed names and the repository's own config, and git is called with argument lists.

**Risk:** High (R-RISK: the `RISK.md` path; R1 Medium by spec D14). Lenses: data-integrity, test-integrity, agent-actions.

### Risk & Confidence Assessment

**Confidence:** 85%. Run here: in a submodule, the first `worktree` line names `.git/modules/<name>`, and `git -C <that> rev-parse --show-toplevel` gives the submodule's working tree (git 2.43). Not yet run: `check-attr` output parsing.

**Complexity Risk:** Medium. `commit` applies three checks in a fixed order (Task 4) before its writes (Task 5).

**Environmental Risk:** Low. Local git only, with no network. The tests isolate git from the caller's environment and global config (`log_support.isolated`).

**Main failure modes:** R1 (wrong folder), R2 (sweeping in other staged work).

**Unknown variables:**
- `git check-attr merge -- <path>` output is `<path>: merge: <value>`. Task 5 takes the text after the last `": merge: "`. The paths are the two fixed log names.

---

## Risk register

From the plan-stage `risk-assessor` (opus, 2026-12-09) and the alignment review. Highest first.

| id | Risk | Lens | I×L | Class | Mitigation |
|---|---|---|---|---|---|
| R11 (plan R14) | `commit` on a detached HEAD or mid-operation puts the lines on a commit a later checkout orphans | data-integrity | 2×2 | Medium (accepted, D12) | The agent handles the state from context; `recording-runs` says so (plan 2 Task 3) |
| R1 | Wrong log folder (subfolder, worktree, `main-checkout`, submodule, bare first entry), or one item's log split in two | data-integrity | 2×2 | Medium (spec D14, owner) | Tests in Tasks 2 and 3, the submodule worktree case included; parity test in plan 2 |
| R-RISK | Task 1 edits `skills/configure/**` (`RISK.md`) | core overlay | floor | High | Owner decided at `[SPEC-APPROVED]`. Task 1 is strong tier |
| R12 | A failed `commit` leaves its `.gitattributes` edit and its staging behind | data-integrity | 2×2 | Medium (accepted, D12) | Exit 1 with git's message. Task 5 `test_a_failed_commit_exits_1_with_gits_message` |
| R13 | An untracked `.gitattributes` is committed as if the script wrote it | agent-actions | 2×2 | Medium | Rule 3: `git status --porcelain`. Task 5 `test_an_untracked_gitattributes_is_someone_elses` |
| R15 | Fixtures or the CLI inherit `GIT_*` variables or global config and write to a real checkout | agent-actions / test-integrity | 2×2 | Medium | `log_support.isolated` (autouse) drops every `GIT_*` variable and sets `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CEILING_DIRECTORIES`. The refusing hook sets `core.hooksPath` in its own repository |
| R16 | A union line is joined onto a last line with no newline | data-integrity | 2×2 | Medium | Rule 3. Task 5 `test_a_union_line_goes_on_its_own_line` |
| R17 | An index fallback on an unborn HEAD sweeps in other staged files | agent-actions | 2×2 | Medium | Rule 3: no fallback. Task 5 `test_commit_on_an_unborn_head` stages another file |
| R2 | `commit` sweeps in other staged work, or commits on the default branch | agent-actions | 2×2 | Medium | AC3, AC17 and AC18 tests (Tasks 4–5) |
| R3, R4, R8, R9, R10 | From the spec: union reorder, commit failure, ignored logs, container loss, dirty logs on the default branch | data-integrity | 2×2 / 2×3 | Medium | Spec mitigations. AC14 in Task 4; AC21 text in plan 2 |
| R5 | The existing CLI tests write to a real checkout's log | test-integrity | 2×2 | Medium | Task 2 adds the isolation fixture to `test_review_log_cli.py` and `test_run_records.py` |

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | On an unborn HEAD, `git add -- <paths>` then `git commit -m <msg> -- <paths>` commits only those paths and leaves other staged files staged. There is no fallback (rule 3) | Low | Checked on git 2.43 by the alignment auditor and the spec auditor | If git refuses, `commit` exits 1 with git's message (rule 3) and Task 5's unborn test fails; nothing else changes |
| A2 | Union lines are written only for the logs that exist when `commit` runs (rule 3's "for each log" read as each log it will commit) | Low | `test_a_union_line_goes_on_its_own_line` and `test_commit_leaves_other_staged_files_out` expect one line when one log exists | The second log's line is added the first time that log is committed. To always write both lines, change `union_lines`' loop |

## Caller and test sweep

| Changed | Caller or test | Moves in |
|---|---|---|
| `review-log.py --log` default (cwd → log folder) | `tests/scripts/test_review_log_cli.py`, `tests/scripts/test_run_records.py` run the CLI in a non-git `tmp_path` | Task 2: each file adds `from log_support import isolated  # noqa: F401`, the autouse isolation fixture. No assertion changes |
| `configure/schema.json` new key | `tests/test_configure.py::KEYS`; the expected set in `test_every_key_with_a_reader_names_one`; `test_each_named_reader_reads_the_key_from_the_defaults_file` | Task 1: both sets gain `"run_logs"`. The description names recording-runs as its reader, and recording-runs names `resistance-engine.json` and `` `run_logs` ``. Plan 2 Task 3 adds running-retrospectives to the description with its text |
| `review-log.py` new subcommand | none: no test lists the subcommands | — |
| Log file locations | `evals/*/graders/*.md` read `.review_log.jsonl` and `.run_records.jsonl` at the root of the eval's checkout | none: an eval runs in a root checkout with no config, where the log folder is that root, as today |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 0–3 | Task 1 item; Task 2 items 1–2; Task 3 item |
| C2 | 5 | 4–5 | Task 4 items 1–2; Task 5 items 1–3; full suite (cross-cutting: every `commit` path) |

### Task 0: Must-not-change tests

**Tier:** standard. Tests only, with no production code.

**Files:**
- `tests/scripts/test_log_folder_mnc.py`, already on the branch (806115f), since it passes today

- Satisfies Spec: MNC1–MNC4.
- **Test retention:** Permanent.

- [ ] **Step 1:** run `uv run pytest -q tests/scripts/test_log_folder_mnc.py` on today's code. Expected: 8 passed.
- [ ] **Step 2: stop rule.** If any test fails, stop. Fix the test only if it misreads today's behaviour, and say so in the commit. A real difference is a spec question: a High one (MNC1, MNC3: data) amends the spec, and a Low or Medium one becomes an `## Assumptions` row.
- [ ] **Step 3:** commit only if Step 2 changed a test: `test(#82): must-not-change tests (#82 task 0)`.

### Task 1: The `run_logs` setting

**Tier:** strong. It touches `skills/configure/**` (RISK.md).

This is one atomic task across three core files: `test_each_named_reader_reads_the_key_from_the_defaults_file` fails unless the schema key and the reader text that names it (`recording-runs/SKILL.md`) land in the same commit, and `configure/SKILL.md`'s table must list every key.

**Files:**
- Modify: `skills/configure/schema.json`, `skills/configure/SKILL.md` (step 4 table), `skills/recording-runs/SKILL.md` (one rule naming the setting), `tests/test_configure.py`
- Test: `tests/scripts/test_run_logs_setting.py` (drafted in `docs/plans/2026-12-09-82-tests/`)

**Reviewer looks at:**
- The schema default. Mutation: `"default": "main-checkout"`. Killed by: `test_check_defaults_reads_run_logs[main-checkout-0-OK]`.

- Satisfies Spec AC: AC11, AC19 (the recording-runs half).
- **Test retention:** Permanent.

- [ ] **Step 1: RED.** `git mv docs/plans/2026-12-09-82-tests/test_run_logs_setting.py tests/scripts/`, then run `uv run pytest -q tests/scripts/test_run_logs_setting.py`. Expected: every test fails (`KeyError: 'run_logs'`, unknown key, no row, no rule).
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
- Test: `tests/scripts/log_support.py` and `tests/scripts/test_log_folder.py` (drafted in `docs/plans/2026-12-09-82-tests/`); `tests/scripts/test_review_log_cli.py` and `tests/scripts/test_run_records.py` (fixture import only)

**Callers that move with this task:** the CLI test files gain the isolation fixture (sweep row 1).

**Reviewer looks at:**
- The mode branch in `folder_for`. Mutation: return the checkout root under `main-checkout`. Killed by: `test_main_checkout_writes_to_the_main_root`.
- `checkout_root`. Mutation: use the cwd instead of `--show-toplevel`. Killed by: `test_append_in_a_worktree_subfolder_writes_to_the_worktree_root`.

- Satisfies Spec AC: AC1, AC7 (writes), AC8, AC15. MNC1 and MNC3 re-run.
- Decisions applied: D2, A5, A6.
- **Test retention:** Permanent.

- [ ] **Step 1: RED.** `git mv docs/plans/2026-12-09-82-tests/test_log_folder.py tests/scripts/`, then run `uv run pytest -q tests/scripts/test_log_folder.py`. Expected: `test_append_in_a_worktree_subfolder…`, `test_main_checkout_writes_to_the_main_root`, `test_unknown_mode_warns…` and `test_main_checkout_in_a_submodule` (its linked-worktree half) fail. The other five already pass today, because the cwd is the root in their fixtures; they guard the change.
- [ ] **Step 2: GREEN.** `log_paths.py`, standard library only:
  - `git(cwd, *args, timeout=None) -> str | None`: `subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=timeout)`. Returns the stripped stdout on exit 0, else `None`; `OSError` and `TimeoutExpired` also give `None`.
  - `checkout_root(cwd, timeout=None) -> Path | None`: `rev-parse --show-toplevel`.
  - `run_logs_mode(root) -> tuple[str, str | None]`: reads `root/.claude/resistance-engine.json`. A missing, unreadable or non-object file gives `("committed", None)`. A value other than the two names gives `("committed", "review-log: run_logs '<v>' is not committed or main-checkout; using committed")`.
  - `main_checkout_root(root, timeout=None) -> Path | None`: the first stanza's `worktree <path>` from `git worktree list --porcelain`, resolved with `git(<path>, "rev-parse", "--show-toplevel", timeout=timeout)` (spec D13: in a submodule that path is the git directory). `None` when that stanza has a `bare` line or the resolve fails. Both git calls take `timeout`.
  - `folder_for(root, timeout=None) -> tuple[Path, str | None]`: under `main-checkout`, `main_checkout_root(root, timeout)` (or `root` when that is `None`); otherwise `root`. The warning is returned too.
  - `log_dir(cwd, timeout=None) -> Path`: `folder_for(checkout_root(cwd, timeout), timeout)[0]`, or `Path(cwd)` outside git.
  - `review-log.py`: `--log` defaults to `None`. When it is `None`, `folder, warning = folder_for(root)`; print `warning` to stderr when set, and use `folder / name`. Import with `sys.path.insert(0, str(Path(__file__).resolve().parent))`, then `from log_paths import …`.
  - The CLI test files: add the fixture import.
- [ ] **Step 3:** run `uv run pytest -q tests/scripts/test_log_folder.py tests/scripts/test_review_log_cli.py tests/scripts/test_run_records.py tests/scripts/test_log_folder_mnc.py`. Expected: pass.
- [ ] **Step 4: REFACTOR**, rerun, then commit `feat(#82): log folder (#82 task 2)`.

### Task 3: The split-log warning

**Tier:** standard. One read and one message.

**Files:** Modify `skills/recording-runs/scripts/review-log.py`. Test: `tests/scripts/test_log_split_warning.py` (drafted in `docs/plans/2026-12-09-82-tests/`).

**Reviewer looks at:**
- The "this log lacks it" filter. Mutation: warn whenever the other log has the item. Killed by: the third assert of `test_split_warning_only_for_lines_this_log_lacks`.

- Satisfies Spec AC: AC20. **Test retention:** Permanent.

- [ ] **Step 1:** `git mv` the draft into `tests/scripts/` and run it. Expected: it fails (no warning).
- [ ] **Step 2: GREEN.** In a linked worktree (`checkout_root != main_checkout_root`), after a successful write, read the log of the same name in the folder not written to (the main checkout's under `committed`, the worktree's own under `main-checkout`; code review round 1 found the plan had narrowed spec rule 1 to `committed` only). If it has a line with this `item_id` whose text, after `rstrip()`, matches no `rstrip()`ed line of the written log (spec rule 1; the test's shared line ends in ` \r` in one log only), print `review-log: <other path> also holds lines for <item_id> that <written path> lacks (#82)` to stderr. One line; the exit code is unchanged.
- [ ] **Step 3:** run the Task 2–3 tests. Expected: pass. Commit `feat(#82): split-log warning (#82 task 3)`.

### Task 4: When `commit` makes no commit

**Tier:** strong. Its guards decide whether git history is written (R2).

**Files:** Modify `review-log.py`, `log_paths.py`. Test: `tests/scripts/test_log_commit_guards.py` (drafted in `docs/plans/2026-12-09-82-tests/`).

**Reviewer looks at:**
- The default-branch check. Mutation: drop it. Killed by: `test_commit_skips_the_default_branch[main]`.
- The order. Mutation: run the ignored-log check before the default-branch check. Killed by: `test_the_default_branch_check_comes_before_the_ignored_log_refusal`.

- Satisfies Spec AC: AC7 (commit), AC14 (refusal), AC18 (default branch). **Test retention:** Permanent.

- [ ] **Step 1:** `git mv` the draft into `tests/scripts/` and run it. Expected: every test fails (`invalid choice: 'commit'`).
- [ ] **Step 2: GREEN.** Add the `commit` subparser with `--message` (default `chore(log): run logs`). Then add the checks in this order. Each prints to stdout with the `review-log: ` prefix and exits 0, unless noted.
  1. Outside git: `not a git repository; nothing to commit`. Under `main-checkout`: `run_logs is main-checkout; nothing to commit`.
  2. The default branch. `log_paths.default_branch(root)` returns:
     - the branch `git symbolic-ref -q --short refs/remotes/origin/HEAD` names, without `origin/`;
     - else `main` when `git rev-parse -q --verify refs/heads/main` succeeds;
     - else `master` the same way;
     - else `None`.

     When `git symbolic-ref -q --short HEAD` equals it, print `on the default branch; the logs stay uncommitted and go into the next branch's commit`.
  3. An ignored log. When a log that exists and is untracked is one `git check-ignore -q -- <log>` reports as ignored (a log not yet written is skipped, not refused), exit 1 with this on stderr: `review-log: <log> is ignored by .gitignore; remove the entry, or set run_logs: main-checkout in .claude/resistance-engine.json`.
  4. When all three checks pass, Task 4's `commit` exits 0 with no output; Task 5 replaces that stub with the writes.
- [ ] **Step 3:** run the file. Expected: pass. Commit `feat(#82): commit's guards (#82 task 4)`.

### Task 5: `commit`'s writes: the union lines and the scoped commit

**Tier:** strong. It writes git history (R13, R16, R17).

This is one atomic task, an exception to the one-behaviour rule: every test of either write observes the commit that follows it. Splitting would leave a task whose tests can't pass.

**Files:** Modify `review-log.py`. Tests: `tests/scripts/test_log_commit_union.py` and `tests/scripts/test_log_commit_scope.py` (drafted in `docs/plans/2026-12-09-82-tests/`).

**Reviewer looks at:**
- The check that `.gitattributes` has no uncommitted changes. Mutation: write the line anyway, or detect only an untracked file. Killed by: `test_commit_never_commits_someone_elses_gitattributes_edit[unstaged]` and `[staged]` (a tracked `.gitattributes` with an edit, AC17).
- The newline guard. Mutation: drop it. Killed by: `test_a_union_line_goes_on_its_own_line`.
- The pathspec. Mutation: `git commit -m msg` without `-- <paths>`. Killed by: `test_commit_leaves_other_staged_files_out` and `test_commit_on_an_unborn_head`.
- The exit code on failure. Mutation: return 0 when `git commit` fails. Killed by: `test_a_failed_commit_exits_1_with_gits_message`.

- Satisfies Spec AC: AC2, AC3, AC4, AC5, AC6, AC14 (adds), AC17, AC18 (unborn), AC22. Decisions: D3, D5, D7 (no push), D12, A1, A2. **Test retention:** Permanent.

- [ ] **Step 1:** `git mv` both drafts into `tests/scripts/` and run them. Expected: every test that asserts a commit or a union line fails against Task 4's stub (exit 0, no output). A test that asserts only that nothing is added, such as `test_commit_respects_a_glob_union_line`, may already pass: list each one that passes in the commit message, and check that the Reviewer item above still has a test that fails without its control.
- [ ] **Step 2: GREEN, union lines.** Add a function `union_lines(root, logs) -> tuple[bool, bytes | None]`:
  - Save `before = (root / ".gitattributes").read_bytes()`, or `None` when the file is missing.
  - If `git status --porcelain -- .gitattributes` prints anything, add nothing. Print `review-log: .gitattributes has uncommitted changes; union lines not added` to stderr, and leave the file out of the commit.
  - Otherwise, for each existing log, run `git check-attr merge -- <log>` and act on the value:
    - `unspecified`: append `<log> merge=union\n`. If the file is non-empty and doesn't end in `\n`, add one first.
    - `union`: add nothing.
    - any other value: print `review-log: <log> has merge=<value> in .gitattributes; left as it is` to stderr.
  - Return whether the file changed, and `before`.
- [ ] **Step 3: GREEN, the commit.**
  - The paths are the existing logs, plus `.gitattributes` when `union_lines` changed it.
  - If `git status --porcelain -- <paths>` is empty, print `review-log: nothing to commit` and exit 0.
  - Otherwise run `git add -- <paths>`, then `git commit -q -m <message> -- <paths>`. On success, print `review-log: committed the run logs` and exit 0.
  - When either git call fails, print git's stderr and exit 1. Nothing is undone; the agent handles it (D12).
  - Never push.
- [ ] **Step 4:** run every `tests/scripts/test_log_*.py` (only plan 1's have moved in so far), plus `test_run_logs_setting.py`, `test_review_log_cli.py` and `test_run_records.py`. Expected: pass.
- [ ] **Step 5: REFACTOR** the command into a sequence of small checks, rerun, then commit `feat(#82): commit the logs with union lines (#82 task 5)`.
