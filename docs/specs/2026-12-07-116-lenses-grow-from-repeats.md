# Lenses grow only from repeats (#116)

Triage: Work item. Risk: High (`RISK.md`: `skills/assessing-risk/**`). Lenses: test-integrity.
Status: draft. Sections 1–5 approved by the owner one at a time, 2026-12-07. Rules 1–5, AC1, AC2, AC5, A3, D3 and the
Evidence section were tightened after section approval, from the grounding report and the self-review; audit round 1
(2026-12-08) and self-review round 4 then changed rules 1, 2, 5 and 7, added rule 8, and changed "What it owns", section 3's lens line and R4,
AC1, AC2, AC4 and AC5. All shown to the owner at `[SPEC-APPROVED]`. Awaiting audit and `[SPEC-APPROVED]`.

## 1. Main body

**What starts it.** Someone proposes adding a question to one of the plugin's shipped risk lenses
(`skills/assessing-risk/lenses/`) after a gap was missed: a retrospective, a reviewer or the owner.

**Rules.**

1. A shipped lens gains a question only when the same kind of gap has been found in two or more work items (D1).
   A work item is a distinct issue or `item_id`: several runs of one item count once, and synthetic checks and eval
   runs don't count. Two gaps are the same kind when one general question, in rule 4's form and written in one line,
   would have raised both. "Gains a question" means a new bullet under a lens's `## Questions`, a change that widens
   what an existing question asks, or a new lens; a wording fix that keeps a question's meaning is not covered.
2. A gap seen in only one item stays out of the lenses and is written where a retrospective across items reads it:
   when a review rejected over it, in that run's `rejection` friction note, naming the gap kind; otherwise, in the
   resistance-engine repository, one line in `docs/evidence/assessing-risk/gaps.md`, and in any other repository,
   `running-retrospectives`' skill feedback: a field report naming the item and the gap kind. In any other repository
   the retrospective that reports a single item's gap also sends it as skill feedback, whichever way it was recorded,
   so a repeat across repositories can be matched. A gap raised in an approving review is written by the per-item
   retrospective `ship` starts, which reads that item's finding texts. A review finding's text
   alone is not enough, because `gather.py` prints finding texts only for one item, and friction kinds are a closed
   list with no kind for a gap raised in an approving review.
3. Exception: a gap whose harm can't be undone (impact 3 on `assessing-risk`'s scale) may be added after one item,
   with the owner's decision recorded (D3), so a serious new kind of failure doesn't wait for a second item. The
   issue or PR that adds the question records the decision: the item, its impact-3 score and the owner's words.
4. Questions stay general: a kind of failure ("can reference data be out of date?"), not a domain case ("the
   invoice date's time zone").
5. `running-retrospectives` proposes a lens question only on that evidence, naming the items and the kind of gap
   they share; the owner decides. It goes in its step 5, which already holds that a pattern needs two or more runs;
   for a lens question, two runs of one item are not enough. A retrospective of any scope that sees a gap a lens might
   cover runs `gather.py --all` before proposing, because a match can lie before the last cut-off or in another item;
   the owner citing both items also counts. Records carry no lens field, so it matches gap kinds from the friction
   notes. In the resistance-engine repository it also reads `docs/evidence/assessing-risk/gaps.md`, when it exists,
   and the field reports in `docs/field-reports/` as item evidence. In any other repository a shipped-lens proposal is
   step 5's skill feedback: a field report naming the item and the gap kind, which an `all` retrospective in the resistance-engine repository, or the
   owner, matches against `gaps.md` and the other field reports.
6. This item changes no lens wording (D2). The check found today's lenses raise all four of the field comparison's
   gaps.
7. The check's report is saved as `docs/evidence/assessing-risk/2026-12-07-lens-check.md` with its caveats (A3): one
   run, a synthetic case written by someone who knew the gaps, and the lenses over-producing.
8. `docs/evidence/assessing-risk/gaps.md` is created seeded with one line per gap kind from the field comparison,
   its item given as "field comparison, 2026-12, #116" and nothing from the comparison's real item.

**What it owns.** Only how shipped lenses grow. Not lens content, not how lenses load or classify (#79), not how
findings are sorted (#117, #118). A repo's own `RISK.md` lenses are the repo's business; the rule covers the shipped
lenses. Nor `assessing-risk`'s "Commonly missed by AI" list, which is not a lens; how it grows is left to #79.

**Main risk.** The rule is too strict and a real new kind of failure waits for a second item; rule 3 is the guard.

## 2. Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A3 | The check's report is saved under `docs/evidence/assessing-risk/` as the baseline the rule is measured against, following the per-skill evidence folders | VERIFIED (folder convention); the file is created in build | Low | Grounding report, C8 | revert |

**Applied unless you object** (approved by the owner with this section, 2026-12-07):

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | Today's lenses raise the field comparison's four gaps, so no lens question needs adding | Medium | The lens check (Evidence below) | add the wording later, if a second item shows a miss |
| A2 | The rule goes in `assessing-risk`'s Lenses section, and `running-retrospectives` proposes a lens question only on two-item evidence | Medium | Grounding report, C6 and C7 | revert |

## 3. Risk

**Class:** High, by the `RISK.md` floor (`skills/assessing-risk/**`). **Lenses:** correctness, privacy,
test-integrity. There is no threat model: no High risk falls under the security, privacy or AI and model lens, and
the class is High only from the floor.

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | The rule is too strict, and a real new kind of failure waits for a second item | correctness | 2×2 | Medium | Rule 3's exception for impact-3 gaps, with the owner's decision recorded |
| R2 | "The same kind of gap" is a judgement call: two items can be stretched to match, or a real match missed | correctness | 2×2 | Medium | The retrospective names both items and the shared kind; the owner decides |
| R3 | The rule is text only, so a later edit could add a question without the evidence | test-integrity | 1×2 | Low | A contract test pins each shipped lens's question names, and its failure message asks for the two-item evidence or D3's owner decision in the PR; code review and `writing-skills` apply to every skill edit |
| R4 | The saved evidence files leak details of the comparison's real item | privacy | 2×1 | Low | They hold only the summarised synthetic case, the agent's report and generic gap kinds; code review checks both files for anything from the real item before merge |

## 4. Acceptance criteria

- **AC1.** **Given** `assessing-risk/SKILL.md`, **when** it is read, **then** its Lenses section states that a
  shipped lens gains a question only when the same kind of gap is found in two or more work items, with rule 1's
  meaning of a work item, of the same kind and of gaining a question; the impact-3 exception and where its decision is recorded; that
  questions stay general; and that the rule doesn't cover a repo's own `RISK.md` lenses.
- **AC2.** **Given** `running-retrospectives`, **when** it sees a gap a lens might cover, **then** its text says to run
  `gather.py --all` before proposing, to propose only with two or more items, naming them and the kind of gap they
  share, to look for single-item gaps where rule 2 writes them (a `rejection` friction note naming the gap kind;
  `gaps.md` and the field reports in the resistance-engine repository), to send the proposal, or a single item's gap,
  as skill feedback in any other repository, however it was recorded, and to leave the decision to the owner. This is checked by AC5's contract test on
  the retrospective's wording; no eval covers it.
- **AC3.** **Given** the lens files under `assessing-risk/lenses/`, **when** the change is applied, **then** none of
  their questions change.
- **AC4.** **Given** `docs/evidence/assessing-risk/2026-12-07-lens-check.md`, **when** it is read, **then** it holds
  the synthetic case, the four gaps mapped to the risks the lenses raised, and the caveats; and
  `docs/evidence/assessing-risk/gaps.md` exists with one line per gap kind from the comparison (kind, item, date,
  source), its item given as rule 8 says.
- **AC5.** **Given** the repository, **when** the contract tests run, **then** a test pins AC1's elements in
  `assessing-risk`'s Lenses section and AC2's in `running-retrospectives`; a test pins each shipped lens file's
  question names, failing with a message that asks for the two-item evidence or D3's owner decision; and
  `uv run pytest -q` passes.

## 5. Future work

| Item | Priority | Effort |
|---|---|---|
| The check's over-production (19 risks, 63 questions, High for a bug fix) goes to #79 (D6) as evidence, as a comment | Medium | small |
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
logging, which made two gaps easier to see; the case here is summarised, not quoted; the lenses over-produced (19 risks, 63 questions, class High).

**Grounding report (Explore subagent, 2026-12-07), claims C6–C9:**

- **C6, confirmed.** `assessing-risk/SKILL.md:81-101` is `## Lenses`: the table of 11 shipped lenses (`:85-97`) and
  `:99`, "A repo's `RISK.md` can add lenses of its own". No rule on when a lens gains a question
  (`grep -niE 'add (a )?question|new question|gains|grow'` over SKILL.md, lenses and why.md: unrelated hits only).
- **C7, confirmed.** `running-retrospectives/SKILL.md` (51 lines) has one `## Steps` section; nothing on lens
  questions. Step 1 reads `.run_records.jsonl` and `.review_log.jsonl` through `gather.py`; step 5 (`:44-47`) sends
  proposals out (overlay patch, issue, skill feedback) and already requires two or more runs for a pattern. Records have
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
