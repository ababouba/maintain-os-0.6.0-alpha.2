# ADR-0004: PostgreSQL as primary store including time-series via native partitioning

## Status
Accepted

## Context
Transactional integrity, RLS, JSON, full-text, pgvector, and partitioning cover core needs with one operational surface.

## Decision
PostgreSQL 16+ with pgvector and pg_trgm. Signal samples use native range partitioning with rollups. Adapters for dedicated time-series engines remain optional (ADR-0021).

## Consequences
Fewer moving parts; time-series scale limits must be load-tested (OQ-04, REQ-NFR-002).

## Alternatives considered
Dedicated time-series database as a requirement (more components); document database (weaker integrity).

## Links
REQ-PLT-033, REQ-PLT-036
