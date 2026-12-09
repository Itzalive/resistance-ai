# Commit the run logs with the work, plan 2 of 2: the readers and the skill text

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The PR/Stop hook and `gather.py` read the log folder that plan 1 writes to. The skills say where the logs live, when they are committed and what to do when a merge refuses over them (#82).

**Architecture:** No architecture model. `pr-gate-check.py` imports `log_paths.folder_for` from its own folder inside its fail-open path. `gather.py` keeps a copy of the rule (it belongs to another skill), held equal by a parity test.

**Tech Stack:** Python 3 standard library, git, pytest.

**Spec:** `docs/specs/2026-12-09-82-commit-run-logs.md`. Decisions applied: D5, D7, D10, D12. **Depends on:** plan 1 (`2026-12-09-82-commit-run-logs.md`), tasks 0–5 committed.

**Open decisions:** none. Assumptions: none beyond plan 1's.

**Size:** 4 tasks, 2 entry paths (the hook, `gather.py`), ~350 lines (reported, not a target)

**Trust boundary:** unchanged

**Conventions:** `AGENTS.md`'s Architecture bullet on `review-log.py` gains "; its `commit` subcommand commits both logs with the work (#82)" in Task 3

**Risk:** High (R1, carried from plan 1). Lenses: data-integrity, test-integrity, availability (the hook).

### Risk & Confidence Assessment

**Confidence:** 90%. Under `committed`, the Stop path makes no new git call, because `folder_for` reads only the config file. That keeps `test_stop_git_calls_time_out_at_5_seconds` at `[5, 5]`.

**Complexity Risk:** Low.

**Environmental Risk:** Low.

**Main failure modes:** R1 (the hook or `gather.py` reads another folder than the writer), R6 (the import fails and the hook errors).

---

## Risk register

| id | Risk | Lens | I×L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A reader looks in another folder than the writer | data-integrity | 3×2 | High (data floor; owner decided at `[SPEC-APPROVED]`) | Task 1 hook tests under `main-checkout` for both PR and Stop; Task 2 parity test over five fixtures |
| R6 | The hook's `log_paths` import fails, so the hook errors or warns falsely | availability | 2×2 | Medium | The import sits inside `warnings()`/`stop_reason()`, both under `main()`'s `except`. `test_hook_without_log_paths_fails_open` copies the script alone and expects empty stdout |
| plan R11 | `stop_reason` adds unbounded git calls and the Stop hook's 15 s budget runs out | availability | 2×3 | Medium | `folder_for(root, timeout=STOP_TIMEOUT)`. Under `committed` there is no git call; under `main-checkout` there is one `worktree list` with the 5 s timeout. `test_stop_git_calls_time_out_at_5_seconds` stays `[5, 5]`, unedited |
| R7 | Leaving `.gitattributes` out of `head()` hides a real `.gitattributes` change | test-integrity | 1×2 | Low | D5 |
| R5 | `gather.py` tests write to a real checkout's log | test-integrity | 2×2 | Medium | Task 2 adds the isolation fixture to `test_retrospective_gather.py` |

## Caller and test sweep

| Changed | Caller or test | Moves in |
|---|---|---|
| `pr-gate-check.py` reads `folder_for(root)` | `tests/scripts/test_pr_gate_check.py`: every test `git init`s its own folder with no config, so the folder is the root as today. `test_stop_git_calls_time_out_at_5_seconds` is unchanged (`[5, 5]`); if it changes, the implementation is wrong | none |
| `head()` also excludes `.gitattributes` | `test_committing_only_the_logs_keeps_the_review_for_head` | none (still true) |
| `gather.py --runs/--log` default | `tests/scripts/test_retrospective_gather.py` runs in a non-git `tmp_path` | Task 2: add `from log_support import isolated  # noqa: F401` |
| step 7 text | `tests/scripts/test_run_record_contract.py::test_the_marker_carries_the_gathers_cutoff` asserts "default branch" and "conflict" in step 7 | none: Task 4's text keeps both words |
| schema description gains a reader | `tests/test_configure.py::test_each_named_reader_reads_the_key_from_the_defaults_file` | Task 3: running-retrospectives names `resistance-engine.json` and `` `run_logs` `` in the same edit |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C3 | 4 | 1–4 | Task 1 items 1–3; Task 2 item; Task 3 item; Task 4 items 1–2; full suite (plan end) |

### Task 1: The hook reads the log folder

**Tier:** strong. It is a fail-open hook that runs at every PR and every turn end.

**Files:** Modify `skills/recording-runs/scripts/pr-gate-check.py`. Test: `tests/scripts/test_log_hook_folder.py` (written in full in the working tree).

**Reviewer looks at:**
- PR path. Mutation: keep `Path(root) / LOG` in `warnings()`. Killed by: `test_hook_reads_the_main_checkout_log`.
- Stop path. Mutation: keep `Path(root) / LOG` in `stop_reason()`. Killed by: `test_stop_reads_the_main_checkout_log`.
- `head()`'s exclusion. Mutation: drop `.gitattributes`. Killed by: `test_a_gitattributes_commit_does_not_stale_the_review`.

- Satisfies Spec AC: AC9, AC13, AC16; MNC2 (re-run); R6; rule 1's unknown-value case (`test_hook_ignores_an_unknown_run_logs`). **Test retention:** Permanent.

- [ ] **Step 1:** run the file. Expected: `test_hook_reads_the_main_checkout_log`, `test_stop_reads_the_main_checkout_log`, `test_a_gitattributes_commit_does_not_stale_the_review` and `test_hook_without_log_paths_fails_open` fail. `test_hook_imports_log_paths_when_loaded_by_importlib` and `test_hook_ignores_an_unknown_run_logs` pass today and guard AC16 and the warning's channel.
- [ ] **Step 2: GREEN.**
  - At module level, add `sys.path.insert(0, str(Path(__file__).resolve().parent))`.
  - Add a helper:
    ```python
    def log_path(root: str, timeout: float | None = None) -> Path:
        from log_paths import folder_for  # inside the fail-open path (R6)
        return folder_for(Path(root), timeout=timeout)[0] / LOG
    ```
  - `warnings()` uses `log_path(root)` and `stop_reason()` uses `log_path(root, STOP_TIMEOUT)`, each in place of `Path(root) / LOG`.
  - `head()` excludes `.gitattributes` as well as `LOGS`: `*(f":(exclude){name}" for name in (*LOGS, ".gitattributes"))`.
  - Docstring: replace "reads `.review_log.jsonl` at the root of the checkout it\nruns in" with "reads `.review_log.jsonl` in the\nlog folder (`log_paths.py`: the checkout's root, or the main checkout's under `run_logs: main-checkout`)", keeping "log folder" on one line.
  - Docstring: replace "last commit that changes\n     anything but the two logs" with "last commit that changes\n     anything but the two logs and `.gitattributes`", re-wrapping to fit.
- [ ] **Step 3:** run `uv run pytest -q tests/scripts/test_log_hook_folder.py tests/scripts/test_pr_gate_check.py tests/scripts/test_log_folder_mnc.py`. Expected: pass, with `test_stop_git_calls_time_out_at_5_seconds` unedited.
- [ ] **Step 4:** commit `feat(#82): the hook reads the log folder (#82 plan 2 task 1)`.

### Task 2: `gather.py` reads the log folder

**Tier:** standard. A copy of plan 1's functions and a parity test.

**Files:** Modify `skills/running-retrospectives/scripts/gather.py`, `tests/scripts/test_retrospective_gather.py` (fixture import). Test: `tests/scripts/test_log_gather_folder.py` (written in full).

**Reviewer looks at:**
- The copy's mode branch. Mutation: return the root under `main-checkout`. Killed by: `test_gather_finds_the_same_folder`.

- Satisfies Spec AC: AC10; MNC3 (re-run). **Test retention:** Permanent.

- [ ] **Step 1:** run the file. Expected: both tests fail (no `log_dir` in `gather.py`, and it reads the cwd).
- [ ] **Step 2: GREEN.**
  - Copy `git`, `checkout_root`, `run_logs_mode`, `main_checkout_root`, `folder_for` and `log_dir` from `log_paths.py` into `gather.py` verbatim, under a comment: `# A copy of recording-runs/scripts/log_paths.py (#82 rule 2); tests/scripts/test_log_gather_folder.py holds them equal.`
  - `--runs` and `--log` default to `None`. When they are `None`, use `log_dir(Path.cwd()) / ".run_records.jsonl"` and `log_dir(Path.cwd()) / ".review_log.jsonl"`.
  - Add the fixture import to `test_retrospective_gather.py`.
- [ ] **Step 3:** run `uv run pytest -q tests/scripts/test_log_gather_folder.py tests/scripts/test_retrospective_gather.py tests/scripts/test_log_folder_mnc.py`. Expected: pass. Commit `feat(#82): gather reads the log folder (#82 plan 2 task 2)`.

### Task 3: recording-runs says where the logs live and when they are committed

**Tier:** standard. Skill text, pinned by contract tests.

**Files:** Modify `skills/recording-runs/SKILL.md`, `AGENTS.md` (one clause), `skills/configure/schema.json` (the description's reader list), `skills/running-retrospectives/SKILL.md` (one reader sentence). Test: `tests/scripts/test_log_folder_contract.py` (written in full), `-k "recording_runs or hook_section or running_retrospectives_reads"`.

**Reviewer looks at:**
- The commit rule. Mutation: delete the `review-log.py" commit` sentence. Killed by: `test_recording_runs_commits_after_a_run_record_and_never_pushes`.

- Satisfies Spec AC: AC12 (recording-runs and its hook section), AC19 (the second reader). **Test retention:** Permanent.

- [ ] **Step 1:** run the selection. Expected: fail.
- [ ] **Step 2: GREEN.** In `recording-runs/SKILL.md`:
  - Opening: replace "appended to\n`.review_log.jsonl` at the repository root, and at the end of every run to append its\nrun record to `.run_records.jsonl`." with "appended to\n`.review_log.jsonl`, and at the end of every run to append its run record to\n`.run_records.jsonl`. Both live in the **log folder**: the root of the checkout the run works in\n(a linked worktree's own root), or the main checkout's root under `run_logs: main-checkout`."
  - Replace "- Run it from the repository root:" with "- Run it from anywhere in the checkout; it finds the log folder itself:".
  - Add a section before `## The checks before a PR opens and at turn end`:
    ```markdown
    ## Where the logs live and how they reach the default branch

    The log folder comes from one rule, in [`scripts/log_paths.py`](scripts/log_paths.py). Under `committed` (the default), every run that writes a run record runs `python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" commit --message "chore(log): <item_id> run logs"` right after it. The logs then ride in the change's own commits and reach the default branch with its merge.

    `commit` never pushes: the logs leave the machine with the branch's push (`ship` Option 2, or the session's completion step). On the default branch it makes no commit and says so; the logs stay on disk for the next branch's commit. So start a branch's runs on that branch: logs written on the default branch stay uncommitted there and can block a later pull or merge.

    `commit` doesn't check for a detached HEAD or a rebase, merge or cherry-pick in progress: before running it, finish or abort such an operation, or switch to the branch the logs belong to. When it exits 1, git's message says why; fix that and run it again, or say so in your final message. Losing a run's log lines this way is accepted.

    The cost of `main-checkout`: the logs are never committed. A change's runs don't travel in its diff, a retrospective of one change can't read them, and a container's logs are lost when it ends.
    ```
  - Hook section: replace "It reads `.review_log.jsonl` at the root of the checkout it runs in (in a worktree, the worktree's own log, #82), so it" with "It reads `.review_log.jsonl` in the log folder, by the same rule as `review-log.py` (under `main-checkout`, a worktree's PR is checked against the main checkout's log), so it". Replace "the branch's last commit that changes anything but the two logs;" with "the branch's last commit that changes anything but the two logs and `.gitattributes`;".
  - In `schema.json`, `run_logs.description`: "Read by recording-runs." → "Read by recording-runs and running-retrospectives."
  - In `running-retrospectives/SKILL.md`, after step 1's code block, indented as a continuation of step 1 (three spaces) so the numbered list stays whole: "`gather.py` reads both logs in the log folder recording-runs describes, which `run_logs` in `.claude/resistance-engine.json` chooses."
- [ ] **Step 3:** run the selection and `tests/test_configure.py`, then `python3 skills/writing-skills/scripts/check-skill.py skills/recording-runs skills/running-retrospectives`. Expected: pass. Commit `docs(#82): recording-runs: the log folder and commit (#82 plan 2 task 3)`.

### Task 4: ship, the retrospective marker and this repository's attributes

**Tier:** standard. Skill text and one config file, pinned by contract tests.

**Files:** Modify `skills/ship/SKILL.md`, `skills/running-retrospectives/SKILL.md` (step 7), `.gitattributes`. Test: `tests/scripts/test_log_folder_contract.py` (the rest of the file).

**Reviewer looks at:**
- Option 1's refusal rule. Mutation: delete the "Never run" sentence. Killed by: `test_a_refused_merge_over_the_logs_stops_and_discards_nothing[ship option 1]`.
- Step 1b. Mutation: delete the commit sentence. Killed by: `test_ship_commits_the_logs_after_the_run_record`.

- Satisfies Spec AC: AC12 (ship, step 7, `.gitattributes`), AC21. **Test retention:** Permanent.

- [ ] **Step 1:** run the file. Expected: the ship, step 7 and attribute tests fail.
- [ ] **Step 2: GREEN.**
  - `ship` Step 1b, after the paragraph that ends "not in a second record.": "Then commit the logs with the work: `python <skills-dir>/recording-runs/scripts/review-log.py commit --message "chore(log): <item_id> run logs"`. It makes no commit, and says why, under `main-checkout` or on the default branch. When it exits 1, git's message says why: fix it and rerun, or say so in your final message (recording-runs)."
  - `ship` Step 5: replace "Before any cleanup, while the logs are still in this working tree (a worktree's logs go\nwith it), load" with "Before any cleanup (Step 1b committed the logs with the work), load".
  - `ship` Option 1, after its code block: "If `git checkout`, `git pull` or `git merge` refuses because it would overwrite `.review_log.jsonl` or `.run_records.jsonl` (logs left uncommitted on the base branch), stop the option. Tell the owner the two ways out: commit them on the default branch, or move them aside and append their lines after the merge. Never run `git checkout -- <logs>`, `git stash drop` or `git clean` on them: each discards records."
  - `running-retrospectives` step 7: replace from "The cut-off is a line count" through "put the incoming lines after them." with: "The cut-off is a line count, so it holds only while the lines above it stay where they are. Run a retrospective across items on a fresh branch from the up-to-date default branch, and commit the marker there with `review-log.py commit` (recording-runs). It then reaches the default branch with that branch's merge, and both logs merge by union (`merge=union` in `.gitattributes`), so a merge no longer conflicts in them. If the checkout or pull of the default branch refuses because it would overwrite the logs, stop and tell the owner the two ways out: commit them on the default branch, or move them aside and append their lines after the merge. Never run `git checkout -- <logs>`, `git stash drop` or `git clean` on them."
  - `.gitattributes`: append `.review_log.jsonl merge=union` and `.run_records.jsonl merge=union`.
- [ ] **Step 3:** run `uv run pytest -q tests/scripts/test_log_folder_contract.py tests/scripts/test_run_record_contract.py`, then `python3 skills/writing-skills/scripts/check-skill.py skills/ship skills/running-retrospectives`. Expected: pass. Commit `docs(#82): ship and step 7 commit the logs; union merges (#82 plan 2 task 4)`.
- [ ] **Step 4: plan end.** Run the full suite (`uv run pytest -q`), then `reviewing-code`, `survivability` and `ship`, as `executing-plans` says, over both plans together.
