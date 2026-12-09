# ADR-0009: Domain events via transactional outbox

## Status
Accepted

## Context
State changes and event publication must be consistent without distributed transactions.

## Decision
Events written to outbox in the same transaction; relay delivers at-least-once; consumers idempotent; CloudEvents envelope; optional NATS for scale.

## Consequences
Duplicate deliveries are possible and handled; operational tooling for DLQ and replay is required.

## Alternatives considered
Dual writes (inconsistent); CDC only (heavier setup).

## Links
REQ-PLT-015
