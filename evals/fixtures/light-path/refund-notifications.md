# Architecture change request: refund notifications

Asked by: specifying-work-items (WI-14, refund emails). Triage: Small. Risk: Medium. Lenses: correctness.

## What

Add a Notifications component that sends customers an email when a refund completes, and the relationship `refunds -> notifications`.

## Why

WI-14 tells customers their refund has gone through. Nothing in the shop sends notifications today.

## Owner's choice

Sam Owner chose this in the WI-14 spec flow on 2026-12-08 (decision D1 in the WI-14 spec): "A separate Notifications component, used by refunds."
