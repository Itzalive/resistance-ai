---
name: explore
description: Settles what to build when a request is unclear, has several directions, or is an epic. Asks the questions that decide scope, then writes the epic. No code.
---

# Explore

Settle the scope before anything is designed or built. Explore writes no code and no plan: building on an unsettled scope is where most rework comes from.

## Steps

1. **Triage.** If the work has no triage record (the epic header, the work item or the PR description), load `resistance-engine:triaging-work`. If it isn't **Epic or unclear**, go where triage says (`design` or `build`), and stop here.

2. **Read before asking.** Read the code and docs the request touches, so you ask only what the repository can't answer.

3. **Find what's unsettled.** Who it's for, the problem it solves, what done looks like, and what's out of scope. Ask the owner the questions that decide these, a few at a time, most decisive first, each with your recommended answer. When there are several directions, lay out two or three with their trade-offs and recommend one.

4. **Re-triage once the scope is clear.** If it turns out to be one feature or one work item, update the triage record and load `resistance-engine:design` (or `resistance-engine:build` if it's Small, Trivial or a Low work item), and stop here.

5. **Write the epic.** For work that spans several features, load `resistance-engine:specifying-epics`. It ends at the owner's `[EPIC-APPROVED]`.

6. **Hand off.** Put the triage line in the epic header, then load `resistance-engine:design`.

## Throughout

- **When the run stops in this phase** (it waits for the owner's approval or answer, or is abandoned), load `resistance-engine:recording-runs` and write the run record before your final message. A hand-off to another phase writes none: the skill that ends the run writes it.
- **After compaction,** load this skill again. The triage record and the epic file say which step you're at.
