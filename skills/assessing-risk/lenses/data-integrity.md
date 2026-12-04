# Data integrity and migration lens

Load when the change records data, or alters a stored shape (a table, column, document field, index, file format on disk, cache key), adds or runs a migration or backfill, deletes or overwrites data, or adds writes that can be retried.

## Questions

- **Recording.** Does every piece of data that should be stored get stored, completely, on every path that creates or changes it? Is a failed write visible (raised, retried or alerted), or is it swallowed? Is anything kept only in memory that a restart would lose?
- **Old data, new code.** Can the new code read every record already stored, including ones written by older versions and ones missing the new field?
- **New data, old code.** During a deploy or after a rollback, old code will meet records the new code wrote. Does it still work?
- **Migration.** Is it reversible? Does it lock or rewrite a large table? Can it run twice safely? What happens if it stops halfway?
- **Deletion and overwrite.** What exactly is removed, chosen by what filter? Is there a backup or a soft-delete, and has the filter been run as a read-only count first?
- **Idempotency.** If a request, job or message is delivered twice, is the result the same as once?
- **Atomicity.** Do writes that must succeed or fail together run in one transaction? What state is left if the process stops between them?

## High when

Anything here that could lose or corrupt data is High whatever its likelihood (a floor in the skill):
- a stored shape changes or a migration runs on production data;
- data is deleted, overwritten or truncated;
- a write isn't atomic, or a crash partway through leaves data lost or corrupt;
- a path that should record data can drop it, save part of it, or fail without anyone knowing;
- a write path loses idempotency.

A revert restores the code, not the data, and data that was never recorded can't be restored at all.

## Ask for

A test that loads data in the old shape with the new code; a dry run or count for any deletion; a rerun test for a migration or a retried write.
