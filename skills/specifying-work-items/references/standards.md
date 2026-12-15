---
title: "Spec Standards"
description: "Standards applied when writing a work item's intent"
version: 2.0
type: "agent_instruction"
execution_mode: "strict_critical_assessment"
---

# Specification Standards

## 1. Risk and the threat model

Load `resistance-engine:assessing-risk` and classify the work item and each assumption. It loads only the lenses the change calls for; each lens says what to check and what makes a finding High. Record the class, lenses and findings in `## Risk`.

Write a `## Threat model` when the class is High under the security, privacy or AI and model lens, and size it to the attacker: name the attacker and the controls already in place against them first (human review of the output counts), then the gap each of confidentiality, integrity and availability is left with. Add mechanism only for a gap, and design it in the design document, not the intent. Work with no controls yet has gaps everywhere; that is a design task, not a blocker. For Low and Medium work, the lens findings in `## Risk` are enough; an unbounded list or a missing timeout is a finding with a default (a cap, a timeout) logged as an assumption, not a blocker.

## 2. Less spec text

Gaps scale with the amount of spec text: each audit samples a different part of them (#162). Keep the intent to what the owner signs; a sentence about how the change is built goes in the design, where planning and code can correct it without an amendment.

## 3. Post-fix consistency

When fixing a review finding, update every section that states the same fact: the rules, the acceptance criteria and must-not-change rows, the slices. Circular review rounds come from fixing one section and leaving stale text in another.
