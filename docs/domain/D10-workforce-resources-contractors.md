# D10 — Workforce, Resources, Contractors (modules `workforce`, `contractors`)

**Purpose:** people, skills, capacity, labor capture, tools, and contractor management without duplicating HR masters.
**Source lineage:** reference §12 (labor and skills, assignments, authorizations, contractors), rules §22.

## Requirements — workforce
- **REQ-WFR-001** [P1|S1|T] Worker references (from HR/IdP), crews, work centers, shifts, and calendars; no parallel employee master (CON-005).
- **REQ-WFR-002** [P1|S4|T] Skill/competency catalog with levels; worker competencies with evidence and expiry; certifications and authorizations (for example electrical, confined space, working at height, hot work).
- **REQ-WFR-003** [P0|S4|T] Mandatory qualifications are checked against task requirements and effective dates before assignment and at start (rule §22).
- **REQ-WFR-004** [P1|S1|T] Work assignments only to active workforce references (rule §22).
- **REQ-WFR-005** [P1|S1|T] Labor confirmation under approved time rules; actual labor attributable; no hard-coded cost rates (rules §22).
- **REQ-WFR-006** [P1|S4|T] Capacity planning by craft and shift with leave/availability from the authoritative source; overtime and fatigue rules.
- **REQ-WFR-007** [P2|S4|T] Training requirements and expiry alerts; skills-gap view for planners.
- **REQ-WFR-008** [P2|S6|T] Wrench-time and productivity analytics with privacy safeguards (aggregate by default; individual views limited by policy and labor agreements).
- **REQ-WFR-009** [P1|S4|T] Tools and test equipment with reservations, calibration status, and availability; calibration due blocks assignment.
- **REQ-WFR-010** [P2|S4|T] On-call rotations and escalation chains tied to notifications.

## Requirements — contractors
- **REQ-CTR-001** [P1|S4|T] Contractor registry with qualifications, insurance, and validity dates.
- **REQ-CTR-002** [P1|S4|T] External service requirements on work orders, contractor mobilization, induction and site access status.
- **REQ-CTR-003** [P1|S4|T] Contractor execution through a restricted browser portal with permit and isolation visibility; no native mobile role and no access to unrelated data.
- **REQ-CTR-004** [P1|S5|T] Service acceptance and ERP service entry (D12); invoice reconciliation flags.
- **REQ-CTR-005** [P2|S6|T] Contractor performance scoring and incident feedback.
