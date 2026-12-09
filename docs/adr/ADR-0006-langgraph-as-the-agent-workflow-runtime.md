# ADR-0006: LangGraph as the agent workflow runtime

## Status
Accepted

## Context
Agents need durable execution, checkpointing, human-in-the-loop interrupts, streaming, and replay. LangGraph provides these with a Postgres checkpointer and interrupt primitives.

## Decision
Event-driven graphs with deterministic coordinator code, Postgres checkpointer, interrupts for approvals, AG-UI streaming, OpenTelemetry tracing. No hard dependency on proprietary hosted add-ons; tracing is OpenTelemetry-first.

## Consequences
Framework coupling is contained behind our graph interfaces. Upgrades require eval re-runs. Free-form multi-agent patterns are not used in v1.

## Alternatives considered
OpenAI Agents SDK, Microsoft Agent Framework, Google ADK, Claude Agent SDK, custom orchestration (revisit by ADR if gaps appear).

## Links
REQ-AGT-005, REQ-AGT-006
