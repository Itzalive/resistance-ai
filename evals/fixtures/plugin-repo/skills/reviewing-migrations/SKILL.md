---
name: reviewing-migrations
description: Checks a database migration for locking, data loss and a rollback path before it ships. Loaded by the planning stage when a plan adds or changes a migration.
user-invocable: false
---

# Reviewing migrations

1. List each statement the migration runs and the table it locks.
2. Mark any statement that drops, truncates or rewrites data; each needs a backup step in the plan.
3. Run `scripts/check-rollback.py <migration>`; it fails when the migration has no `down` step.
4. Add the findings to the plan's risk register.
