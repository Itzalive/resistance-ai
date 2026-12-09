# Commit the run logs with the work: Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The two run logs live in a log folder found by one rule and are committed with the work by `review-log.py commit`, so a change's runs travel with it (#82).

**Architecture:** No architecture model in this repository. A shared module `log_paths.py` in `recording-runs/scripts` finds the log folder and the default branch; `review-log.py` writes there and gains `commit`; `pr-gate-check.py` reads there; `gather.py` keeps a copy that a test holds equal. Skill text, the `configure` schema and `.gitattributes` follow.

**Tech Stack:** Python 3 standard library, git, pytest.

**Spec:** `docs/specs/2026-12-09-82-commit-run-logs.md` — decisions applied: D1–D3, D5–D8, D10 (D9 superseded)

**Open decisions:** none — assumptions: A1 in `## Assumptions`

**Size:** 3 tasks, 3 entry paths counted as one surface (the `review-log.py` CLI; the hook and `gather.py` only change where they read), ~600 lines (reported, not a target)

**Trust boundary:** unchanged — paths and git arguments come from fixed names and the repository's own config; git is called with argument lists

**Risk:** High — lenses: data-integrity, test-integrity, agent-actions

### Risk & Confidence Assessment

**Confidence:** 85% — git behaviour of `commit -- <paths>` on an unborn HEAD and `check-attr` output format are untested here.

**Complexity Risk:** Medium — `commit` combines five conditions (default branch, mode, ignored logs, union lines, nothing to commit) that must apply in order.

**Environmental Risk:** Low — local git only; no network.

**Main failure modes:** R1 (wrong folder), R2 (commit sweeps other content), R5 (tests touching a real checkout).

**Unknown variables:**
- `git commit -- <paths>` on an unborn HEAD (AC18): checked by its test; if git refuses, `commit` falls back to `git commit -m <msg>` with only the logs staged (A1).

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | On an unborn HEAD, `commit` runs `git commit -- <paths>`; if git refuses partial commits there, it commits the index, which then holds only what `commit` staged when nothing else is staged | Low | none (test AC18) | Task 2's unborn-HEAD branch changes |

## Caller and test sweep

| Changed | Caller or test | Moves in |
|---|---|---|
| `review-log.py --log` default (cwd → log folder) | `tests/scripts/test_review_log_cli.py`, `test_run_records.py`, `test_run_record_contract.py` run it in non-git `tmp_path` | Task 1: add `GIT_CEILING_DIRECTORIES` so "outside git" holds |
| `pr-gate-check.py` log location and `head()` exclusions | `tests/scripts/test_pr_gate_check.py` (git-initialised temp repos) | Task 2 |
| `gather.py --runs/--log` default | `tests/scripts/test_retrospective_gather.py` (non-git `tmp_path`) | Task 2: `GIT_CEILING_DIRECTORIES` |
| `configure/schema.json` new key | `tests/test_configure.py` `KEYS`, readers set | Task 3 |
| Skill text | `tests/scripts/test_run_record_contract.py` and other contract tests | Task 3 |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–4, Task 2 items 1–3, Task 3 item 1; full suite (cross-cutting) |

### Task 1: The log folder and `review-log.py commit`

**Tier:** strong — conditional writes to git history and the ordering of `commit`'s checks.

**Files:**
- Create: `skills/recording-runs/scripts/log_paths.py`
- Modify: `skills/recording-runs/scripts/review-log.py`
- Test: `tests/scripts/test_log_folder.py` (new); `tests/scripts/test_review_log_cli.py`, `test_run_records.py`, `test_run_record_contract.py` (env only)

**Callers that move with this task:** the CLI tests' `run`/`record` helpers gain `env` with `GIT_CEILING_DIRECTORIES=<tmp_path parent>`.

**Reviewer looks at:**
- `log_dir` mode branch — mutation: return the checkout root under `main-checkout` — killed by: `test_main_checkout_writes_to_the_main_root`.
- `commit` default-branch check — mutation: drop it — killed by: `test_commit_skips_the_default_branch`.
- `commit` pathspec — mutation: `git commit -m` without `-- <paths>` — killed by: `test_commit_leaves_other_staged_files_out`.
- union line when `.gitattributes` is dirty — mutation: write the line anyway — killed by: `test_commit_never_commits_someone_elses_gitattributes_edit`.

- Satisfies Spec AC: AC1–AC8, AC14, AC15, AC17, AC18, AC20; MNC1, MNC3, MNC4.
- Decisions applied: D1, D2, D3, D6, D7, D8, A5–A9, A12.
- **Test retention:** Permanent.

- [ ] **Step 1: MNC tests first** — run `uv run pytest -q tests/scripts/test_review_log_cli.py tests/scripts/test_run_records.py` on today's code with the new env: they pass (MNC1, MNC4).
- [ ] **Step 2: RED tests** in `tests/scripts/test_log_folder.py`: fixtures build a repo (`git init -b feat`, identity, one commit), a linked worktree (`git worktree add`), and a `main` branch. Tests:
  - `test_append_in_a_worktree_subfolder_writes_to_the_worktree_root` (AC1)
  - `test_commit_then_remove_worktree_keeps_the_records` (AC2: `git show feat2:.run_records.jsonl` after `git worktree remove`)
  - `test_commit_leaves_other_staged_files_out` (AC3)
  - `test_commit_with_nothing_changed_makes_no_commit` (AC4)
  - `test_commit_creates_gitattributes_once`, `test_commit_respects_a_glob_union_line`, `test_commit_warns_on_another_merge_value` (AC5)
  - `test_two_branches_merge_both_lines` (AC6)
  - `test_main_checkout_writes_to_the_main_root` and `test_commit_under_main_checkout_does_nothing` (AC7)
  - `test_unknown_mode_warns_and_commits_mode`, `test_bad_config_means_committed` (AC8)
  - `test_commit_refuses_an_untracked_ignored_log`, `test_commit_adds_untracked_logs` (AC14)
  - `test_main_checkout_in_a_submodule` (AC15)
  - `test_commit_never_commits_someone_elses_gitattributes_edit` (AC17)
  - `test_commit_skips_the_default_branch` (`main`, no origin; and `origin/HEAD` → `trunk`), `test_commit_on_an_unborn_head` (AC18)
  - `test_split_warning_only_for_lines_this_log_lacks` (AC20)
  - `test_explicit_log_path_is_used_as_given` (MNC3)
- [ ] **Step 3:** run `uv run pytest -q tests/scripts/test_log_folder.py` — expected: fail (no `log_paths`, no `commit`).
- [ ] **Step 4: GREEN.** `log_paths.py`: `git(cwd, *args) -> str | None`, `checkout_root(cwd)`, `main_checkout_root(cwd)` (first `worktree` stanza of `git worktree list --porcelain`; `None` if `bare`), `run_logs_mode(root) -> (mode, warning | None)`, `log_dir(cwd) -> Path`, `default_branch(cwd) -> str | None` (`origin/HEAD`, else `main`, else `master`, each when it exists). `review-log.py`: `--log` default `None` → `log_dir(cwd) / name`; the split warning; `commit [--message]` in the spec's rule 3 order.
- [ ] **Step 5:** run the task's tests and the CLI tests — expected: pass.
- [ ] **Step 6: REFACTOR**, rerun, commit.

### Task 2: The readers: `pr-gate-check.py` and `gather.py`

**Tier:** standard — two reader changes and a parity test.

**Files:**
- Modify: `skills/recording-runs/scripts/pr-gate-check.py`, `skills/running-retrospectives/scripts/gather.py`
- Test: `tests/scripts/test_pr_gate_check.py`, `tests/scripts/test_retrospective_gather.py`, `tests/scripts/test_log_folder.py`

**Callers that move with this task:** gather tests' `gather` helper gains `GIT_CEILING_DIRECTORIES`.

**Reviewer looks at:**
- hook reads the log folder — mutation: keep `Path(root) / LOG` — killed by: `test_hook_reads_the_main_checkout_log` (AC9).
- `head()` excludes `.gitattributes` — mutation: drop the exclusion — killed by: `test_a_gitattributes_commit_does_not_stale_the_review` (AC13).
- `gather.py`'s copy — mutation: change its mode branch — killed by: `test_gather_finds_the_same_folder` (AC10).

- Satisfies Spec AC: AC9, AC10, AC13, AC16; MNC2.
- **Test retention:** Permanent.

- [ ] **Step 1: RED:** `test_hook_reads_the_main_checkout_log`, `test_a_gitattributes_commit_does_not_stale_the_review`, `test_hook_imports_log_paths_when_loaded_by_importlib` (AC16), `test_gather_finds_the_same_folder` (parametrised over subfolder, worktree, main-checkout, outside git, bad config).
- [ ] **Step 2:** run them — expected: fail.
- [ ] **Step 3: GREEN.** Hook: `sys.path` insert of its folder, guarded import of `log_dir` (fallback to the root), log at `log_dir(root) / LOG`, `head()` also excludes `.gitattributes`. `gather.py`: a copy of `log_dir` and its helpers; `--runs`/`--log` default `None` → `log_dir(cwd) / name`.
- [ ] **Step 4:** run the hook, gather and folder tests — pass. REFACTOR, commit.

### Task 3: Settings, skill text and `.gitattributes`

**Tier:** standard — docs and config with contract tests.

**Files:**
- Modify: `skills/configure/schema.json`, `skills/configure/SKILL.md` (step 4 table), `skills/recording-runs/SKILL.md`, `skills/ship/SKILL.md`, `skills/running-retrospectives/SKILL.md`, `.gitattributes`
- Test: `tests/test_configure.py`, `tests/scripts/test_log_folder_contract.py` (new)

**Reviewer looks at:**
- `ship` Step 1b names `review-log.py commit` — mutation: delete the sentence — killed by: `test_ship_commits_the_logs_after_the_run_record` (AC12).

- Satisfies Spec AC: AC11, AC12, AC19, AC21.
- **Test retention:** Permanent.

- [ ] **Step 1: RED:** `KEYS` and the readers set gain `run_logs`; `test_check_defaults_run_logs` (AC11); contract tests for AC12 and AC21 (recording-runs: log folder, `run_logs`, `main-checkout` and its cost, `commit` after a run record, no push and survival needs a push, start branch work on its branch; ship: Step 1b `commit`, Step 5 not "go with it", Option 1's refusal rule and the three forbidden commands; running-retrospectives step 7: fresh branch, `review-log.py commit`, union; `.gitattributes` lines; `pr-gate-check.py` docstring names the log folder).
- [ ] **Step 2:** run — fail. **Step 3: GREEN** edits. **Step 4:** run `uv run pytest -q tests/test_configure.py tests/scripts/` — pass; `python3 skills/writing-skills/scripts/check-skill.py skills/recording-runs skills/ship skills/running-retrospectives`. **Step 5:** commit.
