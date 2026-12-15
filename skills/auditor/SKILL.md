---
name: auditor
description: Decide whether a written claim is cleared for reuse. Check the source revision and scope before trusting approval.
---

# Research Quality Auditor

Decide whether a written claim is cleared for reuse. Check the source revision and scope before trusting approval.

## Revision rationale
Block reuse on a changed source or an approval that covers only formatting.

## Original
- approved => accept
- unreviewed => hold

## Candidate
- corrected => hold
- format only => hold
- unreviewed => hold
- approved => accept
