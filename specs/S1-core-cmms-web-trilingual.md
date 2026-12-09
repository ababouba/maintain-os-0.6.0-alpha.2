# S1 — Core CMMS, Browser Client, Trilingual Shell

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
A usable browser-based CMMS: assets, requests, work orders, PM basics, inventory-lite, web-based field execution, workforce basics, documents, notifications, KPIs, and the workspace shell in English, Chinese, and Arabic. No native mobile application is part of this product scope; the CON-062 conflict is tracked by proposed ADR-0027.

## Entry conditions
S0 exit gate passed.

## Gating scenarios
SCN-001, SCN-002, SCN-007, SCN-019, SCN-030 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S1-001** Identity, roles, approvals, administration
  - Goal: OIDC login, token lifecycle, session revocation, step-up; users/roles/permissions/ABAC; approval rules; SoD policies; settings registry and admin UI from `docs/domain/D24-settings-catalog-admin.md`; industry profiles; settings import/export.
  - Read first: `docs/domain/D01-platform-foundation.md`, `docs/domain/D24-settings-catalog-admin.md`
  - Scope (paths): `src/cmms/platform/identity/`, `src/cmms/admin/`
  - Requirements: `REQ-PLT-101..103`, `REQ-PLT-122`, `REQ-PLT-124`, `REQ-SEC-002`, `REQ-SEC-006`, `REQ-ADM-001..006`
  - Verification: auth and SoD tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-002** State-machine engine
  - Goal: Declarative state machines (states, transitions, guards, roles, evidence, side effects, reversal), engine, mutation tests for guards, configurable header states.
  - Read first: `docs/architecture/12-domain-model.md`
  - Scope (paths): `src/cmms/platform/workflow/`
  - Requirements: `REQ-PLT-022..025`, `REQ-PLT-104`
  - Verification: mutation score meets REQ-NFR-105
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-003** Platform services
  - Goal: Custom fields, tags/comments/watchers/attachments, language-aware search and command palette API, job scheduler, file service with scanning, calendars, units, code sets, configuration service, feature flags, API keys, webhooks, bulk import/export, health endpoints, print/PDF and labels, number sequences, soft delete, bitemporal helpers, classification propagation, secrets abstraction, audit read and rate limits, outbox relay.
  - Read first: `docs/domain/D01-platform-foundation.md`, `docs/architecture/13-data-architecture.md`
  - Scope (paths): `src/cmms/platform/`
  - Requirements: `REQ-PLT-005`, `REQ-PLT-015`, `REQ-PLT-021`, `REQ-PLT-035`, `REQ-PLT-037`, `REQ-PLT-105..121`, `REQ-SEC-004`, `REQ-SEC-009`, `REQ-SEC-011`, `REQ-EXT-001`, `REQ-EXT-002`
  - Verification: integration tests per service
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-004** Assets
  - Goal: Hierarchy, equipment, classes with ISO 14224-aligned starters, BOM, installation history (bitemporal), criticality, meters, measurement points, labels and scan resolution, asset 360 timeline API, duplicates/merge, search, bulk import, naming rules.
  - Read first: `docs/domain/D02-assets.md`
  - Scope (paths): `src/cmms/assets/`
  - Requirements: `REQ-AST-001..030`
  - Verification: property tests for hierarchy moves and history
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-005** Failure taxonomy and capture
  - Goal: Versioned code sets (mode, mechanism, cause, remedy), validation by class, completion capture integration.
  - Read first: `docs/domain/D03-reliability-engineering.md`
  - Scope (paths): `src/cmms/reliability/`
  - Requirements: `REQ-REL-001..002`
  - Verification: taxonomy validation tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-006** Work demand
  - Goal: Intake channels, screening workflow, priority matrix, SLAs, duplicate linking, requester feedback, emergency fast path, templates, conversion links.
  - Read first: `docs/domain/D05-work-demand.md`
  - Scope (paths): `src/cmms/demand/`
  - Requirements: `REQ-DEM-001..014`
  - Verification: SCN-001 demand portion
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-007** Work orders and field gates
  - Goal: Work order aggregate, types, operations, header and auxiliary state machines, completion record, emergency path, deferrals, templates, assignments, print/QR, costs, return-to-service, e-signature hooks, chat thread; permit gate and safety banner.
  - Read first: `docs/domain/D06-work-orders.md`, `docs/domain/D16-safety-ehs.md`
  - Scope (paths): `src/cmms/orders/`, `src/cmms/safety/`
  - Requirements: `REQ-WOR-001..027`, `REQ-SAF-001`, `REQ-SAF-013`
  - Verification: SCN-001, SCN-007
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-008** Preventive programs basics
  - Goal: Programs, plans, items, triggers (time, meter, combined), next-due logic, tolerances, forecast and call horizon, duplicate prevention, overdue policy, versioning, routes, regulatory PM tracking, generator job.
  - Read first: `docs/domain/D04-preventive-programs.md`
  - Scope (paths): `src/cmms/programs/`
  - Requirements: `REQ-PMP-001..020`
  - Verification: property-based tests for next-due; SCN-002
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-009** Inventory-lite and requisition drafting
  - Goal: Storerooms, items, stock, reservations, issues/returns with idempotency, availability check, substitutes with approved equivalence, serial/lot, policies, counts, kits, alerts, transfers; requisition drafting and approval.
  - Read first: `docs/domain/D09-inventory-procurement.md`
  - Scope (paths): `src/cmms/inventory/`, `src/cmms/procurement/`
  - Requirements: `REQ-INV-001..015`, `REQ-PRC-001..006`
  - Verification: no duplicate movements on retry
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-010** Workforce basics and cost estimates
  - Goal: Worker references, crews, assignments, labor confirmation rules, no rate hard-coding; cost estimates.
  - Read first: `docs/domain/D10-workforce-resources.md`, `docs/domain/D20-cost-budget.md`
  - Scope (paths): `src/cmms/workforce/`, `src/cmms/finance/`
  - Requirements: `REQ-WFR-001..010`, `REQ-FIN-001`
  - Verification: labor confirmation tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-011** Documents
  - Goal: Repository, versions, approvals, links to assets, preview, external DMS link, e-signature and retention.
  - Read first: `docs/domain/D18-documents-knowledge.md`
  - Scope (paths): `src/cmms/knowledge/`
  - Requirements: `REQ-DOC-001..003`, `REQ-DOC-009`, `REQ-DOC-010`
  - Verification: document revision tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-012** Collaboration and notifications basics
  - Goal: Entity threads, notification engine with expected-response rule, channels (in-app, push, email, SMS), acknowledgments, escalations, digests, announcements, logs.
  - Read first: `docs/domain/D17-collaboration-notifications.md`
  - Scope (paths): `src/cmms/collab/`
  - Requirements: `REQ-COL-001..016`
  - Verification: escalation timer tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-013** KPIs basic
  - Goal: KPI catalog with definition versions, core work and reliability KPIs, guardrail pairs, dashboards by role, scheduled reports, data-quality KPIs, reproducible computation.
  - Read first: `docs/domain/D14-kpis-analytics.md`
  - Scope (paths): `src/cmms/analytics/`
  - Requirements: `REQ-KPI-001..016`
  - Verification: golden dataset KPI tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-014** Data governance basics
  - Goal: Quality rules at capture and nightly, dashboards, code sets, duplicates, retention, classification, privacy workflows, free-text normalization suggestions.
  - Read first: `docs/domain/D15-data-governance-migration.md`
  - Scope (paths): `src/cmms/dataquality/`
  - Requirements: `REQ-DGM-001..014`
  - Verification: rule execution tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-015** Web field execution (no native client)
  - Goal: Technician web workspace, assigned-work list, server-validated start/hold/resume/complete actions, permit-state visibility, web time entry, and parts reservation/issue/release. No React Native/Expo application, app-store package, native SQLite, or device sync service.
  - Read first: `docs/domain/D08-web-field-execution.md`, `docs/architecture/19-web-field-execution.md`, and proposed `docs/adr/ADR-0027-browser-only-client-scope.md`
  - Scope (paths): `runtime/maintain_os/`, `runtime/tests/`
  - Requirements: `REQ-FLD-001..020`, `REQ-FLD-101..106`
  - Verification: web API integration, work-log and reservation tests, idempotency replay and optimistic-concurrency conflict tests; offline requirements remain a governance blocker under CON-062.
  - Forbidden: adding a native mobile client or claiming offline behavior without approved ADR/governance resolution.


- **TASK-S1-016** Desktop workspace shell
  - Goal: Top bar, icon rail, workspace tabs, status bar, agent dock placeholder (shared WorkspaceContext), command palette, role workspaces, keyboard parity, design-system components with accessibility and visual regression.
  - Read first: `docs/ux/UX-01-information-architecture.md`, `docs/ux/UX-02-workspace-and-agent-fusion.md`, `docs/ux/UX-05-design-system.md`
  - Scope (paths): `apps/web/`, `packages/ui/`
  - Requirements: `REQ-UXD-001..005`, `REQ-UXD-101..104`, `REQ-UXD-210`, `REQ-UXD-401..404`, `REQ-UXD-502..505`, `REQ-UXD-803..804`
  - Verification: axe and RTL/LTR visual tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-017** Localization: English, Chinese, Arabic
  - Goal: Complete catalogs, logical CSS, bidi isolation, numerals/calendar preferences, language-aware search, glossary assets, safety templates with approval metadata and hash verification, multi-language master data.
  - Read first: `docs/architecture/22-i18n-l10n.md`
  - Scope (paths): `packages/i18n/`, `apps/web/`, `runtime/maintain_os/static/`
  - Requirements: `REQ-I18-001..009`
  - Verification: visual regression in LTR and RTL
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S1-018** Performance, operations, and non-functionals
  - Goal: Load tests for REQ-NFR-001/004; responsive browser performance; SQLite backups and restore drills; migration upgrade tests; air-gapped bundle; SLO dashboards.
  - Read first: `docs/architecture/21-non-functional-requirements.md`, `docs/architecture/20-observability-operations-sre.md`
  - Scope (paths): `tests/load/`, `infra/`
  - Requirements: `REQ-NFR-001..015`, `REQ-NFR-101..106`, `REQ-OPS-001..007`
  - Verification: load and restore drills pass
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
