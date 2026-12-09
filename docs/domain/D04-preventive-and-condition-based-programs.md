# D04 — Preventive and Condition-Based Programs (module `programs`)

**Purpose:** schedule and generate recurring maintenance from strategy: programs, plans, triggers, meters, forecasts, work-order generation, routes.
**Source lineage:** reference §7 (PM engine requirements list, plan hierarchy, triggers, meters, call horizon, duplicates, rescheduling, versioning, routes).

## Requirements
- **REQ-PMP-001** [P0|S1|T] Hierarchy: MaintenanceProgram, MaintenancePlan, MaintenancePlanItem, StrategyPackage, with job plan references and asset/class applicability.
- **REQ-PMP-002** [P0|S1|T] Triggers: fixed calendar, floating (from last completion), meter-based, condition-based (from D13 events/thresholds), event-based, and combinations (first-of, all-of).
- **REQ-PMP-003** [P0|S1|T] Cycle and package definitions (for example monthly, quarterly, annual and nested packages).
- **REQ-PMP-004** [P0|S1|T] Last completion and next-due logic computed deterministically (CON-002) with documented rules and property-based tests.
- **REQ-PMP-005** [P1|S1|T] Counter values and projected usage for meter-based plans; validated meters only; rollover handling.
- **REQ-PMP-006** [P1|S1|T] Calendar exceptions and shutdown windows; early/late tolerance; configurable by plan.
- **REQ-PMP-007** [P1|S1|T] Forecast horizon visualization and call horizon with WO conversion rules.
- **REQ-PMP-008** [P0|S1|T] Duplicate prevention: no two open WOs for the same plan item and occurrence; idempotent generation.
- **REQ-PMP-009** [P1|S1|T] Missed/overdue handling with configurable policy (skip, catch-up, cumulative) and reason capture.
- **REQ-PMP-010** [P1|S1|T] Plan suspension and reactivation with audit; location- and asset-movement applicability.
- **REQ-PMP-011** [P1|S1|T] Plan versioning and task-list revision control; interval changes require approval (rule §22).
- **REQ-PMP-012** [P1|S1|T] Every maintenance task has a defined source/rationale (rule §22, REQ-REL-006).
- **REQ-PMP-013** [P1|S4|T] Bundling and maintenance rounds/routes (grouping by location, craft, outage window) with ordered stops and data capture.
- **REQ-PMP-014** [P1|S1|T] Rescheduling rules and reasons; audit of schedule changes.
- **REQ-PMP-015** [P2|S4|T] Load leveling and PM smoothing across weeks and crafts with explainable proposals (solver, AGT-09).
- **REQ-PMP-016** [P2|S1|T] Regulatory and statutory PM tracking with due-date compliance and evidence.
- **REQ-PMP-017** [P1|S2|T] Condition-based triggers consume `ConditionEvent`/thresholds from D13 and create work demand per approved rules, not directly work orders unless mandated (REQ-CMN-110).
- **REQ-PMP-018** [P2|S6|T] PM effectiveness metrics per plan item (findings rate, post-PM failures, labor variance) feeding D03 optimization.
- **REQ-PMP-019** [P2|S1|T] Seasonal and conditional plans (operating mode, product, season) with effective periods.
- **REQ-PMP-020** [P1|S1|T] PM generator is a job with run history, dry-run preview, and reproducible results given the same inputs.
