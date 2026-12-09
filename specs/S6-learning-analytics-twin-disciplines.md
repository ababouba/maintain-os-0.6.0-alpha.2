# S6 — Learning Loops, Analytics, Twin, Disciplines

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
Governed improvement pipeline, advanced analytics and dashboards, specialist condition-monitoring techniques, twin readiness, and extended disciplines (lubrication, energy, warranty).

## Entry conditions
S5 exit gate passed.

## Gating scenarios
SCN-026, SCN-037 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S6-001** Improvement pipeline
  - Goal: Improvement candidates, offline evaluation, shadow, canary, approval, promotion, rollback, console.
  - Read first: `docs/architecture/15-agent-architecture.md`
  - Scope (paths): `src/cmms/agents/improvement/`
  - Requirements: `REQ-AGT-014`, `REQ-AGT-109`
  - Verification: SCN-037
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S6-002** Reliability analytics and review
  - Goal: Weibull, Crow-AMSAA, MTBF with documented rules, RBD/FTA, data-sufficiency checks, reviews, PM optimization loop and effectiveness; AGT-04 integration.
  - Read first: `docs/domain/D03-reliability-engineering.md`
  - Scope (paths): `src/cmms/reliability/analytics/`
  - Requirements: `REQ-REL-016..018`, `REQ-REL-020`, `REQ-PMP-018`
  - Verification: SCN-026; golden datasets
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S6-003** Analytics and dashboards
  - Goal: OEE components, dashboard builder, analytics views, benchmarking, sustainability indicators.
  - Read first: `docs/domain/D14-kpis-analytics.md`
  - Scope (paths): `src/cmms/analytics/`, `apps/web/src/insights/`
  - Requirements: `REQ-KPI-004`, `REQ-KPI-007`, `REQ-KPI-009`, `REQ-KPI-014`, `REQ-KPI-016`
  - Verification: analytics accuracy tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S6-004** Specialist condition monitoring
  - Goal: Multivariate and comparative detection, drift and retraining proposals, prognostics with validation labels, vibration, thermography, oil, ultrasound/MCSA data handling, CCOM-aligned export hooks.
  - Read first: `docs/domain/D13-condition-monitoring-ot.md`
  - Scope (paths): `src/cmms/conditions/`
  - Requirements: `REQ-CMN-014`, `REQ-CMN-042`, `REQ-CMN-043`, `REQ-CMN-050..054`, `REQ-UXD-307`
  - Verification: model governance audit
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S6-005** Digital twin readiness
  - Goal: Spatial hierarchy, floor plans, process diagrams, twin bindings and APIs.
  - Read first: `docs/domain/D23-digital-twin-spatial.md`
  - Scope (paths): `src/cmms/twin/`
  - Requirements: `REQ-TWN-001`, `REQ-TWN-003`, `REQ-TWN-004`, `REQ-AST-029`, `REQ-FLD-019`
  - Verification: API tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S6-006** Extended disciplines
  - Goal: Lubrication and oil analysis, energy, operator-care effectiveness, warranty and vendor analytics; inventory obsolescence and forecasting; contractor scoring; scheduling risk indicators; shutdown review; quality KPIs; wrench time.
  - Read first: `docs/domain/D21-extended-disciplines.md`
  - Scope (paths): `src/cmms/disciplines/`
  - Requirements: `REQ-LUB-001..003`, `REQ-ENE-001..003`, `REQ-WAR-001..003`, `REQ-TPM-004`, `REQ-INV-013`, `REQ-CTR-005`, `REQ-PLN-028`, `REQ-SHD-005`, `REQ-QAL-012`, `REQ-WFR-008`, `REQ-FIN-005`
  - Verification: domain tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
