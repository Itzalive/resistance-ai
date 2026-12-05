---
name: explore
description: Explore phase. Use when the scope or users aren't settled, a request is unclear, or there are several directions. Triages first, then defines the epic with the owner.
---

# Explore

For work that isn't ready to design: an idea, an initiative, or a request whose scope, users or direction isn't settled yet. It ends with an approved epic that `design` can take, or with the owner deciding the work is smaller than it looked. No code is written in this phase.

## Steps

1. **Triage.** If the work has no triage record, load `resistance-engine:triaging-work`. If triage says the work is a feature or smaller, load the phase it names (`design` or `build`) instead.
2. **Discover with the owner.** Ask what the request leaves open: who the users are, what they need, what is out of scope, what success looks like. Ask the questions together, owner decisions first, with your proposed default beside each, so the owner can answer in one reply.
3. **Epic.** Load `resistance-engine:specifying-epics` to write the epic from the answers. It carries the epic's section approvals and review.
4. **Hand over to design.** When the epic is approved (`[EPIC-APPROVED]`), load `resistance-engine:design`: it decides the architecture, then orders the features.

If discovery shows the work is one feature or smaller, record the new size in the triage record and go to `design` or `build`.

## After compaction

Load this skill again. The epic file's header holds the triage record and its approval marker; with no epic file yet, resume at step 2 from the questions already answered in the conversation or the issue.
