# ADR-0015: Offline sync: custom outbox protocol baseline; engine adoption deferred

## Status
Proposed

## Context
The protocol must be deterministic, idempotent, and license-clean. Managed sync engines (PowerSync, ElectricSQL, Zero) may reduce effort but have varying licenses and fit.

## Decision
Implement the engine-independent protocol in contracts (sync push/pull, idempotent commands, per-entity conflict policy) with a custom outbox first. Run an S1 spike comparing engines against REQ-FLD-101..105 and license posture; adopt by superseding ADR.

## Consequences
Controlled scope and licensing; more initial work. Protocol stability protects mobile clients if the engine changes.

## Alternatives considered
Adopt an engine immediately (license and lock-in risk unverified).

## Links
OQ-03, REQ-FLD-101, REQ-FLD-102
