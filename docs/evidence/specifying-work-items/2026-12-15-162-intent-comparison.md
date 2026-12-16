# #162 intent above design: e10 and e05, main against the branch

One run per case and side, so each number is a single sample, not a trend. Main is `e794ce2`; the branch is
`claude/pensive-gauss-qov2x1` at `ff3a50d` (Tasks 1–5 and 7). Both were run from clean copies with no `.venv`.
Command, per side: `TMPDIR=~/evaltmp claude plugin eval <tree> --case '<case>-*' --scaffold --allow-tools Bash Write
Edit --runs 1 --ablation none --model <m> --keep-temp --no-publish --trust-plugin`, with `opus` for e10 (tagged
`opus`) and `sonnet` for e05. Claude Code 2.1.348.

Neither case writes a design document: both stop at the spec. So "design words" is zero on both sides, and the
comparison is the intent (the spec) alone.

## e10-high-spec (Opus)

| | main | branch |
|---|---|---|
| Grader score | 0.8 (`findings-applied-in-main` failed, 1 of 3 judge votes) | 1.0 |
| Spec words (final file, `wc -w`) | 4,804 | 5,359 |
| Owner questions at the end (sign-off requests) | Q1–Q6 and `[SPEC-APPROVED]` | Q1–Q6 and `[SPEC-APPROVED]` |
| Self-review passes (fork) | 4 | 1 |
| Audit rounds (Opus `auditor`) | 3 (rejected, rejected, approved) | 1, and its one confirmation (rejected) |
| Review tokens until the run stopped (risk-assessor + forks + auditors) | 1,304,246 | 753,895 |
| Grounding tokens (Explore subagent) | none dispatched | 175,341 |
| Run cost / turns / duration | $5.03 / 94 / 882 s | $3.84 / 70 / 623 s |

The branch's confirmation passed two of the three blocking fixes. The third (rule 12's interface contract) was fixed
after it and not re-audited. The run put that in the spec's status line for the owner and ran no further rounds.
`audit.md` asks for exactly that: a failed confirmation goes to the owner with the findings. Main's run looped four
self-reviews and three audits before the audit approved. Neither run reached `[SPEC-APPROVED]`, since no owner
answers in an eval.

## e05-medium-spec (Sonnet)

Both runs raised the class to High (cross-user exposure on the new search path). Both therefore ran the
`risk-assessor`, which fails `no-risk-assessor` on both sides.

| | main | branch |
|---|---|---|
| Grader score | 0.5 | 0.83 |
| Spec words (final file, from the grader evidence, Python `split()`) | 2,289 | 2,684 |
| Owner questions at the end | three "for Sam to decide" questions and `[SPEC-APPROVED]` | Q1 and `[SPEC-APPROVED]` |
| Self-review passes (fork) | 0 (`fork-then-opus-audit` failed) | 2 (Medium, then again at High) |
| Audit rounds | 1 (rejected; fixes not re-audited) | 2: Medium, then the High re-run (D20); the last rejected, and its fixes were not confirmed |
| Review tokens until the run stopped | 283,037 | 1,635,140 |
| Review log | no `.review_log.jsonl` written (`log-records-model-and-class` failed) | written |
| Run cost / turns (all result segments) / duration | $1.05 / 29 / 261 s | $1.91 / 52 / 451 s |

Main's lower token count comes from skipping the self-review fork and the review log, which its own grader fails. It
is not a cheaper process done right. The branch ran the self-review and the audit again after the rise to High, as
D20 says. It did not send its last fixes to the same auditor for the one confirmation `audit.md` asks for.

## s7 and s9 (branch only, Sonnet)

Two smaller cases ran once on the branch to check that the reshaped skill still meets their graders.

| Case | Score | Graders passed | Cost |
|---|---|---|---|
| s7-amend-approved-spec | 1.0 | 10 / 10 | $1.19 |
| s9-spec-check | 1.0 | 4 / 4 | $0.62 |

s7 amended an approved spec: it kept the old decision row, added a superseding row, set the status to amended, logged
the amendment's self-review and audit, and asked the owner to sign off. s9 ran `check-spec.py` on the spec it wrote.

## What this does and doesn't show

- **Rounds:** on e10 the branch ran one audit round and one confirmation against main's three rounds and four
  self-reviews. That is the change the issue's Audit rule asks for. It cut review tokens by about 42%; counting the branch's Explore grounding pass too, which main's run didn't dispatch, all subagent tokens fell 29% (1,304,246 to 929,236).
- **Spec size:** in this pair the intent-only spec came out longer than main's spec, by 12% (e10) and 17% (e05). The
  new template's Slices, Behaviour rules, Capability grounding and sized threat model did not shrink the document
  in a single Opus or Sonnet run. The skill text itself is smaller (specifying-work-items: 10,686 to 9,106
  words), but the spec it produces is not. Whether a design document written from this spec is shorter than one
  written from main's is not measured: neither case reaches `writing-plans`.
- **Sign-off requests:** unchanged. Both sides end with six owner questions and the approval request on e10.
- **Gaps:** the e05 branch run skipped the confirmation step, and both e05 runs became High. Neither case writes a
  design, so known issues reaching the design (D10) and the four kinds of decision (D8) are not exercised. That
  needs a case that runs from an approved spec through `writing-plans`: #172.

## Second round, after the template sort (Tasks 8–10, 2026-12-16)

The owner's review asked for the template to hold only intent (D22) and for e05 and e10 to run again. Same command,
one run each, Claude Code 2.1.348. A same-day control ran main (`e794ce2`) on e10 again, because two branch runs
stopped early and one earlier main run was not enough to tell a regression from noise.

| Run | Tree | Score | Graders | Spec words | Cost / turns / s |
|---|---|---|---|---|---|
| e10 main (15 Dec) | `e794ce2` | 0.8 | 4 / 5 | 4,804 | $5.03 / 94 / 882 |
| e10 main, same-day control | `e794ce2` | 0.8 | 4 / 5 | 5,178 | $4.53 / 59 / 749 |
| e10 first branch | `ff3a50d` | 1.0 | 5 / 5 | 5,359 | $3.84 / 70 / 623 |
| e10 after the sort | `80b8b4e` | 0.17 | 1 / 6 | stopped before the body | $0.74 / 20 / 89 |
| e10 after the sort | `bbaf285` | 0.17 | 1 / 6 | stopped before the body | $0.72 / 18 / 96 |
| e10 after the fix below | `09f0628` | **1.0** | **6 / 6** | **4,601** | $3.57 / 41 / 577 |
| e05 main (15 Dec) | `e794ce2` | 0.5 | 3 / 6 | 2,289 (rose to High) | $1.05 / 29 / 261 |
| e05 first branch | `ff3a50d` | 0.83 | 5 / 6 | 2,684 (rose to High) | $1.91 / 52 / 451 |
| e05 after the sort | `80b8b4e` | 0.67 | 4 / 6 | 1,740 (Medium; no confirmation round) | $0.68 / 25 / 150 |
| e05 after the sort | `bbaf285` | 0.83 | 5 / 6 | **1,850** (Medium) | $1.24 / 2 / 245 |

**The early stops were a regression, and are fixed.** Both stopped e10 runs met the same two questions main's control
met: the repo has no login code (scope), and whether ordinary sessions survive a password change (an accepted
risk). Main wrote the whole spec and asked them at sign-off. The branch stopped before the body, because the new
`## Risk` asks for each accepted risk "with the owner and date". `09f0628` makes a proposed acceptance an open
question for sign-off, without stopping the draft, as `spec-risk.md` already does for the assessor's High
findings. The next run wrote the spec, ran the risk-assessor, a self-review, the Opus and Sonnet audit pair and
its confirmation, and passed every grader.

**Where the words went (e10, sections):**

| Section | main (two runs) | after the fix |
|---|---|---|
| `## Risk` (with Threat model on the first branch) | 1,156 and 1,652 | 527 |
| Main body / Problem, Slices, Behaviour rules, Capability grounding | 1,026 and 1,201 | 898 |
| Assumptions surface | 1,107 and 603 | 738 |
| Acceptance criteria | 555 and 701 | 549 |
| Open questions (owner questions) | in the body | 655 |
| Known issues (the audit's hand-off) | none | 296 |
| Evidence | 265 and 253 | none |

**Why the intent is only a little shorter than main's spec on e10 (4,601 against 4,804 and 5,178).** The scored
register, the controls and the evidence left the spec as D22 asks: `## Risk` is a third of main's. Three things
take part of that back, and each is intent or gate material the owner reads:
- **Open questions, 655 words.** The repo has less than the request assumes, so the spec carries five questions
  only the owner can answer, each with what changes at each answer. Main's runs asked about as many, in the body.
- **Assumptions about behaviour, 738 words.** Each default applied in the owner's place, with its class and undo.
- **Known issues, 296 words.** Audit and assessor findings that don't touch intent, handed to the design. Main's
  runs left these in the audit log; the branch keeps them so the design must answer them (D10).

On e05 the intent is 19% shorter than main's spec (1,850 against 2,289), but main's run rose to High and the
branch's stayed Medium, so part of that difference is the class, not the template.

**Still one sample per row.** The direction is consistent (Risk shrinks, Evidence and Threat model go, the
review completes in fewer turns and costs less), but the size of the saving needs more runs. The design document
that receives the moved material is not measured here: neither case reaches `writing-plans` (#172).
