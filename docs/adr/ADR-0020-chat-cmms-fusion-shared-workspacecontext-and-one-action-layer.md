# ADR-0020: Chat-CMMS fusion: shared WorkspaceContext and one action layer

## Status
Accepted

## Context
Users should not choose between chat and classic screens; both must act on the same objects with the same safety.

## Decision
A shared WorkspaceContext, an always-visible agent dock, navigation actions from chat, typed cards with drill-through, and one command API/tool gateway for all actions.

## Consequences
Requires disciplined context design and permission parity; avoids a parallel 'AI-only' stack.

## Alternatives considered
Separate chatbot app (context loss, duplicated permissions).

## Links
REQ-UXD-001, REQ-UXD-002, REQ-UXD-201
