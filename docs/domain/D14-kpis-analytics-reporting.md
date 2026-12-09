# D14 — KPIs, Analytics, Reporting (module `analytics`)

**Purpose:** consistent, defensible metrics and reports with documented definitions and guardrails against gaming.
**Source lineage:** reference §18 (KPIs, definitions, anti-gaming, dashboards). [PRAC] EN 15341, SMRP metrics.

## Requirements
- **REQ-KPI-001** [P0|S1|T] KPI catalog with definition, formula, inclusion/exclusion rules, data sources, owner, version, and effective dates; KPI results record the definition version.
- **REQ-KPI-002** [P1|S1|T] Core work-management KPIs: PM compliance, schedule compliance, backlog weeks, planned work ratio, reactive work ratio, work-order aging, first-time fix, emergency share.
- **REQ-KPI-003** [P1|S1|T] Reliability KPIs: MTBF, MTTF, MTTR (with explicit variants: with/without logistics delay), availability variants, failure frequency, repeat failures.
- **REQ-KPI-004** [P1|S6|T] OEE components where production data exists, with source labeling.
- **REQ-KPI-005** [P1|S1|T] Guardrail metrics paired with primary metrics (for example PM compliance with PM findings rate and deferrals) to deter gaming; dashboards show pairs.
- **REQ-KPI-006** [P1|S1|T] Dashboards by role (manager, planner, supervisor, reliability, storekeeper, executive) with drill-through to records.
- **REQ-KPI-007** [P1|S6|T] Dashboard builder with permission-aware widgets, saved layouts, sharing, and export.
- **REQ-KPI-008** [P1|S1|T] Scheduled reports (PDF/XLSX/CSV), localized, with recipient lists and delivery logs.
- **REQ-KPI-009** [P1|S6|T] Reliability analytics views with data-sufficiency warnings (REQ-REL-016).
- **REQ-KPI-010** [P1|S5|T] Cost KPIs: maintenance cost per asset/class/unit, cost of downtime estimates, budget variance (D20).
- **REQ-KPI-011** [P1|S2|T] OT and condition KPIs: signal coverage on critical assets, data quality score, event precision from outcomes, lead time to failure, notification budget use.
- **REQ-KPI-012** [P1|S3|T] Agent KPIs: proposal acceptance, edit rate, time-to-decision, false-alarm rate, cost per resolved event, policy denials, injection detections.
- **REQ-KPI-013** [P1|S1|T] Data-quality KPIs: completeness of failure coding, orphan work orders, stale assets, duplicate rate.
- **REQ-KPI-014** [P2|S6|T] Benchmarking across sites and asset classes with normalization.
- **REQ-KPI-015** [P1|S1|T] KPI computations are reproducible, tested against golden datasets, and not computed in the UI.
- **REQ-KPI-016** [P2|S6|T] Sustainability and energy indicators linked to D21 (energy per unit, emissions factors configurable).
