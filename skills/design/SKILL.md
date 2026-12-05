---
name: design
description: Design phase. Use when a feature, or a work item with behaviour decisions, needs a spec before it is built. Triages first; gates scale with the risk class.
---

# Design

Settles what to build before `build` starts: the architecture where an epic needs one, the feature order, and the specs. Gates scale with the recorded risk class, so a Medium work item gets a one-pass spec with defaults applied, and a High one gets the owner's answers and approval section by section.

## Steps

1. **Triage.** If the work has no triage record (the issue, the epic or spec header, or the PR description), load `resistance-engine:triaging-work`. If the record says "Epic or unclear", load `resistance-engine:explore` instead. If it says Small, Trivial or a Low work item with no behaviour decisions, load `resistance-engine:build` instead.
2. **Architecture**, only when an approved epic has no architecture model yet, or a later stage asks for the model to change: load `resistance-engine:defining-architecture`. The next stage reads its approval from the change files.
3. **Feature order**, only when an epic has several features: load `resistance-engine:planning-features`. Its feature map orders the features by open questions and cost.
4. **Feature design**, when the work is a feature: load `resistance-engine:specifying-features`. It splits the feature into shards; each shard is a work item for step 5.
5. **Spec**, for each work item that is Medium or High, or Low with behaviour decisions: load `resistance-engine:specifying-work-items`.
   - **Medium:** written in one pass with defaults applied and listed for the owner; the work doesn't wait for answers. Self-review against the manifest.
   - **High:** the owner answers the High questions and approves each section before the spec is final; self-review, then the independent audit (`APPROVED - INDEPENDENT AUDIT`).
6. **Hand over to build.** When the spec is approved (or, for Medium, written and reviewed), load `resistance-engine:build` for the next work item. Record the spec path in the work item so `build` finds it.

A stage loaded on its own (from its description, or by name in a repo's `AGENTS.md`) triages first too, so entering partway is safe.

## Gates by class

| Gate | Low | Medium | High |
|---|---|---|---|
| Spec | only with behaviour decisions | one pass, defaults applied | owner answers, section approval |
| Owner | reads the Low entries in the PR | reads the *applied unless you object* list | answers and approves before anything irreversible |
| Spec review | — | self-review | self-review, then independent audit |

## After compaction

Load this skill again. The epic, feature map or spec header holds the triage record and the approval markers (`[EPIC-APPROVED]`, `[ARCH-APPROVED]`, `[FEATURES-APPROVED]`, `[FEATURE-APPROVED]`, `[SPEC-APPROVED]`); resume at the first step whose marker is missing.
