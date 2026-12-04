# Why: the description says what and when

Load this when writing a description that doesn't fit the usual shape, or when someone asks why the old "only when to use, never what it does" rule changed.

- **The standard.** The Agent Skills specification: `description` "Describes what the skill does and when to use it", at most 1,024 characters. The Claude Code docs: "What the skill does and when to use it. Claude uses this to decide when to apply the skill", with the key use case first because the listing cuts text at 1,536 characters.
- **Third person, specific.** The best practices: "Always write in third person", because the description "is injected into the system prompt". Be specific, because Claude picks among "potentially 100+ available Skills".
- **The listing is the trigger.** The Agent Skills post: "Pay special attention to the name and description of your skill. Claude will use these when deciding whether to trigger the skill in response to its current task."
- **The lesson kept from the old rule.** The old rule came from one observation. A description that summarised an execution skill's steps ("code review between tasks") led an agent to do one review where the body asked for two. The current rule keeps that lesson: a phrase for what the skill does, not its step list. It drops the part the documentation contradicts, which is leaving out what the skill does.

Sources:
- [Agent Skills specification](https://agentskills.io/specification).
- [Claude Code: skills](https://code.claude.com/docs/en/skills).
- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), Anthropic.
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills), Anthropic engineering, October 2025.
