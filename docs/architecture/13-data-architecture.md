# 13 — Data Architecture

## 1. Stores
| Store | Contents | Notes |
|---|---|---|
| PostgreSQL (OLTP) | Domain entities, audit, outbox, workflow definitions, agent runs, proposals | RLS tenant isolation; Alembic migrations |
| PostgreSQL (partitioned time-series) | Signal samples, indicators, PLC state and counter samples | Native range partitioning by time and hash by tenant/signal; rollup tables; retention jobs |
| pgvector | Embeddings of documents, procedures, failure histories | Per-tenant namespaces; embedding model versioned |
| Object storage (S3 API) | Photos, drawings, manuals, certificates, exports, waveform snapshots | Content-addressed; malware scan; signed URLs |
| Browser session and transient client state | Navigation context, unsaved form state, short-lived view cache | No authoritative records, secrets, or offline command queue are stored in the browser; all mutations require the server |
| Analytics views | Materialized views and a read-model schema | Optional external warehouse via CDC export |

The current runnable profile uses a single SQLite database and a same-origin browser client (ADR-0026). The PostgreSQL, object-store, vector, and partitioned time-series rows above describe the target production architecture, not the SQLite alpha implementation. Time-series adapters (TimescaleDB with its non-Apache features, ClickHouse, VictoriaMetrics) are optional behind a repository interface; none is required (ADR-0004, OQ-04).

## 2. Multi-tenancy
Shared schema with `tenant_id` and PostgreSQL RLS (default); schema-per-tenant or database-per-tenant supported for regulated customers. Tenant context is set per request/job/agent-run; tests assert cross-tenant denial for every table (REQ-SEC-003).

## 3. Audit and event log
- `audit_event` append-only with hash chain (`prev_hash`, `hash`) and periodic anchoring (signed daily digest exportable to WORM storage).
- `outbox_event` transactional; relay marks delivered; dead-letter with replay tooling.
- Agent traces (`agent_run`, `agent_step`, `tool_call`) are first-class and linked to audit events.

## 4. Time-series model
- `signal(id, tenant, binding_id, unit, kind, sampling_class, quality_policy)`.
- `signal_sample(signal_id, ts, value, quality, source_ts, ingest_ts)` partitioned daily; late-arrival handling by source timestamp; dedupe key `(signal_id, source_ts, source_seq)`.
- `condition_indicator_sample(indicator_id, ts, value, regime_id, confidence)`.
- Rollups: 1 min, 15 min, 1 h, 1 d (min, max, mean, p95, count, bad-quality count) built by jobs; raw retention default 90 days, rollups 5 years (configurable, REQ-DGM-*).
- High-frequency waveforms are not stored continuously; edge computes features and uploads snapshots on demand or on event to object storage (REQ-CMN-006).

## 5. Reference and master data
Controlled code sets with versioning and mappings: failure taxonomy (ISO 14224-aligned), priorities, work types, units (SI), currencies, calendars, skills, permit types, document types, reason codes. External code mappings for ERP. Migration tooling in D15.

## 6. Data quality
Quality dimensions and rules from the source reference §17: completeness, validity, uniqueness, consistency, timeliness, accuracy; rules run at capture, nightly, and on import; issues become `DataQualityIssue` with owners; an agent (AGT-07) assists remediation under L2/L3 limits.

## 7. Privacy and retention
Retention policies per entity class with legal hold; PII minimization; export and erasure workflows where applicable; data classification tags (public, internal, confidential, OT-sensitive) on entities, documents, and signal groups; classification gates what agents and external models may see (CON-043).

## 8. Requirements
- **REQ-PLT-030** [P0|S0|T] RLS shall protect every tenant-scoped table; migrations shall fail CI if a table lacks a policy.
- **REQ-PLT-031** [P0|S0|T] Audit events shall be append-only and hash-chained (CON-021); a verifier job shall detect tampering.
- **REQ-PLT-032** [P1|S2|T] Signal ingestion shall dedupe by source identity and handle late and out-of-order samples.
- **REQ-PLT-033** [P1|S2|T] Time-series partitions and rollups shall be managed automatically with documented retention.
- **REQ-PLT-034** [P1|S3|T] Embeddings shall record model id and version; re-embedding shall be a managed migration.
- **REQ-PLT-035** [P1|S1|T] All stored measurements shall include unit and quality (CON-074).
- **REQ-PLT-036** [P2|S2|A] Storage adapters shall be swappable behind repository interfaces with contract tests.
- **REQ-PLT-037** [P1|S1|T] Data classification tags shall propagate to search, RAG, exports, and agent context builders.
