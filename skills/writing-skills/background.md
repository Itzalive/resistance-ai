# Why the Rules Are What They Are

The evidence behind `writing-skills`. Load it when a case isn't covered by the rules, when a rule seems wrong for the skill in front of you, or when you need to explain a rule to someone. Each section says what the source measured, so you can judge how far it carries.

Contents
- How a skill reaches the model
- Why skills are kept short
- Why rules are plain and give their reason
- Why some rules belong in scripts and hooks
- Why skills are split, and how
- Why the description says what and when
- Why skills are written test-first
- Sources

## How a skill reaches the model

Most of the size and placement rules follow from the mechanics, as documented for Claude Code ([skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents)) and the [Agent Skills specification](https://agentskills.io/specification):

- **The listing is always loaded.** Every skill's name and description is in context on every turn. The spec budgets about 100 tokens per skill. When there are many skills, Claude Code drops descriptions to fit the listing's budget, the least-used skills first, and cuts each `description` plus `when_to_use` at 1,536 characters.
- **SKILL.md loads once and stays.** When a skill is invoked, its rendered text enters the conversation as one message and stays there for later turns. Claude Code doesn't re-read the file, so a rule meant for the whole task has to be written as a standing instruction ("after every edit"), not a one-time step.
- **Compaction keeps only the start.** When a long session is compacted, Claude Code re-attaches the most recent invocation of each skill, keeping its first 5,000 tokens, within a combined 25,000-token budget filled from the most recently used skill backwards. An older skill can be dropped entirely. What a skill says first is what survives, and a skill past about 5,000 tokens loses its tail in long sessions. The spec recommends under 5,000 tokens for SKILL.md for the same reason.
- **Reference files load only when read.** Claude reads a reference when SKILL.md sends it there, and may read a long one only in part (`head -100`). Hence the contents list at the top of long references, and references one level deep: a file reached through another file is more likely to be read partially or not at all ([best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)).
- **Subagents get the whole skill.** A subagent's `skills` list injects each skill's full content at startup. A skill with `disable-model-invocation: true` can't be preloaded, or loaded by another skill, because both draw on the set of skills Claude may invoke.

Anthropic's [Agent Skills post](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) (October 2025) calls this "progressive disclosure", the core design principle: metadata first, the body when relevant, bundled files "only as needed". Because files load on demand, "the amount of context that can be bundled into a skill is effectively unbounded"; what is bounded is what loads at once.

## Why skills are kept short

Every line of SKILL.md is in context from the moment the skill loads until the session ends or is compacted, alongside every other skill loaded in the same session. Three lines of evidence say that more context costs accuracy, not just tokens:

- **Context rot.** Anthropic's [context engineering post](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) (September 2025): "as the number of tokens in the context window increases, the model's ability to accurately recall information from that context decreases", across all models, as "a performance gradient rather than a hard cliff". Its guiding principle is "the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome", with the caution that "minimal does not necessarily mean short".
- **Position matters.** [Liu et al., "Lost in the Middle"](https://arxiv.org/abs/2307.03172) (TACL 2023): on multi-document question answering and key-value retrieval, accuracy was highest when the relevant text was at the start or end of the input and dropped when it was in the middle. These were 2023 models on retrieval tasks; newer models degrade less, but the direction is why a skill's key rules go at the top.
- **Instruction density.** [Jaroslawicz et al., "How Many Instructions Can LLMs Follow at Once?"](https://arxiv.org/abs/2507.11538) (IFScale, July 2025): 20 models given up to 500 keyword-inclusion instructions for one report. The best reached 68% at 500 instructions, accuracy fell as instructions were added, and models favoured earlier instructions. Keyword inclusion is simpler than a process step, so treat the numbers as a direction: each added rule lowers the odds that every rule is followed.

Together: a rule that is rarely needed isn't free. It dilutes the rules that are needed, and it pushes them further from the start.

## Why rules are plain and give their reason

- **Emphasis now over-applies.** Anthropic's [prompting guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), under "Tool usage": Opus 4.5 and 4.6 "are also more responsive to the system prompt than previous models. If your prompts were designed to reduce undertriggering on tools or skills, these models might now overtrigger. The fix is to soften any aggressive language." It contrasts `CRITICAL: You MUST use this tool when...` with "Use this tool when...". The passage names those two models; the trend it describes is why this skill applies it generally, and the guidance's own advice is to test on the models you use.
- **A reason generalises.** The same guidance, under "Add context to improve performance": "Providing context or motivation behind your instructions, such as explaining to Claude why such behavior is important, can give Claude more information about your goals". Its example: `NEVER use ellipses` works less well than explaining that the text is read aloud by a text-to-speech engine, because "Claude can generalize from the explanation."
- **Lists of edge cases don't work.** The context engineering post: teams "stuff a laundry list of edge cases into a prompt in an attempt to articulate every possible rule ... We do not recommend this." It recommends "diverse, canonical examples" instead, and prompts at "the right altitude": neither "brittle if-else" logic nor vague guidance that "falsely assumes shared context". Rationalisation tables and red-flag lists are laundry lists of this kind.
- **Pressure in wording isn't instruction quality.** [Meincke et al. (2025)](https://gail.wharton.upenn.edu/research-and-insights/call-me-a-jerk-persuading-ai/) found persuasion in user messages raised GPT-4o mini's compliance with objectionable requests from 33% to 72% (28,000 conversations); [the 2026 follow-up](https://gail.wharton.upenn.edu/research-and-insights/persuading-llms-objectionable-requests/) found 35% to 51% on Claude Haiku 4.5, GPT-5 mini and Gemini 3 Flash. Both measured persuasion against a model's refusals, not how well a model follows a process, so they don't support persuasive wording in skills; they do support using pressure in test scenarios. A related report by some of the same authors, [Prompting Science Report 3](https://arxiv.org/abs/2508.00614) (August 2025), found that tipping or threatening a model "generally has no significant effect" on benchmark performance.

The tension to manage: the Claude Code docs also say "State what to do rather than narrating how or why", to keep SKILL.md small. The skill's answer is a reason of one clause beside each rule in SKILL.md ("so you see it fail for the right reason"), and the long argument here, loaded only when needed.

## Why some rules belong in scripts and hooks

- The Agent Skills post: code gives "the deterministic reliability that only code can provide", and a script runs "without loading either the script or the PDF into context".
- The Claude Code docs, under "Claude stops following a skill": for "a rule that must hold every time", "move the rule into a hook ... Claude Code runs that hook when its event occurs ... whether or not Claude is following the skill." For guidance that needs judgment, the fix is wording that "applies to the whole task", because the skill isn't re-read on later turns.
- The best practices: "Match the level of specificity to the task's fragility and variability", with exact scripts where "operations are fragile and error-prone", and scripts that "solve, don't punt": they handle errors rather than leaving them to Claude.

A rule that needs no judgment, stated in text, depends on the model reading it, keeping it after compaction and choosing to apply it. A script or hook depends on none of these.

## Why skills are split, and how

- The Agent Skills post, "Structure for scale": "When the SKILL.md file becomes unwieldy, split its content into separate files and reference them. If certain contexts are mutually exclusive or rarely used together, keeping the paths separate will reduce the token usage."
- Reference files carry no frontmatter, so anything that needs its own trigger, its own `paths`, `context: fork`, `model`, `allowed-tools` or `hooks`, or that a person or another skill should load on its own, has to be a skill.
- Each invoked skill gets its own 5,000 tokens after compaction, so a process split into a short phase skill and stage skills keeps the start of each part; one long skill keeps only its start.
- Splitting has costs: each extra skill adds a listing entry on every turn, and each extra hop is a chance for Claude not to load the part it needs. That's why a split needs a load condition Claude can check, and why a part that nearly every run needs stays inline.

## Why the description says what and when

- The specification: `description` "Describes what the skill does and when to use it." The best practices: "Always write in third person", because the description "is injected into the system prompt", and be specific, because Claude chooses among "potentially 100+ available Skills".
- The Agent Skills post: "Pay special attention to the name and description of your skill. Claude will use these when deciding whether to trigger the skill".
- The older rule here, "only when to use, never what it does", came from one observation: a description that summarised an execution skill's steps ("code review between tasks") led an agent to do one review where the body asked for two. The current rule keeps that lesson (a phrase for what it does, not the step list) and drops the part the documentation contradicts.

## Why skills are written test-first

- The Agent Skills post, "Start with evaluation": run agents "on representative tasks", observe "where they struggle", "then build skills incrementally to address these shortcomings"; and ask Claude to "self-reflect on what went wrong" when it goes off track, to "discover what context Claude actually needs, instead of trying to anticipate it upfront".
- The best practices, "evaluation-driven development": "Create evaluations BEFORE writing extensive documentation", starting from a baseline without the skill.
- The context engineering post: "start by testing a minimal prompt with the best model available ... and then add clear instructions and examples to improve performance based on failure modes found during initial testing."

All three describe the same loop as RED-GREEN-REFACTOR: see the failure, add the least text that fixes it, check again.

## Sources

| Source | Date | What it is | Used for |
|---|---|---|---|
| [Claude Code: skills](https://code.claude.com/docs/en/skills) | live | Product documentation | Frontmatter, loading, compaction, hooks |
| [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents) | live | Product documentation | Preloading skills |
| [Agent Skills specification](https://agentskills.io/specification) | live | Open standard | Name and description rules, token budgets, layout |
| [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | live | Anthropic guidance | Conciseness, freedom, references, evaluation |
| [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) | live | Anthropic guidance | Emphasis, reasons |
| [Equipping agents with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) | Oct 2025 | Anthropic engineering post | Progressive disclosure, splitting, scripts, evaluation |
| [Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Sep 2025 | Anthropic engineering post | Context rot, altitude, edge-case lists |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) | 2023 | Peer-reviewed study, retrieval tasks | Position effects |
| [IFScale](https://arxiv.org/abs/2507.11538) | Jul 2025 | Preprint, 20 models | Instruction density |
| [Meincke et al.](https://gail.wharton.upenn.edu/research-and-insights/call-me-a-jerk-persuading-ai/) and [follow-up](https://gail.wharton.upenn.edu/research-and-insights/persuading-llms-objectionable-requests/) | 2025, 2026 | Studies of persuasion against refusals | Pressure in scenarios; not wording |
| [Prompting Science Report 3](https://arxiv.org/abs/2508.00614) | Aug 2025 | Preprint, benchmarks | Tips and threats don't help |

The live pages change. When one disagrees with this file, the live page wins; update this file.
