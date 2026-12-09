# ADR-0026: SQLite local runtime profile

## Status
Accepted for local development, demonstration and acceptance testing only.

## Date
2026-12-09

## Decision owners
Project maintainers.

## Related
ADR-0003, ADR-0004, ADR-0005, ADR-0025; S0–S3.

## Context

The first executable web slice used Next.js, Drizzle and PostgreSQL-specific database constructs. Local verification and onboarding were blocked by a database service and by the need to install JavaScript dependencies. The user requested a lightweight database for a directly runnable project. A partial conversion of the existing PostgreSQL schema to SQLite would leave dialect-specific behavior and could create a misleading impression of compatibility.

## Decision

Add a separate, dependency-free local runtime under `runtime/maintain_os/` using Python's standard library HTTP server and `sqlite3`. This is the default `make dev` path. It has its own explicitly versioned schema and standard-library integration tests. The existing Next.js application remains in `apps/web/` as a legacy reference slice and is not the default runnable application.

SQLite is a **local single-node profile**, not a replacement for the production architecture decision in ADR-0004. PostgreSQL remains the intended production database until an explicit ADR and verification package justify a change. This ADR does not claim RLS equivalence: tenant isolation in the local runtime is implemented by tenant-scoped service queries and tested for cross-tenant access denial.

## Consequences

Positive:
- One command starts a working local product without Docker or external database services.
- SQLite transactions, constraints, uniqueness and foreign keys cover the current small runtime.
- The HTTP API, service layer and tests are runnable with a standard Python installation.

Trade-offs and limits:
- SQLite is a single-node database and does not provide PostgreSQL RLS or an HA deployment model.
- Write concurrency, historian throughput, retention, backups and restore operations require additional engineering before any industrial pilot.
- The Python local runtime and existing Next.js reference app are two distinct implementations; only the Python runtime is maintained as the default demo until a future stack consolidation ADR.
- OIDC, production authentication and enterprise identity are not included in the passwordless demo profile.

## Security and safety

- Bind to `127.0.0.1` by default.
- Passwordless role selection is enabled only by the local demo flag; do not expose it on a public interface.
- Queries are tenant-scoped; mutations are role-checked and audit-recorded.
- OT ingestion is read-only. No field-control write tool or endpoint is provided.
- Agent-generated proposals remain pending until a human decision and can create a draft work order only.

## Verification evidence

- Python standard-library integration tests cover work-order guards, permit gates, stock idempotency, tenant isolation, signal deduplication/late data, audit immutability, kill switch, agent proposal approval, and HTTP login/API flow.
- Full S0–S3 exit gates are **not** met by this local profile; see `docs/implementation-status.md`.
