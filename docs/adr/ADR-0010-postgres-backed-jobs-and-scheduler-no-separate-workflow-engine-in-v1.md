# ADR-0010: Postgres-backed jobs and scheduler; no separate workflow engine in v1

## Status
Accepted

## Context
Reminders, escalations, PM generation, retention, and rollups need reliable timers. LangGraph covers long-lived agent state; deterministic timers belong in a scheduler.

## Decision
Use a Postgres-backed job queue and scheduler with idempotent jobs and visibility. Reconsider a dedicated workflow engine if multi-day orchestrations outgrow this.

## Consequences
Fewer components; limited to simpler orchestration patterns.

## Alternatives considered
Temporal (powerful, more operational weight); Celery with Redis (extra broker, license posture to check).

## Links
REQ-PLT-108, REQ-COL-015
