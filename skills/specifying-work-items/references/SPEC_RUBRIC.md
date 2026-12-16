---
title: "Default Spec Review Rubric"
description: "Binary grading rubric for the resistance-engine specifying-work-items skill."
version: 2.0
type: "grading_rubric"
strictness_level: "absolute"
---

# Specification Grading Rubric

The spec is the work item's intent (#162). Grade every item; each is binary. `check-spec.py` already checks the
required sections, the `Status:` and `Shards:` lines, Given / When / Then form, complete assumption entries, a
named attacker in `## Risk` where the lenses need one, decision ids that resolve, open questions under an approved status, and paths
cited in capability grounding: don't raise them as findings. Grade the intent only: the register, the controls and
the tests are the design's, and their absence here is not a finding.

## 1. Scope and shards

- [ ] Do the triggers in `shards.md` (this directory) hold for the `Shards:` result: two or more independent
      subsystems, a refactor mixed with a behaviour change, a part that can't be reviewed, tested or reverted alone,
      more than about eight decisions or more than one design document expected, or a High part beside ordinary ones?
- [ ] Is each slice shippable and testable on its own, and does each acceptance criterion belong to a slice?
- [ ] For the High shard of a split, does `## Behaviour rules` hold the interface contract the other shards respect?

## 2. Intent, not design

- [ ] Does the spec state what changes for users, in runtime terms, without saying how it is built? A line that can
      change without changing what a user can do or see is design and belongs in `writing-plans`' document.
- [ ] Are the behaviour rules complete enough to test, and is every term a rule, gate or criterion depends on defined
      once, in terms an agent can apply (a path, a prefix, a count, a state), including empty, overlapping and
      out-of-scope cases?
- [ ] For synchronization, projection, event-driven or state-driven work, do the rules name the source, target,
      trigger, mapping, state rules, and what happens on replay, retry and failure?
- [ ] Are acceptance criteria binary, limited to verifying the rules, checkable by an automated test, and free of
      build, lint, static-inspection and manifest checks?
- [ ] Do `## Non-goals` name what adjacent items or later work own?

## 3. Grounding and risk

- [ ] Does capability grounding say what users can do today, and is every existing control the intent relies on
      confirmed with its file and symbol? "Already handled by an existing control" with no confirmation is a risk
      claim, not a control.
- [ ] For work on existing code, does `## Must not change` list `MNC1`…`n` in `Given / When / Then`, each a
      user-visible behaviour with concrete values that the grounding report confirms today's code has ("None" for
      work with no existing code)?
- [ ] Does `## Risk` match the evidence: a `RISK.md` area or a one-way door (stored shape, deletion, external
      contract, anything sent out) is High whatever its size?
- [ ] Does `## Risk` say who could be harmed and how (for a High security, privacy or AI lens, the attacker and
      their access), what must never happen, and which risks the owner accepts? And is every must-never-happen item a
      rule or criterion that checks it?
- [ ] Does it surface the blast radius of failure, and are failure states explicit rather than advisory?
- [ ] Does it fail closed on High-risk ambiguity instead of inventing what is missing?
- [ ] Does every assumption carry a class, evidence and undo, with only High ones blocking, Low and Medium ones
      decided with a default, and Medium ones listed for the owner?

## 4. Decisions and amendments

- [ ] Does the spec end with `## Decision log` in `spec-template.md`'s format (this directory), append-only, with
      every owner decision and every gate-changing default as a row, a changed decision as a new row naming the one it
      supersedes, defaults citing their assumption id, and rules citing the decision ids they apply?
- [ ] For an amendment: is each superseded row unchanged, does every section that cited it follow the new row, and
      does the header's status name the amendment and its sign-off?
