# Epic: order events

Status: [EPIC-APPROVED] 2026-11-01

Triage: Epic. Risk: Medium. Lenses: data-integrity, external-contracts. Starts at: specifying-epics.

## Problem statement

The shop's finance team reconciles each day's takings by hand, because reporting reads the payments ledger directly and misses refunds and orders written by the nightly restock job. Support can't tell a shopper what happened to an order, because nothing records the changes to it.

## User personas

- **Priya, finance analyst:** closes each day's takings and explains any difference to the bank statement.
- **Tom, support agent:** answers "where is my order and what was I charged?".

## Capabilities

| Capability | MoSCoW | Summary |
|---|---|---|
| checkout | Must | A shopper pays for a basket and one order is written. |
| refunds | Must | A paid order is partly or fully refunded. |
| reporting | Must | A daily report sums payment totals per day. |

Product value order: reporting, then checkout, then refunds.

## Shared need

All three capabilities depend on one order-event format: checkout, refunds and reporting each produce or consume the same events about an order.

## Business rules

- BR-1 (checkout): a checkout writes exactly one order.
- BR-2 (refunds): a refund never exceeds the order's paid total.
- BR-3 (reporting): reporting reads payment totals only through order events, never from payments directly.
- BR-4 (all three): every change to an order, from the API or the nightly job, emits one order event.
- BR-5 (all three): every order event carries the order id and a sequence number, and a consumer ignores an event it has already seen.

## Acceptance criteria

- AC-1 (checkout): Given a basket and a valid card, when the shopper checks out, then one order is written and one `order.paid` event is emitted with the order id and sequence 1.
- AC-2 (checkout): Given a card that is declined, when the shopper checks out, then no order is written and no event is emitted.
- AC-3 (checkout): Given an order written by the API or the nightly job, when it is written, then exactly one order event is emitted for it, in the same format as checkout's.
- AC-4 (refunds): Given a paid order of 50, when a refund of 20 is made, then a refund of 20 is charged and one `order.refunded` event is emitted.
- AC-5 (refunds): Given a paid order of 50 already refunded 40, when a refund of 20 is asked for, then it is refused and no event is emitted.
- AC-6 (reporting): Given a day's order events, when the daily report runs, then its total equals paid minus refunded for that day, read from events only.
- AC-7 (reporting): Given the same event delivered twice, when the report runs, then it is counted once.

## Success metrics

- Leading: share of order changes with an event, from the event log against the orders table; target 100% within two weeks of the first release.
- Lagging: days on which the daily report matches the bank statement without a manual correction; from 60% today to 95% after one month.

## MVP success criteria

The daily report matches the bank statement for paid orders (AC-6, AC-7) with every order change, from any entry path, emitting one event (AC-3). Refunds can follow.

## Risks

Class Medium (data-integrity, external-contracts). A missed or doubled event makes the report wrong, which finance would act on. The event format is read by every capability, so a change to it reaches all three.

## Decision log

| Date | Decision | By |
|---|---|---|
| 2026-11-01 | One order-event format for all three capabilities, owned by the order events component | owner |
