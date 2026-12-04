# Why: skills are kept short

Load this when deciding whether a rule earns its place in SKILL.md, or when someone argues that a longer, more complete skill is safer.

Every line of SKILL.md is in context from the moment the skill loads until the session ends or is compacted, alongside every other skill loaded in the same session. Three lines of evidence say that more context costs accuracy, not just tokens:

- **Context rot.** Anthropic's context engineering post: "as the number of tokens in the context window increases, the model's ability to accurately recall information from that context decreases". It happens across all models, as "a performance gradient rather than a hard cliff". Its guiding principle is "the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome", with the caution that "minimal does not necessarily mean short": the agent still needs enough to behave as intended.
- **Position matters.** Liu et al., "Lost in the Middle": on multi-document question answering and key-value retrieval, accuracy was highest when the relevant text was at the start or end of the input, and dropped when it was in the middle. These were 2023 models on retrieval tasks, and newer models degrade less. The direction still holds, and it is why a skill's key rules go at the top.
- **Instruction density.** Jaroslawicz et al., "How Many Instructions Can LLMs Follow at Once?" (IFScale): 20 models were given up to 500 keyword-inclusion instructions for one report. The best reached 68% at 500, accuracy fell as instructions were added, and models favoured earlier instructions. Including a keyword is simpler than following a process step, so treat the numbers as a direction: each added rule lowers the odds that every rule is followed.

Together: a rule that is rarely needed isn't free. It dilutes the rules that are needed and pushes them further from the start. Compaction adds a hard edge: after it, Claude Code keeps only the first 5,000 tokens of each invoked skill, so in long sessions the tail of a longer SKILL.md is lost.

Sources:
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic engineering, September 2025.
- [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172), Liu et al., TACL 2023.
- [How Many Instructions Can LLMs Follow at Once?](https://arxiv.org/abs/2507.11538), Jaroslawicz et al., preprint, July 2025.
