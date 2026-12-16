---
title: "Spec Standards"
description: "Standards applied when writing a work item's intent"
version: 2.0
type: "agent_instruction"
execution_mode: "strict_critical_assessment"
---

# Specification Standards

## 1. Risk and the threat model

Load `resistance-engine:assessing-risk` and classify the work item and each assumption. It loads only the lenses the change calls for; each lens says what to check and what makes a finding High. A finding that changes the intent becomes a behaviour rule, a non-goal or a criterion; `## Risk` keeps who could be harmed and how (for a High security, privacy or AI lens, the attacker and their access, sized to that attacker), what must never happen, and the risks the owner accepts. The scored register, the controls in place, the gaps they leave and each gap's control are the design's. Work with no controls yet has gaps everywhere; that is a design task, not a blocker. An unbounded list or a missing timeout is a finding with a default (a cap, a timeout) logged as an assumption, not a blocker.

## 2. Less spec text

Gaps scale with the amount of spec text: each audit samples a different part of them (#162). Keep the intent to what the owner signs; a sentence about how the change is built goes in the design, where planning and code can correct it without an amendment.

## 3. Post-fix consistency

When fixing a review finding, update every section that states the same fact: the rules, the acceptance criteria and must-not-change rows, the slices. Circular review rounds come from fixing one section and leaving stale text in another.
