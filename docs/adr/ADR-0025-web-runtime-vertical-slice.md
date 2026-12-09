# ADR-0025: Keep the Next.js web runtime as an explicitly scoped S0–S3 vertical slice

## Status
Accepted for prototype/pilot engineering only; not the final platform runtime decision.

## Context
The uploaded repository contains a substantial Next.js App Router + TypeScript + Drizzle implementation for CMMS fundamentals, read-only signal workflows, audit, and governed deterministic agent proposals. The main architecture ADRs specify Python/FastAPI for the backend and React/Vite for the web client.

## Decision
Preserve the existing Next.js application under `apps/web` as the first executable vertical slice rather than silently rewriting its stack or representing the partial Python foundation as a running API. The architecture mismatch is visible in the README and implementation audit. No claim is made that this decision supersedes ADR-0002, ADR-0003, ADR-0012, or ADR-0006.

## Consequences
**Scope update:** ADR-0026 supersedes this decision for the default local runnable profile only. The Python + SQLite runtime is now the default `make dev` target; this Next.js app is retained as a legacy/reference vertical slice and is not the default runtime. This update does not imply that the app has been ported or that the normative production ADRs have changed.

The app gives contributors a runnable target for reviewing CMMS flows. It remains demo-only until OIDC, PostgreSQL RLS, production migrations, automated app tests, threat modeling, and domain review are implemented. Agent logic remains deterministic; there is no LLM provider or LangGraph runtime. OT remains read-only.

The team must later make an explicit architecture decision: (A) port the vertical slice into the normative FastAPI + React architecture, or (B) revise the core ADRs after a measured technical and operational review. Do not build a second competing backend before that decision.
