# S5 — ERP Integration, Finance, Migration

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
Authoritative ERP integration with idempotent messaging, reconciliation, SoD, adapters, migration tooling, plugin SDK foundations, and finance views.

## Entry conditions
S4 exit gate passed; OQ-02 resolved or defaulted by ADR.

## Gating scenarios
SCN-005, SCN-020, SCN-025, SCN-027, SCN-033 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S5-001** Adapter contract and mock ERP
  - Goal: Adapter interface, canonical messages, ledger, retries, dead-letter, reconciliation jobs, mock ERP with fault injection, shared contract test suite.
  - Read first: `docs/architecture/16-erp-integration.md`, `contracts/jsonschema/erp/`
  - Scope (paths): `src/cmms/erp/`, `tests/contract/erp/`
  - Requirements: `REQ-ERP-101..108`, `REQ-ERP-001..003`, `REQ-ERP-011..012`
  - Verification: SCN-020
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S5-002** Reference adapters
  - Goal: Generic REST, CSV/SFTP, OData; open-source ERP reference adapter; sidecar and embedded mode demonstrations.
  - Read first: `docs/domain/D12-erp-integration.md`
  - Scope (paths): `src/cmms/erp/adapters/`
  - Requirements: `REQ-ERP-004..010`, `REQ-ERP-013`, `REQ-ERP-014`
  - Verification: SCN-005
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S5-003** Integration Console and mapping studio
  - Goal: Ledger UI, reconciliation tasks, adapters health, mapping studio with versioning, webhooks.
  - Read first: `docs/ux/UX-06-screen-inventory.md`
  - Scope (paths): `apps/web/src/integrations/`
  - Requirements: `REQ-ERP-003`, `REQ-ERP-012`, `REQ-ERP-013`
  - Verification: UI tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S5-004** Procurement and finance views
  - Goal: Requisition/PO/receipt tracking, vendor catalog, emergency purchase, service entries, consignment; cost actuals, allocations, budget variance, budget checks.
  - Read first: `docs/domain/D09-inventory-procurement.md`, `docs/domain/D20-cost-budget.md`
  - Scope (paths): `src/cmms/procurement/`, `src/cmms/finance/`
  - Requirements: `REQ-PRC-002..006`, `REQ-FIN-002..004`, `REQ-FIN-008`, `REQ-INV-014`, `REQ-CTR-004`, `REQ-KPI-010`
  - Verification: reconciliation drills
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S5-005** Migration studio and agents
  - Goal: Extract templates, mapping, validation, dry runs, reconciliation, cutover and rollback; importers; AGT-10 and AGT-05 integration; data-quality agent extensions.
  - Read first: `docs/domain/D15-data-governance-migration.md`
  - Scope (paths): `src/cmms/dataquality/migration/`
  - Requirements: `REQ-DGM-009..011`
  - Verification: SCN-033, SCN-027, SCN-025
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S5-006** Plugin SDK foundations and exports
  - Goal: Plugin extension points, sandboxing, custom workflows, portable report definitions, bulk export and CDC with classification enforcement, compatibility policy and conformance tests.
  - Read first: `docs/domain/D25-extensibility.md`
  - Scope (paths): `src/cmms/extensions/`
  - Requirements: `REQ-EXT-003`, `REQ-EXT-005`, `REQ-EXT-006`, `REQ-EXT-011`, `REQ-EXT-012`
  - Verification: conformance tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
