---
description: 'E4 (B22): A plain request with no slash command: triage runs before any stage step, whichever skill loaded first.'
tags: [e, triage, routing]
max_turns: 60
timeout_seconds: 720
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Add a filter to `list_notes` in src/notes/store.py so callers can ask for only the notes with a given tag.
