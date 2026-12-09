# ADR-0013: Agent UX via AG-UI streaming and a typed component registry

## Status
Accepted

## Context
Agent output must be safe, auditable, and consistent with module UI; free-form HTML is a risk.

## Decision
Use CopilotKit and the AG-UI protocol for streaming and interrupts; render agent payloads only through a registry of typed components validated by JSON Schema.

## Consequences
Constrains agent creativity by design; requires component work for new answer types.

## Alternatives considered
Raw markdown/HTML rendering (unsafe); bespoke streaming protocol (maintenance burden).

## Links
REQ-UXD-003, REQ-UXD-701
