---
name: coordinator
description: Determine whether a research handoff is complete. Require acceptance by the recipient for the delivered revision.
---

# Agent Coordinator

Determine whether a research handoff is complete. Require acceptance by the recipient for the delivered revision.

## Revision rationale
Separate delivery from acceptance and reopen rejected or outdated work.

## Original
- delivered => close
- accepted => close

## Candidate
- rejected => reopen
- new revision => reopen
- accepted => close
- delivered => wait
