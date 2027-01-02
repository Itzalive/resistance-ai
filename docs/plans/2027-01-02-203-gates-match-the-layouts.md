# Specs and plans that follow the skills pass their gates

**Goal:** a spec or plan laid out as the skills say passes `phase-gate.py` without the owner pasting in a fix (#203).

**Spec:** none — decisions applied: none

**Architecture:** no model

**Open decisions:** none — assumptions: A1, A2

**Size:** 2 tasks in 1 group, 2 entry paths (`phase-gate.py spec`, `phase-gate.py plan`); owner's limit: none

**Trust boundary:** unchanged

**Risk:** Low — lenses: ai-and-model, test-integrity

**Confidence:** 95%

## Approach

- **The skills change, not the gate.** `phase-gate.py` fails on a register table it can't read because one may hide an undecided High row. Teaching it to skip a threat model table would weaken that, so the threat model gets its own `## Threat model` section.
- **The spec template asks for the item id in the title,** the first place `names_item` looks.
- **`check-plan.py` reports a register table with no Class column.** Every plan runs it before the Alignment line, so the plan session finds the fault itself. Rejected: telling each phase session to run its own gate before it reports. That needs the creator's session id in more handovers, and since #206 the spec session already runs the spec gate itself.

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | The Class check applies to every plan that has a register, also in one session | Low | No plan in `docs/plans` has such a table | Drop the check from `check-plan.py` and its tests |
| A2 | A register written as prose, with no table, still passes `check-plan.py`, though the plan gate fails it | Low | Not seen in a run | Add the check |

## Callers and blast radius

`survivability` and `reviewing-code` read the register's risk rows and the trust-boundary table, not the threat model. `tests/scripts/test_specifying_work_items_response_contract.py` pins the threat model sentence and moves with it.

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–2 | the gates and the two skills' layouts | yes |

### Task 1: A plan with a threat model passes the plan gate

**Covers:** none, no spec: #203's first layout
**Files:** `skills/writing-plans/SKILL.md`, `skills/writing-plans/scripts/check-plan.py`, their tests
**Callers:** none
**Decisions:** A1, A2
**Tests:** a threat model table in the section the skill names passes the gate; the same table under the register still fails it, and `check-plan.py` reports it.

### Task 2: A spec with the template's title passes the spec gate

**Covers:** none, no spec: #203's second layout
**Files:** `skills/specifying-work-items/references/spec-template.md`, its tests
**Callers:** none
**Decisions:** none
**Tests:** the template's own example title, put in a spec, passes the gate.
