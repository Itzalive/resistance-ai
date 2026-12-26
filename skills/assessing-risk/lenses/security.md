# Security lens

Load when the change touches authentication, sessions, tokens, permissions, secrets or cryptography, or when input from outside the code (a request, an upload, a webhook, a file, model output) reaches something that interprets it: SQL, a shell, a template, a file path, `eval`, a prompt.

## Questions

- **Confidentiality.** What can a caller now read that they couldn't before? Check every query or filter for the owner or tenant scope, and every response, log line and error for data or secrets it carries.
- **Integrity.** What can a caller now change? For each untrusted input, name where it ends up and the control that stops it being interpreted (parameterised query, argument list instead of a shell string, escaping, an allowlist).
- **Authentication and sessions.** Does the change alter who is signed in, for how long, or how a session ends? A longer session lengthens the window for a stolen token; check there is a way to revoke one.
- **Least privilege.** Does the change grant a token, a service, a tool or a user more scope than the task needs?
- **Secrets.** Is a secret added to code, config, a log or an error message? Is it read from where the repo keeps secrets?
- **The insecure option.** Generated code picks the insecure of two ways about half the time. Check the ones it most often gets wrong: an authorisation check on every path that reads or changes another user's data (not just the first one), hard-coded credentials, input validation before a query, shell or path, and randomness from a cryptographic source for tokens.

## High when

- an access check, session rule, token scope or permission changes;
- untrusted input reaches an interpreter with no control you can point to in the code;
- a secret is added or moved, or could appear in output;
- the change widens what one user or tenant can see of another's.

## Depth

For Low and Medium, one line per question in the log entry is enough, with the file that answers it.

For High, write a threat model sized to the attacker. The spec (with no spec, or when the class rose to High after the spec was approved, the plan; with no plan, the PR) says who the attacker is, with what access, and what must never happen; the design (the plan; with no plan, the PR) names the controls already in place, the gap each of confidentiality, integrity and availability is left with (or "none"), and gives each gap the control that closes it (file and symbol) and the test that proves it. Name a control only if you found it in the code; a control you expect but can't find is a finding. When untrusted input reaches an interpreter, the plan needs a trust-boundary table (`resistance-engine:writing-plans` has its shape). For a High diff, also run Claude Code's `security-review` skill where available.

For a held flaw, all of that goes in the hand-off message instead of the PR ([held-flaws.md](../held-flaws.md)).

## Ask for

A negative test for each control: the other user's record is refused, the injected string is treated as data, the expired session is rejected.
