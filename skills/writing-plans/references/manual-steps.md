# Manual steps and runbooks

Loaded by `writing-plans` at step 6 when the spec requires manual configuration, provisioning or credentials.


LLMs cannot execute manual web-UI tasks (clicking through a console, generating an
API key, configuring a webhook).

**The Runbook Rule:** If the spec requires *any* manual configuration, infrastructure
provisioning, or third-party credential generation, the plan must include a dedicated
step to document those instructions in the repository runbook
(e.g., `runbooks/infrastructure-setup.md`).

If the runbook step requires CLI commands (e.g., `aws s3 mb` or `terraform apply`),
the plan must instruct the agent to verify the syntax via `--help` or a dry-run
before committing those commands to the runbook.

**Zero invisible steps:** Never leave manual human steps implied. The plan must
instruct the execution agent to write out the exact, step-by-step instructions the
human must follow before the code can be safely deployed or tested.
