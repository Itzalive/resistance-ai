# Why: how a skill reaches the model

Load this when a decision depends on what is in context when: whether something belongs in the description, SKILL.md or a reference; what survives a long session; or how a subagent gets a skill. Most of the size and placement rules follow from these mechanics.

- **The listing is always loaded.** Every skill's name and description is in context on every turn; the Agent Skills spec budgets about 100 tokens per skill. The listing's budget is 1% of the context window. When it overflows, Claude Code drops descriptions "starting with the skills you invoke least", and it cuts each `description` plus `when_to_use` at 1,536 characters.
- **SKILL.md loads once and stays.** "When you or Claude invoke a skill, the rendered SKILL.md content enters the conversation as a single message and stays there across later turns." Claude Code doesn't re-read the file, so "write guidance that should apply throughout a task as standing instructions rather than one-time steps".
- **Compaction keeps only the start.** After compaction, Claude Code "re-attaches the most recent invocation of each skill after the summary, keeping the first 5,000 tokens of each", within a combined 25,000-token budget filled from the most recently invoked skill, so "older skills can be dropped entirely". The docs' advice: "put the most important instructions near the top of SKILL.md". The spec's recommendation of under 5,000 tokens for SKILL.md fits the same limit.
- **Reference files load only when read.** Claude reads a reference when SKILL.md sends it there, and may read only part of a long one (the best practices name `head -100`). That is why long references start with a contents list, and why references are one level deep: a file reached through another file is more likely to be read in part or not at all.
- **Subagents get the whole skill.** A subagent's `skills` list injects "the full content of each listed skill" at startup. A skill with `disable-model-invocation: true` can't be preloaded, because "preloading draws from the same set of skills Claude can invoke"; for the same reason another skill can't load it.

Anthropic's Agent Skills post calls this "progressive disclosure", the "core design principle": metadata first, the body when relevant, bundled files "only as needed". Because files load on demand, "the amount of context that can be bundled into a skill is effectively unbounded". What is bounded is what loads at once.

Sources (live pages win over this summary; update it when they change):
- [Claude Code: skills](https://code.claude.com/docs/en/skills), product documentation.
- [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents), product documentation.
- [Agent Skills specification](https://agentskills.io/specification), the open standard.
- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), Anthropic.
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills), Anthropic engineering, October 2025.
