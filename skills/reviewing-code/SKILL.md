---
name: reviewing-code
description: Requests code review from the code-reviewer agent and acts on feedback. Loaded by build and executing-plans, and when feedback arrives.
user-invocable: false
---

# Reviewing Code

Dispatch the `resistance-engine:code-reviewer` agent to catch issues before they cascade. The reviewer gets precisely crafted context for evaluation, never your session's history. This keeps it focused on the work product, not your thought process, and preserves your own context for continued work.

## Before you start

If the work has no triage record (the spec header, the plan's **Risk** line or the PR description), load `resistance-engine:triaging-work` first.

## When to review

- Every change, before it is merged or a PR opens, whatever its tier: `build` runs it for a change with no plan, `executing-plans` at plan end. It is where a change triaged too low is caught.
- Checkpoint reviews during plan execution are `executing-plans`' own; this skill reviews the whole branch.
- Also useful when stuck, before a large refactor, or after fixing a complex bug.

## How to request

**1. Get git SHAs:**
```bash
BASE_SHA=$(git rev-parse HEAD~1)  # or origin/main
HEAD_SHA=$(git rev-parse HEAD)
```

**1b. Run the architecture check (before the whole-branch review at plan end, and before
any review that precedes a merge; not before per-task or batch reviews):**

Only where the repository has an architecture model: its model folder (`docs/architecture`
unless the overlay `ARCHITECTURE_DESIGN.md` names another) holds a `.c4` file other than
`c4.c4`. With no model, skip this step.

Run the overlay's `deps-command`, then:

```bash
node <skills-dir>/defining-architecture/scripts/architecture-delta.mjs check --repo . --model <model> --deps <deps-file> --separator <separator>
```

Give the reviewer the whole output as `{ARCH_CHECK_OUTPUT}`.
- **A breach not in the known gap is a Critical issue.** Fix it in code, or hold the merge
  and hand a diff request to `defining-architecture`. Never resolve it by adding a
  known-gap entry in the branch.
- **Exit 2** stops the request with the tool's error.
- **A stale entry** is not an issue. Note it for `ship`, which
  removes it.

**1c. Note the triaged risk class:**

Take the class the work was triaged or specified with (the spec's `## Risk`, the plan's
**Risk** line, or the PR description), or "not classified". The reviewer reclassifies from
the diff with `resistance-engine:assessing-risk`; a diff above its triaged class goes back to
the owner before merge, whatever its size or label.

**1d. Self-check in a fork.** Before the reviewer, start a conversation fork (the Agent
tool with `subagent_type: fork`) to read the diff against the plan or requirements and
return what it would flag: a missed requirement, a debug leftover, a test that doesn't
prove its behaviour. It reuses the cached context and edits nothing; fix what it finds,
then go on. If forks are unavailable, do the check in context. Log each round with
`resistance-engine:recording-runs` as `--skill reviewing-code --phase CODE_SELF_REVIEW
--independence self`, `PASS` when it found nothing and `FAIL` with its findings otherwise,
so the retrospective counts it as self-review, not as a plan's.

**2. Dispatch the code-reviewer agent on Opus:**

Use the Agent tool with the `resistance-engine:code-reviewer` type and `model: opus`,
whatever the class: it is the final gate, and its findings show whether the gates skipped
earlier were right. Fill the template in [`code-reviewer.md`](code-reviewer.md).

**Placeholders:**
- `{WHAT_WAS_IMPLEMENTED}` - What you just built
- `{PLAN_OR_REQUIREMENTS}` - What it should do
- `{BASE_SHA}` - Starting commit
- `{HEAD_SHA}` - Ending commit
- `{DESCRIPTION}` - Brief summary
- `{ARCH_CHECK_OUTPUT}` - The architecture check's output from step 1b, "no architecture model", or "not run for this review"
- `{TRIAGED_RISK}` - The class from step 1c, with the lenses already loaded, or "not classified"
- `{HIGH_FIX}` - For a bug fix on the High fix route, the quoted source with its file and line or commit, and what the session answered for each of `high-fix.md`'s seven conditions; or "not on the High fix route"
- `{RECORDED_REASONS}` - Every `accepted` fault (`faults` with outcome `accepted`: point, fault and reason) and every `mnc_changes` reason in this work item's `CHECKPOINT_REVIEW` and earlier `CODE_REVIEW` entries, plus each must-not-change test (`mnc_tests`) changed since its checkpoint with the reason for the change, which you log on this review's entry with `--mnc-change`; or "none" (#144)
- `{CLOSED_RISKS}` - The spec's and each plan's paths, then each risk the spec's `## Closed risks` and each plan's `## Risk register` record as Closed by a control already in the code, copied with its must-not-change row, entry point and commit, values quoted as written (`resistance-engine:assessing-risk`, closed risks), or "none"

**3. Log the review.** Load `resistance-engine:recording-runs` and append one entry per
round: `--skill reviewing-code --phase CODE_REVIEW`, the verdict, the reviewer model,
`--independence fresh-context`, `--risk-class` (the class from step 1c; the reviewer's
class when it escalated), and one `--finding` per issue the reviewer raised.

**4. Act on feedback:**
- A risk escalation (the diff is above its triaged class, or a carried Closed risk reopened), or a row under the reviewer's **Closed rows since approval** heading, stops the merge until the owner
  has seen it, or, for a listed row, confirmed it; for an escalation, the higher class's steps (spec, threat model, survivability) run first. A bug fix that escalates to High is checked for the High fix route first (`resistance-engine:triaging-work`)
- A failed condition under the reviewer's **High fix conditions** heading takes the fix off the High fix route: it goes to `resistance-engine:design`, and no more of it is written
- Fix Critical issues immediately
- Fix Important issues before proceeding
- Note Minor issues for later
- Push back if reviewer is wrong (with reasoning)
- After three review rounds, explicitly consider stepping back to the spec or design rather
  than looping: findings that keep coming usually mean a missing rule or a wrong approach,
  which another fix round won't cure. Continue only if the rounds are clearly closing in.

For how to weigh and answer feedback, whether from this reviewer, the owner or a reviewer on GitHub, load [references/receiving.md](references/receiving.md).
