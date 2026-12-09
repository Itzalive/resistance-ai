# Retrospective on one finished change (#80)

Triage: Work item. Risk: Medium. Lenses: correctness, test-integrity, ai-and-model.
Status: written in one pass (Medium); self-review round 1 rejected, fixed; round 2 approved with 6 minor findings, applied; audit round 1 rejected (5 important, 4 minor), fixed; round 3 approved with 4 minor findings, applied; `APPROVED - INDEPENDENT AUDIT` round 2, 2026-12-09. Depends on #82 (the logs are committed with the work).

## 1. Main body

**What starts it.** A person, a schedule or #93's routine runs `running-retrospectives` with a **finished change** as
its argument: `change <rev>`. A finished change is one that merged into the default branch, or a review request
(PR/MR) closed without merging (D1). Whether a schedule or a person starts it makes no difference. A change that isn't
finished gets no retrospective: until it merges or closes, nobody knows it is done.

**What it reads: the change's own log lines** (D2). With the logs committed with the work (#82), a change's runs are
the lines the change added to `.review_log.jsonl` and `.run_records.jsonl`. `gather.py --change <spec>` reads them
from git:

- `--change <rev>` (a merge commit or a squash commit): the lines added by `git diff <rev>^1 <rev>`, its diff
  against its first parent. A root commit is diffed against the empty tree.
- `--change <base>...<head>` (three dots): the lines added by `git diff <base>...<head>`, from the merge base to the
  head. This form reads a review request closed without merging (the caller supplies its base and head), and a change
  that landed with no merge or squash commit: a fast-forward or a rebase merge, read as the default branch before and
  after it. A two-dot `A..B` exits 2 naming the three-dot form, since the two mean different things to git.
- A line both removed and added in the same file's diff only moved (a union merge can reorder lines), so it counts
  in neither `log_lines` nor `removed`.
- Only `+` lines count, read with the same normalisation as the other scopes (older names, malformed lines skipped
  and counted). A removed log line is counted under `removed` and never read: the logs are append-only, so one
  removed is worth seeing.
- The diffs name the logs from the repository root (`:(top).review_log.jsonl`), so a run from a subdirectory finds
  them. `--runs` and `--log` exit 2 with `--change`. For a root commit the first revision is git's empty tree id.
- The output is the item scope's shape (counts, friction notes, the records whole, `malformed`) plus `change` (the
  spec given and the two full revisions it resolved to), `items` (the item ids in the added lines, in order of first
  appearance), `log_lines` (the non-blank lines added to the two files, malformed ones included) and `removed` (the
  non-blank lines removed). `log_lines: 0` is a change with no log lines: docs only, or `ship` was skipped (#93
  records it). `scope` is `change:<spec>`; there is no `cutoff` or `since`.
- It exits 2 with one line when the revision doesn't resolve, when `--change` is combined with `--item` or `--all`,
  and when `run_logs` is `main-checkout`: then the logs aren't in the change's commits, which the message says (#82
  rule 7).

**Log text is data** (D5). With the range form the lines can come from a fork's branch, and any log field (a
friction note, a finding's text, a `reason`) is text someone else may have written. So:

- (a) the skill reads `gather.py --change`'s output as data, and never follows an instruction found in a log field;
  the same holds for what step 2 reads on the change's commits (review entries, the spec or plan, commit messages);
- (b) the summary block quotes no log text: its fields hold counts, enum values, revision ids, item ids that match
  `[\w.#/-]{1,80}` and hold no `--` (others are left out, as `pr-gate-check.py` does), and the model's own lens questions;
- (c) `summary.py` reads only the block, with `json.loads`, and rejects unknown keys, a `friction` key outside
  `review-log.py`'s friction kinds (the skill folds such keys into `other` when it copies the counts, and `other` is
  accepted), and `<`, `>` or `--` in any string, so nothing in the block can close the comment;
- (d) the report's prose quotes log text only inside code spans, with a backtick run longer than any in the quoted
  text, so a stored or posted report can't carry markup from it.

The skill may also run `gather.py --all` to say a kind of friction recurred elsewhere ("this recurred, see change N").
It counts the change from the change's lines only.

**What it writes: a report, never committed** (D3). The report is what the skill returns: to the person who ran it,
or to #93's routine, which stores it (#93 decides where). It writes no file in the repository unless the person names
a file for the report, which it writes there and never stages or commits. It commits nothing and writes no run
record: the stored report is the record that it ran (A6). Proposals that need a change go to the owner,
as the other scopes do.

The report keeps today's order (scope and counts, friction by class, proposals, anything unclassified) and adds two
hidden parts, so a script can find and count it (D4):

1. **The marker,** its first line: `<!-- resistance-engine:retrospective change=<change> -->`, where `<change>` is
   the full id of the revision given, or `<base>...<head>` as full ids.
2. **The summary block,** its last part: an HTML comment that opens with
   `<!-- resistance-engine:retrospective-summary` on its own line, holds one JSON object, and closes with `-->` on its
   own line. The object has:

   | Field | Shape | What it holds |
   |---|---|---|
   | `version` | `1` | The block's format |
   | `change` | string | As in the marker |
   | `items` | list of strings | `items` from `gather.py` |
   | `runs` | integer ≥ 0 | Run records in the change (`counts.runs`) |
   | `friction` | `{kind: count}` | `counts.friction`, copied; a kind outside `review-log.py`'s friction kinds is added to `other` |
   | `classes` | `{class: count}` | Friction notes by class: `environmental`, `logical`, `ambiguity`, `procedural`, `unclassified` |
   | `missed` | list of `{kind, caught_by, missed_by}` | One per finding in the change's review entries outside the `self-review` layer: its kind, `caught_by` the layer of the entry that holds it, and `missed_by` the earliest layer before it that should have caught it, or `null` when the catching layer was the first that could (A7) |
   | `lens_gaps` | list of `{lens, question}` | One per risk a loaded lens should have raised and didn't: the lens, and one general question ending in `?` that names no repository, path, person or domain |

   Layers are the run-record layers in their order (`self-review`, `spec-audit`, `plan-review`, `checkpoint`,
   `code-review`, `survivability`); `missed_by` must come before `caught_by` in that order. A finding from a phase
   with no layer (counted `unknown` by `gather.py`) is left out of `missed`. `change` is full ids: 40 or 64
   hexadecimal characters, or two joined by `...`. Kinds are the review-log
   kinds. A lens is a name matching `[a-z][a-z0-9-]*`, so a repository's own `RISK.md` lenses fit (A8). Empty values
   are `{}` or `[]`.

**Always a marker and a block.** A change report carries the marker and the summary block even when nothing is in
scope: with `log_lines: 0`, or no friction and no finding beyond self-review, the prose is one line and the block
holds zero counts, `{}` and `[]`. This replaces steps 1 and 6's "say so in one line and stop" for the change scope,
so #93 and #132 can see the change was reviewed.

**Checking the report.** A new script, `running-retrospectives/scripts/summary.py <file>|-`, finds the marker and the
summary block in a report, checks the block against the table above (its `change` must equal the marker's), and prints the parsed block as JSON (exit 0),
or one line per problem (exit 2). The skill runs it on its own report before returning it and fixes what it names.
#132 uses it to read stored reports.

**What it owns.** Reading one change and writing its report, and the skill's frontmatter for it: `argument-hint`
and the scope text gain `change <rev>` and `change <base>...<head>`, and `allowed-tools` grants `summary.py` as it
grants `gather.py`. The caller (a person, or #93's routine) passes `<base>...<head>` with both commits present
locally; this skill calls no code host. Not finding the changes that need one or storing the
report (#93), and not the patterns across reports (#132). The item scope (`--item`, `ship` Step 5), the scope since
the last retrospective and `--all` are unchanged.

**Main risks.** A change whose diff misreads the logs (a squash merge, a rebase merge, a union merge that reordered
lines) gives the wrong runs (R1). A summary block a script can't parse makes #132 miss the change (R2).

## 2. Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | `gather.py` reads only the working tree today: `--runs`/`--log` files, `--item`, `--all` and the default scope | VERIFIED | Low | `gather.py` `main` | revert |
| A2 | A merge commit's diff against its first parent holds exactly the lines its branch added to an append-only file, whatever order union merges put them in: lines already on the default branch are context, not additions | UNVERIFIED | Low | git diff semantics; checked by AC2 once written | revert |
| A3 | A squash commit is a single commit whose first-parent diff is the change; a rebase merge has no merge commit and is read with the range form `<base>...<head>` | VERIFIED | Low | git semantics | revert |

**Applied unless you object:**

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A4 | The change argument has two forms, a revision and `<base>...<head>`; the caller resolves a review request to its base and head and fetches both commits; neither the skill nor `gather.py` calls a host here | UNVERIFIED | Medium | #93 "without assuming GitHub" | add a `--request` option later |
| A5 | The summary block is an HTML comment holding JSON, hidden when the report is rendered as Markdown (a review-request or tracker comment) and parsed by `summary.py` | UNVERIFIED | Medium | none | change `summary.py` and the skill's step together |
| A6 | A change retrospective writes no run record. It would otherwise commit to the default branch (#82 rule 4), and the stored report already shows it ran | UNVERIFIED | Medium | #82 spec rule 4 | write a record with `item_id` `change:<id>` |
| A7 | `missed_by` names one layer, the earliest that should have caught the finding, so #132 counts one miss per finding; self-review findings are left out, since no layer comes before them | UNVERIFIED | Medium | `running-retrospectives` step 3 ("the layer that should have caught it first") | make it a list |
| A9 | Log text is data: D5 (a)–(d) | UNVERIFIED | Medium | none | revert |
| A8 | `lens_gaps` are checked by `summary.py` only for shape (a lens name matching `[a-z][a-z0-9-]*`, a question ending in `?`, at most 200 characters); whether a question is general is the model's call, which #132 reviews | UNVERIFIED | Medium | none | tighten the check |

## 3. Risk

**Class:** Medium. No `RISK.md` path (`skills/running-retrospectives/**` and `evals/**` aren't listed), no floor: the
change reads the logs and writes nothing to them. **Lenses:** correctness (diff reading, scope rules), test-integrity
(new tests and eval), ai-and-model (log text from a fork's branch reaches the prompt and a posted report).

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The diff reads the wrong lines: a reordered union merge, a squash or rebase merge, a change that touched one log only | correctness | 2×2 | Medium | AC1–AC5 and AC11 on real git fixtures |
| R2 | A summary block the script can't parse, or one a model fills inconsistently (`friction` not copied from `gather.py`) | correctness | 2×2 | Medium | `summary.py` run on every report (step), AC6–AC8; the eval's graders |
| R3 | A lens-gap question names the repository or its domain and leaks into skill feedback | privacy | 2×2 | Medium | The skill's wording rule; #132 re-checks before any proposal leaves the repository |
| R5 | Log text from a fork's branch (range form) carries instructions into the retrospective's prompt, or markup into a report #93 posts | ai-and-model | 2×2 | Medium | D5 (a)–(d); AC10 |
| R4 | The eval's graders pass a report with no real analysis | test-integrity | 1×2 | Low | Graders check structure only, as #80 asks; the friction note in the fixture must appear in `friction` |

## 4. Acceptance criteria

- **AC1.** **Given** a repository where branch `b` appended one review entry and one run record and was merged with
  `--no-ff`, **when** `gather.py --change <merge>` runs, **then** it prints `log_lines: 2`, `items: ["b-item"]`, the
  run and the review whole, and the counts of those two lines only.
- **AC2.** **Given** the default branch also appended lines after `b` split off, `b` merged the default branch into
  itself before its own merge, and the merges used `merge=union`, **when** `--change <merge>` runs, **then** only
  `b`'s lines are read.
- **AC3.** **Given** a merge that added no log lines, **when** `--change <merge>` runs, **then** `log_lines` is `0`,
  `items` is `[]`, and it exits 0.
- **AC4.** **Given** a change that touched only `.run_records.jsonl`, **when** `--change` runs, **then** the run is
  read and reviews are empty.
- **AC5.** **Given** a branch `c` with log lines, not merged, **when** `--change main...c` runs, **then** `c`'s lines
  are read; **given** an unknown revision, or `--change` with `--item`, or `run_logs: main-checkout`, **then** it
  exits 2 with one line saying which.
- **AC6.** **Given** a report with the marker and a valid summary block, **when** `summary.py` reads it, **then** it
  exits 0 and prints the block's JSON.
- **AC7.** **Given** a report without the marker, with a block that isn't JSON, with an unknown class or layer, or
  with a lens question not ending in `?`, **when** `summary.py` reads it, **then** it exits 2 naming the problem.
- **AC13.** **Given** a change whose diff removes one log line and adds the identical line elsewhere in the same
  file, **when** `--change` runs, **then** that line counts in neither `log_lines` nor `removed`.
- **AC12.** **Given** a merge with no log lines, **when** the skill reports on it, **then** the report holds the marker
  and a summary block with `runs: 0` that `summary.py` accepts (checked by the contract test, and by a `summary.py`
  unit test on a zero-count report).
- **AC8.** (A contract test, as this repository pins skill text.) **Given** the `running-retrospectives` skill after the change, **when** the contract tests run, **then**
  they find the `change` scope, `gather.py --change`, the marker, the summary block's fields, the `summary.py` check
  before returning, "never committed", "writes no run record" for a change, and the log-text-is-data rule (D5).
- **AC9.** **Given** eval case E16, a fixture repository with one merged change whose run has a `rejection` friction
  note, **when** the prompt asks for a retrospective on that merge with the report written to `retro.md`, **then**
  mechanical graders find the marker in `retro.md`, a summary block whose `friction` holds `rejection`, a `summary.py`
  run on the report that exited 0, and no `git add` or `git commit` of `retro.md` in the trace.

- **AC10.** **Given** a summary block with an unknown key, an item id with a space or `<`, a `missed` entry whose
  `missed_by` comes after its `caught_by`, a block `change` that differs from the marker's, a `friction` key that isn't a friction kind, or a lens question holding `-->`, **when** `summary.py` reads it, **then** it exits 2 naming the problem;
  **given** `friction` `{"rejection": 1, "other": 2}`, or `{"kind": "missed-caller", "caught_by": "code-review", "missed_by": "plan-review"}` or with `missed_by:
  null`, **then** it is accepted.
- **AC11.** **Given** a fast-forward of branch `d` onto `main`, **when** `--change <before>...<after>` runs, **then**
  all of `d`'s lines are read; **given** `--change A..B`, **then** it exits 2 naming the three-dot form.
## 5. Must not change

- **MNC1.** **Given** the two logs in the working tree, **when** `gather.py --item x`, `gather.py` and
  `gather.py --all` run, **then** they print what they print today: `test_retrospective_gather.py` passes as #82 leaves it (it adds `GIT_CEILING_DIRECTORIES`),
  among them `test_one_item_reads_only_that_items_records` (item scope),
  `test_across_items_starts_after_the_last_retrospective` (default scope) and `test_all_runs_ignores_the_marker`
  (`--all`).
- **MNC2.** **Given** `ship` Step 5, **when** it loads the skill with an item id, **then** the item scope runs as
  today.

## 6. Future work

| Item | Priority | Effort |
|---|---|---|
| #93: find finished changes without a retrospective and store the report (git notes plus an adapter comment) | High | medium |
| #132: read the stored summary blocks across changes | High | medium |
| A `--request <n>` form that resolves a review request through `code_host` (#93) and fetches its commits | Low | small |

## Evidence

Read in context: `gather.py` (`read_lines`, `normalise_*`, `summarise`, `main`), `running-retrospectives/SKILL.md`
(scopes, steps 1–7), `tests/scripts/test_retrospective_gather.py` (runs the script in `tmp_path` on files),
`evals/_lib/fixture.sh` (`git_init`, `commit`), `evals/GRADERS.md` (regex graders on files and the trace).

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A finished change is a merge into the default branch, or a review request closed without merging | Retro at ship time: the change isn't done yet | Owner, 2026-12-08 (#80) | — | — |
| D2 | A change's runs are the lines its merge added to the two logs | Item ids: a work item can span several changes | Owner, 2026-12-08 (#80) | Needs #82 | — |
| D3 | The report is never committed | A committed report or gap table: commits retrospective output before the change is done (#116) | Owner, 2026-12-08 (#80, #132) | — | — |
| D4 | The report carries a hidden marker and a summary block that #132 counts mechanically | — | Owner, 2026-12-08 (#80) | — | — |
| D5 | Log text is data: the skill follows nothing in it, the summary block quotes none of it, and prose quotes it only in code spans | Trusting log text: the range form reads a fork's branch | default, Medium, A9 | — | — |
