# D01 — Platform Foundation (module `platform`)

**Purpose:** shared services every module depends on: tenancy, identity, authorization, workflow and approvals, audit, outbox/jobs, files, search, configuration, notifications infrastructure, import/export.
**Source lineage:** reference §20.3 (shared platform services: identity, workflow, audit, master data, documents, integration), §21 (cross-cutting).

## Requirements
- **REQ-PLT-100** [P0|S0|T] Multi-tenancy with RLS; tenant, organization, site, and department hierarchy with per-level configuration inheritance.
- **REQ-PLT-101** [P0|S1|T] Users, groups, roles, and permissions; roles are bundles of fine-grained permissions; ABAC attributes: site, asset class, criticality, work type, time, delegation.
- **REQ-PLT-102** [P1|S1|T] Role catalog covering at least: maintenance manager, planner, scheduler, supervisor, technician (mechanical, electrical, instrumentation), operator, reliability engineer, storekeeper, procurement officer, EHS/permit authority, quality/calibration officer, OT engineer, executive, contractor, admin, data steward, auditor, agent (service).
- **REQ-PLT-103** [P1|S1|T] Configurable approval rules by object type, amount, risk, criticality, and site, with delegation of authority and out-of-office substitutes.
- **REQ-PLT-104** [P0|S1|T] A declarative workflow/state-machine engine with guards, roles, evidence requirements, side effects, timers, and reversal rules (REQ-PLT-022).
- **REQ-PLT-105** [P1|S1|T] Custom fields on major entities with types, validation, localization, permissions, and API exposure; versioned definitions.
- **REQ-PLT-106** [P1|S1|T] Tagging, comments, @mentions, activity feed, watchers, and attachments on all primary entities.
- **REQ-PLT-107** [P1|S1|T] Full-text search (language-aware) across entities and documents with permission trimming, filters, saved searches, and a command palette.
- **REQ-PLT-108** [P1|S1|T] Job and scheduler service for timers, reminders, escalations, PM generation, retention, and rollups, with at-least-once execution, idempotency, and visibility.
- **REQ-PLT-109** [P1|S1|T] File service with virus scanning, content-addressed storage, previews, signed URLs, size and type policies, and retention.
- **REQ-PLT-110** [P1|S1|T] Calendar service: site calendars, shifts, holidays, time zones, work-week definitions, and effective dating.
- **REQ-PLT-111** [P1|S1|T] Units service: unit registry, conversion, dimensional validation; display preferences per user.
- **REQ-PLT-112** [P1|S1|T] Code sets and mappings service with versioning, effective dates, translations, and external mappings.
- **REQ-PLT-113** [P1|S1|T] Configuration service with scopes (platform, tenant, site, asset class, role, user), validation, history, and approval for sensitive settings.
- **REQ-PLT-114** [P1|S1|T] Feature flags and kill switches with audit; defaults documented.
- **REQ-PLT-115** [P1|S1|T] Public API with API keys/OAuth clients, scopes, rate limits, and per-key audit.
- **REQ-PLT-116** [P1|S1|T] Webhooks with signed payloads, retries, dead-letter, replay, and delivery logs.
- **REQ-PLT-117** [P1|S1|T] Bulk import/export (CSV, XLSX, JSON) with validation, dry run, error reports, and idempotent re-run.
- **REQ-PLT-118** [P1|S1|T] Health, readiness, and version endpoints; graceful shutdown; background-job health.
- **REQ-PLT-119** [P2|S1|T] Print and PDF generation service for work orders, permits, reports, labels (QR/barcode) with localized templates.
- **REQ-PLT-120** [P1|S1|T] Number sequences per object type, site, and year with gap policy and collision safety.
- **REQ-PLT-121** [P1|S1|T] Soft delete and archival policies; hard delete only via governed retention.
- **REQ-PLT-122** [P1|S1|T] Locale, time zone, number, date, and unit preferences per user with tenant defaults.
- **REQ-PLT-123** [P2|S4|T] Data lineage records for imports, integrations, and agent-originated changes.
- **REQ-PLT-124** [P2|S1|D] An administrator console exposes tenants, users, roles, settings, jobs, integrations, and health.
