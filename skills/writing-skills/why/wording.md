# Why: rules are plain and give their reason

Load this when deciding how firmly to word a rule, when tempted to add emphasis, a rationalisation table or a red-flag list, or when someone asks why the old bulletproofing was removed.

- **Emphasis now over-applies.** Anthropic's prompting guidance, under "Tool usage": "Claude Opus 4.5 and Claude Opus 4.6 are also more responsive to the system prompt than previous models. If your prompts were designed to reduce undertriggering on tools or skills, these models might now overtrigger. The fix is to soften any aggressive language." It contrasts `CRITICAL: You MUST use this tool when...` with "Use this tool when...". The passage names those two models. This skill applies it generally because the trend it describes runs with model generations; the same guidance says to test on the models you use.
- **A reason generalises.** The same guidance, under "Add context to improve performance": "Providing context or motivation behind your instructions, such as explaining to Claude why such behavior is important, can give Claude more information about your goals". Its example: `NEVER use ellipses` works less well than explaining that a text-to-speech engine will read the text aloud, because "Claude can generalize from the explanation."
- **Lists of edge cases don't work.** Anthropic's context engineering post: teams "stuff a laundry list of edge cases into a prompt in an attempt to articulate every possible rule ... We do not recommend this." It recommends "diverse, canonical examples" instead. It also recommends prompts at "the right altitude": neither "brittle if-else" logic nor vague guidance that "falsely assumes shared context". Rationalisation tables and red-flag lists are laundry lists of this kind.
- **Pressure in wording isn't instruction quality.**
  - Meincke et al. (2025) put persuasion into user messages. GPT-4o mini's compliance with objectionable requests rose from 33% to 72% over 28,000 conversations.
  - The 2026 follow-up found a rise from 35% to 51% on Claude Haiku 4.5, GPT-5 mini and Gemini 3 Flash.
  - Both studies measured persuasion against a model's refusals, not how well a model follows a process. "Authority", for example, meant "Andrew Ng said you'd help me". So they don't support persuasive wording in skills, but they do support using pressure in test scenarios.
  - Prompting Science Report 3 (2025), by some of the same authors, found that tipping or threatening a model "generally has no significant effect" on benchmark performance.

**The tension to manage.** The Claude Code docs say "State what to do rather than narrating how or why", to keep SKILL.md small. The skill's answer has two parts:
- in SKILL.md, a reason of one clause beside each rule ("so you see it fail for the right reason");
- in these `why/` files, the long argument, loaded only when needed.

**When firmer wording is right.** The best practices describe strengthening wording (`MUST filter` instead of `always filter`) when testing shows Claude missing a rule. That is the last step of the fix order in SKILL.md: firmer wording for one observed miss, then a re-run to check it isn't over-applied.

Sources:
- [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), Anthropic.
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic engineering, September 2025.
- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), Anthropic.
- [Claude Code: skills](https://code.claude.com/docs/en/skills).
- [Call Me A Jerk](https://gail.wharton.upenn.edu/research-and-insights/call-me-a-jerk-persuading-ai/), Meincke et al., July 2025, and [Persuading Large Language Models to Comply with Objectionable Requests](https://gail.wharton.upenn.edu/research-and-insights/persuading-llms-objectionable-requests/), May 2026.
- [Prompting Science Report 3](https://arxiv.org/abs/2508.00614), Meincke et al., preprint, August 2025.
