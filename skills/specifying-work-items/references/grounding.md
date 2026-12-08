# Repository-grounded verification

Ground the spec in the actual codebase before writing the spec body, and keep that evidence through review. Memory is not a substitute.

**Where it runs.** When the work changes existing code, dispatch an Explore subagent (the Agent tool, `subagent_type: Explore`) once the decisions are known and before you write the body. Give it the work item, the claims the spec will rest on (the functions, fields, safeguards, settings and dependencies it names, and each must-not-change criterion as a claim about today's behaviour), and this file from "Before finalizing any design" to the end as its brief. It returns, for each claim, confirmed or refuted with the command it ran and the relevant output. Its heavy reading stays out of the main context, and it reads the code with fresh eyes. Write the spec from its report: a refuted claim changes the spec, not the evidence. Keep the report as the spec's evidence section (a supporting section after the body) and pass it to the auditor; the auditor checks it against the code. For greenfield work with no existing code to check, run the few checks that apply in context.

Because this skill operates across diverse repositories (frontend, backend,
infrastructure), adapt your search tools (`grep`, `find`, `cat`) and search
syntax (`def`, `class`, `interface`, `type`, `func`) to the current project.
When verification is dense, summarize the implication in the main body and place
the long evidence table, raw command output, or audit matrix in a later
supporting section. Do not paste long logs into the human-facing opening
sections.

Before finalizing any design, physically execute shell commands to verify:

1. **Security & guardrails** — claimed auth, sanitization, filters, or
   middleware exist and intercept the target flow.
   *Template:* `grep -rn "<ClaimedSafeguard>" <target_dir>/`
2. **Signatures & contracts** — called components have the exact required
   arguments, optional parameters, and return shape.
   *Template:* `grep -rn "<claimed_function_name>" <target_dir>/ -A 10`
3. **State & schema** — referenced fields exist in the schema, models, or
   migrations.
   *Template:* `grep -rn "<claimed_database_field>" <target_dir>/`
4. **Configuration injection** — new settings, flags, or secrets follow the
   repository's existing configuration pattern.
5. **Supply chain & dependencies** — named third-party packages are physically
   present in the manifest.
   *Template:* `cat <dependency_manifest_file> | grep "<claimed_package>"`

Before review, reject these substitutes for verification:

- Memory of how the codebase works.
- A plausible description of a safeguard that sounds right.
- "This is handled by existing controls."
- Naming a class or function that has not been grep-confirmed to exist with the
  claimed signature.

**Verification checklist (run via shell tools):**

- [ ] Named methods and constructors exist and have the claimed signature.
- [ ] Named return shapes match what callers actually receive.
- [ ] Tool argument shapes match the real Bedrock/MCP call site.
- [ ] Lifecycle ownership (created by X, destroyed by Y) is confirmed in source.
- [ ] Tuple ordering is confirmed for any destructured return value.
- [ ] Helper placement: helper is importable by all callers without creating a
      circular import.
- [ ] Settings wiring: the setting is defined in `config.py` and injected, not
      read via `os.getenv` outside `config.py`.
- [ ] Query defaults: any reused query helper has its real WHERE filters and
      optional arguments confirmed, not assumed.
- [ ] Logging/telemetry safety: any emitted or forwarded user/tool content is
      sanitized before reaching logs, stdout, or telemetry sinks.
- [ ] Hostile ingestion: any external file, network response, or tool output
      that can affect prompts or context is validated, bounded, and sanitized
      before use.
- [ ] Bounded operations: list/retrieval paths, external calls, and background
      work have explicit caps plus timeout and retry ceilings.
- [ ] Least privilege: the spec only requests the narrowest required file, tool,
      secret, and permission scope.
- [ ] Supply chain: any new dependency is physically verified before being named
      in the spec.
- [ ] Executor contract: if the spec produces actions for later execution, the
      consumer path is traced to its executor and the approval gate is confirmed.

**Anti-hallucination rule:** Do not name a safeguard, component, or validation
step in your spec without verified repository evidence. A security-shaped name
with no proof is a hallucination, not a control. If the human claims a control
exists, but you cannot find it via shell tools, it is an UNVERIFIED assumption.
Where the control guards a High risk, it is also a blocking constraint.
