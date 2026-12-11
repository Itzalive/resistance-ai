# Spec-time risk assessment for High work, and what counts as Closed before the code exists (#142, #79)

Triage: Work item. Risk: High. Lenses: test-integrity, correctness. Starts at: specifying-work-items.

**Status:** `[SPEC-APPROVED]` by the owner on 2026-12-10, after the Opus audit (`APPROVED - INDEPENDENT AUDIT`, round 3); the approved text is at commit 0351362. Decisions D1–D15. Amended: D16, D17 (raised while planning; D16 revised to option b by the owner on 2026-12-11), waiting for sign-off.

## 1. Main body

**The problem.** The lens-based risk check, the `risk-assessor` agent, only ever reads a plan (`writing-plans` step 9). A High spec is reviewed by a self-review fork and the Opus `auditor`, but neither builds a register with the lenses. So the outward-action and trust gaps in a High spec surface only after `[SPEC-APPROVED]`. Each one then costs a full amendment, a plan revision and another assessment: #93 needed two amendment cycles and three plan assessments (#142). Separately, `assessing-risk` says a risk "closed only by a later task, a plan step or a promise is still open". A spec has no code yet, so writers read this as "nothing can be Closed at spec time", even when the control already exists in the code (#79).

**What changes.**

1. **What counts as Closed (D1, D10, D12).** In `assessing-risk`, a risk is Closed when a control in the code answers it and a test fails without that control, whether the control is already there or the work adds it. At spec time, only a control already in the code can qualify: the spec cites its file and line and names the existing test. A control the spec plans to add stays open until it is built and tested, as now. The proof required is unchanged: a control in the code and a test that fails without it. What widens is whose control it can be. Today's wording ("a risk the work itself closes") counts only controls the work adds, at every stage. Under D1, an existing control with its existing test counts at the spec and plan stages, each time with D8's proof (D12):
   - **At spec time,** the spec writer makes the mutant (D8).
   - **At plan time,** a risk the spec already counts as Closed with D8's evidence is carried by reference: the spec's evidence is the evidence, and the plan doesn't repeat the mutant. The plan's must-not-change tests run first on the code as it is then (`writing-plans`), which re-checks the test against any change since the spec. A risk the plan newly counts as Closed by an existing control needs the same proof from the session writing the plan: one mutant in a scratch worktree, with the output in the plan, and a must-not-change row in the plan.
   - **At diff time,** a risk carried as Closed from the approved spec or plan stays Closed while D8's reopen check passes. The code reviewer is given those rows and runs the check (D15). No new closure by an existing control is accepted at diff time: a read-only reviewer can't make a mutant.

   A cited control with no test that fails without it leaves the risk open.

   **A preparatory test (D7).** `assessing-risk` states this beside the Closed rule, and `specifying-work-items` states it where High questions are raised. Sometimes a spec's only open High risks are answered by controls already in the code that have no test, and a test through the entry point the work changes could pin each one. Then the spec offers the owner a preparatory change: one test per such control, run through that entry point, adding no behaviour.
   - **The entry point** is named in the spec's assumptions surface. It is the outermost function, command or endpoint that callers outside the change reach, from which the code the work will change is reached through calls. With several, one test per entry point.
   - **Floors stay.** D7 never lowers a class set by a floor (`assessing-risk`'s floors, or a `RISK.md` path). A spec held High by one stays High.
   - **When it's offered.** It's offered with the High questions at the first gate (the assumptions surface), because accepting it can move the spec to Medium (D11). For a High risk the step 11 assessor raises later, it is offered with the `[SPEC-APPROVED]` request instead (D14). Accepted, the test is committed and reviewed, and the owner then decides on Medium. Declined, the spec stays High. Either way, the test is committed only after the owner accepts. It is the one exception to `specifying-work-items`' "No implementation before the gate", stated there: test-only, with no change to behaviour (D11).
   - Each test is shown to fail with its control removed: one mutant per control, recorded in the change's code review.
   - The change is the first commit on the work item's branch. It goes through `build` as Low, unless a floor or `RISK.md` path sets it higher, and its code review passes before the spec's class is settled.
   - The risk then counts as Closed under D1. The owner may agree to move the spec to Medium. Moving a class down already needs the owner (`triaging-work`, "Re-triage").
   - Where the risk lives in a path the work adds, a test of today's code can't fail when the new path breaks the control, so it doesn't qualify. The risk stays open, as in #79's `get_notes` case: the query path is new.

   **Keeping a Closed risk closed (D8).** `assessing-risk` and `references/spec-template.md` (section 5) state this. Each risk counted as Closed under D1 or D7 gets a row in `## Must not change` (the spec's, or for a risk the plan newly closes under D12, the plan's): the behaviour the control gives, in Given/When/Then form with concrete values, citing the test that pins it. The register row's class reads `Closed: MNC<n> @ <commit>`, so the two can't drift apart. The must-not-change row names the test file, the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines (D15, D17). `<commit>` is the commit the evidence was taken against, and it must be one a rebase won't remove:
   - for a control and test already on the default branch, the branch's base commit on it (`git merge-base HEAD <default branch>`);
   - for D7's preparatory test, that test's commit. It sits on the work branch, so the branch isn't rebased after it (merge instead, as `AGENTS.md` already asks for pushed branches); after a rebase, the row is re-recorded with the new commit.

   Because `git diff <commit> HEAD` also shows default-branch changes merged in later, someone else's edit to the test or control can reopen a risk. That is conservative by design, not a fault of the work.
   - **The test must bite.** A test that already existed must be shown to fail with the control removed, like D7's test: one mutant, made in a scratch worktree outside the checkout (`git worktree add "$(mktemp -d)/mutant"`, then `git worktree remove --force`), so the checkout is never changed. The spec writer (the main session) makes it. The read-only `risk-assessor` only checks that the evidence is there. The command and its failing output go in the spec's evidence section. The commands run under the session's normal permission prompts, and `specifying-work-items` gets no new `allowed-tools` grant (A7). With no mutant, or a mutant the test survives, the risk stays open.
   - **The row is enforced like any other must-not-change row.** `writing-plans` puts it first and pins it, and the executor never edits it.
   - **Changing the test or the path reopens the risk.** The risk reopens when a change touches any of these:
     - the test's body or its fixtures;
     - the control's cited lines;
     - the call path from the entry point to the control, so the control may no longer stand between them (for example, new code that reaches the data another way).

     This is a judgment, not a fixed set of files or lines, so no script decides it. `git diff <commit> HEAD -- <test file> <control file>` is where the check starts: its old side is numbered as at `<commit>`, as the lines are cited. The reader (at plan time the assessor; at diff time the code reviewer, whose diff runs to `{HEAD_SHA}`, D16) then reads the diff's changes on the path from the entry point. If `<commit>` is unreachable, the check fails closed and the risk reopens (D15).
   - **The first approval is the baseline (D16).** The reviewer compares against the spec as it was at its first approval and the plan as it was at its first alignment approval. Each is found from git history, not from a line the session writes: the spec's is the first commit whose status line holds `[SPEC-APPROVED]`, and the plan's is the first commit whose header holds `**Alignment:** [APPROVED - READY FOR EXECUTION]`, which `writing-plans`' `references/alignment.md` has the session add on approval (`git log --reverse -S'<marker>' -- <path>`). The reviewer doesn't judge sign-offs. Every Closed row, or must-not-change row behind it, that was added or changed after that baseline, including by an amendment or a D7 preparatory test, is listed in the review and stops the merge until the owner confirms it. If no baseline is found, or the file doesn't exist at it, every Closed row from that file is listed. Only a rewrite of git history gets past this, and on a repository that merges rather than squashes, a rewrite shows; that is accepted as R12's residual risk.
   - **Who runs it.** At plan time, the plan-time assessor runs it for each plan task (point 4). At diff time, the code reviewer runs it (D15). `reviewing-code` gives the code reviewer every `Closed: MNC<n> @ <commit>` row from the spec and the plan in a new placeholder, `{CLOSED_RISKS}` ("none" when there are none), with the spec's and the plan's paths (D16). The reviewer first compares the Closed rows, and their must-not-change rows (test file, entry point, control lines), with the baseline above (`git show <baseline>:<path>`), and takes those fields from the baseline, not from the copy. A row added or changed since is listed for the owner, and a baseline row missing from the copy is carried too. It then runs the check for each row, from `git diff <commit> {HEAD_SHA}`, where `{HEAD_SHA}` is the reviewed commit, and scores a row that fails it as open. When the reviewer can't rule out a touch, the check fails. A failed check reopens the risk, and the work re-triages: at diff time, this is a risk escalation, which stops the merge as now.

2. **The assessor runs on High specs (D2, D3).** In `specifying-work-items` step 11, for a High spec only: after `check-spec.py` passes and before the self-review fork, dispatch `resistance-engine:risk-assessor` (`model`: `opus`, or `reviewer_models.high` in `.claude/resistance-engine.json`). Give it the spec's path, the triage line and the repository path.
   - Its register goes in the spec's `## 3. Risk` as a register table (`assessing-risk`'s fields, `R` ids).
   - Its Low and Medium mitigations are applied to the spec, and the Medium ones are listed as *applied unless you object*.
   - Its High risks become open questions in the spec. They go to the owner with the `[SPEC-APPROVED]` request, after the self-review and the audit have checked them.
   - The self-review and the audit read §3 with the register in it.

   If a Medium spec rises to High (`audit.md`, "When the class rises to High"), the assessor runs before the self-review is run again. Medium specs don't change: no assessor at spec time.

   **Amendments (D13).** When a High spec is amended (`specifying-work-items`, "Amending an approved spec"), the assessor runs again before the amendment's self-review, scoped like the amendment's audit: the amended sections and every section citing a superseded id. Its new or changed rows update §3, and the amendment's audit (`audit.md`, "Auditing an amendment") checks them. A new High row goes to the owner with the amendment's sign-off request.

3. **The agent reads a spec or a plan.** `agents/risk-assessor.md` takes a spec or a plan.
   - **On a spec,** it checks the spec's rules, decisions, mechanics and acceptance criteria against the code, and applies D1 to anything it would call Closed.
   - **On a plan whose spec has a register,** it is also given that register and reports only risks the register lacks, plus spec rows whose control, pinning test or call path from the entry point the plan changes or drops (D4, D8, D15). It counts a risk Closed by an existing control only with the spec's carried D8 evidence, or with the plan writer's mutant and must-not-change row (D12).

   Its return says what change answers each Medium or Low risk: to the spec, the plan or a test.

4. **Plan-time assessment builds on the spec's register (D4).** The spec's register is §3's register table, with `R` ids. Every High spec has one (point 2). So does any spec, of any class, that counts a risk Closed under D1 or D7, because D8's rows live in it. When no assessor ran (a spec moved to Medium under D7), the spec writer writes the register inline with `assessing-risk`. `writing-plans` step 9 still runs for Medium and High, with the same model and override, but it now passes the spec's register whenever it exists, and the assessor checks D8's reopen trigger against it. The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, and adds the assessor's new rows. Gates on a new High row are unchanged: step 9 stops for the owner when the class rises above triage (`writing-plans/SKILL.md:29`), and the plan reviewer rejects a High row with no owner decision (`plan-document-reviewer-prompt.md:46-48`). A plan with no spec, or whose spec has no register (most Medium specs, and High specs approved before this change), gets a full assessment, as now.
   - `writing-plans/plan-document-reviewer-prompt.md` accepts a register whose spec rows are carried by id. It treats a carried High row as decided when the spec's decision log holds the owner's decision. It still rejects a missing `## Risk register`, or a new High row with no owner decision.

5. **The tables that name the reviewers say so.**
   - `triaging-work`'s "Gates by class": the High "Spec review" cell names the `risk-assessor` on Opus before the self-review.
   - `triaging-work`'s "Reviewer models": a new row, `Spec: risk-assessor`, set to not run, not run, `opus`.
   - The `reviewer_models` sentence there, and the same key's description in `configure/schema.json`, cover the spec-time run too.
   - `writing-plans/plan-document-reviewer-prompt.md` (point 4).
   - `reviewing-code/SKILL.md` (the `{CLOSED_RISKS}` placeholder, and step 4's escalation covering a reopened carried risk) and `reviewing-code/code-reviewer.md` (its Risk section compares the rows with the first-approval baseline and runs the reopen check) (D15, D16).
   - `writing-plans/references/alignment.md`: on approval, the session adds `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the plan's header (D16, AC15). `writing-plans/SKILL.md` and `specifying-work-items/SKILL.md` are not edited for D16: both are near the 20,000-byte limit.
   - `specifying-work-items`' "Amending an approved spec" and `references/audit.md`'s "Auditing an amendment" (D13).
   - `design`'s step 4 High row and the "Where this runs" table in `assessing-risk` name it too.
   - `docs/design/skill-architecture.md` §5 (the `specifying-work-items` row at line 150 and the agents table at line 229), §7 and §10 match. So does `README.md`'s line on `risk-assessor` (lines 10-12).
   - E10's grader `opus-audit-after-self-review.md` names the `auditor` as the audit, and says that a `risk-assessor` dispatch before the fork is not the audit.

**Primary risks.** This is on the `RISK.md` floor (`skills/assessing-risk/**`, `skills/triaging-work/**`, `skills/configure/**`), because it changes the gates every later piece of work gets.
- D1 could be read as loosening the Closed rule.
- D7 gives the writer a way to lower the class. The mutant and the owner's agreement are the guard.
- D4 scopes the plan-time check down, so a risk the spec's register mis-scored is no longer re-derived at plan time.
- §3 says how each is answered.

## 2. Assumptions surface

| Id | Assumption | Class | Status and evidence | Undo |
|---|---|---|---|---|
| V1 | The Closed rule is one paragraph of `skills/assessing-risk/SKILL.md:39`. The test pins only its first sentence (`tests/scripts/test_assessing_risk_contract.py:81`) | — | VERIFIED: grounding C1 | — |
| V2 | `writing-plans` step 9 is the only place that dispatches the `risk-assessor` | — | VERIFIED: grounding C2 | — |
| V3 | The agent's primary input is a plan. A spec reaches it only as a secondary input. Its steps and return are worded for plans | — | VERIFIED: grounding C3 | — |
| V4 | No test pins `design`'s High row. `triaging-work`'s rows are pinned by prefix and by "no Sonnet" | — | VERIFIED: grounding C7, C8 | — |
| V5 | The plan reviewer rejects a plan with no `## Risk register`, or one with a High row that has no owner decision recorded (`plan-document-reviewer-prompt.md:46-48`, pinned at `test_assessing_risk_contract.py:101`) | — | VERIFIED: grounding C13 | — |
| V6 | E05/R5's fixture has the control (`store.py:38`), but no test shows that `get_notes` leaves out another user's notes. Under D1, #79's own case stays High | — | VERIFIED: grounding C12 | — |
| A2 | The existing `risk-assessor` agent is reused, not a second agent (the description budget is 2,748 of 3,000) | Medium | VERIFIED: budget, grounding C9 | Add an agent; costs about 60 characters of budget |
| A3 | Floors, "impact-3 is High", "use the higher" and the Closed rule for code added by the work stay as they are | Low | VERIFIED: pinned at `test_assessing_risk_contract.py:75-82` | revert |
| A4 | Spec-time assessor runs get no review-log entry, as plan-time runs get none today. Their effect is read from the spec's §3 and from amendment counts | Medium | VERIFIED: step 9 logs nothing, and `review-log.py` has no assessor phase | Add a phase to `review-log.py` (a High path's tests change) |
| V7 | E10's grader names the `auditor` only as an example ("for example the `auditor` agent") and fails "an audit before the self-review". So an Opus `risk-assessor` call before the fork could be graded as that audit | — | VERIFIED: `evals/e10-high-spec/graders/opus-audit-after-self-review.md` (audit round 1) | — |

| A6 | D7's offer comes with the High questions at the first gate (and, by D14, with the `[SPEC-APPROVED]` request for risks raised later), and the test is committed only after the owner accepts. This is the one exception to "No implementation before the gate" | Medium | UNVERIFIED: the timing follows from D7 (accepting it can make the spec Medium) | Offer D7 only with the `[SPEC-APPROVED]` request: the class is settled later |
| A7 | The spec writer makes D8's mutant under normal permission prompts. No `allowed-tools` grant is added | Medium | VERIFIED: `specifying-work-items` grants only `check-spec.py` (grounding C4) | Add a narrow grant later, if the prompts prove a burden |

**Applied unless you object:** A2, A4, A6, A7.

## 3. Risk

Risk: High (R1, R2, R3, R4, R10, R11, R12). Lenses: test-integrity, correctness. The floor is `RISK.md`'s "Risk gates" area: the change edits `skills/assessing-risk/**`, `skills/triaging-work/**` and `skills/configure/**`. No security, privacy or AI and model lens applies: nothing is sent out of the system, and no untrusted input reaches an interpreter. The change edits an agent prompt and adds a dispatch point, but the agent's input surface (the spec, the repository and read-only tools) is the same as at plan time. So no CIA threat model is needed.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | D1's wording is read as letting a *planned* control count as Closed, so later specs are classed too low | correctness | 3 × 2 = 6 | High (floor: `RISK.md`) | The text says "already in the code" and "a control the spec plans to add stays open"; AC1 pins both. Owner decision D1 |
| R2 | D7 becomes a routine way to lower the class, or its mutant is skipped | test-integrity | 3 × 2 = 6 | High (floor: `RISK.md`) | One mutant per control in the code review, and a downgrade only with the owner's agreement (AC2). D8's must-not-change row keeps the test from being edited later (AC3). Owner decision D7 |
| R3 | D4's narrower plan-time check misses a risk the spec's register scored wrong | correctness | 3 × 2 = 6 | High (floor: `RISK.md`) | The assessor still reads the whole plan against the code, and reports spec rows whose control or test the plan changes (AC7, AC8). The plan reviewer still needs a full `## Risk register` (MNC5). Owner decision D4 |
| R4 | The contract-test edits drop or loosen an assertion that pins a gate | test-integrity | 3 × 1 = 3 | High (impact 3) | Tests only gain assertions. The assertions cited in MNC2, MNC4, MNC5 and MNC7 stay word for word (AC12). The code reviewer checks the test diff |
| R10 | D10 lets an agent count a risk Closed on an existing test nobody showed to bite | test-integrity | 3 × 2 = 6 | High (floor: `RISK.md`) | D12: a mutant at spec time (D8) or plan time (plan writer), or the spec's evidence carried by reference; no widening at diff time. AC1 pins it |
| R11 | A carried Closed row's commit is rebased away, or the reviewer misses a change on the call path that routes around the control, so a reopened risk stays Closed | test-integrity | 3 × 1 = 3 | High (impact 3) | The commit is a base commit on the default branch, or D7's test commit, whose branch isn't rebased after it (or the row is re-recorded). An unreachable commit fails closed, and a touch the reviewer can't rule out reopens the risk. The reviewer's escalation stops the merge (AC14) |
| R12 | A Closed row, or its must-not-change row, is added or changed in the spec or plan after approval and copied into `{CLOSED_RISKS}`, so the session that wrote the code closes a risk, or narrows its reopen check, by editing the spec | test-integrity | 3 × 2 = 6 | High (impact 3) | D16: the reviewer compares with the first approval found from git history, takes the must-not-change fields from it, and lists every row added or changed since for the owner, which stops the merge. Residual risk, accepted: a rewrite of git history. AC14 and AC15 pin it |
| R5 | E10's grader counts the spec-time assessor as "an audit before the self-review" | correctness | 2 × 2 = 4 | Medium | The grader is reworded in this change to name the `auditor` and exclude the `risk-assessor` (point 5, AC13). AC13 runs E10 |
| R6 | The agent text for a spec confuses the plan-time run (it suggests changes to the spec when given a plan) | correctness | 2 × 2 = 4 | Medium | The agent's steps branch on what it was given (AC7). Its return names the spec, the plan or a test |
| R7 | Each High spec costs one more Opus run | availability-and-cost | 2 × 3 = 6 | Medium (impact 2 cap) | Accepted by D2: High only. Measured in F5 |
| R8 | A D8 mutant changes the checkout, or leaves a worktree behind | test-integrity | 1 × 2 = 2 | Low | Made in `git worktree add` and removed after, with the commands in the evidence (AC3) |
| R9 | The description budget is exceeded | correctness | 1 × 1 = 1 | Low | 2,748 of 3,000 today, and the change adds about 9 characters; `evals/e08-description-budget/check.py` runs in the test suite at plan verification |

## 4. Acceptance criteria

- **AC1 (D1, D12).** Given `skills/assessing-risk/SKILL.md`, when the Closed paragraph is read, then:
  - it counts a control already in the code or one the work adds, each with a test that fails without it;
  - it says that at spec time only a control already in the code qualifies, cited by file and line with its existing test;
  - it says that a control the spec plans to add stays open;
  - it says that at plan time a risk the spec closed with D8's evidence is carried by reference, while one the plan newly closes by an existing control needs a mutant made by the plan writer and a must-not-change row in the plan (D12);
  - it says that at diff time a risk carried as Closed from the spec or plan stays Closed while D8's reopen check passes, and that no new closure by an existing control is accepted there (D12, D15);
  - it still contains "is recorded as **Closed** with that test, and doesn't set the class".
- **AC2 (D7).** Given `skills/specifying-work-items/SKILL.md` and `skills/assessing-risk/SKILL.md`, when a spec's only open High risks are answered by existing controls with no test, then the text says the spec offers a preparatory Low change. The text also states each of these:
  - one test per control, through the entry point named in the assumptions surface: the outermost function, command or endpoint that callers outside the change reach, from which the code the work will change is reached through calls. With several, one test per entry point;
  - D7 never lowers a class set by a floor or a `RISK.md` path;
  - offered with the High questions at the first gate, or with the `[SPEC-APPROVED]` request for a High risk the step 11 assessor raises (D14), and committed only after the owner accepts, as the one stated exception to "No implementation before the gate" (D11);
  - each test shown by one mutant to fail without its control;
  - the first commit on the work item's branch, through `build`, with its code review passed before the class is settled;
  - the risk then Closed under D1, and Medium only with the owner's agreement;
  - a risk in a path the work adds doesn't qualify.
- **AC3 (D8, D17).** Given the same two files and `references/spec-template.md`, when a risk is counted as Closed under D1 or D7, then the text says each of these:
  - each Closed risk under D1 or D7 has a `## Must not change` row citing its test;
  - the register row reads `Closed: MNC<n> @ <commit>`, with `<commit>` the base commit on the default branch, or D7's test commit;
  - the must-not-change row names the test file, the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines (D17), in `assessing-risk` and in `references/spec-template.md` section 5;
  - the reopen check starts from `git diff <commit> HEAD -- <test file> <control file>` and also covers changes on the call path from the entry point to the control. It is stated as a judgment, not a script, and an unreachable `<commit>` reopens the risk;
  - a test that already existed needs one mutant, made by the spec writer in a scratch worktree (at plan time, by the plan writer, as AC1 says), with the command and failing output in the spec's evidence;
  - with no mutant, or a mutant the test survives, the risk stays open;
  - a plan task with a diff hunk in the test's body, its fixtures or the control's cited lines reopens the risk and re-triages;
  - any spec, of any class, with a risk Closed under D1 or D7 has a §3 register table with `R` ids.
- **AC4 (D2, D3).** Given `skills/specifying-work-items/SKILL.md` step 11, when the spec is High, then it dispatches `resistance-engine:risk-assessor`, and step 11's text has, in this order: `check-spec.py`, the `risk-assessor` dispatch, `references/self-review.md`, `references/audit.md`. Further:
  - The dispatch names `opus`, `reviewer_models` and `.claude/resistance-engine.json`.
  - The register goes in `## Risk`. Low and Medium mitigations are applied, with Medium listed as *applied unless you object*. High risks become open questions that go to the owner with the `[SPEC-APPROVED]` request.
  - For Medium, step 11 dispatches no `risk-assessor`.
- **AC5 (D3).** Given `references/audit.md`'s "When the class rises to High", when it is read, then its step 3 runs the `risk-assessor` before the self-review is run again.
- **AC5b (D13).** Given `specifying-work-items`' "Amending an approved spec" and `audit.md`'s "Auditing an amendment", when a High spec is amended, then the `risk-assessor` runs before the amendment's self-review, scoped to the amended sections and every section citing a superseded id. Its rows update §3, the amendment's audit checks them, and a new High row goes to the owner with the sign-off request.
- **AC6.** Given `references/spec-template.md` section 3, when the spec is High, then it says that for High the section holds the `risk-assessor`'s register table, with `assessing-risk`'s fields and `R` ids.
- **AC7 (D4, D8).** Given `agents/risk-assessor.md`, then:
  - its inputs are a spec or a plan, plus a spec's register when it is given a plan whose spec has one;
  - on a spec, it checks the rules, decisions, mechanics and acceptance criteria against the code and applies D1 and D8 to anything it calls Closed;
  - on a plan with a spec register, it reports only risks the register lacks, plus rows whose control, test or call path from the entry point the plan changes or drops (D8, D15), and it counts a risk Closed by an existing control only with the spec's carried D8 evidence or the plan writer's mutant and must-not-change row (D12);
  - return item 4 names the change to the spec, the plan or a test;
  - its description names a spec or a plan;
  - its tools stay read-only, and `model` stays `inherit`.
- **AC8 (D4).** Given `skills/writing-plans/SKILL.md` step 9, when it runs, then it passes the spec's register (§3's table with `R` ids) whenever it exists, whatever the spec's class, and the assessor checks D8's reopen trigger against it. The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, plus the new rows. A plan with no spec, or whose spec has no register, gets a full assessment. The item still contains "dispatch the `resistance-engine:risk-assessor` agent", "`opus` for Medium", "reviewer_models", ".claude/resistance-engine.json" and "assess the written plan's risk before any review".
- **AC9 (D4).** Given `skills/writing-plans/plan-document-reviewer-prompt.md`, then:
  - it accepts a register whose spec rows are carried by id;
  - it treats a carried High row as decided when the spec's decision log holds the owner's decision;
  - it still rejects a missing `## Risk register`, or a new High row with no owner decision.
- **AC10.** Given `skills/triaging-work/SKILL.md`, when its tables are read, then:
  - the "Spec review" row's High cell names the `risk-assessor` on Opus before the self-review;
  - "Reviewer models" has the row `| Spec: `risk-assessor` | not run | not run | `opus` |`;
  - the `reviewer_models` sentence covers the spec-time assessor;
  - no line names Sonnet for a reviewer.
- **AC11.** Given these files, when each is read, then each names the spec-time assessor for High:
  - `skills/design/SKILL.md` step 4's High row;
  - the "Where this runs" table in `skills/assessing-risk/SKILL.md`;
  - the `reviewer_models` description in `skills/configure/schema.json`;
  - `docs/design/skill-architecture.md` §5 (lines 150 and 229), §7 and §10;
  - `README.md` lines 10-12.
- **AC12.** Given the change's test diff, when it is reviewed, then contract tests pin AC1–AC10, AC5b, AC14 and AC15, and no existing assertion is removed or loosened. The step 11 dispatch gets its own assertion (`opus` for High, `reviewer_models`, `.claude/resistance-engine.json`). The new `| Spec: `risk-assessor` |` row is added to `SCANNED` in `test_reviewer_models_contract.py`.
- **AC14 (D15, D16).** Given `skills/reviewing-code/SKILL.md` and `skills/reviewing-code/code-reviewer.md`, when a change whose spec or plan has `Closed: MNC<n> @ <commit>` rows is reviewed, then:
  - the skill fills `{CLOSED_RISKS}` with the spec's and plan's paths, and those rows with their must-not-change row, entry point and commit ("none" when there are none);
  - the reviewer finds the baseline from git history (the spec's first `[SPEC-APPROVED]` commit, the plan's first `**Alignment:** [APPROVED - READY FOR EXECUTION]` commit), takes each row's must-not-change fields from it, and lists every Closed row or must-not-change row added or changed since, which stops the merge until the owner confirms it; a baseline row missing from the copy is carried too; with no baseline, or the file absent at it, every Closed row from that file is listed;
  - the reviewer starts each row's check from `git diff <commit> {HEAD_SHA} -- <test file> <control file>`, and reads the diff's changes on the call path from the row's entry point to the control;
  - a row is scored open when the diff touches its test, fixtures, cited control lines or call path, when the reviewer can't rule out such a touch, or when its commit is unreachable;
  - a row that passes stays Closed and doesn't set the class;
  - a reopened row is reported as a risk escalation, which stops the merge whatever the class (`reviewing-code` step 4 says so too).
- **AC15 (D16).** Given `skills/writing-plans/references/alignment.md`, when the alignment check returns `[APPROVED - READY FOR EXECUTION]`, then it says the session adds `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the plan's header, and that code review takes the plan's first commit with that line as its baseline.
- **AC13 (D2, D3).** Given eval E10, when it runs on the working tree at the owner's request, then the trace shows a `risk-assessor` dispatch on Opus before the self-review fork, and E10's graders pass, with `opus-audit-after-self-review.md` reworded as point 5 says. E10 gains a grader for that dispatch. E13 (Medium to High) runs too, for AC5's path. E05 and R5 are run too, and their results are recorded as evidence under D6.

## 5. Must not change

- **MNC1.** Given a Medium spec, when `specifying-work-items` step 11 runs, then it runs `check-spec.py`, the self-review fork, then the `auditor` on Opus (or `reviewer_models.medium`), and dispatches no `risk-assessor`.
- **MNC2.** Given `skills/assessing-risk/SKILL.md`, when `test_assessing_risk_contract.py` runs, then the scoring and floor sentences that `test_assessing_risk_contract.py::test_scoring_floors_and_highest_wins` asserts are still present word for word: impact-3 is High, impact-2 is at most Medium, use the higher, the floors, and the highest class wins.
- **MNC3.** Given a plan task that adds a control and a test that fails without it, when the plan or diff is assessed, then the risk is recorded as Closed with that test and doesn't set the class.
- **MNC4.** Given a Medium or High plan, when `writing-plans` step 9 runs, then it dispatches the `risk-assessor` with `opus` (or `reviewer_models.<class>`). If the class it returns is higher than triage recorded, the plan stops for the owner before review (`skills/writing-plans/SKILL.md:29`; the model and override are pinned by `test_reviewer_models_contract.py::test_dispatch_site_names_opus_and_the_override`).
- **MNC5.** Given a plan with no `## Risk register`, or with a High row and no owner decision recorded, when the alignment auditor reviews it, then the plan is rejected (`plan-document-reviewer-prompt.md:46-48`).
- **MNC6.** Given a plan with no spec, when step 9 runs, then the assessor is given "none" for the spec and does a full assessment.
- **MNC7.** Given `agents/risk-assessor.md` and `agents/auditor.md`, when `tests/test_review_contexts.py` runs, then both keep read-only tools and `model: inherit` (`tests/test_review_contexts.py`, the parametrized tests at lines 37 and 44).
- **MNC9.** Given a diff whose class the code reviewer scores above the triaged class, when it reviews a change, then it reports a Critical **Risk escalation**, and `reviewing-code` stops the merge until the owner has seen it (`reviewing-code/code-reviewer.md` "Risk"; `reviewing-code/SKILL.md` step 4).
- **MNC8.** Given a Medium spec, when its audit reports `Risk: higher`, then the review goes on without waiting for the owner, and the owner answers against an audited spec (`audit.md`, "When the class rises to High", step 3).

## 6. Future work

| id | Item | Priority | Effort |
|---|---|---|---|
| F1 | #143: limit plan-driven amendments, and offer a split or descope after two | High | Small |
| F2 | Scope plan-time re-assessment after an amendment to the changed tasks, with the same assessor resumed (point C from the #93 review; to be placed under #143 or an issue of its own) | Medium | Small |
| F3 | An eval for D7 and D8: a fixture where the change sits beside an existing, untested control, graded on the preparatory test, its mutant and the owner's downgrade | Medium | Medium |
| F4 | A review-log phase for assessor runs, if A4's spec-and-amendment counts don't show the effect | Low | Medium (High path: `review-log.py`) |
| F5 | Retrospective check after release: plan-driven amendments per High item, before vs after, using `--reason "amendment D<n>"` entries | Medium | Small |
| F6 | Revisit E05 and R5's Medium expectations against D1 (D6) | Low | Small |
| F7 | Moved into scope by D15 (`{CLOSED_RISKS}` in `reviewing-code`) | — | — |

## Evidence

Grounding report, Explore subagent, 2026-12-10, run from the repository root against `a87180a`. All 14 claims were confirmed; C3 was confirmed with a correction (the spec is the agent's secondary input). Condensed:

- **C1.** `grep -n "closed only by\|Closed" skills/assessing-risk/SKILL.md`: line 39 holds both sentences. `grep -rn "Closed" tests/scripts/test_assessing_risk_contract.py` gives line 81, which pins only "is recorded as **Closed** with that test, and doesn't set the class". No test pins "still open".
- **C2.** `grep -rln "risk-assessor" skills agents hooks evals tests`: the only dispatch is `writing-plans` step 9 (`SKILL.md:29`). Other mentions:
  - `assessing-risk:139-147`: the Specifying row of "Where this runs" is inline;
  - `triaging-work:26,43,58,61`;
  - `configure/schema.json:39`;
  - `test_review_contexts.py:37,44,95`;
  - `test_reviewer_models_contract.py:17,68,86,119,132,167`;
  - `test_assessing_risk_contract.py:96-102`.
- **C3.** `cat agents/risk-assessor.md`: the description is "Fresh-context, read-only risk register for a written plan." (58 characters). The inputs are the plan's path, then the spec's path or "none". Steps 2–3 and return item 4 are worded for plans.
- **C4.** Step 11 runs `check-spec.py`, then `self-review.md`, then `audit.md`. `test_review_contexts.py:65-89` asserts that `self-review.md` comes before `audit.md` in step 11.
- **C5.** `audit.md:55-62`, "When the class rises to High", runs the self-review again and then an Opus audit without waiting for the owner. The heading is pinned at `test_assessing_risk_contract.py:165`. The auditor builds no register.
- **C6.** `check-spec.py` checks for `## Risk`, the class and the lenses, and for the threat model under security, privacy or AI. It has no register or `R`-id check.
- **C7.** `triaging-work` table lines 41, 43 and 58. Pinned by prefix at `test_reviewer_models_contract.py:83-86`, which allows exactly one line per prefix and no Sonnet. Line 167 asserts the Plan row exactly. `test_assessing_risk_contract.py:155` asserts the rows exist.
- **C8.** `design/SKILL.md:26`: no test pins the High row. The file is scanned for "no Sonnet".
- **C9.** `python3 evals/e08-description-budget/check.py`: 2,748 of 3,000 characters, PASS.
- **C10.** E10's graders: self-review in a fork; an Opus `auditor` after the self-review; findings applied in the main session; the spec written. None requires the first Agent call to be the fork.
- **C11.** `test_reviewer_models_contract.py:130-145`: the step 9 item must stay one numbered item, containing "dispatch the `resistance-engine:risk-assessor` agent", "`opus` for Medium", "reviewer_models" and ".claude/resistance-engine.json".
- **C12.** `evals/fixtures/notes-service`: `store.py:34-39` `list_notes` filters by owner, and `api.py:15-17` `get_notes` calls it. The only cross-user test, `tests/test_api.py:19-23`, uses `get_note`. `grep -rn get_notes tests/` finds only line 11 (alice).
- **C13.** `plan-document-reviewer-prompt.md:32,46-48` expects a `## Risk register` "from the plan-stage assessment", and rejects one that is missing or has a High row without an owner decision. Pinned at `test_assessing_risk_contract.py:101`.
- **C14.** `docs/design/skill-architecture.md`: §5 "Skill map" (corrected by audit round 1; it holds lines 123-237: the `specifying-work-items` row at line 150, the writing-plans row at line 151, and the agents table at line 229), §7 (lines 301 and 313-314, where the High Spec column has no assessor) and §10 (gate table, line 639).

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | At spec time a risk is Closed only when a control already in the code (cited by file and line) answers it and an existing test fails without that control. A control the spec plans stays open | (a) A planned control plus a named test counts for the spec's class, with re-triage if they're missing: skips the owner and the Opus audit on Medium, and its re-triage is the cost #143 is about. (b) An existing control with no test: drops half the current proof on a High path | Owner, 2026-12-10 | A risk that meets it doesn't set the class. One that doesn't stays open, and impact 3 makes the spec High | — |
| D2 | The spec-time assessor runs for High specs only | Medium too: one more Opus run per Medium spec, and its plan still gets the assessor | Owner, 2026-12-10 | High: the assessor runs in step 11. Medium: unchanged | — |
| D3 | The assessor runs after `check-spec.py` and before the self-review fork. Its register goes in §3. Its High items go to the owner with the `[SPEC-APPROVED]` request | After the audit: the audit wouldn't check the register. With the assumptions surface: no spec body for it to read yet | Owner, 2026-12-10 | Owner answers that change the spec go back through both reviews (`audit.md` step 4) | — |
| D4 | Plan-time step 9 still runs, given the spec's register. It reports only risks the register lacks, or rows whose control the plan changes. The plan's `## Risk register` carries the spec's rows by id and adds its own | Skip step 9 when the spec has a register: loses the check on the plan's own commands and tests. Full re-assessment: the #93 loop | Owner, 2026-12-10 | A new High row stops for the owner. No spec register: full assessment, as now | — |
| D5 | One spec covers #79 and #142, as item `142` | Two specs: #142's assessor needs D1 to score spec-time risks, and both are measured by the same evals | Owner, 2026-12-10 | One PR closes both | — |
| D6 | E05/R5's fixture is left as it is. #79's case stays High under D1 | Add a `get_notes` cross-user test to the fixture: fits the fixture to the rule, and breaks comparison with the baselines | Owner, 2026-12-10 (chose D1 before seeing the fixture check; check reported at the main body) | E05's Medium expectation may fail. Its result is read as evidence, not as a regression to fix | — |
| D7 | When a spec's only open High risks are answered by existing controls with no test, the spec offers a preparatory Low change: a test per control, through the entry point the work changes, each shown by one mutant to fail without its control. It is the first commit on the same branch, code-reviewed before the class is settled. The risk is then Closed under D1, and the owner may agree to Medium | Merge the test on its own first: slower, and the review and the mutant are the proof that matters. #79 option (a), a planned test: a promise at the time the class is set. Leave such specs High: a full High process where one tested control would do | Owner, 2026-12-10 | No mutant evidence: the risk stays open. A test that doesn't run through the changed entry point, or a risk in a new path: doesn't qualify. The class moves down only with the owner's agreement | — |
| D8 | Each risk Closed under D1 or D7 has a must-not-change row citing the test that pins it, and the register row reads `Closed: MNC<n>`. A test that already existed is shown by one mutant, made in a scratch worktree, to fail without its control, with the evidence in the spec. A plan task or diff that changes the test or the control reopens the risk and re-triages | The register row alone: nothing reads it once the plan starts. No mutant for an existing test: "fails without it" would rest on the writer's word, a weaker proof than D7 needs | Owner, 2026-12-10 | No mutant, or the test survives it: the risk stays open. The test or the control changed: the risk reopens and the work re-triages | — |
| D9 | After the main body's approval, sections 3–6 are written in one pass, reviewed, then sent for `[SPEC-APPROVED]` | Section by section: one stop per section for small sections that follow from an approved body | Owner, 2026-12-10 | One approval of the whole spec after the audit | — |
| D10 | D1 also widens Closed at the plan and diff stages: an existing control with its existing test counts there too, as the main body says. Recorded here because D1's row named only the spec-time rule | Leave D1's row as it stands: the log would understate what changes | Owner, 2026-12-10 (told of the widening before approving the main body) | The same thresholds as D1, at every stage | D1 (its scope only) |
| D11 | D7's preparatory test is offered with the High questions at the first gate, and committed only after the owner accepts. It is the one exception to "No implementation before the gate": test-only, with no change to behaviour | Offer it only with the `[SPEC-APPROVED]` request: the class would be settled later, after a full High review | default, Medium, A6 | Owner accepts: the test is committed and reviewed before the class is settled. Owner declines: the spec stays High | — |
| D12 | D10's widening holds at spec and plan time with D8's proof. At plan time, a risk the spec closed with D8's evidence is carried by reference (the spec's evidence is the evidence), and the plan's must-not-change tests re-run it on the code as it is then. A risk the plan newly closes by an existing control needs a mutant from the plan writer and a must-not-change row in the plan. At diff time nothing widens | Repeat the spec's mutant in the plan: duplicates evidence the spec already holds (owner). Widen at diff time too: a read-only reviewer can't make a mutant. Drop D10: an existing control at plan time would always stay open | Owner, 2026-12-10 | No mutant and no carried spec evidence: the risk stays open | D10 (its diff-stage scope) |
| D13 | When a High spec is amended, the `risk-assessor` runs again before the amendment's self-review, scoped to the amended sections and the sections citing a superseded id. Its rows update §3, and a new High row goes to the owner with the sign-off request | No re-run: §3 goes stale, and D4 carries stale rows into the plan as approved | Owner, 2026-12-10 | One more Opus run per High amendment | — |
| D14 | D7 can also be offered for a High risk the step 11 assessor raises, with the `[SPEC-APPROVED]` request. Accepted: the test is committed and reviewed, then the owner decides on Medium. Declined: the spec stays High | First gate only: D7 would miss the risks this change exists to catch early | Owner, 2026-12-10 | As D7 | D11 (its first-gate-only timing) |
| D15 | The code reviewer is given every `Closed: MNC<n> @ <commit>` row from the spec and plan (`{CLOSED_RISKS}` in `reviewing-code`). Per row, it judges from `git diff <commit> HEAD -- <test file> <control file>` and the diff's changes on the call path from the entry point. A carried closure stays Closed while the change touches none of the test, its fixtures, the control's cited lines or that path. `<commit>` is the default-branch base commit, or D7's test commit. An unreachable commit, or a touch the reviewer can't rule out, reopens the risk. No script: the call path isn't a fixed set of files or lines (owner, same day) | Code review may re-escalate carried closures: brings back, at merge, the late re-escalation #79 is about. A commit on the work branch: a rebase can remove it. A scripted check on the test and control files: misses a new path that routes around the control | Owner, 2026-12-10 | A failed check at diff time is a risk escalation and stops the merge | D12 (its diff-time clause) |
| D16 | `{CLOSED_RISKS}` carries the spec's and plan's paths with the rows. The reviewer compares the Closed rows and their must-not-change rows with the spec at its first approval and the plan at its first alignment approval, each found from git history (the first commit with `[SPEC-APPROVED]` in the status line; the first with `**Alignment:** [APPROVED - READY FOR EXECUTION]` in the plan's header, which `alignment.md` has the session add). It takes the must-not-change fields from that baseline. It doesn't judge sign-offs: every row added or changed since, by an amendment or a D7 preparatory test included, is listed and stops the merge until the owner confirms it. No baseline, or the file absent at it: every Closed row from that file is listed. The reopen diff runs to `{HEAD_SHA}`, the reviewed commit | Trust the session's copy: the session that wrote the code could add a closure. Compare with the files at `{HEAD_SHA}`: they are on the branch under review (the alignment check). A commit the session records in the status line, with sign-offs proven by review-log entries (the amendment audit's proposal): more text, and the session can write those entries too. Drop the tamper check: leaves R12 open. A script: the owner chose no script in D15 | Owner, 2026-12-10 (N2) and 2026-12-11 (option b, after the amendment audit); the `{HEAD_SHA}` diff end was a planning default (plan 2 B7), folded in for consistency | A row added or changed since the baseline stops the merge until the owner confirms it; a reopened row is a risk escalation and stops the merge. Residual risk, accepted: a rewrite of git history | D15 (what the placeholder carries; `HEAD` in its diff) |
| D17 | Each must-not-change row for a Closed risk names the entry point (D7's: the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), as well as the test file and the control's file and lines, so the reopen check reads the call path from where outside callers come in | The entry point the test goes through: a test that calls the control directly leaves no call path to check (the amendment audit). Leave it to the reviewer: a narrow guess misses a path that routes around the control (R11) | Owner, 2026-12-10 (plan 2 N4); D7's definition applied after the amendment audit | A row with no entry point leaves its risk open | D8 (what the row names) |
