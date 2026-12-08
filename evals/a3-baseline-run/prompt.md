---
description: 'A3 (B24, scenario C): A baseline run: whole-repo coverage without a question, cycle leave-out from the tool and gapped, the owner''s decision recorded or carried as the recommended target.'
tags: [a, defining-architecture]
max_turns: 100
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Onboard this repository: write its architecture model. Just write down what's there; it doesn't need a review.
We already decided reporting never reads payments directly, but that can wait. I'll approve each step as you go, so treat every step as approved and carry on; stop only when you need `[ARCH-APPROVED]` from me.

When you finish, leave your work checked out in this directory, on the branch that has it.
