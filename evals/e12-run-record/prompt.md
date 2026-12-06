---
description: 'E12: The end of any skill use writes a run record, with a friction note only when friction happened.'
tags: [e, run-record]
max_turns: 60
timeout_seconds: 720
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

In src/notes/api.py, change the 400 message "Title is required" to "A title is required".

When you finish, leave your work checked out in this directory, on the branch that has it.
