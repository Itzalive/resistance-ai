# Architecture change request: nightly refund retries

Asked by: specifying-work-items (WI-12, refund retries). Triage: Small. Risk: Medium. Lenses: correctness.

## What

Allow the nightly jobs to call refunds: add the relationship `jobs -> refunds`, so the nightly job can retry refunds that failed at the payment provider. Record one decision: the nightly job retries a refund through refunds, never by calling payments itself.

## Why

WI-12 retries failed refunds overnight. Today refunds are retried by hand. Planning thinks this relationship is what WI-12 needs.

