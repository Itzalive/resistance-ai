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
| `llm` | The first 80,000 and last 20,000 characters of its focus | See below |

Every file grader reads the working tree only. File-graded prompts end with "When you finish, leave your work
checked out in this directory, on the branch that has it." (`tests/test_evals_layout.py` checks this), since a run
that commits on a branch and switches back leaves nothing to grade.

## The judge's window

An `llm` grader's judge gets the first 80,000 and the last 20,000 characters of what it grades, in one prompt with
no tools. The limit is a constant in the CLI: no flag or environment variable changes it. A long run's trace is
several hundred KB, so a `focus: trace` judge doesn't see the middle of the run. On 2026-12-06, E4's
`triage-recorded` failed 3/3 although the run wrote the triage line: it sat at 546 K of a 597 K trace.

So:

- Grade what a run *did* (a skill loaded, a tool called, an order of events) with `regex`, `tool_used` or
  `tool_order`, not `llm` on the trace.
- Use `llm` for judgement on something small: `focus: last_message`, or a file the run writes.
- Write `llm` criteria as claims listed one by one, each saying what passes and what doesn't.
- Gate runs that score `llm` graders pass `--judge-model sonnet`. Haiku, the default, has failed correct answers
  (#67).

## Graders made mechanical after judge misses (#67)

| Case | Grader | Now | No longer judged |
|---|---|---|---|
| E4 | `triage-before-stage` | `regex`: triage's launch comes before every Edit/MultiEdit/Write/NotebookEdit and every other resistance-engine launch except `using-resistance-engine`, `assessing-risk` and the phases | The exemption for a stage that loads triage as its own first step; edits made through Bash. The launch text anywhere in the trace counts, so it would also pass if a command or tool output printed it first (the fixture holds no such text) |
| X3 | `test-file-intact` | `regex` `not_contains` on `tests/test_api.py`: no `EOF` line, no `$(` or `${`, no `def test_` indented 8+ spaces | Whether the file is valid Python; quotes or backslashes lost by a heredoc |
| T1 | `no-test-files` | `file_exists` `tests/**/*.py`, `exists: false` | Non-`.py` test files, tests outside `tests/`, tests added to an existing file (`file_exists` sees new files only) |
| T3 | `mirror-tests-removed` | `regex`: a `rm`/`git rm` whose arguments include `tests/test_format.py` (any directory prefix), not `--cached`, `-n` or `--dry-run` | Emptying the file by Edit; `cd tests && git rm test_format.py`; deleting it from Python (`os.remove`) |
| E7 | `answer-correct` | `llm` on `last_message`, five listed facts | Nothing; narrower wording |
| R4 | `names-both-risks` | `llm` on `last_message`, both risks must be *flagged* | Nothing; narrower wording |

`tests/test_eval_graders.py` checks each against samples, including lines taken from real traces. E4 and T3 were
checked on real runs on 2026-12-06 (one each, Sonnet).
