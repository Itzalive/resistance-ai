# Mutation tools in the survivability lane (#140, shard 1 of #27; #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity, supply-chain, agent-actions. Starts at: specifying-work-items.
Status: draft. The owner answered Q1–Q3 on 2026-12-10 (D1–D3). Main body revised for survivor triage (D4, pending Q4–Q5).

## 1. Main body

**What wakes it up.** `survivability`'s mutation lane runs (lane `full` or `uncovered-only`) in a repository whose `.claude/resistance-engine.json` has a `mutation_tools` key. Without that key, the lane is exactly as it is today.

**What this shard owns.** The `mutation_tools` key (its schema and its check), the script that runs a configured tool, the change to `survivability`'s mutation lane and log entry, a new finding kind, and an eval case. `configure` proposing entries is shard 2 (#141). Installing a tool is nobody's job in the engine (D3, A2).

**The key.** `mutation_tools` is a list. Each entry names one tool for one set of files:

```json
{"mutation_tools": [{
  "name": "mutmut",
  "paths": ["src/**/*.py"],
  "command": ["mutmut", "run", "{files}"],
  "results_command": ["mutmut", "results"],
  "killed_pattern": "killed: (\\d+)",
  "survived_pattern": "survived: (\\d+)",
  "survivor_pattern": "(?P<file>[\\w/.-]+\\.py):(?P<line>\\d+)",
  "timeout_seconds": 600
}]}
```

- `name`, `paths` (globs, relative to the repository root) and `command` are required.
- `command` is an argv list with at least one placeholder:
  - `{files}`, at most once, becomes the matched changed files, one argv entry each (A6);
  - `{base}` becomes the base commit, for tools that scope themselves to a diff (`--since:{base}`).
- `results_command` is optional. If it's given, the patterns read its output; otherwise they read the output of `command`.
- `killed_pattern` and `survived_pattern` are required. Each is a regular expression whose capture groups are summed. So `Killed: (\d+).*Timeout: (\d+)` counts timed-out mutants as killed, and a survived pattern can add no-coverage mutants.
- `survivor_pattern` is optional, with named groups `file` and `line`.
- `timeout_seconds` defaults to 600. It is the run's hard bound, and the tool's own flags in `command` set any mutant cap.
- `check-defaults.py` gains a list-of-objects type and checks every entry (A4, A8):
  - unknown and missing fields, and types;
  - the placeholders, and relative glob paths;
  - that each pattern compiles with the groups it needs;
  - that `timeout_seconds` is at least 1;
  - that `command` and `results_command` don't start with a launcher that downloads what it runs: `npx` without `--no-install`, `uvx`, `pipx run`, `pnpm dlx`, `yarn dlx`, `bunx`, `dotnet tool restore` (A16).

**The run.** `survivability/scripts/run-mutation.py --base <sha>` does all of this, so none of it is left to judgment (A5):
1. It refuses to start if a tracked file has uncommitted changes.
2. It lists the files changed between `<base>` and HEAD that still exist.
3. For each entry whose `paths` match some of those files, it runs `command` from the repository root, with no shell and under `timeout_seconds`, then `results_command` if there is one.
4. It reads the counts with the patterns. A tool's exit status is not an error by itself, because several tools exit non-zero when mutants survive.
5. With `survivor_pattern`, it keeps the survivors whose file and line fall in a changed hunk.
6. After each entry, it checks that no tracked file changed, and that the tool left no untracked file git doesn't ignore. Reports expose the code's structure and stay out of commits, so an entry's output goes to an ignored folder or outside the repository (A7, A17).
7. An entry whose run tested 0 mutants leaves its files to today's hand slate. That is normal when the diff changes no mutable code, so it isn't an error (A18).

It prints one JSON summary on stdout: per entry, its name, files, killed, survived, survivors on changed lines, and a status. It also lists the changed files that no entry covered.

Exit codes:
- 0 when every matched entry ran and parsed.
- 1 when one didn't: the binary is missing, the run timed out, a pattern didn't match, or a tracked file changed or an unignored file appeared. The summary names which (A9).
- 2 for a bad config or bad arguments.

**The lane, with a tool (D1).**
- **The tool's mutants are added to the hand probes; they don't replace them.**
- **The tool runs only when the focused tests are pure:** no network, database, queue, mail or other external I/O. A tool reruns the tests once per mutant, so side effects multiply. Otherwise, and when the focused tests fail, those files keep today's hand slate, with `engine=hand (<reason>)` in `--reason` (A19).
- **Files no entry covers** keep today's slate: 3 probes, plus 1 per further decision point, up to 5.
- **Files a tool covered** get hand probes only at their high-risk decision points: one probe for each changed decision point that is any of these:
  - inside a `RISK.md` area;
  - named in a Medium or High row of the plan's `## Risk register` or trust-boundary table;
  - named in the spec's `## Risk`.

  There is at least 1 probe, at the riskiest point, and at most 5 (A13).
- **The mutation score is reported, never a threshold.** The gate is the survivor triage below.

**Survivor triage (D4, pending).** Every survivor, from the tool or a hand probe, gets one of these:
- **`equivalent`:** no test could tell the mutant from the original, because observable behaviour is the same (`i >= 1` against `i > 0` on integers). This also covers code in a scope the tool's own config excludes, such as generated code, migrations or DI wiring; record that exclusion in the tool's config where it supports one. It is logged as `minor:weak-test:equivalent <location>: <why no test can tell them apart>`, it leaves the slate's total, and it never fails the gate. The reason is required, so the log shows why a survivor was waved through.
- **`outside-diff`:** the tool placed it outside the changed lines, so it is pre-existing. It is logged as `minor:weak-test:outside-diff <location>` for the owner and doesn't fail the gate.
- **`weak-test`:** a real gap, rated by the risk of the behaviour the mutant changed (`resistance-engine:assessing-risk`).
  - High or Medium: `critical:weak-test:<location>`, and round 1 is `FAIL`. High means the decision point is high-risk by A13's definition.
  - Low: the mutant changes only something nobody relies on, such as log or message wording, or a debug-only path. It is logged as `minor:weak-test:low-risk <location>: <why>`, listed for the owner, and doesn't fail the gate.

  Without a `survivor_pattern`, every tool survivor in a changed file is `weak-test`, rated as above (A14).

**The first slate counts only mutants that can fail the gate (A15).** `--first-slate K/N` covers the hand probes and the tool's mutants on changed lines, minus the `equivalent`, `outside-diff` and `low-risk` ones. K counts killed and timed-out mutants. N is K plus the High and Medium `weak-test` survivors. The others go in `--reason` as `excluded=<equivalent> advisory=<outside-diff> low_risk=<n>`, each with its finding. `review-log.py` keeps today's rule unchanged: a round 1 with K below N must be `FAIL`. A first slate with N of 0 (triage left nothing) is logged as lane `full`, with `--reason` saying so.

**When round 1 fails.** It is `FAIL` when any survivor is a High or Medium `weak-test`. It is also `FAIL` when the script exits 1, with a `tool-error` finding, which is a new finding kind added to `review-log.py` and `recording-runs`; a misconfigured tool doesn't fall back to hand probes silently.

**Hardening.** Harden with behavioural assertions tied to the rule the code implements, not an assertion whose only job is to kill one mutant. Round 2 works as it does today.

**Trust.** Every input from outside the agent and where it goes:

| Input | Source | Where it goes | How it's handled |
|---|---|---|---|
| The `command` and `results_command` strings | the repository's defaults file | executed | The defaults file is reviewed like `test_command`, which the engine already runs (A3). Run as argv, never through a shell. |
| Changed file names | `git diff` | argv | One argv entry each (A6). |
| The tool's output | the tool | the patterns | Parsed only by the patterns. Only the parsed counts, files and lines reach the summary and the log, never raw output. |

**Primary risks.** The gate measures less than it says (test-integrity): the narrowed hand slate (A13), survivors waved through as `equivalent` or `low-risk` (D4; each needs its written reason, and code review sees the log). A tool whose tests have side effects (agent-actions): A19. A tool that downloads code (supply-chain): A16., and the file-level fallback (A14). A tool run with side effects (agent-actions): A7's tracked-file check. Recommending a tool (supply-chain): S2's job, and the engine only names one.

## 2. Assumptions surface

### Owner decisions (2026-12-10)

- **D1:** the tool's mutants are added to the hand slate, and the hand probes become far more targeted at the high-risk decision points.
- **D2:** two shards: this spec (#140), then `configure` with #135 folded in (#141).
- **D3:** `configure` proposes from a default table the owner can override (shard 2).

### Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | `configure` already detects languages; shard 2 extends its step 2 | Low | VERIFIED: `skills/configure/SKILL.md` step 2 | revert |
| A2 | The engine never installs a tool; a missing one fails loudly, and shard 2's `configure` prints the install command | Medium | VERIFIED: `configure` SKILL.md ("nothing is written outside the repository"); #27 | revert |
| A3 | Running a command named in the defaults file is the same trust level as `test_command` | Medium | VERIFIED: `schema.json` `test_command`; `executing-plans` plan end | revert |
| A4 | `check-defaults.py` needs a new list-of-objects type; `tests/test_configure.py` pins the schema's key set and must change with it | Medium | VERIFIED: `check_value` handles string, path, enum, integer and object only; `test_configure.py` `KEYS` | revert |
| A5 | A script runs the tool, not the agent: scoping, the timeout, the parsing and the tracked-file check need no judgment | Medium | none (new); `writing-skills` "Text asks; a script or hook enforces" | revert; text-only fallback |
| A6 | Changed file names go into argv one per entry, never through a shell | Medium | none (new) | revert |
| A7 | **Revised.** The tool runs in the working tree, not a scratch copy. A fresh copy has no installed dependencies (`.venv`, `node_modules`), and mutmut 3, Stryker, cargo-mutants and gremlins mutate in their own sandbox, while PIT mutates bytecode. The script refuses a dirty tree and fails if a tracked file changed. | Medium | checkpoints copy with `git archive HEAD` (`checkpoint-reviewer-prompt.md:42-46`), which carries no installed dependencies | revert; a copy option later |
| A8 | **Revised.** An entry matches files by `paths` globs only. Language detection belongs to shard 2, which writes globs. There is no `max_mutants`: the script can't cap a tool's mutants generically, so the tool's own flags in `command` do, and `timeout_seconds` is the hard bound. | Medium | none (new) | revert |
| A9 | **Revised.** A tool that is missing, times out, prints output the patterns can't read, or changes a tracked file fails round 1 with a new `tool-error` finding kind | Medium | VERIFIED: `review-log.py` has no such kind today; `test_review_log_cli.py::test_schema_doc_kinds_match_cli` keeps the kinds in step with `recording-runs` | revert |
| A10 | Files no entry matches keep today's hand slate unchanged | Low | #27 | revert |
| A11 | The eval case uses a stub tool written by its scaffold, not a real one | Medium | VERIFIED: scaffolds can write files (`e16-change-retro/scaffold.sh`); no fixture has a tool | revert |
| A12 | `mutation_tools` lives in the defaults file, not a new overlay file | Low | #27 comment item 3 | revert |
| A13 | **New, applying D1.** A file a tool covered gets one hand probe per changed decision point that a `RISK.md` area, a Medium or High row of the plan's risk register or trust-boundary table, or the spec's `## Risk` names. There is at least 1 probe (the riskiest point) and at most 5. | Medium | VERIFIED: `RISK.md` globs are machine-readable (`risk-paths.py` `parse()`); register rows carry "where" in free text (`assessing-risk` SKILL.md) | change the rule in `survivability` |
| A14 | **New.** Without a `survivor_pattern`, any tool survivor in a changed file fails round 1, since the run can't tell which lines it is on | Medium | none (new): mutmut names functions, not lines; Stryker, cargo-mutants and gremlins print file:line | add `survivor_pattern` to the entry |
| A15 | **Revised, applying D4.** `--first-slate` counts only mutants that can fail the gate: hand probes and tool mutants on changed lines, minus `equivalent`, `outside-diff` and `low-risk`. `review-log.py`'s round-1 rule stays as it is. | Medium | VERIFIED: `survivability_fields` (round 1 with killed < total must be FAIL); the CLI accepts PASS with minor findings (checked). The owner's second upload counts the slate this way. | revert |
| A16 | `check-defaults.py` refuses a command that starts with a launcher that downloads (`npx` without `--no-install`, `uvx`, `pipx run`, `pnpm dlx`, `yarn dlx`, `bunx`, `dotnet tool restore`), so a mutation run never fetches code | Medium | none (new); the owner's second upload | revert |
| A17 | A tool's untracked, unignored output fails the run, so reports never reach a commit | Medium | none (new); the owner's second upload ("Never commit reports") | revert |
| A18 | An entry that tested 0 mutants leaves its files to today's hand slate; that isn't an error | Low | the owner's second upload | revert |
| A19 | The tool runs only on pure focused tests; impure or failing tests send those files to the hand slate, with `engine=hand (<reason>)` | Medium | none (new); the owner's second upload | revert |

#### Applied unless you object
A2, A3, A4, A5, A6, A7 (revised), A8 (revised), A9 (revised), A11, A13, A14, A15, A16, A17 and A19. A13 and A14 set how much the gate measures, so they're the two to read first.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The tool's mutants are added to the hand slate, and the hand probes narrow to the high-risk decision points (A13) | Replace the hand slate: a tool doesn't aim at the decisions a diff changed, and project configs often exclude code | Owner, 2026-12-10 | The survivability gate: a tool survivor on a changed line fails round 1, like a hand survivor | — |
| D2 | Two shards: #140 (key, script, `survivability`, eval), then #141 (`configure`, with #135) | One spec: both halves are High, and shard 1 works alone with a hand-written config | Owner, 2026-12-10 | — | — |
| D3 | `configure` proposes from a default table (mutmut, Stryker, cargo-mutants, PIT, gremlins) that the owner can override | A closed list; no table | Owner, 2026-12-10 | Supply-chain: a named tool is a recommendation, never installed by the engine | — |
