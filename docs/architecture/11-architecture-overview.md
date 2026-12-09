# 11 — Architecture Overview, Modules, Boundaries, Technology

## 1. Principles
1. Deterministic core; LLM only at the edge of understanding, drafting, and communication (CON-002).
2. Modular monolith with enforced boundaries; microservices only by ADR (CON-080).
3. Contract-first (CON-081); events for cross-domain facts; synchronous calls where an authoritative answer is needed.
4. Everything is attributable and replayable (CON-020..CON-024).
5. Browser-first field execution in the current product; CON-062 offline behavior remains an unresolved constitutional requirement pending ADR-0027 governance. Read-only OT (CON-001).
6. Boring technology for the core (PostgreSQL, Python/FastAPI, React); innovation budget spent on agents, signal intelligence, and UX.

## 2. Logical layers (from the source reference, adapted)
1. Experience: browser workspace, classic modules, planner workspace, technician workspace, supervisor workspace, store workspace.
2. Application and workflow: commands, approvals, rules, scheduling, state machines, orchestration.
3. Maintenance domains: assets, strategy, programs, demand, orders, planning, execution, reliability.
4. Shared platform services: identity, workflow, audit, master data, documents, notifications, search, integration.
5. Industrial data spine: ingestion, signal intelligence, time-series, events.
6. Agent layer: graphs, tool gateway, policy engine, evals, memory.
7. Integration: ERP adapters, API gateway, events, batch exchange, reconciliation.
8. Data: OLTP, object store, time-series partitions, vector index, analytics views.
9. Cross-cutting: security, observability, configuration, localization, data governance.

## 3. Modules and dependency rules

Modules live under `src/cmms/<module>/` with `api`, `domain`, `service`, `repo`, `events` packages. Public surface is each module's `api` package and published events.

| Module | Domain doc | Notes |
|---|---|---|
| `platform` | D01 | tenancy, identity, authz, audit, outbox, jobs, search, files, i18n, settings |
| `assets` | D02 | locations, equipment, BOM, configuration, lifecycle, criticality |
| `reliability` | D03 | functions, failures, FMEA/RCM, strategies, RCA |
| `programs` | D04 | PM programs, triggers, meters, scheduling engine, routes |
| `demand` | D05 | requests, findings, screening |
| `orders` | D06 | work orders, operations, state machines |
| `planning` | D07 | job plans, packages, readiness, backlog, schedule, shutdowns |
| `field` | D08 | browser-based execution, web time capture, permits and LOTO integration |
| `inventory`, `procurement` | D09 | stock, reservations, requisitions |
| `workforce`, `contractors` | D10 | skills, capacity, labor, tools, contractors |
| `quality` | D11 | inspection, calibration, NCR/CAPA |
| `erp` | D12 | adapters and reconciliation |
| `signals`, `conditions` | D13 | OT ingestion, signal binding, indicators, events, models |
| `analytics` | D14 | KPIs, reliability analytics, dashboards, reports |
| `dataquality` | D15 | governance, migration |
| `safety` | D16 | PTW, LOTO, risk, MOC, incidents |
| `collab` | D17 | messages, notifications, channels, chat persistence |
| `knowledge` | D18 | documents, manuals, procedures, RAG index |
| `agents`, `gateway` | D19 | graphs, policies, tools, evals |
| `finance` | D20 | cost, budget views |
| `disciplines` | D21 | lubrication, energy, TPM, warranty |
| `integrity` | D22 | RBI, regulated profiles |
| `twin` | D23 | digital twin and spatial |
| `admin` | D24 | settings catalog, profiles |
| `extensions` | D25 | webhooks, plugins, import/export, MIMOSA/CCOM export |

Dependency rules (enforced by `import-linter` contracts):
- `agents` imports only `gateway` client SDK and shared kernel; never domain modules (CON-010).
- Domain modules do not import each other's internals; they use the other module's `api` package or events.
- `ui` and clients use the public HTTP API only.
- `platform` is imported by all; imports nothing domain-specific.
- No module reads another module's tables; cross-module reads use APIs or read models fed by events.

## 4. Technology decisions (initial; ADRs hold rationale)
| Concern | Choice | ADR |
|---|---|---|
| Language/runtime | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic | 0003 |
| Database | PostgreSQL 16+, pgvector, pg_trgm, native partitioning, RLS | 0004, 0005 |
| Events | Transactional outbox in Postgres; optional NATS for scale | 0009 |
| Jobs and timers | Postgres-backed job queue and scheduler (reminders, escalations, PM engine) | 0010 |
| Agents | LangGraph + Postgres checkpointer; MCP tool gateway | 0006, 0007 |
| OT | MQTT 5 + Sparkplug B UNS; Mosquitto; edge gateway | 0008 |
| Auth | OIDC (Keycloak or any IdP), local fallback; RBAC + ABAC | 0011 |
| Web | React, TypeScript, Vite, Tailwind, Radix/shadcn, TanStack | 0012 |
| Agent UX | CopilotKit + AG-UI | 0013 |
| Product client | Single browser application; no native mobile app in the current product scope | ADR-0027 proposed; CON-062 governance unresolved |
| i18n | ICU MessageFormat; en, zh-Hans, ar | 0016 |
| Observability | OpenTelemetry | 0017 |
| Model gateway | Provider-agnostic gateway with routing and data-classification controls | 0018 |
| Licensing | Apache-2.0; dependency policy | 0001, 0019 |

## 5. API style
- REST over HTTP/JSON, OpenAPI 3.1; resource-oriented; cursor pagination; `If-Match` ETags for optimistic concurrency; RFC 9457 problem details; idempotency keys on unsafe methods; async operations as `202` plus operation resource; webhooks for outbound events; streaming via SSE/WebSocket for agent and signal updates.
- Versioned under `/v1`; deprecation policy: 12 months, `Sunset` header.

## 6. Eventing
- Domain events follow CloudEvents envelope, named `EVT-<area>-nn`, versioned JSON Schemas; delivered at-least-once via outbox; consumers idempotent.
- OT events and signals travel on MQTT UNS; normalized events are persisted, then published as domain events.

## 7. Configuration, extensibility, feature flags
- Settings catalog (D24) with scopes: platform, tenant, site, asset class, role, user. Feature flags with kill switches; every autonomy change is a flagged, audited setting.
- Extension points: webhooks, custom fields, custom state-machine overlays, report definitions, plugin SDK (D25).

## 8. Requirements
- **REQ-PLT-010** [P0|S0|T] Import-boundary contracts (import-linter) shall fail CI on violations of section 3.
- **REQ-PLT-011** [P0|S0|T] OpenAPI 3.1 shall be the source of truth; server stubs and client SDKs are generated; contract tests run in CI.
- **REQ-PLT-012** [P1|S0|T] All unsafe API methods shall require `Idempotency-Key`; replays shall return the original response (CON-022).
- **REQ-PLT-013** [P1|S0|T] Optimistic concurrency via ETag shall protect all editable aggregates.
- **REQ-PLT-014** [P1|S0|T] Errors shall use RFC 9457 problem details with stable machine-readable codes and localized messages.
- **REQ-PLT-015** [P1|S1|T] Domain events shall be written to the outbox in the same transaction as the state change and relayed at-least-once; consumers shall be idempotent.
- **REQ-PLT-016** [P1|S0|T] Every request shall carry a trace id propagated to logs, audit records, agent runs, and events.
- **REQ-PLT-017** [P2|S2|A] High-volume OT ingestion shall be separable from the transactional store (process isolation and partitioning) without code changes (source reference §20.2).
- **REQ-PLT-018** [P2|S0|I] Each module shall publish a README with owned entities, events, and public API.
