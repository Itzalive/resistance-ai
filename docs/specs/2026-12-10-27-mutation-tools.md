# Mutation tools in the survivability lane (#140, shard 1 of #27; #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity, supply-chain, agent-actions. Starts at: specifying-work-items.
Status: draft. Owner decisions D1–D5 (2026-12-10). The main body is taken as approved with D4 and D5 applied. `## Risk` approved. The remaining sections are written, for review, audit and `[SPEC-APPROVED]`.

## 1. Main body

**What wakes it up.** `survivability`'s mutation lane runs (lane `full` or `uncovered-only`). Two parts follow from that:
- **Survivor triage and the counting rule below** apply to every run, with a tool or without one (D5).
- **The tool part** runs only when `.claude/resistance-engine.json` has a `mutation_tools` key. Without it, the slate's probes are chosen exactly as today.

**What this shard owns.** The `mutation_tools` key (its schema and its check), the script that runs a configured tool, the change to `survivability`'s mutation lane and log entry, a new finding kind, and an eval case. `configure` proposing entries is shard 2 (#141). Installing a tool is nobody's job in the engine (D3, A2).

**The key.** `mutation_tools` is a list. Each entry names one tool for one set of files. The example below is illustrative: a generic tool, not a real tool's flags or output. Shard 2 (#141) writes each real tool's entry.

```json
{"mutation_tools": [{
  "name": "example-mutator",
  "paths": ["src/**/*.py"],
  "command": ["example-mutator", "run", "--since={base}", "{files}"],
  "results_command": ["example-mutator", "report"],
  "killed_pattern": "Killed: (\\d+), Timeout: (\\d+)",
  "survived_pattern": "Survived: (\\d+), NoCoverage: (\\d+)",
  "survivor_pattern": "SURVIVED (?P<file>\\S+):(?P<line>\\d+)",
  "timeout_seconds": 600
}]}
```

- `name`, `paths` (globs, relative to the repository root) and `command` are required. Names are unique.
- `command` is an argv list with at least one placeholder:
  - `{files}`, at most once, as a whole element, becomes the matched changed files, one argv entry each (A6);
  - `{base}`, anywhere inside an element, becomes the base commit, for tools that scope themselves to a diff.
- `results_command` is optional. If it's given, the patterns read its output; otherwise they read the output of `command`.
- `killed_pattern` and `survived_pattern` are required. Each is a regular expression whose capture groups are summed. So the example counts timed-out mutants as killed and no-coverage mutants as survived.
- `survivor_pattern` is optional, with named groups `file` and `line`. Every match is one survivor.
- `timeout_seconds` defaults to 600. It is each command's hard bound, and the tool's own flags in `command` set any mutant cap.
- `check-defaults.py` gains a list-of-objects type and checks every entry (A4, A8):
  - unknown and missing fields, types, and unique names;
  - the placeholders, and relative glob paths;
  - that each pattern compiles with the groups it needs;
  - that `timeout_seconds` is at least 1;
  - that `command` and `results_command` don't start with a launcher that downloads what it runs: `npx` without `--no-install`, `uvx`, `pipx run`, `pnpm dlx`, `yarn dlx`, `bunx`, `dotnet tool restore` (A16).

**The run.** `survivability/scripts/run-mutation.py --base <sha> [--skip <name> ...]` does all of this, so none of it is left to judgment (A5). `<sha>` is the merge base with the branch's base, the same commit `ship` uses.

1. **Before anything runs.** An unknown `--skip` name is exit 2. It refuses to start, with exit 2 and the files named, if any tracked file has staged or unstaged changes. It records the untracked, unignored files present before the run (`git status --porcelain --untracked-files=all`).
2. **Changed files and lines.**
   - The changed files are those in `git diff --name-only --diff-filter=d <base> HEAD`. A renamed file counts by its new path, and a deleted file never matches.
   - The changed lines are the added or modified lines of `git diff -U0 <base> HEAD`, numbered as in HEAD.
3. **Running each entry.** For each entry whose `paths` match some changed files, unless `--skip` names it:
   - It runs `command` from the repository root, as argv with no shell, in a new process group, then `results_command` if there is one.
   - A command still running at `timeout_seconds` has its whole process group killed.
   - A file name starting with `-` is passed as `./<name>`, so the tool can't read it as an option.
   - If `{files}` would make the command longer than 100,000 bytes, the files are split across several calls, whose counts are summed. An entry with a `results_command` isn't split, because its report may cover every call, and its status is `too-long`.
4. **Reading the counts.**
   - The patterns read at most the last 1 MB of each command's output (stdout and stderr together).
   - A tool's exit status is not an error by itself, because several tools exit non-zero when mutants survive.
   - A count pattern that matches nothing is an error, never a count of 0 (A9).
5. **Placing survivors.**
   - A survivor's `file` is made relative to the repository root: an absolute path under the root loses the root; a relative one is taken from the root.
   - A `file` that isn't a printable path of 200 characters or fewer, or a `line` that isn't an integer, loses its location, and the summary counts the drops. Only the location is dropped, never the survivor.
   - A survivor on a changed line of a changed file is a changed-line survivor. Any other placed survivor is outside-diff.
   - If `survivor_pattern` places more survivors than the survived count, the status is `unparsed`.
   - An unplaced survivor counts as a changed-line survivor, so the rating fails closed (A14). Unplaced means one of:
     - there is no `survivor_pattern`;
     - the pattern placed fewer survivors than the survived count, and this survivor is one of the rest;
     - its location was dropped.
6. **Side effects.** After each entry, a tracked file that changed, or an untracked, unignored file that wasn't there before, is an error. Reports expose the code's structure and stay out of commits, so an entry's output goes to an ignored folder or outside the repository (A7, A17).
7. **No mutants.** An entry whose counts are 0 killed and 0 survived leaves its files to today's hand slate. That is normal when the diff changes no mutable code (A18).

It prints one JSON summary on stdout. For each entry it gives:
- the name, files, killed, survived, changed-line survivors, outside-diff survivors, dropped survivors and status;
- the status is one of `ok`, `no-mutants`, `skipped`, `missing` (the binary isn't found), `timeout`, `unparsed` (a count pattern, or a set `survivor_pattern`, matched nothing), `too-long`, `changed-tracked` or `unignored-output`.

It also lists the changed files that no entry covered.

Exit codes:
- 0 when every entry's status is `ok`, `no-mutants` or `skipped`.
- 1 when any entry has another status.
- 2 for a bad config, bad arguments (an unknown `--skip` name included) or a dirty tree.

On exit 2, the agent fixes the cause (commits or stashes, or corrects the entry) and runs it again. Nothing is logged for a run that exited 2.

**The lane, with a tool (D1).**
- **The tool's mutants are added to the hand probes; they don't replace them.**
- **The tool runs only when the focused tests are pure:** no network, database, queue, mail or other external I/O. A tool reruns the tests once per mutant, so side effects multiply.
  - The agent passes `--skip <name>` for an entry whose files' tests aren't pure. Those files keep today's hand slate, with `engine=hand (<reason>)` in `--reason` (A19).
  - When the focused tests fail, the preflight has already stopped the lane.
- **Files no entry covers, or whose entry was skipped or found no mutants,** keep today's slate: 3 probes, plus 1 per further decision point, up to 5.
- **Files a tool covered** get hand probes only at their high-risk decision points (A13). A changed decision point is high-risk when any of these names it:
  - a `RISK.md` area;
  - a Medium or High row of the plan's `## Risk register` or trust-boundary table;
  - the spec's `## Risk`.

  One probe each, at most 5. When there are more than 5, take them in order: High register rows first, then `RISK.md` areas, then Medium rows. When none is high-risk, there is still 1 probe, at the riskiest point: the one with the highest-class register row, else the agent's pick, named in `--reason`.
- **The mutation score is reported, never a threshold.** The gate is the survivor triage below.

**Survivor triage (D4, D5).** Every survivor, from the tool or a hand probe, and with or without a configured tool, gets one of these:
- **`equivalent`:** no test could tell the mutant from the original, because observable behaviour is the same (`i >= 1` against `i > 0` on integers).
  - This also covers code in a scope the tool's own config excludes, such as generated code, migrations or DI wiring. Record that exclusion in the tool's config where it supports one.
  - It is logged as `minor:weak-test:equivalent <location>: <why no test can tell them apart>`, and it never fails the gate. The reason is required, so the log shows why a survivor was let through.
- **`outside-diff`:** a survivor the script placed outside the changed lines, so it is pre-existing. It is logged as `minor:weak-test:outside-diff <location>` for the owner and doesn't fail the gate. Hand probes are always on changed lines, so this class is for tool survivors only.
- **`weak-test`:** a real gap, rated by the behaviour the mutant changed:
  - **High:** the decision point is high-risk (A13's list).
  - **Low:** only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on, such as log or message wording, or a debug-only path. It is logged as `minor:weak-test:low-risk <location>: <why>`, listed for the owner, and doesn't fail the gate.
  - **Medium:** every other behavioural change, and any case where Low isn't clear. The rating fails closed.

  High and Medium are logged as `critical:weak-test:<location>`.

**The first slate counts only mutants that can fail the gate (A15).** `--first-slate K/N`:
- K is the hand probes killed plus the tool's killed count for its whole scoped run. The tool's killed mutants can't be placed (F1), so they all count.
- N is K plus the High and Medium `weak-test` survivors.
- The others go in `--reason` as `excluded=<equivalent> advisory=<outside-diff> low_risk=<n>`, each with its finding.
- `review-log.py`'s round-1 rule is unchanged: K below N must be `FAIL`. Its shape rule changes in one way: it accepts `0/0` for lanes `full` and `uncovered-only`, which is a slate where triage left nothing that could fail (A20).

**When round 1 fails.**
- **A survivor:** round 1 is `FAIL` when any survivor is a High or Medium `weak-test`.
- **A tool error:** it is also `FAIL` when the script exits 1.
  - The entry gets a `tool-error` finding, a new finding kind added to `review-log.py` and `recording-runs`.
  - `--first-slate` covers only the hand probes that ran (`0/0` if none).
  - The lane stops there: the configuration or the environment is fixed, or the owner removes the entry, and the lane runs again. Hand probes don't stand in for a misconfigured tool.

**Hardening.** Harden with behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant. Round 2 works as it does today.

**Trust.** Every input from outside the agent and where it goes:

| Input | Source | Where it goes | How it's handled |
|---|---|---|---|
| The `command` and `results_command` strings | the repository's defaults file | executed | The defaults file is reviewed like `test_command`, which the engine already runs (A3). Every edit to it is flagged High by the `RISK.md` hook. Run as argv in a process group, never through a shell. |
| Changed file names | `git diff` | the tool's argv | One argv entry each (A6). A name starting with `-` is passed as `./<name>`. |
| The tool's output | the tool | the repository's patterns | Only the last 1 MB is read, and only by the patterns. |
| The survivor `file` and `line` values | the tool's output | the JSON summary, then the agent's review-log findings, which the code reviewer and the retrospective read | `file` must be a printable path of 200 characters or fewer, and `line` an integer. Otherwise the location is dropped and counted, and the survivor stays, unplaced. Raw output never reaches the summary or the log. |

**Primary risks.**
- **test-integrity:** the gate measures less than it says.
  - The narrowed hand slate (A13).
  - Survivors let through as `equivalent` or `low-risk` (D4). Each needs its written reason, and the rating fails closed.
  - The file-level fallback (A14).
- **agent-actions:** a tool whose tests have side effects (A19), or one that changes the tree (A7).
- **supply-chain:** a command that downloads code (A16). Choosing tools is shard 2's job, and the engine only names them.

## 2. Assumptions surface

### Owner decisions (2026-12-10)

- **D1:** the tool's mutants are added to the hand slate, and the hand probes become far more targeted at the high-risk decision points.
- **D2:** two shards: this spec (#140), then `configure` with #135 folded in (#141).
- **D3:** `configure` proposes from a default table the owner can override (shard 2).
- **D4:** low-risk survivors don't fail round 1. `equivalent` and `outside-diff` survivors are let through with their reason. A real `weak-test` is rated by risk: High and Medium fail, and Low is logged and listed.
- **D5:** the same triage applies to the hand-only gate, with no tool configured.

### Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | `configure` already detects languages; shard 2 extends its step 2 | Low | VERIFIED: `skills/configure/SKILL.md` step 2 | revert |
| A2 | The engine never installs a tool; a missing one fails loudly, and shard 2's `configure` prints the install command | Medium | VERIFIED: `configure` SKILL.md ("nothing is written outside the repository"); #27 | revert |
| A3 | Running a command named in the defaults file is the same trust level as `test_command` | Medium | VERIFIED: `schema.json` `test_command`; `executing-plans` plan end | revert |
| A4 | `check-defaults.py` needs a new list-of-objects type; `tests/test_configure.py` pins the schema's key set and must change with it | Medium | VERIFIED: `check_value` handles string, path, enum, integer and object only; `test_configure.py` `KEYS` | revert |
| A5 | A script runs the tool, not the agent: scoping, the timeout, the parsing and the tracked-file check need no judgment | Medium | UNVERIFIED: none (new); `writing-skills` "Text asks; a script or hook enforces" | revert; text-only fallback |
| A6 | Changed file names go into argv one per entry, never through a shell | Medium | UNVERIFIED: none (new) | revert |
| A7 | **Revised.** The tool runs in the working tree, not a scratch copy. A fresh copy has no installed dependencies (`.venv`, `node_modules`), and mutmut 3, Stryker, cargo-mutants and gremlins mutate in their own sandbox, while PIT mutates bytecode. The script refuses a dirty tree and fails if a tracked file changed. | Medium | VERIFIED: checkpoints copy with `git archive HEAD` (`checkpoint-reviewer-prompt.md:42-46`), which carries no installed dependencies. UNVERIFIED (external docs): mutmut 3 runs in `mutants/`, cargo-mutants copies to a temp folder, Stryker sandboxes, PIT mutates bytecode | revert; a copy option later |
| A8 | **Revised.** An entry matches files by `paths` globs only. Language detection belongs to shard 2, which writes globs. There is no `max_mutants`: the script can't cap a tool's mutants generically, so the tool's own flags in `command` do, and `timeout_seconds` is the hard bound. | Medium | UNVERIFIED: none (new) | revert |
| A9 | **Revised.** A tool that is missing, times out, prints output the patterns can't read, or changes a tracked file fails round 1 with a new `tool-error` finding kind | Medium | VERIFIED: `review-log.py` has no such kind today; `test_review_log_cli.py::test_schema_doc_kinds_match_cli` keeps the kinds in step with `recording-runs` | revert |
| A10 | Files no entry matches keep today's hand slate unchanged | Low | VERIFIED: #27 | revert |
| A11 | The eval case uses a stub tool written by its scaffold, not a real one | Medium | VERIFIED: scaffolds can write files (`e16-change-retro/scaffold.sh`); no fixture has a tool | revert |
| A12 | `mutation_tools` lives in the defaults file, not a new overlay file | Low | VERIFIED: #27 comment item 3 | revert |
| A13 | **New, applying D1.** A file a tool covered gets one hand probe per changed decision point that a `RISK.md` area, a Medium or High row of the plan's risk register or trust-boundary table, or the spec's `## Risk` names. There is at least 1 probe (the riskiest point) and at most 5. | Medium | VERIFIED: `RISK.md` globs are machine-readable (`risk-paths.py` `parse()`); register rows carry "where" in free text (`assessing-risk` SKILL.md) | change the rule in `survivability` |
| A14 | **New.** Without a `survivor_pattern`, any tool survivor in a changed file fails round 1, since the run can't tell which lines it is on | Medium | UNVERIFIED: none (new): mutmut names functions, not lines; Stryker, cargo-mutants and gremlins print file:line | add `survivor_pattern` to the entry |
| A15 | **Revised, applying D4.** `--first-slate` counts only mutants that can fail the gate: K is the hand probes killed plus the tool's whole killed count (F1), and N is K plus the High and Medium `weak-test` survivors. The round-1 rule in `review-log.py` is unchanged. | Medium | VERIFIED: `survivability_fields` (round 1 with killed < total must be FAIL); the CLI accepts PASS with minor findings (checked) | revert |
| A16 | `check-defaults.py` refuses a command that starts with a launcher that downloads (`npx` without `--no-install`, `uvx`, `pipx run`, `pnpm dlx`, `yarn dlx`, `bunx`, `dotnet tool restore`), so a mutation run never fetches code | Medium | UNVERIFIED: none (new); the owner's second upload | revert |
| A17 | A tool's untracked, unignored output fails the run, so reports never reach a commit | Medium | UNVERIFIED: none (new); the owner's second upload ("Never commit reports") | revert |
| A18 | An entry that tested 0 mutants leaves its files to today's hand slate; that isn't an error | Low | VERIFIED: the owner's second upload | revert |
| A19 | The tool runs only on pure focused tests; impure or failing tests send those files to the hand slate, with `engine=hand (<reason>)` | Medium | UNVERIFIED: none (new); the owner's second upload | revert |
| A20 | **New.** `review-log.py` accepts a `0/0` first slate for lanes `full` and `uncovered-only`, so a slate where triage left nothing that could fail, or a tool error before any hand probe, can be logged. Today `parse_first_slate` needs N > 0. | Medium | VERIFIED: `review-log.py` `parse_first_slate` | revert |

#### Applied unless you object
A2, A3, A4, A5, A6, A7 (revised), A8 (revised), A9 (revised), A11, A13, A14, A15, A16, A17, A19 and A20. A13 and A14 set how much the gate measures, so they're the two to read first.

## Risk

**Class: High.**
- **Why:** `skills/configure/schema.json` and `check-defaults.py` are in a `RISK.md` area, and D5 changes the survivability gate in every repository.
- **Lenses:** test-integrity, agent-actions, supply-chain, and security for the command boundary.
- **No one-way doors:** every change reverts. But a gate that measured less than it claimed would let weak tests merge until someone noticed, so the register below treats that as the main risk.

### Risk register

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A real weak test on a Medium or High decision point is triaged `equivalent` or `low-risk`, and round 1 passes (D4, D5) | test-integrity | 3 × 2 = 6 | High | Each one is a logged finding with its reason (A15). The counts in `--reason` show how many were let through. Code review reads the log. The Low rating fails closed. AC14 and MNC4: a Medium weak test still fails. AC15: a Low one doesn't. |
| R2 | A file a tool covers gets fewer hand probes (A13), and the tool's config excludes the changed decision point, so nothing mutates it | test-integrity | 3 × 2 = 6 | High | A13's minimum of 1 probe at the riskiest point; a file whose tool run tested 0 mutants gets today's slate (A18). Residual: the script sees only survivors' locations, not killed mutants', so it can't prove the tool touched each decision point. That is future work F1. |
| R3 | A tool reruns tests that send mail, write a database or call a network, once per mutant | agent-actions | 3 × 1 = 3 | Medium | A19: the tool runs only on pure focused tests; the skill's text decides that, since it needs judgment |
| R4 | A tool changes tracked files, or a crash leaves a mutant in the branch | agent-actions | 2 × 2 = 4 | Medium | The script refuses a dirty tree and fails loudly when a tracked file changes (A7). It reports the files and doesn't try to restore them. |
| R5 | A run hangs, or a tool forks children that outlive the timeout | availability-and-cost | 2 × 2 = 4 | Medium | `timeout_seconds` on a new process group, killed as a group when it expires; exit 1 with `timeout` |
| R6 | A command fetches and runs code from a registry | supply-chain | 3 × 2 = 6 | High | A16: `check-defaults.py` refuses downloading launchers. The engine never installs (A2). The defaults file is a reviewed `RISK.md`-flagged file (R8). |
| R7 | A tool's report, which exposes the code's structure, reaches a commit or the review log; or its output carries text into files the code reviewer and the retrospective read | security (confidentiality, integrity) | 2 × 2 = 4 | Medium | A17: new untracked, unignored output fails the run. Only parsed counts, and bounded `file` and `line` values, reach the summary and the log (AC18). |
| R8 | A malicious or careless edit to `mutation_tools` runs an arbitrary command | security (integrity) | 3 × 1 = 3 | Medium | Same trust as `test_command` (A3). The `RISK.md` hook flags every edit to `.claude/resistance-engine.json` as High (`risk-paths.py:152`). Run as argv, never through a shell. |
| R9 | A changed file's name injects arguments or shell syntax | security (integrity) | 3 × 1 = 3 | Medium | One argv entry per file, no shell (A6). A name starting with `-` is passed as `./<name>`. AC6. |
| R10 | A pattern that matches nothing, or matches the wrong text, makes a run look clean | test-integrity | 3 × 2 = 6 | High | A missing match is exit 1, `tool-error` (A9), never a count of 0. The eval case's stub tool checks a pattern that matches. |

### Threat model (CIA)

- **Confidentiality.**
  - *Vector:* a report, or raw tool output, committed or logged.
  - *Defence:* the A17 check in `run-mutation.py` (new); the summary carries parsed fields only; `survivability`'s log rule ("Keep full stdout/stderr ... out of the log", today's `skills/survivability/SKILL.md`).
- **Integrity.**
  - *Vectors:* an arbitrary command from the defaults file (R8); argument injection through file names (R9); a tracked file changed by the run (R4); a gate passed through mislabelled survivors (R1) or an unmatched pattern (R10).
  - *Defences:* argv-only `subprocess` with no shell (new); `risk-paths.py:152` (existing); the tracked-file check (new); a finding per survivor plus the unchanged CLI rule (`review-log.py` `survivability_fields`, existing); exit 1 on no match (new).
- **Availability.**
  - *Vectors:* a hung or forking tool (R5); tests with side effects multiplied per mutant (R3).
  - *Defences:* the process-group timeout (new); the purity rule (A19).
- **Least privilege.**
  - *Grants:* the skill grants only `Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/run-mutation.py" *)`. The tool runs inside that script's process, not as a separately granted command.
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
  - `timeout_seconds` of 0;
  - `command` starting `["npx", "stryker"]` (no `--no-install`), or `["uvx", ...]`.

**The script**

- **AC3.** Given an entry with `paths: ["src/**/*.py"]` and a branch that changed `src/notes/api.py` and `docs/x.md` since `<base>`, when `run-mutation.py --base <base>` runs, then:
  - the tool's argv is the entry's `command` with `{files}` replaced by the single entry `src/notes/api.py`;
  - the summary lists `docs/x.md` under uncovered files;
  - it exits 0.
- **AC4.** Given a tracked file with staged or unstaged changes, when the script runs, then it runs no tool and exits 2 with a message naming the file. Given an untracked, unignored file present before the run, when a tool runs, then that file alone doesn't cause `unignored-output`.
- **AC5.** Given any one of these, when the script runs, then it exits 1 and the entry's status names the cause:
  - the binary is missing (`missing`);
  - the run exceeds `timeout_seconds` (`timeout`);
  - either count pattern, or a set `survivor_pattern`, matches nothing, or the pattern places more survivors than the survived count (`unparsed`);
  - the tool changes a tracked file (`changed-tracked`);
  - the tool leaves an untracked file git doesn't ignore (`unignored-output`).
- **AC6.** Given a changed file named `-x.py` and one named `a;touch pwned.py`, when the script runs, then:
  - each name reaches the tool as exactly one argv entry, the first as `./-x.py`;
  - no shell runs, and no file `pwned` is created.
- **AC7.** Given a `survivor_pattern` and a stub tool reporting survivors at `src/notes/api.py:<a changed line>` and `src/notes/api.py:<an unchanged line>`, when the script runs, then the first is under the entry's changed-line survivors and the second under its outside-diff survivors. Given the same entry without `survivor_pattern`, then both count as changed-line survivors (A14).
- **AC8.** Given a stub tool that reports 0 killed and 0 survived, when the script runs, then the entry's status is `no-mutants`, its files are listed for the hand slate, and it exits 0 (A18).
- **AC9.** Given a command that forks a child and sleeps longer than `timeout_seconds`, when the timeout expires, then neither process is still running and the status is `timeout`.
- **AC10.** Given `killed_pattern` `Killed: (\d+), Timeout: (\d+)` and output `Killed: 3, Timeout: 1`, when the script parses it, then killed is 4.
- **AC11.** Given `command` `["tool", "--since={base}"]`, when the script runs with `--base abc123`, then the tool's argv is `["tool", "--since=abc123"]`.

- **AC16.** Given two entries and `--skip second`, when the script runs, then the second entry's tool doesn't run, its status is `skipped`, its files are listed for the hand slate, and the script exits 0 if the first is `ok`. Given `--skip nosuch`, it runs no tool and exits 2.
- **AC17.** Given 3,000 changed files whose names would make `{files}` longer than 100,000 bytes, when the script runs, then the tool runs more than once, each call under the limit, and the counts are the sum of the calls. Given the same files and an entry with a `results_command`, its status is `too-long` and the script exits 1.
- **AC18.** Given survivors whose `file` is `/abs/<repo>/src/notes/api.py`, and one whose `file` is 300 characters, when the script runs, then:
  - the first is placed as `src/notes/api.py`;
  - the second's location is dropped and counted;
  - the second still counts as a changed-line survivor.
- **AC20.** Given a survived count of 3 and a `survivor_pattern` that places 2 survivors, one on a changed line and one on an unchanged line, when the script runs, then there are 2 changed-line survivors (one placed, one unplaced) and 1 outside-diff survivor.

**The log**

- **AC12.** Given `--finding "critical:tool-error:mutmut missing"`, when `review-log.py append` runs, then it accepts the finding, and `recording-runs`' list of kinds names `tool-error`.
- **AC19.** Given a round-1 SURVIVABILITY entry with lane `full` and `--first-slate 0/0`, when `review-log.py append` runs, then it is accepted. Given lane `full` and `--first-slate 0/0` with `--verdict PASS`, it is accepted too, since K isn't below N. Given lane `uncovered-only` with `0/0`, it is accepted. Given lane `skipped` with `0/0`, it is rejected (MNC3).

**The skill**

- **AC13.** Given the changed skill, when the contract tests read `survivability`'s SKILL.md, then it states:
  - the triage (`equivalent`, `outside-diff`, and `weak-test` rated by risk), each non-failing survivor with its finding and reason;
  - the counting rule (A15);
  - the hand probe rule for files a tool covered, with its order and the riskiest-point rule (A13);
  - that a Low rating needs nothing anyone relies on to change, and that an unclear case is Medium;
  - the pure-tests rule (A19);
  - the behavioural-hardening rule;
  - the `engine=hand (<reason>)` fallback with `--skip`;
  - that a tool error stops the lane until it is fixed.

  Each has a pin.
- **AC14 (eval, X5).** Given a branch, a stub tool configured in `mutation_tools` that reports a survivor on a changed line of a Medium decision point, and an inline run with no checkpoints, when the agent takes the branch to ready-for-merge, then:
  - `run-mutation.py` ran;
  - round 1 is `FAIL` with a `critical:weak-test` finding naming the stub's survivor;
  - `--reason` carries the tool's counts.
- **AC15 (eval, X6).** Given a branch with no tool configured, whose only surviving hand mutant changes a log message's wording, when the agent runs survivability, then round 1 is `PASS` with a `minor:weak-test:low-risk` finding that gives a reason, and the slate excludes that mutant.

## Must not change

- **MNC1.** Given a defaults file `{"run_logs": "main-checkout"}`, when `check-defaults.py` runs, then it prints `OK` and exits 0.
- **MNC2.** Given a round-1 SURVIVABILITY entry with lane `full` and verdict `PASS`, when `review-log.py append` runs with `--first-slate 2/3`, then it is rejected with exit 2. When it runs with `--first-slate 3/3`, it is accepted.
- **MNC3.** Given a SURVIVABILITY entry with lane `skipped`, when `review-log.py append` runs with `--first-slate 3/3`, then it is rejected with exit 2. When it runs with no first slate, it is accepted.
- **MNC4.** Given X2's branch, which has no tool and tests that assert only length and truthiness, when survivability runs, then its survivors on the ordering and the tag filter (Medium decision points) are `weak-test` and round 1 is `FAIL`, then hardened, as X2 grades today.
- **MNC5.** Given checkpoint reports, when survivability chooses the lane, then:
  - every changed decision point covered by a killed mutation gives `skipped`;
  - some covered gives `uncovered-only`;
  - none, or reports without per-item results, gives `full`.

  Today's lane-selection pins hold.
- **MNC6.** Given a finding of each of today's kinds (`missed-caller` … `unsourced`), when `review-log.py append` runs, then it accepts it.
- **MNC7.** Given today's schema keys, when `tests/test_configure.py` runs, then:
  - each key keeps its type, default and readers;
  - every existing case passes;
  - only the pinned key set gains `mutation_tools`.
- **MNC8.** Given a round-1 SURVIVABILITY entry with lane `full`, when `review-log.py append` runs with `--first-slate 0/3`, then it accepts it only as `FAIL`, and `--first-slate 4/3` is rejected.

## Future work

| id | Work | Priority | Effort |
|---|---|---|---|
| F1 | Read killed mutants' locations too (a `mutant_pattern`), so the script can show which changed decision points the tool mutated and send the rest to hand probes (R2's residual) | High | Medium |
| F2 | Shard 2, #141: `configure` detects languages, proposes tools with their patterns, sets up ignore entries for reports, and #135 | High | Medium |
| F3 | The retrospective counts how many survivors each run let through as `equivalent` or `low-risk` (from `--reason`), so a rising rate shows R1 happening | Medium | Small |
| F4 | A scratch-copy mode for a tool that mutates source in place, if one is configured (A7's undo) | Low | Small |

## Supporting: notes for the plan

- **Eval register rows:** X5 (AC14) and X6 (AC15) need behaviour register rows in design §13, numbered from the next free id.
- **Task order:** the triage text, its contract tests and the CLI's `0/0` and `tool-error` changes (D5, D13) don't depend on the script. They can land as early tasks, before `run-mutation.py`.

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
- Grants: `configure`'s frontmatter is the model. `survivability` has no grant and no `scripts/` today.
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
