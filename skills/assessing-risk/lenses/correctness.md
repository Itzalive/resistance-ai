# Correctness lens

Load when the work implements behaviour with decisions in it: business rules, boundaries, filters, dates and times, ordering, money, or anything that runs concurrently.

Misreading the task is the most common source of bugs in model-written code, and missing edge cases is close behind. This lens checks the work does what was asked, for every input it will get.

## Questions

- **The requirement.** Restate what the change must do in one or two sentences, from the request or spec, not from the plan's or the commit's summary. Does the work do that, all of it, and nothing extra? Where the request is ambiguous, which reading did the work pick, and is it logged?
- **Boundaries.** What happens with empty, null, zero, negative, very large and duplicate input? With the first and last page? With a value exactly on a limit?
- **Dates and times.** Is every time zone-aware, in one zone (usually UTC) until display? Does "today", "midnight" or "last week" mean the same thing on the server, in the test and to the user? What happens across a daylight-saving change?
- **Ordering.** Is the order defined, including ties? Does anything rely on an order the code doesn't guarantee?
- **Concurrency.** Can two requests, jobs or processes run this at once? Then what happens to shared state, counters and check-then-write sequences?
- **State the code assumes.** Does it assume something is loaded, cached or in memory that won't be in another process or after a restart?

## High when

- a misread requirement would harm users or data (the wrong people are emailed, the wrong records are changed);
- a race or a boundary case can corrupt stored data or expose one user's data to another.

Most correctness risks are Medium: users notice, and a fix and a revert undo them.

## Ask for

A test for each boundary named above that applies, and one that pins the reading of the requirement the work chose.
