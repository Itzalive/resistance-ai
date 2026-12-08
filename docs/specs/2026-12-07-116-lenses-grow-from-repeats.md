# Lenses grow only from repeats (#116)

**Superseded, 2026-12-08:** #116 closed in favour of #132 (owner). Kept for its record: the rule, the lens-check evidence and the audit findings. Amendment D10–D12 was never approved, and none of this plan will be executed.

Triage: Work item. Risk: High (`RISK.md`: `skills/assessing-risk/**`). Lenses: correctness, privacy, test-integrity, security, data-integrity, agent-actions.
Status: approved; amendment D6–D9 signed off by the owner, 2026-12-08; amendment D10–D12 awaiting the owner's sign-off. `[SPEC-APPROVED]` by the owner, 2026-12-08, after the changes listed here were shown. Sections 1–5 approved by the owner one at a time, 2026-12-07. Rules 1–5, AC1, AC2, AC5, A3, D3 and
the Evidence section were tightened after section approval, from the grounding report and the self-review. Audit
rounds 1 and 2 (2026-12-08) found that single-item gaps had no place a retrospective across items could read; the
owner chose to fix the writers rather than narrow the rule (D4), and to keep the commit step independent of where
the retrospective runs, so #93 can move it (D5, 2026-12-08). Rules 1, 2, 5, 7 and 8, "What it owns", section 3 and
section 4 changed with it, and rule 9, R5, R6, AC6, AC7, D4 and D5
were added. Amended 2026-12-08 before planning, at the owner's choice on four questions the audit left open: rules 2,
8 and 9, AC2, AC4, AC6 and AC7 and the future-work row changed, and R7 and D6–D9 were added; A2, AC5 and "What it owns" name the new writers.
Amended again 2026-12-08 at the plan stage, for three High risks the plan's register found: the owner chose D10 and
D11, and the amendment audit's round 1 led to D12 and R11. Rules 2, 5 and 9, section 3, D5, R6, AC2, AC5, AC6 and AC7
changed, and R8–R11 and D10–D12 were added.

## 1. Main body

**What starts it.** Someone proposes adding a question to one of the plugin's shipped risk lenses
(`skills/assessing-risk/lenses/`) after a gap was missed: a retrospective, a reviewer or the owner.

**Rules.**

1. A shipped lens gains a question only when the same kind of gap has been found in two or more work items (D1).
   A work item is a distinct issue or `item_id`: several runs of one item count once, and synthetic checks and eval
   runs don't count. Two gaps are the same kind when one general question, in rule 4's form and written in one line,
   would have raised both. "Gains a question" means a new bullet under a lens's `## Questions`, a change that widens
   what an existing question asks, or a new lens; a wording fix that keeps a question's meaning is not covered.
2. A **lens gap** is a finding, in a review or after one, that a question in a shipped lens would have raised before
   the stage where it was found, and that the item's risk register did not raise. A finding of kind `wording` or
   `slip`, or one the register raised and the work then ignored, is not a lens gap. A finding of the author's own
   self-review counts like any other review's (D9). The definition lives in
   `assessing-risk`'s Lenses section; the other skills cite it. A lens gap seen in only one item stays out of the
   lenses and is recorded where a retrospective across items reads it (D4):
   - **A review or audit rejected over it:** the run record's `rejection` friction note names the gap kind, in rule
     1's one-line form. `recording-runs`' friction table and `ship`'s step 1b say so.
   - **Any other review raised it** (one that didn't reject over it, the author's self-review included): the per-item
     retrospective that reviews the item records it (today `ship`'s step 5), which reads that item's finding texts.
   - **It was found after the item shipped:** the owner, or a retrospective run on that item's id, records it.

   `running-retrospectives`' step 6 one-line report ("no friction and no finding beyond self-review") applies only
   when no self-review finding is a lens gap either: it checks the self-review finding texts before reporting nothing.

   In every case, record it as follows (for a rejection, the per-item retrospective appends the row besides the note, D7):
   where `docs/evidence/assessing-risk/gaps.md` exists (the resistance-engine repository), append one row through
   `gaps.py append` (rule 9); elsewhere, draft skill feedback, a field report that names the item only by a neutral
   reference and the gap kind only as one general question (D11). A neutral reference is a label the sender picks,
   the same for that item every time, naming no repository, organisation, client, company, person or domain; the
   report quotes no finding text, file path or item title, only the reference, the general question and counts. A
   review finding's text alone is not enough: `gather.py` prints finding texts only for one item.
3. Exception: a gap whose harm can't be undone (impact 3 on `assessing-risk`'s scale) may be added after one item,
   with the owner's decision recorded (D3), so a serious new kind of failure doesn't wait for a second item. The
   issue or PR that adds the question records the decision: the item, its impact-3 score and the owner's words.
4. Questions stay general: a kind of failure ("can reference data be out of date?"), not a domain case ("the
   invoice date's time zone").
5. `running-retrospectives` proposes a lens question only on that evidence, naming the items and the kind of gap
   they share; the owner decides. It goes in its step 5, which already holds that a pattern needs two or more runs;
   for a lens question, two runs of one item are not enough. A retrospective of any scope that sees a lens gap runs
   `gather.py --all` before proposing, because a match can lie before the last cut-off or in another item; the owner
   citing both items also counts. It matches gap kinds from the `rejection` friction notes and, in the
   resistance-engine repository, from `gaps.md`'s rows and the field reports in `docs/field-reports/`. In any other
   repository a lens proposal, and any lens gap of one item however it was recorded, goes out as skill feedback, naming
   items as rule 2 says, so the resistance-engine repository can match repeats across repositories.
6. This item changes no lens wording (D2). The check found today's lenses raise all four of the field comparison's
   gaps.
7. The check's report is saved as `docs/evidence/assessing-risk/2026-12-07-lens-check.md` with its caveats (A3): one
   run, a synthetic case written by someone who knew the gaps, and the lenses over-producing.
8. `docs/evidence/assessing-risk/gaps.md` is created as a Markdown table with the columns `kind | item | date |
   source`, seeded with one row per gap kind from the field comparison, its item given as "field comparison, 2026-12,
   #116" and nothing from the comparison's real item. The repository's `.gitattributes` marks it `merge=union`, so
   rows appended on two branches merge without a conflict in a local merge; row order carries no meaning (D8). A line
   above the table says: on a merge conflict in this file, keep both sides' rows.
9. `running-retrospectives` still proposes and never applies, with one exception: it may append rows to `gaps.md`
   through `scripts/gaps.py append` (granted in its `allowed-tools`), only when that file exists. No field's text goes
   on a shell command line (D12): the retrospective writes the row's four fields as a JSON object to a file with its
   file-writing tool and runs `gaps.py append --from <that file>`. The script takes no other input and no target path:
   it writes only `docs/evidence/assessing-risk/gaps.md` under the repository root. It appends one row per call in rule
   8's format and prints the row it appended; it refuses when `gaps.md` is missing, the JSON lacks a field or has any
   other key, a field is empty or longer than 200 characters, or a field holds `|`, `\n` or `\r` (D6); and it edits
   nothing else. The retrospective reports each printed row. An appended row's `item` is the work item's `item_id`,
   as in the run records. Whoever runs the retrospective commits the rows with its output; rule 9
   doesn't tie that to `ship` (D5). `ship`'s step 5 skips only when none of the item's run records has a friction note
   and none of the item's `.review_log.jsonl` entries, from any run and any layer, has a finding other than `wording`
   or `slip` (D9); it reads those entries across runs, not only Step 1b's record.
   When `ship`'s step 5 runs it: for Options 2 and 3, step 5 commits the rows on the feature branch before cleanup
   and pushes them when that branch has a PR; for Option 1, it commits them on the base branch as their own commit
   and names that commit in its final message; for Option 4 (discard), step 5 restores the file (`git checkout HEAD --
   docs/evidence/assessing-risk/gaps.md`) only when `git diff HEAD -- docs/evidence/assessing-risk/gaps.md` adds
   exactly the rows the retrospective reported and removes none; otherwise it leaves the file. Either way it reports
   the rows for the owner to decide, and the report is what keeps them (D10). Step 5's "It applies nothing" names
   this exception.

**What it owns.** Only how shipped lenses grow. Not lens content, not how lenses load or classify (#79), not how
findings are sorted (#117, #118). A repo's own `RISK.md` lenses are the repo's business; the rule covers the shipped
lenses. Nor `assessing-risk`'s "Commonly missed by AI" list, which is not a lens; how it grows is left to #79. It
changes the writers and the reader of
single-item lens gaps: `recording-runs`' friction table, `ship`'s steps 1b and 5, and `running-retrospectives`
(steps 5 and 6). Moving
the retrospective out of `ship` is #93's; that job commits the rows on its own field-report branch.

**Main risk.** The rule is too strict and a real new kind of failure waits for a second item; rule 3 is the guard.

## 2. Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A3 | The check's report is saved under `docs/evidence/assessing-risk/` as the baseline the rule is measured against, following the per-skill evidence folders | VERIFIED (folder convention); the file is created in build | Low | Grounding report, C8 | revert |

**Applied unless you object** (approved by the owner with this section, 2026-12-07):

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | Today's lenses raise the field comparison's four gaps, so no lens question needs adding | Medium | The lens check (Evidence below) | add the wording later, if a second item shows a miss |
| A2 | The rule goes in `assessing-risk`'s Lenses section, and `running-retrospectives` proposes a lens question only on two-item evidence; since D4 the writers change too: `recording-runs`' friction table, `ship`'s steps 1b and 5, `running-retrospectives`' step 6 and the new `running-retrospectives/scripts/gaps.py` | Medium | Grounding report, C6 and C7 | revert |

## 3. Risk

**Class:** High, by the `RISK.md` floor (`skills/assessing-risk/**`) and by R8–R11's scores. **Lenses:**
correctness, privacy, test-integrity, and from the plan-stage register security, data-integrity and agent-actions.

Threat model. The source is untrusted: a gap kind is a model's summary of review findings, and those reviews read PR
text, issue text and repository files that outside contributors to a public repository write, so the text can carry
an injection. It flows to two places. (1) A command the retrospective runs: if it reached a shell command line it
could run any command, which hits integrity, confidentiality and availability alike (R8). D12 keeps it off the
command line: it travels in a JSON file written by the file-writing tool, and `gaps.py` takes no path. (2) A stored
row that later retrospectives read back when matching repeats, a stored-injection path that could steer a lens
proposal (R11). Controls: a 200-character cap per field and the `|`, `\n` and `\r` refusals (D6) keep each row one
short table line; rows are read as data; and the owner decides every lens proposal. Skill feedback from other
repositories is a third outflow, covered by R9.

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The rule is too strict, and a real new kind of failure waits for a second item | correctness | 2×2 | Medium | Rule 3's exception for impact-3 gaps, with the owner's decision recorded |
| R2 | "The same kind of gap" is a judgement call: two items can be stretched to match, or a real match missed | correctness | 2×2 | Medium | The retrospective names both items and the shared kind; the owner decides |
| R3 | The rule is text only, so a later edit could add a question without the evidence | test-integrity | 1×2 | Low | A contract test pins each shipped lens's question names, and its failure message asks for the two-item evidence or D3's owner decision in the PR; code review and `writing-skills` apply to every skill edit |
| R4 | The saved evidence files leak details of the comparison's real item | privacy | 2×1 | Low | They hold only the summarised synthetic case, the agent's report and generic gap kinds; code review checks both files for anything from the real item before merge |
| R5 | The retrospective's write exception grows into a general write path | test-integrity | 1×2 | Low | Rule 9 limits it to one script that appends to an existing `gaps.md`; a script test pins the refusals and a contract test pins "never applies" with the single exception |
| R6 | A `gaps.md` commit lands on the base branch unreviewed (Option 1) | test-integrity | 1×1 | Low | The commit holds evidence rows only, `ship` names it in its final message, and a discard restores the file when its diff is only the reported rows, otherwise leaves and reports them (D10) |
| R7 | A union merge keeps both copies of a row two branches appended alike, or interleaves rows | correctness | 1×1 | Low | Rule 1 counts work items, not rows, so a duplicate row counts once; row order carries no meaning (D8). GitHub's merge may ignore `merge=union` (UNVERIFIED); `gaps.md` says above its table to keep both sides' rows on a conflict |
| R8 | Model-written gap text reaches a shell command line and is run as a command or cut short | security | 3×2 | High | D12: the fields go in a JSON file written by the file-writing tool, never on the command line; `gaps.py` reads only `--from` and writes only `gaps.md`; AC2's contract test pins the command, AC7's script tests the refusals |
| R9 | Skill feedback from another repository publishes a private item's id, title or details in this public repository | privacy | 3×2 | High | D11: feedback carries only a neutral reference, the general question and counts; a contract test pins the wording; code review checks a field report for client or domain detail before merge, as R4 does for the evidence files |
| R10 | A discard's revert throws away uncommitted rows another run left in `gaps.md` | data-integrity | 3×2 | High | D10: restore from HEAD only when `git diff HEAD` adds exactly the reported rows and removes none; otherwise leave the file and report. A run that appends between the check and the restore is accepted: one owner runs `ship` at a time |
| R11 | A stored row carries injected text that steers a later retrospective's matching or lens proposal | agent-actions | 2×2 | Medium | The 200-character cap and D6's refusals keep a row one short line; rows are read as data; the owner decides every proposal (rule 5) |

## 4. Acceptance criteria

- **AC1.** **Given** `assessing-risk/SKILL.md`, **when** it is read, **then** its Lenses section states that a
  shipped lens gains a question only when the same kind of gap is found in two or more work items, with rule 1's
  meaning of a work item, of the same kind and of gaining a question; rule 2's definition of a lens gap; the impact-3
  exception and where its decision is recorded; that
  questions stay general; and that the rule doesn't cover a repo's own `RISK.md` lenses.
- **AC2.** **Given** `running-retrospectives`, **when** it meets a lens gap, **then** its text cites
  `assessing-risk`'s
  definition of a lens gap, says to run `gather.py --all` before proposing a lens question, to propose only with two
  or more
  items, naming them and the kind of gap they share, to match from `rejection` friction notes and, in the
  resistance-engine repository, `gaps.md` and the field reports, to record a single item's gap as rule 2 says
  (`gaps.py append` where `gaps.md` exists, skill feedback otherwise; for a gap a review rejected over as well as for
  one any other review raised, the author's self-review included; when run on one item's id, for a gap found after
  it shipped too), to check self-review finding texts for lens gaps before step 6's one-line report, to send any single item's lens gap, and any lens proposal, as skill
  feedback in another repository, carrying only rule 2's neutral reference, the general question and counts; to
  pass a row's fields to `gaps.py` in a JSON file written with the file-writing tool and `--from`, never on the
  command line; to report each row `gaps.py` printed; and to leave the decision to the owner; and it still says it never applies, except
  for rule 9. Checked by AC5's contract test; no eval covers it.
- **AC3.** **Given** the lens files under `assessing-risk/lenses/`, **when** the change is applied, **then** none of
  their questions change.
- **AC4.** **Given** `docs/evidence/assessing-risk/2026-12-07-lens-check.md`, **when** it is read, **then** it holds
  the synthetic case, the four gaps mapped to the risks the lenses raised, and the caveats; and
  `docs/evidence/assessing-risk/gaps.md` exists in rule 8's table format with one row per gap kind from the
  comparison, its item given as rule 8 says; and `.gitattributes` holds
  `docs/evidence/assessing-risk/gaps.md merge=union`, and `gaps.md` says above its table to keep both sides' rows on a
  merge conflict.
- **AC5.** **Given** the repository, **when** the contract tests run, **then** a test pins AC1's elements in
  `assessing-risk`'s Lenses section and AC2's in `running-retrospectives`; a test pins each shipped lens file's
  question names, failing with a message that asks for the two-item evidence or D3's owner decision; a test pins AC4's
  files, the `.gitattributes` line and `gaps.md`'s conflict line; a test pins AC2's `--from` command and the absence of
  field text on its command line; a test pins AC6 in full, step 5's skip condition included, and rule 9's commit step in `tests/scripts/test_run_record_contract.py`; and
  `uv run pytest -q` passes.
- **AC6.** **Given** `recording-runs`' friction-kind table and `ship`'s step 1b, **when** they are read, **then** both
  say, citing `assessing-risk`'s definition, that a `rejection` note names the gap kind in one line when the
  rejection was over a lens gap; and `ship`'s step 5 states rule 9's commit step for each option and names the
  `gaps.md` exception next to "It applies nothing"; for Option 4, it restores `gaps.md` from HEAD only when
  `git diff HEAD` on it adds exactly the reported rows and removes none, otherwise it leaves the file, and either way
  it reports the rows; and step 5 skips only when none of the item's run records has a friction note and none of the item's review
  entries, from any run and any layer, has a finding other than `wording` or `slip`, reading them across runs.
- **AC7.** **Given** `running-retrospectives/scripts/gaps.py`, **when** its tests run, **then** `append --from` a JSON file with
  kind, item, date and source adds exactly one row in rule 8's format to `gaps.md` under the repository root, prints
  that row, and changes nothing else; it exits non-zero and writes nothing when `gaps.md` is missing, the JSON lacks
  a field or has another key, any field is empty or over 200 characters, any field holds `|`, `\n` or `\r`, or it is
  given any other option such as a target path; a field holding `'`, `"`, `$` or a backtick is stored as given; the
  appended row's `item` is the `item_id` given; and the skill's `allowed-tools` grants it.

## 5. Future work

| Item | Priority | Effort |
|---|---|---|
| The check's over-production (19 risks, 63 questions, High for a bug fix) goes to #79 (#47 step 10 D6) as evidence, as a comment | Medium | small |
| If a second item shows side effects before a later failure, widen data-integrity's "Atomicity" question: the strongest candidate under the rule | Low | small |

## Evidence

**The lens check (2026-12-07).** A fresh Opus agent, given only `assessing-risk/SKILL.md` and the lens files,
assessed a synthetic batch-ingestion change, written for the check: incoming values are validated against a range set
in an operator-editable config; each item in a batch is checked in a loop, with a warning logged per item; the batch
is stored only if every item passes; a nightly job recomputes a derived figure from stored values and the config; two
integration tests wait a fixed time and assert that no derived record appears. It was not told what to look for.

| The comparison's gap | Raised as | Lens |
|---|---|---|
| Input outside its valid range | R11, Q19 (a value above the configured range) | correctness, Boundaries |
| Stale or foreign reference data | R7, Q23–24 (config edited between batches; the nightly job applies today's value to history) | data-integrity; correctness, Assumed state |
| Side effect before a later item fails | R16, Q31 (warnings logged for items of a batch later rejected) | correctness |
| A "nothing happened" test with no positive control | R4 (integration tests pass even if the bad batch is stored) | test-integrity |

Caveats: one run; the case was written by someone who knew the gaps, and it stated the config edits and the per-item
logging, which made two gaps easier to see; the case here is summarised, not quoted; the lenses over-produced (19
risks, 63 questions, class High).

**Grounding report (Explore subagent, 2026-12-07), claims C6–C9:**

- **C6, confirmed.** `assessing-risk/SKILL.md:81-101` is `## Lenses`: the table of 11 shipped lenses (`:85-97`) and
  `:99`, "A repo's `RISK.md` can add lenses of its own". No rule on when a lens gains a question
  (`grep -niE 'add (a )?question|new question|gains|grow'` over SKILL.md, lenses and why.md: unrelated hits only).
- **C7, confirmed.** `running-retrospectives/SKILL.md` (51 lines) has one `## Steps` section; nothing on lens
  questions. Step 1 reads `.run_records.jsonl` and `.review_log.jsonl` through `gather.py`; step 5 (`:44-47`) sends
  proposals out (overlay patch, issue, skill feedback) and already requires two or more runs for a pattern. Records
  have
  no lens field.
- **C8, confirmed.** `docs/evidence/` holds per-skill folders (`writing-plans/`, `specifying-work-items/`, …);
  `docs/evidence/assessing-risk/` doesn't exist yet.
- **C9.** `assessing-risk/SKILL.md` is pinned by `tests/scripts/test_assessing_risk_contract.py` (the home for AC5's
  rule test); `running-retrospectives/SKILL.md` by `tests/scripts/test_run_record_contract.py:49-60, 99-108`.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A shipped lens gains a question only when the same kind of gap is found in two or more work items | A question per item's gap: the lenses grow without bound and drift toward domain cases | Owner, 2026-12-07 | A proposal with one item's evidence is recorded, not added | — |
| D2 | This item changes no lens wording | The three tweaks #116 listed: the lens check found no miss, and adding them would break D1 | Owner (Q1), 2026-12-07 | — | #116's "Change if still missed" column |
| D3 | An impact-3 gap may be added after one item, with the owner's decision recorded | No exception: a serious new kind of failure would wait for a second item | Owner, 2026-12-07 (proposed as a Medium default, approved with section 1) | Impact 3 (harm a revert can't undo) is the threshold | — |
| D4 | Single-item lens gaps are recorded by the writers: a `rejection` note names the gap kind, and the per-item retrospective appends to `gaps.md` through a script (rule 9) | Narrow the rule so the retrospective only proposes and the owner commits: simpler, but the record depends on someone acting on the report | Owner, 2026-12-08 | The retrospective's "never applies" gains one exception, limited to appending to an existing `gaps.md` | — |
| D5 | Whoever runs the retrospective commits the `gaps.md` rows; `ship`'s step 5 does so per option, and a discard keeps no appended rows (discard part refined by D10) | Commit only in `ship`'s step 5: it would land unreviewed on the base branch after a merge or discard, miss gaps found after ship, and fight #93's scheduled job | Owner, 2026-12-08 | — | — |
| D6 | `gaps.py append` refuses a field holding `\|`, `\n` or `\r`, as it refuses an empty one | Escape them: always appends, but the stored text differs from what was passed | Owner, 2026-12-08 | A field with `\|`, `\n` or `\r`: exit non-zero, nothing written | — |
| D7 | A gap a review rejected over also gets a `gaps.md` row, besides the `rejection` note | The note alone: two places to match from in this repository | Owner, 2026-12-08 | A note and a row for one item count as one item (rule 1) | Refines D4's rejection case |
| D8 | `.gitattributes` marks `gaps.md` `merge=union` | The logs' manual rule (default branch's lines first): conflicts still stop the merge | Owner, 2026-12-08 | A duplicated row counts once (R7); GitHub's merge may ignore it (UNVERIFIED), so `gaps.md` says to keep both sides' rows on a conflict | — |
| D9 | A lens gap the author's own self-review found is recorded like any other review's | Record only independent reviews and later finds: less noise, but misses gaps the self-review caught late | Owner, 2026-12-08 | `ship`'s step 5 runs unless no run record of the item has friction and no review entry of the item, from any run, has a finding other than `wording` or `slip`; it will rarely skip, so the retrospective runs on most `ship`s; a run whose only findings are `wording` or `slip`, with no friction, now skips even when an independent review found them | — |
| D10 | On a discard (Option 4), step 5 restores `gaps.md` from HEAD only when `git diff HEAD` on it adds exactly the rows the retrospective reported and removes none; otherwise it leaves the file; either way it reports the rows | Revert the whole file: loses uncommitted rows of another run. Append nothing on a discard: the rows would survive only in the report, as they do here | Owner, 2026-12-08 (plan-stage R3) | The diff has other changes: the file is left and the rows reported | D5's discard part; rule 9's Option 4 wording |
| D11 | Skill feedback names an item only by a neutral reference (a label the sender picks, the same for that item every time, naming no repository, organisation, client, company, person or domain) and carries only that, the gap kind as one general question and counts | Name the item as it is: a private repository's id or title would be published here | Owner, 2026-12-08 (plan-stage R4); form of the reference from audit round 1 | Two repositories may pick the same label; the owner tells them apart by the report they came in | Rule 2's "naming the item" |
| D12 | A row's fields reach `gaps.py` in a JSON file written with the file-writing tool (`append --from`), never on a shell command line; fields are capped at 200 characters | Single-quote each value and write `'` as `'\''`: one slip runs the rest as shell. JSON on stdin through a heredoc: a value can end the heredoc | Author, from the amendment audit's round 1 on R8; awaiting the owner's sign-off | A run without a file-writing tool can't append; it drafts skill feedback instead | D6 still holds, for the table |
