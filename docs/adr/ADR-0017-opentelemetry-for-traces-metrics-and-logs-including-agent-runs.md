# ADR-0017: OpenTelemetry for traces, metrics, and logs including agent runs

## Status
Accepted

## Context
End-to-end correlation from signal to action to audit is a product requirement.

## Decision
OTel SDKs in all processes; collector; correlated trace ids in audit and agent runs; GenAI semantic conventions where stable; vendor-neutral exporters.

## Consequences
Vendor neutrality; convention churn requires pinning and adapters.

## Alternatives considered
Vendor-specific tracing only (lock-in).

## Links
CON-082, REQ-OPS-001
