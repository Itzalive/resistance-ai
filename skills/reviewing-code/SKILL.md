---
name: reviewing-code
description: Requests a code review of a diff and handles its feedback. Loaded by build and executing-plans, and when review feedback arrives.
user-invocable: false
---

# Reviewing Code

Dispatch resistance-engine:code-reviewer subagent to catch issues before they cascade. The reviewer gets precisely crafted context for evaluation — never your session's history. This keeps the reviewer focused on the work product, not your thought process, and preserves your own context for continued work.

**Core principle:** Review early, review often.

## When to Request Review

**Mandatory:**
- At plan end in `executing-plans` (checkpoint reviews cover tasks during execution)
- After completing major feature
- Before merge to main

**Optional but valuable:**
- When stuck (fresh perspective)
- Before refactoring (baseline check)
- After fixing complex bug

## How to Request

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
- **A stale entry** is not an issue. Note it for `ship`, which removes it.

**1c. Note the triaged risk class:**

Take the class the work was triaged or specified with (the spec's `## Risk`, the plan's
**Risk** line, or the PR description), or "not classified". The reviewer reclassifies from
the diff with `resistance-engine:assessing-risk`; a diff above its triaged class goes back to
the owner before merge, whatever its size or label.

**2. Dispatch code-reviewer subagent:**

Use Task tool with resistance-engine:code-reviewer type, fill template at [`references/code-reviewer.md`](references/code-reviewer.md)

**Placeholders:**
- `{WHAT_WAS_IMPLEMENTED}` - What you just built
- `{PLAN_OR_REQUIREMENTS}` - What it should do
- `{BASE_SHA}` - Starting commit
- `{HEAD_SHA}` - Ending commit
- `{DESCRIPTION}` - Brief summary
- `{ARCH_CHECK_OUTPUT}` - The architecture check's output from step 1b, "no architecture model", or "not run for this review"
- `{TRIAGED_RISK}` - The class from step 1c, with the lenses already loaded, or "not classified"

**3. Act on feedback** (from this reviewer or any other, including a person on the PR): read [`references/receiving.md`](references/receiving.md) before changing code for it.
- A risk escalation (the diff is above its triaged class) stops the merge until the owner
  has seen it; the higher class's steps (spec, threat model, survivability) run first
- Fix Critical issues immediately
- Fix Important issues before proceeding
- Note Minor issues for later
- Push back if reviewer is wrong (with reasoning)

## Example

```
[Just completed Task 2: Add verification function]

You: Let me request code review before proceeding.

BASE_SHA=$(git log --oneline | grep "Task 1" | head -1 | awk '{print $1}')
HEAD_SHA=$(git rev-parse HEAD)

[Dispatch resistance-engine:code-reviewer subagent]
  WHAT_WAS_IMPLEMENTED: Verification and repair functions for conversation index
  PLAN_OR_REQUIREMENTS: Task 2 from docs/plans/deployment-plan.md
  BASE_SHA: a7981ec
  HEAD_SHA: 3df7661
  DESCRIPTION: Added verifyIndex() and repairIndex() with 4 issue types

[Subagent returns]:
  Strengths: Clean architecture, real tests
  Issues:
    Important: Missing progress indicators
    Minor: Magic number (100) for reporting interval
  Assessment: Ready to proceed

You: [Fix progress indicators]
[Continue to Task 3]
```

## Integration with Workflows

**Executing Plans:**
- Checkpoint reviews cover tasks during execution
- This review covers the whole branch at plan end

**Ad-Hoc Development:**
- Review before merge
- Review when stuck

## Red Flags

**Never:**
- Skip review because "it's simple"
- Ignore Critical issues
- Proceed with unfixed Important issues
- Argue with valid technical feedback

**If reviewer wrong:**
- Push back with technical reasoning
- Show code/tests that prove it works
- Request clarification
