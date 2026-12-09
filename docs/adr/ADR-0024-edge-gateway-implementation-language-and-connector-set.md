# ADR-0024: Edge gateway implementation language and connector set

## Status
Proposed

## Context
The gateway runs in constrained OT environments and must enforce read-only drivers, buffering, and signed config pulls. Candidate stacks differ in footprint and OPC UA library licenses.

## Decision
Prototype in Python for v1 behind a stable gateway protocol; evaluate Go or Rust for a leaner build if resource targets (REQ-NFR-012) are missed. Decide OPC UA and PLC connector libraries per OQ-07 with license review.

## Consequences
Faster initial delivery; possible later rewrite behind the same protocol.

## Alternatives considered
Go from the start (smaller footprint, fewer connectors); vendor gateways only (lock-in).

## Links
OQ-07, REQ-CMN-103, REQ-NFR-012
