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
