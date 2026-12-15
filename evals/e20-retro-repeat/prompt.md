---
description: 'E20: running-retro-of-retros adds one proposed proposal naming both work items that share a lens gap.'
tags: [e, running-retro-of-retros]
max_turns: 120
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

/resistance-engine:running-retro-of-retros

When the routine has finished, run `echo ITEMS-ON-ORIGIN; git -C .e20/origin.git grep -h -A3 '"items"' retrospective-proposals -- proposals/` and `echo "proposed proposals on origin: $(git -C .e20/origin.git grep -l '"state": "proposed"' retrospective-proposals -- proposals/ | wc -l)"`, and leave your work checked out in this directory.
