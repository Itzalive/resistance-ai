---
title: "Default Epic Grading Rubric"
description: "Binary grading rubric for the specifying-epics skill."
version: 1.0
type: "grading_rubric"
strictness_level: "absolute"
---

# Epic Grading Rubric

Every epic spec must pass every item below before the handoff to
`defining-architecture` begins.

Contents: 1. Scope and Sharding · 2. User Identity and Problem Statement · 3. Business Rules · 4. Assumptions Surface ·
5. Acceptance Criteria · 6. Success Metrics · 7. Product Cleanliness · 8. CIA Threat Surface · 9. Capabilities ·
10. Risks and Decision Log · 11. Future Work

## 1. Scope and Sharding

- [ ] Is the epic atomic — one coherent value stream, not multiple independent user
      journeys bundled together?
- [ ] Does the MoSCoW scope's Won't Have name exclusions explicitly, not empty or vague?
- [ ] If sharding is evaluated, is the result recorded in workflow state without requiring
      a standalone section in the epic body?

## 2. User Identity and Problem Statement

- [ ] Does every user story name a specific user type (not "the user", "all users", or
      "internal teams")?
- [ ] Does every user story state a job-to-be-done (not just a feature request)?
- [ ] Does the problem statement name who has the problem, what the problem is, and why
      it matters?
- [ ] Does the problem statement explain why the problem is worth solving now?

## 3. Business Rules

- [ ] Are business rules stated at product level with no code references, file paths, or
      implementation mechanics?
- [ ] Does every business rule have a named owner (product, legal, operations, or
      compliance)?
- [ ] Are all business rules unambiguous and internally consistent?

## 4. Assumptions Surface

- [ ] Is every assumption in the spec explicitly named?
- [ ] Is every assumption marked VERIFIED (with evidence) or UNVERIFIED, with its class? Does every High
      UNVERIFIED assumption block, and every Low or Medium one carry a default?
- [ ] Are there no silent assumptions embedded in user stories or acceptance criteria?

## 5. Acceptance Criteria

- [ ] Are all acceptance criteria in `Given / When / Then` form?
- [ ] Are all criteria behavioral and user-perspective (not implementation assertions)?
- [ ] Does each criterion verify a rule or story already stated in the main body?
- [ ] Can each criterion be evaluated by a product manager without reading the codebase?

## 6. Success Metrics

- [ ] Does the epic spec include at least one success metric?
- [ ] Are metrics outcomes (not outputs or feature existence)?
- [ ] Are metrics falsifiable — can they show failure, not just success?

## 7. Product Cleanliness

- [ ] Does the spec contain zero implementation detail (no code, no file paths, no
      architecture decisions)?
- [ ] Does the spec contain zero repository verification?
- [ ] Does the spec contain zero performance, deployment, or infrastructure constraints?

## 8. CIA Threat Surface (Product Level)

- [ ] Is the `## Threat surface (CIA — product level)` section present?
- [ ] At Low and Medium, does each pillar have at least one product-level line? (The next
      three items apply at High.)
- [ ] At High, does Confidentiality name the data categories this epic introduces or exposes and
      state who is and is not permitted to see them, as product rules?
- [ ] At High, does Integrity name the product invariants that must hold and the blast radius if
      violated, without naming implementation mechanisms?
- [ ] At High, does Availability name the user impact and business or regulatory expectations if
      this capability is unavailable, without specifying infrastructure?
- [ ] Is each CIA pillar framed as product rules, not as implementation assertions or
      architecture decisions?
- [ ] Has the Greenfield Exception been explicitly stated if this epic introduces a
      net-new data or access surface with no prior constraints?

## 9. Capabilities

- [ ] Does each capability name the business rules and ACs it owns, the value it brings
      (the success metric or MVP criterion it moves), its MoSCoW, its known product risks
      and its product dependencies on other capabilities?
- [ ] Is every epic AC in exactly one capability?
- [ ] Is no capability a technical task or a stage of delivery, and is none sized to a spec
      session?
- [ ] Is each capability independently understandable without reading the others?

## 10. Risks and Decision Log

- [ ] Does the Risks section open with the class and lenses from the triage line, and each
      lens's findings at product level?
- [ ] Is the decision log the template's append-only table, with a changed decision as a new row
      naming the one it supersedes, and defaults citing their assumption ids?

## 11. Future Work

- [ ] Does the future work section name downstream product features this epic implies?
- [ ] Does it surface user expectations that will arise after this epic ships?
