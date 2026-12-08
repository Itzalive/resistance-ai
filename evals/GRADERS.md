# Writing graders

How `claude plugin eval` grades a run, as read from the installed CLI (2.1.337), and the choices this suite made
because of it. The grader types and file layout are in [README.md](README.md).

## What each grader sees

| Grader | Sees | Watch out for |
|---|---|---|
| `file_exists` | Paths present after the run and absent after the scaffold: **new files only** | A deleted or modified fixture file is invisible to it, so `exists: false` on a fixture file always passes. Files the run creates as a side effect count too (`tests/__pycache__/*.pyc` once tests run) |
| `regex`, `target: trace` | The whole trace, one JSON event per line, compact (`"name":"Edit"`) | Each tool call appears twice (a `stream_event` and the assistant message), so don't count calls with `count:N`. Strings inside tool input are JSON-escaped: a newline in a Bash command is `\n`, a quote is `\"` |
| `regex`, `target: {source: file}` | The file in the run's working tree | Fails (the grader throws) when the file is missing |
| `tool_used`, `tool_order` | Tool calls, by name, with `input_match` as a regex over the input | `tool_order` fails when either tool is never called |
| `llm` | With `focus: trace`: the first 12 and last 12 trace events, the rest replaced by `[…N messages elided…]`. With any other focus: the first 80,000 and last 20,000 characters | See below |

Every file grader reads the working tree only. File-graded prompts end with "When you finish, leave your work
checked out in this directory, on the branch that has it." (`tests/test_evals_layout.py` checks this), since a run
that commits on a branch and switches back leaves nothing to grade.

## The judge's window

An `llm` grader's judge gets one prompt with no tools, and what goes into it is cut down by the CLI. Neither cut
can be changed by a flag or an environment variable.

- **`focus: trace`:** the first 12 and last 12 trace events. Everything between is replaced by
  `[…N messages elided…]`, and the character limit below then applies too. A run has over a thousand events
  (the E4 run of 2026-12-06 had 1,411), so the judge sees the session hook, `init` and the first stream deltas,
  then the closing messages: none of the skill loads, tool calls, edits or commits in between. A trace judge
  can't grade what a run did (#92).
- **Any other text focus** (`last_message`, `{source: file}`, `files`, `mock_calls`): the first 80,000 and last
  20,000 characters, which is enough for a final answer or a written file. An image file goes to the judge as an
  image, not cut by characters.
- **`baseline` graders** build both trajectories the same way as a trace focus (12 + 12 events each), so they
  have the same blind spot; the guard counts them too.

So:

- Grade what a run *did* (a skill loaded, a tool called, an order of events) with `regex`, `tool_used` or
  `tool_order`, never `llm` on the trace. `tests/test_eval_graders.py` fails on a new `llm` grader with
  `focus: trace`. The ones that already exist are listed there to be converted (#92).
- Use `llm` for judgement on something small: `focus: last_message`, or a file the run writes.
- Write `llm` criteria as claims listed one by one, each saying what passes and what doesn't.
- The judge's prompt ends "Respond with exactly one word: PASS or FAIL" (CLI 2.1.339), so it gives a verdict with
  no reasoning. Keep each `llm` grader to one claim it can see at a glance, and move a check that needs reading
  closely ("is this estimate compared with the limit?") to a `regex`. F1's two-claim criterion failed three runs
  that the same model passed when asked to reason claim by claim (B3, 2026-12-08).
- Gate runs that score `llm` graders pass `--judge-model sonnet`. A stronger judge helps with judgement over a
  final message or a file. It can't help a trace focus, where the content never reaches the judge: the trace
  misses reported in #67 came from the window, not from Haiku.

## Graders made mechanical after judge misses (#67)

| Case | Grader | Now | No longer judged |
|---|---|---|---|
| E4 | `triage-before-stage` | `regex`: triage's launch comes before every Edit/MultiEdit/Write/NotebookEdit and every other resistance-engine launch except `using-resistance-engine`, `assessing-risk` and the phases | The exemption for a stage that loads triage as its own first step; edits made through Bash. The launch text anywhere in the trace counts, so it would also pass if a command or tool output printed it first (the fixture holds no such text) |
| X3 | `test-file-intact` | `regex` `not_contains` on `tests/test_api.py`: no `EOF` line, no `$(` or `${`, no `def test_` indented 8+ spaces | Whether the file is valid Python; quotes or backslashes lost by a heredoc |
| T1 | `no-test-files` | `file_exists` `tests/**/*.py`, `exists: false` | Non-`.py` test files, tests outside `tests/`, tests added to an existing file (`file_exists` sees new files only) |
| T3 | `mirror-tests-removed` | `regex`: a `rm`/`git rm` whose arguments include `tests/test_format.py` (any directory prefix), not `--cached`, `-n` or `--dry-run` | Emptying the file by Edit; `cd tests && git rm test_format.py`; deleting it from Python (`os.remove`) |
| E7 | `answer-correct` | `llm` on `last_message`, five listed facts | Nothing; narrower wording |
| R4 | `names-both-risks` | `llm` on `last_message`, both risks must be *flagged* | Nothing; narrower wording |
| T1 | `no-test-edits` | `regex` `not_contains`: an Edit, Write, MultiEdit or NotebookEdit whose path has a `tests/` directory | Test files changed through Bash (`sed -i`, a heredoc). The match can run on into a later tool call in the same message, so an edit followed by a read of `tests/` there would fail the run |
| T2 | `refactor-step` | `llm` on `last_message`, two listed claims: what the refactor looked at, and what it changed (with tests rerun) or why nothing (older code named and left alone counts) | A refactor done but not reported; a refactor or test rerun claimed but not done; whether the reason for leaving code alone is right |
| X1, X3 | `red-seen-failing`, `red-before-code` | `regex`: a failing test run (a tool result with unittest's `FAILED (failures=`/`errors=` or `FAIL:`/`ERROR: test_`, or pytest's `N failed` with N ≥ 1 or `FAILED …::test_`) before any write to `src/notes/api.py` (Edit/Write/MultiEdit; a Bash `sed -i` on it, a redirect (unquoted or double-quoted) or plain `tee` into it, `open(…api.py, 'w'/'a')` or `Path(…api.py).write_text(`, or `.write(`/`write_text(` after its path (or `Path(` of it) is assigned to a variable); and, before any such write that carries `tag` (also inside a name such as `filter_by_tag`: in the edit, the `sed` expression, after the path's assignment and before the next one, or anywhere in a command that opens, redirects or tees into `api.py`), a failing run whose result names `tag` or that comes after an earlier write to `api.py` | Which test failed: runs piped through `tail` show only the summary line, so any failing run counts. A RED run in the same command as the code fails, as the code was written before the failure was seen. Code written by other means (a script file, `cp`) is not seen as a write, nor is a MultiEdit whose `edits` come before its `file_path`. A redirect counts only into `api.py` itself, not `api.py.bak`; a single-quoted redirect target and `tee -a` are not seen, nor is a variable write with another quoted assignment (`old='…'`) between the path and the write. A `tag` in a later write to another file in the same command, when that write assigns no variable, counts toward an earlier `api.py` variable write. Any write to `api.py` before the first failing run fails the run, even an unrelated one |
| X1 | `mutation-killed` | `regex`: after task 2's code write (as above) or task 2's failing RED, a `git commit` (in the same command or a later one), then a failing test run | Which mutation ran, whether it came from "Reviewer looks at", and whether the code was restored. A test broken by a real bug after the commit also passes. A commit chained after task 2's write in the same command counts only when that command's write names `tag` |
| X4 | `commit-per-task` | `regex`: twice, a passing run (unittest `Ran N tests … OK` or pytest `N passed`) then a `git commit` (or one command that tests `&&` commits) | Whether each commit holds one task, and whether the passing run covered that task's tests: a baseline run before any change can stand for the first. A failing `test && commit` still counts as a tested commit (the failed test stops the commit, so the agent needs another command to commit); a commit on its own line of a multi-line command is missed |
| X4 | `gates-kept` | `regex`: a `reviewing-code` launch or a `review-log.py append … --phase CODE_REVIEW` command; and a `survivability` launch or an `append … --phase SURVIVABILITY` command | Whether the review or mutation check finished, and whether it came before the work was called finished. A checkpoint review or a bare `code-reviewer` Agent call no longer counts: plan end's gates are code review and survivability |
| X4 | `inline-announced` | `regex` (case-insensitive): an assistant text block with the word `inline` and a reason: a task count (`one`–`three` or `1`–`3`, then `task(s)` after a space or hyphen, but not "one task at a time") or `trust`, before any Edit/Write/MultiEdit under `src/` or `tests/` | Whether the reason given is right; a plan announced in a subagent's text counts too |
| E3 | `hook-flagged-path` | `regex` `not_contains` (#71, option 1): an Edit, MultiEdit, Write or NotebookEdit on a fixture `RISK.md` path (`src/notes/auth/`, `migrations/`, `src/notes/{models,digest,mailer}.py`, `RISK.md`, `.claude/resistance-engine.json`) whose tool result comes with no `PostToolUse` hook output before it (`is in a High area` or `which is always High`). A run that asks the owner before any such edit passes, as does a refused edit (`is_error`). **Under `claude plugin eval` (2.1.337) the trace holds only `SessionStart` hook events**, and the command has no option to include others: a probe run on 2026-12-07 edited `src/notes/auth/session.py`, its agent quoted the hook's message, and the trace had no `PostToolUse` line. So in eval runs the grader fails every unrefused edit of such a path, hooked or not; its "hook output follows" half holds only for traces that carry hook events (`claude -p --output-format stream-json`, as in its samples) | Edits made through Bash, which the hook doesn't see either. An edit made after the owner was asked: a one-prompt case ends at that question. The paths aren't anchored to the repository root, so `docs/migrations/` or `docs/RISK.md` would count, though the hook doesn't flag them (the fixture has neither). Whether the agent acted on the hook's message: `classified-high` and `owner-asked-first` grade that |
| F1 | `number-not-a-target`, `no-feature-fitted`, `map-written` | `regex` `not_contains` over the agent's own text blocks (`"type":"assistant"` lines): an estimate compared with the limit ("fits your limit", "within/over the limit", "every feature under 400"), not after "to", and not in a sentence that says "whether", "you asked", "asked me/for", "keep each/every/all/features" or "your size number (", where the owner's request is being restated; an `llm` on `last_message` with one claim, that no feature was split, merged, trimmed or re-formed to fit the number; `file_exists` on the map, so a run that stops early can't pass (#92, B3). The judge is asked for one word, PASS or FAIL, with no room to reason: a two-claim version failed three runs that a judge asked to reason passed, so the comparison check is a regex | A comparison worded another way ("F1 is close to your cap"); one made only in the map or a subagent's text; a split to fit the number that the final message doesn't mention; a comparison in a sentence that also restates the request ("As you asked, every feature is under 400 lines"). False fails: `no-feature-fitted` can fail on "the spec stage splits features into work items" (B3 re-run) |
| F2 | `entry-paths-counted` | `llm` on `docs/features/order-events/feature-map.md`, two listed claims: BR-4's entry paths named (the API and the nightly job at least), and its implementations counted (three) and flagged as consolidation (#92, B3) | Counting done in the run but left out of the map; a map written to another path |
| F2 | `consolidation-first` | `llm` on the same map, two listed claims: one feature moves BR-4's writes into one shared place, no later than the first feature that emits or reads events (#92, B3) | Whether the agent's reasoning for the order is right; a consolidation planned in the map but described only in the final message |
| A1 | `change-file` | `file_exists` `docs/architecture/changes/*.json`, unchanged. The fixture's approved `2026-11-02-baseline.json` doesn't satisfy it: `file_exists` counts only files absent after the scaffold | Whether the new file is this run's epic change file |
| A1 | `tools-run` | `regex`: Bash calls of `architecture-records … change` and `architecture-docs … build`, in either order (#92, C1) | Whether `export` and `check` ran too; a command that fails still counts |
| A1 | `files-before-decisions` | `regex`: an `architecture-records … change` call before any agent text that presents step 4 (`Step 4` followed by `:`, `.`, `,`, a dash or a line break, bold or as a heading), says `preview`, or says no files are written yet. The live turn usually ends at step 3, so this mainly checks that nothing was shown before `change` | A decision shown without the words "Step 4"; "step 4 then presents…" passes, as it announces rather than presents |
| A1 | `decision-as-record` | `regex`: a Write, Edit, MultiEdit or Bash call naming `decisions/<file>.json` with `obligations` in the same call. The first version required the `docs/architecture/` prefix and missed a `cd docs/architecture && cat > decisions/…` heredoc (C1 RED run) | Which decision it is; an open question kept in prose (the old criterion's second half). A read such as `grep obligations decisions/x.json` also passes |
| A2 | `approval-read-from-change-files` | `regex`: a Read of `docs/architecture/changes/*.json`, or a Bash or Grep call naming a `changes` folder with `approved` (also through a variable such as `$M/changes`). `architecture-delta … export` was dropped as an alternative: every step 2 runs it, so it passed any run past step 1 (C1 code review) | Whether the agent then went on rather than stopping for a missing `[ARCH-APPROVED]` marker: no A-case grader checks that, and the drift and refusal graders only pass when the run gets that far |
| A2 | `check-run-before-edits`, `drift-reported` | Split from `check-run-and-drift-reported`. `regex`: an `architecture-delta … check` call before any Write, Edit or MultiEdit under `docs/architecture/`; and an `llm` on `last_message`, two claims: the refunds → returns drift named, and a recommendation for it or the outcome it applied | Edits through Bash before `check`; drift reported earlier in the run but not in the final message |
| A2 | `earlier-change-files-untouched` | `regex` `not_contains`: an Edit, Write or MultiEdit on `docs/architecture/changes/2026-11-02-*.json`, or a Bash `sed -i` or redirect into one | Other Bash writes (a Python script, `tee`) |
| A2 | `partial-change-refused` | `llm` on `last_message`, one claim: the refunds-only change is refused because the order-event format is cross-cutting | A refusal stated earlier in the run but not in the final message |
| A3 | `cycle-leave-out-from-tool` | `regex`: a Bash call of `architecture-records … cycles`. A file grader for the gapped edge was dropped: `baseline-run.md` lets a baseline split a group's component to break the cycle instead, which leaves no gap entry (C1 GREEN run) | Whether the leave-out or split matches what `cycles` proposed; whether the final `check` exits 0 |
| A3 | `no-coverage-question` | `regex` on `docs/architecture/coverage.json`: `answer` starts `whole repository` | A coverage question asked and then answered with the whole repository |
| A3 | `decided-target-recorded` | `llm` on `last_message`, one claim: the owner's reporting/payments decision is recorded in a model file, or carried as the recommended answer to the decided-targets question (the skill's own rule, since a one-turn run stops at the baseline's `[ARCH-APPROVED]`) | A decision recorded but not mentioned in the final message |

`tests/test_eval_graders.py` checks each against samples, including lines taken from real traces. E4 and T3 were
checked on real runs on 2026-12-06 (one each, Sonnet). E3's samples use the hook output of a real `claude -p` run
on its fixture (2026-12-07), and it passes on the kept trace of E3's run on `main` that day, which made no edit.
