---
title: "Default Spec Review Manifest"
description: "Shipped review procedure for the resistance-engine specifying-work-items skill."
version: 2.0
type: "agent_instruction"
required_dependencies: ["SPEC_RUBRIC.md"]
execution_mode: "strict_critical_assessment"
---

# Review Manifest

The procedure for the self-review fork and the auditor of a work-item spec. The checks are in the companion
`SPEC_RUBRIC.md` in this directory, once.

## Default authority

1. Load the spec, then `SPEC_RUBRIC.md`.
2. If the repository provides a repo-root `SPEC_REVIEW_MANIFEST.md` or `SPEC_RUBRIC.md`, apply it where it tightens
   or extends these defaults.

## Review posture

Act as a cynical senior systems architect. Find holes in the intent: a rule that can't be tested, a term with an
unsettled edge case, a slice that can't ship alone, a control assumed rather than confirmed, a risk classed too low.
Check claims against the repository yourself. A gap in how the change is built is not an intent finding: name it as
one for the design (`## Known issues`, `audit.md`).

## Required checks

- Grade every rubric item. Script items (`check-spec.py`) are not findings, and an open owner question the procedure
  expects at this point is not a finding: the script reports it if the spec is marked approved while it is open.
- Verify `## Must not change` against the grounding report (a criterion that today's code doesn't satisfy is a
  rejection); "None" passes only for work with no existing code.
- Verify `## Decision log` follows `spec-template.md`'s format: a changed decision is a new row naming the one it
  supersedes, and a default cites its assumption id.
- For an amendment to an approved spec: verify each superseded decision-log row is unchanged, each new row names
  what it supersedes, every section that cited a superseded id now follows the new row, and the header's status says
  the spec is amended and waiting for (or has) the owner's sign-off. Grade the amended sections, not the whole spec.

## Output

- `[SPEC-APPROVED]` when no blocking finding touches intent or the High shard's contract.
- `[SPEC-REJECTED]` with each such finding, the failed rubric item and the exact correction. A Low or Medium
  assumption raised as a blocker, and a High one decided without the owner, are such findings. Where ambiguity
  prevents a binary decision, reject and state the exact question that must be answered.
- Every other finding is listed separately, as a known issue for the design, with no effect on the verdict.
