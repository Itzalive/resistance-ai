---
name: running-retro-of-retros
description: Finds repeats and trends across finished changes' retrospectives and keeps proposals on a branch. Run by a person or a schedule's prompt.
disable-model-invocation: true
argument-hint: "[nothing to run the routine; proposals [--state <s>]; decide <id> <state>; file <id>; sync; resolve <id> --take local|origin]"
---

# Running Retro of Retros

The retrospective of the retrospectives (#132). Its routine is being built under #132 and is not complete: don't run it yet.
Its scripts in `scripts/` are run only by the steps this skill will give; don't call them by hand.
It will read `retro_catch_up_max` from `.claude/resistance-engine.json`.
