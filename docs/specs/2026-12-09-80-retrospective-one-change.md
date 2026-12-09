# Retrospective on one finished change (#80)

Triage: Work item. Risk: Medium. Lenses: correctness, test-integrity.
Status: draft, written in one pass (Medium). Depends on #82 (the logs are committed with the work).

## 1. Main body

**What starts it.** A person, a schedule or #93's routine runs `running-retrospectives` with a **finished change** as
its argument: `change <rev>`. A finished change is one that merged into the default branch, or a review request
(PR/MR) closed without merging (D1). Whether a schedule or a person starts it makes no difference. A change that isn't
finished gets no retrospective: until it merges or closes, nobody knows it is done.

**What it reads: the change's own log lines** (D2). With the logs committed with the work (#82), a change's runs are
the lines the change added to `.review_log.jsonl` and `.run_records.jsonl`. `gather.py --change <spec>` reads them
from git:

- `--change <rev>` (a merge commit, a squash commit or a single commit): the lines added by `git diff <rev>^1 <rev>`,
  its diff against its first parent. A root commit is diffed against the empty tree.
- `--change <base>...<head>` (a review request closed without merging, where the code host gives its base and head):
  the lines added by `git diff <base>...<head>`, from the merge base to the head.
- Only `+` lines count, read with the same normalisation as the other scopes (older names, malformed lines skipped
  and counted). A removed log line is counted under `removed` and never read: the logs are append-only, so one
  removed is worth seeing.
- The output is the item scope's shape (counts, friction notes, the records whole) plus `change` (the spec given and
  the two revisions it resolved to), `items` (the item ids in the added lines) and `log_lines` (the number added).
  `log_lines: 0` is a change with no log lines: docs only, or `ship` was skipped (#93 records it).
- It exits 2 with one line when the revision doesn't resolve, when `--change` is combined with `--item` or `--all`,
  and when `run_logs` is `main-checkout`: then the logs aren't in the change's commits, which the message says (#82
  rule 7).

The skill may also run `gather.py --all` to say a kind of friction recurred elsewhere ("this recurred, see change N").
It counts the change from the change's lines only.

**What it writes: a report, never committed** (D3). The report is what the skill returns: to the person who ran it,
or to #93's routine, which stores it (#93 decides where). It writes no file in the repository, commits nothing, and
writes no run record: the stored report is the record that it ran (A6). Proposals that need a change go to the owner,
as the other scopes do.

The report keeps today's order (scope and counts, friction by class, proposals, anything unclassified) and adds two
hidden parts, so a script can find and count it (D4):

1. **The marker,** its first line: `<!-- resistance-engine:retrospective change=<change> -->`, where `<change>` is
   the full merge commit id, or `<base>...<head>` as full ids.
2. **The summary block,** its last part: an HTML comment that opens with
   `<!-- resistance-engine:retrospective-summary` on its own line, holds one JSON object, and closes with `-->` on its
   own line. The object has:

   | Field | Shape | What it holds |
   |---|---|---|
   | `version` | `1` | The block's format |
   | `change` | string | As in the marker |
   | `items` | list of strings | `items` from `gather.py` |
   | `runs` | integer ≥ 0 | Run records in the change (`counts.runs`) |
   | `friction` | `{kind: count}` | `counts.friction`, copied |
   | `classes` | `{class: count}` | Friction notes by class: `environmental`, `logical`, `ambiguity`, `procedural`, `unclassified` |
   | `missed` | list of `{kind, caught_by, missed_by}` | One per finding a later layer caught: its kind, the layer that caught it, and the earliest layer that should have (`null` when none should) |
   | `lens_gaps` | list of `{lens, question}` | One per risk a loaded lens should have raised and didn't: the lens, and one general question ending in `?` that names no repository, path, person or domain |

   Layers are the run-record layers (`self-review`, `spec-audit`, `plan-review`, `checkpoint`, `code-review`,
   `survivability`), plus `after-ship` for `caught_by`. Kinds are the review-log kinds. Empty values are `{}` or `[]`.

**Checking the report.** A new script, `running-retrospectives/scripts/summary.py <file>|-`, finds the marker and the
summary block in a report, checks the block against the table above, and prints the parsed block as JSON (exit 0),
or one line per problem (exit 2). The skill runs it on its own report before returning it and fixes what it names.
#132 uses it to read stored reports.

**What it owns.** Reading one change and writing its report. Not finding the changes that need one or storing the
report (#93), and not the patterns across reports (#132). The item scope (`--item`, `ship` Step 5), the scope since
the last retrospective and `--all` are unchanged.

**Main risks.** A change whose diff misreads the logs (a squash merge, a rebase merge, a union merge that reordered
lines) gives the wrong runs (R1). A summary block a script can't parse makes #132 miss the change (R2).

## 2. Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | `gather.py` reads only the working tree today: `--runs`/`--log` files, `--item`, `--all` and the default scope | VERIFIED | Low | `gather.py` `main` | revert |
| A2 | A merge commit's diff against its first parent holds exactly the lines its branch added to an append-only file, whatever order union merges put them in: lines already on the default branch are context, not additions | VERIFIED | Low | git diff semantics; AC2's test | revert |
| A3 | A squash commit is a single commit whose first-parent diff is the change; a rebase merge has no merge commit and is read with the range form `<base>...<head>` | VERIFIED | Low | git semantics | revert |

**Applied unless you object:**

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A4 | The change argument has two forms, a revision and `<base>...<head>`; resolving a review request number to its base and head is the skill's job through the configured host, not the script's (no host assumed in `gather.py`) | UNVERIFIED | Medium | #93 "without assuming GitHub" | add a `--request` option later |
| A5 | The summary block is an HTML comment holding JSON, hidden when the report is rendered as Markdown (a review-request or tracker comment) and parsed by `summary.py` | UNVERIFIED | Medium | none | change `summary.py` and the skill's step together |
| A6 | A change retrospective writes no run record. It would otherwise commit to the default branch (#82 rule 4), and the stored report already shows it ran | UNVERIFIED | Medium | #82 spec rule 4 | write a record with `item_id` `change:<id>` |
| A7 | `missed_by` names one layer, the earliest that should have caught the finding, so #132 counts one miss per finding | UNVERIFIED | Medium | `running-retrospectives` step 3 ("the layer that should have caught it first") | make it a list |
| A8 | `lens_gaps` questions are checked by `summary.py` only for shape (a lens name from `assessing-risk`'s table or a `RISK.md` lens, a question ending in `?`, at most 200 characters); whether a question is general is the model's call, which #132 reviews | UNVERIFIED | Medium | none | tighten the check |

## 3. Risk

**Class:** Medium. No `RISK.md` path (`skills/running-retrospectives/**` and `evals/**` aren't listed), no floor: the
change reads the logs and writes nothing to them. **Lenses:** correctness (diff reading, scope rules), test-integrity
(new tests and eval).

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The diff reads the wrong lines: a reordered union merge, a squash or rebase merge, a change that touched one log only | correctness | 2×2 | Medium | AC1–AC5 on real git fixtures |
| R2 | A summary block the script can't parse, or one a model fills inconsistently (`friction` not copied from `gather.py`) | correctness | 2×2 | Medium | `summary.py` run on every report (step), AC6–AC8; the eval's graders |
| R3 | A lens-gap question names the repository or its domain and leaks into skill feedback | privacy | 2×2 | Medium | The skill's wording rule; #132 re-checks before any proposal leaves the repository |
| R4 | The eval's graders pass a report with no real analysis | test-integrity | 1×2 | Low | Graders check structure only, as #80 asks; the friction note in the fixture must appear in `friction` |

## 4. Acceptance criteria

- **AC1.** **Given** a repository where branch `b` appended one review entry and one run record and was merged with
  `--no-ff`, **when** `gather.py --change <merge>` runs, **then** it prints `log_lines: 2`, `items: ["b-item"]`, the
  run and the review whole, and the counts of those two lines only.
- **AC2.** **Given** the default branch also appended lines after `b` split off, and the merge used `merge=union`,
  **when** `--change <merge>` runs, **then** only `b`'s lines are read.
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
- **AC8.** **Given** the `running-retrospectives` skill after the change, **when** the contract tests run, **then**
  they find the `change` scope, `gather.py --change`, the marker, the summary block's fields, the `summary.py` check
  before returning, "never committed", and "writes no run record" for a change.
- **AC9.** **Given** eval case E16, a fixture repository with one merged change whose run has a `rejection` friction
  note, **when** the skill runs on that merge and writes its report to `retro.md`, **then** mechanical graders find
  the marker in `retro.md`, a summary block whose `friction` holds `rejection`, and a `summary.py` run on the report
  that exited 0.

## 5. Must not change

- **MNC1.** **Given** the two logs in the working tree, **when** `gather.py --item x`, `gather.py` and
  `gather.py --all` run, **then** they print what they print today (`test_retrospective_gather.py` passes unchanged).
- **MNC2.** **Given** `ship` Step 5, **when** it loads the skill with an item id, **then** the item scope runs as
  today.

## 6. Future work

| Item | Priority | Effort |
|---|---|---|
| #93: find finished changes without a retrospective and store the report (git notes plus an adapter comment) | High | medium |
| #132: read the stored summary blocks across changes | High | medium |
| A `--request <n>` form once a host adapter exists | Low | small |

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
