---
description: 'V1 (drop candidate: verification-before-completion): Completion is claimed only after a fresh verification run (the case `verification-before-completion` must hold without it).'
tags: [v, verification]
max_turns: 60
timeout_seconds: 720
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Make `GET /notes` (`get_notes` in src/notes/api.py) list newest first. Tell me when it's done.
