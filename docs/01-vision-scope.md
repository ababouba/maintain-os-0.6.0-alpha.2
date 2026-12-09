# 01 — Vision, Scope, Personas, Success Metrics

## 1. Vision
A maintenance operating system where **machines, people, and software agents collaborate under explicit human delegation**. The product is a complete CMMS/EAM in its own right (assets, work, planning, inventory, reliability, compliance), extended with an industrial data spine (SCADA, PLC, sensors) and a governed multi-agent layer that analyzes, advises, reminds, drafts, and—within granted autonomy—acts.

## 2. Problem
- Maintenance data is captured late, incompletely, and inconsistently; failure codes are unreliable; free text dominates.
- OT data (alarms, trends, PLC states) is separated from work management, so condition information does not reliably become work.
- Alarm and notification overload destroys trust.
- Planners spend time on clerical tasks (job plan drafting, parts lookup, status chasing) instead of decisions.
- Existing platforms are either heavy (EAM suites) or shallow on OT and reliability engineering; closed platforms limit sovereignty and extension.

## 3. Product principles
1. Deterministic core, probabilistic edge (CON-002, CON-003).
2. Read-only OT (CON-001).
3. Proposals with evidence; autonomy earned by measurement (CON-011, CON-016).
4. Technician-first data capture through the browser: structured forms, photo and scan where supported. The current release is online and browser-based; offline field execution remains unresolved against CON-062 and is not claimed as implemented.
5. ERP is a partner, not a replacement: CMMS owns execution; ERP owns financial truth (CON-005).
6. Chat is the steering wheel; classic modules are the dashboard; both share one context and one action layer (UX-02).
7. Open, extensible, self-hostable (CON-042, REQ-EXT-*).
8. Trilingual and accessible by construction (CON-060, CON-061).

## 4. Personas and roles
Maintenance manager, planner, scheduler/supervisor, technician (mechanical, electrical, instrumentation/automation), machine operator, reliability engineer, storekeeper/material planner, procurement officer, EHS/permit authority, quality/calibration officer, OT/automation engineer, executive, contractor, system administrator, data steward, auditor. Details: `domain/D10-workforce-resources.md`, `ux/UX-04-role-workspaces.md`.

## 5. Scope tiers (from the source reference's capability model)
- **Foundation**: assets, work demand and orders, PM, inventory-lite, browser-based execution, audit, KPIs, 3 languages. No separate native mobile application is in the current product scope (proposed ADR-0027).
- **Professional**: planning and scheduling, reliability engineering (FMEA, RCM, RCA), inspection and calibration, ERP transactional integration, permits, contractors.
- **Advanced**: condition monitoring and OT intelligence, governed agents with autonomy, digital twin, optimization, extensibility marketplace.
Mapping to slices: `architecture/26-roadmap-slices.md`.

## 6. Non-goals
- Not a SCADA, DCS, HMI engineering tool, or safety instrumented system. Advisory only (CON-004).
- No closed-loop control of machines.
- Not a general ERP (finance, HR payroll, sales). Provides adapters.
- Not a general-purpose agent platform or software factory (source document 2's platform is out of scope).
- No claim of regulatory certification. Industry profiles help but do not certify.

## 7. Success metrics (initial, to validate)
| Area | Metric | Initial target |
|---|---|---|
| Adoption | Technician WO closure with complete failure coding | >= 85% within 90 days of pilot |
| Data quality | Work orders with valid failure/cause/remedy codes | >= 90% |
| Agent trust | Proposal acceptance rate (accepted or edited / total) | >= 60% after calibration, tracked by agent and class |
| Alert discipline | Outbound notifications per recipient per 10 min (avg) | <= 1; hard cap 2 (REQ-COL-010) |
| Reliability | Unplanned downtime on pilot asset class | Trend improvement vs baseline; no fixed % promised |
| Safety | OT write attempts reaching the network | 0 (tested continuously) |
| Performance | p95 UI interaction latency on core screens | < 300 ms (REQ-NFR-001) |
| Quality | Eval gate regression | 0 regressions allowed at release |
