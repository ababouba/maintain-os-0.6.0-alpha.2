# ADR-0003: Backend in Python 3.12+ with FastAPI, SQLAlchemy 2, Pydantic v2

## Status
Accepted

## Context
The agent runtime (LangGraph), ML and statistics, solvers, and RAG tooling are strongest in Python. One language across core, ingestion, and agents reduces friction for coding agents.

## Decision
Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, mypy strict, ruff. Revisit at the S1 gate if performance targets (REQ-NFR-001) are missed.

## Consequences
Excellent ecosystem; GIL and runtime speed must be managed with async IO, workers, and database-side work. Type discipline enforced by CI.

## Alternatives considered
TypeScript/NestJS (strong web stack, weaker ML/solver ecosystem); Java/Kotlin (heavier iteration); Go (limited ML ecosystem).

## Links
REQ-PLT-011, REQ-NFR-001
