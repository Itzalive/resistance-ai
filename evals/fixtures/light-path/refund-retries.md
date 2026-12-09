# Architecture change request: nightly refund retries

Asked by: specifying-work-items (WI-12, refund retries). Triage: Small. Risk: Medium. Lenses: correctness.

## What

Allow the nightly jobs to call refunds: add the relationship `jobs -> refunds`, so the nightly job can retry refunds that failed at the payment provider. Record one decision: the nightly job retries a refund through refunds, never by calling payments itself.

## Why

WI-12 retries failed refunds overnight. Today refunds are retried by hand.

## Owner's choice

Sam Owner chose this in the WI-12 spec flow on 2026-12-08 (decision D2 in the WI-12 spec): "Retry from the nightly job, through refunds. Jobs never touch payments directly."
