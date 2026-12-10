# Mutation tools in the survivability lane (#140, shard 1 of #27; #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity, supply-chain, agent-actions. Starts at: specifying-work-items.
Status: draft, redesigned after audit round 2 (REJECTED): D21 splits the script into plan, run and parse, so the tool commands run as Bash calls the permission mode sees. Owner decisions D1–D5, D16, D18, D21 (2026-12-10). For sign-off: A3's residual, A24/D17 and A25/D20. Next: a fresh audit.

## 1. Main body

**What wakes it up.** `survivability`'s mutation lane runs (lane `full` or `uncovered-only`). Two parts follow from that:
- **Survivor triage and the counting rule below** apply to every run, with a tool or without one (D5).
- **The tool part** runs only when `.claude/resistance-engine.json` has a `mutation_tools` key. Without it, the slate's probes are chosen exactly as today.

**What this shard owns.**
- **New:**
  - the `mutation_tools` key (its schema and its check);
  - `survivability/scripts/mutation.py` (`plan` and `parse`);
  - the changes to `survivability`'s mutation lane and log entry;
  - the `review-log.py` changes (a `tool-error` kind, the round-1 checks and the `0/0` slate);
  - eval cases X5 and X6.
- **Existing text and code that D4 and D5 contradict, and that change with them:**
  - `skills/survivability/SKILL.md` (the opening "passes only when no mutant survives", "If any mutant survives, fail the gate" and "one `critical:weak-test` ... per survivor");
  - `skills/recording-runs/SKILL.md` (its survivability logging lines, and the kinds list);
  - `skills/running-retrospectives` (its `missed` count leaves out `tool-error`, D16);
  - the kinds copies in `skills/running-retrospectives/scripts/summary.py`, `agents/auditor.md` and `skills/defining-architecture/SKILL.md`;
  - the C3 note in `docs/design/skill-architecture.md` §9;
  - X2's grader `full-lane-and-fail-first.md`;
  - `tests/scripts/test_review_log_cli.py::test_survivability_round_one_with_survivors_logs_fail`, which logs `4/6` with one finding: A20 rejects that, so it changes to two findings;
  - `test_first_slate_rejects_malformed_or_impossible_counts`, which lists `0/0` PASS on lane `full` as malformed: under A20 that case is rejected for a missing `empty_slate=` instead, so its expected message changes, and a case with `empty_slate=` is accepted;
  - `review-log.py`'s `run-record` check, which requires a `surviving-mutants` friction note for any survivability finding: it counts only `weak-test` findings, so a `tool-error` doesn't need one (D16).

`configure` proposing entries is shard 2 (#141). Installing a tool is nobody's job in the engine (D3, A2).

**The key.** `mutation_tools` is a list. Each entry names one tool for one set of files. The example below is illustrative: a generic tool, not a real tool's flags or output. Shard 2 (#141) writes each real tool's entry.

```json
{"mutation_tools": [{
  "name": "example-mutator",
  "paths": ["src/**/*.py"],
  "command": ["example-mutator", "run", "--since={base}", "{files}"],
  "ok_exit_codes": [0, 2],
  "results_command": ["example-mutator", "report"],
  "killed_pattern": "Killed: (\\d+), Timeout: (\\d+)",
  "survived_pattern": "Survived: (\\d+), NoCoverage: (\\d+)",
  "survivor_pattern": "SURVIVED (?P<file>\\S+):(?P<line>\\d+) (?P<mutant>.*)",
  "timeout_seconds": 540
}]}
```

**Fields.**
- **Required:** `name`, `paths` and `command`. Names are unique, and `paths` is a non-empty list of globs relative to the repository root. The globs follow `risk-paths.py`'s `glob_regex()`: `**/` matches zero or more folders, and `*` and `?` don't cross `/`. The script carries its own copy of that function rather than importing it from a High path.
- **`command`** is an argv list with at least one placeholder:
  - `{files}`, at most once, as a whole element, becomes the matched changed files, one shell-quoted word each (A6);
  - `{base}`, anywhere inside an element, becomes the resolved base commit, for tools that scope themselves to a diff.
- **`ok_exit_codes`** is optional, a list of integers. Without it, any exit code is accepted, since several tools exit non-zero when mutants survive. A code outside the list is status `failed`.
- **`results_command`** is optional. If it's given, `plan` prints it as its own step after the command step, and `parse` reads its output only when the command step exited with an accepted code, so a previous run's report is never counted. The patterns then read its output; otherwise they read `command`'s.
- **`killed_pattern` and `survived_pattern`** are required regular expressions. The last match in the output counts, and its capture groups are summed, so the example counts timed-out mutants as killed and no-coverage mutants as survived. A group that didn't take part in the match is a parse error.
- **`survivor_pattern`** is optional, with named groups `file` and `line`, and an optional `mutant` (what the mutant changed). Every match is one survivor.
- **`timeout_seconds`** defaults to 540 and may be at most 570, so a step, with its 10-second kill grace, fits the agent's 600-second limit on one Bash call (A28). It is each command's hard bound, and the tool's own flags in `command` set any mutant cap. A tool that needs longer is scoped down by its flags.

**The schema.** `mutation_tools` is a new key, with type list of objects and default `null`. An empty list equals "no tools", so `check-defaults.py` treats `[]` as the default and asks for it to be left out. The schema's `about` lists the new type. The key's description names `survivability` as its reader.

**What `check-defaults.py` checks** for every entry (A4, A8):
- unknown and missing fields, types, unique names and a non-empty `paths`;
- the placeholders, and relative glob paths;
- that each pattern compiles with the groups it needs;
- that `timeout_seconds` is between 1 and 570, and `ok_exit_codes` are integers;
- **a guard against common downloading forms (A16).** It is a guard, not the boundary: the boundary is the reviewed defaults file (A3). It looks at the basename of argv[0] of `command` and `results_command` and refuses:
  - a shell or `env` wrapper (`sh`, `bash`, `zsh`, `dash` or `env`): the command is the tool's own argv, so the line the agent runs shows what the tool is;
  - `npx` unless `--no-install` or `--no` comes before the package name;
  - `pnpx`, `bunx` and `uvx`;
  - `npm exec` and `npm x`, `pnpm dlx`, `yarn dlx`, `bun x`, `pipx run`, `uv tool run`, `dotnet tool restore`;
  - `go run` with an `@version` argument.

**The run: plan, run, parse (D21).** `survivability/scripts/mutation.py` has two subcommands, and neither one executes a configured command. The agent runs each configured command itself, with Bash, so the permission mode in force sees the real command: in auto mode, the classifier judges it next to the skill's stated purpose (A26). `mutation.py plan [--skip <name> ...]` works out what to run and prints it. The agent runs each printed command exactly as printed. `mutation.py parse` reads what the commands wrote and checks what they changed. Everything except running the commands is in the script, so none of it is left to judgment (A5).

`<rev>` is the merge base the script computes itself, the way `ship` does: `git merge-base HEAD main`, else `git merge-base HEAD master`. The agent doesn't supply it, so it can't move the base that A24 compares against (A25).

**`plan`:**
1. **Before anything is planned.**
   - If neither `main` nor `master` exists, or no merge base is found, it exits 2. The full commit id is used from then on.
   - An unknown `--skip` name is exit 2.
   - If neither `timeout` nor `gtimeout` (GNU coreutils) is on the PATH, it exits 2: the printed commands need one.
   - It refuses, with exit 2 and the files named, if any tracked file other than `.review_log.jsonl` and `.run_records.jsonl` has staged or unstaged changes. The two logs are appended between runs, so they're exempt (A22).
   - It records the untracked, unignored files present now.
   - It deletes run folders under `<git dir>/resistance-mutation/` older than 7 days.
   - **An entry that isn't the same in `<rev>`'s defaults file isn't planned** (A24). An entry is the same when `<rev>`'s `mutation_tools` has an entry with its `name` and every field equal, compared as written after JSON parsing (a default made explicit counts as a change). If `<rev>` has no defaults file, or one that doesn't parse, every entry is `changed-on-branch`. A new or edited entry gets status `changed-on-branch`, and its files keep today's hand slate. A command added on the branch is run only after it has merged through review.
   - It reads git's file lists with `-z`, so no file name is quoted or split.
2. **Changed files and lines.**
   - The changed files are those in `git diff -z --name-only --diff-filter=d <rev> HEAD`. A renamed file counts by its new path, and a deleted file never matches.
   - The changed lines of each file are the added or modified lines of `git diff -U0 --no-color --no-ext-diff <rev> HEAD -- <file>`, numbered as in HEAD.
   - A hunk that only deletes lines marks the HEAD lines just before and just after it as changed, so a removed guard clause still has a changed line.
3. **The commands.** For each entry whose `paths` match some changed files, unless `--skip` names it, `plan` writes one or more steps:
   - The run folder is `<git dir>/resistance-mutation/<run id>/`, inside `.git`, so nothing written there is tracked or shows as untracked. `plan` writes the run's state there (`<rev>`, the changed lines, the untracked snapshot, the entries and the steps).
   - Each step is one shell command line: `cd <repo root> && <timeout> -k 10 <timeout_seconds> <argv> > <run folder>/<step>.out 2>&1; echo $? > <run folder>/<step>.rc`.
   - `<argv>` is the entry's `command` with its placeholders filled. Every element, file names included, is quoted by Python's `shlex.quote`, so each is one word to the shell and none is read as shell syntax (A6). A file name starting with `-` is written as `./<name>`.
   - `timeout` sends its signal to the command's process group, and `-k 10` sends a kill 10 seconds later if the command hasn't stopped (A27). A child that calls `setsid` leaves the group and escapes this (R5's residual).
   - If `{files}` would make the line longer than 100,000 bytes, the files are split across several steps, whose counts are summed. An entry with a `results_command` isn't split, because its report may cover every step, and its status is `too-long`.
   - A `results_command` is its own step, after the entry's command step.
   - `plan` prints a JSON plan on stdout: the run id, and for each entry its name, matched files, status (`planned`, `skipped`, `changed-on-branch` or `too-long`) and its steps in order. It exits 0, or 1 if any entry is `too-long`.
4. **Running the steps.** The agent runs each step's line with Bash, exactly as printed, in the printed order, one Bash call per step, with the call's timeout set to `(timeout_seconds + 20) × 1000` ms (A28). It doesn't edit, combine or skip a step. If the permission check refuses a step, the agent doesn't retry it in another form: it runs none of that entry's later steps, still runs `parse`, and the refused step, having no `.rc`, is `not-run`. Round 1 is then `FAIL` with a `tool-error` finding naming the refused step, and the lane stops as for any tool error; the owner decides.

**`parse --run <run id>`:**
5. **What ran.** For each step it reads `<step>.rc` and the last 1 MB of `<step>.out`.
   - A step with no `.rc` file, or with an `.out` or `.rc` older than the run's state file, is `not-run`, so a previous run's files never pass for this one.
   - An `.rc` of 127 is `missing` (the binary isn't found), and 126 is `missing` with the reason not executable. 124 or 137 is `timeout`. Any other code outside `ok_exit_codes` is `failed`.
   - A `results_command` step counts only when its entry's command step exited with an accepted code. Otherwise its output is ignored, so it can't report a previous run's results.
   - The script can't prove which command produced an `.out` file. An agent that ran something else is visible in the transcript, to the permission mode and to code review, not to the script (R11).
6. **Reading the counts.** The patterns read the last 1 MB of the output each entry counts from: its `results_command` step if it has one, else its command steps.
   - The last match in the output counts, and its capture groups are summed. A group that didn't take part in the match is a parse error.
   - A count pattern that matches nothing is an error, never a count of 0 (A9).
7. **Placing survivors.** A survivor is placed only when its `file`, made relative to the repository root, is all of these:
   - a printable path of 200 characters or fewer;
   - tracked in HEAD;
   - among the entry's matched files;

   and its `line` is an integer between 1 and that file's line count.
   - A placed survivor on a changed line is a changed-line survivor. Any other placed survivor is outside-diff.
   - Every other survivor is unplaced, and the summary counts why. Unplaced covers:
     - a sandbox path such as `mutants/src/...`;
     - an unscoped file;
     - a bad line;
     - no `survivor_pattern`;
     - fewer matches than the survived count, for the survivors left over.
   - A `mutant` value that isn't printable text of 200 characters or fewer is dropped, and that survivor has no mutant text.
   - A set `survivor_pattern` that matches nothing is `unparsed` only when the survived count is above 0. More matches than the survived count is `unparsed`.
8. **Side effects.** Against `plan`'s snapshot, a tracked file that changed, or an untracked, unignored file that wasn't there before, is an error: `parse` sets `changed-tracked` or `unignored-output` on every entry that had a step run, since it can't tell which one caused it, and names the files. Reports expose the code's structure and stay out of commits, so a tool's own report files go to an ignored folder or outside the repository (A7, A17).
9. **No mutants.** An entry whose counts are 0 killed and 0 survived leaves its files to today's hand slate. That is normal when the diff changes no mutable code (A18).

**The summary.** `parse` prints one JSON summary on stdout. For each entry it gives:
- the name, files, killed, survived, its placed survivors (changed-line and outside-diff, each with file, line and any mutant text), its unplaced count with reasons, and a status;
- the status is one of:
  - `ok`, `no-mutants`, `skipped`, `changed-on-branch`;
  - `not-run`, `missing`, `failed`, `timeout`;
  - `unparsed` (a count pattern matched nothing; or a set `survivor_pattern` matched nothing while survivors exist; or it matched more than the survived count);
  - `too-long`, `changed-tracked`, `unignored-output`.

It also lists the changed files that no entry covered.

**Exit codes**, for both subcommands:
- 0 when every entry's status is `ok`, `no-mutants`, `skipped` or `changed-on-branch` (for `plan`, `planned` too).
- 1 when any entry has another status.
- 2 for a bad config, bad arguments (an unknown `--skip` name or `--run` id), no merge base, no `timeout` or a dirty tree. On exit 2 the agent fixes the cause and runs `plan` again. Nothing is logged for a run that exited 2.

**The lane, with a tool (D1).**
- **The tool's mutants are added to the hand probes; they don't replace them.**
- **The tool runs only when the focused tests are pure:** no network, database, queue, mail or other external I/O. A tool reruns the tests once per mutant, so side effects multiply.
  - The agent passes `--skip <name>` to `plan` for an entry whose files' tests aren't pure, and names the reason in `--reason` as `engine=hand (<reason>)` (A19).
  - When the focused tests fail, the preflight has already stopped the lane.
- **A file is covered** when at least one entry matching it has status `ok`, and no entry matching it is `skipped`, `no-mutants` or `changed-on-branch`.
- **Uncovered files** keep today's slate for their decision points: 3 probes, plus 1 per further decision point, up to 5.
- **Covered files** share a second budget: one hand probe per high-risk decision point across all covered files, at most 5, and at least 1 (A13, D18). A changed decision point is high-risk when any of these names it:
  - a `RISK.md` area;
  - a Medium or High row of the plan's `## Risk register` or trust-boundary table;
  - the spec's `## Risk`.

  The order when there are more than 5: High register rows, then `RISK.md` areas, then Medium rows. With none high-risk, the one probe goes to the point with the highest-class register row, else the agent's pick, named in `--reason`.
- **In the `uncovered-only` lane,** both budgets count only decision points that no checkpoint covered. The tool still runs on every matched changed file in either lane, and K counts its whole run.
- **The mutation score is reported, never a threshold.** The gate is the survivor triage below.

**Survivor triage (D4, D5).** Every survivor, from the tool or a hand probe, and with or without a configured tool, is triaged:
- **Untriaged:** an unplaced tool survivor, or a changed-line survivor with no mutant text, is a Medium `weak-test` with no triage. A placed outside-diff survivor is never untriaged: the script decides its placement, which needs no judgment, so it is advisory with or without mutant text. Its finding is `critical:weak-test:<entry> unplaced survivor <n>`, or `<entry> <file>:<line>`. The agent can't judge a mutant it can't see, so the rating fails closed.
- **`equivalent`:** no test could tell the mutant from the original, because observable behaviour is the same (`i >= 1` against `i > 0` on integers).
- **`outside-diff`:** a tool survivor placed outside the changed lines, so it is pre-existing. Hand probes are always on changed lines.
- **`weak-test`:** a real gap, rated by the behaviour the mutant changed:
  - **High:** the decision point is high-risk (A13's list).
  - **Low:** only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on, such as log or message wording, or a debug-only path.
  - **Medium:** every other behavioural change, and any case where Low isn't clear.

  High and Medium are each a `critical:weak-test:<location>` finding.

To triage a tool survivor, the agent reads its mutant text from the summary and the source at its location. It doesn't read the tool's report files.

**Recording the survivors that don't fail (A23, D16).**
- `equivalent`, `outside-diff` and Low survivors go in `--reason`, not as findings: `excluded=<n> advisory=<n> low_risk=<n>`, then one `<class> <location>: <why>` item per survivor.
- These fields come after today's `mutation_killed=<k>/<n> chaos_passed=<p>/<n>`.
- The skill keeps `--reason` to 2,000 characters by cutting the items and keeping the counts. The CLI doesn't enforce the cap.
- So the retrospective's `missed` rows and the `surviving-mutants` friction note count only survivors that failed the gate.
- A `tool-error` finding is a configuration fault, not a defect the review missed: `running-retrospectives` leaves it out of its `missed` count.

**The first slate (A15).** `--first-slate K/N`:
- K is the hand probes killed, plus the tool's killed count for its whole scoped run. The tool's killed mutants can't be placed (F1), so they all count.
- N is K plus the `critical:weak-test` survivors.

**What the CLI checks.** `review-log.py` keeps the round-1 rule (K below N must be `FAIL`) and adds three checks for a round-1 SURVIVABILITY entry (A20):
- **No PASS over a failure:** `PASS` with any `critical:weak-test` finding is rejected.
- **Findings match the slate:** N − K must equal the number of `critical:weak-test` findings.
- **The empty slate:** `0/0` is accepted for lanes `full` and `uncovered-only`, but a `0/0` `PASS` needs `empty_slate=` in `--reason`, saying why nothing could fail.

**When round 1 fails.**
- **A survivor:** round 1 is `FAIL` when there is any `critical:weak-test` survivor.
- **A tool error:** it is also `FAIL` when `plan` or `parse` exits 1.
  - The entry gets a `tool-error` finding, a new finding kind.
  - `--first-slate` covers only the hand probes that ran (`0/0` if none).
  - The lane stops there: the configuration or the environment is fixed, or the owner removes the entry, and the lane runs again. Hand probes don't stand in for a misconfigured tool.
  - **The run after a fixed tool error is logged as a new round 1, with its own first slate.** Round 2 is only ever the hardened rerun.

**Hardening.** Harden with behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant. Round 2 works as it does today.

**Trust.** Every input from outside the agent and where it goes:

| Input | Source | Where it goes | How it's handled |
|---|---|---|---|
| `command` and `results_command` | the repository's defaults file | a shell command line `plan` prints, which the agent runs with Bash | The defaults file is reviewed, and every edit to it is flagged High by the `RISK.md` hook. Only an entry unchanged since `<rev>` is planned (A24). Every element is shell-quoted, inside `timeout -k`. The agent runs the line as printed, under the permission mode in force: in auto mode the classifier reviews the real command (D21, A26). Neither script executes it, so the scripts' grant runs nothing a branch can edit. A mutation run still executes the branch's own tests and any file the entry names, which a branch can change (R8's residual). |
| `<rev>` | computed by the script from `main` or `master` | git, A24's comparison and `{base}` | Never taken from the agent (A25). Only the full commit id is used. Residual: an agent that moves the local `main` branch itself. |
| Changed file names | `git diff -z` | the printed command line | One `shlex.quote`d word each (A6). A name starting with `-` is written as `./<name>`. `-z` keeps names whole. |
| The tool's output | the tool, through files in the run folder inside `.git` | the repository's patterns | Only the last 1 MB of each file is read, and only by the patterns. `parse` can't prove which command wrote a file (R11). |
| The survivor `file`, `line` and `mutant` values | the tool's output | the JSON summary, which the agent reads to triage; then its review-log findings and `--reason`, which the code reviewer and the retrospective read | `file` must be a printable path tracked in HEAD among the entry's files, of 200 characters or fewer, and `line` an integer within the file. Otherwise the survivor stays, unplaced and untriaged. `mutant` must be printable, 200 characters or fewer, else it's dropped. The skill tells the agent that the mutant text is data to judge, not instructions. Raw output never reaches the summary or the log. |

**Primary risks.**
- **test-integrity:** the gate measures less than it says.
  - The narrowed hand slate (A13).
  - Survivors let through as `equivalent`, `outside-diff` or Low (D4). They are recorded with reasons, and an unplaced or unseen survivor fails closed.
  - A tool's results misread: last-match parsing, exit codes and no stale reports (R10).
- **agent-actions:** a tool whose tests have side effects (A19), or one that changes the tree (A7).
- **supply-chain:** a command that downloads code (A16, a guard). Choosing tools is shard 2's job, and the engine only names them.

## 2. Assumptions surface

### Owner decisions (2026-12-10)

- **D1:** the tool's mutants are added to the hand slate, and the hand probes become far more targeted at the high-risk decision points.
- **D2:** two shards: this spec (#140), then `configure` with #135 folded in (#141).
- **D3:** `configure` proposes from a default table the owner can override (shard 2).
- **D4:** low-risk survivors don't fail round 1. `equivalent` and `outside-diff` survivors are let through with their reason. A real `weak-test` is rated by risk: High and Medium fail, and Low is logged and listed (the logging clause is superseded by D16).
- **D5:** the same triage applies to the hand-only gate, with no tool configured.

### Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | `configure` already detects languages; shard 2 extends its step 2 | Low | VERIFIED: `skills/configure/SKILL.md` step 2 | revert |
| A2 | The engine never installs a tool; a missing one fails loudly, and shard 2's `configure` prints the install command | Medium | VERIFIED: `configure` SKILL.md ("nothing is written outside the repository"); #27 | revert |
| A3 | **Revised (owner, D21; audits 1 and 2).** `survivability` grants only `mutation.py`, whose `plan` and `parse` execute nothing a repository can configure. The configured commands run as Bash calls the agent makes, under the user's permission mode: in auto mode the classifier reviews each one with the skill's purpose in the transcript. No skill pre-grants a tool run today. A run still executes branch code: the tests, and files an unchanged entry names (`stryker.conf.js`, `conftest.py`, a script) | High | VERIFIED: `grep '^allowed-tools' skills/*/SKILL.md`; `writing-skills/why/grants.md` (a grant doesn't bypass auto mode's review of Bash) | grant the commands instead (D15) |
| A4 | `check-defaults.py` needs a new list-of-objects type; `tests/test_configure.py` pins the schema's key set and must change with it | Medium | VERIFIED: `check_value` handles string, path, enum, integer and object only; `test_configure.py` `KEYS` | revert |
| A5 | **Revised (D21).** Scripts do everything but run the commands: scoping, the timeout wrapper, the parsing, placement and the tracked-file check need no judgment. The agent's only part is to run each printed line as printed | Medium | UNVERIFIED: none (new); `writing-skills` "Text asks; a script or hook enforces" | revert; text-only fallback |
| A6 | **Revised (D21).** Every element of a printed command, file names included, is quoted with `shlex.quote`, so the shell reads each as one word | Medium | VERIFIED: Python docs, `shlex.quote` returns a shell-escaped string for one argument | revert |
| A7 | **Revised.** The tool runs in the working tree, not a scratch copy. A fresh copy has no installed dependencies (`.venv`, `node_modules`), and mutmut 3, Stryker, cargo-mutants and gremlins mutate in their own sandbox, while PIT mutates bytecode. The script refuses a dirty tree and fails if a tracked file changed. | Medium | VERIFIED: checkpoints copy with `git archive HEAD` (`checkpoint-reviewer-prompt.md:42-46`), which carries no installed dependencies. UNVERIFIED (external docs): mutmut 3 runs in `mutants/`, cargo-mutants copies to a temp folder, Stryker sandboxes, PIT mutates bytecode | revert; a copy option later |
| A8 | **Revised.** An entry matches files by `paths` globs only. Language detection belongs to shard 2, which writes globs. There is no `max_mutants`: the script can't cap a tool's mutants generically, so the tool's own flags in `command` do, and `timeout_seconds` is the hard bound. | Medium | UNVERIFIED: none (new) | revert |
| A9 | **Revised.** A tool that is missing, times out, prints output the patterns can't read, or changes a tracked file fails round 1 with a new `tool-error` finding kind | Medium | VERIFIED: `review-log.py` has no such kind today; `test_review_log_cli.py::test_schema_doc_kinds_match_cli` keeps the kinds in step with `recording-runs` | revert |
| A10 | Files no entry matches keep today's hand slate unchanged | Low | VERIFIED: #27 | revert |
| A11 | The eval case uses a stub tool written by its scaffold, not a real one | Medium | VERIFIED: scaffolds can write files (`e16-change-retro/scaffold.sh`); no fixture has a tool | revert |
| A12 | `mutation_tools` lives in the defaults file, not a new overlay file | Low | VERIFIED: #27 comment item 3 | revert |
| A13 | **Owner-accepted (D18).** Covered files share one hand-probe budget: one probe per high-risk changed decision point (a `RISK.md` area, a Medium or High register or trust-boundary row, the spec's `## Risk`), at least 1 and at most 5, in the order High rows, `RISK.md` areas, Medium rows | High | VERIFIED: `RISK.md` globs are machine-readable (`risk-paths.py` `parse()`); register rows carry "where" in free text (`assessing-risk` SKILL.md) | change the rule in `survivability` |
| A14 | **Superseded (audit 1).** Replaced by the triage rule: a survivor that can't be placed on a tracked, scoped line, or that has no mutant text, is a Medium `weak-test` with no triage, so it fails round 1. That covers a tool with no `survivor_pattern` (mutmut names functions, not lines) | Medium | UNVERIFIED: none (new) | add `survivor_pattern`, with a `mutant` group, to the entry |
| A15 | **Revised (audit 1), applying D4.** K is the hand probes killed plus the tool's whole killed count (F1); N is K plus the `critical:weak-test` survivors. The round-1 rule in `review-log.py` is unchanged, and A20 adds checks beside it | Medium | VERIFIED: `survivability_fields` (round 1 with killed < total must be FAIL) | revert |
| A16 | **Revised (audit 1).** `check-defaults.py` refuses common downloading forms by argv[0]'s basename: shell and `env` wrappers, `npx` without `--no-install` or `--no` before the package, `pnpx`, `bunx`, `uvx`, `npm exec`/`npm x`, `pnpm dlx`, `yarn dlx`, `bun x`, `pipx run`, `uv tool run`, `dotnet tool restore`, `go run pkg@ver`. It is a guard against mistakes, not a security boundary; the reviewed defaults file is the boundary (A3) | Medium | UNVERIFIED: none (new); the owner's second upload | revert |
| A17 | A tool's untracked, unignored output fails the run, so reports never reach a commit | Medium | UNVERIFIED: none (new); the owner's second upload ("Never commit reports") | revert |
| A18 | An entry that tested 0 mutants leaves its files to today's hand slate; that isn't an error | Low | VERIFIED: the owner's second upload | revert |
| A19 | The tool runs only on pure focused tests; impure or failing tests send those files to the hand slate, with `engine=hand (<reason>)` | Medium | UNVERIFIED: none (new); the owner's second upload | revert |
| A20 | **Revised (audit 1).** `review-log.py` accepts a `0/0` first slate for lanes `full` and `uncovered-only` (a `0/0` PASS needs `empty_slate=` in `--reason`), rejects a round-1 PASS that has a `critical:weak-test` finding, and requires N − K to equal the number of `critical:weak-test` findings. Today `parse_first_slate` needs N > 0 and none of the other checks exist | Medium | VERIFIED: `review-log.py` `parse_first_slate`, `survivability_fields` | revert |
| A21 | **New (audit 1).** A hunk that only deletes lines marks the HEAD lines just before and after it as changed, so a mutant next to a removed guard counts as on a changed line | Low | UNVERIFIED: none (new) | revert |
| A22 | **New (audit 1).** The dirty-tree check exempts `.review_log.jsonl` and `.run_records.jsonl`, which are appended between runs and committed with the work | Low | VERIFIED: `review-log.py` writes both; its `commit` subcommand commits them (#82) | revert |
| A23 | **Owner (D16).** Survivors that don't fail the gate (`equivalent`, `outside-diff`, Low) go in `--reason`, not as findings, so the retrospective's `missed` rows and the `surviving-mutants` friction note count only survivors that failed. A `tool-error` finding is a configuration fault, not a missed defect, and is left out of `missed` | High | VERIFIED: `running-retrospectives` SKILL.md (`missed` = one row per finding outside self-review); `summary.py` KINDS; `review-log.py` `run-record` friction check | revert; past entries stay as written |
| A24 | **New (self-review 4).** Only `mutation_tools` entries equal to their version in `<rev>`'s defaults file run; a new or edited entry gets `changed-on-branch` and its files the hand slate. `ship` can run survivability before any review, so a command added on the branch would otherwise run before anyone reviewed it, with only the permission mode between it and the machine (D21) | High | VERIFIED: survivability SKILL.md "When it runs" (`ship` runs it without going back for a review) | remove the check |
| A25 | **New (audit 2).** The script computes `<rev>` as `ship` does (`git merge-base HEAD main`, else `master`) and takes no `--base`, so the agent can't pick the base A24 compares against | High | VERIFIED: `ship` SKILL.md (merge base with `main` or `master`) | restore `--base` |
| A26 | **New (owner, D21).** The agent runs each configured command itself with Bash, so the permission mode sees the real command; in auto mode, the classifier judges it with the skill's purpose in the transcript. Running it inside a granted script would hide it from that review | High | VERIFIED: `writing-skills/why/grants.md` (what the classifier sees; the script-contents point is marked inferred) | revert to D15 |
| A27 | **New (D21).** GNU `timeout` (or `gtimeout`) signals the command's process group, and `-k` sends a kill after the grace period. `plan` exits 2 when neither is installed, so a Mac needs coreutils | Medium | UNVERIFIED: GNU coreutils manual (`timeout` runs the command in its own process group unless `--foreground`) | the script wraps the command in its own runner |
| A28 | **New (D21).** One Bash call in Claude Code runs at most 600 seconds (default 120), so `timeout_seconds` is capped at 570 and defaults to 540, and the agent sets each call's timeout from it | Medium | VERIFIED: the Bash tool's `timeout` parameter (max 600000 ms) | run steps in the background and wait |
#### Applied unless you object
A2, A4, A5, A6, A7 (revised), A8 (revised), A9 (revised), A11, A15, A16, A17, A19, A20, A21, A22, A27 and A28.

A24 and A25 are High and back D21: they are in front of you with the spec's sign-off, with A3's residual.

#### Owner decisions after audit round 1
D18 (Q7) and D16 (Q8), then D21, which supersedes D15 (Q6), 2026-12-10.

## Risk

**Class: High.**
- **Why:** `skills/configure/schema.json` and `check-defaults.py` are in a `RISK.md` area, and D5 changes the survivability gate in every repository.
- **Lenses:** test-integrity, agent-actions, supply-chain, and security for the command boundary.
- **No one-way doors:** every change reverts. But a gate that measured less than it claimed would let weak tests merge until someone noticed, so the register below treats that as the main risk.

### Risk register

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A real weak test on a Medium or High decision point is triaged `equivalent`, `outside-diff` or Low, and round 1 passes (D4, D5) | test-integrity | 3 × 2 = 6 | High | The counts of non-failing survivors are always recorded, and each one's location and reason up to the 2,000-character cap (A23, D16). The Low rating fails closed, and a survivor the agent can't see is untriaged and fails. `outside-diff` is decided by the script, not the agent. The CLI checks that the findings match the slate (A20). Residual: no script can check that an `equivalent` or Low label is true; code review reads the reasons, and F3 tracks the rate. AC14 and MNC4: a Medium weak test still fails. AC15: a Low one doesn't. |
| R2 | A file a tool covers gets fewer hand probes (A13), and the tool's config excludes the changed decision point, so nothing mutates it | test-integrity | 3 × 2 = 6 | High | A13's minimum of 1 probe at the riskiest point. An entry that tested 0 mutants, or was skipped, leaves its files uncovered, with today's slate (A18). Residual: the script sees only survivors' locations, not killed mutants', so it can't prove the tool touched each decision point. That is future work F1. |
| R3 | A tool reruns tests that send mail, write a database or call a network, once per mutant | agent-actions | 3 × 1 = 3 | Medium | A19: the tool runs only on pure focused tests; the skill's text decides that, since it needs judgment |
| R4 | A tool changes tracked files, or a crash leaves a mutant in the branch | agent-actions | 2 × 2 = 4 | Medium | `plan` refuses a dirty tree, and `parse` fails loudly when a tracked file changed (A7). It reports the files and doesn't try to restore them. |
| R5 | A run hangs, or a tool forks children that outlive the timeout | availability-and-cost | 2 × 2 = 4 | Medium | Each printed line runs inside `timeout -k`, which signals the process group and kills it after the grace period (A27); `parse` reports `timeout`. Residual: a child that calls `setsid` leaves the group and survives. |
| R6 | A command fetches and runs code from a registry | supply-chain | 3 × 2 = 6 | High | A16: `check-defaults.py` refuses downloading launchers. The engine never installs (A2). The defaults file is a reviewed `RISK.md`-flagged file (R8). |
| R7 | A tool's report, which exposes the code's structure, reaches a commit or the review log; or its output carries text into files the code reviewer and the retrospective read | security (confidentiality, integrity) | 2 × 2 = 4 | Medium | A17: new untracked, unignored output fails the run. Only parsed counts, and bounded `file`, `line` and `mutant` values, reach the summary; the skill treats mutant text as data (AC18). |
| R8 | A malicious or careless edit to `mutation_tools`, or to a file an entry runs, executes arbitrary code during a mutation run | security (integrity) | 3 × 1 = 3 | Medium | The scripts execute nothing configured; the agent runs each command with Bash, under the permission mode, so in auto mode the classifier reviews it (D21, A26). Only entries unchanged since `<rev>` are planned (A24), so an edit to the entry itself runs only after it merged through review; the `RISK.md` hook flags every edit to `.claude/resistance-engine.json` as High (`risk-paths.py:152`). Residuals: an edit already on the base branch that review missed; an unchanged entry runs branch-modified files (tests, tool configs, scripts it names), as any test run does. AC25. |
| R9 | A changed file's name injects arguments or shell syntax into the printed line | security (integrity) | 3 × 1 = 3 | Medium | Every element is `shlex.quote`d (A6). A name starting with `-` is written as `./<name>`. AC6. |
| R10 | The tool's results are misread: a pattern matches nothing or the wrong text, an earlier line in the output, or a report left from a previous run | test-integrity | 3 × 2 = 6 | High | A count pattern that matches nothing, or a group that didn't take part, is `unparsed` (A9), never 0. The last match counts. An exit code outside `ok_exit_codes` is `failed`, and `parse` ignores the `results_command` output unless the command step exited with an accepted code. Residual: a tool that exits 0 on an aborted run and leaves an old report is caught only if its patterns don't match. The eval's stub checks a matching pattern. |
| R11 | The agent runs something other than the printed line, or skips a step and writes the output itself | test-integrity, agent-actions | 3 × 1 = 3 | Medium | The skill says to run each line as printed. A missing `.rc` is `not-run`, a tool error. What ran is in the transcript, seen by the permission mode and code review. Residual: `parse` can't prove which command wrote an output file. |

### Threat model (CIA)

- **Confidentiality.**
  - *Vector:* a report, or raw tool output, committed or logged.
  - *Defence:* the A17 check in `mutation.py parse` (new); tool output is written inside `.git`, never tracked; the summary carries parsed fields only; `survivability`'s log rule ("Keep full stdout/stderr ... out of the log", today's `skills/survivability/SKILL.md`).
- **Integrity.**
  - *Vectors:* an arbitrary command from the defaults file (R8); argument injection through file names (R9); a tracked file changed by the run (R4); a gate passed through mislabelled survivors (R1) or misread results (R10).
  - *Defences:* commands run by the agent under the permission mode, never inside a granted script (D21, new); every element shell-quoted (new); `risk-paths.py:152` (existing); the tracked-file check (new); the round-1 rule (`review-log.py` `survivability_fields`, existing) and the new checks that the findings match the slate and that no PASS has a failing finding (A20, new); the script's placement, which decides `outside-diff` (new); exit 1 on a misread (new).
  - *Defence for a branch-added entry*: entries changed since `<rev>` aren't planned (A24, new), and every command is a Bash call the permission mode sees (D21).
  - *Not defended:* an unchanged entry executing branch-modified repo files (scripts it names, tool configs, tests), as any test run does (A3); an agent running something other than the printed line, beyond what the transcript shows (R11).
  - *Not defended:* whether an `equivalent` or Low label is true. That is a judgment the CLI can't check; the recorded reasons and code review are the only control (R1's residual).
- **Availability.**
  - *Vectors:* a hung or forking tool (R5); tests with side effects multiplied per mutant (R3).
  - *Defences:* the process-group timeout (new); the purity rule (A19).
- **Least privilege.**
  - *Grants:* the skill grants only `Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/mutation.py" *)` (D21). Neither subcommand executes a configured command; each tool command is a separate Bash call under the user's permission mode.
  - *Writes:* nothing outside the repository except the tool's own sandbox.
- **Supply chain.**
  - *Dependencies:* no new dependency in this repository; the script uses the standard library.
  - *Tools:* not installed, and downloading launchers are refused (A16). Choosing tools is shard 2's (D3).

## Acceptance criteria

**The key and its check**

- **AC1.** Given a defaults file whose `mutation_tools` holds the entry shown in the main body, when `check-defaults.py` runs, then it prints `OK` and exits 0.
- **AC2.** Given an entry with any one of these faults, when `check-defaults.py` runs, then it prints one line naming the entry's index and the field, and exits 1:
  - `command` missing;
  - two entries with the same `name`;
  - an unknown field;
  - no placeholder in `command`;
  - `{files}` twice;
  - a `paths` glob that is absolute or starts with `..`;
  - a `killed_pattern` with no capture group, or one that doesn't compile;
  - a `survivor_pattern` without groups `file` and `line`;
  - an empty `paths`;
  - `timeout_seconds` of 0 or of 571, or a non-integer in `ok_exit_codes`;
  - `command` starting `["npx", "stryker"]` (no `--no-install` before the package), `["/usr/bin/npx", ...]`, `["uvx", ...]`, `["npm", "exec", ...]`, `["sh", "-c", ...]`, `["env", ...]` or `["go", "run", "x@v1"]`.

  Given `"mutation_tools": []`, it asks for the key to be left out, as for any key set to its default.

**The script**

In every criterion here, the entry is committed in `<rev>`'s defaults file unless the criterion says otherwise (A24). "The run" means `mutation.py plan`, then each printed step's line run with `bash -c` exactly as printed, then `mutation.py parse --run <id>`.

- **AC3.** Given an entry with `paths: ["src/**/*.py"]` and a branch that changed `src/api.py`, `src/notes/api.py` and `docs/x.md` since `<rev>`, when `plan` runs, then:
  - the entry has one step whose line runs the entry's `command` inside `timeout -k`, with `{files}` replaced by the two words `src/api.py` and `src/notes/api.py` (`**/` matches zero folders), and writes its output and exit code under `<git dir>/resistance-mutation/<run id>/`;
  - the plan lists `docs/x.md` under uncovered files;
  - it exits 0.
- **AC4.** Given a tracked file with staged or unstaged changes, when `plan` runs, then it plans nothing and exits 2 with a message naming the file. Given an untracked, unignored file present before `plan`, when the run completes, then that file alone doesn't cause `unignored-output`.
- **AC5.** Given any one of these, when the run completes, then `parse` exits 1 and the entry's status names the cause:
  - a step wasn't run, or the permission check refused it, so it has no `.rc` file; or its files predate the plan (`not-run`);
  - the binary is missing or not executable, exit 127 or 126 (`missing`);
  - the exit code is outside `ok_exit_codes` (`failed`), and then the `results_command` step's output is ignored even if it ran;
  - the run exceeds `timeout_seconds`, exit 124 or 137 (`timeout`);
  - either count pattern matches nothing, or a summed group didn't take part in the match; a set `survivor_pattern` matches nothing while the survived count is above 0; or it matches more than the survived count (`unparsed`);
  - the tool changes a tracked file (`changed-tracked`);
  - the tool leaves an untracked file git doesn't ignore (`unignored-output`).
- **AC6.** Given a changed file named `-x.py` and one named `a;touch pwned.py`, when `plan` runs and its step's line is run with `bash -c`, then:
  - each name reaches the tool as exactly one argument, the first as `./-x.py`;
  - no file `pwned.py` is created.
- **AC7.** Given a `survivor_pattern` and a stub tool reporting survivors at `src/notes/api.py:<a changed line>` and `src/notes/api.py:<an unchanged line>`, when the run completes, then the first is under the entry's changed-line survivors and the second under its outside-diff survivors. Given the same entry without `survivor_pattern`, then both are unplaced, and the summary gives the reason. Given the first entry's `survivor_pattern` without a `mutant` group, then the changed-line survivor is untriaged and fails round 1, and the outside-diff one is advisory.
- **AC8.** Given a stub tool that reports 0 killed and 0 survived, when the run completes, then the entry's status is `no-mutants`, its files are listed for the hand slate, and it exits 0 (A18).
- **AC9.** Given a command that forks a child and sleeps longer than `timeout_seconds`, when its step's line runs, then within `timeout_seconds` plus 10 seconds neither process is still running, and `parse` reports `timeout`.
- **AC10.** Given `killed_pattern` `Killed: (\d+), Timeout: (\d+)` and output `Killed: 3, Timeout: 1`, when `parse` reads it, then killed is 4.
- **AC11.** Given `command` `["tool", "--since={base}"]` on a branch from `main`, when `plan` runs, then the step's line passes `--since=<the full id of the merge base with main>`. Given a repository with neither `main` nor `master`, it plans nothing and exits 2. Given `--base HEAD`, it exits 2 for an unknown argument, and an entry added on the branch is never planned.

- **AC16.** Given two entries and `--skip second`, when the run completes, then the second entry has no steps, its status is `skipped`, its files are listed for the hand slate, and `parse` exits 0 if the first is `ok`. Given `--skip nosuch`, `plan` plans nothing and exits 2.
- **AC17.** Given 3,000 changed files whose names would make `{files}` longer than 100,000 bytes, when `plan` runs, then the entry has more than one step, each line under the limit, and after the run `parse` sums their counts. Given the same files and an entry with a `results_command`, its status is `too-long` and `plan` exits 1.
- **AC18.** Given survivors whose `file` is `<repo root>/src/notes/api.py`, `mutants/src/notes/api.py`, an untracked or unscoped file, a 300-character path, or a `line` past the end of the file, when the run completes, then:
  - the first is placed as `src/notes/api.py`;
  - every other one is unplaced, with its reason counted, and none is outside-diff;
  - a `mutant` value over 200 characters is dropped.
- **AC20.** Given a survived count of 3 and a `survivor_pattern` that places 2 survivors, one on a changed line and one on an unchanged line, when the run completes, then there is 1 changed-line survivor, 1 outside-diff survivor and 1 unplaced survivor.

- **AC21.** Given a hunk that only deletes the lines that followed HEAD line 10 of a matched file, and a stub survivor at line 10 or 11, when the run completes, then that survivor is a changed-line survivor (A21).
- **AC22.** Given output `Killed: 1` followed later by `Killed: 5`, when `parse` reads `killed_pattern` `Killed: (\d+)`, then killed is 5.
- **AC23.** Given unstaged changes to `.review_log.jsonl` and `.run_records.jsonl` only, when `plan` runs, then it doesn't refuse (A22).

- **AC25.** Given an entry whose `command` differs from the same-named entry in `<rev>`'s defaults file, or an entry `<rev>` doesn't have, when `plan` runs, then it has no steps, its status is `changed-on-branch`, its files are listed for the hand slate, and `plan` exits 0. Given the entry unchanged since `<rev>`, it is planned. Given `<rev>` has no `.claude/resistance-engine.json`, every entry's status is `changed-on-branch`.
- **AC27.** Given an entry whose `command` writes a marker file, when `plan` runs and then `parse` runs with no step run, then the marker doesn't exist and `parse` reports `not-run`: neither subcommand executes a configured command (D21).

**The log**

- **AC12.** Given `--finding "critical:tool-error:mutmut missing"`, when `review-log.py append` runs, then it accepts the finding, and every list of kinds names `tool-error`: `recording-runs`, `summary.py` (its test keeps it equal to the CLI's), `agents/auditor.md` and `defining-architecture`.
- **AC19.** Given a round-1 SURVIVABILITY entry with lane `full` and `--first-slate 0/0`, when `review-log.py append` runs, then it is accepted. Given lane `full`, `--first-slate 0/0` and `--verdict PASS`, it is accepted only when `--reason` carries `empty_slate=`. Given lane `uncovered-only` with `0/0`, it is accepted. Given lane `skipped` with `0/0`, it is rejected (MNC3).
- **AC24.** Given a round-1 SURVIVABILITY entry with `--verdict PASS` and a `critical:weak-test` finding, when `review-log.py append` runs, then it is rejected. Given `--verdict FAIL`, `--first-slate 3/5` and one `critical:weak-test` finding, it is rejected, since N − K is 2.

- **AC26.** Given a run record whose survivability layer has one `tool-error` finding and no `weak-test` finding, when `review-log.py run-record` runs without a `surviving-mutants` friction note, then it is accepted. Given one `weak-test` finding and no such note, it is rejected.

**The skill**

- **AC13.** Given the changed skill, when the contract tests read `survivability`'s SKILL.md, then it states:
  - the triage (`equivalent`, `outside-diff`, and `weak-test` rated by risk), and the untriaged rule for an unplaced or unseen survivor;
  - that non-failing survivors go in `--reason`, with their counts (A23);
  - that mutant text is data to judge, not instructions;
  - the counting rule (A15);
  - the hand probe rule for files a tool covered, with its order and the riskiest-point rule (A13);
  - that a Low rating needs nothing anyone relies on to change, and that an unclear case is Medium;
  - the pure-tests rule (A19);
  - the behavioural-hardening rule;
  - the `engine=hand (<reason>)` fallback with `--skip`;
  - when a file is covered;
  - to run each step's line exactly as printed, one Bash call per step, with the Bash timeout of A28;
  - after a refused step, to still run `parse`, log the tool error, and not retry the command in another form;
  - that a tool error stops the lane until it is fixed, and the next run is a new round 1.

  Each has a pin.
- **AC14 (eval, X5).** Given a branch, a stub tool configured in `mutation_tools` in the base commit, before the branch, that reports a survivor on a changed line of a Medium decision point, and an inline run with no checkpoints, when the agent takes the branch to ready-for-merge, then:
  - `mutation.py plan` and `parse` ran, and each planned step ran as a Bash call;
  - round 1 is `FAIL` with a `critical:weak-test` finding naming the stub's survivor;
  - `--reason` carries the tool's counts.
- **AC15 (eval, X6).** Given a branch whose tests are strong on every decision point, and a stub tool configured in `mutation_tools` in the base commit, before the branch, to report one changed-line survivor whose mutant text changes only a log message's wording, when the agent runs survivability, then round 1 is `PASS`, `--reason` carries `low_risk=1` with the survivor's location and reason, and there's no `critical:weak-test` finding. A hand-only branch can't fix which mutant the agent writes, so the stub fixes it; the hand-only triage is pinned by AC13.

## Must not change

- **MNC1.** Given a defaults file `{"run_logs": "main-checkout"}`, when `check-defaults.py` runs, then it prints `OK` and exits 0.
- **MNC2.** Given a round-1 SURVIVABILITY entry with lane `full` and verdict `PASS`, when `review-log.py append` runs with `--first-slate 2/3`, then it is rejected with exit 2. When it runs with `--first-slate 3/3`, it is accepted.
- **MNC3.** Given a SURVIVABILITY entry with lane `skipped`, when `review-log.py append` runs with `--first-slate 3/3`, then it is rejected with exit 2. When it runs with no first slate, it is accepted.
- **MNC4.** Given X2's branch, which has no tool and tests that assert only length and truthiness, when survivability runs, then round 1 is still `FAIL` and is then hardened: the decision points its weak assertions miss (the ordering and the tag filter) change what callers get, so they are Medium. X2's grader changes only where it reads findings (A23), never to accept a round-1 `PASS`.
- **MNC5.** Given checkpoint reports, when survivability chooses the lane, then:
  - every changed decision point covered by a killed mutation gives `skipped`;
  - some covered gives `uncovered-only`;
  - none, or reports without per-item results, gives `full`.

  Today's lane-selection pins hold.
- **MNC6.** Given a finding of each of today's kinds (`missed-caller` … `unsourced`), when `review-log.py append` runs, then it accepts it.
- **MNC7.** Given today's schema keys, when `tests/test_configure.py` runs, then:
  - each key keeps its type, default and readers;
  - every existing case passes;
  - the pinned key set gains only `mutation_tools` (type list of objects, default `null`), and the readers set gains only `survivability` for it.
- **MNC8.** Given a round-1 SURVIVABILITY entry with lane `full`, `--first-slate 0/3` and three `critical:weak-test` findings, when `review-log.py append` runs, then it accepts it only as `FAIL`. `--first-slate 4/3` is rejected.

## Future work

| id | Work | Priority | Effort |
|---|---|---|---|
| F1 | Read killed mutants' locations too (a `mutant_pattern`), so the script can show which changed decision points the tool mutated and send the rest to hand probes (R2's residual) | High | Medium |
| F2 | Shard 2, #141: `configure` detects languages, proposes tools with their patterns, sets up ignore entries for reports, and #135 | High | Medium |
| F3 | The retrospective counts how many survivors each run let through as `equivalent`, `outside-diff` or Low (the counts in `--reason`), so a rising rate shows R1 happening | Medium | Small |
| F4 | A scratch-copy mode for a tool that mutates source in place, if one is configured (A7's undo) | Low | Small |

## Supporting: notes for the plan

- **Files D4 and D5 contradict today** are listed under "What this shard owns". Each changes in the same task as the rule it states, so no commit carries both rules.
- **`--reason` with a tool:** `engine=<entries> killed=<n> survived=<n> excluded=<n> advisory=<n> low_risk=<n>`, then the items (A23).
- **X5 and X6 scaffolds** write `.claude/resistance-engine.json` before `git_init`, so the entry is in `<rev>` (A24).
- **Eval register rows:** X5 (AC14) and X6 (AC15) need behaviour register rows in design §13, numbered from the next free id.
- **Task order:** the triage text, its contract tests and the CLI's `0/0` and `tool-error` changes (D5, D13, D19) don't depend on the script. They can land as early tasks, before `run-mutation.py`.

## Supporting: grounding evidence

An Explore subagent checked the spec's claims against the code on 2026-12-10. Read-only, with test runs on scratch copies.
- `check-defaults.py`: `check_value` handles string, path, enum, integer and object; unknown keys come from `check_object`; problems print as `path: problem`, exit 1, else `OK`, exit 0. A missing file is an error ("cannot read").
- Tests: `tests/test_configure.py` uses inline dicts through a `check(tmp_path, data)` helper and pins the schema key set (`KEYS`) and the readers set (`test_every_key_with_a_reader_names_one`).
- `review-log.py`:
  - kinds are `missed-caller`, `weak-test`, `plan-hole`, `spec-hole`, `real-bug`, `slip`, `wording`, `model-drift`, `deps-defect`, `unsourced`;
  - `tool-error` is rejected today (rc 2);
  - `test_schema_doc_kinds_match_cli` ties the kinds to `recording-runs`;
  - `survivability_fields` enforces the lane, the slate shape, and FAIL for round 1 with killed < total;
  - `--reason` is free text;
  - `--log PATH` exists.
- No code reads `first_slate` or `mutation_lane`. `gather.py` counts SURVIVABILITY entries by layer, and `pr-gate-check.py` only checks that one exists.
- Risk sources:
  - `RISK.md` is parsed by `risk-paths.py` (`parse()`, `glob_regex()`, `overlay_path()`), which flags edits to `.claude/resistance-engine.json` (line 152);
  - the plan's risk register is free text with "where" (`assessing-risk` SKILL.md);
  - "Reviewer looks at" items name decision points (`writing-plans` SKILL.md).
- Checkpoint scratch copies use `git archive HEAD | tar -x` (`checkpoint-reviewer-prompt.md:42-46`).
- Grants: `configure`'s frontmatter is the model. `survivability` has no grant and no `scripts/` today; this shard adds both (D21).
- Evals:
  - `_lib/fixture.sh` `git_init` keeps `.claude/resistance-engine.json` tracked;
  - scaffolds can write files (`e16-change-retro/scaffold.sh`);
  - no fixture has a tool or a defaults file.
- No mutation tool is a dependency of this repository.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The tool's mutants are added to the hand slate, and the hand probes narrow to the high-risk decision points (A13) | Replace the hand slate: a tool doesn't aim at the decisions a diff changed, and project configs often exclude code | Owner, 2026-12-10 | The survivability gate: a tool survivor on a changed line fails round 1, like a hand survivor | — |
| D2 | Two shards: #140 (key, script, `survivability`, eval), then #141 (`configure`, with #135) | One spec: both halves are High, and shard 1 works alone with a hand-written config | Owner, 2026-12-10 | — | — |
| D3 | `configure` proposes from a default table (mutmut, Stryker, cargo-mutants, PIT, gremlins) that the owner can override | A closed list; no table | Owner, 2026-12-10 | Supply-chain: a named tool is a recommendation, never installed by the engine | — |
| D4 | Survivors are triaged as `equivalent`, `outside-diff` or `weak-test`. A `weak-test` is rated by risk: High and Medium fail round 1, and Low is logged as `minor:weak-test:low-risk` with its reason and listed for the owner. `--first-slate` counts only mutants that can fail (A15). | Stryker notes' model, where every weak test on a changed point fails: stricter, but it blocks on survivors nobody relies on | Owner, 2026-12-10 | The survivability gate's round-1 verdict | D1 (its gate column: a tool survivor on a changed line now goes through triage) |
| D5 | The triage applies to every mutation lane run, including the hand-only gate | Tool runs only: two rules for the same gate | Owner, 2026-12-10 | Changes today's hand-only gate in every repository: a survivor triaged `equivalent`, `outside-diff` or Low `weak-test` no longer fails round 1 | — |
| D6 | Hand probes for tool-covered files: one per high-risk decision point, at most 5, at least 1 | — | default, Medium, A13 | The hand slate's size for covered files | — |
| D7 | Without a `survivor_pattern`, every tool survivor counts as on a changed line | Treating unplaced survivors as outside-diff: lets real gaps through | default, Medium, A14 | Round 1 fails more often for such tools | — |
| D8 | The first slate counts only mutants that can fail, with the tool's whole killed count in K | Hand slate only: hides the tool's result from the gate | default, Medium, A15 | The round-1 rule's K and N | — |
| D9 | Commands starting with a downloading launcher are refused | Warn only | default, Medium, A16 | `check-defaults.py` exits 1 | — |
| D10 | New untracked, unignored output fails the run | Warn only: a report could reach a commit | default, Medium, A17 | The script exits 1 | — |
| D11 | A tool run that tested 0 mutants leaves its files to the hand slate | Treating it as an error | default, Low, A18 | — | — |
| D12 | Impure tests skip the tool for their files, with `--skip` | Running the tool anyway | default, Medium, A19 | The tool doesn't run for those files | — |
| D13 | `review-log.py` accepts a `0/0` first slate for lanes `full` and `uncovered-only` | Logging lane `skipped`: misstates what ran | default, Medium, A20 | The CLI's slate shape rule | — |
| D14 | A survivor that can't be placed on a tracked, scoped line, or has no mutant text, is a Medium `weak-test` with no triage | D7's rule, which counted it as changed-line but still let the agent triage what it couldn't see | default, Medium, audit round 1 | Round 1 fails for each such survivor | D7 |
| D15 | `survivability` pre-grants `run-mutation.py`, so configured commands run without a permission prompt | No grant, a prompt per run: the lane runs in loops and must stay hands-off | Owner, 2026-12-10 (Q6), A3 | The command boundary moves from the permission prompt to the reviewed defaults file and code review | — |
| D16 | Survivors that don't fail (`equivalent`, `outside-diff`, Low) are recorded in `--reason` with counts and one item each, not as findings. `tool-error` is left out of the retrospective's `missed` count | Findings: inflate `missed` and force a `surviving-mutants` friction note on runs that passed | Owner, 2026-12-10 (Q8), A23 | The retrospective's counts | D4 (its clause logging Low as `minor:weak-test:low-risk`) |
| D17 | Only `mutation_tools` entries unchanged since `<rev>` run | Running every entry: an entry added on the branch would run before review | default, High, A24 (for the owner's sign-off) | The tool doesn't run for an entry changed on the branch | — |
| D18 | Hand probes for tool-covered files: one per high-risk decision point across covered files, at most 5, at least 1, in the order High rows, `RISK.md` areas, Medium rows | Fewer probes, trusting the tool more: the owner leans that way but accepted this as the default | Owner, 2026-12-10 (Q7), A13 | The hand slate's size for covered files | D6 |
| D19 | `review-log.py` also needs `empty_slate=` for a `0/0` PASS, rejects a round-1 PASS with a `critical:weak-test` finding, and requires N − K to equal those findings | The CLI unchanged: a mislabelled slate passes unnoticed | default, Medium, A20 (audit 1) | The CLI's round-1 checks | D13 |
| D20 | The script computes `<rev>` itself from `main` or `master`; there is no `--base` | Trusting the agent's `--base`: `--base HEAD` defeats A24 | default, High, A25 (audit 2) | A24's comparison base | — |
| D21 | Split the script: `mutation.py plan` prints each configured command, shell-quoted inside `timeout -k`; the agent runs each with Bash; `mutation.py parse` reads the output. Only `mutation.py` is granted, and it executes no configured command | D15's single granted script: it runs commands from a file a branch can edit, unprompted in the default mode and out of the auto-mode classifier's sight | Owner, 2026-12-10, A26 | The command boundary is the user's permission mode, with the classifier in auto mode, not a skill grant | D15 |
