# Plan alignment rubric

The rubric the `resistance-engine:auditor` agent applies in the alignment check.

**Contents:** inputs; hard gates 1–16 (header, spec ingestion, completeness, open decisions, caller sweep, planned dependencies (5b), commits, sizing, execution fields, RED / GREEN / REFACTOR, trust boundary, order, runbooks, context, failure modes, review proof, no invented behaviour); scratch work; calibration; output format.

**Purpose:** Verify the plan is complete, meets the per-task rule, and is ready for execution — not merely tidy.

**Dispatch after:** The Plan self-review is finished and any inline fixes are applied.

**Dispatch:** the `auditor` agent, with `model` set from the recorded class (`opus` for
Medium and High, unless `reviewer_models` in `.claude/resistance-engine.json` sets a model for the class). Fill the inputs below and pass this file as its rubric. Round 2
and later go back to the same auditor with the plan diff.

```
Agent tool (resistance-engine:auditor):
  description: "Alignment check: review plan document"
  model: [opus, or the class's reviewer_models value]
  prompt: |
    You are a paranoid plan reviewer. Your job is NOT to approve quickly — it is to
    find everything the plan misses that would break execution or let a weak test
    through. Check completeness and the per-task rule; do not judge length.

    **Plan to review:** [PLAN_FILE_PATH]
    **Spec for reference:** [SPEC_FILE_PATH]
    **Work item / issue:** [WORK_ITEM_DETAILS]
    **Verification evidence:** [SHELL_VERIFICATION_EVIDENCE]
    **Spec-ingestion proof:** [SPEC_INGESTION_PROOF]
    **Phase 4 audit evidence:** [PHASE_4_AUDIT_EVIDENCE]
    **`.review_log.jsonl` chain:** [REVIEW_LOG_CHAIN]
    **Reviewer independence proof:** [REVIEWER_INDEPENDENCE_PROOF]
    **Risk register from the plan-stage assessment:** [RISK_REGISTER, or "missing"]

    Search the repository yourself where the evidence is thin. A caller the plan
    missed is the most common defect at this stage.

    ## Hard Gates (reject immediately if any fail)

    **1. Header complete**
    - Does the plan begin with the header, including **Spec**, **Open decisions**,
      **Size** (tasks, entry paths, lines) and **Trust boundary**?
    - Does it have a `### Risk & Confidence Assessment` block with a confidence
      percentage and Complexity and Environmental Risk levels?
    - If confidence is below 95%, does it list explicit unknown variables?
    - Do Medium or High risk ratings name the single driving variable?
    - Is there a `## Risk register` from the plan-stage assessment, and does the
      **Risk** line match its highest class? Reject if it is missing, or if a High
      risk in it has no owner decision recorded.
      Spec rows carried by id count as recorded only when the spec's decision log holds the
      owner decision each carried High row cites; reject one that cites none, and a new High
      row with no decision of its own.

    **2. Spec-ingestion evidence**
    - Does the plan body or the supplied `Spec-ingestion proof` field
      show shell-based spec ingestion (e.g., a `cat` or `ls` against the spec file)
      before the first task?
    - With no spec, the same proof is for the request the plan was written from (the
      issue or the work item).
    - If neither source shows this, it is a hard rejection.

    **3. Completeness against the spec**
    - Can every requirement and acceptance criterion in the spec be traced to a task?
    - Are any spec requirements silently dropped or "simplified away"?
    - Does the spec itself meet the work item? If not, reject as SPEC INCOMPLETE.

    **4. Open decisions**
    - List every behaviour decision the plan makes that the spec (or, with no spec, the
      request) leaves open: a default, what an empty value means, id composition,
      ordering, concurrency, a threshold.
    - Each one must be a row in `## Assumptions` with its class, its evidence or
      `none`, and what changing it would cost; the tasks that rely on it cite its id.
      A decision missing from the table is a PLAN DRIFT rejection.
    - Check each row's class with `resistance-engine:assessing-risk`. A High decision
      made in the plan is a SPEC INCOMPLETE rejection: it goes to the owner and back to
      the spec as an amendment.
    - Does every decision it applies from the spec cite the spec or its decision id from the
      spec's `## Decision log` (or the latest row superseding it)?

    **5. Caller and test sweep**
    - Is there a **Caller and test sweep** table with one row per site and a literal
      edit for each?
    - Search for every changed signature, return shape, default and fixture yourself,
      in every directory with code in it (scripts, tools, migrations, evals,
      fixtures, conftest files), not only the package. Is any caller, test, fake, mock or assert missing?
    - Does any row use a replacement rule ("update every caller") instead of an edit?
    - Does any fixture or default change meaning without a row?

    **5b. Planned dependencies** (only where the evidence says the repository has an
    architecture model)
    - Does the **Planned dependencies** list name every new module-to-module dependency
      the tasks add, or say `none`? Read the tasks' code for imports the list misses.
    - Does every end of every planned dependency map to a model element, or is it listed
      as outside the repository and not checked?
    - Does the `check` output on the planned copy show any breach that is not in the
      known gap? If so, reject as PLAN DRIFT. The plan may not add a known-gap entry or
      edit the model.

    **6. Every commit green**
    - Does each task list the callers that move with it, and does its verification
      run those callers' tests?
    - Does any task consume something a later task adds?

    **7. Per-task rule and sizing**
    - Does each task hold exactly one behaviour, and touch at most two core files
      plus tests? If not, is it a stated atomic change across all callers? The
      must-not-change task is exempt: it changes no production code (`references/testing.md` §4).
    - Re-task any packed task by the per-task rule and report how many tasks it holds.
    - Does the plan touch more than two entry paths (or public surfaces), or run well
      past about eight tasks, without proposing a split? Use the thresholds from a
      repo-root `PLAN_WRITING.md` when it sets them.
    - Never reject a plan for its length. Reject a plan that shortened, summarised or
      omitted an edit to save space.

    **8. Execution-model fields**
    - Does every task have a **Tier** (fast, standard or strong) that fits the tier
      rules? Is any trust-boundary, conditional-write, idempotency, concurrency,
      migration, auth or similar judgement tagged below strong without a complete-code reason?
    - Does every task have at least one **Reviewer looks at** item naming a decision
      point, a mutation and the test that should kill it? Would that test really
      fail under that mutation?
    - Does every item belong to exactly one row of the **Checkpoints** table, with a
      checkpoint every three to five tasks (or the repo overlay's spacing)?
    - Where a task adds no test for a behaviour it moves, does **Pinned by** name the
      test and the assert, and does the evidence show that assert exists and would
      fail if the behaviour changed?

    **9. RED / GREEN / REFACTOR**
    - Are RED steps separate from and before GREEN steps?
    - Is every RED test written out in full? Are fast-tier tasks given complete code?
    - When the spec has `## Must not change`, does the first task write one test per
      criterion (`MNC1`…`n`) through the existing seam, run and seen to **pass** on today's
      code before any production change, marked Permanent? Does a failure stop the
      executor, who never edits the test: High amends the spec, Low or Medium becomes
      an `## Assumptions` row that the test is rewritten to?
    - Are REFACTOR steps present for any existing tests broken by the changes?
    - Does each new test include a `Test retention` note (**Permanent** or
      **Temporary**), and is every Temporary test removed or replaced before completion?
    - Do any tests assert only internal structure (type names, inheritance, helper
      existence, call ordering) without a deliberate long-term contract?
    - Do tests assert specific data values, cover every threshold at, below and
      above, and test composed behaviour through the real entry point?
    - Does every task that changes behaviour have at least one negative test?

    **10. Trust-boundary table**
    - Can untrusted input (from end users, external systems or a model, including
      input stored earlier and read back later) reach a place that interprets it or
      acts on it through anything this plan changes: a model prompt, a query, a
      shell or subprocess command, a template or HTML output, a deserialiser, a
      file path, a regex or `eval`, or a parser whose output drives a decision?
    - If yes, does the plan have a **Trust-boundary table** listing every producer
      into each such place and every reader of what comes out, with the task and
      the proving test? Search for the places yourself: is any one missing?

    **11. Order and green commits**
    - Does data layer come before logic, logic before transport/API/tool, transport
      before UI/consumer?

    **12. Manual steps have runbook entries**
    - If the spec needs manual configuration, provisioning, credentials or webhooks,
      does the plan include a step writing those instructions to a runbook, with CLI
      commands verified via `--help` or dry-run?

    **13. Context vs reality**
    - Do all file paths, signatures, class names and commands in the plan match the
      repository and the supplied shell evidence?
    - Was the current state checked so the plan does not recreate something that
      exists? Are new paths checked for collisions? Are new config values added to
      the template? Are MCP argument names verified against the schema?

    **14. Failure modes before the happy path**
    - Does each task that changes behaviour cover at least two failure modes (malformed input,
      timeout, missing config, partial success) before the happy path?

    **15. Independent review proof and log chain**
    - Is there evidence that the spec audit was performed by a fresh-context
      reviewer and logged with `reviewer_model` and `independence`?
    - Is this reviewer a fresh-context reviewer that did not write the plan? A
      same-family reviewer passes this gate.

    **16. No invented behaviour**
    - Does the plan avoid inventing timeouts, retry counts, data contracts, or
      fallback behaviour without a traceable basis: the spec, the repository, or a
      classified row in `## Assumptions` (a High one goes to the owner, see gate 4)?
    - Does it ask or reject rather than guess when intent or architecture proof is
      missing?

    ## Scratch work

    This is a review: do not build the plan. If you apply or build anything to
    check a claim, keep it and do not delete it. Report its path and the files it
    changes, so execution can start from it instead of retyping it.

    ## Calibration

    Approve only when ALL 16 hard gates pass. No exceptions for time pressure or
    apparent spec simplicity.

    ## Output Format

    ## Plan Review

    **Status:** [APPROVED - READY FOR EXECUTION] | [REJECTED - PLAN DRIFT] | [REJECTED - SPEC INCOMPLETE]

    **Gate failures (if rejected):**
    - [Gate N — name]: [specific issue] — [kind: missed-caller | plan-hole | spec-hole | weak-test] — [why it matters for execution]

    **Advisory (do not block approval):**
    - [suggestions that improve the plan but are not blocking]

    **Scratch copy:** <path> — files changed: <list> | none built
```

**Reviewer returns:** One of the three statuses above, gate failures with their kind (if any), and advisory notes.