# S4 — Professional Work Management and Governed Communications

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
Planning and scheduling with a solver, reliability engineering (FMEA/RCM/RCA), inspection and calibration, full permits and isolation, contractors, skills and capacity, and alert-disciplined communications with delegations and the corresponding agents.

## Entry conditions
S3 exit gate passed for governance parts; S1 for professional work parts (two parallel tracks).

## Gating scenarios
SCN-004, SCN-006, SCN-015, SCN-018, SCN-023, SCN-024, SCN-029, SCN-034, SCN-039 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S4-001** Planning and readiness
  - Goal: Job plans library and versions, work packages, planning workflow, readiness gates, backlog, kitting, planning KPIs; AI drafting integration (AGT-03).
  - Read first: `docs/domain/D07-planning-scheduling.md`
  - Scope (paths): `src/cmms/planning/`
  - Requirements: `REQ-PLN-001..009`, `REQ-WOR-006`, `REQ-WOR-007`
  - Verification: SCN-023
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-002** Scheduling and solver
  - Goal: Schedule board, frozen windows, capacity, constraint-programming solver, what-if, outage coordination, compliance, assignments; AGT-09.
  - Read first: `docs/domain/D07-planning-scheduling.md`
  - Scope (paths): `src/cmms/planning/scheduling/`
  - Requirements: `REQ-PLN-020..027`, `REQ-PMP-013`, `REQ-PMP-015`
  - Verification: SCN-024
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-003** Shutdowns
  - Goal: Scope capture, WBS, critical path, readiness gates, emergent work.
  - Read first: `docs/domain/D07-planning-scheduling.md`
  - Scope (paths): `src/cmms/planning/shutdowns/`
  - Requirements: `REQ-SHD-001..005`
  - Verification: critical path unit tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-004** Reliability engineering
  - Goal: Functions, FMEA/FMECA, RCM workflow, strategies with sources and governance, RCA, corrective actions, bad actors, repeat failures, failure-finding, vendor feedback, FMEA library; strategy-to-plan generation.
  - Read first: `docs/domain/D03-reliability-engineering.md`
  - Scope (paths): `src/cmms/reliability/`
  - Requirements: `REQ-REL-003..024`
  - Verification: SCN-006
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-005** Inspection, calibration, quality
  - Goal: Inspection plans and execution, dispositions, instrument register, calibration with as-found/as-left and impact assessment, NCR/CAPA, hold points, test records, return-to-service, regulated records.
  - Read first: `docs/domain/D11-inspection-calibration-quality.md`
  - Scope (paths): `src/cmms/quality/`
  - Requirements: `REQ-QAL-001..013`, `REQ-WOR-026`
  - Verification: SCN-004, SCN-039
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-006** Safety: permits, isolation, hazards
  - Goal: Native PTW, LOTO certificates, hazard library with approved templates, JSA references, stop-work, incidents, MOC linkage, safety-critical impairments, AGT-12, contractor safety, statutory tracking.
  - Read first: `docs/domain/D16-safety-ehs.md`
  - Scope (paths): `src/cmms/safety/`
  - Requirements: `REQ-SAF-001..014`
  - Verification: SCN-034
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-007** Workforce, skills, contractors
  - Goal: Competencies and certifications with gates, capacity, training, tools/test equipment, on-call; contractor registry, mobilization, browser portal, restricted contractor web role.
  - Read first: `docs/domain/D10-workforce-resources.md`
  - Scope (paths): `src/cmms/workforce/`, `src/cmms/contractors/`
  - Requirements: `REQ-WFR-001..010`, `REQ-CTR-001..005`, `REQ-FLD-015..017`
  - Verification: qualification gate tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-008** Governed communications and delegations
  - Goal: Notification budgets and flood control, quiet hours, templates with approvals, message cards, delegation UI with instant revoke, reminders as jobs; AGT-06.
  - Read first: `docs/domain/D17-collaboration-notifications.md`
  - Scope (paths): `src/cmms/collab/`
  - Requirements: `REQ-COL-007`, `REQ-COL-009..011`, `REQ-COL-014`, `REQ-COL-015`, `REQ-AGT-009`, `REQ-AGT-116`, `REQ-AGT-017`, `REQ-UXD-206`
  - Verification: SCN-015, SCN-018, SCN-029
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-009** Assets, inventory, finance, documents extensions
  - Goal: Dependency relationships, linear and fleet assets, MOC workflow; criticality-based stocking, rotables, tool crib; downtime and cost-benefit estimates; procedure authoring and lessons learned.
  - Read first: `docs/domain/D02-assets.md`, `docs/domain/D09-inventory-procurement.md`, `docs/domain/D18-documents-knowledge.md`
  - Scope (paths): `src/cmms/`
  - Requirements: `REQ-AST-022..025`, `REQ-INV-007`, `REQ-INV-008`, `REQ-INV-012`, `REQ-FIN-006`, `REQ-FIN-007`, `REQ-DOC-007`, `REQ-DOC-008`, `REQ-DGM-006`, `REQ-PLT-123`
  - Verification: domain tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-010** OT analytics extensions and operator care
  - Goal: Alarm/event analytics, production context joins, sensor-versus-machine disambiguation; operator care checklists, abnormality tags, kiosk quick requests; operator panel and role workspaces.
  - Read first: `docs/domain/D13-condition-monitoring-ot.md`, `docs/domain/D21-extended-disciplines.md`
  - Scope (paths): `src/cmms/conditions/`, `apps/web/`
  - Requirements: `REQ-CMN-024`, `REQ-CMN-033`, `REQ-CMN-113`, `REQ-TPM-001..004`, `REQ-UXD-403`
  - Verification: SCN-009 extended
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S4-011** Security review
  - Goal: Threat model review and update for new capabilities.
  - Read first: `docs/architecture/17-security-architecture.md`
  - Scope (paths): `docs/`
  - Requirements: `REQ-SEC-010`
  - Verification: review record
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
