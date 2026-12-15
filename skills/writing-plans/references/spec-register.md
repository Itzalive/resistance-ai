# Building on the spec's risk register

Loaded at step 9 when the spec has a risk register: `## Risk`'s table, with `R` ids. Every High spec has one, and so does any spec that counts a risk Closed by a control already in the code. With no spec, or a spec with no register, the assessor does a full assessment, as before.

- Give the assessor the spec's register with the plan. It reports only the risks the register lacks, plus spec rows whose control, test or call path from the entry point the plan changes or drops (`resistance-engine:assessing-risk`, closed risks).
- The plan's `## Risk register` carries the spec's rows by id, with the class and mitigation as approved, then the assessor's new rows. A carried High row is decided when the spec's decision log holds the owner decision it cites. A new High row stops for the owner (step 9), and needs a recorded owner decision before the alignment check passes.
- A spec row the assessor reports as changed or dropped is scored again under a new id, so it isn't read as carried. A Closed row it reopens re-triages the work.
- A risk the plan newly counts Closed by a control already in the code needs your own mutant, with its output in the plan, and a must-not-change row in the plan (`resistance-engine:assessing-risk`, closed risks). A must-not-change row the plan adds goes in a `## Must not change` section after the header, or after `## Assumptions` when there is one, numbered on from the spec's last `MNC` id. A risk the spec already closed is carried by reference: its must-not-change test runs first, like every other.
