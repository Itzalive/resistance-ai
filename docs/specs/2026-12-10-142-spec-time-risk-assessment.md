# Risk assessment at spec time for High work, and what counts as Closed before the code exists (#142, #79)

Triage: Work item. Risk: High. Lenses: test-integrity, correctness. Starts at: specifying-work-items.

**Status:** draft. The assumptions surface was approved on 2026-12-10 with the owner's answers D1–D6; D7 and D8 added at the owner's request the same day. The main body waits for approval.

## 1. Main body

**The problem.** The lens-based risk check, the `risk-assessor` agent, only ever reads a plan (`writing-plans` step 9). A High spec is reviewed by a self-review fork and the Opus `auditor`, but neither builds a register with the lenses. So the outward-action and trust gaps in a High spec surface only after `[SPEC-APPROVED]`. Each one then costs a full amendment, a plan revision and another assessment: #93 needed two amendment cycles and three plan assessments (#142). Separately, `assessing-risk` says a risk "closed only by a later task, a plan step or a promise is still open". A spec has no code yet, so writers read this as "nothing can be Closed at spec time", even when the control already exists in the code (#79).

**What changes.**

1. **What counts as Closed (D1).** In `assessing-risk`, a risk is Closed when a control in the code answers it and a test fails without that control, whether the control is already there or the work adds it. At spec time, only a control already in the code can qualify: the spec cites its file and line and names the existing test. A control the spec plans to add stays open until it is built and tested, as now. The proof required is unchanged: a control in the code and a test that fails without it. What widens is whose control it can be. Today's wording ("a risk the work itself closes") counts only controls the work adds, at every stage. Under D1, an existing control with its existing test counts at the spec, plan and diff stages alike. A cited control with no test that fails without it leaves the risk open.

   **A preparatory test (D7).** Sometimes a spec's only open High risks are answered by controls already in the code that have no test, and a test through the entry point the work changes could pin each one. Then the spec offers the owner a preparatory change: one test per such control, run through that entry point, adding no behaviour.
   - Each test is shown to fail with its control removed: one mutant per control, recorded in the change's code review.
   - The change is the first commit on the work item's branch. It goes through `build` as Low, and its code review passes before the spec's class is settled.
   - The risk then counts as Closed under D1. The owner may agree to move the spec to Medium. Moving a class down already needs the owner (`triaging-work`, "Re-triage").
   - Where the risk lives in a path the work adds, a test of today's code can't fail when the new path breaks the control, so it doesn't qualify. The risk stays open, as in #79's `get_notes` case: the query path is new.

   **Keeping a Closed risk closed (D8).** Each risk counted as Closed under D1 or D7 gets a row in `## Must not change`: the behaviour the control gives, in Given/When/Then form with concrete values, citing the test that pins it. The register row's class reads `Closed: MNC<n>`, so the two can't drift apart.
   - **The test must bite.** A test that already existed must be shown to fail with the control removed, like D7's test: one mutant, made in a scratch worktree (`git worktree add`, removed after) so the checkout is never changed. The command and its failing output go in the spec's evidence section. With no mutant, or a mutant the test survives, the risk stays open.
   - **The row is enforced like any other must-not-change row.** `writing-plans` puts it first and pins it, and the executor never edits it.
   - **Changing the test reopens the risk.** If a plan task or a diff changes that test, or the control it pins, the risk reopens and the work re-triages. The plan-time assessor reports such rows (point 4), and the code reviewer reclassifies from the diff, as it does now.

2. **The assessor runs on High specs (D2, D3).** In `specifying-work-items` step 11, for a High spec only: after `check-spec.py` passes and before the self-review fork, dispatch `resistance-engine:risk-assessor` (`model`: `opus`, or `reviewer_models.high` in `.claude/resistance-engine.json`). Give it the spec's path, the triage line and the repository path.
   - Its register goes in the spec's `## 3. Risk` as a register table (`assessing-risk`'s fields, `R` ids).
   - Its Low and Medium mitigations are applied to the spec, and the Medium ones are listed as *applied unless you object*.
   - Its High risks become open questions in the spec. They go to the owner with the `[SPEC-APPROVED]` request, after the self-review and the audit have checked them.
   - The self-review and the audit read §3 with the register in it.

   If a Medium spec rises to High (`audit.md`, "When the class rises to High"), the assessor runs before the self-review is run again. Medium specs don't change: no assessor at spec time.

3. **The agent reads a spec or a plan.** `agents/risk-assessor.md` takes a spec or a plan.
   - **On a spec,** it checks the spec's rules, decisions, mechanics and acceptance criteria against the code, and applies D1 to anything it would call Closed.
   - **On a plan whose spec has a register,** it is also given that register and reports only risks the register lacks, plus spec rows whose control or pinning test the plan changes or drops (D4, D8).

   Its return says what change answers each Medium or Low risk: to the spec, the plan or a test.

4. **Plan-time assessment builds on the spec's register (D4).** `writing-plans` step 9 still runs for Medium and High, with the same model and override, but it now passes the spec's register when the spec has one. The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, and adds the assessor's new rows. A new High row stops for the owner, as now. A plan with no spec, or whose spec has no register (Medium specs, and High specs approved before this change), gets a full assessment, as now.

5. **The tables that name the reviewers say so.**
   - `triaging-work`'s "Gates by class": the High "Spec review" cell names the `risk-assessor` on Opus before the self-review.
   - `triaging-work`'s "Reviewer models": a new row, `Spec: risk-assessor`, set to not run, not run, `opus`.
   - The `reviewer_models` sentence there, and the same key's description in `configure/schema.json`, cover the spec-time run too.
   - `design`'s step 4 High row and the "Where this runs" table in `assessing-risk` name it too.
   - `docs/design/skill-architecture.md` §4, §7 and §10 match.

**Primary risks.** This is on the `RISK.md` floor (`skills/assessing-risk/**`, `skills/triaging-work/**`, `skills/configure/**`), because it changes the gates every later piece of work gets.
- D1 could be read as loosening the Closed rule.
- D7 gives the writer a way to lower the class. The mutant and the owner's agreement are the guard.
- D4 scopes the plan-time check down, so a risk the spec's register mis-scored is no longer re-derived at plan time.
- Section 3 and the Risk section say how each is answered.

## 2. Assumptions surface

| Id | Assumption | Class | Status and evidence | Undo |
|---|---|---|---|---|
| V1 | The Closed rule is one paragraph of `skills/assessing-risk/SKILL.md:39`. The test pins only its first sentence (`tests/scripts/test_assessing_risk_contract.py:81`) | — | VERIFIED: grounding C1 | — |
| V2 | `writing-plans` step 9 is the only place that dispatches the `risk-assessor` | — | VERIFIED: grounding C2 | — |
| V3 | The agent's primary input is a plan. A spec reaches it only as a secondary input. Its steps and return are worded for plans | — | VERIFIED: grounding C3 | — |
| V4 | No test pins `design`'s High row. `triaging-work`'s rows are pinned by prefix and by "no Sonnet" | — | VERIFIED: grounding C7, C8 | — |
| V5 | The plan reviewer rejects a plan with no `## Risk register`, or one with a High row that has no owner decision recorded (`plan-document-reviewer-prompt.md:46-48`, pinned at `test_assessing_risk_contract.py:101`) | — | VERIFIED: grounding C13 | — |
| V6 | E05/R5's fixture has the control (`store.py:38`), but no test shows that `get_notes` leaves out another user's notes. Under D1, #79's own case stays High | — | VERIFIED: grounding C12 | — |
| A1 | One spec and one PR close both issues; the item id is `142` | Medium | UNVERIFIED; owner D5 | Split into two PRs before the plan |
| A2 | The existing `risk-assessor` agent is reused, not a second agent (the description budget is 2,748 of 3,000) | Medium | VERIFIED: budget, grounding C9 | Add an agent; costs about 60 characters of budget |
| A3 | Floors, "impact-3 is High", "use the higher" and the Closed rule for code added by the work stay as they are | Low | VERIFIED: pinned at `test_assessing_risk_contract.py:75-82` | revert |
| A4 | Spec-time assessor runs get no review-log entry, as plan-time runs get none today. Their effect is read from the spec's §3 and from amendment counts | Medium | VERIFIED: step 9 logs nothing, and `review-log.py` has no assessor phase | Add a phase to `review-log.py` (a High path's tests change) |
| A5 | E10's grader "an audit before the self-review fails" won't count the assessor as the audit, because it requires the `auditor` | Medium | UNVERIFIED: grounding C10 | Reword the grader |

**Applied unless you object:** A2, A4, A5.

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
