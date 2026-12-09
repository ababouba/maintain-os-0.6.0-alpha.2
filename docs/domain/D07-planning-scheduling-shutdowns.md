# D07 — Planning, Scheduling, Shutdowns (modules `planning`)

**Purpose:** convert approved demand into ready, schedulable work and balance it against capacity, windows, and constraints; manage large outages.
**Source lineage:** reference §9 (job plans, work packages, planning workflow, readiness, backlog, frozen windows, turnaround).

## Requirements — planning
- **REQ-PLN-001** [P0|S4|T] Job plans: versioned, reusable, with ordered steps, labor by craft and hours, tools, parts, permits, safety steps, estimated duration, skills, acceptance criteria, and attachments.
- **REQ-PLN-002** [P1|S4|T] Job plan library by asset class with revision control, approval, and effectivity; usage and variance statistics feed improvement.
- **REQ-PLN-003** [P1|S4|T] Work package: job plan instance bundled with permits, parts reservations, access, drawings, tools, contractors, and scheduling constraints.
- **REQ-PLN-004** [P1|S4|T] Planning workflow: scope review, method selection, resource and material planning, risk review, estimate, approval to schedule.
- **REQ-PLN-005** [P0|S4|T] Readiness checks (parts available/reserved, permits prepared, access/equipment outage window, skills available, tools, drawings, contractor mobilized) as deterministic gates with explainable status; a work order is "ready for scheduling" only when required checks pass or are waived with approval.
- **REQ-PLN-006** [P1|S4|T] Backlog management measured in weeks of labor by craft, aging by priority, and readiness; saved views and alerts.
- **REQ-PLN-007** [P1|S4|T] AI-assisted drafting of job plans and packages from history, manuals, FMEA, and similar work (AGT-03 at L2) with citations and diff against the approved baseline.
- **REQ-PLN-008** [P1|S4|T] Planning KPIs: planned vs unplanned ratio, estimate accuracy, readiness rate, planner workload.
- **REQ-PLN-009** [P2|S4|T] Kitting: parts kit definition per job plan, staging locations, kit status.

## Requirements — scheduling
- **REQ-PLN-020** [P0|S4|T] Weekly and daily schedule with crew/craft capacity, shifts, calendars, availability, and travel/access constraints.
- **REQ-PLN-021** [P1|S4|T] Frozen windows and change rules with exception workflow and audit.
- **REQ-PLN-022** [P1|S4|T] Interactive schedule board and Gantt with drag-and-drop respecting constraints; conflict explanations.
- **REQ-PLN-023** [P1|S4|T] Optimization solver (constraint programming) that proposes schedules honoring priority, windows, skills, dependencies, permits, parts, and production outage windows; deterministic given inputs and seed; results explainable; human accepts, edits, or rejects (AGT-09 explains).
- **REQ-PLN-024** [P1|S4|T] What-if scenarios (add emergency work, lose a crew, shift an outage) with schedule diffs and KPI impact.
- **REQ-PLN-025** [P1|S4|T] Production coordination: equipment outage windows requested/approved with operations; shared calendar view.
- **REQ-PLN-026** [P1|S4|T] Schedule compliance tracking and reasons for break-in work.
- **REQ-PLN-027** [P2|S4|T] Crew and individual assignment with skills, certifications, and load balancing; fatigue/overtime rules.
- **REQ-PLN-028** [P2|S6|T] Schedule-risk indicators combining criticality, deferral history, and condition events.

## Requirements — shutdowns and turnarounds
- **REQ-SHD-001** [P1|S4|T] Shutdown event with scope capture, work-list freeze dates, WBS, resources, contractors, permits, and logistics.
- **REQ-SHD-002** [P1|S4|T] Critical path and float computation for shutdown scope with dependencies; daily progress and earned-value-style tracking.
- **REQ-SHD-003** [P1|S4|T] Readiness gates (materials, permits, resources, procedures) per scope item with go/no-go dashboard.
- **REQ-SHD-004** [P1|S4|T] Emergent work intake with approval and impact analysis on critical path and cost.
- **REQ-SHD-005** [P2|S6|T] Post-shutdown review with variance analysis, lessons learned, and feedback to job plans.
