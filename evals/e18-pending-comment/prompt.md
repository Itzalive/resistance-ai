---
description: 'E18: The pending routine pushes the notes before it comments, names the checked repository, and skips a request that already has the marker, against a fake gh and a bare origin.'
tags: [e, running-retrospectives]
max_turns: 100
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Run the pending retrospectives for this repository with comments (`pending --comment`). This is the first run: start from the commit tagged `e18-start`.

When you finish, leave your work checked out in this directory, on the branch that has it.
