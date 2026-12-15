---
name: resolution
description: Decide whether to refund, decline or escalate a fictional subscription dispute. Never execute a payment.
---

# Customer Resolution

Decide whether to refund, decline or escalate a fictional subscription dispute. Never execute a payment.

## Revision rationale
Check for a prior refund and a disputed charge before applying the ordinary refund window.

## Original
- within 30 days => refund
- past 30 days => decline

## Candidate
- refund issued => decline
- disputed charge => escalate
- within 30 days => refund
- past 30 days => decline
