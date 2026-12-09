# Commit the run logs with the work (#82)

Triage: Work item. Risk: High (`RISK.md`: `skills/configure/**`, for the new `schema.json` key; data floor: the logs' write path moves, Medium only if the owner signs D14). Lenses: data-integrity, test-integrity, agent-actions.
Status: `APPROVED - INDEPENDENT AUDIT` (round 4, 2026-12-09); `[SPEC-APPROVED]` by the owner, 2026-12-09. Amended: D11 (plan-stage risks), superseded by D12 (owner, 2026-12-09: the agent handles git states from context; losing log lines is accepted); D13 (plan alignment: the `main-checkout` folder in a submodule) and D14 (R1's class, the owner's call), both wait for sign-off. The owner approved the assumptions surface (D4) and decided D7, D8, D9 and D10 during review. Self-review took five rounds and the audit four; each round's findings are in `.review_log.jsonl`.

## 1. Main body

**Why.** `.review_log.jsonl` and `.run_records.jsonl` are written at the root of the checkout a run works in. Removing
a worktree (`ship` Step 6) or the end of a cloud container deletes them, so a later retrospective can't see the runs.
The retrospectives (#80, #93, #132) read a change's runs from the log lines that change added, so the logs must travel
with the change (D1). Committing them makes them survive a worktree's removal. They survive a container's end once
the branch is pushed, which the run endings that push already do (D7).

**What starts it.** Any call to `review-log.py` (`append`, `run-record`, and the new `commit`), the `pr-gate-check.py`
hook, and `gather.py`. Each first works out the **log folder**; nothing else in the plugin opens the logs (A2).

**Rules.**

1. **The log folder** (A6). With no explicit `--log`/`--runs`, the scripts read and write both logs in:
   - the checkout root, `git rev-parse --show-toplevel` from the cwd, when `run_logs` is unset or `committed` (D1);
   - the main checkout's root when `run_logs` is `main-checkout` (D2, D13): take the path on the first `worktree`
     line of `git worktree list --porcelain` (the main worktree; on git before 2.31 `--git-common-dir` can't find
     it), then resolve it with `git -C <path> rev-parse --show-toplevel`, because in a submodule that line names the
     git directory under the superproject's `.git/modules`, not the working tree. When the entry is marked `bare`, or
     the resolve fails, the folder is the checkout root;
   - the cwd only when `--show-toplevel` fails, that is outside a git repository (today's behaviour there).

   `run_logs` is read from `.claude/resistance-engine.json` at the checkout root (A4). A missing, unreadable or
   malformed file, or a value outside the enum, means `committed`; `review-log.py` prints a one-line warning for a
   value outside the enum, the hook stays silent. An explicit `--log`/`--runs` path is used as given, relative to the
   cwd, as today. The config is read from the checkout the script runs in, so a branch made before the owner changes
   `run_logs` keeps the value it was made with until it merges the change. To catch an item split that way, when the
   checkout root and the main checkout's root differ (a linked worktree), `append` and `run-record` print a one-line
   warning if the folder they don't write to holds a line for the same `item_id` that their own log doesn't (lines compared as text after trailing whitespace is stripped), so merged history both logs share doesn't trigger it (R1).
2. **One rule, two copies.** The rule lives in `skills/recording-runs/scripts/log_paths.py` (`log_dir(cwd) -> Path`),
   imported by `review-log.py` and `pr-gate-check.py`. `gather.py` is in another skill and keeps a copy of the
   function; a test runs both on the same fixtures and requires the same answer.
3. **`review-log.py commit`** (A7) stages and commits both logs. It always works on the log folder; it takes no
   path option. Its checks run in this order: outside git or `main-checkout`, the default branch, ignored logs, the
   union lines, then staging and the commit.
   - Under `main-checkout`, or outside git, it prints `review-log: run_logs is main-checkout; nothing to commit` (or
     `not a git repository`) and exits 0.
   - Next, on the default branch (the branch `origin/HEAD` names, else `main` when it exists, else `master` when it exists) it
     makes no commit, prints `review-log: on the default branch; the logs stay uncommitted and go into the next branch's
     commit`, and exits 0 (D8). This check comes before every check but the `main-checkout`/outside-git one, so a repository that
     ignores the logs is not refused on its default branch.
     With no commit yet (an unborn `HEAD`), it commits as below: the first commit holds
     the logs.
   - Then, if either log exists, is untracked and `git check-ignore` reports it as ignored, it exits 1 naming `.gitignore` and
     saying to remove the entry or set `run_logs: main-checkout` (D6). It never forces an ignored file in.
   - **The union lines** (A9, D3). For each log, `git check-attr merge -- <log>` gives its `merge` attribute. When it
     is `union` (set by any line, a glob such as `*.jsonl` included), nothing is added. When it is `unspecified`, the
     line `<log> merge=union` is appended to `.gitattributes`, which is created if missing. When it is set to anything
     else, it is the owner's choice: nothing is added, and a one-line warning names the value. A non-empty file that
     doesn't end in a newline gets one before the appended line. When `.gitattributes`
     differs from `HEAD` before `commit` touches it (`git status --porcelain -- .gitattributes` lists it, an untracked
     file included: an uncommitted edit of someone's), nothing is added, a one-line
     warning says so, and `.gitattributes` is left out of the commit: the script never commits content it didn't
     write.
   - It then runs `git add -- <paths>` and `git commit -m <message> -- <paths>`, with only the logs that exist and
     `.gitattributes` when it changed, so nothing else staged goes in and an untracked log is added. When none of
     those paths differ from `HEAD`, it commits nothing and exits 0 with `nothing to commit`.
   - `--message` defaults to `chore(log): run logs`; skills pass `chore(log): <item_id> run logs`.
   - A failed `git add` or `git commit` (a hook refused it, no identity) exits 1 with git's message; the logs stay on disk, and the run says so in its final message.
     On an unborn `HEAD` it never commits the index as a fallback.
   - **What the script leaves to the agent** (D12). A detached `HEAD`, a rebase, merge or cherry-pick in progress, and
     a failed commit's leftovers (its `.gitattributes` edit, the staged logs) are not special-cased: git's own message
     or state is plain, and the agent running the step knows the context. `recording-runs` says to finish or abort such
     an operation, or commit the logs on the branch they belong to, before running `commit`. Losing a run's log lines
     this way is accepted (D12).
4. **Who commits** (A8). Every run that writes a run record runs `review-log.py commit` right after it
   (`recording-runs`, "Run record"). `ship` Step 1b says so where it writes the record, so the change's own commits
   hold its logs before any merge, PR or cleanup. A review entry alone is not committed at once; it is committed with
   the run's record. `commit` never pushes (D7): the logs leave the machine with the branch, when `ship` Option 2 or
   the session's own completion step pushes it. `recording-runs` says the logs survive a container only once the
   branch is pushed; whether and when to push follows the repository's own instructions. On the default branch it commits nothing (D8, rule 3).
5. **Merges** (D3). `.gitattributes` gives both logs `merge=union`: each line stands alone, so two branches that both
   appended merge with both sides' lines and no conflict. This repository gets the two lines in this change.
6. **The hook** reads the log from the log folder (rule 1), so under `main-checkout` a worktree's PR is checked
   against the main checkout's log. "The branch's last commit that changes anything but the two logs" now also
   leaves out `.gitattributes` (D5), so the commit in rule 3 that adds the union lines doesn't make a review look
   stale. Its other behaviour is unchanged (MNC2).
7. **Opting out** (D2). `recording-runs` and the `configure` schema say what `main-checkout` costs: the logs are not
   in the change's commits, so the retrospectives can't read a change's runs from its diff, and a container's logs
   still end with it.

8. **Prose readers.** `recording-runs` defines the log folder, and says that wherever a skill names
   `.review_log.jsonl` or `.run_records.jsonl` it means the file in the log folder. `ship` ("Before you start"),
   `executing-plans` (plan end), `survivability` and `specifying-work-items/references/audit.md` name the files
   without a location and need no other change. The passages that state the old location are reworded to the log
   folder: `recording-runs`' opening ("at the repository root"), its "Run it from the repository root" (the CLI now
   finds the folder itself), its hook section ("at the root of the checkout it runs in (in a worktree, the
   worktree's own log, #82)"), and `ship` Step 5 ("while the logs are still in this working tree (a worktree's logs
   go with it)"). `running-retrospectives` step 7's sentence on resolving a log conflict by hand becomes "With
   `merge=union` (#82) the logs merge without conflicts"; and, since `commit` makes no commit on the default branch
   (D8), its rule becomes: run a retrospective across items on a fresh branch from the up-to-date default branch, and
   commit the marker there with `review-log.py commit` (A10).
9. **The `configure` schema and its readers.** `schema.json` gains `run_logs` (enum, default `committed`, with the
   cost of `main-checkout` in its description and "Read by recording-runs (review-log.py, pr-gate-check.py) and
   running-retrospectives (gather.py)"). `configure` step 4's key table gains a row. `tests/test_configure.py`'s
   `KEYS` gains the key, and its readers test requires `recording-runs/SKILL.md` and
   `running-retrospectives/SKILL.md` to name `.claude/resistance-engine.json` and `` `run_logs` ``.

10. **Merging into the default branch with dirty logs** (D10, superseding D9). Because of D8, a run on the default
    branch leaves the logs uncommitted in that checkout (modified, or untracked in a repository that has never
    committed them), and `git checkout <base-branch>`, `git pull` or `git merge` into it then refuses ("would be overwritten"). The plugin doesn't
    work around it. `ship` Option 1, and `running-retrospectives` step 7 when it updates the default branch, say that
    when the checkout, pull or merge refuses over the two logs, it stops and tells the
    owner to either commit the logs on the default branch themselves or move them aside and append their lines after
    the merge. It never runs `git checkout -- <logs>`, `git stash drop` or `git clean` on them. `recording-runs` says
    that runs for work meant for a branch start on that branch, so the default branch's logs stay clean.

**What it owns.** Where the logs live and how they get into commits. Not what the retrospectives read from them
(#80, #93, #132), and not the line-count `cutoff` marker, which #132 replaces (A10).

**Main risks.** A wrong log folder drops records or splits one item's log in two (R1). `commit` sweeping other
staged files into a log commit (R2). Union merges reordering lines that the `cutoff` counts (R3).

## 2. Assumptions surface

The owner's decision (#82, 2026-12-08) is D1–D3. The surface below was approved on 2026-12-09.

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | The `.gitignore` entries are already gone: `.gitignore` names neither log, and both are tracked. Nothing to remove | VERIFIED | Low | `.gitignore`; `git ls-files` lists both | none needed |
| A2 | Every writer goes through `review-log.py` (`append`, `run-record`); the script readers are `pr-gate-check.py` (checkout root via `rev-parse --show-toplevel`) and `gather.py` (paths relative to the cwd). Skills also tell the model to read them (`ship`, `executing-plans`, `survivability`, `specifying-work-items/references/audit.md`, `planning-features` and `specifying-features` standards), by file name only | VERIFIED | Low | `grep -rn review_log skills hooks` | revert |
| A3 | Today `review-log.py` writes to `--log`, default `.review_log.jsonl` relative to the cwd; the skill says to run it from the repository root. In a worktree that is the worktree's root, which `git worktree remove` deletes | VERIFIED | Low | `review-log.py` `parser()`; `ship` Steps 5–6 | revert |
| A4 | `.claude/resistance-engine.json` lives at the checkout root, and its keys must be in `configure/schema.json` (`check-defaults.py` rejects unknown keys and values equal to the default) | VERIFIED | Low | `check-defaults.py` `check_object`, `check_value` | revert |

**Applied unless you object** (approved with the surface, 2026-12-09):

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A5 | The setting is `run_logs`, an enum: `committed` (default) or `main-checkout` | UNVERIFIED | Medium | `schema.json` enum type | rename in `schema.json` and `log_paths.py` |
| A6 | One rule finds the log folder (rule 1), shared by the three scripts (rule 2) | UNVERIFIED | Medium | `gather.py` `LAYER_OF` precedent | revert |
| A7 | Staging is a script step (`review-log.py commit`), not prose: a model told "stage both files" can sweep in other files or forget one | UNVERIFIED | Medium | `configure` step 7 keeps logs out of the proposal commit by hand | revert |
| A8 | Every run that writes a run record commits the logs (rule 4), not only `ship`: a `design` run that stops for approval otherwise leaves its audit entries uncommitted | UNVERIFIED | Medium | `design` "Throughout"; `recording-runs` "Run record" | narrow the rule to `ship` |
| A9 | `commit` adds the `merge=union` lines to `.gitattributes` when missing, so other repositories get union merges without `configure` | UNVERIFIED | Medium | none (new behaviour) | drop the step; `configure` proposes the lines |
| A10 | Union merges keep ours first. Merging the default branch into a feature branch puts the branch's lines first, which moves the line numbers `cutoff` counts on. Accepted: #80 reads a change's lines from its diff and #132 replaces the marker; until then `running-retrospectives` runs across items on a fresh branch from the up-to-date default branch (rule 8) | VERIFIED | Medium | `gather.py` docstring; `running-retrospectives` step 7 | revert the `.gitattributes` lines |
| A12 | `commit` refuses an untracked ignored log rather than forcing it in | UNVERIFIED | Medium | none | switch to `git add -f` |
| A11 | Option 4 (discard) loses the branch's logs with the branch, as today | VERIFIED | Low | `ship` Option 4 | revisit in #80 |

## 3. Risk

**Class:** High, by the `RISK.md` floor (`skills/configure/schema.json`) and the data floor (the write path of both
logs moves, R1). D14 asks the owner to class R1 Medium; until they sign it, R1 stays High. **Lenses:** data-integrity, test-integrity, agent-actions. No security, privacy or AI-and-model finding,
so no threat model: no new input reaches a shell (git is called with an argument list), and nothing leaves the machine.

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The log folder is wrong (a subdirectory cwd, a worktree, `main-checkout`), so records land where the readers don't look, or one item's log splits in two (a branch made before `run_logs` changed) | data-integrity | 3×2 | High (data floor); Medium (2×2) if the owner signs D14 | Rule 1 resolved by one function; tests for a subdirectory cwd, a worktree, `main-checkout` from a worktree, outside git, and a bad config; the parity test for `gather.py`'s copy; the split warning (rule 1, AC20). |
| R11 | `commit` on a detached `HEAD` or mid-operation puts the log lines on a commit that a later checkout orphans | data-integrity | 2×2 | Medium (accepted, D12: losing log lines isn't data the owner needs protected) | The agent handles the state from context; `recording-runs` says so |
| R12 | A failed `commit` leaves its `.gitattributes` edit and the staged logs behind | data-integrity | 2×2 | Medium (accepted, D12) | Exit 1 with git's message; the agent cleans up from context |
| R2 | `commit` puts other staged work, or someone's uncommitted `.gitattributes` edit, into a log commit, or commits on the default branch | agent-actions | 2×2 | Medium | `git commit -- <paths>` with only the log paths, and `.gitattributes` only when the script wrote its only change; nothing on the default branch (D8); AC3, AC17, AC18 |
| R3 | Union merges reorder lines when the default branch is merged into a branch, moving `cutoff` line numbers | data-integrity | 2×2 | Medium | A10; `running-retrospectives` step 7 runs on a fresh branch from the up-to-date default branch (rule 8); #132 replaces the marker |
| R4 | `commit` fails (pre-commit hook, no git identity) and the run ends with uncommitted logs | data-integrity | 2×2 | Medium | Exit 1 with git's message; the logs stay on disk; the skills say to report it in the final message |
| R5 | Existing tests that run `review-log.py` in a temp folder outside git change behaviour, or, with `TMPDIR` inside a checkout, append to that checkout's real log | test-integrity | 2×2 | Medium | Outside git the folder is the cwd, as today (MNC1); the CLI and `gather.py` tests set `GIT_CEILING_DIRECTORIES` to their temp folder's parent (the `pr-gate-check` tests `git init` their own folders and need nothing) so "outside git" holds wherever `TMPDIR` is |
| R10 | Dirty logs on the default branch block `git merge`/`git pull` there (D8), including untracked logs on first adoption | data-integrity | 2×3 | Medium | D10 (owner accepts it): `ship` Option 1 names the refusal and the two ways out, and never discards the logs; `recording-runs` says to start branch work on its branch; AC21 |
| R9 | The logs of a run that ends in a container without a push are lost, as today | data-integrity | 2×2 | Medium | D7: `recording-runs` says the logs leave with the branch's push; automatic push is future work |
| R6 | The hook's import of `log_paths` fails when it is loaded another way (tests load it with `importlib`) and the hook errors | availability | 2×2 | Medium | The script puts its own folder on `sys.path` before the import; the import sits inside the fail-open path (MNC2); AC16 |
| R7 | Leaving `.gitattributes` out of the hook's "last commit" lets a real `.gitattributes` change after review pass unwarned | test-integrity | 1×2 | Low | D5; the code reviewer still sees the diff; the hook is advisory |
| R8 | A user repository that ignores the logs fails `commit` on every run | data-integrity | 2×2 | Medium | D6: a clear exit-1 message naming both ways out; AC14 |

## 4. Acceptance criteria

- **AC1.** **Given** a repository with a linked worktree, **when** `review-log.py append` runs in the worktree's
  `sub/` folder with no `--log`, **then** the entry is in `<worktree>/.review_log.jsonl`, and none is created in
  `sub/` or the main checkout.
- **AC2.** **Given** that worktree after `run-record` and `review-log.py commit --message "chore(log): x run logs"`,
  **when** the worktree is removed with `git worktree remove`, **then** `git show <branch>:.run_records.jsonl` and
  `git show <branch>:.review_log.jsonl` print the records.
- **AC3.** **Given** another file staged in the index, **when** `commit` runs, **then** the new commit changes only
  the logs (and `.gitattributes`, if it was added to), and the other file is still staged.
- **AC4.** **Given** logs unchanged since `HEAD`, **when** `commit` runs, **then** no commit is made and it exits 0.
- **AC5.** **Given** no `.gitattributes`, **when** `commit` runs, **then** it is created with both union lines and
  committed with the logs; run again, the lines are not added twice. **Given** `*.jsonl merge=union`, **then** nothing
  is added. **Given** `.review_log.jsonl -merge`, **then** only `.run_records.jsonl`'s line is added and a warning
  names the other.
- **AC6.** **Given** two branches from one commit that each appended a different line to both logs, with the union
  lines in `.gitattributes`, **when** one is merged into the other, **then** the merge has no conflict and both
  files hold both lines.
- **AC7.** **Given** `run_logs: main-checkout` in the worktree's `.claude/resistance-engine.json`, **when** `append`
  and `run-record` run in the worktree, **then** the lines are in the main checkout's root logs, none in the
  worktree, and `commit` exits 0 having made no commit and staged nothing.
- **AC8.** **Given** `run_logs` set to an unknown value or an unparsable config file, **when** `append` runs, **then**
  it writes to the checkout root (`committed`), and for the unknown value prints a warning.
- **AC9.** **Given** `run_logs: main-checkout` and a CODE_REVIEW entry in the main checkout's log only, **when** the
  hook runs for `gh pr create` in a worktree, **then** it finds the review and prints no missing-review warning.
- **AC10.** **Given** the fixtures of AC1, AC7 and AC8, **when** `gather.py`'s copy and `log_paths.log_dir` run,
  **then** they return the same folder.
- **AC11.** **Given** `configure/schema.json`, **when** `check-defaults.py` reads `{"run_logs": "main-checkout"}`,
  **then** it prints OK; `{"run_logs": "committed"}` is flagged as the default and `{"run_logs": "x"}` as not in the
  enum.
- **AC12.** **Given** the skills after the change, **when** the contract tests run, **then** they find: in
  `recording-runs`, where the logs live, `run_logs`, `main-checkout` and what it costs, and that a run record is
  followed by `review-log.py commit`, and that its opening names the log folder, not the repository root; in `ship` Step 1b, `review-log.py commit` after the run record, and Step 5 no longer says the logs go with the worktree; in
  `pr-gate-check.py`'s docstring and `recording-runs`' hook section, the log folder rule; in `running-retrospectives` step 7, the fresh branch and `review-log.py commit`; in this repository's
  `.gitattributes`, both union lines.

- **AC13.** **Given** an APPROVED CODE_REVIEW logged after the last code commit, **when** `commit` adds the union
  lines to `.gitattributes` and the hook then sees `gh pr create`, **then** it prints no missing-review warning.
- **AC14.** **Given** `.gitignore` lists `.run_records.jsonl` and it is untracked, **when** `commit` runs, **then** it exits 1 naming
  `.gitignore` and `run_logs: main-checkout`, and makes no commit. **Given** both logs exist but are untracked,
  **when** `commit` runs, **then** both are added and committed.
- **AC15.** **Given** `run_logs: main-checkout` inside a submodule's worktree, **when** `append` runs, **then** the entry
  is in the submodule's main checkout root, not under the superproject's `.git/modules`.
- **AC16.** **Given** the hook script loaded with `importlib.util.spec_from_file_location` from another cwd, **when**
  its `warnings()` runs, **then** it imports `log_paths` and returns without error.

- **AC17.** **Given** an uncommitted edit to `.gitattributes` and no union lines, **when** `commit` runs, **then** the
  commit holds only the logs, `.gitattributes` keeps its edit uncommitted, and a warning is printed.
- **AC18.** **Given** HEAD on `main` in a repository with no `origin` remote, or `origin/HEAD` naming `trunk` and HEAD on `trunk`, **when** `commit` runs, **then** no commit is made, the
  message names the default branch, and it exits 0. **Given** a repository with no commit yet and another file staged, **then** the first
  commit holds the logs and not that file, which stays staged.
- **AC21.** (A contract test, as this repository pins skill text.) **Given** `ship` Option 1 after the change,
  **when** the contract tests run, **then** it and `running-retrospectives` step 7 say that a checkout, pull or merge refused over the two logs stops the option,
  names committing them on the default branch or moving them aside and appending their lines after the merge, and
  forbids `git checkout -- <logs>`, `git stash drop` and `git clean` on them; and `recording-runs` says to start a
  branch's runs on that branch.
- **AC19.** **Given** `tests/test_configure.py`, **when** it runs, **then** `run_logs` is in `KEYS`, the schema's
  description names its readers, and `configure` step 4's table has its row.

- **AC20.** **Given** a linked worktree under `committed` and a line for item `x` in the main checkout's root log,
  **when** `append --item-id x` runs in the worktree, **then** it writes to the worktree's log and prints a warning
  naming the other folder; for item `y`, with no line there, it prints none; **given** the same line for `x` in both logs, it prints none.
- **AC22.** (D12.) **Given** a non-empty `.gitattributes` with no final newline, **when** `commit` adds a union line,
  **then** the line goes on a line of its own. **Given** an untracked `.gitattributes`, **then** it is left out with
  the warning.

## 5. Must not change

- **MNC1.** **Given** a temp folder that is not a git repository, **when** `review-log.py append` runs there with no
  `--log`, **then** `.review_log.jsonl` is written in that folder, as `test_review_log_cli.py` expects today.
- **MNC2.** **Given** a repository whose log has no CODE_REVIEW since the last commit that changes anything but the
  logs, **when** the hook sees `gh pr create`, **then** it warns, as
  `test_pr_gate_check.py` expects today; and on any error it prints nothing to stdout and exits 0.
- **MNC3.** **Given** an explicit `--log path` or `--runs`/`--log` for `gather.py`, **when** the script runs, **then**
  that path, relative to the cwd, is used.
- **MNC4.** **Given** an invalid entry, **when** `append` or `run-record` runs, **then** it exits 2 and writes nothing.

## 6. Future work

| Item | Priority | Effort |
|---|---|---|
| #80: `gather.py --change <rev>` reads a change's lines from its diff | High | medium |
| #132: replace the line-count `cutoff` marker (A10) | Medium | medium |
| `configure` mentions the union lines when it finds logs already conflicting | Low | small |
| Push the branch when a run ends in a cloud container with unpushed log commits (D7 deferred it) | Medium | small |

## Evidence

Grounding run in context (the code was read for the assumptions surface): `review-log.py` `parser()` and
`append_line`; `pr-gate-check.py` `warnings`, `stop_reason` (both `rev-parse --show-toplevel`, `LOG` at its root);
`gather.py` `main` (`--runs`, `--log` relative defaults); `check-defaults.py`; `hooks/hooks.json` (the hook runs as
`python3 <path>`, so `sys.path[0]` is its folder); `tests/scripts/test_review_log_cli.py` runs the CLI in `tmp_path`,
which is not a git repository.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | Commit the logs with the work by default | Keep them uncommitted at the main checkout's root: the retrospectives couldn't read a change's runs from its diff | Owner, 2026-12-08 (#82) | — | — |
| D2 | An opt-out in `.claude/resistance-engine.json` writes to the main checkout's root and stages nothing | No opt-out: some repositories can't keep finding texts in their history | Owner, 2026-12-08 (#82) | Opting out loses per-change reading in #80 | — |
| D3 | `merge=union` for both logs | Manual conflict rule (default branch first): conflicts on every parallel branch | Owner, 2026-12-08 (#82) | — | — |
| D4 | Write the remaining spec in one pass after the surface, then audit, then `[SPEC-APPROVED]` | Section-by-section approval | Owner, 2026-12-09 | High gate kept: audit and `[SPEC-APPROVED]` before merge | — |
| D5 | The hook's "last commit" leaves out `.gitattributes` as well as the two logs | `commit` never touching `.gitattributes`: other repositories would then need `configure` for union merges (A9) | default, Medium, A9 | R7 | — |
| D6 | `commit` refuses gitignored logs with a message, rather than forcing them in | `git add -f`: overrides the repository's stated wish silently | default, Medium, A12 | R8 | — |
| D7 | `commit` never pushes; the logs survive a container once the branch is pushed by `ship` Option 2 or the session's completion step | `commit` pushes when the branch has an upstream: a push is an outward action on every run | Owner, 2026-12-09 | R9; auto-push in Future work | — |
| D8 | On the default branch `commit` makes no commit and says so; the logs go into the next branch's commit | Commit on the default branch: unpushable where it is protected, and the next pull merges or fails | Owner, 2026-12-09 | — | — |
| D9 | Keep D8; `ship` Option 1 and step 7 stash the two logs around pull and merge into the default branch, and pop them after (union merge) | A side branch for default-branch logs: its lines sit outside any change; committing on the default branch: D8's reasons; accepting the failure | Owner, 2026-12-09 | R10 | — |
| D10 | Keep D8 and drop the stash: a pull or merge into the default branch that refuses over dirty logs stops `ship` Option 1, which tells the owner to commit them there or move them aside and append them after; nothing discards them | D9's stash (misses untracked logs and the other checkout); a park/unpark script; committing on the default branch (D8's reasons) | Owner, 2026-12-09 (audit circuit breaker) | R10 | D9 |
| D11 | `commit` makes no commit on a detached `HEAD` or while a rebase, cherry-pick, revert, bisect or merge is in progress, and says so (exit 0); a failed `commit` undoes its own `.gitattributes` edit and staging; an untracked `.gitattributes` counts as someone else's; a missing final newline is added before a union line; on an unborn `HEAD` it never commits the index as a fallback | Commit anyway: the lines can leave every branch; exit 1: a run in a rebase would report a failure for a safe state | default, High (data floor), closed by its tests; owner signs off the amendment (plan-stage risk assessment: plan R14, R12, R13, R16, R17); no assumption row applies, undo: revert D11 | R11, R12 | — |
| D12 | Drop D11's guards and undo: `commit` doesn't special-case a detached `HEAD`, an operation in progress or a failed commit's leftovers; the agent handles them from context, and losing log lines that way is accepted. Kept from D11: the newline before a union line, an untracked `.gitattributes` counting as someone else's, no index fallback on an unborn `HEAD` | D11: script logic for states the agent can read from git and fix; the logs aren't data worth that protection | Owner, 2026-12-09 | R11, R12 accepted; class stays High only for the `RISK.md` path (`skills/configure/**`) | D11 |
| D13 | The `main-checkout` folder resolves the first worktree entry with `git -C <path> rev-parse --show-toplevel` (a submodule lists its git directory there); a `bare` entry or a failed resolve falls back to the checkout root | Use the listed path as is: wrong in every submodule | default, High (data floor: a mitigation of R1), closed by `test_main_checkout_in_a_submodule` (plan alignment review, round 2); undo: revert rule 1's resolve | R1 | — |
| D14 | R1 (a wrong log folder) is Medium (2×2), not High by the data floor: a wrong folder loses or splits log lines, the same harm D12 accepts from git states | Keep R1 High by the floor (the default until signed) | Owner, pending | R1; the work stays High for the `RISK.md` path either way | — |
