# Retro of retros, plan 2 of 5: the proposals store Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `retrospective-proposals` branch store and the routine's writes to it: the file formats, the per-run folders, the checks `record` makes in code (K1, K2, K18, the field patterns, D7), one-commit `record`, and `fetch`, `list` and `push` with K4, K5, K8 and D9, and D30's handling of a run left unpushed by a failed push (tasks 10–12).

**Architecture:** No architecture model in this repository. New files under `skills/running-retro-of-retros/scripts/`: `store.py` (formats and patterns), `runfolders.py` (the two per-run folders), `checks.py` (K1, K2, K18, field and rule checks), `branchops.py` (git: the branch, worktrees, fetch, merge, push), and `proposals.py` (the CLI). A skill folder needs a `SKILL.md` from its first commit: `tests/test_check_skill_all.py` fails on a folder without one, and `tests/test_skill_map.py::test_the_skill_folders_are_exactly_the_map` fails on a folder outside the map. So task 1 also creates `SKILL.md` with its final frontmatter (user-only, D11) and a short body that says the routine isn't complete and must not be run, and adds the skill to `USER_ONLY`; plan 5 writes the body (P2-A13).

**Tech Stack:** Python 3 standard library, git (plumbing: `hash-object`, `mktree`, `commit-tree`, `update-ref`, `worktree`), pytest.

**Spec:** `docs/specs/2026-12-11-132-retro-of-retros.md` — decisions applied: D5, D6, D7, D9, D15, D16, D25, D27, D28, D29, D30; controls K1–K5 (K3 and K5 as amended by D30), K8, K10 (store side), K12, K13, K18; A8, A15, A17, A18, A19, A20, A24, A28.

**Open decisions:** none High — assumptions: P2-A1 to P2-A23 in `## Assumptions` (Medium ones applied unless the owner objects). D30's spec gaps found while planning are listed for the owner in the hand-off; the plan applies P2-A19 to P2-A23 meanwhile.

**Size:** 12 tasks, 1 entry path (`proposals.py` `fetch`, `record`, `list`, `push`, the commands the routine runs), 3,027 lines (reported, not a target). Past the usual eight tasks: tasks 1–6 are built, task 8 is a rename, and D30's three tasks (10–12) change the same entry path and `branchops.py`, so splitting them into a plan of their own would move no entry path and add a hand-off.

**Code detail by tier:** tasks 11 and 12 here (strong), plan 3 tasks 6, 7 and 8 and plan 4 task 5 describe GREEN against interfaces (signatures, return shapes and the rules in prose) rather than full code; their RED tests are written in full. Judge them at checkpoint C5 (and plan 3's C3 and C4, plan 4's C3) on executor-attributable findings, as `writing-plans` asks.

**Trust boundary:** changed — see `## Trust-boundary table`.

**Risk:** High — lenses: data-integrity, security, privacy, agent-actions, external-contracts, correctness, test-integrity.

### Risk & Confidence Assessment

**Confidence:** 80% — the formats and checks are fully specified, but concurrent clones, merges and pushes have many paths.

**Complexity Risk:** High — driving variable: the merge, overlap and rollback rules (K5, D9, D27, D28) interact across two clones.

**Environmental Risk:** Low — local git only; tests use bare repositories as `origin`.

**Main failure modes:** P2-R1, P2-R2, P2-R3, P2-R4, P2-R8 (see `## Risk register`).

**Unknown variables:**
- Whether every git version the plugin's users run supports `git merge --no-ff` inside a linked worktree of an orphan branch the same way as 2.43 (C9 in the spec's grounding report).
- How large `INDEX.md` grows; it is regenerated, never merged.
- How the git commands D30 relies on behave across the git versions users run (verified here on 2.43 only): `git log --first-parent -m --diff-filter=A` (whether `-m` reports a merge's additions against its first parent alone), `git diff-tree -r --cc --name-only` on a merge (which paths it lists for a clean and a resolved merge), and `git merge-file`'s exit codes (the number of conflicts, or a negative value on error). Tasks 11 and 12's tests pin the behaviour this plan needs on the version CI runs.

---

## Spec ingestion

Plan 1's `## Spec ingestion` holds the command and output (spec at `4a17b98`, sha256 `e74e3b47…`). This plan was written from the same read. Its D30 and checkpoint C3 changes (tasks 6, 7, 8 and 10–12) were written from the re-ingestion recorded there for amendment D30 (spec at `e1f12b5`, 1,147 lines, sha256 `bbc14c3b…`). Amendment D31 (re-ingested there at `99a10e1`, 1,187 lines, sha256 `37d5d3c1…`) changes this plan's built `branchops.fetch_ref`, `fetch`, `push` and `merge_with_choices`; those changes are planned in plan 3 tasks 6 and 7, since this plan is built.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| P2-A1 | Proposal and run files carry their fields as one JSON object between `---` lines at the top (JSON is valid YAML front matter), then a Markdown body. Readers parse it with `json`, so no YAML parser is needed | Medium | Spec: "standard library and git" (supply chain); A8 names fields, not syntax | Tasks 1, 6 and 7. Stored data: changing it later needs a `version: 2` reader |
| P2-A2 | A proposal's front matter: `version`, `id`, `state`, `kind`, `target`, `items`, `changes`, `texts`, `owner`, `issue`, `high`, `links`, `rule` (an object with `rule`, `scope`, `verified_by`, `provenance`, or `null`), `feedback` (for `skill-feedback`, or `null`), `history`. Its body is the drafted prose and diff | Medium | spec branch section and A17 | Same as P2-A1 |
| P2-A3 | A proposal id is `<UTC date YYYYMMDD>-<first 6 hex of sha256 over kind, target and body joined by NUL>` | Low | spec: "the UTC date and a hash of the content" | Task 1's `proposal_id` |
| P2-A4 | A run file's front matter: `version`, `nonce`, `date`, `covered` (`[{change, target, blob}]`), `previous` (the covered list of the run it compared with, by file name), `counts`, `rates`, `trends`, `added`, `updated`, `reopened`, `held_back`, `fix_did_not_hold`, `unchecked_accepted`, `failed_blocks`, `changed_notes`, `unjudged`, `left_out`, `unsent`. The body is a generated summary of the same, ids and counts only | Medium | spec step 9 and A8 | Tasks 1 and 7; plan 4's `select` reads `covered` |
| P2-A5 | `window.json`, written by plan 4's `window.py select` and plan 5's `group` and `judge` into the run's state folder and read by `record`, has the schema in task 6's step 1 (`WINDOW_SCHEMA_EXAMPLE`). Plan 4 produces exactly that | Medium | spec step 8 (`record` checks the judge's JSON "against `window.json`") | Tasks 6 and 7 here; plan 4's select, group and judge tasks |
| P2-A6 | The judge's reply (stored by plan 5 as `judge-<n>.json` in the state folder) has the schema in task 6 (`JUDGE_SCHEMA_EXAMPLE`): `drafts`, `matches`, `judged` (group ids). `record` merges all stored judge calls in call order | Medium | spec step 7 | Task 6; plan 5's judge prompt |
| P2-A7 | A `skill-feedback` draft carries only `feedback: {lens, kind, counts, labels}`; `record` writes its body itself from those four fields, so no model prose reaches it (K2). Labels match `[a-z]+-[0-9]+` | Medium | spec K2 ("the lens, the kind, counts and neutral labels") | Task 5 |
| P2-A8 | `INDEX.md` lists proposals under a `## <state>` heading per state in the order `proposed`, `deferred`, `rejected`, `accepted`, `archived`, one line each, exactly ``- `<id>` <kind> `<target>` items=<n> changes=<n>`` | Low | spec A8 ("generated, listing the proposals grouped by state") | Task 1's `render_index` |
| P2-A9 | On a first run, `record` keeps at most 20 `rule` drafts, ranked by their evidence's item count, then change count, then lowest cited group id (K14), and lists the rest in the run file's `over_cap` with their counts. The judge sees every group (D25); only the 500-per-run limit marks groups `unjudged` | Low | spec K14, AC19, D25 | Task 6 |
| P2-A10 | A High target (A15) is matched with `risk-paths.py`'s `glob_regex` over the paths of every row of the repository's risk overlay (`overlay_path`, then `parse`), plus `RISK.md` itself (or the overlay path) and `.claude/resistance-engine.json`; the module is loaded with `importlib` from `skills/assessing-risk/scripts/risk-paths.py` relative to the plugin, never copied | Low | `risk-paths.py:49,88,109` | Task 6 |
| P2-A11 | `record` reads the branch through a temporary worktree it creates under the git common directory (K5) and makes one commit there; the commit's author is git's configured user, and with no `user.name` the run stops (R30) | Low | spec K5, R30 | Task 7 |
| P2-A12 | The time `record` writes (dates, run file name) comes from one `now()` function that reads `RETRO_NOW` (an ISO 8601 UTC time) when the tests set it, else the clock | Low | none | Every date test |
| P2-A14 | Every writer of the branch that commits content (`record`, and plan 3's `decide`, `resolve` and `sync`) stages its files in a `branchops.worktree` and commits with `branchops.commit_checked(wt, message, *, tracker)`. `tracker` is `issue_tracker` from the **main checkout's** `.claude/resistance-engine.json` (`branchops.tracker(root)`: `gather.read_config(Path(root)).get("issue_tracker")` when it is a string, else `None`), never the worktree's, which holds the proposals branch and no config; every caller passes it (`record`, `decide`, `resolve`, `file`, `sync`, `revert_run`, `drop_run` and the `supersedes` append), so a proposal with an `issue` is checked against its tracker's pattern as reads check it. It re-reads only the files this commit changes: those that differ from `HEAD`, or for a merge commit (`MERGE_HEAD` present) those that differ from both parents, with `store.parse_proposal(name, data, tracker)`/`parse_run`, and every `groups/` folder such a file is in with `store.parse_groups` (UTF-8 only). A malformed file already on the branch is skipped and reported by reads and never overwritten (spec), so it must not block an unrelated commit. `fetch`'s `create_root` writes only the marker and `INDEX.md` and doesn't use it. On any problem it raises `BranchError(1, "<file>: <problem>")` without committing, so nothing a later read would skip reaches the branch (checkpoint C1: the write side must apply the read side's checks) | Low | P2-R1; store's read checks | Task 7 defines it; task 3's root commit and plan 3's commands use it |
| P2-A15 | `store` accepts a history `reason` of up to 2,000 characters (`REASON_LIMIT`, matching plan 3's cut, P3-A1). A history entry holds exactly `date`, `from`, `to`, `by`, `reason`, `items_at`, plus an optional `superseded: true` (plan 3's `resolve`). Links are proposal ids (`LINK = ID`). `Branch` also carries `marker` and `ok`; `store.safe(name)` is the public name cleaner. Run nonces are exactly 16 hex (D29) | Low | checkpoint C1 findings; spec D29, step 7 | Tasks 1 and 2 (applied at C1) |
| P2-A13 | Between plan 2 task 1 and plan 5, `SKILL.md` holds its final frontmatter and a body of three lines: what the skill is, that its routine is being built under #132 and must not be run yet, and that the scripts are not to be called by hand. The branch isn't released in between | Low | `tests/test_check_skill_all.py`, `tests/test_skill_map.py:49-51` | Plan 5 task replaces the body; nothing else depends on it |
| P2-A16 | `ran_by` lives in the run's `run.json` (the state folder), written once by plan 4's `window.py select` (`"schedule"` with `--scheduled`, else `"person"`), beside the nonce and start time it already holds. `record` copies it into the run file and refuses (exit 2) a `run.json` without one of the two values; it takes no argument for it (D30). `window.json` doesn't carry it, so `recordplan.WINDOW_SCHEMA_EXAMPLE` and `check_window` stay as they are | Low | spec D30 ("`record` writes `ran_by` from the run's state folder, set by `window.py select --scheduled`, never from an argument"); `runfolders.load_state`/`save_state` | Task 7 and plan 4 task 5; moving it into `window.json` would change `check_window` and every fixture built from the example |
| P2-A17 | A D30 stop is not stored anywhere: `branchops.d30_stops(root)` derives it each time from the local branch and `refs/remotes/origin/retrospective-proposals` (no network): any local run file origin's tip lacks whose changes still overlap a run file on origin's tip, after `supersedes` is applied, is an unresolved stop. `fetch` reports it and exits 1; plan 4's `select` calls `d30_stops` and refuses while it is non-empty. A marker file would need a writer and a remover, could be left behind by a killed run or outlive a `drop-run`, and lives outside the branch the stop is about; the derived check clears itself when `drop-run`, `decide` or `resolve` fixes the branch. Its cost is three `read_branch` calls per `select` | Medium | spec step 1 ("until a stop is resolved, the routine writes nothing"), step 3 (`select` refuses after an unresolved D30 stop), AC59 "A fetch stop holds" | Task 12 and plan 4 task 5; a stored marker would add a file under `<git common dir>/retro-of-retros/` and its own cleanup rule |
| P2-A18 | K2's count names are an allowlist: a `skill-feedback` draft's `feedback.counts` keys are a subset of `items`, `changes`, `texts` and `groups` (`store.COUNT_NAMES`), checked by `checks._feedback_problems` on write and `store._bad_feedback` on read. Today any `[a-z0-9_-]{1,40}` name passes, which lets a model put a client or repository name in a key (checkpoint C3) | Low | spec K2 ("the lens, the kind, counts and neutral labels"); `checks.py:154`, `store.py:184` | Task 10 (and plan 5 task 3's judge prompt, which names the four count names); it only tightens, and no proposal file exists yet |
| P2-A19 | D30's run-file fields on every read: `ran_by` absent or one of `schedule`, `person` (absent reads as `schedule`, A28); `supersedes` absent (read as `[]`) or a list of at most 500 objects with exactly the keys `run` and `changes`, where `run` matches `store.RUN_FILE` and isn't the file's own name, and `changes` is a non-empty list of change ids, each passing `store.change_ok` (so a 40- or 64-hex id or a PAIR `<base>...<head>` id, since `covered` admits pairs) and each in the same file's `covered`. A `schedule` run file with a non-empty `supersedes` is malformed (only a person's run supersedes, D30 (b)). The cross-file rule (the named run file is on the same tree, is `ran_by: schedule` and covers each named change) runs in `store.read_branch` after every run file is parsed (`store.check_supersedes`), and before any `supersedes` append is committed (task 12). A skipped run file covers nothing | Low | spec D30, AC59 "Fields" and "Paths are checked first"; `store.py:245` (`covered`'s `change` passes `_change_ok`, which takes `changes.FULL` or `changes.PAIR`) | Task 10; the schedule-with-`supersedes` rule only tightens |
| P2-A20 | D30's order inside `push` and `fetch`. Stale run files are the run files on the local tip that origin's tip lacks (tip against tip; "from their merge base" is read as the local commits not reachable from origin's ref, where the run commit is searched). K5's rollback check of the run just recorded runs first. Then, **before** a merge, stops are found and `schedule` runs are reverted against origin's tip, so an added path origin also wrote is restored to origin's content and the merge doesn't meet an add/add conflict; a run file pushed once and deleted on origin is seen only here, before the merge deletes it (AC59 "A pushed person run stops"). **After** the merge (or at once, when the local tip already holds origin's tip), a `person` run's `supersedes` is appended, because the read check needs the named `schedule` run file on the same tree. `fetch` uses the same two stages; the spec's "after its merge" is applied as "around its merge". **Spec erratum, for the owner:** D30's "from their merge base" and "`fetch` applies (a)–(c) after its merge" contradict AC59 "A pushed person run stops": after a merge, a run file origin deleted is deleted locally too, and from the merge base it isn't a local addition, so neither reading ever sees it. Only comparing the local tip with origin's tip, before the merge, satisfies that AC. **Side effect:** a clone with unpushed commits that fetched a run file which origin later deleted keeps it; if it overlaps origin's runs, that clone stops on its next `fetch` (and its `select` refuses) until a person runs `drop-run` there | Medium | spec D30, AC59; the read check of P2-A19 | Tasks 11 and 12. A post-merge-only order would let the merge delete a pushed-then-deleted run file silently and turn some reverts into D9 conflicts |
| P2-A21 | A stale run file that isn't local-only stops whoever ran it, as (c) does: D30 names only the `person` case, and a `schedule` run origin once held may have been read by others. `drop-run` is the way out for both. **Side effect:** as in P2-A20, a clone that still holds a run file origin deleted, and that overlaps origin's runs, stops on every `fetch` and `push` until a person runs `drop-run` in that clone | Medium | spec D30 ("A run file that isn't local-only is never edited") | Task 12; reverting it instead would remove paths `origin` once held |
| P2-A22 | "A later local commit" is a commit reachable from the local tip, not from the run commit and not from origin's ref. A non-merge commit's paths are those it changes against its parent; a merge commit's are those that differ from every parent (`git diff-tree -r --cc --name-only`), so a clean merge of origin's files doesn't count and a conflict resolution does. The run's own run file is not a watched path: the revert removes it whole, so D30's own `supersedes` appends to it never count, and no separate skip is needed. The run commit is the one first-parent commit in `<tip> --not <origin ref>` that added the run file (`git log --first-parent -m --diff-filter=A`); several, none, or a merge is "the run commit can't be found". If K5's rollback fires after a D30 commit was made in the same push, the rollback moves the ref back to `before` and that D30 commit goes too; the next push makes it again. Paths come from `git diff-tree -z` and `git log -z` (NUL-separated, so no quoting), and each must match the branch's layout patterns (`store.RUN_FILE`, `proposals/<ID>.md`, `groups/<GROUP>/label`, `groups/<GROUP>/unjudged`, `groups/<GROUP>/<TEXT_FILE>`, or `INDEX.md`) before it reaches any git command | Low | spec D30's "later local commit" and "single `record` commit"; `branchops._check_overlap` | Tasks 11 and 12 |
| P2-A23 | `drop-run` (plan 3 task 8) reuses task 11's `revert_run` and `local_only`; it doesn't push, and the next `push` sends its commit | Low | spec AC59 "A stop has a way out" ("the next push succeeds") | Plan 3 task 8 |
| P2-A24 | Checkpoint C4's notes. (1) `record` refuses a run file over 20 KB before committing, exit 2 (built in `4044f7f`); plan 4's P4-A8 caps the changes one run covers. (2) Task 11 makes `_regenerate_index` one public `branchops.regenerate_index(root, wt)` used by `merge_origin`, `record` and `revert_run`, and gives public names to the helpers `proposals.py` calls across modules (`runfolders.read_regular`, `branchops.ref`, `branchops.out`, `branchops.no_marker`, `recordplan.risk_paths`), each with a sweep row. (3) `history_rewrites`' two gaps (a rewrite laundered through an unparseable intermediate commit; a merge that drops the other side's move with no `superseded` entry) and a malformed risk overlay silently dropping High marking are filed as #164 | Low | checkpoint C4 report | Task 11's REFACTOR; the follow-up issue |

## Risk register

| Id | Risk | Lens | I × L | Class | Mitigation | Test |
|---|---|---|---|---|---|---|
| P2-R1 | A move or a run record is lost: `fetch` resets, a rejected push is forced, or an overlap rollback drops a person's `decide` commit | data-integrity | 3 × 2 | High | Never `reset`, never `--force`; rollback with `update-ref <ref> <before> <after>` only | `test_proposals_fetch.py::test_fetch_keeps_an_unpushed_move`, `::test_overlap_rollback_keeps_a_decide_commit`, `::test_no_command_ever_forces` |
| P2-R2 | Untrusted text reaches a path, git or the push: an `id` of `../x`, a text-id file name, a symlinked run folder, a forged `target` | security | 3 × 2 | High | Every field checked against its pattern on every read and write; run ids by nonce only; symlink and tracked-folder refusal | the trust-boundary table's tests |
| P2-R3 | A secret or a copied log text is pushed in a proposal, label or run file | privacy | 3 × 2 | High | K1 and K18 in `record`, on every string it writes from a reply | `test_proposals_checks.py` (K1, K18 cases) |
| P2-R4 | Two clones' runs both count a change, or neither does | data-integrity, correctness | 3 × 2 | High | The overlap check before every push and after every merge; local unpushed run files count as covering | `test_proposals_push.py::test_two_clones_overlap_drops_the_second_run` |
| P2-R5 | The push goes to another repository | agent-actions | 3 × 1 | High | K8's normalised fetch/push URL comparison; refuse when either doesn't parse | `test_proposals_push.py::test_push_refuses_another_repository` |
| P2-R6 | A merge conflict in `groups/` loses a text id or a label | data-integrity | 2 × 2 | Medium | Files are only added; label conflicts keep origin's (D28) | `test_proposals_e2e_store.py::test_group_merges_never_conflict_in_text_ids` |
| P2-R7 | K18's `PIECES` exemption lets a secret through in a new `target` segment when it is written as lowercase letters and digits in hyphen-joined pieces of at most 12 characters (a hex key split by hyphens): the 24-character rule skips that segment, and K1 doesn't check `target` | privacy | 3 × 1 | Medium (residual) | Accepted as part of D29's residual (spec K18, A24): the prefix, AWS and PEM rules still apply to the segment; `target` is printed in `INDEX.md` and `list` and read by the owner before any work starts | residual; the exemption's shape is pinned by `test_proposals_checks.py::test_a_new_dated_target_passes_and_its_prose_repeat_is_exempt` |
| P2-R8 | D30 loses work or counts twice: a stale run's revert drops a person's `decide`, removes a path origin holds, reverts the wrong commit, or a stop is skipped and both runs reach origin | data-integrity | 3 × 2 | High | All-or-nothing: every stop is found before any commit; reverts are three-way per file and stop on a later local commit under an added path; added paths origin holds take origin's content; every ref move is a conditional `update-ref`; `d30_stops` keeps `select` from running past a stop | `test_proposals_stale.py::test_a_stale_schedule_run_is_reverted_and_a_later_decide_stays`, `::test_a_persons_move_survives_a_revert`, `::test_a_stop_leaves_every_stale_run_unchanged`, `::test_origins_files_survive_a_revert`; `test_proposals_revert.py::test_a_later_commit_under_an_added_path_stops` |

## Caller and test sweep

Searched `skills/`, `tests/`, `evals/`, `hooks/`, `scripts/`, `agents/`:
`rg -n "retro-of-retros|retrospective-proposals|proposals\.py|window\.py" skills tests evals hooks scripts agents` — no hits outside the spec and plans. Everything here is new; no existing signature, default or fixture changes. `changes.py`'s `run`, `FULL`, `PAIR` and `NETWORK_TIMEOUT`, and `gather.py`'s `git`, `git_utf8` and `read_config` are imported, not changed.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| the skill map gains a folder | `tests/test_skill_map.py:22` `USER_ONLY = ("configure",)` | fixture | 1 | `USER_ONLY = ("configure", "running-retro-of-retros")  # in the / menu only: a person decides to run it` |
| same: `retro_catch_up_max`'s reader now exists | `tests/test_configure.py:232-235` `test_every_key_with_a_reader_names_one` | assert | 1 | add `"retro_catch_up_max"` to the expected set |
| same | `tests/test_configure.py:240-243` `test_each_named_reader_reads_the_key_from_the_defaults_file` | assert | 1 | the stub body names `.claude/resistance-engine.json` and `` `retro_catch_up_max` ``; plan 5's body keeps both |
| `store._clean` → `store.clean` (task 8, checkpoint C3) | `checks.py:170` `store._clean(rule[k])` | caller | 8 | `store.clean(rule[k])` |
| `store._int` → `store.whole` | `checks.py:155` `store._int(v)` | caller | 8 | `store.whole(v)` |
| `store._label_ok` → `store.label_ok` | `checks.py:213` `store._label_ok(label)` | caller | 8 | `store.label_ok(label)` |
| `store._change_ok` → `store.change_ok` | `recordplan.py:108` `_change_id = store._change_ok` | caller | 8 | `_change_id = store.change_ok` |
| same four | `store.py:167,168,173,184,204,206,245,321` (the module's own uses) | caller | 8 | each `_clean(`/`_int(`/`_label_ok(`/`_change_ok(` becomes `clean(`/`whole(`/`label_ok(`/`change_ok(` |
| `branchops.commit_checked(wt, message, *, tracker)` (task 7; P2-A14) | task 7's `test_proposals_commit_checked.py` calls | caller | 7 | `branchops.commit_checked(wt, "bad", tracker=None)`, `branchops.commit_checked(wt, "good", tracker=None)` |
| same | `record` (task 7), `revert_run` (task 11), the `supersedes` append (task 12) | caller | 7, 11, 12 | `branchops.commit_checked(wt, message, tracker=branchops.tracker(root))` |
| same | plan 3's `decide`, `resolve`, `file`, `sync` (tasks 1–4) and `drop_run` (task 8) | caller | plan 3 | `branchops.commit_checked(wt, <message>, tracker=branchops.tracker(root))` |
| `store.parse_run` checks `ran_by` and `supersedes` (task 10) | `tests/scripts/test_proposals_store.py:188` `RUN` and every `render_run` fixture in `test_proposals_push.py:28-31` | fixture | 10 | none: they carry neither field, which reads as `ran_by: schedule` and `supersedes: []` (A28) |
| `store._bad_feedback` and `checks._feedback_problems` take only `COUNT_NAMES` (task 10) | `test_proposals_store.py:137` `FEEDBACK`, `test_proposals_checks.py:113,180`, `test_proposals_record.py:337` | fixture | 10 | none: each uses `items` or `changes` only |
| same | `test_proposals_checks.py:187` `{"Acme Corp": 2}` (refused today by the word pattern) | assert | 10 | none: still refused, now by the allowlist too |
| same (P2-A18): the judge must be told the four names | plan 5 task 3's `agents/retro-judge.md` prompt (`feedback` shape) | caller | plan 5 task 3 | the prompt gives `"feedback": {"lens": "...", "kind": "...", "counts": {"items": n, "changes": n, "texts": n, "groups": n}, "labels": ["<neutral label>"]}`; `test_retro_agents.py::test_the_judge_names_the_feedback_count_names` |
| `merge_origin`'s INDEX.md regeneration moves into `branchops._regenerate_index(root, wt)` (task 11) | `branchops.py:342-344` (`merge_origin`, which already reads the tracker this way) | caller | 11 | `_regenerate_index(root, wt)` in place of the `write-tree`, `read_branch` and `render_index` lines (drop the `git add -- INDEX.md` after them: `_regenerate_index` already adds `INDEX.md`); pinned by `test_proposals_fetch.py::test_an_index_conflict_is_regenerated` |
| `branchops._merge_into_local(root, local, check=None)` gains `then=None` (task 12) | `branchops.py:260` (`fetch`), `branchops.py:461` (`push`) | caller | 12 | `fetch`: `_merge_into_local(root, local, then=lambda merged: _d30_after(root, merged, frozenset(), note))`; `push`: `_merge_into_local(root, local, check, then=lambda merged: _d30_after(root, merged, recorded, note))` |
| `branchops.push` and `fetch` now resolve stale runs (task 12) | `proposals.py` `cmd_push`, `cmd_fetch` (print the messages) | caller | 12 | none: the D30 lines are more messages in the same list |
| same | `test_proposals_push.py` tests whose clones hold run files | assert | 12 | none: in each, the second clone's run is the one just recorded (`before` given) and K5's rollback still runs first, or the runs cover different changes |
| `record` writes `ran_by`, refuses a `run.json` without it (task 7) | task 7's own `ready` fixture | fixture | 7 | `state["ran_by"] = "person"` before `runfolders.save_state(run, state)` |

## Trust-boundary table

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| `store.read_branch` | file paths, git `cat-file` | proposal, run and group file names and contents on the branch | anyone with push access (D15) | 1 | `test_proposals_store.py::test_bad_ids_reach_no_path`, `::test_a_bad_group_folder_is_skipped_and_reported`, `::test_a_newer_version_stops_every_write` |
| `store.parse_proposal` | every later command | front matter fields | same | 1 | `::test_every_field_pattern_is_checked_on_read` |
| `runfolders.open_run` | the state and replies folders' paths | `--run <nonce>` from the main session | a steered main session (D29) | 2 | `test_proposals_runfolders.py::test_a_malformed_nonce_is_refused`, `::test_a_nonce_with_no_run_json_is_refused` |
| `runfolders.replies` | file reads | reply file names in the replies folder | a steered main session | 2 | `::test_misnamed_and_symlinked_replies_are_refused` |
| `runfolders.cleanup` | `shutil.rmtree` | entries under `replies/` and `retro-of-retros/` | anyone who can write the checkout | 2 | `::test_cleanup_removes_only_old_nonce_directories`, `::test_an_unsafe_folder_stops_before_any_delete` |
| `branchops.push_target` | `git push` | `origin`'s fetch and push URLs | repository config | 4 | `test_proposals_push.py::test_push_refuses_another_repository`, `::test_only_owner_and_name_are_printed` |
| `checks.prose_problems` (K1) | the proposal file written and pushed | draft prose from the judge's reply | the judge (read untrusted text), a steered main session | 5 | `test_proposals_checks.py::test_a_copied_secret_or_path_is_refused`, `::test_eight_shared_words_are_refused` |
| `checks.secret_problems` (K18) | same | every string `record` writes from a reply | same, and files the main session can read | 5 | `::test_secret_shaped_tokens_are_refused_in_every_field`, `::test_a_forged_target_or_owner_is_refused` |
| `checks.feedback_problems` (K2) | a `skill-feedback` proposal sent to another repository by hand | the draft's `feedback` | the judge | 5 | `::test_skill_feedback_takes_only_the_allowlist` |
| `record` (cited ids, moves, D7) | the commit and push | the judge's `drafts`, `matches`, `judged` | the judge | 6 | `test_proposals_record.py::test_unknown_cited_ids_are_refused`, `::test_d7_is_recomputed_whatever_the_judge_claims` |
| `record` (group labels) | `groups/<id>/label` | grouper labels | the grouper (read untrusted text) | 7 | `test_proposals_record.py::test_a_copied_label_is_refused` |
| `record` (`ran_by`) | the run file's `ran_by` | `run.json` in the run's state folder, never an argument | a steered main session can't reach the state folder through the Write grant (D29) | 7 | `test_proposals_record.py::test_record_refuses_a_run_json_without_ran_by`, `::test_record_takes_no_ran_by_argument` |
| `branchops` merge | branch state | `origin`'s commits | anyone with push access | 3, 4 | `test_proposals_push.py::test_a_proposal_conflict_aborts_and_keeps_the_local_move` |
| `store.parse_run`, `store.check_supersedes` | the covered set, the overlap check, `select` | `ran_by`, `supersedes[].run`, `supersedes[].changes` of every run file | anyone with push access (D15) | 10 | `test_proposals_runfields.py::test_supersedes_entries_are_checked_in_their_own_file[entries1]` (a `supersedes[].run` of `../x` is refused by the read check, and the problem never names it), `::test_supersedes_naming_a_person_run_or_sharing_nothing_is_skipped` |
| `branchops.run_commit`, `revert_run` | `git rm`, `git checkout <origin> --`, `git merge-file`, after `--` | paths the run commit touched, from `git diff-tree -z` | anyone who pushed or committed to the branch | 11 | `test_proposals_revert.py::test_no_single_record_commit_stops[outside]` (a `git_argv` spy shows the path outside the layout never reaches a git argument), `::test_a_path_outside_the_layout_patterns_stops[proposals/notes.txt]` |
| `branchops.resolve_stale` report | stdout of `push` and `fetch` | the superseded run file's `added` ids | anyone with push access | 12 | `test_proposals_stale.py::test_a_person_run_supersedes_a_schedule_run` (an `added` entry of `../x` is not printed) |
| `skill-feedback` `counts` keys | a proposal sent to another repository by hand | the judge's `feedback.counts` | the judge | 10 | `test_proposals_runfields.py::test_feedback_counts_name_only_items_changes_texts_groups` |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 1 items 1–3; Task 2 items 1–3; trust rows 1–5 |
| C2 | 4 | 3–4 | Task 3 items 1–3 (strong); Task 4 items 1–4 (strong); trust rows 6, 12 |
| C3 | 6 | 5–6 | Task 5 items 1–4; Task 6 items 1–4 (strong; item 3 is equivalent, see task 6); trust rows 7–10 |
| C4 | 9 | 7–9 | Task 7 items 1–11; Task 8 item 1; Task 9 items 1–2; trust row 11; full suite (task 8 renames helpers across three modules) |
| C5 | 12 | 10–12 | Task 10 items 1–5; Task 11 items 1–10 (strong; item 4 is equivalent, see task 11); Task 12 items 1–7 (strong; item 5 notes an equivalent ordering mutation); trust rows 13–16; full suite (tasks 11–12 change `push` and `fetch`, which every later plan calls) |

---

### Task 1: Formats and field patterns: `store.py`, and the shared test support

**Tier:** standard — interfaces and tests are given; the parsing is plain.

**Files:**
- Create: `skills/running-retro-of-retros/SKILL.md` (frontmatter and a three-line body, P2-A13)
- Create: `skills/running-retro-of-retros/scripts/store.py`
- Create: `tests/scripts/retro_support.py`
- Modify: `tests/test_skill_map.py:22`, `tests/test_configure.py:232-235`
- Test: `tests/scripts/test_proposals_store.py`

**Callers that move with this task:** the `USER_ONLY` sweep row.

**Reviewer looks at:**
- `id` pattern on read — mutation: accept any `id` — killed by: `test_proposals_store.py::test_bad_ids_reach_no_path`.
- Version gate — mutation: treat `version: 2` as readable for writes — killed by: `::test_a_newer_version_stops_every_write`.
- 20 KB cap — mutation: `>` to `>=` off by one at the cap — killed by: `::test_a_file_over_20_kb_is_skipped_and_reported[20001]` and `[20000]`.
- Text-id file names — mutation: keep `:` in the file name — killed by: `::test_text_ids_round_trip_through_file_names`.

- Satisfies Spec AC: AC28, AC29, AC43 (read side), AC50 (read side).
- Decisions applied: K12, D27, D28, P2-A1–P2-A4, P2-A8.
- **Test retention:** **Permanent**.

- [ ] **Step 0: the skill folder.** Write `skills/running-retro-of-retros/SKILL.md`:

```markdown
---
name: running-retro-of-retros
description: Finds repeats and trends across finished changes' retrospectives and keeps proposals on a branch. Run by a person or a schedule's prompt.
disable-model-invocation: true
argument-hint: "[nothing to run the routine; proposals [--state <s>]; decide <id> <state>; file <id>; sync; resolve <id> --take local|origin]"
---

# Running Retro of Retros

The retrospective of the retrospectives (#132). Its routine is being built under #132 and is not complete: don't run it yet.
Its scripts in `scripts/` are run only by the steps this skill will give; don't call them by hand.
It will read `retro_catch_up_max` from `.claude/resistance-engine.json`.
```

In `tests/test_skill_map.py`, change line 22 as the sweep row says. In `tests/test_configure.py`'s `test_every_key_with_a_reader_names_one`, add `"retro_catch_up_max"` to the expected set: its description names `running-retro-of-retros`, which now has a folder. Run `uv run pytest -q tests/test_skill_map.py tests/test_check_skill_all.py tests/test_configure.py tests/test_evals_layout.py::test_e8_description_budget` — Expected: PASS.

- [ ] **Step 1: write `tests/scripts/retro_support.py`** (shared by plans 2–5; complete code):

```python
"""Shared helpers for the #132 proposals-store and routine tests."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills" / "running-retro-of-retros" / "scripts"
PROPOSALS = SCRIPTS / "proposals.py"
WINDOW = SCRIPTS / "window.py"
BRANCH = "retrospective-proposals"
NOW = "2026-12-12T10:00:00Z"
ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@example.com", "RETRO_NOW": NOW}

sys.path.insert(0, str(SCRIPTS))


def git(cwd: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                            env={**os.environ, **ENV})
    if check:
        assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false"),
                       ("protocol.file.allow", "always")):
        git(path, "config", key, value)
    (path / "app.py").write_text("x = 1\n", encoding="utf-8")
    (path / "skills" / "a").mkdir(parents=True)
    (path / "skills" / "a" / "SKILL.md").write_text("# a\n", encoding="utf-8")
    (path / "RISK.md").write_text("| Area | Paths | Lenses | Why |\n|---|---|---|---|\n"
                                  "| Hooks | `hooks/**` | agent-actions | x |\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "init")
    return path


URL = "ssh://git@github.com/o/n.git"   # K8 refuses a bare path, so tests reach the bare origin through a fake ssh


def fake_ssh(origin: Path) -> Path:
    """An ssh stand-in that ignores the host and runs git's own command against the local bare origin."""
    script = origin.parent / f"ssh-{origin.name}.sh"
    script.write_text("#!/bin/sh\n"
                      "while [ \"$#\" -gt 1 ]; do shift; done\n"
                      f"exec sh -c \"$(printf '%s' \"$1\" | sed \"s#'/o/n.git'#'{origin}'#\")\"\n")
    script.chmod(0o755)
    return script


def point_at(repo: Path, origin: Path) -> None:
    git(repo, "remote", "set-url", "origin", URL)
    git(repo, "config", "core.sshCommand", str(fake_ssh(origin)))


def with_origin(repo: Path, tmp: Path, name: str = "origin.git") -> Path:
    origin = tmp / name
    git(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
    # The origin itself refuses any non-fast-forward push or deletion, so a forced push or a reset-and-push fails
    # every test that pushes (P2-R1).
    git(origin, "config", "receive.denyNonFastForwards", "true")
    git(origin, "config", "receive.denyDeletes", "true")
    git(repo, "remote", "add", "origin", URL)
    git(repo, "config", "core.sshCommand", str(fake_ssh(origin)))
    git(repo, "push", "-q", "origin", "main")
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")
    return origin


def clone(origin: Path, path: Path) -> Path:
    git(origin.parent, "clone", "-q", str(origin), str(path))
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git(path, "config", key, value)
    point_at(path, origin)
    return path


def run_script(script: Path, cwd: Path, *args: str, rc: int | None = 0,
               env: dict | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run([sys.executable, str(script), *args], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", env={**os.environ, **ENV, **(env or {})}, timeout=300)
    if rc is not None:
        assert result.returncode == rc, f"rc={result.returncode}\n{result.stdout}\n{result.stderr}"
    return result


def proposals(cwd: Path, *args: str, rc: int | None = 0, env: dict | None = None):
    return run_script(PROPOSALS, cwd, *args, rc=rc, env=env)


def branch_files(repo: Path, ref: str = BRANCH) -> dict[str, str]:
    names = git(repo, "ls-tree", "-r", "--name-only", ref).splitlines()
    return {name: git(repo, "show", f"{ref}:{name}") for name in names}


def front(text: str) -> dict:
    assert text.startswith("---\n"), text[:40]
    return json.loads(text.split("\n---\n", 1)[0][4:])


def proposal_text(meta: dict, body: str = "Body.\n") -> str:
    return "---\n" + json.dumps(meta, indent=1) + "\n---\n" + body


def meta(**fields: object) -> dict:
    base = {"version": 1, "id": "20261212-abcdef", "state": "proposed", "kind": "rule", "target": "skills/a/SKILL.md",
            "items": ["80", "93"], "changes": ["a" * 40, "b" * 40], "texts": [], "owner": "maintainer",
            "issue": None, "high": False, "links": [],
            "rule": {"rule": "x", "scope": "y", "verified_by": "z", "provenance": "80, 93"}, "feedback": None,
            "history": [{"date": NOW, "from": None, "to": "proposed", "by": "routine", "reason": None,
                         "items_at": 2}]}
    base.update(fields)
    return base


def commit_files(repo: Path, files: dict[str, str | None], message: str = "edit", ref: str = BRANCH) -> str:
    """Commit files onto ref through a temporary worktree (None deletes). Test-only: the store's own writer is
    proposals.py."""
    wt = repo.parent / f"wt-{os.getpid()}-{len(files)}"
    git(repo, "worktree", "add", "-q", str(wt), ref)
    try:
        for name, text in files.items():
            path = wt / name
            if text is None:
                git(wt, "rm", "-q", name)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            git(wt, "add", name)
        git(wt, "commit", "-qm", message)
        return git(wt, "rev-parse", "HEAD")
    finally:
        git(repo, "worktree", "remove", "--force", str(wt))
```

- [ ] **Step 2: RED tests** in `tests/scripts/test_proposals_store.py`:

```python
"""#132 store.py: the proposals branch's formats and field patterns (K12, D27, D28, trust rules)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import NOW, front, meta, proposal_text

import store  # noqa: E402  (retro_support puts the scripts folder on sys.path)


def test_a_proposal_round_trips() -> None:
    text = proposal_text(meta(), "## Change\n\nDo x.\n")
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", text.encode())
    assert problem is None and parsed.meta["id"] == "20261212-abcdef" and parsed.body == "## Change\n\nDo x.\n"
    assert store.parse_proposal("proposals/20261212-abcdef.md", store.render_proposal(parsed))[0].meta == parsed.meta


@pytest.mark.parametrize("bad_id", ["../x", "20261212-ABCDEF", "2026121-abcdef", "20261212-abcdef/../y", ""])
def test_bad_ids_reach_no_path(bad_id: str) -> None:
    parsed, problem = store.parse_proposal(f"proposals/{bad_id or 'x'}.md", proposal_text(meta(id=bad_id)).encode())
    assert parsed is None and "id" in problem


def test_the_file_name_must_match_the_id() -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-000000.md", proposal_text(meta()).encode())
    assert parsed is None and "file name" in problem


@pytest.mark.parametrize("field, value", [
    ("state", "approved"), ("kind", "idea"), ("target", "../etc/passwd"), ("target", "/abs/path"),
    ("target", "a/../b"), ("target", "x" * 201), ("target", "has space"), ("owner", "me@example.com"),
    ("owner", "o" * 41), ("changes", ["abc"]), ("items", ["has space"]), ("texts", ["xyz:1"]), ("issue", "1;rm"),
    ("history", [{"date": "yesterday", "from": None, "to": "proposed", "by": "routine", "reason": None,
                  "items_at": 1}]),
])
def test_every_field_pattern_is_checked_on_read(field: str, value: object) -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(meta(**{field: value})).encode())
    assert parsed is None and field in problem


@pytest.mark.parametrize("size, ok", [(20000, True), (20001, False)])
def test_a_file_over_20_kb_is_skipped_and_reported(size: int, ok: bool) -> None:
    head = proposal_text(meta(), "")
    text = head + "x" * (size - len(head.encode()))
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", text.encode())
    assert (parsed is not None) is ok
    if not ok:
        assert "20 KB" in problem


def test_a_newer_version_stops_every_write() -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", proposal_text(meta(version=2)).encode())
    assert parsed is None and problem.startswith(store.NEWER_VERSION)


def test_malformed_front_matter_is_reported() -> None:
    parsed, problem = store.parse_proposal("proposals/20261212-abcdef.md", b"---\n{not json\n---\nx")
    assert parsed is None and "front matter" in problem


@pytest.mark.parametrize("tid, name", [("0123456789ab:3", "0123456789ab-3"), ("0123456789ab:n12", "0123456789ab-n12")])
def test_text_ids_round_trip_through_file_names(tid: str, name: str) -> None:
    assert store.text_file(tid) == name and store.text_id(name) == tid


@pytest.mark.parametrize("name", ["0123456789ab:3", "0123456789AB-3", "0123456789ab-x", "../0123456789ab-3"])
def test_bad_text_file_names_are_refused(name: str) -> None:
    assert store.text_id(name) is None


def test_group_ids_come_from_the_lowest_text_id() -> None:
    import hashlib
    gid = store.group_id(["0123456789ab:3", "0123456789ab:10"])
    assert gid == "g-" + hashlib.sha256(b"0123456789ab:10").hexdigest()[:8]  # byte order: "1" < "3"


def test_a_bad_group_folder_is_skipped_and_reported() -> None:
    files = {"groups/g-0000000z/label": "x", "groups/g-00000001/label": "ok label",
             "groups/g-00000001/0123456789ab-1": "", "groups/g-00000002/label": "bad\x07label",
             "groups/g-00000003/label": "y" * 81, "groups/g-00000004/label": "fine",
             "groups/g-00000004/not-a-text": ""}
    groups, problems = store.parse_groups(files)
    assert list(groups) == ["g-00000001"]
    assert len(problems) == 4


def test_a_text_in_two_groups_belongs_to_the_lower_group_id() -> None:
    files = {"groups/g-00000002/label": "b", "groups/g-00000002/0123456789ab-1": "",
             "groups/g-00000001/label": "a", "groups/g-00000001/0123456789ab-1": ""}
    groups, _ = store.parse_groups(files)
    assert groups["g-00000001"].texts == {"0123456789ab:1"} and groups["g-00000002"].texts == set()


def test_ids_are_date_and_content_hash() -> None:
    pid = store.proposal_id(NOW, "rule", "skills/a/SKILL.md", "body")
    assert pid.startswith("20261212-") and len(pid) == 15
    assert pid != store.proposal_id(NOW, "rule", "skills/a/SKILL.md", "other body")


def test_index_lists_proposals_by_state() -> None:
    a = store.Proposal(meta(id="20261212-aaaaaa", state="rejected"), "")
    b = store.Proposal(meta(id="20261212-bbbbbb", state="proposed"), "")
    index = store.render_index([a, b])
    assert index.index("20261212-bbbbbb") < index.index("20261212-aaaaaa")
    line = next(l for l in index.splitlines() if "20261212-bbbbbb" in l)
    assert line == "- `20261212-bbbbbb` rule `skills/a/SKILL.md` items=2 changes=2"
    assert "Body." not in index


def test_a_run_file_round_trips_and_its_name_is_unique() -> None:
    name1 = store.run_file_name(NOW, "0123456789abcdef")
    name2 = store.run_file_name(NOW, "fedcba9876543210")
    assert name1 != name2 and name1.startswith("runs/20261212T100000Z-") and name1.endswith("-retro-of-retros.md")
    data = {"version": 1, "nonce": "0123456789abcdef", "date": NOW, "covered": [{"change": "a" * 40, "target": "a" * 40, "blob": "c" * 40}]}
    text = store.render_run(data)
    parsed, problem = store.parse_run(name1, text.encode())
    assert problem is None and parsed["covered"] == data["covered"]
    assert front(text)["nonce"] == "0123456789abcdef"
```

- [ ] **Step 3: run RED.** `uv run pytest -q tests/scripts/test_proposals_store.py` — Expected: FAIL with `ModuleNotFoundError: No module named 'store'`.

- [ ] **Step 4: GREEN** — `store.py` against these interfaces (standard-library only; one module docstring naming the spec sections):

```python
VERSION = 1
BRANCH = "retrospective-proposals"
MARKER = ".retrospective-proposals"
NEWER_VERSION = "newer format"        # prefix of every problem that must stop writes
MAX_BYTES = 20_000
STATES = ("proposed", "deferred", "rejected", "accepted", "archived")   # INDEX.md order (P2-A8)
KINDS = ("lens-gap", "missed", "friction", "rule", "decision-record", "skill-feedback")
ID = re.compile(r"[0-9]{8}-[0-9a-f]{6}")
TARGET = re.compile(r"[A-Za-z0-9._/-]{1,200}")       # plus: no leading "/", no ".." segment (checked in code)
OWNER = re.compile(r"[A-Za-z0-9._-]{1,40}")
GROUP = re.compile(r"g-[0-9a-f]{8}")
TEXT_ID = re.compile(r"[0-9a-f]{12}:n?[0-9]+")
TEXT_FILE = re.compile(r"[0-9a-f]{12}-n?[0-9]+")
ITEM = re.compile(r"[\w.#/-]{1,80}")                 # summary.py's ITEM, without "--"
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
ISSUE = {"github": r"[0-9]+", "gitlab": r"[0-9]+", "jira": r"[A-Z][A-Z0-9]+-[0-9]+",
         "linear": r"[A-Z][A-Z0-9]*-[0-9]+", "beads": r"[a-z][a-z0-9]*-[a-z0-9]+(\.[0-9]+)*"}   # hosts.md's table
# an `issue` is null, or fully matches ISSUE[issue_tracker] from .claude/resistance-engine.json (parse_proposal takes
# the tracker as an argument; with none set, any non-null issue is a problem)
LABEL_MAX = 80
# changes ids: changes.FULL / changes.PAIR, imported from running-retrospectives/scripts

@dataclass
class Proposal: meta: dict; body: str
@dataclass
class Group: id: str; label: str; texts: set[str]; unjudged: bool

def now() -> str                                     # RETRO_NOW or the UTC clock, ISO 8601 "Z" (P2-A12)
def target_ok(value) -> bool
def parse_proposal(name: str, data: bytes, tracker: str | None = None) -> tuple[Proposal | None, str | None]
def render_proposal(p: Proposal) -> bytes
def proposal_id(date: str, kind: str, target: str, body: str) -> str
def parse_run(name: str, data: bytes) -> tuple[dict | None, str | None]   # name checked against the pattern only, never against `date` or the nonce hash
def render_run(data: dict) -> str                    # front matter + a body of ids and counts only
def run_file_name(date: str, nonce: str) -> str      # runs/<YYYYMMDDTHHMMSSZ>-<sha256(nonce)[:6]>-retro-of-retros.md
def text_file(tid: str) -> str
def text_id(name: str) -> str | None
def group_id(text_ids: list[str]) -> str             # "g-" + sha256(min(text_ids, by bytes))[:8]
def parse_groups(files: dict[str, str]) -> tuple[dict[str, Group], list[str]]   # applies the lowest-id rule
def render_index(proposals: list[Proposal]) -> str
def read_branch(root: Path, ref: str, tracker: str | None = None) -> Branch   # Branch: proposals, runs, groups, problems, newer, marker, ok
```

`parse_proposal` checks, in order: size (`over 20 KB`), front matter (`---\n<json>\n---\n`), `version` (`> VERSION` → a problem starting `NEWER_VERSION`; `< 1` or not an int → malformed), each field's pattern (the problem names the field), `id` matching the file name, `history` entries' `date` against `DATE` and `from`/`to` against `STATES`. A problem string names the file and the field, never the field's value. `read_branch` lists the tree with `git ls-tree -r -z <ref>`, reads each blob with `git cat-file blob`, skips symlinks and anything outside `proposals/`, `runs/`, `groups/`, `INDEX.md` and the marker, and reports every skipped or malformed file.

- [ ] **Step 5: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_store.py` — Expected: PASS.

- [ ] **Step 6: REFACTOR.** Look at the pattern checks: `parse_proposal` and `parse_run` share the front-matter split and the size check; keep one `_front(name, data)` helper. Rerun step 5.

- [ ] **Step 7: commit.**

```bash
git add skills/running-retro-of-retros/SKILL.md tests/test_skill_map.py tests/test_configure.py skills/running-retro-of-retros/scripts/store.py tests/scripts/retro_support.py tests/scripts/test_proposals_store.py
git commit -m "feat(132): the proposals branch formats and field patterns (#132 K12, D27)"
```

---

### Task 2: The two per-run folders: `runfolders.py`

**Tier:** strong — it deletes directories and confines the paths a steered session can name.

**Files:**
- Create: `skills/running-retro-of-retros/scripts/runfolders.py`
- Test: `tests/scripts/test_proposals_runfolders.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- Nonce pattern — mutation: accept 15 hex digits — killed by: `test_proposals_runfolders.py::test_a_malformed_nonce_is_refused[0123456789abcde]` (its match is `"malformed nonce"`, so the fall-through "no run.json" refusal can't pass it; checkpoint C1).
- Age gate — mutation: `> 24h` to `>= 0` — killed by: `::test_cleanup_removes_only_old_nonce_directories`.
- Symlink refusal — mutation: `os.path.isdir` (follows links) instead of `lstat` — killed by: `::test_an_unsafe_folder_stops_before_any_delete[replies-symlink]`.
- Exclude line once — mutation: append every run — killed by: `::test_exclude_holds_the_line_once`.

- Satisfies Spec AC: AC55 (run ids, folders, replies, unsafe folder, cleanup, exclude), AC56 is plan 2 task 5.
- Decisions applied: D29, A24.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_runfolders.py`:

```python
"""#132 runfolders.py: the run's state and replies folders (D29)."""
from __future__ import annotations

import json
import os
import stat
import time
from pathlib import Path

import pytest

from retro_support import git, init_repo

import runfolders  # noqa: E402


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return init_repo(tmp_path / "repo")


def common(repo: Path) -> Path:
    return Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def test_a_new_run_makes_both_folders_private(repo: Path) -> None:
    run = runfolders.create(repo)
    assert len(run.nonce) == 16 and all(c in "0123456789abcdef" for c in run.nonce)
    assert run.state == common(repo) / "retro-of-retros" / run.nonce
    assert run.replies == repo / ".retro-of-retros" / "replies" / run.nonce
    for folder in (run.state, run.replies):
        assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert json.loads((run.state / "run.json").read_text())["nonce"] == run.nonce
    assert not (run.replies / "run.json").exists()


def test_two_runs_get_different_nonces(repo: Path) -> None:
    assert runfolders.create(repo).nonce != runfolders.create(repo).nonce


@pytest.mark.parametrize("nonce", ["0123456789abcde", "0123456789ABCDEF", "../../etc/passwd0", "0123456789abcdefg", ""])
def test_a_malformed_nonce_is_refused(repo: Path, nonce: str) -> None:
    with pytest.raises(runfolders.RunError, match="malformed nonce"):
        runfolders.open_run(repo, nonce)


def test_a_nonce_with_no_run_json_is_refused(repo: Path) -> None:
    other = "0123456789abcdef"
    (common(repo) / "retro-of-retros" / other).mkdir(parents=True)
    with pytest.raises(runfolders.RunError, match="run.json"):
        runfolders.open_run(repo, other)


def test_exclude_holds_the_line_once(repo: Path) -> None:
    (common(repo) / "info").exists() and (common(repo) / "info" / "exclude").unlink()
    runfolders.create(repo)
    runfolders.create(repo)
    lines = (common(repo) / "info" / "exclude").read_text().splitlines()
    assert lines.count("/.retro-of-retros/") == 1
    assert git(repo, "status", "--porcelain") == ""


def test_info_is_created_when_missing(repo: Path) -> None:
    import shutil
    shutil.rmtree(common(repo) / "info", ignore_errors=True)
    runfolders.create(repo)
    assert "/.retro-of-retros/" in (common(repo) / "info" / "exclude").read_text()


def test_misnamed_and_symlinked_replies_are_refused(repo: Path, tmp_path: Path) -> None:
    run = runfolders.create(repo)
    (run.replies / "grouper-1-1.json").write_text("{}")
    (run.replies / "notes.json").write_text("{}")
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    (run.replies / "judge-1-1.json").symlink_to(outside)
    assert runfolders.read_reply(run, "grouper", 1, 1) == "{}"
    with pytest.raises(runfolders.RunError, match="symlink"):
        runfolders.read_reply(run, "judge", 1, 1)
    assert runfolders.unexpected_replies(run) == ["notes.json"]


def test_a_missing_reply_reads_as_none(repo: Path) -> None:
    assert runfolders.read_reply(runfolders.create(repo), "grouper", 1, 1) is None


def age(path: Path, hours: float) -> None:
    old = time.time() - hours * 3600
    os.utime(path, (old, old))


def test_cleanup_removes_only_old_nonce_directories(repo: Path) -> None:
    for base in (repo / ".retro-of-retros" / "replies", common(repo) / "retro-of-retros"):
        base.mkdir(parents=True, exist_ok=True)
        (base / "aaaaaaaaaaaaaaaa").mkdir()
        age(base / "aaaaaaaaaaaaaaaa", 25)
        (base / "bbbbbbbbbbbbbbbb").mkdir()
        age(base / "bbbbbbbbbbbbbbbb", 1)
        (base / "not-a-nonce").mkdir()
        age(base / "not-a-nonce", 48)
    reported = runfolders.cleanup(repo)
    for base in (repo / ".retro-of-retros" / "replies", common(repo) / "retro-of-retros"):
        assert not (base / "aaaaaaaaaaaaaaaa").exists()
        assert (base / "bbbbbbbbbbbbbbbb").exists() and (base / "not-a-nonce").exists()
    assert sum("not-a-nonce" in line for line in reported) == 2


def test_cleanup_never_follows_a_nonce_named_symlink(repo: Path, tmp_path: Path) -> None:
    target = tmp_path / "keep"
    target.mkdir()
    (target / "file").write_text("x")
    base = repo / ".retro-of-retros" / "replies"
    base.mkdir(parents=True)
    link = base / "cccccccccccccccc"
    link.symlink_to(target)
    os.utime(link, (time.time() - 90000,) * 2, follow_symlinks=False)
    runfolders.cleanup(repo)
    assert (target / "file").exists()


@pytest.mark.parametrize("case", ["dot-symlink", "replies-symlink", "state-symlink", "dot-file", "replies-file", "tracked"])
def test_an_unsafe_folder_stops_before_any_delete(repo: Path, tmp_path: Path, case: str) -> None:
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "aaaaaaaaaaaaaaaa").mkdir(parents=True)
    dot = repo / ".retro-of-retros"
    if case == "dot-symlink":
        dot.symlink_to(elsewhere)
    elif case == "replies-symlink":
        dot.mkdir()
        (dot / "replies").symlink_to(elsewhere)
    elif case == "state-symlink":
        (common(repo) / "retro-of-retros").symlink_to(elsewhere)
    elif case == "dot-file":
        dot.write_text("x")
    elif case == "replies-file":
        dot.mkdir()
        (dot / "replies").write_text("x")
    elif case == "tracked":
        (dot / "replies").mkdir(parents=True)
        (dot / "keep").write_text("x")
        git(repo, "add", "-f", ".retro-of-retros/keep")
        git(repo, "commit", "-qm", "tracked")
    age(elsewhere / "aaaaaaaaaaaaaaaa", 30)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.cleanup(repo)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.create(repo)
    assert (elsewhere / "aaaaaaaaaaaaaaaa").exists()


def test_finish_removes_only_this_runs_folders(repo: Path) -> None:
    run, other = runfolders.create(repo), runfolders.create(repo)
    runfolders.finish(run)
    assert not run.state.exists() and not run.replies.exists()
    assert other.state.exists() and other.replies.exists()


def test_finish_refuses_when_the_folder_became_unsafe(repo: Path, tmp_path: Path) -> None:
    run = runfolders.create(repo)
    keep = tmp_path / "keep"
    keep.mkdir()
    import shutil
    shutil.rmtree(repo / ".retro-of-retros" / "replies")
    (repo / ".retro-of-retros" / "replies").symlink_to(keep)
    with pytest.raises(runfolders.RunError, match="unsafe"):
        runfolders.finish(run)
    assert keep.exists()


def test_run_json_records_calls(repo: Path) -> None:
    run = runfolders.create(repo)
    runfolders.record_call(run, "grouper", 1, sent=["0123456789ab:1"], attempt=1)
    runfolders.record_call(run, "grouper", 1, sent=["0123456789ab:1"], attempt=2)
    data = json.loads((run.state / "run.json").read_text())
    assert data["calls"]["grouper"]["1"] == {"sent": ["0123456789ab:1"], "attempts": [1, 2]}
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_runfolders.py` — Expected: FAIL, `No module named 'runfolders'`.

- [ ] **Step 3: GREEN** — `runfolders.py`:

```python
NONCE = re.compile(r"[0-9a-f]{16}")
REPLY = re.compile(r"(grouper|judge)-([1-9][0-9]*)-([12])\.json")
MAX_AGE = 24 * 3600            # A24
class RunError(Exception): ...
@dataclass
class Run: root: Path; nonce: str; state: Path; replies: Path
def common_dir(root) -> Path                       # git rev-parse --path-format=absolute --git-common-dir
def check_safe(root) -> None                       # raises RunError("unsafe ...") per the rule in spec section 1
def create(root) -> Run                            # check_safe, cleanup, exclude once, mkdir 0700 both, run.json
def open_run(root, nonce) -> Run                   # NONCE.fullmatch, run.json with that nonce, check_safe
def read_reply(run, kind, n, attempt) -> str|None  # lstat: refuse symlink and non-regular files
def unexpected_replies(run) -> list[str]
def record_call(run, kind, n, *, sent, attempt) -> None
def load_state(run) -> dict / save_state(run, data) -> None   # run.json, written via a temp file + os.replace
def cleanup(root) -> list[str]                     # reports, never raises for a non-nonce entry; raises when unsafe
def finish(run) -> None                            # check_safe, then remove this run's two folders
```

`check_safe` refuses (`RunError("unsafe: <which>")`) when `<root>/.retro-of-retros`, `<root>/.retro-of-retros/replies` or `<common>/retro-of-retros` exists and `os.lstat` shows a symlink or a non-directory, or `git ls-files --error-unmatch -- .retro-of-retros` exits 0 (tracked). Folders are created with `os.mkdir(path, 0o700)` and then `os.chmod(path, 0o700)` (umask). `cleanup` removes an entry only when its name fully matches `NONCE`, `os.lstat` shows a directory (`stat.S_ISDIR`, not a link), and `time.time() - st_mtime > MAX_AGE`; it uses `shutil.rmtree(path)` on that real directory.

- [ ] **Step 4: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_runfolders.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `create` and `open_run` both call `check_safe` and build the two paths; keep one `_paths(root, nonce)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/runfolders.py tests/scripts/test_proposals_runfolders.py
git commit -m "feat(132): the run's state and replies folders, with safe cleanup (#132 D29)"
```

---

### Task 3: The branch: `fetch` creates, recognises and merges it (`branchops.py`, `proposals.py fetch`)

**Tier:** strong — conditional writes to a ref, merges that must never lose a move.

**Files:**
- Create: `skills/running-retro-of-retros/scripts/branchops.py`, `skills/running-retro-of-retros/scripts/proposals.py` (CLI with `fetch` only)
- Test: `tests/scripts/test_proposals_fetch.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- Absent vs failed fetch — mutation: treat a failed `ls-remote` as "absent" — killed by: `test_proposals_fetch.py::test_a_failed_ls_remote_stops_and_creates_nothing`.
- Create-only root — mutation: `update-ref <ref> <new>` without the empty old value — killed by: `::test_the_root_is_created_only_when_absent` (a branch that appears between check and create is not overwritten).
- Never reset — mutation: `update-ref` to origin's tip on fetch — killed by: `::test_fetch_keeps_an_unpushed_move`.
- Marker check — mutation: skip it — killed by: `::test_a_branch_without_the_marker_is_refused`.

- Satisfies Spec AC: AC24 (first half), AC25, AC26 (fetch's half: the target is checked and printed), AC27 (the leftover worktree), AC37 (second half: an unresolved conflict stops the next run's fetch), AC41 (the target repository), AC51 (label conflict keeps origin's).
- Decisions applied: K4, K5, D9, D27, D28, P2-A11.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_fetch.py`:

```python
"""#132 proposals.py fetch: recognise, create and merge the proposals branch (K4, K5, D9, D28)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin


@pytest.fixture
def pair(tmp_path: Path) -> tuple[Path, Path, Path]:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    b = clone(origin, tmp_path / "b")
    return origin, a, b


def test_no_branch_on_origin_creates_one_orphan_root_with_the_marker(pair) -> None:
    origin, a, _ = pair
    out = proposals(a, "fetch").stdout
    assert "created" in out
    assert git(a, "rev-list", "--count", BRANCH) == "1"
    assert git(a, "rev-list", "--max-parents=0", BRANCH) == git(a, "rev-parse", BRANCH)
    assert set(branch_files(a)) == {".retrospective-proposals", "INDEX.md"}
    assert git(a, "merge-base", "main", BRANCH, check=False) == ""


def test_the_root_is_created_only_when_absent(pair) -> None:
    _, a, _ = pair
    proposals(a, "fetch")
    before = git(a, "rev-parse", BRANCH)
    proposals(a, "fetch")
    assert git(a, "rev-parse", BRANCH) == before


def test_a_failed_ls_remote_stops_and_creates_nothing(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    broken = tmp_path / "broken-ssh.sh"
    broken.write_text("#!/bin/sh\necho 'connection refused' >&2\nexit 255\n")
    broken.chmod(0o755)
    git(a, "config", "core.sshCommand", str(broken))
    result = proposals(a, "fetch", rc=1)
    assert "fetch failed" in result.stderr
    assert git(a, "rev-parse", "--verify", "--quiet", BRANCH, check=False) == ""


def test_fetch_prints_the_target_and_refuses_another_push_repository(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    out = proposals(a, "fetch").stdout
    assert "target o/n" in out and "://" not in out and "@" not in out
    git(a, "remote", "set-url", "--push", "origin", "ssh://git@github.com/o/other.git")
    result = proposals(a, "fetch", rc=2)
    assert "o/other" in result.stderr and "://" not in result.stderr


def test_a_branch_without_the_marker_is_refused(pair) -> None:
    _, a, _ = pair
    git(a, "checkout", "-q", "--orphan", BRANCH)
    git(a, "rm", "-rq", "--cached", ".")
    (a / "other.txt").write_text("not ours")
    git(a, "add", "other.txt")
    git(a, "commit", "-qm", "someone else's branch")
    git(a, "push", "-q", "origin", BRANCH)
    git(a, "checkout", "-q", "-f", "main")
    result = proposals(a, "fetch", rc=2)
    assert "marker" in result.stderr


def test_fetch_keeps_an_unpushed_move(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    local = commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    commit_files(a, {"runs/x.md": "---\n{}\n---\n"}, "a moves on")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    assert git(b, "merge-base", "--is-ancestor", local, BRANCH) == ""
    files = branch_files(b)
    assert '"state": "deferred"' in files["proposals/20261212-abcdef.md"] and "runs/x.md" in files


def test_two_moves_of_one_proposal_conflict_and_nothing_is_resolved(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta(state="rejected"))}, "reject")
    git(a, "push", "-q", "origin", BRANCH)
    before = git(b, "rev-parse", BRANCH)
    commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    after_local = git(b, "rev-parse", BRANCH)
    result = proposals(b, "fetch", rc=1)
    assert "conflict" in result.stderr and "20261212-abcdef" in result.stderr
    assert git(b, "rev-parse", BRANCH) == after_local != before
    assert git(b, "worktree", "list").count("\n") == 0


def test_a_label_conflict_keeps_origins_label(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"groups/g-00000001/label": "origin label", "groups/g-00000001/0123456789ab-1": ""}, "a")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"groups/g-00000001/label": "local label", "groups/g-00000001/0123456789ab-2": ""}, "b")
    proposals(b, "fetch")
    files = branch_files(b)
    assert files["groups/g-00000001/label"] == "origin label"
    assert {"groups/g-00000001/0123456789ab-1", "groups/g-00000001/0123456789ab-2"} <= set(files)


def test_an_index_conflict_is_regenerated(pair) -> None:
    _, a, b = pair
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    proposals(b, "fetch")
    commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa")), "INDEX.md": "a\n"}, "a")
    git(a, "push", "-q", "origin", BRANCH)
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb")), "INDEX.md": "b\n"}, "b")
    proposals(b, "fetch")
    index = branch_files(b)["INDEX.md"]
    assert "20261212-aaaaaa" in index and "20261212-bbbbbb" in index


def test_a_leftover_worktree_is_removed_at_start(pair) -> None:
    _, a, _ = pair
    proposals(a, "fetch")
    common = Path(git(a, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    left = common / "retro-proposals-wt-deadbeef"
    git(a, "worktree", "add", "-q", "--detach", str(left), BRANCH)
    proposals(a, "fetch")
    assert not left.exists()
    assert "retro-proposals-wt-" not in git(a, "worktree", "list")


def test_with_no_origin_the_branch_is_local_and_the_run_says_so(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "solo")
    out = proposals(a, "fetch").stdout
    assert "no origin" in out and git(a, "rev-parse", "--verify", BRANCH)


def test_fetch_never_touches_the_checkout(pair) -> None:
    _, a, _ = pair
    (a / "app.py").write_text("x = 2\n")
    git(a, "add", "app.py")
    (a / "app.py").write_text("x = 3\n")
    head, status = git(a, "rev-parse", "HEAD"), git(a, "status", "--porcelain")
    proposals(a, "fetch")
    assert git(a, "rev-parse", "HEAD") == head and git(a, "status", "--porcelain") == status
    assert git(a, "symbolic-ref", "HEAD") == "refs/heads/main"
```

(`git merge-base --is-ancestor` exits 0 when `local` is an ancestor and 1 when not; `git()` with its default `check=True` asserts exit 0, so the line fails when the local move was dropped.)

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_fetch.py` — Expected: FAIL (`proposals.py` doesn't exist).

- [ ] **Step 3: GREEN** — `branchops.py` interfaces:

```python
WT_PREFIX = "retro-proposals-wt-"
class BranchError(Exception): code: int        # 1 git failed, 2 can't go on as asked
def remove_leftover_worktrees(root) -> None      # every <common>/retro-proposals-wt-* : worktree remove --force; prune
@contextmanager
def worktree(root, ref=BRANCH) -> Path           # <common>/retro-proposals-wt-<random>, removed in finally
def remote_state(root) -> str                    # "none" (no origin) | "absent" | "present"; ls-remote via changes.run(network=True); failure -> BranchError(1, "fetch failed")
def create_root(root) -> str                     # hash-object the marker and INDEX.md, mktree, commit-tree, update-ref refs/heads/<BRANCH> <new> "" (create-only)
def fetch(root) -> list[str]                     # messages; see below
def merge_origin(root, wt) -> list[str]          # git merge --no-ff --no-edit refs/remotes/origin/<BRANCH> in the worktree; on conflict see below
```

`fetch`: remove leftover worktrees; with an `origin`, run K8's `push_target` first (task 4 defines it; in this task, define `normalise` and `push_target` here and task 4 reuses them) and print `target <owner>/<name>`, refusing with exit 2 when the push URL names another repository (spec step 1); `remote_state`; "absent" or "none" and no local branch → `create_root`; "present" → `git fetch origin +refs/heads/<BRANCH>:refs/remotes/origin/<BRANCH>` (network); with no local branch, `update-ref refs/heads/<BRANCH> <origin tip> ""`; check the marker on the local branch and on origin's (`git cat-file -e <ref>:.retrospective-proposals`), refusing with exit 2 when either lacks it; then, if local is not an ancestor of origin's or vice versa, merge in a worktree. In the merge: files under `groups/*/label` in conflict take origin's side (`git checkout --theirs -- <path>`, D28); `INDEX.md` in conflict is regenerated from the merged proposals; any conflict in `proposals/` aborts the merge (`git merge --abort`), leaves the local ref unchanged, and exits 1 naming each conflicting proposal id and both sides' `state` (D9); the merge commit's message is `merge origin's proposals`. If local is an ancestor of origin's, fast-forward with `update-ref <ref> <origin> <local>`. Never `reset`, never `--force`.

`proposals.py`: `argparse` with subcommands; only `fetch` in this task; exit codes 0 done, 1 git failed or conflict, 2 can't go on (bad marker, newer format). Every message starts `proposals:`.

- [ ] **Step 4: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_fetch.py tests/scripts/test_proposals_store.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `fetch` and the later `push` share "fetch origin's branch into the remote-tracking ref"; keep it as `branchops.fetch_ref(root)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/branchops.py skills/running-retro-of-retros/scripts/proposals.py tests/scripts/test_proposals_fetch.py
git commit -m "feat(132): proposals.py fetch creates, recognises and merges the branch, never resetting (#132 K4 K5 D9)"
```

---

### Task 4: Pushing: the target check, the overlap check and rollback, one retry (`proposals.py push`)

**Tier:** strong — conditional ref updates across two clones; a push to the wrong place is a one-way door.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/branchops.py`, `skills/running-retro-of-retros/scripts/proposals.py` (`push`)
- Test: `tests/scripts/test_proposals_push.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- URL comparison — mutation: compare hosts only — killed by: `test_proposals_push.py::test_push_refuses_another_repository`.
- Normalisation — mutation: keep the credential when parsing — killed by: `::test_token_and_ssh_forms_name_the_same_repository`.
- Overlap rollback — mutation: `update-ref` to origin's tip — killed by: `::test_overlap_rollback_keeps_a_decide_commit`.
- One retry — mutation: retry in a loop — killed by: `::test_a_second_rejection_stops_after_one_retry`.

- Satisfies Spec AC: AC23, AC24 (second half), AC26, AC27 (timeout), AC37 (first half).
- Decisions applied: K5, K8, D9, A20, P2-A11.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_push.py`:

```python
"""#132 proposals.py push: K8's target check, K5's overlap check and rollback, D9's conflict stop."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from retro_support import BRANCH, NOW, branch_files, clone, commit_files, git, init_repo, meta, proposal_text, proposals, with_origin

import branchops  # noqa: E402
import store  # noqa: E402


@pytest.fixture
def pair(tmp_path: Path) -> tuple[Path, Path, Path]:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def run_file(nonce: str, changes: list[str]) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": c, "target": c, "blob": "c" * 40} for c in changes]}
    return store.run_file_name(NOW, nonce), store.render_run(data)


@pytest.mark.parametrize("fetch_url, push_url, same", [
    ("https://token@github.com/o/n.git", "git@github.com:o/n", True),
    ("https://github.com/o/n/", "ssh://git@github.com/o/n.git", True),
    ("https://github.com/o/n.git", "https://github.com/o/other.git", False),
    ("https://github.com/o/n.git", "https://GitHub.com/o/n.git", True),
    ("https://gitlab.com/g/sub/n.git", "git@gitlab.com:g/sub/n.git", True),
    ("https://gitlab.com/g/sub/n.git", "git@gitlab.com:g/n.git", False),
])
def test_token_and_ssh_forms_name_the_same_repository(fetch_url: str, push_url: str, same: bool) -> None:
    a, b = branchops.normalise(fetch_url), branchops.normalise(push_url)
    assert a is not None and b is not None and (a == b) is same


@pytest.mark.parametrize("url", ["https://github.com:8443/o/n.git", "file:///x/y", "not a url", "git@host"])
def test_a_url_that_does_not_parse_refuses(url: str) -> None:
    assert branchops.normalise(url) is None


def test_push_refuses_another_repository(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    git(a, "remote", "set-url", "origin", "https://github.com/o/n.git")
    git(a, "remote", "set-url", "--push", "origin", "https://token@github.com/o/other.git")
    result = proposals(a, "push", rc=2)
    assert "o/n" in result.stderr and "o/other" in result.stderr and "token" not in result.stderr + result.stdout
    assert "https://" not in result.stderr + result.stdout


def test_only_owner_and_name_are_printed(pair) -> None:
    origin, a, _ = pair
    from retro_support import fake_ssh
    git(a, "remote", "set-url", "origin", "ssh://tokenuser@github.com/o/n.git")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    result = proposals(a, "push")
    printed = result.stdout + result.stderr
    assert "target o/n" in printed
    assert "tokenuser" not in printed and "://" not in printed and "@" not in printed


def test_no_variable_or_flag_skips_the_target_check(pair, tmp_path: Path) -> None:
    _, a, _ = pair
    git(a, "remote", "set-url", "--push", "origin", str(tmp_path / "elsewhere.git"))
    for env in ({}, {"RETRO_SKIP_TARGET": "1"}, {"RETRO_TEST": "1"}):
        assert proposals(a, "push", rc=2, env=env).returncode == 2


def test_a_plain_push_sends_local_commits(pair) -> None:
    origin, a, _ = pair
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    proposals(a, "push")
    assert git(origin, "rev-parse", BRANCH) == git(a, "rev-parse", BRANCH)


def test_a_rejected_push_fetches_merges_and_retries_once(pair) -> None:
    origin, a, b = pair
    commit_files(a, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa"))}, "a")
    proposals(a, "push")
    commit_files(b, {"proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"))}, "b")
    proposals(b, "push")
    files = branch_files(origin)
    assert {"proposals/20261212-aaaaaa.md", "proposals/20261212-bbbbbb.md"} <= set(files)


def test_a_second_rejection_stops_after_one_retry(pair, monkeypatch) -> None:
    calls = []
    real = branchops.push_once

    def always_rejected(root):
        calls.append(1)
        return "rejected"
    monkeypatch.setattr(branchops, "push_once", always_rejected)
    _, a, _ = pair
    with pytest.raises(branchops.BranchError):
        branchops.push(a, before=None)
    assert len(calls) == 2


def test_two_clones_overlap_drops_the_second_run(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    before = git(b, "rev-parse", BRANCH)
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change, "e" * 40])
    commit_files(b, {name_b: text_b}, "run b")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before
    assert proposals(b, "push").returncode == 0


def test_overlap_rollback_keeps_a_decide_commit(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    decide = commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "decide")
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change])
    commit_files(b, {name_b: text_b}, "run b")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=decide)
    assert git(b, "rev-parse", BRANCH) == decide


def test_the_overlap_check_runs_after_a_merge_too(pair) -> None:
    origin, a, b = pair
    change = "d" * 40
    before = git(b, "rev-parse", BRANCH)
    name_b, text_b = run_file("bbbbbbbbbbbbbbbb", [change])
    commit_files(b, {name_b: text_b}, "run b")
    name, text = run_file("aaaaaaaaaaaaaaaa", [change])
    commit_files(a, {name: text}, "run a")
    proposals(a, "push")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before


def test_a_proposal_conflict_aborts_and_keeps_the_local_move(pair) -> None:
    origin, a, b = pair
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    proposals(a, "push")
    proposals(b, "fetch")
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta(state="rejected"))}, "reject")
    proposals(a, "push")
    local = commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    result = proposals(b, "push", rc=1)
    assert "conflict" in result.stderr and "rejected" in result.stderr and "deferred" in result.stderr
    assert git(b, "rev-parse", BRANCH) == local
    assert '"state": "rejected"' in branch_files(origin)["proposals/20261212-abcdef.md"]


def test_no_command_ever_forces(pair, monkeypatch) -> None:
    """Every git call goes through branchops.git_argv; record them over a fetch, a conflicting push and a rollback."""
    seen: list[list[str]] = []
    real = branchops.git_argv

    def spy(root, *args, **kw):
        seen.append(list(args))
        return real(root, *args, **kw)
    monkeypatch.setattr(branchops, "git_argv", spy)
    origin, a, b = pair
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    branchops.push(a, before=None)
    commit_files(b, {"proposals/20261212-abcdef.md": proposal_text(meta(state="deferred"))}, "defer")
    with pytest.raises(branchops.BranchError):
        branchops.push(b, before=None)
    for args in seen:
        joined = " ".join(args)
        assert "reset" not in args and "-X" not in args and "--force-with-lease" not in joined, args
        if args and args[0] == "push":
            assert not any(arg.startswith("+") for arg in args), args   # a fetch's +refspec into origin/* is fine
        if "--force" in args or "-f" in args:
            assert args[:2] == ["worktree", "remove"], args
    assert seen, "the spy saw no git call: every call must go through branchops.git_argv"


def test_a_hung_remote_stops_within_the_timeout(pair, monkeypatch) -> None:
    import changes
    monkeypatch.setattr(changes, "NETWORK_TIMEOUT", 2)
    _, a, _ = pair
    script = a.parent / "hang.sh"
    script.write_text("#!/bin/sh\nsleep 30\n")
    script.chmod(0o755)
    git(a, "config", "core.sshCommand", str(script))
    git(a, "remote", "set-url", "origin", "ssh://git@github.com/o/n.git")
    import time
    start = time.monotonic()
    with pytest.raises(branchops.BranchError):
        branchops.fetch(a)
    assert time.monotonic() - start < 20


def test_with_no_origin_push_keeps_the_branch_local(tmp_path: Path) -> None:
    solo = init_repo(tmp_path / "solo")
    proposals(solo, "fetch")
    commit_files(solo, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    assert "no origin; the branch stays local" in proposals(solo, "push").stdout


def test_a_push_the_origin_declines_is_reported_and_not_retried(pair, tmp_path: Path) -> None:
    origin, a, _ = pair
    hook = origin / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho 'branch creation restricted' >&2\nexit 1\n")
    hook.chmod(0o755)
    commit_files(a, {"proposals/20261212-abcdef.md": proposal_text(meta())}, "add")
    result = proposals(a, "push", rc=1)
    assert "refused" in result.stderr
```

`test_no_command_ever_forces` spies on `branchops.git_argv`, the one function every git call in `branchops.py` and `proposals.py` goes through (network calls pass `network=True` to it, which uses `changes.run`), and allows `--force` only in `worktree remove`. The fixture origins also set `receive.denyNonFastForwards` and `receive.denyDeletes`, so a forced push fails every pushing test as well (P2-R1).

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_push.py` — Expected: FAIL (`push`, `normalise` don't exist).

- [ ] **Step 3: GREEN** — `branchops.py` additions:

```python
def normalise(url: str) -> tuple[str, str] | None    # (host lowercased, "owner/name[/...]"); https://[cred@]host/path, ssh://[user@]host/path, user@host:path; strip one trailing "/", one ".git"; a port, file://, a bare path or no path segment -> None
def push_target(root) -> str                          # fetch URL: git config --get remote.origin.url; push URL: git remote get-url --push origin; both must parse and be equal, else BranchError(2, "push target <a> is not <b>") printing only owner/name
def covered_changes(root, ref) -> dict[str, str]       # change -> run file name, from every runs/*.md on ref
def overlap(root, local_before, local_after, origin_ref) -> list[str]   # changes covered both by a run file added between before..after and by a run file on origin's ref
def push_once(root) -> str                             # "ok" | "rejected" (non-fast-forward: fetch, merge, retry once) | "refused" (the remote declined, any push: reported, never retried); changes.run(..., network=True)
# push prints `target <owner>/<name>` (from push_target) before it pushes; with no origin it prints
# "proposals: no origin; the branch stays local" and returns without pushing (A20)
def push(root, *, before: str | None) -> list[str]    # the K5 sequence below
def git_argv(root, *args, network=False) -> subprocess.CompletedProcess   # the only way branchops and proposals run git
```

`push_target` has no bypass: no environment variable, flag or path form skips it (`test_no_variable_or_flag_skips_the_target_check`). Tests reach their local bare origins through `retro_support.fake_ssh`, an `ssh://git@github.com/o/n.git` URL whose `core.sshCommand` runs git's command against the bare repository, so the real check runs on every test push.

`push` sequence: `push_target`; if `before` is given, run the overlap check against origin's tip; `push_once`; on "rejected": `fetch_ref`, overlap check again (before merging), merge in a worktree (D9 abort as in task 3), overlap check after the merge, `push_once` once more; any overlap → `update-ref refs/heads/<BRANCH> <before> <current>` and `BranchError(1, "overlap: ...")` naming the changes; "refused" on the branch's first push → `BranchError(1, "origin refused the push ... not retried")`. `proposals.py push` calls `push(root, before=None)` (a person's push after a failed run: no run commit to drop).

- [ ] **Step 4: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_push.py tests/scripts/test_proposals_fetch.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `fetch` and `push` share the merge-with-D9-rules code; keep one `merge_origin`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/branchops.py skills/running-retro-of-retros/scripts/proposals.py tests/scripts/test_proposals_push.py
git commit -m "feat(132): proposals.py push checks the target and overlaps, retries once, never forces (#132 K5 K8 D9)"
```

---

### Task 5: The checks `record` makes on every string it writes: `checks.py` (K1, K2, K18, rule fields)

**Tier:** strong — the privacy and injection controls on what is pushed.

**Files:**
- Create: `skills/running-retro-of-retros/scripts/checks.py`
- Test: `tests/scripts/test_proposals_checks.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- 8-word threshold — mutation: `>= 8` to `>= 9` — killed by: `test_proposals_checks.py::test_eight_shared_words_are_refused` (exactly 8 refused, 7 allowed).
- Token rule — mutation: drop the "three or more digits" clause — killed by: `::test_a_copied_secret_or_path_is_refused[order-12345]`.
- K18 on structured fields — mutation: check only `body` — killed by: `::test_a_forged_target_or_owner_is_refused`.
- K18 exemptions — mutation: exempt every `target` without checking it first — killed by: `::test_a_forged_target_or_owner_is_refused[target]` (prose repeating it is still refused).

- Satisfies Spec AC: AC20, AC21, AC38 (the five fields), AC43 (write side), AC47, AC50 (label), AC56.
- Decisions applied: K1, K2, K18, A16, A17, P2-A7, P1-A6.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_checks.py`:

```python
"""#132 checks.py: K1, K2, K18 and the rule fields, on what record writes."""
from __future__ import annotations

import pytest

import checks  # noqa: E402
from retro_support import REPO  # noqa: F401  (puts the scripts folder on sys.path)

INPUTS = ["the reviewer found that the cache was never invalidated after a write to the store",
          "token sk-abcdefghijklmnopqrstuvwxyz0123 leaked in /home/x/notes.txt",
          "order-12345 and a=b were mentioned"]
TREE = {"skills/a/SKILL.md", "docs/specs/2026-12-11-132-retro-of-retros.md"}
COMMITS = {"a" * 40}


def draft(**fields: object) -> dict:
    base = {"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
            "evidence": {"items": ["80", "93"], "changes": ["a" * 40], "texts": ["0123456789ab:1"], "groups": []},
            "body": "Invalidate caches on write.", "diff": "",
            "rule": {"rule": "Writes invalidate the cache.", "scope": "skills/a/SKILL.md",
                     "verified_by": "a contract test", "provenance": "items 80 and 93"},
            "links": [], "feedback": None}
    base.update(fields)
    return base


def problems(d: dict) -> list[str]:
    return checks.draft_problems(d, inputs=INPUTS, tree=TREE, commits=COMMITS)


def test_a_clean_draft_passes() -> None:
    assert problems(draft()) == []


@pytest.mark.parametrize("copied", ["sk-abcdefghijklmnopqrstuvwxyz0123", "/home/x/notes.txt", "order-12345", "a=b"])
def test_a_copied_secret_or_path_is_refused(copied: str) -> None:
    out = problems(draft(body=f"See {copied} for details."))
    assert out and copied not in " ".join(out)


def test_eight_shared_words_are_refused() -> None:
    eight = "the cache was never invalidated after a write"
    seven = "the cache was never invalidated after a"
    assert problems(draft(body=f"Note: {eight.upper()}."))
    assert problems(draft(body=f"Note: {seven}.")) == []


def test_a_copied_run_ending_in_a_full_stop_is_refused() -> None:
    assert problems(draft(body="Note that the cache was never invalidated after a write."))


def test_words_split_on_quotes_and_brackets() -> None:
    assert problems(draft(body="(the) `cache` 'was' [never] \"invalidated\" after a write"))


def test_a_path_in_the_tree_and_a_repo_commit_pass() -> None:
    assert problems(draft(body=f"Edit skills/a/SKILL.md, as in {'a' * 40}.")) == []


@pytest.mark.parametrize("missing", ["rule", "scope", "verified_by", "provenance"])
def test_a_rule_missing_a_field_is_refused(missing: str) -> None:
    rule = dict(draft()["rule"])
    del rule[missing]
    assert any(missing in p for p in problems(draft(rule=rule)))


def test_a_rule_with_no_owner_is_refused() -> None:
    assert any("owner" in p for p in problems(draft(owner=None)))


@pytest.mark.parametrize("field, value", [("target", "../x"), ("target", "/abs"), ("kind", "idea"),
                                          ("owner", "me@example.com")])
def test_structured_fields_must_match_their_patterns(field: str, value: str) -> None:
    assert any(field in p for p in problems(draft(**{field: value})))


@pytest.mark.parametrize("token", ["ghp_" + "a1" * 18, "AKIAABCDEFGHIJKLMNOP", "-----BEGIN PRIVATE KEY-----",
                                   "Zm9vYmFyMTIzNDU2Nzg5MGFiY2Rl", "xoxb-1234-abcd"])
def test_secret_shaped_tokens_are_refused_in_every_field(token: str) -> None:
    for field in ("body", "diff"):
        out = problems(draft(**{field: f"x {token} y"}))
        assert out and token not in " ".join(out), (field, out)
    rule = dict(draft()["rule"], scope=f"x {token}")
    assert problems(draft(rule=rule))


@pytest.mark.parametrize("field, value", [("target", "docs/ghp_" + "a1" * 18), ("owner", "ghp_" + "a1" * 18),
                                          ("owner", "AKIAABCDEFGHIJKLMNOP")])
def test_a_forged_target_or_owner_is_refused(field: str, value: str) -> None:
    d = draft(**{field: value})
    if field == "target":
        d["body"] = f"Edit {value}."
    out = problems(d)
    assert out and value not in " ".join(out)


def test_a_new_dated_target_passes_and_its_prose_repeat_is_exempt() -> None:
    target = "docs/specs/2026-12-11-133-new-thing.md"
    assert problems(draft(target=target, body=f"Create {target}.")) == []


def test_a_secret_like_label_is_refused() -> None:
    assert checks.label_problems("cache bug ghp_" + "a1" * 18, inputs=INPUTS, tree=TREE, commits=COMMITS)
    assert checks.label_problems("sk-abcdefghijklmnopqrstuvwxyz0123", inputs=INPUTS, tree=TREE, commits=COMMITS)
    assert checks.label_problems("cache invalidation on write", inputs=INPUTS, tree=TREE, commits=COMMITS) == []


def test_a_label_copying_a_path_is_refused() -> None:
    assert checks.label_problems("see /home/x/notes.txt", inputs=INPUTS, tree=TREE, commits=COMMITS)


def test_skill_feedback_takes_only_the_allowlist() -> None:
    ok = draft(kind="skill-feedback", target="skills/a/SKILL.md", body="", diff="", rule=None,
               feedback={"lens": "data-integrity", "kind": "lens-gap", "counts": {"items": 2, "changes": 3},
                         "labels": ["item-1", "item-2"]})
    assert problems(ok) == []
    for bad in ({"body": "free text"}, {"feedback": {**ok["feedback"], "question": "What breaks?"}},
                {"feedback": {**ok["feedback"], "labels": ["acme-client"]}},
                {"feedback": {**ok["feedback"], "repository": "o/n"}}):
        assert problems({**ok, **bad}), bad


def test_a_body_over_20_kb_is_refused() -> None:
    assert any("20 KB" in p for p in problems(draft(body="word " * 4100)))
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_checks.py` — Expected: FAIL, `No module named 'checks'`.

- [ ] **Step 3: GREEN** — `checks.py`:

```python
SPLIT = re.compile(r"[\s`'\"()\[\]{}<>]+")             # K1's word splitter (white space, backticks, quotes, brackets)
EDGE = ".,;:!?"                                         # stripped from both ends of every word and token before comparing
RUN_WORDS = 8                                           # K1, A24
SECRET_PREFIXES = ("sk-", "ghp_", "gho_", "ghs_", "github_pat_")
SLACK = re.compile(r"xox[abprs]-")
AWS = re.compile(r"AKIA[0-9A-Z]{16}")
LONG_RUN = re.compile(r"[A-Za-z0-9+/=_-]{24,}")         # K18, A24
PIECES = re.compile(r"[a-z0-9]{1,12}(-[a-z0-9]{1,12})+(\.[a-z0-9]+)?")   # K18's file-name exemption (segments only)
FREE_PROSE = ("body", "diff", ("rule", "rule"), ("rule", "scope"), ("rule", "verified_by"), ("rule", "provenance"))
FEEDBACK_KEYS = ("lens", "kind", "counts", "labels")
NEUTRAL = re.compile(r"[a-z]+-[0-9]+")

def words(text) -> list[str]                         # lowercased tokens by SPLIT, each stripped of EDGE at both ends
def shares_run(text, inputs, n=RUN_WORDS) -> bool     # any n consecutive words of text appear consecutively in an input
def copied_tokens(text, inputs, tree, commits) -> bool   # a token in text that is in an input and is >= 16 chars, or holds / \ @ : =, or 3+ digits; exempt: paths in tree, commits
def secret_tokens(text, tree, commits, allowed=()) -> bool   # K18's rules; exempt as K18 says
def target_problems(target, tree) -> list[str]        # store.target_ok, then K18 per segment (PIECES exempt from LONG_RUN only)
def draft_problems(d, *, inputs, tree, commits) -> list[str]
def label_problems(label, *, inputs, tree, commits) -> list[str]   # inputs are the texts and block questions, never the labels themselves
```

`draft_problems`: kind, target and owner patterns (`store`); `rule` drafts need all four `rule` fields and an `owner`; every free-prose field: K1 (`shares_run`, `copied_tokens`) and K18 (`secret_tokens`, with the draft's own `target` allowed only if `target_problems` returned nothing); `owner` through K18 too; body plus diff ≤ 20 KB (`store.MAX_BYTES`); `skill-feedback`: `body`, `diff` and `rule` empty, `feedback` keys exactly `FEEDBACK_KEYS`, `lens` a lens name, `kind` in `store.KINDS`, `counts` a dict of names to whole numbers, `labels` all `NEUTRAL`. Each problem names the field and the rule ("K1: shares 8 words with an input text"), never the text.

- [ ] **Step 4: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_checks.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `copied_tokens` and `secret_tokens` both tokenise with `SPLIT`; share `tokens(text)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/checks.py tests/scripts/test_proposals_checks.py
git commit -m "feat(132): the checks record makes on every string it writes, K1 K2 K18 (#132)"
```

---

### Task 6: `record` validates the judge's replies against `window.json` and the branch (no writes yet)

**Tier:** strong — trust checks and D7's thresholds decide what reaches the push.

**Files:**
- Create: `skills/running-retro-of-retros/scripts/recordplan.py` (pure: inputs in, an `Outcome` out)
- Test: `tests/scripts/test_proposals_record.py` (validation half)

**Callers that move with this task:** none.

**Reviewer looks at:**
- Cited ids — mutation: skip the text-id check — killed by: `test_proposals_record.py::test_unknown_cited_ids_are_refused[texts]`.
- D7 — mutation: `>` to `>=` on `items_at` — killed by: `::test_d7_is_recomputed_whatever_the_judge_claims` (2 items vs `items_at: 2` held back).
- D7's finish time — mutation: compare dates as strings of different forms — killed by: none; **equivalent** (checkpoint C3): `check_window` and `store` accept only `store.DATE`'s one form (`YYYY-MM-DDTHH:MM:SSZ`), so string order and time order agree on every input that reaches the comparison. `::test_a_reopen_needs_a_change_finished_after_the_rejection` and `::test_a_change_finished_at_the_rejection_time_is_not_after_it` pin the comparison itself (`>` against `>=`).
- Moves — mutation: allow `accepted` — killed by: `::test_the_routine_may_not_accept`.

- Satisfies Spec AC: AC14 and AC39 (record side), AC17, AC18, AC19 (record side), AC38 (High marking), AC42.
- Decisions applied: D7, K13, K14, A15, A18, P2-A5, P2-A6, P2-A9, P2-A10.
- **Test retention:** **Permanent**.

- [ ] **Step 1: the two schemas** (written into `recordplan.py`'s docstring and into the test as constants):

```python
WINDOW_SCHEMA_EXAMPLE = {
    "version": 1, "nonce": "0123456789abcdef", "first_run": False,
    "covered": [{"change": "c1" * 20, "target": "c1" * 20, "blob": "b1" * 20}],
    "previous": "runs/20261205T100000Z-aaaaaa-retro-of-retros.md",
    "counts": {}, "rates": {}, "trends": {},
    "changes": {"c1" * 20: {"items": ["80"], "finished": "2026-12-10T09:00:00Z"}},   # every noted change (K10)
    "texts": {"0123456789ab:1": "full text"},              # every text given to the agents, full (K1)
    "questions": ["Did the lens ask about caches?"],       # block questions given to the judge
    "text_changes": {"0123456789ab:1": ["c1" * 20]},       # which changes each text came from
    "groups": {"g-00000001": {"label": "cache bugs", "texts": ["0123456789ab:1"], "new": True, "changed": True,
                              "items": ["80"], "changes": ["c1" * 20], "unjudged": False}},
    "proposals": [{"id": "20261201-abcdef", "state": "rejected", "kind": "rule", "target": "skills/a/SKILL.md",
                   "items": 2, "changes": 2, "excerpt": "first 300 characters of the body"}],
    "judged": ["g-00000001"], "unjudged": [], "unsent": [], "failed_blocks": [], "changed_notes": [],
    "left_out": {"groups": 0, "proposals": 0}, "catch_up": {"done": 0, "remaining": 0},
    "candidates": {"changes": {}, "lens_gaps": {}, "missed": {}, "friction": {}},
}
JUDGE_SCHEMA_EXAMPLE = {
    "drafts": [{"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
                "evidence": {"items": ["80", "93"], "changes": ["c1" * 20, "c2" * 20],
                             "texts": ["0123456789ab:1"], "groups": ["g-00000001"]},
                "body": "...", "diff": "", "rule": {"rule": "...", "scope": "...", "verified_by": "...",
                                                    "provenance": "..."},
                "links": [], "feedback": None}],
    "matches": [{"proposal": "20261201-abcdef", "evidence": {"items": [...], "changes": [...], "texts": [...],
                                                             "groups": [...]}}],
    "judged": ["g-00000001"],
}
```

`recordplan.check_window(obj) -> list[str]` requires every top-level key of `WINDOW_SCHEMA_EXAMPLE` (listed in `WINDOW_KEYS`, with `candidates` among them) with the same JSON type as the example's value (so `previous` is `""` on a first run, never `null`), and for every entry of `groups` the keys `label`, `texts`, `new`, `changed`, `items`, `changes`, `unjudged`; it checks `nonce` against `[0-9a-f]{16}`, change ids against `changes.FULL`/`PAIR`, text ids against `store.TEXT_ID` and group ids against `store.GROUP`. Every fixture in plans 2, 4 and 5 that writes a `window.json` starts from `copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)` and overrides keys; `record` refuses a `window.json` it rejects, and plan 4's `select` and plan 5's `group` and `judge` tests assert `check_window(window) == []` on what they write, so the contract can't drift between plans (risk-assessor R5).

- [ ] **Step 2: RED tests** (validation half) in `tests/scripts/test_proposals_record.py`:

```python
"""#132 record: validation against window.json and the branch (AC17-AC19, AC38, AC42), then the write (AC22...)."""
from __future__ import annotations

import copy
import pytest

import recordplan  # noqa: E402
import store  # noqa: E402
from retro_support import NOW, meta

C1, C2, C3 = "c1" * 20, "c2" * 20, "c3" * 20
TREE = {"skills/a/SKILL.md", "RISK.md", "hooks/x"}


def window(**over) -> dict:
    w = copy.deepcopy(recordplan.WINDOW_SCHEMA_EXAMPLE)
    w["changes"] = {C1: {"items": ["80"], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": ["93"], "finished": "2026-12-11T09:00:00Z"},
                    C3: {"items": ["99"], "finished": "2026-12-12T09:00:00Z"}}
    w["texts"] = {"0123456789ab:1": "the cache was stale", "0123456789ab:2": "cache again"}
    w.update(over)
    return w


def d(**over) -> dict:
    base = {"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
            "evidence": {"items": ["80", "93"], "changes": [C1, C2], "texts": ["0123456789ab:1"], "groups": ["g-00000001"]},
            "body": "Invalidate on write.", "diff": "",
            "rule": {"rule": "Writes invalidate.", "scope": "skills/a/SKILL.md", "verified_by": "a test",
                     "provenance": "items 80 and 93"}, "links": [], "feedback": None}
    base.update(over)
    return base


def plan(judge: dict, *, w: dict | None = None, existing: list | None = None, first_run: bool = False):
    w = w or window(first_run=first_run)
    props = {p.meta["id"]: p for p in (existing or [])}
    return recordplan.plan(w, [judge], props, tree=TREE, commits={C1, C2, C3}, risk_paths=["hooks/**"],
                           overlay="RISK.md", now=NOW)


def test_the_window_example_passes_its_own_check_and_a_bad_one_fails() -> None:
    assert recordplan.check_window(window()) == []
    bad = window()
    bad["changes"]["not-hex"] = {"items": [], "finished": "x"}
    del bad["texts"]
    assert len(recordplan.check_window(bad)) >= 2
    for key in recordplan.WINDOW_KEYS:
        missing = window()
        del missing[key]
        assert any(key in p for p in recordplan.check_window(missing)), key
    group = window()
    del group["groups"]["g-00000001"]["items"]
    assert any("items" in p for p in recordplan.check_window(group))


def test_a_first_run_window_has_an_empty_previous_and_null_is_refused() -> None:
    first = window(first_run=True)
    first["previous"] = ""
    assert recordplan.check_window(first) == []
    first["previous"] = None
    assert any("previous" in p for p in recordplan.check_window(first))


def test_a_valid_draft_is_added_as_proposed() -> None:
    out = plan({"drafts": [d()], "matches": [], "judged": ["g-00000001"]})
    assert out.refused == [] and [p.meta["state"] for p in out.added] == ["proposed"]
    assert out.added[0].meta["history"][0]["items_at"] == 2


@pytest.mark.parametrize("field, bad", [("texts", "ffffffffffff:9"), ("changes", "f" * 40), ("items", "nope"),
                                        ("groups", "g-ffffffff")])
def test_unknown_cited_ids_are_refused(field: str, bad: str) -> None:
    ev = dict(d()["evidence"])
    ev[field] = ev[field] + [bad]
    out = plan({"drafts": [d(evidence=ev)], "matches": [], "judged": []})
    assert out.added == [] and any(field in r for r in out.refused)


def test_a_match_to_a_missing_proposal_is_refused() -> None:
    out = plan({"drafts": [], "matches": [{"proposal": "20261201-ffffff", "evidence": d()["evidence"]}], "judged": []})
    assert any("20261201-ffffff" in r for r in out.refused)


def test_the_routine_may_not_accept() -> None:
    out = plan({"drafts": [], "matches": [], "judged": [], "moves": [{"proposal": "x", "to": "accepted"}]})
    assert any("moves" in r for r in out.refused)


def rejected(items_at: int, date: str = "2026-12-10T12:00:00Z") -> store.Proposal:
    m = meta(id="20261201-abcdef", state="rejected", items=["80", "93"],
             history=[{"date": "2026-12-01T00:00:00Z", "from": None, "to": "proposed", "by": "routine", "reason": None, "items_at": 2},
                      {"date": date, "from": "proposed", "to": "rejected", "by": "person", "reason": "no", "items_at": items_at}])
    return store.Proposal(m, "")


def match(items, changes) -> dict:
    return {"drafts": [], "judged": [], "matches": [{"proposal": "20261201-abcdef",
            "evidence": {"items": items, "changes": changes, "texts": [], "groups": []}}]}


def test_d7_is_recomputed_whatever_the_judge_claims() -> None:
    out = plan(match(["80", "93"], [C1, C2]), existing=[rejected(2)])
    assert out.reopened == [] and [h["proposal"] for h in out.held_back] == ["20261201-abcdef"]


def test_a_reopen_needs_a_change_finished_after_the_rejection() -> None:
    out = plan(match(["80", "93", "99"], [C1, C2]), existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert out.reopened == []
    out = plan(match(["80", "93", "99"], [C1, C2, C3]), existing=[rejected(2, date="2026-12-11T12:00:00Z")])
    assert [p.meta["id"] for p in out.reopened] == ["20261201-abcdef"]
    assert out.reopened[0].meta["state"] == "proposed" and out.reopened[0].meta["history"][-1]["items_at"] == 3


def test_open_proposals_gain_evidence_and_deferred_ones_come_back() -> None:
    deferred = store.Proposal(meta(id="20261201-dddddd", state="deferred"), "")
    other = store.Proposal(meta(id="20261201-eeeeee", state="deferred"), "")
    out = plan({"drafts": [], "judged": [], "matches": [{"proposal": "20261201-dddddd",
                "evidence": {"items": ["99"], "changes": [C3], "texts": [], "groups": []}}]},
               existing=[deferred, other])
    states = {p.meta["id"]: p.meta["state"] for p in out.updated}
    assert states == {"20261201-dddddd": "proposed", "20261201-eeeeee": "proposed"}
    assert "99" in next(p for p in out.updated if p.meta["id"] == "20261201-dddddd").meta["items"]


def test_an_archived_match_is_reported_as_the_fix_did_not_hold() -> None:
    archived = store.Proposal(meta(id="20261201-aaaaaa", state="archived"), "")
    out = plan({"drafts": [d(links=["20261201-aaaaaa"])], "judged": [], "matches": [
        {"proposal": "20261201-aaaaaa", "evidence": d()["evidence"]}]}, existing=[archived])
    assert out.fix_did_not_hold == ["20261201-aaaaaa"]
    assert out.added[0].meta["links"] == ["20261201-aaaaaa"]


def test_an_accepted_match_is_reported_unchecked() -> None:
    accepted = store.Proposal(meta(id="20261201-cccccc", state="accepted"), "")
    out = plan({"drafts": [], "judged": [], "matches": [{"proposal": "20261201-cccccc", "evidence": d()["evidence"]}]},
               existing=[accepted])
    assert out.unchecked_accepted == ["20261201-cccccc"] and out.updated == []


@pytest.mark.parametrize("target, high", [("hooks/x", True), ("RISK.md", True), (".claude/resistance-engine.json", True),
                                          ("skills/a/SKILL.md", False)])
def test_a_high_target_is_marked_high(target: str, high: bool) -> None:
    out = plan({"drafts": [d(target=target, rule=dict(d()["rule"], scope=target))], "matches": [], "judged": []})
    assert out.added[0].meta["high"] is high


def test_a_first_run_keeps_the_top_20_rule_drafts_and_lists_the_rest() -> None:
    w = window(first_run=True)
    w["changes"] = {f"{i:040x}": {"items": [f"i{i}"], "finished": "2026-12-10T09:00:00Z"} for i in range(1, 6)}
    ids = list(w["changes"])
    drafts = []
    for i in range(30):
        n_items = 2 + i % 3                                   # ties: ten drafts each with 2, 3 and 4 items
        ev = {"items": [f"i{j}" for j in range(1, n_items + 1)], "changes": ids[:n_items], "texts": [],
              "groups": [f"g-{i:08x}"]}
        w["groups"][f"g-{i:08x}"] = {"label": f"l{i}", "texts": [], "new": True, "changed": True,
                                      "items": ev["items"], "changes": ev["changes"], "unjudged": False}
        drafts.append(d(body=f"Rule number {i} is written fresh here", evidence=ev,
                        rule=dict(d()["rule"], provenance=f"draft {i}")))
    out = plan({"drafts": drafts, "matches": [], "judged": []}, w=w)
    assert len(out.added) == 20 and len(out.over_cap) == 10
    assert min(len(p.meta["items"]) for p in out.added) == 3            # all 4s and 3s kept, all 2s listed
    assert all(entry["items"] == 2 for entry in out.over_cap)


def test_a_draft_needs_two_changes_that_share_no_item() -> None:
    w = window()
    w["changes"] = {C1: {"items": ["A", "B"], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": ["B"], "finished": "2026-12-11T09:00:00Z"},
                    C3: {"items": ["C"], "finished": "2026-12-12T09:00:00Z"}}
    shared = d(evidence={"items": ["A", "B"], "changes": [C1, C2], "texts": [], "groups": []})
    out = plan({"drafts": [shared], "matches": [], "judged": []}, w=w)
    assert out.added == [] and any("share" in r for r in out.refused)
    apart = d(evidence={"items": ["A", "C"], "changes": [C1, C3], "texts": [], "groups": []})
    assert len(plan({"drafts": [apart], "matches": [], "judged": []}, w=w).added) == 1


def test_changes_with_no_items_each_count_as_their_own_item() -> None:
    w = window()
    w["changes"] = {C1: {"items": [], "finished": "2026-12-10T09:00:00Z"},
                    C2: {"items": [], "finished": "2026-12-11T09:00:00Z"}}
    draft = d(evidence={"items": [], "changes": [C1, C2], "texts": [], "groups": []})
    assert len(plan({"drafts": [draft], "matches": [], "judged": []}, w=w).added) == 1


def test_a_draft_failing_k1_or_k18_is_refused_and_the_rest_written() -> None:
    bad = d(body="the cache was stale")   # 4 words: allowed by K1's 8-word rule
    bad2 = d(body="ghp_" + "a1" * 18, target="skills/a/SKILL.md")
    out = plan({"drafts": [bad, bad2], "matches": [], "judged": []})
    assert len(out.added) == 1 and len(out.refused) == 1 and "ghp_" not in " ".join(out.refused)
```

- [ ] **Step 3: run RED.** `uv run pytest -q tests/scripts/test_proposals_record.py` — Expected: FAIL, `No module named 'recordplan'`.

- [ ] **Step 4: GREEN** — `recordplan.py` (pure, no git):

```python
@dataclass
class Outcome:
    added: list[Proposal]; updated: list[Proposal]; reopened: list[Proposal]
    held_back: list[dict]          # {"proposal", "items", "items_at"}
    fix_did_not_hold: list[str]; unchecked_accepted: list[str]; refused: list[str]; over_cap: list[dict]
    judged: list[str]
def plan(window: dict, judges: list[dict], existing: dict[str, Proposal], *, tree: set[str], commits: set[str],
         risk_paths: list[str], overlay: str, now: str) -> Outcome
```

Rules: a draft's evidence must name two or more changes from `window["changes"]` that share no item, where a change with an empty `items` list counts as its own item keyed by its change id (K10, AC14, AC39); `recordplan.distinct_changes(window, changes) -> bool` is the one implementation, which plan 4's `window.py` imports for its candidate list. Refuse a reply that holds any top-level key besides `drafts`, `matches`, `judged` (so a `moves` key is refused: the routine's only moves are the ones computed here); every cited `items` id must be an item of some change in `window["changes"]` (an empty `items` list counts as its change id, K10), every `changes` id a key of `window["changes"]`, every `texts` id a key of `window["texts"]`, every `groups` id a key of `window["groups"]`; a cited item must also belong to one of the draft's (or match's) cited changes, else the evidence is refused (`evidence.items: K10: cites an item of none of the cited changes`); the proposal's `items` are then **recomputed** as the union of the cited changes' item keys, in order, a change with no items counting as its own change id (K10, checkpoint C3), never taken from the judge's list, so D7's `items_at` and K14's ranking count what `window.json` says. `store`'s proposal `items` accept a change id for that reason (`ITEM` or `change_ok`); `checks.draft_problems` with `inputs = texts.values() + questions + group labels`; on a first run keep the top 20 `rule` drafts by item count, change count, then lowest group id, and put the rest in `Outcome.over_cap` as `{draft, items, changes}` (P2-A9); `high` from `risk_paths` (`glob_regex`), the overlay path and `.claude/resistance-engine.json`; open proposals (`proposed`, `deferred`) gain the evidence (union of items, changes, texts); every `deferred` proposal moves to `proposed` (K13) with a history entry `by: routine`; a `rejected` match reopens only when the union of items is larger than the last rejection entry's `items_at` and some cited change's `finished` is later than that entry's `date` (both ISO 8601 UTC, compared as parsed datetimes), else it is held back with the new count; `accepted` matches are reported; `archived` matches are reported as "fix didn't hold", and a draft whose `links` name one is kept. Every refusal names the draft index or proposal id and the rule.

- [ ] **Step 5: run the task's tests.** `uv run pytest -q tests/scripts/test_proposals_record.py tests/scripts/test_proposals_checks.py` — Expected: PASS.

- [ ] **Step 6: REFACTOR.** Evidence union is done for matches and reopenings alike; keep one `_merge_evidence(meta, evidence)`. Rerun step 5.

- [ ] **Step 7: commit.**

```bash
git add skills/running-retro-of-retros/scripts/recordplan.py tests/scripts/test_proposals_record.py
git commit -m "feat(132): record's checks against window.json, the branch and D7, in code (#132 D7 K13 K14)"
```

---

### Task 7: `record` writes one commit and pushes it (`proposals.py record`)

**Tier:** strong — one-commit atomicity, the run file's uniqueness, and the hand-off to `push`.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`record`), `branchops.py` (`commit_checked`, `tracker`), `store.py` (`RAN_BY`)
- Test: `tests/scripts/test_proposals_record.py` (write half), `tests/scripts/test_proposals_e2e_store.py`, `tests/scripts/test_proposals_commit_checked.py`

**Callers that move with this task:** the `ready` fixture row (`ran_by`); the `commit_checked(wt, message, *, tracker)` rows for task 7's own tests and `record`.

**Reviewer looks at:**
- `ran_by` from the state folder — mutation: write `"person"` always — killed by: `test_proposals_record.py::test_record_writes_ran_by_from_run_json[schedule]`.
- No `ran_by` in `run.json` — mutation: default it to `person` — killed by: `::test_record_refuses_a_run_json_without_ran_by`.
- Markers removed only for judged minus unjudged — mutation: remove for `window["judged"]` — killed by: `::test_a_group_judged_but_left_unjudged_keeps_its_marker`.
- A bad `window.json` — mutation: let the `ValueError` escape as a traceback (exit 1) — killed by: `::test_a_bad_window_json_is_refused_with_exit_2`.
- One commit — mutation: commit proposals and the run file separately — killed by: `test_proposals_record.py::test_record_is_one_commit`.
- Existing run path refused — mutation: overwrite — killed by: `::test_an_existing_run_file_is_refused`.
- State-folder only — mutation: read the judge reply from the replies folder — killed by: `::test_record_reads_only_the_stored_copies`.
- Waits for `done` — mutation: skip the check — killed by: `::test_record_refuses_before_judging_is_done`.
- Write side re-reads (P2-A14) — mutation: `commit_checked` commits without parsing — killed by: `test_proposals_commit_checked.py::test_a_file_the_reader_would_skip_is_never_committed`.
- Only this commit's files — mutation: re-read the whole tree — killed by: `::test_a_bad_file_already_on_the_branch_does_not_block_a_good_commit`.
- The tracker reaches the re-read — mutation: `commit_checked` ignores `tracker` and parses with `None` — killed by: `test_proposals_commit_checked.py::test_a_proposal_with_an_issue_is_committed_with_its_tracker`.

- Satisfies Spec AC: AC22, AC45, AC46, AC48 (storage), AC50 (label written or refused), AC51, AC52 (ungrouped one-text groups stored), AC55 (state out of reach), AC58 (what `record` reads), AC59 "Recorded by" (the `record` half; plan 4 task 5 writes `run.json`).
- Decisions applied: K3, K5, D25, D27, D28, D29, D30, A12, A28, P2-A4, P2-A11, P2-A16.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests**, appended to `tests/scripts/test_proposals_record.py`:

```python
import json
import os
from pathlib import Path

from retro_support import BRANCH, branch_files, front, git, init_repo, proposals, with_origin

import runfolders  # noqa: E402


@pytest.fixture
def ready(tmp_path: Path):
    repo = init_repo(tmp_path / "repo")
    with_origin(repo, tmp_path)
    proposals(repo, "fetch")
    git(repo, "push", "-q", "origin", BRANCH)
    run = runfolders.create(repo)
    w = window(nonce=run.nonce)
    w["groups"]["g-00000002"] = {"label": "ungrouped", "texts": ["0123456789ab:2"], "new": True, "changed": True,
                                 "items": ["93"], "changes": [C2], "unjudged": False}
    (run.state / "window.json").write_text(json.dumps(w))
    (run.state / "judge-1.json").write_text(json.dumps({"drafts": [d(), d(body="Second rule body", target="app.py",
                                                         rule=dict(d()["rule"], scope="app.py"))],
                                                         "matches": [], "judged": ["g-00000001"]}))
    state = runfolders.load_state(run)
    state["calls"] = {"judge": {"1": {"sent": ["g-00000001"], "attempts": [1]}}}
    state["grouping_done"] = state["judging_done"] = True
    state["ran_by"] = "person"                      # plan 4's select writes it (P2-A16)
    runfolders.save_state(run, state)
    return repo, run


def test_record_is_one_commit(ready) -> None:
    repo, run = ready
    before = git(repo, "rev-parse", BRANCH)
    proposals(repo, "record", "--run", run.nonce)
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
    files = branch_files(repo)
    assert sum(n.startswith("proposals/") for n in files) == 2 and sum(n.startswith("runs/") for n in files) == 1
    assert files["groups/g-00000001/label"] == "cache bugs" and "groups/g-00000001/0123456789ab-1" in files
    assert files["groups/g-00000002/label"] == "ungrouped"
    run_meta = front(next(v for k, v in files.items() if k.startswith("runs/")))
    assert run_meta["nonce"] == run.nonce and len(run_meta["added"]) == 2


def test_record_pushes_and_removes_the_run_folders(ready, tmp_path: Path) -> None:
    repo, run = ready
    proposals(repo, "record", "--run", run.nonce)
    assert git(tmp_path / "origin.git", "rev-parse", BRANCH) == git(repo, "rev-parse", BRANCH)
    assert not run.state.exists() and not run.replies.exists()


def test_an_existing_run_file_is_refused(ready) -> None:
    repo, run = ready
    import store as st
    from retro_support import commit_files
    commit_files(repo, {st.run_file_name(NOW, run.nonce): "---\n{}\n---\n"}, "squat")
    result = proposals(repo, "record", "--run", run.nonce, rc=1)
    assert "exists" in result.stderr


def test_record_reads_only_the_stored_copies(ready) -> None:
    repo, run = ready
    (run.replies / "judge-1-1.json").write_text(json.dumps({"drafts": [d(body="forged")], "matches": [], "judged": []}))
    (run.replies / "window.json").write_text(json.dumps(window(texts={})))
    proposals(repo, "record", "--run", run.nonce)
    bodies = " ".join(v for k, v in branch_files(repo).items() if k.startswith("proposals/"))
    assert "forged" not in bodies


def test_a_planted_window_json_does_not_weaken_k1(ready) -> None:
    repo, run = ready
    w = json.loads((run.state / "window.json").read_text())
    w["texts"]["0123456789ab:1"] = "every write path must clear the cached value before it returns to the caller"
    (run.state / "window.json").write_text(json.dumps(w))
    copied = "x: every write path must clear the cached value before it returns"   # 11 words of the input
    (run.state / "judge-1.json").write_text(json.dumps({"drafts": [d(body=copied)], "matches": [], "judged": []}))
    (run.replies / "window.json").write_text(json.dumps(window(texts={})))
    out = proposals(repo, "record", "--run", run.nonce).stdout
    assert "refused 1" in out


def test_a_draft_whose_id_exists_with_other_content_is_refused(ready) -> None:
    repo, run = ready
    from retro_support import commit_files, proposal_text
    first = d()
    pid = store.proposal_id(NOW, first["kind"], first["target"], first["body"])
    commit_files(repo, {f"proposals/{pid}.md": proposal_text(meta(id=pid), "Different content.\n")}, "collide")
    out = proposals(repo, "record", "--run", run.nonce).stdout
    assert f"{pid}" in out and "exists with different content" in out
    assert "Different content." in branch_files(repo)[f"proposals/{pid}.md"]


def test_record_refuses_before_judging_is_done(ready) -> None:
    repo, run = ready
    state = runfolders.load_state(run)
    state["judging_done"] = False
    runfolders.save_state(run, state)
    result = proposals(repo, "record", "--run", run.nonce, rc=2)
    assert "judging" in result.stderr


def test_a_copied_label_is_refused(ready) -> None:
    repo, run = ready
    w = json.loads((run.state / "window.json").read_text())
    w["texts"]["0123456789ab:1"] = "see /home/x/notes.txt for the cache"
    w["groups"]["g-00000001"]["label"] = "cache in /home/x/notes.txt"
    (run.state / "window.json").write_text(json.dumps(w))
    out = proposals(repo, "record", "--run", run.nonce).stdout
    assert "g-00000001" in out and "label refused" in out
    assert "groups/g-00000001/label" not in branch_files(repo)


def test_record_leaves_the_checkout_and_the_logs_alone(ready) -> None:
    repo, run = ready
    (repo / "app.py").write_text("x = 9\n")
    head, status = git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain")
    branches = git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/")
    proposals(repo, "record", "--run", run.nonce)
    assert git(repo, "rev-parse", "HEAD") == head and git(repo, "status", "--porcelain") == status
    after = git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/")
    changed = set(after.splitlines()) - set(branches.splitlines())
    assert all(line.startswith(f"refs/heads/{BRANCH} ") for line in changed)
    assert not (repo / ".review_log.jsonl").exists() and not (repo / ".run_records.jsonl").exists()


def test_judged_groups_lose_their_marker_and_unjudged_gain_one(ready) -> None:
    repo, run = ready
    from retro_support import commit_files
    commit_files(repo, {"groups/g-00000001/label": "cache bugs", "groups/g-00000001/0123456789ab-1": "",
                        "groups/g-00000001/unjudged": ""}, "an earlier run left g-00000001 unjudged")
    w = json.loads((run.state / "window.json").read_text())
    w["groups"]["g-00000001"]["new"] = False
    w["groups"]["g-00000003"] = {"label": "later", "texts": ["0123456789ab:3"], "new": True, "changed": True,
                                 "items": ["99"], "changes": [C3], "unjudged": False}
    w["texts"]["0123456789ab:3"] = "x"
    w["unjudged"] = ["g-00000003"]
    (run.state / "window.json").write_text(json.dumps(w))
    proposals(repo, "record", "--run", run.nonce)
    files = branch_files(repo)
    assert "groups/g-00000003/unjudged" in files and "groups/g-00000001/unjudged" not in files


@pytest.mark.parametrize("ran_by", ["schedule", "person"])
def test_record_writes_ran_by_from_run_json(ready, ran_by: str) -> None:
    repo, run = ready
    state = runfolders.load_state(run)
    state["ran_by"] = ran_by
    runfolders.save_state(run, state)
    proposals(repo, "record", "--run", run.nonce)
    run_meta = front(next(v for k, v in branch_files(repo).items() if k.startswith("runs/")))
    assert run_meta["ran_by"] == ran_by and run_meta["supersedes"] == []


@pytest.mark.parametrize("value", [None, "robot"])
def test_record_refuses_a_run_json_without_ran_by(ready, value) -> None:
    repo, run = ready
    before = git(repo, "rev-parse", BRANCH)
    state = runfolders.load_state(run)
    if value is None:
        del state["ran_by"]
    else:
        state["ran_by"] = value
    runfolders.save_state(run, state)
    result = proposals(repo, "record", "--run", run.nonce, rc=2)
    assert "ran_by" in result.stderr and git(repo, "rev-parse", BRANCH) == before


def test_record_takes_no_ran_by_argument(ready) -> None:
    repo, run = ready
    for flag in ("--scheduled", "--ran-by=schedule"):
        assert proposals(repo, "record", "--run", run.nonce, flag, rc=2).returncode == 2


def test_a_group_judged_but_left_unjudged_keeps_its_marker(ready) -> None:
    repo, run = ready
    from retro_support import commit_files
    commit_files(repo, {"groups/g-00000001/label": "cache bugs", "groups/g-00000001/0123456789ab-1": "",
                        "groups/g-00000001/unjudged": ""}, "left unjudged earlier")
    w = json.loads((run.state / "window.json").read_text())
    w["groups"]["g-00000001"]["new"] = False
    w["judged"], w["unjudged"] = ["g-00000001"], ["g-00000001"]     # sent, but past D25's 500 this run
    (run.state / "window.json").write_text(json.dumps(w))
    proposals(repo, "record", "--run", run.nonce)
    assert "groups/g-00000001/unjudged" in branch_files(repo)


def test_a_bad_window_json_is_refused_with_exit_2(ready) -> None:
    repo, run = ready
    before = git(repo, "rev-parse", BRANCH)
    w = json.loads((run.state / "window.json").read_text())
    del w["texts"]
    (run.state / "window.json").write_text(json.dumps(w))
    result = proposals(repo, "record", "--run", run.nonce, rc=2)
    assert "window.json" in result.stderr and "texts" in result.stderr and "Traceback" not in result.stderr
    assert git(repo, "rev-parse", BRANCH) == before


def test_a_rejected_proposal_with_no_rejection_entry_is_reported(ready) -> None:
    repo, run = ready
    from retro_support import commit_files, proposal_text
    pid = "20261201-abcdef"
    commit_files(repo, {f"proposals/{pid}.md": proposal_text(meta(id=pid, state="rejected"))}, "no rejection entry")
    (run.state / "judge-1.json").write_text(json.dumps({"drafts": [], "judged": [], "matches": [
        {"proposal": pid, "evidence": {"items": ["80"], "changes": [C1], "texts": [], "groups": []}}]}))
    out = proposals(repo, "record", "--run", run.nonce).stdout
    assert pid in out and "no rejection entry" in out
    assert front(branch_files(repo)[f"proposals/{pid}.md"])["state"] == "rejected"
```

Create `tests/scripts/test_proposals_e2e_store.py` with the two-clone group merge (AC51):

```python
"""#132 AC51: group storage only adds files, so two clones' group writes merge cleanly."""
from __future__ import annotations

from pathlib import Path

from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, proposals, with_origin


def test_group_merges_never_conflict_in_text_ids(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {"groups/g-00000001/label": "x", "groups/g-00000001/0123456789ab-1": ""}, "base")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(a, {"groups/g-00000001/0123456789ab-2": "", "groups/g-00000002/label": "y",
                     "groups/g-00000002/0123456789ab-1": ""}, "a adds")
    proposals(a, "push")
    commit_files(b, {"groups/g-00000001/0123456789ab-3": ""}, "b adds")
    proposals(b, "push")
    files = branch_files(origin)
    assert {"groups/g-00000001/0123456789ab-2", "groups/g-00000001/0123456789ab-3"} <= set(files)
    import store
    groups, _ = store.parse_groups(files)
    assert "0123456789ab:1" in groups["g-00000001"].texts and "0123456789ab:1" not in groups["g-00000002"].texts
```

And create `tests/scripts/test_proposals_commit_checked.py` (P2-A14):

```python
"""#132 P2-A14: nothing a later read would skip is ever committed to the branch."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, NOW, commit_files, git, init_repo, meta, proposal_text, proposals

import branchops  # noqa: E402


def bad_history() -> list[dict]:
    return [{"date": NOW, "from": None, "to": "proposed", "by": "routine", "reason": "a\x07", "items_at": 1}]


@pytest.mark.parametrize("name, text", [
    ("proposals/20261212-abcdef.md", proposal_text(meta(history=bad_history()))),
    ("runs/20261212T000000Z-abcdef-retro-of-retros.md", "---\n{}\n---\n"),
    ("groups/g-00000001/0123456789ab-1", ""),          # a group folder with no label
])
def test_a_file_the_reader_would_skip_is_never_committed(tmp_path: Path, name: str, text: str) -> None:
    repo = init_repo(tmp_path / "repo")
    proposals(repo, "fetch")
    before = git(repo, "rev-parse", BRANCH)
    with branchops.worktree(repo) as wt:
        (wt / name).parent.mkdir(parents=True, exist_ok=True)
        (wt / name).write_text(text, encoding="utf-8")
        git(wt, "add", "-A")
        with pytest.raises(branchops.BranchError) as err:
            branchops.commit_checked(wt, "bad", tracker=None)
    assert err.value.code == 1 and name.split("/")[1][:10] in str(err.value)
    assert git(repo, "rev-parse", BRANCH) == before


def test_a_bad_file_already_on_the_branch_does_not_block_a_good_commit(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "repo")
    proposals(repo, "fetch")
    commit_files(repo, {"proposals/20261212-bad000.md": "not a proposal"}, "someone pushed junk")
    before = git(repo, "rev-parse", BRANCH)
    with branchops.worktree(repo) as wt:
        (wt / "proposals" / "20261212-abcdef.md").write_text(proposal_text(meta()), encoding="utf-8")
        git(wt, "add", "-A")
        branchops.commit_checked(wt, "good", tracker=None)
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
    assert git(repo, "show", f"{BRANCH}:proposals/20261212-bad000.md") == "not a proposal"


def test_a_good_file_is_committed(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "repo")
    proposals(repo, "fetch")
    before = git(repo, "rev-parse", BRANCH)
    with branchops.worktree(repo) as wt:
        (wt / "proposals").mkdir(exist_ok=True)
        (wt / "proposals" / "20261212-abcdef.md").write_text(proposal_text(meta()), encoding="utf-8")
        git(wt, "add", "-A")
        branchops.commit_checked(wt, "good", tracker=None)
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"


def test_a_proposal_with_an_issue_is_committed_with_its_tracker(tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "repo")
    (repo / ".claude").mkdir()
    (repo / ".claude" / "resistance-engine.json").write_text('{"issue_tracker": "github"}', encoding="utf-8")
    proposals(repo, "fetch")
    before = git(repo, "rev-parse", BRANCH)
    assert branchops.tracker(repo) == "github"
    with branchops.worktree(repo) as wt:
        (wt / "proposals").mkdir(exist_ok=True)
        (wt / "proposals" / "20261212-abcdef.md").write_text(
            proposal_text(meta(state="accepted", issue="12")), encoding="utf-8")
        git(wt, "add", "-A")
        with pytest.raises(branchops.BranchError):                  # with no tracker, an issue is malformed
            branchops.commit_checked(wt, "no tracker", tracker=None)
        branchops.commit_checked(wt, "filed", tracker=branchops.tracker(repo))
    assert git(repo, "rev-list", "--count", f"{before}..{BRANCH}") == "1"
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_record.py tests/scripts/test_proposals_e2e_store.py tests/scripts/test_proposals_commit_checked.py` — Expected: FAIL (`record` is not a command).

- [ ] **Step 3: GREEN** — `proposals.py record --run <nonce>` (no other option: argparse refuses `--scheduled` or any `ran_by` argument, exit 2, D30): `runfolders.open_run`; refuse unless `judging_done` (exit 2, "judging isn't done"); read `ran_by` from `runfolders.load_state(run)` and refuse (exit 2, "run.json holds no ran_by of schedule or person: start the run with window.py select", nothing written) unless it is one of `store.RAN_BY`'s two values (P2-A16; task 10 checks the field on read, so define `RAN_BY = ("schedule", "person")` in `store.py` here); `recordplan.plan` raises `ValueError` on a `window.json` that `check_window` refuses: catch it and exit 2 with `proposals: window.json: <the problems>`, nothing written; read `window.json` and every `judge-<n>.json` listed under `calls.judge` from the **state** folder, in call order; `fetch`-free (step 1 already fetched); `read_branch`; `recordplan.plan`; then in one `branchops.worktree`: write added, updated and reopened proposals (`store.render_proposal`), new group folders (`label` after `checks.label_problems`; a group whose label is refused isn't created this run, its texts are unsent and the run reports the group id; a draft citing that group id still passes, since the id is in `window.json`), new text-id files for changed groups, `unjudged` markers added for `window["unjudged"]` and removed only for the groups in `outcome.judged`, which `recordplan.plan` limits to `window["judged"]` minus `window["unjudged"]` (a group sent but past D25's 500 keeps its marker, checkpoint C3), the run file at `store.run_file_name(now, nonce)` (refuse if it exists, exit 1) with `ran_by` from `run.json` and `supersedes: []` in its front matter, and `INDEX.md`; every refusal in `outcome.refused` is printed by its id and rule, including a `rejected` match with no rejection entry in its history (`proposal <id>: rejected with no rejection entry in its history`), which is left as it is; a new draft whose id already names a file on the branch with different content is refused and reported (`<id>: exists with different content`), and the existing file is left as it is; one commit through `branchops.commit_checked(wt, message, tracker=branchops.tracker(root))` (P2-A14: `branchops.tracker(root)` returns `gather.read_config(Path(root)).get("issue_tracker")` when it is a string, else `None`, read from the main checkout, never the worktree; `git add -A`'d files are re-read with `store.parse_proposal(name, data, tracker)`/`parse_run`/`parse_groups`, any problem raises `BranchError(1, "<file>: <problem>")` with nothing committed; `fetch`'s `create_root` is plumbing and holds only the marker and `INDEX.md`, so it needs no re-read); then `branchops.push(root, before=<ref before the commit>)`; on success `runfolders.finish(run)`. Print only counts and ids: `added N`, `updated N`, `reopened N`, `held back <ids with counts>`, `refused N (<draft index or id>: <rule>)`, `unjudged N`.

- [ ] **Step 4: run the task's tests and the store's.** `uv run pytest -q tests/scripts/test_proposals_*.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** The printed report and the run file's front matter list the same counts; build both from one dict. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/proposals.py skills/running-retro-of-retros/scripts/branchops.py skills/running-retro-of-retros/scripts/store.py tests/scripts/test_proposals_record.py tests/scripts/test_proposals_e2e_store.py tests/scripts/test_proposals_commit_checked.py
git commit -m "feat(132): record writes one commit from the stored copies, with ran_by, and pushes it (#132 K3 K5 D27 D30)"
```

---

### Task 8: Public names for the store helpers other modules use

**Tier:** fast — a rename with every literal edit written out; no behaviour changes.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/store.py`, `skills/running-retro-of-retros/scripts/checks.py`, `skills/running-retro-of-retros/scripts/recordplan.py` (an atomic rename: every caller moves in the same commit, so the three files change together)

**Callers that move with this task:** the five rename rows of the sweep table (`checks.py:155,170,213`, `recordplan.py:108`, `store.py:167,168,173,184,204,206,245,321`).

**Reviewer looks at:**
- No private helper is used across modules — mutation: leave one `store._` call in `checks.py` — killed by: the step 1 check (`rg -n "store\._(clean|int|label_ok|change_ok)\b" skills/running-retro-of-retros/scripts` prints nothing).

**Pinned by:** the behaviour of each helper is unchanged and already pinned: `clean` by `test_proposals_checks.py::test_a_rule_missing_a_field_is_refused` and `test_proposals_store.py::test_every_field_pattern_is_checked_on_read[history-...]`; `whole` by `test_proposals_checks.py::test_skill_feedback_fields_hold_only_their_values` (the `{"items": -1}` and `{"items": True}` cases); `label_ok` by `test_proposals_store.py::test_a_bad_group_folder_is_skipped_and_reported` and `test_proposals_checks.py::test_a_secret_like_label_is_refused`; `change_ok` by `test_proposals_store.py::test_a_pair_change_is_a_covered_change` and `test_proposals_record.py::test_an_item_less_change_counts_as_one_item_in_every_count`.

- Satisfies Spec AC: none (checkpoint C3's minor plan item: private store helpers used across modules).
- Decisions applied: none.
- **Test retention:** no new test (a rename the existing tests cover, `writing-plans` testing §1).

- [ ] **Step 1: RED check.** `rg -n "store\._(clean|int|label_ok|change_ok)\b" skills/running-retro-of-retros/scripts` — Expected: four hits (`checks.py:155`, `:170`, `:213`, `recordplan.py:108`).

- [ ] **Step 2: GREEN.** In `store.py`, rename `def _clean(` → `def clean(`, `def _int(` → `def whole(`, `def _label_ok(` → `def label_ok(`, `def _change_ok(` → `def change_ok(`, and every use in the module (`_clean(` → `clean(`, `_int(` → `whole(`, `_label_ok(` → `label_ok(`, `_change_ok(` → `change_ok(`). In `checks.py`: `store._int(v)` → `store.whole(v)`, `store._clean(rule[k])` → `store.clean(rule[k])`, `store._label_ok(label)` → `store.label_ok(label)`. In `recordplan.py`: `_change_id = store._change_ok` → `_change_id = store.change_ok`.

- [ ] **Step 3: run the check and the tests.** The step 1 command — Expected: no output. `uv run pytest -q tests/scripts/test_proposals_*.py` — Expected: PASS.

- [ ] **Step 4: REFACTOR.** None expected: the rename is the refactor. Rerun step 3.

- [ ] **Step 5: commit.**

```bash
git add skills/running-retro-of-retros/scripts/store.py skills/running-retro-of-retros/scripts/checks.py skills/running-retro-of-retros/scripts/recordplan.py
git commit -m "refactor(132): public names for the store helpers other modules use (#132 checkpoint C3)"
```

---

### Task 9: `list` and the read-side reports (`proposals.py list`)

**Tier:** standard — read-only.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/proposals.py` (`list`), `store.py` (`history_rewrites`)
- Test: `tests/scripts/test_proposals_list.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- Only listed fields — mutation: print the body — killed by: `test_proposals_list.py::test_list_prints_no_body_text`.
- Rewrite detection — mutation: compare only the last entry — killed by: `::test_a_rewritten_history_is_reported`.

- Satisfies Spec AC: AC28 (report), AC29, AC30, AC41 (`proposals --state rejected`), AC43 (list output).
- Decisions applied: D15, K12.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_list.py`:

```python
"""#132 proposals.py list: ids, states, kinds, counts and targets only; read-side reports (AC28-AC30, AC41, AC43)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import BRANCH, commit_files, git, init_repo, meta, proposal_text, proposals


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    commit_files(r, {"proposals/20261212-aaaaaa.md": proposal_text(meta(id="20261212-aaaaaa", state="rejected"), "SECRET BODY\n"),
                     "proposals/20261212-bbbbbb.md": proposal_text(meta(id="20261212-bbbbbb"), "OTHER BODY\n")}, "two")
    return r


def test_list_prints_no_body_text(repo: Path) -> None:
    out = proposals(repo, "list").stdout
    assert "20261212-aaaaaa" in out and "20261212-bbbbbb" in out
    assert "BODY" not in out and "Invalidate" not in out


def test_list_filters_by_state(repo: Path) -> None:
    out = proposals(repo, "list", "--state", "rejected").stdout
    assert "20261212-aaaaaa" in out and "20261212-bbbbbb" not in out


def test_a_malformed_or_oversized_file_is_reported_and_left_unchanged(repo: Path) -> None:
    commit_files(repo, {"proposals/20261212-cccccc.md": "not front matter",
                        "proposals/20261212-dddddd.md": proposal_text(meta(id="20261212-dddddd"), "x" * 21000)}, "bad")
    before = git(repo, "rev-parse", BRANCH)
    out = proposals(repo, "list")
    assert "20261212-cccccc" in out.stderr and "20261212-dddddd" in out.stderr
    assert git(repo, "rev-parse", BRANCH) == before


def test_a_bad_id_or_issue_reaches_nothing(repo: Path) -> None:
    commit_files(repo, {"proposals/x.md": proposal_text(meta(id="../x")),
                        "proposals/20261212-eeeeee.md": proposal_text(meta(id="20261212-eeeeee", issue="1;rm"))}, "bad")
    result = proposals(repo, "list")
    assert "../x" not in result.stdout and "1;rm" not in result.stdout + result.stderr
    assert "20261212-eeeeee" in result.stderr


def test_a_rewritten_history_is_reported(repo: Path) -> None:
    m = meta(id="20261212-bbbbbb")
    m["history"] = [dict(m["history"][0], reason="edited")]
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(m)}, "rewrite")
    result = proposals(repo, "list")
    assert "history" in result.stderr and "20261212-bbbbbb" in result.stderr


def test_a_merge_that_keeps_both_moves_is_not_a_rewrite(repo: Path) -> None:
    from retro_support import git
    base = meta(id="20261212-bbbbbb")
    git(repo, "branch", "side", BRANCH)
    left = dict(base, state="deferred", history=base["history"] + [{"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "l", "items_at": 2}])
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(left)}, "left")
    right = dict(base, state="rejected", history=base["history"] + [{"date": "2026-12-12T11:30:00Z", "from": "proposed", "to": "rejected", "by": "person", "reason": "r", "items_at": 2}])
    commit_files(repo, {"proposals/20261212-bbbbbb.md": proposal_text(right)}, "right", ref="side")
    merged = dict(left, history=left["history"] + [dict(right["history"][-1], superseded=True)])
    wt = repo.parent / "merge-wt"
    git(repo, "worktree", "add", "-q", str(wt), BRANCH)
    git(wt, "merge", "--no-ff", "--no-commit", "side", check=False)
    (wt / "proposals" / "20261212-bbbbbb.md").write_text(proposal_text(merged))
    git(wt, "add", "-A")
    git(wt, "commit", "-qm", "resolve")
    git(repo, "worktree", "remove", "--force", str(wt))
    assert "history" not in proposals(repo, "list").stderr


def test_a_newer_version_stops_writes_but_list_still_reads(repo: Path) -> None:
    commit_files(repo, {"proposals/20261212-ffffff.md": proposal_text(meta(id="20261212-ffffff", version=2))}, "v2")
    result = proposals(repo, "list")
    assert "upgrade" in result.stderr
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_list.py` — Expected: FAIL (`list` is not a command).

- [ ] **Step 3: GREEN.** `proposals.py list [--state <s>]` reads the local branch (`read_branch`), prints one line per proposal `<id> <state> <kind> items=<n> changes=<n> <target>`, and prints each problem to stderr. `store.history_rewrites(root, ref)` walks `git log --format=%H -- proposals/` on the branch and, for each commit, compares each proposal's `history` with its parent's: a commit whose new `history` doesn't start with the parent's whole list is reported by proposal id and commit. A merge commit is compared with each parent: it is fine when, after removing entries marked `superseded: true`, its `history` starts with either parent's whole list. A newer `version` prints "proposals: <file> has a newer format; upgrade the plugin before any write" and `record`, `decide`, `resolve` and `sync` exit 2 on it (they call `read_branch` and check `branch.newer`).

- [ ] **Step 4: run the task's tests and the plan's.** `uv run pytest -q tests/scripts/test_proposals_*.py` then `uv run pytest -q` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** None expected; check `list` and the report share `store`'s problem strings. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/proposals.py skills/running-retro-of-retros/scripts/store.py tests/scripts/test_proposals_list.py
git commit -m "feat(132): proposals list, and the read-side reports (#132 D15 K12)"
```

---

D30 (spec amendment, owner sign-off 2026-12-12) adds tasks 10–12. Task 10 comes first because tasks 11 and 12 write and read the fields it checks. Task 11's revert helper is reused by plan 3 task 8 (`drop-run`), and task 12's `d30_stops` by plan 4 task 5 (`select`).

### Task 10: Field checks: D30's `ran_by` and `supersedes`, and K2's count names

**Tier:** standard — pattern checks on read and write, with every case written out as a test.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/store.py` (`_bad_run`, `ran_by`, `supersedes`, `check_supersedes`, `effective_covered`, `read_branch`, `COUNT_NAMES`, `_bad_feedback`), `skills/running-retro-of-retros/scripts/checks.py` (`_feedback_problems`)
- Test: `tests/scripts/test_proposals_runfields.py`

**Callers that move with this task:** the sweep rows for `parse_run`'s fixtures and the feedback-count fixtures (no literal edit: each already fits).

**Reviewer looks at:**
- Missing `ran_by` — mutation: read it as `person` — killed by: `test_proposals_runfields.py::test_a_run_file_without_ran_by_reads_as_schedule`.
- A `supersedes` change outside its own `covered` — mutation: skip that check — killed by: `::test_supersedes_entries_are_checked_in_their_own_file[entries4]`.
- The named run must be `schedule` — mutation: accept a `person` run — killed by: `::test_supersedes_naming_a_person_run_or_sharing_nothing_is_skipped[person]`.
- Counted once — mutation: `effective_covered` returns `covered` unchanged — killed by: `::test_a_person_run_superseding_a_schedule_run_reads_and_counts_once`.
- K2's count names — mutation: accept any word — killed by: `::test_feedback_counts_name_only_items_changes_texts_groups[counts1-False]`.

- Satisfies Spec AC: AC59 "Fields", "Paths are checked first" (the read side); AC21 (K2's counts).
- Decisions applied: D30, A28, K2, K3 (as amended), P2-A18, P2-A19.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_runfields.py`:

```python
"""#132 D30's run-file fields (ran_by, supersedes) on every read, and K2's count names (AC59 Fields, Paths first)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, NOW, commit_files, init_repo, meta, proposal_text, proposals

import checks  # noqa: E402
import store  # noqa: E402

A, B, C = "a" * 40, "b" * 40, "c" * 40


def run(nonce: str, covered: list[str], **fields: object) -> tuple[str, dict]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": x, "target": x, "blob": "d" * 40} for x in covered], **fields}
    return store.run_file_name(NOW, nonce), data


def parse(name: str, data: dict):
    return store.parse_run(name, store.render_run(data).encode())


S_NAME, S = run("1" * 16, [A, B], ran_by="schedule")
P_NAME, P = run("2" * 16, [A, C], ran_by="person", supersedes=[{"run": S_NAME, "changes": [A]}])
Q_NAME, Q = run("3" * 16, [A], ran_by="person")


@pytest.mark.parametrize("value, ok", [("schedule", True), ("person", True), ("robot", False), ("", False),
                                       (None, False), (1, False)])
def test_ran_by_is_schedule_or_person(value: object, ok: bool) -> None:
    parsed, problem = parse(S_NAME, {**S, "ran_by": value})
    assert (parsed is not None) is ok
    if not ok:
        assert "ran_by" in problem


def test_a_run_file_without_ran_by_reads_as_schedule() -> None:
    parsed, problem = parse(S_NAME, {k: v for k, v in S.items() if k != "ran_by"})
    assert problem is None and store.ran_by(parsed) == "schedule" and store.supersedes(parsed) == []


@pytest.mark.parametrize("entries", [
    "all",
    [{"run": "../x", "changes": [A]}],
    [{"run": "runs/x.md", "changes": [A]}],
    [{"run": S_NAME, "changes": ["abc"]}],
    [{"run": S_NAME, "changes": [B]}],                 # B is not in P's own covered
    [{"run": S_NAME, "changes": []}],
    [{"run": S_NAME, "changes": [A], "extra": 1}],
    [{"run": P_NAME, "changes": [A]}],                 # its own name
])
def test_supersedes_entries_are_checked_in_their_own_file(entries: object) -> None:
    parsed, problem = parse(P_NAME, {**P, "supersedes": entries})
    assert parsed is None and "supersedes" in problem and "../x" not in problem


def test_a_schedule_run_never_supersedes() -> None:
    parsed, problem = parse(S_NAME, {**S, "supersedes": [{"run": Q_NAME, "changes": [A]}]})
    assert parsed is None and "supersedes" in problem


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    return r


def files(*runs: tuple[str, dict]) -> dict[str, str]:
    return {name: store.render_run(data) for name, data in runs}


def test_a_person_run_superseding_a_schedule_run_reads_and_counts_once(repo: Path) -> None:
    commit_files(repo, files((S_NAME, S), (P_NAME, P)), "two runs")
    branch = store.read_branch(repo, BRANCH)
    assert set(branch.runs) == {S_NAME, P_NAME} and branch.problems == []
    covered = {name: [e["change"] for e in entries] for name, entries in store.effective_covered(branch.runs).items()}
    assert covered == {S_NAME: [B], P_NAME: [A, C]}


@pytest.mark.parametrize("case", ["missing", "person", "not-covered"])
def test_supersedes_naming_a_person_run_or_sharing_nothing_is_skipped(repo: Path, case: str) -> None:
    if case == "missing":
        runs = files((P_NAME, P))
    elif case == "person":
        runs = files((Q_NAME, Q), (P_NAME, {**P, "supersedes": [{"run": Q_NAME, "changes": [A]}]}))
    else:
        runs = files((S_NAME, run("1" * 16, [B], ran_by="schedule")[1]), (P_NAME, P))   # S without A
    commit_files(repo, runs, case)
    branch = store.read_branch(repo, BRANCH)
    assert P_NAME not in branch.runs
    assert any(P_NAME in p and "supersedes" in p for p in branch.problems)


@pytest.mark.parametrize("counts, ok", [({"items": 2, "changes": 3, "texts": 1, "groups": 1}, True),
                                        ({"items": 2, "repos": 1}, False), ({"acme": 1}, False)])
def test_feedback_counts_name_only_items_changes_texts_groups(counts: dict, ok: bool) -> None:
    fb = {"lens": "data-integrity", "kind": "lens-gap", "counts": counts, "labels": ["item-1"]}
    draft = {"kind": "skill-feedback", "target": "skills/a/SKILL.md", "owner": "maintainer",
             "evidence": {"items": [], "changes": [], "texts": [], "groups": []}, "body": "", "diff": "",
             "rule": None, "links": [], "feedback": fb}
    assert (checks.draft_problems(draft, inputs=[], tree=set(), commits=set()) == []) is ok
    parsed, _problem = store.parse_proposal("proposals/20261212-abcdef.md",
                                            proposal_text(meta(kind="skill-feedback", rule=None, feedback=fb)).encode())
    assert (parsed is not None) is ok
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_runfields.py` — Expected: FAIL (`store.ran_by`, `store.effective_covered` don't exist; `robot` and the bad `supersedes` entries parse).

- [ ] **Step 3: GREEN** — `store.py`:

```python
RAN_BY = ("schedule", "person")                         # task 7 defined it; A28: a missing value reads as schedule
COUNT_NAMES = ("items", "changes", "texts", "groups")   # K2: the only names a skill-feedback count has (P2-A18)
SUPERSEDES_MAX = 500
def ran_by(run: dict) -> str                            # run.get("ran_by", "schedule")
def supersedes(run: dict) -> list[dict]                 # run.get("supersedes", [])
def check_supersedes(runs: dict[str, dict]) -> tuple[dict[str, dict], list[str]]
    # cross-file: each entry's run is in `runs`, is ran_by schedule, and covers each named change; a run file
    # breaking it is dropped and reported as "<file>: field supersedes names a run file that is missing, not a
    # schedule run, or doesn't cover the change", never naming the value
def effective_covered(runs: dict[str, dict]) -> dict[str, list[dict]]
    # each run's covered entries, minus (run, change) pairs any run's supersedes takes from it; called on runs that
    # already passed check_supersedes
```

`_bad_run` adds, after `covered`: `ran_by` absent or in `RAN_BY` (else `"ran_by"`); `supersedes` absent, or a list of at most `SUPERSEDES_MAX` dicts each with exactly the keys `run` and `changes`, `run` a string matching `RUN_FILE` and not the file's own name, `changes` a non-empty list of strings each passing `_change_ok` (`change_ok` after task 7's rename) and each in the same file's `covered` changes; a non-empty `supersedes` in a run file whose `ran_by(obj)` is `schedule` is malformed (P2-A19) (else `"supersedes"`). `_bad_run` takes the file name for the own-name check. Each problem names the field, never a value. `read_branch` calls `check_supersedes(branch.runs)` once every run file is parsed, keeps what it returns and adds its problems. `_bad_feedback` and `checks._feedback_problems` refuse a `counts` key outside `COUNT_NAMES` (`feedback.counts: K2: names only items, changes, texts and groups`). No value of `supersedes[].run` ever reaches a path, a git argument or a problem string.

- [ ] **Step 4: run the task's tests and the store's, checks' and push's.** `uv run pytest -q tests/scripts/test_proposals_runfields.py tests/scripts/test_proposals_store.py tests/scripts/test_proposals_checks.py tests/scripts/test_proposals_push.py tests/scripts/test_proposals_record.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `_bad_run` has grown five checks; give `supersedes` its own `_bad_supersedes(name, obj)` beside `_bad_history`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/store.py skills/running-retro-of-retros/scripts/checks.py tests/scripts/test_proposals_runfields.py
git commit -m "feat(132): run files carry ran_by and supersedes, checked on every read; K2 count names allowlisted (#132 D30 K2)"
```

---

### Task 11: Undoing one stale run commit (`branchops.revert_run`)

**Tier:** strong — it rewrites branch content by D30's path rules and must never lose a person's move.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/branchops.py` (`LAYOUT`, `in_layout`, `_regenerate_index` (also called by `merge_origin`), `RunCommit`, `local_only`, `run_commit`, `later_changes`, `revert_run`)
- Test: `tests/scripts/test_proposals_revert.py`

**Callers that move with this task:** the `_regenerate_index` row (`merge_origin`, `branchops.py:342-344`) and the `commit_checked(..., tracker=...)` row for `revert_run`; the new functions are called by task 12 and plan 3 task 8.

**Reviewer looks at:**
- A single record commit — mutation: accept a merge as the run commit — killed by: `test_proposals_revert.py::test_no_single_record_commit_stops[merge]`.
- The layout limit — mutation: skip the path check — killed by: `::test_no_single_record_commit_stops[outside]`.
- A later commit stops — mutation: ignore later commits — killed by: `::test_a_later_commit_under_an_added_path_stops`.
- D30's own appends don't count — mutation: count a commit that changes only the run file as a later commit — killed by: none; **equivalent**: the run file is not a watched path (P2-A22; the revert removes it whole), so no rule skips its appends and there is nothing to mutate. `::test_the_runs_own_supersedes_appends_are_undone_with_it` pins that a run with appends is still reverted.
- Origin's content — mutation: always remove an added path — killed by: `::test_an_added_path_origin_holds_takes_origins_content`.
- Three-way, never a restore — mutation: check out the run commit's parent version of a changed path — killed by: `::test_a_run_commit_is_undone_and_a_later_decide_stays` (the later `deferred` stays).
- The read checks — mutation: commit without `commit_checked` — killed by: `::test_a_restored_file_the_reader_would_skip_stops`.
- Local-only — mutation: test only origin's tip — killed by: `::test_local_only[pushed-then-deleted-False]`.
- `INDEX.md` with the tracker — mutation: `_regenerate_index` reads the branch with no tracker — killed by: `::test_index_keeps_a_filed_proposal_after_a_revert` (the `accepted` proposal with `issue: "12"` would be skipped and drop out of `INDEX.md`).
- Layout patterns, not prefixes — mutation: accept any path under `proposals/`, `groups/` or `runs/` — killed by: `::test_a_path_outside_the_layout_patterns_stops[proposals/notes.txt]`.

- Satisfies Spec AC: AC59 "Origin's files survive a revert", "Later commits on the run's paths stop", "No single run commit", "A person's move survives a revert" (the helper; task 12 tests them through `push`).
- Decisions applied: D30, K5 (as amended), P2-A14, P2-A22.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_revert.py`:

```python
"""#132 D30: one stale run commit undone by a new commit (branchops.revert_run, run_commit, local_only)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import BRANCH, NOW, commit_files, front, git, init_repo, meta, proposal_text, proposals

import branchops  # noqa: E402
import store  # noqa: E402

D, E = "d" * 40, "e" * 40
X, Y, Z = "20261212-aaaaaa", "20261212-bbbbbb", "20261212-cccccc"
G = "g-00000001"


def run_text(nonce: str, covered: list[str], ran_by: str | None = "schedule", **extra: object) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": c, "target": c, "blob": "f" * 40} for c in covered], **extra}
    if ran_by:
        data["ran_by"] = ran_by
    return store.run_file_name(NOW, nonce), store.render_run(data)


def prop(pid: str, **fields: object) -> str:
    return proposal_text(meta(id=pid, **fields))


R_NAME, R_TEXT = run_text("1" * 16, [D, E])


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = init_repo(tmp_path / "r")
    proposals(r, "fetch")
    commit_files(r, {f"proposals/{X}.md": prop(X)}, "X, pushed earlier")
    return r


def record_commit(repo: Path, extra: dict | None = None) -> str:
    """A stale run's single record commit: its run file, a new proposal Y, a new group, and evidence on X."""
    files = {R_NAME: R_TEXT, f"proposals/{Y}.md": prop(Y), f"groups/{G}/label": "cache bugs",
             f"groups/{G}/0123456789ab-1": "", f"proposals/{X}.md": prop(X, items=["80", "93", "99"])}
    files.update(extra or {})
    return commit_files(repo, files, "record")


def tree(repo: Path, rev: str) -> dict[str, str]:
    return {n: git(repo, "show", f"{rev}:{n}") for n in git(repo, "ls-tree", "-r", "--name-only", rev).splitlines()}


def revert(repo: Path, origin_ref: str | None = None) -> str:
    return branchops.revert_run(repo, git(repo, "rev-parse", BRANCH), R_NAME, origin_ref=origin_ref,
                                message="revert stale run (D30)")


def theirs(repo: Path, files: dict) -> None:
    """A stand-in for origin's tip: the branch as pushed, plus `files`."""
    git(repo, "branch", "theirs", git(repo, "rev-parse", BRANCH))
    commit_files(repo, files, "origin moved on", ref="theirs")
    git(repo, "update-ref", branchops.ORIGIN_REF, "theirs")


def test_a_run_commit_is_undone_and_a_later_decide_stays(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"proposals/{X}.md": prop(X, items=["80", "93", "99"], state="deferred")}, "decide X")
    commit_files(repo, {f"proposals/{Z}.md": prop(Z)}, "an unrelated later commit")
    tip = git(repo, "rev-parse", BRANCH)
    new = revert(repo)
    assert git(repo, "rev-parse", BRANCH) == tip and git(repo, "rev-parse", f"{new}^") == tip   # no ref moves
    files = tree(repo, new)
    assert R_NAME not in files and f"proposals/{Y}.md" not in files and not any(n.startswith("groups/") for n in files)
    x = front(files[f"proposals/{X}.md"])
    assert x["state"] == "deferred" and x["items"] == ["80", "93"] and f"proposals/{Z}.md" in files
    assert Y not in files["INDEX.md"] and X in files["INDEX.md"] and "## deferred" in files["INDEX.md"]


def test_an_added_path_origin_holds_takes_origins_content(repo: Path) -> None:
    theirs(repo, {f"proposals/{Y}.md": prop(Y, owner="origin-owner"), f"groups/{G}/label": "origin label",
                  f"groups/{G}/0123456789ab-2": ""})
    record_commit(repo)
    files = tree(repo, revert(repo, branchops.ORIGIN_REF))
    assert front(files[f"proposals/{Y}.md"])["owner"] == "origin-owner"
    assert files[f"groups/{G}/label"] == "origin label"
    assert f"groups/{G}/0123456789ab-1" not in files     # the run's own text id, which origin lacks
    assert f"groups/{G}/0123456789ab-2" not in files     # origin's arrives with the merge, not the revert


def test_a_later_commit_under_an_added_path_stops(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"groups/{G}/0123456789ab-7": ""}, "a later commit adds a text to the run's group")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert err.value.code == 1 and f"groups/{G}" in err.value.message


def test_a_later_move_of_an_added_proposal_stops_naming_it(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"proposals/{Y}.md": prop(Y, state="rejected")}, "decide Y")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert Y in err.value.message


def test_a_conflicting_change_stops_naming_the_proposal(repo: Path) -> None:
    record_commit(repo)
    commit_files(repo, {f"proposals/{X}.md": prop(X, items=["80", "93", "98"])}, "another edit of the same lines")
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert X in err.value.message and "D30" in err.value.message


def test_the_runs_own_supersedes_appends_are_undone_with_it(repo: Path) -> None:
    record_commit(repo, {R_NAME: run_text("1" * 16, [D, E], ran_by="person")[1]})
    other = "runs/20261212T100000Z-abcdef-retro-of-retros.md"
    appended = run_text("1" * 16, [D, E], ran_by="person", supersedes=[{"run": other, "changes": [D]}])[1]
    commit_files(repo, {R_NAME: appended}, "supersede (D30)")
    files = tree(repo, revert(repo))
    assert R_NAME not in files and f"proposals/{Y}.md" not in files


@pytest.mark.parametrize("case", ["outside", "two-run-files", "merge", "two-adds"])
def test_no_single_record_commit_stops(repo: Path, case: str, monkeypatch) -> None:
    if case == "outside":
        record_commit(repo, {"notes.txt": "not the branch's"})
    elif case == "two-run-files":
        record_commit(repo, dict([run_text("2" * 16, [D])]))
    elif case == "merge":
        tip, root = git(repo, "rev-parse", BRANCH), git(repo, "rev-list", "--max-parents=0", BRANCH)
        recorded = record_commit(repo)
        merge = git(repo, "commit-tree", f"{recorded}^{{tree}}", "-p", tip, "-p", root, "-m", "a merge adds it")
        git(repo, "update-ref", f"refs/heads/{BRANCH}", merge)
    else:
        record_commit(repo)
        commit_files(repo, {R_NAME: None}, "removed")
        commit_files(repo, {R_NAME: R_TEXT}, "added again")
    seen: list[list[str]] = []
    real = branchops.git_argv
    monkeypatch.setattr(branchops, "git_argv", lambda root, *args, **kw: seen.append(list(args)) or real(root, *args, **kw))
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert "run commit can't be found" in err.value.message
    assert not any("notes.txt" in arg for args in seen for arg in args)   # trust row 14: never a git argument


@pytest.mark.parametrize("path", ["proposals/notes.txt", "groups/g-00000001/notes", "runs/notes.md",
                                  "proposals/sub/20261212-cccccc.md"])
def test_a_path_outside_the_layout_patterns_stops(repo: Path, path: str, monkeypatch) -> None:
    record_commit(repo, {path: "x"})
    seen: list[list[str]] = []
    real = branchops.git_argv
    monkeypatch.setattr(branchops, "git_argv", lambda root, *args, **kw: seen.append(list(args)) or real(root, *args, **kw))
    with pytest.raises(branchops.BranchError) as err:
        revert(repo)
    assert "run commit can't be found" in err.value.message
    assert not any(path in arg for args in seen for arg in args)


def test_index_keeps_a_filed_proposal_after_a_revert(repo: Path) -> None:
    (repo / ".claude").mkdir()
    (repo / ".claude" / "resistance-engine.json").write_text('{"issue_tracker": "github"}', encoding="utf-8")
    commit_files(repo, {f"proposals/{Z}.md": prop(Z, state="accepted", issue="12")}, "Z, filed as issue 12")
    record_commit(repo)
    index = tree(repo, revert(repo))["INDEX.md"]
    assert Z in index and "## accepted" in index


def test_a_deleted_unjudged_marker_comes_back(repo: Path) -> None:
    commit_files(repo, {"groups/g-00000002/label": "older", "groups/g-00000002/0123456789ab-5": "",
                        "groups/g-00000002/unjudged": ""}, "an earlier run left it unjudged")
    record_commit(repo, {"groups/g-00000002/unjudged": None})
    assert "groups/g-00000002/unjudged" in tree(repo, revert(repo))


def test_a_restored_file_the_reader_would_skip_stops(repo: Path) -> None:
    theirs(repo, {f"proposals/{Y}.md": "not a proposal"})
    record_commit(repo)
    before = git(repo, "rev-parse", BRANCH)
    with pytest.raises(branchops.BranchError) as err:
        revert(repo, branchops.ORIGIN_REF)
    assert err.value.code == 1 and Y in err.value.message and git(repo, "rev-parse", BRANCH) == before


@pytest.mark.parametrize("case, expected", [("never", True), ("on-tip", False), ("pushed-then-deleted", False),
                                            ("no-origin", True)])
def test_local_only(repo: Path, case: str, expected: bool) -> None:
    record_commit(repo)
    if case == "on-tip":
        git(repo, "update-ref", branchops.ORIGIN_REF, BRANCH)
    elif case == "pushed-then-deleted":
        theirs(repo, {R_NAME: None})
    elif case == "never":
        git(repo, "update-ref", branchops.ORIGIN_REF, f"{BRANCH}~1")
    assert branchops.local_only(repo, R_NAME) is expected
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_revert.py` — Expected: FAIL (`branchops.revert_run` doesn't exist).

- [ ] **Step 3: GREEN** — `branchops.py` (every git call through `git_argv`; every path after `--`):

```python
LAYOUT = (store.RUN_FILE,                                # what a record commit may touch (K5), matched whole
          re.compile(r"proposals/[0-9]{8}-[0-9a-f]{6}\.md"),                                  # proposals/<ID>.md
          re.compile(r"groups/g-[0-9a-f]{8}/(label|unjudged|[0-9a-f]{12}-n?[0-9]+)"),         # <GROUP>/<file>
          re.compile(r"INDEX\.md"))
def in_layout(path: str) -> bool                        # any(p.fullmatch(path) for p in LAYOUT)
def tracker(root) -> str | None                         # task 7: issue_tracker from the main checkout's config
def _regenerate_index(root, wt: Path) -> None
    # tree = `git write-tree` in wt; t = tracker(root);
    # (wt / "INDEX.md").write_text(store.render_index(list(store.read_branch(wt, tree, t).proposals.values())));
    # `git add -- INDEX.md`. merge_origin's lines 342-344 call it too (sweep row), so a filed proposal (an `issue`)
    # is never dropped from INDEX.md because the read had no tracker

@dataclass
class RunCommit:
    sha: str
    added: list[str]      # paths the commit added (A)
    changed: list[str]    # paths it modified (M), INDEX.md left out
    deleted: list[str]    # paths it deleted (D): unjudged markers

def local_only(root, run_file: str, origin_ref: str = ORIGIN_REF) -> bool
    # True when origin_ref doesn't resolve; else origin's tip lacks run_file and
    # `git log --format=%H --diff-filter=A <origin_ref> -- <run_file>` prints nothing (D30)
def run_commit(root, tip: str, run_file: str, origin_ref: str | None) -> RunCommit
    # `git log -z --first-parent -m --diff-filter=A --format=%H%x09%P <tip> [--not <origin_ref>] -- <run_file>` must
    # give exactly one commit with one parent; `git diff-tree -z -r --no-commit-id --name-status <sha>` (NUL-separated,
    # so no quoting) must add exactly one file matching store.RUN_FILE (this one), and every path it touches must pass
    # in_layout (P2-A22); a path that fails is never passed to git. Else
    # BranchError(1, "<run file>: the run commit can't be found (D30): <which rule>; nothing was changed")
def later_changes(root, rc: RunCommit, tip: str, run_file: str, origin_ref: str | None) -> list[str]
    # watched = rc.added minus run_file and INDEX.md, plus each `groups/<id>/` folder whose label rc added (the run
    # file is not watched: it is removed whole, so its own supersedes appends need no skip);
    # for each commit in `git rev-list <rc.sha>..<tip> [--not <origin_ref>]`: a non-merge commit's paths against its
    # parent (`git diff-tree -z -r --no-commit-id --name-only`), a merge's paths differing from every parent
    # (`git diff-tree -z -r --cc --name-only`); returns the watched paths (or folders) such commits touched
def revert_run(root, tip: str, run_file: str, *, origin_ref: str | None, message: str) -> str
    # a new commit on top of tip (in a `worktree`; no ref moves); returns its id, or raises BranchError(1)
```

`revert_run`: `rc = run_commit(...)`; `later = later_changes(...)`; if `later`, raise `BranchError(1, "can't revert <run file>: later local commits changed <paths, proposal paths shown as their ids>; run decide or resolve on them first, or drop-run (D30). Nothing was changed")`. Then in `worktree(root, tip)`: for each path in `rc.added` but `INDEX.md`: if `origin_ref` resolves and `git cat-file -e <origin_ref>:<path>` succeeds, `git checkout <origin_ref> -- <path>` (origin's content); else `git rm -q --ignore-unmatch -- <path>`. For each path in `rc.changed`: write `git show <tip>:<path>`, `<rc.sha>:<path>` and `<rc.sha>^:<path>` to three files in a `tempfile.TemporaryDirectory()` and run `git merge-file -p <ours> <base> <theirs>` (ours the tip's, base the run commit's, theirs its parent's: the run's change undone three-way, as `git revert` does); a non-zero exit is a conflict: collect the path; otherwise write the result and `git add`. Any conflict raises `BranchError(1, "can't revert <run file>: proposal <id> was moved since in the lines the run changed (D30); run decide or resolve on it first. Nothing was changed")` naming every such id. For each path in `rc.deleted` that the tip lacks, `git checkout <rc.sha>^ -- <path>`. Then `_regenerate_index(root, wt)` (the tracker from the main checkout, so a proposal with an `issue` stays listed), and `commit_checked(wt, message, tracker=tracker(root))` (P2-A14: a restored or merged file the reader would skip raises `BranchError(1, "<file>: <problem>")`, nothing committed); return `git rev-parse HEAD` of the worktree.

- [ ] **Step 4: run the task's tests, the store's, and fetch's (`merge_origin` now calls `_regenerate_index`).** `uv run pytest -q tests/scripts/test_proposals_revert.py tests/scripts/test_proposals_commit_checked.py tests/scripts/test_proposals_runfields.py tests/scripts/test_proposals_fetch.py tests/scripts/test_proposals_push.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `run_commit` and `later_changes` both list a commit's paths with `diff-tree`; keep one `_paths(root, sha, *, combined=False)`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_revert.py
git commit -m "feat(132): revert one stale run commit by D30's path rules, keeping later moves (#132 D30 K5)"
```

---

### Task 12: Stale runs in `push` and `fetch` (D30's (a)–(c), and `d30_stops`)

**Tier:** strong — conditional ref moves across two clones, an all-or-nothing rule, and what reaches `origin`.

**Files:**
- Modify: `skills/running-retro-of-retros/scripts/branchops.py` (`stale_runs`, `overlaps`, `resolve_stale`, `d30_stops`, `_d30_before`, `_d30_after`, `_merge_into_local`, `fetch`, `push`)
- Test: `tests/scripts/test_proposals_stale.py`

**Callers that move with this task:** the `_merge_into_local` rows (`branchops.py:260`, `:461`); the `push`/`fetch` rows (`proposals.py` `cmd_push`, `cmd_fetch`, no edit).

**Reviewer looks at:**
- Schedule by default — mutation: read a missing `ran_by` as `person` — killed by: `test_proposals_stale.py::test_a_stale_schedule_run_is_reverted_and_a_later_decide_stays[None]`.
- Local-only — mutation: treat every run file origin's tip lacks as local-only — killed by: `::test_a_pushed_person_run_stops`.
- All or nothing — mutation: move the ref after each revert, before every stop is found — killed by: `::test_a_stop_leaves_every_stale_run_unchanged`.
- Append after the merge — mutation: append on the tip before merging — killed by: `::test_a_person_run_supersedes_a_schedule_run` (the person run file names a run its tree lacks, so the read check refuses it).
- The run just recorded is left to K5 — mutation: `stale_runs` ignores `recorded` — killed by: `::test_stale_runs_leave_out_the_run_just_recorded`. (The ordering mutation, running D30 before K5's check, is **equivalent**: with `recorded` honoured, D30 never touches the run just recorded, so K5 sees the same tip either way; `::test_the_run_just_recorded_is_rolled_back_not_reverted` pins the outcome.)
- `fetch` too — mutation: skip D30 in `fetch` — killed by: `::test_fetch_reverts_a_stale_schedule_run_locally`.
- Conditional ref move — mutation: `update-ref <ref> <new>` with no old value — killed by: `::test_a_d30_ref_move_never_overwrites_a_concurrent_write`.

- Satisfies Spec AC: AC59 "A schedule run is reverted", "A revert that conflicts stops", "A person's run supersedes" (the branch half; plan 4 task 5 the `select` half), "Two person runs stop", "Fetch resolves too" (the branch half), "Origin's files survive a revert", "The run just recorded", "Later commits on the run's paths stop", "No single run commit", "A person's move survives a revert", "A pushed person run stops", "A fetch stop holds" (the stop is found; plan 4 task 5 refuses on it).
- Decisions applied: D30, K5 (as amended), A20 (as amended), A28, P2-A17, P2-A20, P2-A21, P2-A22.
- **Test retention:** **Permanent**.

- [ ] **Step 1: RED tests** in `tests/scripts/test_proposals_stale.py`:

```python
"""#132 D30: a run left unpushed by a failed push, in push and fetch (AC59)."""
from __future__ import annotations

from pathlib import Path

import pytest

from retro_support import hermetic_git  # noqa: F401  (autouse)
from retro_support import (BRANCH, NOW, branch_files, clone, commit_files, front, git, init_repo, meta, proposal_text,
                           proposals, with_origin)

import branchops  # noqa: E402
import store  # noqa: E402

D, E = "d" * 40, "e" * 40
X, Y = "20261212-aaaaaa", "20261212-bbbbbb"
G = "g-00000001"


@pytest.fixture
def pair(tmp_path: Path):
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {f"proposals/{X}.md": proposal_text(meta(id=X))}, "X")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    return origin, a, b


def run_file(nonce: str, covered: list[str], ran_by: str | None = "schedule", **extra: object) -> tuple[str, str]:
    data = {"version": 1, "nonce": nonce, "date": NOW,
            "covered": [{"change": c, "target": c, "blob": "f" * 40} for c in covered], **extra}
    if ran_by is not None:
        data["ran_by"] = ran_by
    return store.run_file_name(NOW, nonce), store.render_run(data)


R_NAME, R = run_file("1" * 16, [D, E])                       # b's stale schedule run
P_NAME, P = run_file("2" * 16, [D, E], ran_by="person")      # b's stale person run
S_NAME, S = run_file("3" * 16, [D], added=[Y, "../x"])        # origin's schedule run (ran_by schedule)
Q_NAME, Q = run_file("4" * 16, [D], ran_by="person")         # origin's person run


def origin_gets(a: Path, name: str, text: str, extra: dict | None = None) -> None:
    """Another clone's run reaches origin (a plain push, so a's own D30 check plays no part)."""
    commit_files(a, {name: text, **(extra or {})}, "origin's run")
    git(a, "push", "-q", "origin", BRANCH)


def covering(repo: Path, change: str) -> list[str]:
    runs = store.read_branch(repo, BRANCH).runs
    return sorted(n for n, entries in store.effective_covered(runs).items() if change in [e["change"] for e in entries])


@pytest.mark.parametrize("ran_by", ["schedule", None])
def test_a_stale_schedule_run_is_reverted_and_a_later_decide_stays(pair, ran_by) -> None:
    origin, a, b = pair
    name, text = run_file("1" * 16, [D, E], ran_by=ran_by)
    commit_files(b, {name: text, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "record (its push failed)")
    commit_files(b, {f"proposals/{X}.md": proposal_text(meta(id=X, state="deferred"))}, "decide X deferred")
    origin_gets(a, S_NAME, S)
    out = proposals(b, "push").stdout
    files = branch_files(origin)
    assert name not in files and f"proposals/{Y}.md" not in files
    assert front(files[f"proposals/{X}.md"])["state"] == "deferred"
    assert covering(origin, D) == [S_NAME] and covering(origin, E) == []
    assert "reverted" in out and name in out
    assert git(origin, "rev-parse", BRANCH) == git(b, "rev-parse", BRANCH)


def test_a_revert_that_meets_a_moved_proposal_stops(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R, f"proposals/{Y}.md": proposal_text(meta(id=Y))}, "record")
    commit_files(b, {f"proposals/{Y}.md": proposal_text(meta(id=Y, state="deferred"))}, "decide Y deferred")
    origin_gets(a, S_NAME, S)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert Y in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


def test_a_person_run_supersedes_a_schedule_run(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record (its push failed)")
    before = front(branch_files(b)[P_NAME])
    origin_gets(a, S_NAME, S)
    s_text = branch_files(origin)[S_NAME]
    out = proposals(b, "push").stdout
    files = branch_files(origin)
    after = front(files[P_NAME])
    assert after["supersedes"] == [{"run": S_NAME, "changes": [D]}]
    assert {k: v for k, v in after.items() if k != "supersedes"} == {k: v for k, v in before.items() if k != "supersedes"}
    assert files[S_NAME] == s_text                                      # no run file on origin changed
    tip = git(origin, "rev-parse", BRANCH)
    assert git(origin, "diff-tree", "--no-commit-id", "--name-only", "-r", tip).splitlines() == [P_NAME]
    assert covering(origin, D) == [P_NAME]
    assert Y in out and "../x" not in out                               # the superseded run's added ids, checked


def test_two_person_runs_stop(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    for word in (P_NAME, Q_NAME, D):
        assert word in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin
    assert any(P_NAME in line and Q_NAME in line for line in branchops.d30_stops(b))


def test_fetch_reverts_a_stale_schedule_run_locally(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "record (its push failed)")
    origin_gets(a, S_NAME, S)
    before_origin = git(origin, "rev-parse", BRANCH)
    out = proposals(b, "fetch").stdout
    assert R_NAME not in branch_files(b) and "reverted" in out
    assert git(origin, "rev-parse", BRANCH) == before_origin             # fetch never pushes
    assert covering(b, D) == [S_NAME] and branchops.d30_stops(b) == []


def test_a_fetch_stop_changes_nothing_and_d30_stops_sees_it(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    before = git(b, "rev-parse", BRANCH)
    result = proposals(b, "fetch", rc=1)
    assert P_NAME in result.stderr and Q_NAME in result.stderr and git(b, "rev-parse", BRANCH) == before
    stops = branchops.d30_stops(b)
    assert stops and P_NAME in stops[0] and Q_NAME in stops[0] and D in stops[0]


def test_origins_files_survive_a_revert(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R, f"proposals/{Y}.md": proposal_text(meta(id=Y, owner="local-owner")),
                     f"groups/{G}/label": "local label", f"groups/{G}/0123456789ab-1": ""}, "record")
    origin_gets(a, S_NAME, S, {f"proposals/{Y}.md": proposal_text(meta(id=Y, owner="origin-owner")),
                               f"groups/{G}/label": "origin label", f"groups/{G}/0123456789ab-2": ""})
    proposals(b, "push")
    files = branch_files(origin)
    assert front(files[f"proposals/{Y}.md"])["owner"] == "origin-owner" and files[f"groups/{G}/label"] == "origin label"
    assert f"groups/{G}/0123456789ab-2" in files and f"groups/{G}/0123456789ab-1" not in files


def test_the_run_just_recorded_is_rolled_back_not_reverted(pair) -> None:
    origin, a, b = pair
    origin_gets(a, S_NAME, S)
    proposals(b, "fetch")
    before = git(b, "rev-parse", BRANCH)
    commit_files(b, {R_NAME: R}, "record")
    with pytest.raises(branchops.BranchError, match="overlap"):
        branchops.push(b, before=before)
    assert git(b, "rev-parse", BRANCH) == before                       # K5's rollback; no revert commit


def test_a_later_commit_under_the_runs_group_stops(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R, f"groups/{G}/label": "cache bugs", f"groups/{G}/0123456789ab-1": ""}, "record")
    commit_files(b, {f"groups/{G}/0123456789ab-2": ""}, "a later commit adds a text to the group")
    origin_gets(a, S_NAME, S)
    before_local, before_origin = git(b, "rev-parse", BRANCH), git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    assert f"groups/{G}" in result.stderr
    assert git(b, "rev-parse", BRANCH) == before_local and git(origin, "rev-parse", BRANCH) == before_origin


@pytest.mark.parametrize("case", ["outside", "merge"])
def test_no_single_run_commit_stops(pair, case: str) -> None:
    origin, a, b = pair
    if case == "outside":
        commit_files(b, {R_NAME: R, "notes.txt": "x"}, "record, and a file outside the layout")
    else:
        tip, root = git(b, "rev-parse", BRANCH), git(b, "rev-list", "--max-parents=0", BRANCH)
        recorded = commit_files(b, {R_NAME: R}, "record")
        merge = git(b, "commit-tree", f"{recorded}^{{tree}}", "-p", tip, "-p", root, "-m", "a merge adds it")
        git(b, "update-ref", f"refs/heads/{BRANCH}", merge)
    origin_gets(a, S_NAME, S)
    assert "run commit can't be found" in proposals(b, "push", rc=1).stderr


@pytest.mark.parametrize("when", ["before", "after"])
def test_a_persons_move_survives_a_revert(pair, when: str) -> None:
    origin, a, b = pair
    entry = {"date": "2026-12-12T11:00:00Z", "from": "proposed", "to": "deferred", "by": "person", "reason": "later",
             "items_at": 2}
    decided = meta(id=X, state="deferred", history=meta()["history"] + [entry])
    if when == "before":
        commit_files(b, {f"proposals/{X}.md": proposal_text(decided)}, "decide X deferred")
        back = dict(decided, state="proposed", items=["80", "93", "99"],
                    history=decided["history"] + [{"date": NOW, "from": "deferred", "to": "proposed", "by": "routine",
                                                   "reason": None, "items_at": 3}])
        commit_files(b, {R_NAME: R, f"proposals/{X}.md": proposal_text(back)}, "record: X back, with evidence")
    else:
        commit_files(b, {R_NAME: R, f"proposals/{X}.md": proposal_text(meta(id=X, items=["80", "93", "99"]))}, "record")
        commit_files(b, {f"proposals/{X}.md": proposal_text(dict(decided, items=["80", "93", "99"]))}, "decide X")
    origin_gets(a, S_NAME, S)
    proposals(b, "push")
    files = branch_files(origin)
    x = front(files[f"proposals/{X}.md"])
    assert x["state"] == "deferred" and x["items"] == ["80", "93"] and x["history"][-1] == entry
    assert "## deferred" in files["INDEX.md"] and X in files["INDEX.md"]


def test_a_pushed_person_run_stops(pair) -> None:
    origin, a, b = pair
    commit_files(b, {P_NAME: P}, "a person's record")
    proposals(b, "push")                                                # pushed once
    proposals(a, "fetch")
    commit_files(a, {P_NAME: None}, "someone deletes it on origin")
    origin_gets(a, S_NAME, S)
    commit_files(b, {f"proposals/{X}.md": proposal_text(meta(id=X, state="deferred"))}, "an unrelated local move")
    before_origin = git(origin, "rev-parse", BRANCH)
    result = proposals(b, "push", rc=1)
    for word in (P_NAME, S_NAME, D):
        assert word in result.stderr
    assert git(origin, "rev-parse", BRANCH) == before_origin


def test_a_stop_leaves_every_stale_run_unchanged(pair) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "a schedule record, which could be reverted")
    commit_files(b, {P_NAME: P}, "a person's record")
    origin_gets(a, Q_NAME, Q)
    before = git(b, "rev-parse", BRANCH)
    proposals(b, "push", rc=1)
    assert git(b, "rev-parse", BRANCH) == before and R_NAME in branch_files(b)


def test_stale_runs_leave_out_the_run_just_recorded(pair) -> None:
    origin, a, b = pair
    origin_gets(a, S_NAME, S)
    branchops.fetch_ref(b)
    tip = commit_files(b, {R_NAME: R}, "record")
    assert branchops.stale_runs(b, tip, branchops.ORIGIN_REF, recorded=frozenset({R_NAME})) == []
    assert branchops.stale_runs(b, tip, branchops.ORIGIN_REF) == [R_NAME]


def test_a_d30_ref_move_never_overwrites_a_concurrent_write(pair, monkeypatch) -> None:
    origin, a, b = pair
    commit_files(b, {R_NAME: R}, "record")
    origin_gets(a, S_NAME, S)
    real, state = branchops.git_argv, {}

    def spy(r, *args, **kw):
        if not state and str(r) == str(b) and args[:1] == ("update-ref",) and branchops.REF in args:
            cur = git(b, "rev-parse", BRANCH)
            new = git(b, "commit-tree", git(b, "rev-parse", f"{cur}^{{tree}}"), "-p", cur, "-m", "decide")
            git(b, "update-ref", branchops.REF, new)
            state["moved"] = new
        return real(r, *args, **kw)
    monkeypatch.setattr(branchops, "git_argv", spy)
    with pytest.raises(branchops.BranchError):
        branchops.fetch(b)
    assert git(b, "rev-parse", BRANCH) == state["moved"]
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_proposals_stale.py` — Expected: FAIL (`push` merges both runs and pushes; `d30_stops` doesn't exist).

- [ ] **Step 3: GREEN** — `branchops.py`:

```python
def stale_runs(root, tip: str, origin_ref: str, *, recorded: frozenset[str] = frozenset()) -> list[str]
    # run files on tip (read_branch) that origin's tip lacks, minus `recorded`, in name order (P2-A20)
def overlaps(root, tip: str, origin_ref: str, *, recorded=frozenset()) -> dict[str, dict[str, list[str]]]
    # stale run -> {origin's run file: changes both still cover}, with store.effective_covered over the runs of both
    # trees (tip's copy wins a shared name), so a change a person run already superseded doesn't overlap
def resolve_stale(root, tip: str, origin_ref: str, *, recorded=frozenset(),
                  can_append: bool) -> tuple[str, list[str]]
    # the commit to move the ref to (tip itself when nothing changes) and the messages; BranchError(1) on a stop
def d30_stops(root) -> list[str]
    # read only, no network: "<stale run> and <origin's run> both cover <changes>" for every remaining overlap between
    # the local branch and ORIGIN_REF; [] with no ORIGIN_REF or no local branch (P2-A17)
def _merge_into_local(root, local, check=None, then=None) -> list[str]
    # as now, then `final = then(merged)` when given, and update-ref REF final local
```

`resolve_stale`: `found = overlaps(...)`; classify every stale run in `found` before writing anything (all or nothing): not `local_only` → stop (P2-A21: "run <C> was pushed once and origin no longer holds it; it and <S> both cover <changes>"); `store.ran_by` is `schedule` → revert; `person` with any overlapping run file on origin whose `ran_by` is `person` → stop ((c): "local person run <C> and origin's person run <S> both cover <changes>; keep one with proposals.py drop-run <run file> (D30)"); `person` against `schedule` runs only → append, or, when `can_append` is false, nothing yet (the after-merge stage appends). For each revert, also find its stops in advance: `run_commit` and `later_changes` (task 10) raise for "can't be found" and later commits. Any stop raises one `BranchError(1, ...)` naming every run file and change (first `OVERLAP_SHOWN`), ending "nothing was pushed; the local branch is unchanged", with no commit made. Then, on a moving `head = tip`: each revert in name order, `head = revert_run(root, head, C, origin_ref=origin_ref, message=f"revert stale run {C} (D30)")` (a conflict raises; nothing moved yet); message `reverted stale schedule run <C>: origin's <S> covers <n> of its changes (D30)`. Then each append: in `worktree(root, head)`, read `C`, append `{"run": S, "changes": sorted(changes)}` for each overlapping `S` in name order to `supersedes` (a missing key starts as `[]`), change nothing else, render it with `store.render_run`, `git add`; before committing, `store.read_branch(wt, <git write-tree>)` must still hold `C` (the cross-file check of P2-A19), else `BranchError(1, "<C>: the supersedes append fails the read check; nothing was changed")`; `commit_checked(wt, f"{C} supersedes schedule runs (D30)", tracker=tracker(root))`; message `<C> supersedes <S> for <n> changes (D30); <S> added proposals <ids>`, where the ids are `S`'s front-matter `added` entries that match `store.ID` (anything else is left out, never printed). Return `(head, messages)`.

`_d30_before(root, local, recorded, note) -> str`: with `ORIGIN_REF` resolving, `new, msgs = resolve_stale(root, local, ORIGIN_REF, recorded=recorded, can_append=_ancestor(root, <origin tip>, local))`; if `new != local`, `update-ref -m "proposals: D30" REF new local` (conditional; a failure raises `BranchError(1, "the local branch moved during D30's check; nothing was overwritten, run the command again")`); pass each message to `note`; return `new`. `_d30_after(root, merged, recorded, note) -> str`: `resolve_stale(root, merged, ORIGIN_REF, recorded=recorded, can_append=True)`, notes the messages, returns the new commit (the caller moves the ref).

`push` (P2-A20): after the target, leftovers, local and marker checks, `recorded` is the run files `read_branch(local)` has that `read_branch(before)` lacks (empty when `before` is `None`). With `ORIGIN_REF` resolving: K5's `_check_overlap(root, before, local, local)` first when `before` is given, then `local = _d30_before(root, local, recorded, note)`. `push_once`. On "rejected": `fetch_ref`, the marker check, K5's check again, `local = _d30_before(...)` again (now against the fetched tip; reverts and stops happen here, before the merge), then fast-forward as now, or `_merge_into_local(root, local, check, then=lambda merged: _d30_after(root, merged, recorded, note))`; `push_once` once more. If K5's rollback fires after `_d30_before` moved the ref in the same push, it moves the ref to `before` from the current tip, dropping that D30 commit too (P2-A22); the message says to run again.

`fetch`: after `fetch_ref` and the marker checks: when local equals origin's tip or is behind it, as now (a fast-forward leaves no local-only run file); when local is ahead, `_d30_before(root, local, frozenset(), messages.append)`; when they diverged, `local = _d30_before(...)`, then `_merge_into_local(root, local, then=lambda merged: _d30_after(root, merged, frozenset(), messages.append))`. A stop raises `BranchError(1)` (exit 1) with nothing merged or committed; `d30_stops` then reports it to plan 4's `select` until a person fixes it (P2-A17). `fetch` never pushes.

- [ ] **Step 4: run the task's tests and every push and fetch test.** `uv run pytest -q tests/scripts/test_proposals_stale.py tests/scripts/test_proposals_revert.py tests/scripts/test_proposals_push.py tests/scripts/test_proposals_fetch.py tests/scripts/test_proposals_record.py` then `uv run pytest -q` — Expected: PASS.

- [ ] **Step 5: REFACTOR.** `push` now runs K5's check and `_d30_before` as a pair at two points; keep one `_checks_before_push(root, before, local, recorded, note) -> str`. Rerun step 4.

- [ ] **Step 6: commit.**

```bash
git add skills/running-retro-of-retros/scripts/branchops.py tests/scripts/test_proposals_stale.py
git commit -m "feat(132): push and fetch revert, supersede or stop on a stale run, all or nothing (#132 D30 K5)"
```
