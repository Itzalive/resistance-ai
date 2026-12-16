# Building on the spec's closed risks

Loaded at step 9 when the spec has `## Closed risks`. The spec keeps no scored register (#162): its risks are behaviour rules, non-goals, criteria, accepted risks and known issues. The plan's assessor scores every risk again; the spec's known issues and accepted risks are its input, and a High row the spec's decision log or accepted risks already decide is decided.

- Give the assessor the spec's `## Closed risks` with the plan. It also reports each one whose control, test or call path from the entry point the plan changes or drops (`resistance-engine:assessing-risk`, closed risks). A Closed row it reopens re-triages the work.
- The plan's `## Risk register` carries each closed risk by its `MNC` id as Closed. A new High row stops for the owner (step 9), and needs a recorded owner decision before execution starts.
- A risk the plan newly counts Closed by a control already in the code needs your own mutant, with its output in the plan, and a must-not-change row in the plan (`resistance-engine:assessing-risk`, closed risks). A must-not-change row the plan adds goes in a `## Must not change` section after the header, or after `## Assumptions` when there is one, numbered on from the spec's last `MNC` id. A risk the spec already closed is carried by reference: its must-not-change test runs first, like every other.
