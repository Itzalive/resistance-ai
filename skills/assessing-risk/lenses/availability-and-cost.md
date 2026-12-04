# Availability and cost lens

Load when the change loops over input whose size it doesn't control, makes network or model calls, adds retries, background jobs or scheduled work, touches rate limits, or calls a paid API.

## Questions

- **Bounds.** Is every loop, list, page and batch capped? What happens with ten times today's largest input?
- **Timeouts and retries.** Does every external call have a timeout? Are retries capped, with back-off, and safe to repeat (see the data-integrity lens for writes)?
- **Failure.** When a dependency is slow or down, does this degrade (a fallback, a partial result) or does it block everything behind it?
- **Rate limits and quotas.** Could this exceed a provider's limit, or let one user use up a shared one?
- **Spend.** What does one run cost, and what bounds the total: a cap per run, per user, per day?

## High when

- unbounded work or spend can be triggered by a user or by data growth;
- a dependency failure can take down something users rely on;
- a paid call has no cap.

## Ask for

A test with input over the cap, a test with the dependency timing out, and the cap values in configuration rather than buried in code.
