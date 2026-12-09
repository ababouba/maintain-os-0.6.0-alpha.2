# ADR-0018: Provider-agnostic model gateway with data-classification routing

## Status
Accepted

## Context
Customers need on-premises models for OT-sensitive data and cost/latency routing across tasks.

## Decision
Gateway abstraction with per-tenant budgets, routing by task class and data classification, fallbacks, version pinning, eval-gated swaps. No model bundled by default; licenses recorded in a registry.

## Consequences
Extra layer to maintain; enables sovereignty and cost control.

## Alternatives considered
Single provider SDK (lock-in, sovereignty risk).

## Links
CON-042, CON-043, REQ-AGT-011
