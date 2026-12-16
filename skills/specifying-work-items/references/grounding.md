# Capability grounding

Ground the intent in the repository before writing the spec body (what users can do today, the behaviours alongside, the controls it relies on). Memory is not a substitute. Code-level grounding (signatures, schema fields, configuration, dependencies) is the design's: `writing-plans` step 2 does it against the code the design will change.

**Where it runs.** When the work changes existing code, dispatch an Explore subagent (the Agent tool, `subagent_type: Explore`) once the decisions are known and before you write the body. Give it the work item, the claims below, and this file from "What to confirm" to the end as its brief. It returns, for each claim, confirmed or refuted with the command it ran and the relevant output. Its heavy reading stays out of the main context, and it reads the code with fresh eyes. Write the spec from its report: a refuted claim changes the spec, not the evidence. Pass the report to the auditor, who checks it against the code; it doesn't go in the spec. For greenfield work with no existing code to check, run the few checks that apply in context.

## What to confirm

Adapt the search (`grep`, `find`, `cat`; `def`, `class`, `func`, routes, commands) to the project, and summarise in the spec what the owner signs. The design grounds again against the code it changes (`writing-plans` step 2).

1. **What users can do today.** The entry points the change touches (a command, an endpoint, a screen, a job) and what each does now, from the code and its tests, not from docs alone.
2. **The behaviours the change sits beside:** each must-not-change criterion as a claim about today's user-visible behaviour, with the values a test would use: the default path, the access rules. Callers that share the function are the design's (`writing-plans` step 5).
3. **The existing controls the intent relies on.** Each control the spec counts on (auth, ownership filters, validation, rate limits, human review of the output) exists, sits on the path the change uses, and does what the spec says, with its file and symbol. "Already handled by an existing control" is a risk claim: confirm the control before the risk is accepted.
4. **Anything sent out or stored.** Where the change's data goes today (a file, a table, an email, a third party), so the risk lenses see every one-way door. Include what reaches logs or telemetry and whether it is sanitised, which external content (files, responses, tool output) can reach a prompt or the user's context, whether list and external calls are bounded (caps, timeouts, retries), and, when the spec produces actions for later execution, the executor that runs them and its approval gate.

**Anti-hallucination rule:** Do not name a safeguard, component, or validation step in the spec without verified
repository evidence. A security-shaped name with no proof is a hallucination, not a control. If the human claims a
control exists but you cannot find it, it is an UNVERIFIED assumption; where it guards a High risk, it is also a
blocking constraint.
