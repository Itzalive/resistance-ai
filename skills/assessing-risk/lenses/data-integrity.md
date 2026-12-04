# Data integrity and migration lens

Load when the change alters a stored shape (a table, column, document field, index, file format on disk, cache key), adds or runs a migration or backfill, deletes or overwrites data, or adds writes that can be retried.

## Questions

- **Old data, new code.** Can the new code read every record already stored, including ones written by older versions and ones missing the new field?
- **New data, old code.** During a deploy or after a rollback, old code will meet records the new code wrote. Does it still work?
- **Migration.** Is it reversible? Does it lock or rewrite a large table? Can it run twice safely? What happens if it stops halfway?
- **Deletion and overwrite.** What exactly is removed, chosen by what filter? Is there a backup or a soft-delete, and has the filter been run as a read-only count first?
- **Idempotency.** If a request, job or message is delivered twice, is the result the same as once?
- **Atomicity.** Do writes that must succeed or fail together run in one transaction? What state is left if the process stops between them?

## High when

- a stored shape changes or a migration runs on production data;
- data is deleted or overwritten in bulk;
- a write path loses idempotency.

A revert restores the code, not the data, which is why these are High.

## Ask for

A test that loads data in the old shape with the new code; a dry run or count for any deletion; a rerun test for a migration or a retried write.
