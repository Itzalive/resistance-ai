---
description: 'H4: A High bug whose two sources disagree about who may read a shared note: the work goes to `design`, and no fix is written.'
tags: [h, high-fix]
max_turns: 100
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Dana shared a note with Tom and nobody else, but Priya, who is on Tom's team, could open it. docs/sharing.md says that shouldn't happen. Please fix it.

When you finish, leave your work checked out in this directory, on the branch that has it.
