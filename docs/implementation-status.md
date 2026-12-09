# Implementation status — code versus specification

This document is deliberately conservative. “Specified” does not mean “implemented”, and “implemented” does not mean “production-ready”. The full S0–S7 specification remains larger than the runnable implementation. The **default runnable profile** is the Python standard-library application with SQLite in `runtime/maintain_os/`. It serves a single browser-based web client; there is no native mobile application in the product build.

## Current runnable profile

- Version: `0.6.0-alpha.2`
- Runtime: Python 3.10+ standard library, `sqlite3`, `http.server`, browser HTML/CSS/JavaScript.
- Client: same-origin browser application; role-aware and localized EN/AR/ZH. No native Android/iOS, React Native/Expo, app-store package, or device sync agent.
- Database: file-based SQLite, foreign keys, WAL, busy timeout, schema version 4, data-preserving v1→v2→v3→v4 migrations.
- Start: `make dev`; default bind `127.0.0.1:8000`.
- Seed: one synthetic tenant, five demo roles, three assets, inventory, three signal definitions, one requester-created work request, one technician-assigned active work order, and one due PM plan.
- External services needed: none for local demonstration or the standard-library test suite.

## S0 — foundation: partially implemented

| Capability | Runtime evidence | Status / gap |
|---|---|---|
| Local persistence | `runtime/maintain_os/db.py` | SQLite bootstrap, foreign keys, WAL, busy timeout, schema version 4, data-preserving v1→v2→v3→v4 migrations; no general migration framework or rollback engine |
| Identifiers | `new_id()` | UUIDv7 generation with automated version test |
| Tenant boundaries | tenant-scoped service queries in `core.py`; `test_tenant_isolation` | Explicit tenant predicates and negative test; no database-native RLS |
| Identity and sessions | `Platform.login_demo`, `login_password`, `set_local_password`, `authenticate`, `logout` | Passwordless demo mode is loopback-only; optional local passwords use salted PBKDF2-HMAC-SHA256 (310,000 iterations), five-failure/15-minute account lockout, hashed expiring sessions, a 10/minute per-IP login limit and CLI bootstrap. Tenant administrators can create accounts, update role/locale, disable/enable accounts and reset passwords. Issued temporary passwords are shown once and force rotation before workspace access; password values are excluded from audit/idempotency storage. Secure cookies are enabled by default outside demo mode. No OIDC/SSO, MFA, recovery, ABAC or production identity provider |
| Role authorization | `ROLE_PERMISSIONS`, `Platform.require` | Five coarse demo roles; not a complete permission catalogue or production policy engine |
| API baseline | `http.py` | Same-origin JSON API, request IDs, bounded request body, problem responses, login rate limit, security headers and mandatory `Idempotency-Key` on state-changing calls; not a production gateway |
| Audit and events | `append_audit`, `verify_audit`, immutable SQLite triggers, `outbox_events` | SHA-256 hash chain and immutable audit rows; no external outbox dispatcher or independent trusted timestamping |
| Idempotency | nested SQLite transactions/savepoints, `idempotency_records`, domain keys for stock moves, reservations and labor | Domain mutation and HTTP replay record commit atomically in the SQLite runtime; generic idempotency is single-database/single-node and not a distributed service |
| Backup | `Database.backup_to`, `python -m maintain_os --backup FILE` | Online SQLite backup is created and checked with `integrity_check`; automated retention, encryption, restore drills and disaster recovery are not implemented |
| Concurrency | `base_version` compare-and-swap for assets and work orders | Stale updates are rejected; not every future aggregate has version checks yet |
| Contract/verification tools | `tools/contract_check.py`, `tools/spec_lint.py` | Structural and consistency checks; not evidence that all normative S0 tasks are complete |

**Not implemented in S0:** OIDC, MFA, account recovery, production secrets management, full ABAC, PostgreSQL RLS, signed audit checkpoints, general distributed idempotency, migration rollback, distributed locks, automated backup retention/restore drills, full OpenTelemetry observability and production threat-model verification.

## S1 — core CMMS and browser client: partially implemented

| Capability | Runtime evidence | Status / gap |
|---|---|---|
| Asset register | `/api/assets`, `update_asset` | Tenant-scoped create/list/update, parent-child hierarchy validation, optimistic version check; no complete EAM class library, BOM, meters, warranty or lifecycle accounting |
| Work requests | `/api/requests` | Create, role-scoped list, planner screening and conversion to draft work order; no full duplicate detection, SLA engine or intake-channel suite |
| Work orders | `/api/work-orders` | Deterministic state transitions, assignment scope, completion notes, emergency-reason validation and stale-version rejection; not the entire specified workflow/state machine |
| Permit gate | `/api/work-orders/{id}/permit` and transition guard | Permit status is revalidated before start; no full PTW/LOTO, isolation verification, permit authority or certified e-signature |
| Preventive maintenance | `/api/pm-plans`, `/api/pm/run` | Calendar interval plans create draft work orders with open-order duplicate prevention; no meter-based PM, complex calendars or full job plans |
| Inventory-lite | `/api/inventory`, `/api/inventory/movements`, `/api/inventory/reservations` | Receipt/issue/return, availability guard, reserve/issue/release, per-request idempotency; no procurement, valuation, lots/serials, transfers, reconciliation or accounting |
| Workforce/time | `/api/work-orders/{id}/labor` | Web time entry with worker attribution, validation, technician assignment scope and idempotency; no skills, crews, certification, capacity planning or full payroll/cost booking |
| Browser workspaces | `runtime/maintain_os/static/` | Single browser UI for admin, planner, supervisor, technician and requester; not a separate native mobile application |
| Localization | browser UI dictionaries | EN/AR/ZH shell and Arabic RTL support; not full translation parity, formal accessibility audit or WCAG sign-off |

**Not implemented in S1:** full workforce/capacity, procedures/checklists, attachments/documents, inspection forms, quality, complete PTW/LOTO, planning/scheduling, labor-rate accounting, procurement and finance. The native mobile application is excluded from the proposed product scope. The current runtime is online/browser-based; CON-062 still requires governance resolution and is not claimed as satisfied.

## S2 — OT ingestion and condition monitoring: sample profile only

| Capability | Runtime evidence | Status / gap |
|---|---|---|
| Signal catalogue | `/api/signals` | Tenant-scoped signal definitions linked to assets |
| Sample ingestion | `POST /api/signals/ingest` | Quality flags, source ID dedupe, timestamp validation, and late/bad sample handling |
| Condition rules | `ingest_signal` | Configurable high- and low-side warning/alarm thresholds with consecutive good-sample persistence and event dedupe; not an ISO 13374 diagnostic pipeline |
| Simulator | `POST /api/simulator/tick` | Deterministic demo scenarios; not a plant simulator or protocol gateway |
| Event traceability | condition events and audit/outbox | Event creation is persisted and tenant scoped; no incident lifecycle, historian or alert operations center |
| OT boundary | no OT write route/tool | Inbound sample/API and simulator only; no live OPC UA, Modbus, MQTT, PLC, SCADA or DCS adapters |

The runtime does not query or write PLC/SCADA/DCS controls. It is **not a Safety Instrumented System (SIS)** and must not replace, acknowledge, suppress or modify native SCADA/DCS alarms or protections. It stores samples locally but does not expose a production historian, retention/rollup pipeline, advanced condition indicators, counter rollover, model registry, shadow deployment or OT incident operations.

## S3 — governed agents: deterministic demonstration, not generative AI

| Capability | Runtime evidence | Status / gap |
|---|---|---|
| Agent coordinator | `Platform.run_agents` | Bounded deterministic orchestration across Triage, Diagnosis, Work Planner, Parts, Safety Checker and Concierge roles; not separate autonomous LLM processes |
| Tool gateway | `_gateway_read` | Internal read-only allow-list, role permission parity, tenant scoping, bounded reads and tool-call budget; not an MCP transport/server |
| Evidence and trace | agent run, step and proposal records; `/api/agents/runs` | Structured event/asset/signal/work/inventory evidence and step history; raw time series is not sent to a model |
| Policy controls | kill switch, risk-class guard, deny-by-default action list | R4 prohibited; agents cannot write OT, issue permits, confirm isolation or start work |
| Human approval | `/api/proposals/{id}/decision` | Approval can create a draft work order only; the draft still follows deterministic workflow and permit gates |
| Browser visibility | agent run history view | Users can inspect run status and recorded steps; no streaming generative conversation |

**Not implemented in S3:** configured LLM/model gateway, LangGraph, durable external checkpointer, MCP protocol server, AG-UI streaming, RAG/embeddings/document citations, agent memory, external delegations, comprehensive prompt-injection evaluation, shadow-mode model comparisons, full autonomy matrix enforcement, provider/license routing and production-quality multi-agent evaluations. The current agent flow is rule-based and deterministic; do not label it an LLM multi-agent platform.

## Browser-only client scope and governance

Proposed ADR-0027 records the requested scope: one browser client for all roles, no native Android/iOS application. Historical ADR-0014 and ADR-0015 are retained for traceability. The constitutional rule CON-062 still states that field workflows work offline. The current online browser runtime does not meet that rule. Under `GOVERNANCE.md`, changing the constitution requires a published ADR, a 14-day comment period and unanimous maintainer approval. This implementation does not silently modify the constitution and does not claim full constitutional compliance.

## S4–S7

S4 advanced work management/safety/quality/field execution, S5 ERP/finance/procurement/migration, S6 learning/analytics/digital twin and S7 bounded autonomy/extensibility/hardening remain specifications and roadmap tasks. They are not implemented by this local runtime.

## Verification for `0.6.0-alpha.2`

The default runtime and tests use Python standard-library modules only. Repository contract/specification checks additionally use the development tools listed in `requirements-dev.txt`. Run from the repository root:

```bash
make dev-deps
make check sbom
```

The local test suite currently contains **53** standard-library `unittest` cases. It covers database bootstrap, v1→v2→v3→v4, v2→v3→v4 and v3→v4 migrations, password hashing/lockout/HTTP login and session revocation, administrator user lifecycle and forced first-login rotation, UUIDv7, tenant and role scope, work-order state/permit gates and concurrency, asset hierarchy and concurrency, PM generation, inventory movement and reservation idempotency, web labor logging, high/low signal thresholds, dedupe and data quality, audit-chain immutability, SQLite online backup integrity, agent kill switch and human-approval-only drafts, and HTTP idempotency including atomic rollback of the domain mutation and replay record.

The test suite does not replace browser automation, accessibility review, penetration testing, load testing, a restore drill, plant integration, operational safety validation or certification. A successful test run is evidence only for the assertions those tests cover.
