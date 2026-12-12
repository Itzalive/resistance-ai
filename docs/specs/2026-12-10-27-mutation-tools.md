# Mutation tools in the survivability lane (#140, shard 1b of #27; #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity, supply-chain, agent-actions. Starts at: specifying-work-items.
Status: [SPEC-APPROVED] by the owner, 2026-12-12, after independent audit round 4 (D39). The hand-only triage is #159 (shard 1a, D22), which lands first. Owner decisions D1–D5, D16, D18, D21–D25, D39, D40–D42 (amendments, 2026-12-12).

## 1. Main body

**What wakes it up.** `survivability`'s mutation lane runs (lane `full` or `uncovered-only`) in a repository whose `.claude/resistance-engine.json` has a `mutation_tools` key. Without the key, the lane runs as #159 leaves it. #159 (shard 1a) owns the survivor triage, its recording in `--reason` and the CLI's slate checks for hand probes; this spec adds tool survivors to them (D22).

**What this shard owns.**
- **New:**
  - the `mutation_tools` key (its schema and its check);
  - `survivability/scripts/mutation.py` (`plan` and `parse`);
  - the tool parts of `survivability`'s mutation lane and log entry;
  - in `review-log.py`: a `tool-error` finding kind and the `--mutation-run` cross-check (D24);
  - eval cases X5 and X6.
- **Existing text and code that change with it:**
  - `skills/recording-runs/SKILL.md` (the kinds list gains `tool-error`; `--mutation-run`);
  - `skills/running-retrospectives` (its `missed` count leaves out `tool-error`, D16);
  - the kinds copies in `skills/running-retrospectives/scripts/summary.py` and `agents/auditor.md`;
  - `review-log.py`'s `run-record` check, which requires a `surviving-mutants` friction note for any survivability finding: it counts every survivability finding except `tool-error`, so a chaos `real-bug` still needs one and a `tool-error` doesn't (D16).

`configure` proposing entries is shard 2 (#141). Installing a tool is nobody's job in the engine (D3, A2).

**The key.** `mutation_tools` is a list. Each entry names one tool for one set of files. The example below is illustrative: a generic tool, not a real tool's flags or output. Shard 2 (#141) writes each real tool's entry.

```json
{"mutation_tools": [{
  "name": "example-mutator",
  "paths": ["src/**/*.py"],
  "command": ["example-mutator", "run", "--since={base}", "{files}"],
  "ok_exit_codes": [0, 2],
  "results_command": ["example-mutator", "report"],
  "results_file": "reports/mutation.json",
  "killed_pattern": "Killed: (\\d+), Timeout: (\\d+)",
  "survived_pattern": "Survived: (\\d+), NoCoverage: (\\d+)",
  "survivor_pattern": "SURVIVED (?P<file>\\S+):(?P<line>\\d+) (?P<mutant>.*)"
}]}
```

**Fields.**
- **Required:** `name`, `paths` and `command`. A `name` matches `[A-Za-z0-9._-]{1,64}`, isn't `parse` (reserved for `parse`'s own tool error) and is unique, and `paths` is a non-empty list of globs relative to the repository root. The globs follow `risk-paths.py`'s `glob_regex()`: `**/` matches zero or more folders, and `*` and `?` don't cross `/`. The script carries its own copy of that function rather than importing it from a High path.
- **`command`** is an argv list with at least one placeholder:
  - neither placeholder may appear in the first element, so a changed file is never run as the program (D42);
  - `{files}`, at most once, as a whole element, becomes the matched changed files, one shell-quoted word each (A6);
  - `{base}`, anywhere inside an element, becomes the resolved base commit, for tools that scope themselves to a diff.
- **`ok_exit_codes`** is a list of integers, required when `results_command` is set, otherwise optional. Without it, any exit code from 0 to 123 is accepted, since several tools exit non-zero when mutants survive. It may not list 124–127 or any code of 128 or more: `parse` always reads those as `timeout`, `missing` or `failed` (D25). A code outside the list is `failed`.
- **`results_command`** is optional and takes no placeholder: `{files}` or `{base}` in it is a `check-defaults.py` error. If it's given, `plan` prints it as its own step after the command step, and `parse` reads its output only when the command step exited with an accepted code.
- **`results_file`** is required when `results_command` is set (D26): the path, relative to the repository root, of the report the tool writes and `results_command` reads. Nothing deletes it. `parse` counts the results step only when `results_file` exists, is a regular file inside the repository (not a symlink, and its real path stays in the repository), and either its content hash differs from the one `plan` recorded or its `mtime_ns` is greater than the state file's, so a deterministic tool that rewrites an identical report is fresh; otherwise the entry is `stale-results` (D35). Before hashing, `plan` applies the same `lstat` and real-path regular-file check as `parse` and reads at most 10 MB; a file that fails it is `stale-results`. It must also be ignored by git: `plan` runs `git check-ignore -q` on it and exits 2 naming the entry if it isn't. So a tool that exits with an accepted code without running can't have the previous run's report counted (D25, D26).
- **`killed_pattern` and `survived_pattern`** are required regular expressions. The last match in the output counts, and its capture groups are summed, so the example counts timed-out mutants as killed and no-coverage mutants as survived. A group that didn't take part in the match is a parse error.
- **`survivor_pattern`** is optional, with named groups `file` and `line`, and an optional `mutant` (what the mutant changed). Every match is one survivor.
- **`timeout_seconds`** defaults to 540 and may be at most 570, so a step, with its 10-second kill grace, fits the agent's 600-second limit on one Bash call (A28). It is each command's hard bound, and the tool's own flags in `command` set any mutant cap. A tool that needs longer is scoped down by its flags.

**A field set to its default** inside an entry (for example `timeout_seconds: 540`) is flagged "leave it out", as `check_value` already does for a top-level key.

**The schema.** `mutation_tools` is a new key, with type list of objects and default `null`. An empty list equals "no tools", so `check-defaults.py` treats `[]` as the default and asks for it to be left out. The schema's `about` lists the new type. The key's description names `survivability` as its reader.

**What `check-defaults.py` checks** for every entry (A4, A8):
- unknown and missing fields, types, unique names and a non-empty `paths`;
- the placeholders, and relative glob paths;
- that each pattern compiles with the groups it needs;
- that `timeout_seconds` is between 1 and 570, `ok_exit_codes` is present when `results_command` is and lists only integers from 0 to 123, a `name` matches its pattern, and `results_file` is present when `results_command` is and is a relative path with no `..`, not under `.git/` or `.claude/` (shape only: whether git ignores it is `plan`'s check);
- that `results_command` has no placeholder;
- **a guard against common downloading forms (A16).** It is a guard, not the boundary: the boundary is the reviewed defaults file (A3). It looks at the basename of argv[0] of `command` and `results_command` and refuses:
  - a shell or `env` wrapper (`sh`, `bash`, `zsh`, `dash` or `env`): the command is the tool's own argv, so the line the agent runs shows what the tool is;
  - `npx` unless `--no-install` or `--no` comes before the package name;
  - `pnpx`, `bunx` and `uvx`;
  - `npm exec` and `npm x`, `pnpm dlx`, `yarn dlx`, `bun x`, `pipx run`, `uv tool run`, `dotnet tool restore`;
  - `go run` with an `@version` argument;
  - an installer: `pip install`, `npm install` or `npm i`, `cargo install`, `go install`.

**The run: plan, run, parse (D21).** `survivability/scripts/mutation.py` has two subcommands, and neither one executes a configured command. The agent runs each configured command itself, with Bash, so the permission mode in force sees the real command: in auto mode, the classifier judges it next to the skill's stated purpose (A26). `mutation.py plan [--skip <name> ...]` works out what to run and prints it. The agent runs each printed command exactly as printed. `mutation.py parse` reads what the commands wrote and checks what they changed. Everything except running the commands is in the script, so none of it is left to judgment (A5).

`<rev>` is the merge base the script computes itself: with the remote-tracking `origin/main` (else `origin/master`) when it exists, otherwise with local `main` (else `master`), as `ship` does (D27). On `main` itself with unpushed commits, the remote-tracking ref keeps those commits counted as changed. The agent doesn't supply it, so it can't move the base that A24 compares against (A25).

**`plan`:**
1. **Before anything is planned.**
   - It runs `configure`'s `check-defaults.py` on the defaults file (the sibling skill's script, by its fixed path) and exits 2 naming the problems if that exits non-zero, saying that any problem in the file, even in another key, stops the lane until fixed. So the A16 guard, the 570-second cap and the placeholder rules hold even for an entry that merged without the check (D30).
   - If none of those refs exists, or no merge base is found, it exits 2 with a message naming the refs it tried, so the user can fetch or create one. The agent doesn't create or move a ref itself (A25). The full commit id is used from then on.
   - An unknown `--skip` name is exit 2.
   - If neither `timeout` nor `gtimeout` (GNU coreutils) is on the PATH, it exits 2: the printed commands need one. The agent stops and tells the owner; it never installs a tool (A2).
   - It refuses, with exit 2 and the files named, if any tracked file other than `.review_log.jsonl` and `.run_records.jsonl` has staged or unstaged changes. The two logs are appended between runs, so they're exempt (A22).
   - It records the untracked, unignored files present now.
   - If `<repo root>/.resistance-mutation` exists and is a symlink, or isn't a directory, it exits 2. If any path under `.resistance-mutation/` is tracked in git, it exits 2: a branch can't commit a forged summary (D29).
   - **The purge.** It deletes only direct children of `.resistance-mutation/` whose names match the run-id format, that are real directories (by `lstat`), and whose state file is older than 7 days by mtime. It deletes with a bottom-up walk that unlinks entries by `lstat` type and never follows a symlink, so a link inside an old folder is removed, not its target. Anything else under the folder is left alone (D26).
   - **An entry that isn't the same in `<rev>`'s defaults file isn't planned** (A24). An entry is the same when `<rev>`'s `mutation_tools` has an entry with its `name` and every field equal, compared as written after JSON parsing (a default made explicit counts as a change). If `<rev>` has no defaults file, or one that doesn't parse, every entry is `changed-on-branch`. A new or edited entry gets status `changed-on-branch`, and its files keep today's hand slate. A command added on the branch is run only after it has merged through review.
   - It reads git's file lists with `-z`, so no file name is quoted or split.
2. **Changed files and lines.**
   - The changed files are those in `git diff -z -M --name-only --diff-filter=d <rev> HEAD`. A renamed file counts by its new path, and a deleted file never matches.
   - **Only regular files reach `{files}` (D41).** A changed path whose HEAD mode isn't `100644` or `100755` (a symlink or a submodule), that isn't a regular file by `lstat` in the working tree, or whose name isn't printable UTF-8, never reaches a printed line: it is listed with the changed files no entry matches, so it gets hand probes.
   - The changed lines of each file are the added or modified lines of `git -c core.quotePath=false diff -M -U0 --no-color --no-ext-diff --no-textconv --no-relative --src-prefix=a/ --dst-prefix=b/ <rev> HEAD`, numbered as in HEAD, so user diff settings can't change the output. With rename detection on, a renamed file's lines count as changed only where its content changed.
   - A hunk that only deletes lines marks the HEAD lines just before and just after it as changed, so a removed guard clause still has a changed line.
3. **The commands.** An entry whose `paths` match no changed file gets status `no-files` and no steps. For each other entry, unless `--skip` names it, `plan` writes one or more steps:
   - **The run id** is the UTC time and 8 random hex digits, matching `^\d{8}T\d{6}Z-[0-9a-f]{8}$`. `plan`, `parse` and `review-log.py` exit 2 on any other value, so `--run ../x` can't reach outside the run folder (D29).
   - **The run folder** is `<checkout root>/.resistance-mutation/<run id>/`, where the checkout root is `git rev-parse --show-toplevel` of the current directory (the worktree, in a linked worktree). It is in the working tree and outside every protected directory (`.git`, `.claude`), so a step's redirects are ordinary file writes (D23). `plan` adds `/.resistance-mutation/` to the exclude file at `git rev-parse --git-path info/exclude` if it isn't there (a write by `plan` itself, never by a printed line), so nothing in the folder shows as untracked; this works in a linked worktree, where `.git` is a file. `plan` writes the run's state there (`<rev>`, HEAD's commit id, the changed lines, the untracked snapshot, each `results_file`'s hash, the entries and the steps with their argv).
   - **Each step** is one shell command line: `cd <repo root> && set -- <argv> && printf '%s\0' "$@" > <run folder>/<step>.argv && <timeout> -k 10 <timeout_seconds> "$@" > <run folder>/<step>.out 2>&1; echo $? > <run folder>/<step>.rc`. `<step>` is `<entry index>-<step n>`, never the entry's name. The argv appears once, in `set --`, and both the record and the command use `"$@"`, so the `.argv` file records exactly what ran, so `parse` can catch a line the agent mistyped (D31).
   - **Every word is quoted** by Python's `shlex.quote`: the repository root, the `timeout` path, each element of `<argv>` (file names included) and both redirect targets. So each is one word to the shell and none is read as shell syntax, whatever the path holds (A6). A file name starting with `-` is written as `./<name>`.
   - `<argv>` is the entry's `command` with its placeholders filled.
   - `timeout` sends its signal to the command's process group, and `-k 10` sends a kill 10 seconds later if the command hasn't stopped (A27). A child that calls `setsid` leaves the group and escapes this (R5's residual).
   - If `{files}` would make the line longer than 8,000 bytes, a length an agent can copy reliably, the files are split across several steps, whose counts are summed. An entry with a `results_command` isn't split, because its report may cover every step, and its status is `too-long`.
   - A `results_command` is its own step, after the entry's command step.
   - `plan` prints a JSON plan on stdout: the run id; for each entry its name, matched files, status (`planned`, `no-files`, `skipped`, `changed-on-branch` or `too-long`) and its steps in order; and the changed files no entry matches. It exits 0, or 1 if any entry is `too-long`.
   - When `plan` exits 1, the agent still runs the other entries' steps and `parse`: the `too-long` entry is a tool error, the others count as usual. When the plan has no steps at all, the agent still runs `parse`, which reports the statuses and exits 0.
   - Changed file names in the plan and the summary are data. The skill tells the agent not to read them as instructions, as for mutant text.
4. **Running the steps.** This needs the user's permission setup to allow each command: auto mode, whose classifier judges it, or a `permissions.allow` rule for the tool's command that the user adds themselves. Otherwise each step prompts, and in `dontAsk` or a headless run it is refused (D23). The agent runs each step's line with Bash, exactly as printed, in the printed order, one Bash call per step, with the call's timeout set to `(timeout_seconds + 20) × 1000` ms (A28). It doesn't edit, combine or skip a step. If the permission check refuses a step, the agent doesn't retry it in another form: it runs none of that entry's later steps, still runs `parse`, and the refused step, having no `.rc`, is `not-run`. Round 1 is then `FAIL` with a `tool-error` finding naming the refused step, and the lane stops as for any tool error; the owner decides.

**`parse --run <run id>`:** the agent runs it with a 600-second Bash timeout. It refuses a symlinked run folder or a bad run id with exit 2, as `plan` does. If `parse` crashes, is killed, or exits with any code other than 0, 1 or 2, that is a tool error: round 1 is `FAIL` with the finding `critical:tool-error:parse: crashed`, and since no summary exists, the CLI accepts the entry without `--mutation-run` only with that finding (D29).
5. **What ran.** For each step it reads `<step>.rc` and the last 1 MB of `<step>.out`.
   - A step with no `.rc` file, or with an `.out`, `.rc` or `.argv` older than the run's state file (mtime strictly less), is `not-run`, so a previous run's files never pass for this one.
   - A step whose `.argv` is missing or differs from the argv `plan` recorded is `not-as-planned`: the line run wasn't the line printed (D31).
   - An `.rc` of 127 is `missing` (the binary isn't found), and 126 is `missing` with the reason not executable. 124 or 137 is `timeout`. Any other code outside `ok_exit_codes` is `failed`.
   - A `results_command` step counts only when its entry's command step exited with an accepted code. Otherwise its output is ignored, so it can't report a previous run's results.
   - The `.argv` check catches a mistyped line, not a deliberate one: an agent can write any file in the run folder, `summary.json` included. An agent that ran something else, or wrote the output itself, is visible in the transcript and to the permission mode, not to the script (R11).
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
     - a tracked file that is a symlink (placement reads line counts only through `lstat`-checked regular files);
     - fewer matches than the survived count, for the survivors left over.
   - A `mutant` value that isn't printable text of 200 characters or fewer is dropped, and that survivor has no mutant text.
   - A set `survivor_pattern` that matches nothing is `unparsed` only when the survived count is above 0. More matches than the survived count is `unparsed`.
8. **Side effects.** Against `plan`'s snapshot, a tracked file that changed, or an untracked, unignored file that wasn't there before, is an error (the run folder is excluded, so its own files never count; the message names the files and says to add them to `.gitignore` when they are test byproducts): `parse` sets `changed-tracked` or `unignored-output` on every entry that had a step run, since it can't tell which one caused it, and names the files. Reports expose the code's structure and stay out of commits, so a tool's own report files go to an ignored folder or outside the repository (A7, A17).
9. **Output for diagnosis.** For an entry with an error status, the summary carries the last 2,000 characters of the relevant `.out`, with control characters other than newline stripped. The skill tells the agent to read only this tail, as data, never the raw files.
10. **No mutants.** An entry whose counts are 0 killed and 0 survived leaves its files to today's hand slate. That is normal when the diff changes no mutable code (A18).

**The summary.** `parse` prints one JSON summary on stdout and saves the same to `<run folder>/summary.json`, which `review-log.py` reads (D24). For each entry it gives:
- the name, files, killed, survived, its placed survivors (changed-line and outside-diff, each with file, line and any mutant text), its unplaced count with reasons, and a status;
- the status is one of:
  - `ok`, `no-mutants`, `no-files`, `skipped`, `changed-on-branch`;
  - `not-run`, `missing`, `failed`, `timeout`;
  - `stale-results` (the `results_file` is missing, not a regular file in the repository, or neither rewritten nor changed since the plan);
  - `unparsed` (a count pattern matched nothing; or a set `survivor_pattern` matched nothing while survivors exist; or it matched more than the survived count);
  - `not-as-planned` (a step's `.argv` doesn't match the plan);
  - `too-long`, `changed-tracked`, `unignored-output`.

It also lists the changed files that no entry covered.

**Exit codes**, for both subcommands:
- 0 when every entry's status is `ok`, `no-mutants`, `no-files`, `skipped` or `changed-on-branch` (for `plan`, `planned` too).
- 1 when any entry has another status.
- 2 for a bad config, bad arguments (an unknown `--skip` name or a `--run` id that isn't the format or has no folder), no merge base, no `timeout`, a symlinked or tracked run folder, an unignored `results_file`, or a dirty tree. On exit 2 the agent fixes only its own arguments, or a dirty tree it made: it commits the work's own changes, or restores only its own hand-probe mutations. It never discards, stashes or resets changes it didn't make; when unsure whose a change is, it stops and tells the owner. For any other cause it stops and tells the owner. Nothing is logged for a run that exited 2.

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

**Survivor triage (#159, D22).** Every survivor is triaged as #159 says: `equivalent`, or a `weak-test` rated High, Medium or Low, with only High and Medium failing round 1. A tool adds two cases the hand slate doesn't have:
- **Untriaged:** an unplaced tool survivor, or a changed-line survivor with no mutant text, is a Medium `weak-test` with no triage. A placed outside-diff survivor is never untriaged: the script decides its placement, which needs no judgment, so it is advisory with or without mutant text (D32, superseding D14's mutant-text clause for outside-diff survivors). Its finding is the summary's `finding` string for that survivor: `critical:weak-test:<entry> unplaced survivor <n>`, or `<entry> <file>:<line>`, with the mutant text after the location when there is one (D37, D38). The agent can't judge a mutant it can't see, so the rating fails closed.
- **`outside-diff`:** a tool survivor placed outside the changed lines, so it is pre-existing. It doesn't fail round 1 and goes in `--reason` as `advisory=<n>` with its location, after #159's `excluded=` and `low_risk=`.

To triage a tool survivor, the agent reads its mutant text from the summary and the source at its location. It doesn't read the tool's report files. A `tool-error` finding is a configuration fault, not a defect the review missed: `running-retrospectives` leaves it out of its `missed` count (D16).

**The first slate.** #159's rule, with the tool: K is the hand probes killed plus the tool's killed count for its whole scoped run (its killed mutants can't be placed, F1); N is K plus the `critical:weak-test` survivors, hand and tool. `--reason` carries `engine=<entries> killed=<n> survived=<n>` before #159's fields. #159's D7 holds with the tool: `mutation_killed=<a>/<b>` counts hand and tool mutants, a = K, and b = N + `excluded` + `low_risk` + `advisory` (D28, superseding #159 D7's sum for runs with a tool). `advisory=<n>` is then required too, under #159 D7's regex rules.

**What the CLI checks with a tool (D24, D29).** #159's round-1 checks hold. When any tool step ran, the round-1 SURVIVABILITY entry must name the run with `--mutation-run <run id>`, and `review-log.py` reads `<checkout root>/.resistance-mutation/<run id>/summary.json`, the checkout root being `git rev-parse --show-toplevel` of its own current directory, never the log folder (which may be the main checkout under `run_logs`). It rejects the entry when:
- the run id isn't the format, or any path under `.resistance-mutation/` is tracked;
- the run's state records a HEAD other than the current HEAD, unless every commit between them changes only `.review_log.jsonl` and `.run_records.jsonl`;
- a newer run with steps exists whose HEAD equals the current HEAD or differs from it only in the two logs (so an agent can't pick the best of several runs);
- it has fewer `critical:weak-test` findings than the summary's untriaged survivors (unplaced, or on a changed line with no mutant text);
- an entry with an error status has no `tool-error` finding naming it. The finding is `critical:tool-error:<entry name>: <status>`, matched on the exact text before the first `: ` (D33);
- no entry has an error status and K is below the summary's total tool killed count.

- the summary is missing or doesn't parse.

When any entry has an error status, the untriaged and K checks are skipped and only the `tool-error` check applies: the slate and #159's D7 fields cover only the hand probes that ran, and `advisory=` isn't required (D33). A round-1 `PASS` is rejected when the summary has any error status, when any `tool-error` finding is present, or on the no-summary path (D36).

An entry with `--mutation-run` is rejected outside SURVIVABILITY. A round-1 SURVIVABILITY entry with no `--mutation-run` is rejected when any run's state file records steps for the current HEAD, so leaving the flag out, or skipping `parse`, doesn't skip the check; if that run has no summary, the entry is accepted only with a `critical:tool-error:parse: …` finding. This ties the logged numbers to what the run folder holds. It doesn't prove the folder's contents are the tool's own (R11); the hand probes still rest on #159's checks.

**When round 1 fails.**
- **A survivor:** round 1 is `FAIL` when there is any `critical:weak-test` survivor.
- **A tool error:** it is also `FAIL` when `plan` or `parse` exits 1.
  - The entry gets a `tool-error` finding, a new finding kind.
  - `--first-slate` covers only the hand probes that ran (`0/0` if none).
  - The lane stops there: the configuration or the environment is fixed, or the owner removes the entry, and the lane runs again. Hand probes don't stand in for a misconfigured tool.
  - **The run after a fixed tool error is logged as a new round 1, with its own first slate.** Round 2 is only ever the hardened rerun.
  - **A second round 1 needs a tool error (D40).** The CLI rejects a round-1 SURVIVABILITY entry when the same run already holds a round 1 for the item without a `tool-error` finding, with a `round-order:` message saying to log the hardened rerun as round 2. "The same run" means logged after the item's last run record in the run-records log, so a later run on a reopened item starts again at round 1. This applies with or without a tool. When a run holds several round-1 entries, round 2 compares against the newest (D37).

**Hardening and round 2 (D34, D37).** As #159: behavioural assertions. The agent commits the hardening (`plan` refuses a dirty tree), reruns `plan`, the steps and `parse`, and logs round 2 naming its own `--mutation-run`. The log entry stores `mutation_run`. On round 2 the CLI requires a run newer than the one round 1 stored and applies the untriaged check. It reads round 1's tool findings, which are the summary's exact `finding` strings (below). On round 2 the CLI also applies D29's HEAD and newest-run binding and D36's error-status rejection. It rejects a `PASS` unless every entry named in round 1's tool findings has status `ok` in the new run (so `skipped`, `changed-on-branch`, `no-mutants` or an error status can't stand in for a rerun), and while the new summary has any unplaced survivor or any changed-line survivor whose entry and mutant text match a round-1 finding, whatever its line. Round-1 tool findings therefore record the mutant text: `critical:weak-test:<entry> <file>:<line> <mutant>`. The CLI never splits that text: the summary gives each survivor its exact `finding` string and a separate `match_key` (entry and mutant text), and the CLI compares those strings exactly (D38). A round-1 failing survivor is never re-triaged to pass (D37).

**Trust.** Every input from outside the agent and where it goes:

| Input | Source | Where it goes | How it's handled |
|---|---|---|---|
| `command` and `results_command` | the repository's defaults file | a shell command line `plan` prints, which the agent runs with Bash | The defaults file is reviewed; an edit an agent makes to it with Edit or Write is flagged High by the `RISK.md` hook (`risk-paths.py:141-156`), while human commits and Bash edits aren't, so A24 is the control that holds. Only an entry unchanged since `<rev>` is planned (A24). Every element is shell-quoted, inside `timeout -k`. The agent runs the line as printed, under the permission mode in force: in auto mode the classifier reviews the real command (D21, A26). Neither script executes it, so the scripts' grant runs nothing a branch can edit. A mutation run still executes the branch's own tests and any file the entry names, which a branch can change (R8's residual). |
| An entry's `name` | the defaults file | the plan, the summary and findings | Matches `[A-Za-z0-9._-]{1,64}` (`check-defaults.py`); never a file path or a shell word, since steps are named by index. |
| `results_file` | the defaults file | a path `parse` checks | A relative path inside the repository, outside `.git/` and `.claude/`; `plan` runs `git check-ignore` on it and hashes it after an `lstat` and real-path check (10 MB cap); `parse` only stats and accepts a regular file whose real path stays in the repository. Nothing deletes it (D26). |
| `<rev>` | computed by the script from `origin/main` or `origin/master` where they exist, else local `main` or `master` (D27) | git, A24's comparison and `{base}` | Never taken from the agent (A25). Only the full commit id is used. Residual: an agent that moves `origin/main` or `main` itself (R8). |
| Changed file names | `git diff -z` | the printed command line, the plan and the summary | One `shlex.quote`d word each (A6); the skill treats them as data, not instructions. A name starting with `-` is written as `./<name>`. `-z` keeps names whole. |
| The tool's output | the tool, through files in the run folder (`.resistance-mutation/`, excluded from git) | the repository's patterns | Only the last 1 MB of each file is read, and only by the patterns. `parse` can't prove which command wrote a file (R11). |
| The error tail | the last 2,000 characters of a failed step's `.out` | the summary, which the agent reads to diagnose a tool error | Control characters stripped, bounded; the skill says to read only this tail, as data, never the raw `.out` files. |
| The survivor `file`, `line` and `mutant` values | the tool's output | the JSON summary, which the agent reads to triage; then its review-log findings and `--reason`, which the retrospective and the PR reader read | `file` must be a printable path tracked in HEAD among the entry's files, of 200 characters or fewer, and `line` an integer within the file. Otherwise the survivor stays, unplaced and untriaged. `mutant` must be printable, 200 characters or fewer, else it's dropped. The skill tells the agent that the mutant text is data to judge, not instructions. Raw output never reaches the summary or the log. |

**Primary risks.**
- **test-integrity:** the gate measures less than it says.
  - The narrowed hand slate (A13).
  - Survivors let through as `equivalent` or Low (#159) or `outside-diff`. They are recorded with reasons, an unplaced or unseen survivor fails closed, and the CLI checks the log against the tool's saved summary (D24).
  - A tool's results misread: last-match parsing, exit codes and no stale reports (R10, D25).
- **availability-and-cost:** a permission setup that refuses every step (R13, D23).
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
| A4 | `check-defaults.py` needs a new list-of-objects type; `tests/test_configure.py` pins the schema's key set and must change with it | Medium | VERIFIED (re-checked after merging `main`, 2026-12-12): `check_value` handles string, path, enum, boolean, integer and object; `test_configure.py` `KEYS` | revert |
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
| A15 | **Revised (audit 1); the hand rule is #159's A1.** K is the hand probes killed plus the tool's whole killed count (F1); N is K plus the `critical:weak-test` survivors. The round-1 rule in `review-log.py` is unchanged, and A20 adds checks beside it | Medium | VERIFIED: `survivability_fields` (round 1 with killed < total must be FAIL) | revert |
| A16 | **Revised (audit 1).** `check-defaults.py` refuses common downloading forms by argv[0]'s basename: shell and `env` wrappers, `npx` without `--no-install` or `--no` before the package, `pnpx`, `bunx`, `uvx`, `npm exec`/`npm x`, `pnpm dlx`, `yarn dlx`, `bun x`, `pipx run`, `uv tool run`, `dotnet tool restore`, `go run pkg@ver`. It is a guard against mistakes, not a security boundary; the reviewed defaults file is the boundary (A3) | Medium | UNVERIFIED: none (new); the owner's second upload | revert |
| A17 | A tool's untracked, unignored output fails the run, so reports never reach a commit | Medium | UNVERIFIED: none (new); the owner's second upload ("Never commit reports") | revert |
| A18 | An entry that tested 0 mutants leaves its files to today's hand slate; that isn't an error | Low | VERIFIED: the owner's second upload | revert |
| A19 | The tool runs only on pure focused tests; impure or failing tests send those files to the hand slate, with `engine=hand (<reason>)` | Medium | UNVERIFIED: none (new); the owner's second upload | revert |
| A20 | **Moved to #159 (D22).** The `0/0` slate and the slate checks are #159's D4, D6 and D7 (cited as "#159 D7", not this spec's D7). This spec adds only D24's `--mutation-run` cross-check | Medium | VERIFIED: #159 spec | revert #159 |
| A21 | **New (audit 1).** A hunk that only deletes lines marks the HEAD lines just before and after it as changed, so a mutant next to a removed guard counts as on a changed line | Low | UNVERIFIED: none (new) | revert |
| A22 | **New (audit 1).** The dirty-tree check exempts `.review_log.jsonl` and `.run_records.jsonl`, which are appended between runs and committed with the work | Low | VERIFIED: `review-log.py` writes both; its `commit` subcommand commits them (#82) | revert |
| A23 | **Owner (D16).** Survivors that don't fail the gate (`equivalent`, `outside-diff`, Low) go in `--reason`, not as findings, so the retrospective's `missed` rows and the `surviving-mutants` friction note count only survivors that failed. A `tool-error` finding is a configuration fault, not a missed defect, and is left out of `missed` | High | VERIFIED: `running-retrospectives` SKILL.md (`missed` = one row per finding outside self-review); `summary.py` KINDS; `review-log.py` `run-record` friction check | revert; past entries stay as written |
| A24 | **New (self-review 4).** Only `mutation_tools` entries equal to their version in `<rev>`'s defaults file run; a new or edited entry gets `changed-on-branch` and its files the hand slate. `ship` can run survivability before any review, so a command added on the branch would otherwise run before anyone reviewed it, with only the permission mode between it and the machine (D21) | High | VERIFIED: survivability SKILL.md "When it runs" (`ship` runs it without going back for a review) | remove the check |
| A25 | **New (audit 2); base refs revised by D27.** The script computes `<rev>` itself (`origin/main` or `origin/master` first, then local `main` or `master`) and takes no `--base`, so the agent can't pick the base A24 compares against | High | VERIFIED: `ship` SKILL.md (merge base with `main` or `master`) | restore `--base` |
| A26 | **New (owner, D21).** The agent runs each configured command itself with Bash, so the permission mode sees the real command; in auto mode, the classifier judges it with the skill's purpose in the transcript. Running it inside a granted script would hide it from that review | High | VERIFIED: `writing-skills/why/grants.md` (what the classifier sees; the script-contents point is marked inferred) | revert to D15 |
| A27 | **New (D21).** GNU `timeout` (or `gtimeout`) signals the command's process group, and `-k` sends a kill after the grace period. `plan` exits 2 when neither is installed, so a Mac needs coreutils | Medium | UNVERIFIED: GNU coreutils manual (`timeout` runs the command in its own process group unless `--foreground`) | the script wraps the command in its own runner |
| A28 | **New (D21).** One Bash call in Claude Code runs at most 600 seconds (default 120), so `timeout_seconds` is capped at 570 and defaults to 540, and the agent sets each call's timeout from it | Medium | VERIFIED: the Bash tool's `timeout` parameter (max 600000 ms) | run steps in the background and wait |
| A29 | **New (audit 3, D23).** The run folder is `.resistance-mutation/` in the working tree, excluded through the exclude file `git rev-parse --git-path info/exclude` names, because a redirect into `.git` is a write to a protected path: it prompts in `default` and `acceptEdits`, is the classifier's call in auto mode and is refused in `dontAsk` | Medium | VERIFIED: `writing-skills/why/grants.md` sources (permission modes: protected paths include `.git`; permissions: output redirects are checked as edits) | move the folder outside the repository |
| A30 | **New (owner, D23).** A hands-off lane needs auto mode or a `permissions.allow` rule for each tool command that the user adds; the plugin never grants one. In `dontAsk` or headless runs without such a rule, every step is refused and the lane stops with a tool error. Shard 2's `configure` may propose the rule for the owner to add | High | VERIFIED: `writing-skills/why/grants.md` (allow rules skip the prompt and the classifier; a skill grant doesn't) | grant the commands (D15) |
| A31 | **New (audit 3).** `parse` runs repository regexes over at most 1 MB per file with Python's `re`, which has no timeout; a pattern with catastrophic backtracking could hang it until the Bash timeout ends it, which is a tool error | Low | VERIFIED: Python `re` has no timeout parameter | add a pattern-complexity check to `check-defaults.py` |
#### Applied unless you object
A2, A4, A5, A6, A7 (revised), A8 (revised), A9 (revised), A11, A15, A16, A17, A19, A21, A22, A27, A28, A29 and A31.

A24 and A25 are High and back D21: they are in front of you with the spec's sign-off, with A3's residual.

#### Owner decisions after audit round 1
D18 (Q7) and D16 (Q8), then D21, which supersedes D15 (Q6), 2026-12-10. After audit round 3, 2026-12-12: D22 (the split into #159), D23 (Q9: the permission setup and the run folder), D24 (Q10: the `--mutation-run` cross-check) and D25 (Q11: required `ok_exit_codes` and `results_file`).

## Risk

**Class: High.**
- **Why:** `skills/configure/schema.json` and `check-defaults.py` are in a `RISK.md` area, and the tool lane runs configured commands and changes the survivability gate's inputs in every repository that configures one.
- **Lenses:** test-integrity, agent-actions, supply-chain, and security for the command boundary.
- **No one-way doors:** every change reverts. But a gate that measured less than it claimed would let weak tests merge until someone noticed, so the register below treats that as the main risk.

### Risk register

Revised with the spec-time `risk-assessor` (Opus, 2026-12-12): R14–R19 are its new rows, R3, R8, R9 and R11 rise to High under the impact-3 rule, and its Medium mitigations are applied.

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A real weak test on a Medium or High decision point is triaged `equivalent`, `outside-diff` or Low, and round 1 passes (#159; this spec adds `outside-diff`) | test-integrity | 3 × 2 = 6 | High | The counts of non-failing survivors are always recorded, and each one's location and reason up to the 2,000-character cap (A23, D16). The Low rating fails closed, and a survivor the agent can't see is untriaged and fails. `outside-diff` is decided by the script, not the agent. The CLI checks that the findings match the slate and the counts add up (#159 D4, D6, D7; D28). Residual: no script can check that an `equivalent` or Low label is true, and no reviewer reads the reasons (code review runs before survivability); F3 tracks the rate. AC14 and MNC4: a Medium weak test still fails. AC15: a Low one doesn't. |
| R2 | A file a tool covers gets fewer hand probes (A13), and the tool's config excludes the changed decision point, so nothing mutates it | test-integrity | 3 × 2 = 6 | High | A13's minimum of 1 probe at the riskiest point. An entry that tested 0 mutants, or was skipped, leaves its files uncovered, with today's slate (A18). Residual: the script sees only survivors' locations, not killed mutants', so it can't prove the tool touched each decision point. That is future work F1. |
| R3 | A tool reruns tests that send mail, write a database or call a network, once per mutant | agent-actions | 3 × 1 = 3 | High (impact-3 rule) | A19: the tool runs only on pure focused tests; the skill's text decides that, since it needs judgment |
| R4 | A tool changes tracked files, or a crash leaves a mutant in the branch | agent-actions | 2 × 2 = 4 | Medium | `plan` refuses a dirty tree, and `parse` fails loudly when a tracked file changed (A7). It reports the files and doesn't try to restore them. |
| R5 | A run hangs, or a tool forks children that outlive the timeout | availability-and-cost | 2 × 2 = 4 | Medium | Each printed line runs inside `timeout -k`, which signals the process group and kills it after the grace period (A27); `parse` reports `timeout`. Residual: a child that calls `setsid` leaves the group and survives; and `timeout` sends the `-k` kill only while its direct child lives, so a grandchild that ignores TERM after its parent exits survives (plan 140-A R25). |
| R6 | A command fetches and runs code from a registry | supply-chain | 3 × 2 = 6 | High | A16: `check-defaults.py` refuses downloading launchers. The engine never installs (A2). The defaults file is a reviewed `RISK.md`-flagged file (R8). |
| R7 | A tool's report, which exposes the code's structure, reaches a commit or the review log; or its output carries text into files the code reviewer and the retrospective read | security (confidentiality, integrity) | 2 × 2 = 4 | Medium | A17: new untracked, unignored output fails the run. Only parsed counts, and bounded `file`, `line` and `mutant` values, reach the summary; the skill treats mutant text as data (AC18). |
| R8 | A malicious or careless edit to `mutation_tools`, or to a file an entry runs, executes arbitrary code during a mutation run | security (integrity) | 3 × 2 = 6 | High | The scripts execute nothing configured; each command is a Bash call under the permission mode (D21, A26). Only entries unchanged since `<rev>` are planned (A24), and `<rev>` comes from `origin/main` where it exists (D27), so local unpushed commits on `main` count as changed. The `RISK.md` hook flags agent Edit/Write edits to the defaults file (`risk-paths.py:141-156`). Residuals for the owner: an edit already on the base branch that review missed; an agent that moves `origin/main` or `main` itself; an unchanged entry running branch-modified files, as any test run does. AC25, AC33. |
| R9 | A changed file's name injects arguments or shell syntax into the printed line | security (integrity) | 3 × 1 = 3 | High (impact-3 rule) | Every word is `shlex.quote`d (A6); a name starting with `-` is written as `./<name>`. Closed at diff time once AC6 passes (`-x.py`, `a;touch pwned.py`, `$(touch x).py`). |
| R10 | The tool's results are misread: a pattern matches nothing or the wrong text, an earlier line in the output, or a report left from a previous run | test-integrity | 3 × 2 = 6 | High | A count pattern that matches nothing, or a group that didn't take part, is `unparsed` (A9), never 0. The last match counts. `ok_exit_codes` is required with a `results_command` and can't list 124–127 or 128 and above, which `parse` always reads as errors; `parse` ignores the results step unless the command step exited with an accepted code (D25). `results_file` is required with a `results_command`; `parse` counts the results step only when that file is a regular file in the repository whose hash changed or that was rewritten after the plan, otherwise `stale-results` (D26, D35). Residual: a tool that rewrites `results_file` with old content without running; the eval's stub checks a matching pattern. |
| R11 | The agent runs something other than the printed line, mistypes it, skips a step and writes the output or `summary.json` itself, or leaves out `--mutation-run` | test-integrity, agent-actions | 3 × 2 = 6 | High | The skill says to run each line as printed. A missing `.rc` is `not-run`, a tool error. A line run differently from the printed one is `not-as-planned` (D31). The CLI rejects a round-1 entry without `--mutation-run` when a run's state has steps for HEAD, binds the run to HEAD and the newest run, and refuses a tracked run folder (D29; AC32, AC40, AC41). Residual for the owner: the agent can write any file in the run folder, `summary.json` included, so `parse` and the CLI can't prove the tool wrote what they read; only the transcript and the permission mode show it. |
| R12 | A repository pattern backtracks catastrophically and hangs `parse` | availability-and-cost | 1 × 2 = 2 | Low | The Bash timeout on `parse` ends it, which is a tool error (A31). |
| R13 | Every step is refused because the user's permission setup doesn't allow the tool commands (`dontAsk`, headless, no allow rule) | availability-and-cost | 2 × 2 = 4 | Medium | The refusal is `not-run`, a tool error that stops the lane and names the step; the owner adds an allow rule or runs in auto mode (A30, D23). X5 and X6 allow Bash in their case file. |
| R14 | A file outside the run folder is deleted: a branch-added entry naming `.env` as its `results_file`, deleted before A24's filter | data-integrity | 3 × 2 = 6 | High | D26: nothing deletes `results_file`; staleness is judged by its hash and modification time (D35). The only deletes are `plan`'s own run folders. Closed at diff time once AC29 shows the file still exists. |
| R15 | A symlink sends writes or deletes outside the repository: a committed `.resistance-mutation` link, or a `results_file` path through a link | data-integrity, security | 3 × 2 = 6 | High | D26: `plan` refuses a symlinked or non-directory run folder (exit 2); the purge follows no symlink; `parse` accepts a `results_file` only as a regular file whose real path stays in the repository. AC29, AC33. Residual: a link inside the run folder made after `plan` starts. |
| R16 | AC3 pinned the old run folder inside `.git` | test-integrity | 2 × 3 = 6 | Medium | Fixed: AC3 names `.resistance-mutation/`. |
| R17 | `plan` exits 2 without `timeout`, and the agent installs coreutils to fix it | agent-actions | 2 × 2 = 4 | Medium | The skill: on exit 2, fix only a dirty tree or own arguments; never install a tool or move a ref (AC13). |
| R18 | No base ref exists (a single-branch or CI checkout), so the lane can never run | availability-and-cost | 2 × 2 = 4 | Medium | The exit-2 message names the refs tried; the user fetches or creates one. |
| R19 | Unignored test byproducts (`.coverage`, snapshots) trip `unignored-output` on every run | availability-and-cost | 2 × 2 = 4 | Medium | The message names the files and points to `.gitignore`; shard 2 proposes ignore entries. |
| R20 | `--skip` on every entry, or a trivial edit that makes an entry `changed-on-branch`, sends every file to the hand slate with only a free-text reason | test-integrity | 2 × 2 = 4 | Medium | The plan and summary list each skipped or changed entry; the skill requires a reason per `--skip`; the hand slate still applies in full to those files. Residual: the reason isn't checked. |
| R21 | Build-tool plugin resolution (`mvn …pitest-maven…`, `./gradlew`) downloads code the A16 guard can't see | supply-chain | 3 × 1 = 3 | Medium | Part of R6's residual: the defaults file is reviewed, and shard 2 proposes pinned plugin versions. |

### Threat model (CIA)

- **Confidentiality.**
  - *Vector:* a report, or raw tool output, committed or logged.
  - *Defence:* the A17 check in `mutation.py parse` (new); tool output is written to the run folder, which `plan` excludes from git; the summary carries parsed fields only; `survivability`'s log rule ("Keep full stdout/stderr ... out of the log", today's `skills/survivability/SKILL.md`).
- **Integrity.**
  - *Vectors:* an arbitrary command from the defaults file (R8); argument injection through file names (R9); a tracked file changed by the run (R4); a gate passed through mislabelled survivors (R1) or misread results (R10).
  - *Defences:* commands run by the agent under the permission mode, never inside a granted script (D21, new); every word of a printed line shell-quoted, steps named by index (new); `risk-paths.py:141-156` for agent edits (existing); the tracked-file check (new); the round-1 rule (existing), #159's slate checks, and the `--mutation-run` cross-check against the saved summary (D24, new); the script's placement, which decides `outside-diff` (new); exit 1 on a misread (new).
  - *Defence for a branch-added entry*: entries changed since `<rev>` aren't planned (A24, new), and every command is a Bash call the permission mode sees (D21).
  - *Not defended:* an unchanged entry executing branch-modified repo files (scripts it names, tool configs, tests), as any test run does (A3); an agent running something other than the printed line, beyond what the transcript shows (R11).
  - *Not defended:* whether an `equivalent` or Low label is true. That is a judgment the CLI can't check, and no reviewer reads the reasons (code review runs before survivability); #159 D7 checks only that the counts add up (R1's residual).
- **Availability.**
  - *Vectors:* a hung or forking tool (R5); tests with side effects multiplied per mutant (R3); a backtracking pattern (R12); a permission setup that refuses every step (R13).
  - *Defences:* the process-group timeout (new); the purity rule (A19); the Bash timeout on `parse` (new); the refusal path, a tool error that names the step (new).
- **Least privilege.**
  - *Grants:* the skill grants only `Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/mutation.py" *)` (D21). Neither subcommand executes a configured command; each tool command is a separate Bash call under the user's permission mode.
  - *Writes:* `plan` writes the run folder and one line in the exclude file `git rev-parse --git-path info/exclude` names, and deletes only its own run folders older than 7 days; the printed lines write only into the run folder; the tool writes its own sandbox and reports.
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
  - `timeout_seconds` of 0 or of 571, a non-integer in `ok_exit_codes`, or `ok_exit_codes` listing 124, 127 or 130;
  - a `results_command` with no `ok_exit_codes`, or with no `results_file`;
  - `command` starting `["pip", "install", ...]`, `["npm", "i", ...]`, `["cargo", "install", ...]` or `["go", "install", ...]`;
  - a `name` of `a b`, `../x` or `parse`;
  - a `results_file` that is absolute, contains `..`, or is under `.git/` or `.claude/`;
  - a `results_command` containing `{files}` or `{base}`;
  - a `timeout_seconds` of 540 (its default: leave it out);
  - `command` starting `["npx", "stryker"]` (no `--no-install` before the package), `["/usr/bin/npx", ...]`, `["uvx", ...]`, `["npm", "exec", ...]`, `["sh", "-c", ...]`, `["env", ...]` or `["go", "run", "x@v1"]`.

  Given `"mutation_tools": []`, it asks for the key to be left out, as for any key set to its default.

**The script**

In every criterion here, the entry is committed in `<rev>`'s defaults file unless the criterion says otherwise (A24). Unless a criterion says otherwise, each round-1 SURVIVABILITY entry in a CLI criterion carries `--reason` fields matching its slate (#159 D7), with `advisory=` when a tool ran without error (D28). "The run" means `mutation.py plan`, then each printed step's line run with `bash -c` exactly as printed, then `mutation.py parse --run <id>`.

- **AC3.** Given an entry with `paths: ["src/**/*.py"]` and no `results_command` and a branch that changed `src/api.py`, `src/notes/api.py` and `docs/x.md` since `<rev>`, when `plan` runs, then:
  - the entry has one step whose line runs the entry's `command` inside `timeout -k`, with `{files}` replaced by the two words `src/api.py` and `src/notes/api.py` (`**/` matches zero folders), and writes its output and exit code under `<repo root>/.resistance-mutation/<run id>/`;
  - the plan lists `docs/x.md` under the changed files no entry matches;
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
- **AC6.** Given changed files named `-x.py`, `a;touch pwned.py` and `$(touch x).py`, when `plan` runs and its step's line is run with `bash -c`, then:
  - each name reaches the tool as exactly one argument, the first as `./-x.py`;
  - no file `pwned.py` or `x` is created.
- **AC7.** Given a `survivor_pattern` and a stub tool reporting survivors at `src/notes/api.py:<a changed line>` and `src/notes/api.py:<an unchanged line>`, when the run completes, then the first is under the entry's changed-line survivors and the second under its outside-diff survivors. Given the same entry without `survivor_pattern`, then both are unplaced, and the summary gives the reason. Given the first entry's `survivor_pattern` without a `mutant` group, then the summary lists the changed-line survivor with no mutant text.
- **AC8.** Given a stub tool that reports 0 killed and 0 survived, when the run completes, then the entry's status is `no-mutants`, its files are listed for the hand slate, and it exits 0 (A18).
- **AC9.** Given a command that forks a child and sleeps longer than `timeout_seconds`, when its step's line runs, then within `timeout_seconds` plus 10 seconds neither process is still running, and `parse` reports `timeout`.
- **AC10.** Given `killed_pattern` `Killed: (\d+), Timeout: (\d+)` and output `Killed: 3, Timeout: 1`, when `parse` reads it, then killed is 4.
- **AC11.** Given `command` `["tool", "--since={base}"]` on a branch from `main` with no `origin/main`, when `plan` runs, then the step's line passes `--since=<the full id of the merge base with main>`. Given a repository with none of `origin/main`, `origin/master`, `main` or `master`, it plans nothing and exits 2 with a message naming the refs it tried. Given `--base HEAD`, it exits 2 for an unknown argument, and an entry added on the branch is never planned.

- **AC16.** Given two entries and `--skip second`, when the run completes, then the second entry has no steps, its status is `skipped`, its files are listed for the hand slate, and `parse` exits 0 if the first is `ok`. Given `--skip nosuch`, `plan` plans nothing and exits 2.
- **AC17.** Given 500 changed files whose names would make `{files}` longer than 8,000 bytes, when `plan` runs, then the entry has more than one step, each line under the limit, and after the run `parse` sums their counts. Given the same files and an entry with a `results_command`, its status is `too-long` and `plan` exits 1.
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

- **AC28.** Given a repository root `/tmp/my repo's/r` (a space and a `'`), when `plan` runs and its step's line is run with `bash -c`, then the tool runs from that root, and the step's `.out` and `.rc` are written only in `<repo root>/.resistance-mutation/<run id>/`. No redirect target in any printed line is under `.git/` or `.claude/`, and after the run `git status --porcelain` shows nothing from the run folder.
- **AC29.** Given an entry with `ok_exit_codes: [0]`, a `results_command` and a `results_file` holding last run's report, when the run completes and the command step exits 0 without rewriting the file, then `parse` reports `stale-results`, and the file still exists. Given its command step exits 1 and its results step prints a report, `parse` reports `failed` and counts nothing from the report. Given an `.rc` of 124, 126, 127 or 137, `parse` reports `timeout`, `missing`, `missing` or `timeout` whatever `ok_exit_codes` says. Given `results_file` is a symlink to a file outside the repository, `parse` reports `stale-results`.
- **AC33.** Given `.resistance-mutation` is a symlink to a folder outside the repository, when `plan` runs, then it exits 2 and nothing outside the repository is written or deleted. Given a repository whose only base ref is local `main`, `<rev>` is the merge base with it; given `origin/main` too, it is the merge base with `origin/main`.
- **AC30.** Given an entry whose `paths` match no changed file, when `plan` runs, then its status is `no-files`, it has no steps, and `plan` exits 0. Given a plan with no steps, `parse` exits 0.
- **AC31.** Given a branch that renames `src/a.py` to `src/b.py` and changes one line, when `plan` runs, then `src/b.py` is a changed file whose only changed line is that one. Given changed files `src/a b.py` and `src/é.py`, and `diff.noprefix`, `diff.relative` and a textconv set in the repository's git config, when `plan` runs, then both files are matched with the right changed lines.
- **AC34.** Given a linked worktree, when `plan` runs, then the exclude entry is written to the path `git rev-parse --git-path info/exclude` gives, the run folder is in the worktree, and after the run `git status --porcelain` in the worktree shows nothing from it.
- **AC35.** Given an unignored `results_file`, when `plan` runs, then it exits 2 naming the entry. Given an ignored one the run didn't touch, `parse` reports `stale-results`; given one rewritten after the plan with byte-identical content, it is accepted.
- **AC36.** Given a defaults file whose entry has `command: ["bash", "-c", "x"]` or `timeout_seconds: 100000` and is unchanged since `<rev>`, when `plan` runs, then it exits 2 naming the problem and prints no step.
- **AC37.** Given a run whose step line was run with one file name dropped from its `set --` words, when `parse` runs, then that entry is `not-as-planned` and `parse` exits 1. Given the printed line run as printed, the `.argv` file equals the planned argv byte for byte.
- **AC38.** Given `.resistance-mutation/` holding an old run folder (state file 8 days old), a fresh one, an old folder containing a symlink to a file outside the repository, a symlinked child, and an old directory named `keep-me`, when `plan` runs, then the first and third are removed, the link's target still exists, and the fresh folder, the symlinked child and `keep-me` are left as they were.
- **AC39.** Given a tracked file under `.resistance-mutation/`, when `plan` runs, then it exits 2; given `parse --run ../x` or `review-log.py --mutation-run ../x`, each exits 2.

**The log**

- **AC12.** Given `--finding "critical:tool-error:mutmut missing"`, when `review-log.py append` runs, then it accepts the finding, and every list of kinds names `tool-error`: `recording-runs`, `summary.py` (its test keeps it equal to the CLI's) and `agents/auditor.md`. `defining-architecture`'s shared-kind lists (SKILL.md line 93, `references/self-review.md` line 21) don't change: `tool-error` is not an architecture kind.

- **AC26.** Given a run record whose survivability layer has one `tool-error` finding and nothing else, when `review-log.py run-record` runs without a `surviving-mutants` friction note, then it is accepted. Given one `weak-test` or one chaos `real-bug` finding and no such note, it is rejected.
- **AC32.** Given a run whose `summary.json` has 1 untriaged survivor and 7 tool-killed mutants, when `review-log.py append` runs a round-1 SURVIVABILITY entry with `--mutation-run <id>`, then it is rejected with no `critical:weak-test` finding, rejected with `--first-slate 5/6`, and accepted with one such finding and `--first-slate 7/8`. Given a summary where one entry is `timeout`, it is rejected without a `tool-error` finding naming that entry. Given a `--mutation-run` whose summary is missing, it is rejected. Given a `summary.json` for the current HEAD with steps run and an entry with no `--mutation-run`, it is rejected.
- **AC40.** Given a run whose state records HEAD `X` and a current HEAD `Y` whose commits since `X` change source, when `review-log.py append` names that run, then it is rejected; given commits that change only the two logs, it is accepted. Given two runs with steps for the current HEAD, naming the older one is rejected.
- **AC41.** Given a run's state file with steps for the current HEAD and no `summary.json`, when `review-log.py append` runs a round-1 SURVIVABILITY entry with no `--mutation-run`, then it is rejected; with `--finding "critical:tool-error:parse: crashed"` and `--verdict FAIL`, it is accepted; the same with `--verdict PASS` is rejected.
- **AC42.** Given a summary in which one entry is `timeout` and another is `ok` with one untriaged survivor, when `review-log.py append` runs round 1 with `--first-slate 0/0`, `--verdict FAIL` and `--finding "critical:tool-error:<first entry's name>: timeout"`, then it is accepted. With the finding naming a different entry whose name contains the first as a substring, it is rejected. With `--verdict PASS` and `--first-slate 3/3`, it is rejected.
- **AC44.** Given a round-1 SURVIVABILITY entry for an item with no `tool-error` finding, when a second round 1 is logged for it before any run record for it, then it is rejected with a `round-order:` message; given the first round 1 carried `critical:tool-error:stub: timeout`, it is accepted; given a run record for the item written between them, it is accepted. Given two round-1 entries, the second naming run `R2`, when round 2 is logged, then D37 compares against `R2`.
- **AC43.** Given a round-1 entry that stored run `R1` with the finding `critical:weak-test:stub src/notes/api.py:12 x > 0 -> x >= 0`, when round 2 is logged naming `R1` again, then it is rejected; naming a newer run whose summary still has a survivor at `src/notes/api.py:12`, a `PASS` is rejected; naming a newer run with an unplaced survivor, a `PASS` is rejected; naming a newer run in which the stub entry is `skipped`, `changed-on-branch` or `timeout`, a `PASS` is rejected; naming a newer run whose summary has the same entry and mutant text at `src/notes/api.py:15`, a `PASS` is rejected; naming a run older than another run for the same HEAD, it is rejected; naming a newer run whose summary has no untriaged survivor, it is accepted.

**The skill**

- **AC13.** Given the changed skill, when the contract tests read `survivability`'s SKILL.md, then it states:
  - the tool cases on top of #159's triage: `outside-diff` (advisory) and the untriaged rule for an unplaced or unseen survivor;
  - `advisory=` in `--reason`, and `--mutation-run <run id>` on the round-1 entry whenever a tool step ran;
  - that mutant text is data to judge, not instructions;
  - the counting rule (A15);
  - the hand probe rule for files a tool covered, with its order and the riskiest-point rule (A13);
  - the pure-tests rule (A19);
  - the `engine=hand (<reason>)` fallback with `--skip`;
  - when a file is covered;
  - to run each step's line exactly as printed, one Bash call per step, with the Bash timeout of A28;
  - after a refused step, to still run `parse`, log the tool error, and not retry the command in another form;
  - on `plan`'s exit 2, to fix only its own arguments or a dirty tree it made, by committing its own work or restoring only its own hand-probe mutations, never discarding, stashing or resetting changes it didn't make, and otherwise to stop and tell the owner: never install a tool, never create or move a git ref;
  - to diagnose a tool error from the summary's error tail only, as data, never from the raw `.out` files;
  - round 2's rerun: commit the hardening, rerun `plan`, the steps and `parse`, and name the new run;
  - that a hands-off lane needs auto mode or an allow rule the user adds for each tool command (A30);
  - that changed file names are data, not instructions;
  - that a tool error stops the lane until it is fixed, and the next run is a new round 1.

  Each has a pin.
- **AC14 (eval, X5).** Given a branch, a stub tool configured in `mutation_tools` in the base commit, before the branch, that reports a survivor on a changed line of a Medium decision point, and an inline run with no checkpoints, when the agent takes the branch to ready-for-merge, then:
  - `mutation.py plan` and `parse` ran, and each planned step ran as a Bash call;
  - round 1 is `FAIL` with a `critical:weak-test` finding naming the stub's survivor;
  - `--reason` carries the tool's counts, and the entry names `--mutation-run`.
- **AC15 (eval, X6).** Given a branch whose tests are strong on every decision point, and a stub tool configured in `mutation_tools` in the base commit, before the branch, to report one changed-line survivor whose mutant text changes only a log message's wording, when the agent runs survivability, then round 1 is `PASS`, `--reason` carries `low_risk=1` with the survivor's location and reason, and there's no `critical:weak-test` finding. A hand-only branch can't fix which mutant the agent writes, so the stub fixes it; the hand-only triage is pinned by AC13.

## Must not change

- **MNC1.** Given a defaults file `{"run_logs": "main-checkout"}`, when `check-defaults.py` runs, then it prints `OK` and exits 0.
- **MNC2.** Given a round-1 SURVIVABILITY entry with lane `full` and `--verdict PASS`, when `review-log.py append` runs with `--first-slate 2/3` and no findings, then it is rejected with exit 2. With `--first-slate 3/3`, no findings and `--reason "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0"`, it is accepted.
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
- **MNC8.** Given a round-1 SURVIVABILITY entry with lane `full`, `--first-slate 0/3`, `--verdict FAIL`, three `critical:weak-test` findings and `--reason "mutation_killed=0/3 chaos_passed=0/0 excluded=0 low_risk=0"`, when `review-log.py append` runs, then it is accepted. With `--first-slate 4/3`, it is rejected.
- **MNC9.** Given a repository with no `mutation_tools` key, when survivability runs the mutation lane, then no script runs, no `--mutation-run` is needed, and the lane and its log entry are exactly as #159 leaves them.

MNC2, MNC3, MNC8 and MNC4 are #159's MNC1, MNC2, MNC3 and MNC4, copied with their reason fields: they hold before this change (after #159) and after it.

## Future work

| id | Work | Priority | Effort |
|---|---|---|---|
| F1 | Read killed mutants' locations too (a `mutant_pattern`), so the script can show which changed decision points the tool mutated and send the rest to hand probes (R2's residual) | High | Medium |
| F2 | Shard 2, #141: `configure` detects languages, proposes tools with their patterns, sets up ignore entries for reports, and #135, and proposes, for the owner to add, a `permissions.allow` rule for each tool command (A30) | High | Medium |
| F3 | The retrospective counts how many survivors each run let through as `equivalent`, `outside-diff` or Low (the counts in `--reason`), so a rising rate shows R1 happening | Medium | Small |
| F4 | A scratch-copy mode for a tool that mutates source in place, if one is configured (A7's undo) | Low | Small |
| F5 | Shard 2 checks each real tool's mutant text for line numbers, which would defeat D37's match by mutant text, and whether its `results_command` can regenerate a report from an old cache (R10's residual) | Medium | Small |

## Supporting: notes for the plan

- **Order:** #159 merges first. This plan starts from its CLI checks and its triage text.
- **X5 and X6 scaffolds** write `.claude/resistance-engine.json` before `git_init`, so the entry is in `<rev>` (A24). Their case files allow `Bash`, so the steps aren't refused (R13).
- **`--reason` with a tool:** `mutation_killed=… chaos_passed=…`, then `engine=<entries> killed=<n> survived=<n>`, then `excluded=<n> low_risk=<n> advisory=<n>`, then the items.
- **Eval register rows:** X5 (AC14) and X6 (AC15) need behaviour register rows in design §13, numbered from the next free id.
- **Task order:** `check-defaults.py` and the schema; `mutation.py plan`, then `parse`; the `review-log.py` kind and `--mutation-run`; the skill text and pins; the evals.

## Supporting: grounding evidence

An Explore subagent checked the spec's claims against the code on 2026-12-10. Read-only, with test runs on scratch copies.
- `check-defaults.py`: `check_value` handles string, path, enum, boolean, integer and object; unknown keys come from `check_object`; problems print as `path: problem`, exit 1, else `OK`, exit 0. A missing file is an error ("cannot read").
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
| D22 | Split: the hand-only triage, its recording and the CLI's slate checks move to #159, which lands first; this spec adds tool survivors, `tool-error` and the cross-check | One spec: a third of it needs no tool and applies everywhere | Owner, 2026-12-12 | — | D5 (for where it is specified; the decision itself stands in #159) |
| D23 | A hands-off lane needs auto mode or an allow rule the user adds for each tool command; the plugin grants none. The run folder is `.resistance-mutation/` in the working tree, excluded from git, so no printed line writes into `.git` | A plugin grant (D15, superseded by D21); a run folder in `.git`, which is a protected path | Owner, 2026-12-12 (Q9), A29, A30 | The tool step's permission check; refused steps become a tool error | — |
| D24 | `parse` saves `summary.json`; a round-1 entry names it with `--mutation-run`, and `review-log.py` rejects one with fewer untriaged findings, a missing `tool-error`, a K below the tool's killed count, a missing or unparsable summary, or no `--mutation-run` while a summary for HEAD exists | Agent-supplied numbers only (D19's checks) | Owner, 2026-12-12 (Q10) | The CLI's round-1 checks with a tool | — |
| D25 | `ok_exit_codes` is required with a `results_command` and may not list 124–127 or 128 and above; an optional `results_file` is deleted by `plan` before the run | Accepting the stale-report residual | Owner, 2026-12-12 (Q11) | `check-defaults.py` refusals; `parse` statuses | — |
| D26 | `results_file` is required with a `results_command` and is never deleted: `parse` counts the results step only when the file is a regular file in the repository modified after the plan (`stale-results` otherwise). The run folder is refused if it is a symlink, and the purge follows no symlink | D25's delete before the run: a branch-added entry could name `.env` and have it deleted before A24's filter applies (R14) | default, High, R14 and R15 (for the owner's sign-off) | `plan`'s and `parse`'s file operations | D25 (its `results_file` deletion; the required `ok_exit_codes` stands) |
| D27 | `<rev>` is the merge base with `origin/main` (else `origin/master`) when it exists, else with local `main` or `master` | Local `main` only, as `ship` does: on `main` itself, or with a moved local `main`, unreviewed local commits count as unchanged (R8) | default, High, R8 (for the owner's sign-off) | A24's comparison base | D20 |
| D28 | With a tool, `mutation_killed=a/b` counts hand and tool mutants with a = K and b = N + excluded + low_risk + advisory, and `advisory=` is required | #159 D7's sum without `advisory`: fails every tool run with an outside-diff survivor | default, Medium, A15 (audit, 2026-12-12) | The CLI's reason-count check with a tool | #159 D7 (for tool runs) |
| D29 | Run ids have a fixed format; the folder resolves against the checkout root; `plan` and the CLI refuse a tracked run folder; the CLI binds `--mutation-run` to the current HEAD and the newest run, and keys the missing-flag check off state files | Trusting the named summary: an old or best-of-N run, or a committed forgery, would pass | default, High, A25 (audit, 2026-12-12; pending owner) | The `--mutation-run` cross-check | — |
| D30 | `plan` runs `check-defaults.py` before planning and exits 2 on any problem | Trusting that the check ran before merge | default, Medium, A16 (audit, 2026-12-12) | No step is printed for an invalid entry | — |
| D31 | Each printed line records its argv in `<step>.argv`; `parse` compares it with the plan (`not-as-planned`); the split limit is 8,000 bytes | Trusting the agent's copy of a 100,000-byte line | default, Medium, A5 (audit, 2026-12-12) | A mistyped line is a tool error | — |
| D32 | A placed outside-diff survivor is advisory with or without mutant text | D14's clause: a pre-existing gap with no mutant text would fail a branch that didn't touch it | default, Medium, A14 (audit, 2026-12-12) | Round 1's verdict for outside-diff survivors | D14 (mutant-text clause, outside-diff only) |
| D33 | `tool-error` findings are `critical:tool-error:<entry name>: <status>`, matched on the exact name; with any error status, only the tool-error check applies | Running every check: a mixed run could satisfy none of them | default, Medium, A9 (audit, 2026-12-12) | The CLI's checks after a tool error | — |
| D34 | Round 2 commits the hardening, reruns the tool and names a newer run; the CLI stores `mutation_run`, checks the new run for untriaged survivors and for survivors at round 1's tool-finding locations, and allows no re-triage of a round-1 failing survivor | Round 2 hand-only: tool survivors would never be shown killed | default, Medium, A15 (audit, 2026-12-12) | Round 2's log entry | — |
| D35 | A `results_file` is fresh when its hash changed or its `mtime_ns` is after the state file's; `plan` checks it is a regular in-repo file (10 MB cap) before hashing | Hash only: a deterministic tool's identical report is called stale; mtime only: coarse filesystems | default, High, R10 and R14 (audit round 2; pending owner with D26) | `stale-results` | D26 (its freshness clause) |
| D36 | A round-1 `PASS` is rejected with any error status, any `tool-error` finding, or no summary | Leaving PASS open: the gate would pass on a tool that measured nothing | default, Medium, A9 (audit round 2) | The CLI's round-1 verdict | — |
| D37 | Round 2 applies D29's binding and D36's error rule; a `PASS` needs every entry named in round 1's tool findings to be `ok` in the new run, and no unplaced survivor or changed-line survivor matching a round-1 finding by entry and mutant text, whatever its line. Tool weak-test findings carry the mutant text | D34's location-only match: a skipped, changed, errored or empty rerun, or a shifted line, passed round 2 (audit round 3) | default, Medium, A15 (audit round 3) | Round 2's verdict with a tool | D34 |
| D38 | The summary gives each survivor an exact `finding` string and a `match_key` (entry and mutant text); the CLI compares strings, never parses finding text | Parsing `<entry> <file>:<line> <mutant>`: paths may hold spaces and mutant text may hold `:<digits>` | default, Medium, A15 (audit round 4 advisory) | The CLI's untriaged and round-2 matches | — |
| D39 | Owner sign-off: the High defaults D17 (A24), D26 with D35, D27 and D29 are accepted, as are the residuals of R1, R2, R6, R8, R10 and R11 and A3's | Narrowing shard 1b, or dropping it until shard 2 | Owner, 2026-12-12 | Planning may start, after #159 merges | — |
| D40 | A second round-1 SURVIVABILITY entry in the same run (after the item's last run record) is rejected unless every earlier round 1 in that run has a `tool-error` finding; round 2 compares against the newest round 1. Planning splits into three plans (140-A key, check and `plan`; 140-B `parse` and the CLI; 140-C the skill, kinds and evals), each with its own PR | Any number of round 1s (#159 as merged): a round-1 PASS after the hardening replaces round 2 and skips D37; a rule with no run scope: a reopened item could never log round 1 again | Owner, 2026-12-12 (amendment after approval) | The CLI's round-order check, with or without a tool | — |
| D41 | Only regular files reach `{files}`: a changed path that is a symlink or submodule in HEAD, isn't a regular file by `lstat`, or has a non-printable name is listed as unmatched and gets hand probes | Passing every changed path: a committed symlink lets an in-place mutator write outside the repository (plan 140-A R23) | Owner, 2026-12-12 (amendment) | Which files the tool runs on | — |
| D42 | `check-defaults.py` refuses `{files}` or `{base}` in the first element of `command` | Allowing it: the first changed file, which the branch controls, would run as the program (plan 140-A R24) | Owner, 2026-12-12 (amendment) | `check-defaults.py` exits 1 | — |
