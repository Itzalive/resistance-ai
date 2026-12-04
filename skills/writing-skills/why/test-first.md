# Why: skills are written test-first

Load this when someone questions the baseline run, or when deciding whether a change needs one.

- **Start with evaluation.** The Agent Skills post: run agents "on representative tasks and observing where they struggle or require additional context. Then build skills incrementally to address these shortcomings." When an agent goes off track, ask it "to self-reflect on what went wrong". This "will help you discover what context Claude actually needs, instead of trying to anticipate it upfront."
- **Evaluation-driven development.** The best practices: "Create evaluations BEFORE writing extensive documentation", starting from a baseline without the skill.
- **Minimal, then add from failures.** The context engineering post: "start by testing a minimal prompt with the best model available to see how it performs on your task, and then add clear instructions and examples to improve performance based on failure modes found during initial testing."

All three describe the loop this skill calls RED-GREEN-REFACTOR: see the failure, add the least text that fixes it, check again. The research on context length and instruction density says why "the least text" matters: rules nobody needed cost accuracy as well as tokens.

When no run is needed: a change that can't alter what an agent does (a typo, a link, a moved file) has nothing for a baseline to show. The contract tests cover it.

Sources:
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills), Anthropic engineering, October 2025.
- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), Anthropic.
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic engineering, September 2025.
