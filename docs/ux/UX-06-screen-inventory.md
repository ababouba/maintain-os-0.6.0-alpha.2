# UX-06 — Screen Inventory

Format: `SCR-<area>-nnn` name — route — primary roles — primary requirement. Routes are stable and deep-linkable (REQ-UXD-102). "All" means all permitted roles. The product client is browser-only; operator kiosk screens are marked (K).

## Shell and cross-cutting
- **SCR-SHL-001** Login and tenant selection — /login — all — REQ-SEC-002
- **SCR-SHL-002** Command palette — overlay — all — REQ-UXD-103
- **SCR-SHL-003** Agent dock — overlay/dock — all — REQ-UXD-201
- **SCR-SHL-004** Notification center — /inbox — all — REQ-COL-003
- **SCR-SHL-005** Global search results — /search — all — REQ-PLT-107
- **SCR-SHL-006** Profile and preferences — /me — all — REQ-PLT-122
- **SCR-SHL-007** Delegations — /me/delegations — managers, planners — REQ-COL-011
- **SCR-SHL-008** Help and shortcuts — overlay — all — REQ-UXD-005

## Control Tower and dashboards
- **SCR-TWR-001** Control Tower — /tower — manager — REQ-KPI-006
- **SCR-TWR-002** Decisions queue — /tower/decisions — manager, planner — REQ-AGT-103
- **SCR-TWR-003** Plant health overview — /tower/health — manager, reliability — REQ-CMN-062
- **SCR-TWR-004** Shift view and handover — /tower/shift — supervisor — REQ-FLD-012
- **SCR-TWR-005** Executive dashboard — /insights/executive — executive — REQ-KPI-006
- **SCR-TWR-006** Alert budget monitor — /tower/alerts — manager, OT engineer — REQ-COL-010

## Assets and machines
- **SCR-AST-001** Asset hierarchy tree — /assets/tree — all — REQ-AST-001
- **SCR-AST-002** Equipment list — /assets/equipment — all — REQ-AST-020
- **SCR-AST-003** Asset Command Center — /assets/:id — all — REQ-CMN-060
- **SCR-AST-004** Asset create/edit — /assets/:id/edit — planner, admin — REQ-AST-002
- **SCR-AST-005** Asset classes and attributes — /assets/classes — admin, reliability — REQ-AST-003
- **SCR-AST-006** BOM editor — /assets/:id/bom — planner, reliability — REQ-AST-009
- **SCR-AST-007** Meters and measurement points — /assets/:id/meters — planner, OT engineer — REQ-AST-013
- **SCR-AST-008** Criticality assessments — /assets/criticality — reliability — REQ-AST-011
- **SCR-AST-009** Configuration revisions — /assets/:id/revisions — engineer — REQ-AST-010
- **SCR-AST-010** MOC workflow — /assets/moc — engineer, EHS — REQ-AST-025
- **SCR-AST-011** Duplicates and merge — /assets/duplicates — data steward — REQ-AST-019
- **SCR-AST-012** Label printing — /assets/labels — planner — REQ-AST-017
- **SCR-AST-013** Asset relationships (systems and dependencies) — /assets/systems — engineer — REQ-AST-022
- **SCR-AST-014** Asset code lookup (web) — /assets/lookup — technician — REQ-FLD-009
- **SCR-AST-015** Nameplate details (web) — /assets/nameplate — technician — REQ-AST-021

## Machine Tracking (OT)
- **SCR-OT-001** Plant Health Map — /machines/map — all — REQ-CMN-062
- **SCR-OT-002** Signal Explorer — /machines/signals/explore — OT engineer, reliability — REQ-CMN-061
- **SCR-OT-003** Signal catalog — /machines/signals — OT engineer — REQ-CMN-005
- **SCR-OT-004** Signal onboarding and binding review — /machines/signals/onboard — OT engineer — REQ-CMN-107
- **SCR-OT-005** Tag browser — /machines/tags — OT engineer — REQ-CMN-004
- **SCR-OT-006** Sensor registry — /machines/sensors — OT engineer, instrumentation — REQ-CMN-063
- **SCR-OT-007** Gateway fleet — /machines/gateways — OT engineer — REQ-CMN-002
- **SCR-OT-008** Data sources — /machines/sources — OT engineer — REQ-CMN-001
- **SCR-OT-009** PLC console (per asset) — /assets/:id/plc — OT engineer, operator — REQ-CMN-030
- **SCR-OT-010** Fault-code library — /machines/faultcodes — OT engineer, reliability — REQ-CMN-031
- **SCR-OT-011** Event and incident inbox — /machines/events — reliability, OT engineer — REQ-CMN-064
- **SCR-OT-012** Incident detail — /machines/incidents/:id — reliability — REQ-CMN-022
- **SCR-OT-013** Native alarm mirror — /machines/alarms — operator, OT engineer — REQ-CMN-023
- **SCR-OT-014** Alarm and event analytics — /machines/analytics — OT engineer — REQ-CMN-024
- **SCR-OT-015** Indicators and regimes — /machines/indicators — reliability — REQ-CMN-010
- **SCR-OT-016** Baselines and thresholds — /machines/thresholds — reliability — REQ-CMN-013
- **SCR-OT-017** Model registry — /machines/models — reliability — REQ-CMN-040
- **SCR-OT-018** Shadow comparison — /machines/models/:id/shadow — reliability — REQ-CMN-041
- **SCR-OT-019** OT data quality — /machines/quality — OT engineer — REQ-CMN-065
- **SCR-OT-020** Waveform and spectrum viewer — /machines/waveforms — reliability — REQ-CMN-050
- **SCR-OT-021** Thermography viewer — /machines/thermal — reliability — REQ-CMN-051
- **SCR-OT-022** Floor plan editor — /machines/plans — admin, planner — REQ-TWN-001
- **SCR-OT-023** Process system diagram — /machines/diagrams/:id — engineer — REQ-TWN-003
- **SCR-OT-024** Operator machine panel (K) — /operator/:assetId — operator — REQ-UXD-403

## Work management
- **SCR-WRK-001** Request inbox and screening — /work/requests — planner, supervisor — REQ-DEM-004
- **SCR-WRK-002** New request form — /work/requests/new — all — REQ-DEM-002
- **SCR-WRK-003** Work order list — /work/orders — all — REQ-WOR-001
- **SCR-WRK-004** Work order detail — /work/orders/:id — all — REQ-WOR-001
- **SCR-WRK-005** Work order board — /work/board — supervisor — REQ-WOR-003
- **SCR-WRK-006** Emergency work entry — /work/emergency — supervisor, operator — REQ-WOR-014
- **SCR-WRK-007** Work templates — /work/templates — planner — REQ-WOR-019
- **SCR-WRK-008** My work (web) — /work/my — technician — REQ-FLD-001
- **SCR-WRK-009** Work execution (web) — /work/orders/:id/execute — technician — REQ-FLD-003
- **SCR-WRK-010** Completion and failure coding (web) — /work/orders/:id/complete — technician — REQ-WOR-012
- **SCR-WRK-011** Supervisor review queue — /work/review — supervisor — REQ-FLD-011
- **SCR-WRK-012** Return-to-service approvals — /work/rts — operations lead — REQ-WOR-022
- **SCR-WRK-013** Deferrals — /work/deferrals — supervisor, manager — REQ-WOR-018
- **SCR-WRK-014** Priority matrix tester — /work/priority — planner — REQ-DEM-006
- **SCR-WRK-015** Requester portal — /portal — requesters — REQ-DEM-002

## Planning and scheduling
- **SCR-PLN-001** Backlog manager — /plan/backlog — planner — REQ-PLN-006
- **SCR-PLN-002** Readiness dashboard — /plan/readiness — planner — REQ-PLN-005
- **SCR-PLN-003** Job plan library — /plan/jobplans — planner — REQ-PLN-002
- **SCR-PLN-004** Job plan editor with AI draft — /plan/jobplans/:id — planner — REQ-PLN-007
- **SCR-PLN-005** Work package builder — /plan/packages/:id — planner — REQ-PLN-003
- **SCR-PLN-006** Schedule board — /plan/schedule — scheduler — REQ-PLN-022
- **SCR-PLN-007** Solver proposal and what-if — /plan/schedule/proposal — scheduler — REQ-PLN-023
- **SCR-PLN-008** Capacity view — /plan/capacity — scheduler — REQ-WFR-006
- **SCR-PLN-009** Outage window coordination — /plan/windows — scheduler, operations — REQ-PLN-025
- **SCR-PLN-010** Shutdown overview — /plan/shutdowns/:id — shutdown lead — REQ-SHD-001
- **SCR-PLN-011** Shutdown critical path — /plan/shutdowns/:id/path — shutdown lead — REQ-SHD-002
- **SCR-PLN-012** Shutdown readiness gates — /plan/shutdowns/:id/ready — shutdown lead — REQ-SHD-003
- **SCR-PLN-013** Emergent work intake — /plan/shutdowns/:id/emergent — shutdown lead — REQ-SHD-004

## Preventive programs
- **SCR-PMP-001** PM plans — /pm/plans — planner, reliability — REQ-PMP-001
- **SCR-PMP-002** PM plan item editor — /pm/plans/:id — reliability — REQ-PMP-002
- **SCR-PMP-003** PM forecast — /pm/forecast — planner — REQ-PMP-007
- **SCR-PMP-004** PM generator run history and preview — /pm/generator — planner — REQ-PMP-020
- **SCR-PMP-005** Routes and rounds — /pm/routes — planner, supervisor — REQ-PMP-013
- **SCR-PMP-006** Triggers and meters — /pm/meters — planner, OT engineer — REQ-PMP-005
- **SCR-PMP-007** PM compliance — /pm/compliance — manager — REQ-KPI-002
- **SCR-PMP-008** PM effectiveness — /pm/effectiveness — reliability — REQ-PMP-018

## Reliability engineering
- **SCR-REL-001** Failure taxonomy — /reliability/taxonomy — reliability, admin — REQ-REL-001
- **SCR-REL-002** FMEA/FMECA editor — /reliability/fmea/:id — reliability — REQ-REL-004
- **SCR-REL-003** RCM analysis workbench — /reliability/rcm/:id — reliability — REQ-REL-005
- **SCR-REL-004** Strategy register and governance — /reliability/strategies — reliability — REQ-REL-024
- **SCR-REL-005** RCA workspace — /reliability/rca/:id — reliability — REQ-REL-012
- **SCR-REL-006** Corrective actions — /reliability/actions — reliability, manager — REQ-REL-013
- **SCR-REL-007** Bad actors — /reliability/bad-actors — reliability, manager — REQ-REL-014
- **SCR-REL-008** Repeat failures — /reliability/repeats — reliability — REQ-REL-015
- **SCR-REL-009** Reliability analytics — /reliability/analytics — reliability — REQ-REL-016
- **SCR-REL-010** Reliability review — /reliability/reviews — reliability — REQ-REL-018
- **SCR-REL-011** Failure-finding tasks — /reliability/failure-finding — reliability — REQ-REL-019

## Inventory and procurement
- **SCR-INV-001** Item catalog — /stores/items — storekeeper — REQ-INV-001
- **SCR-INV-002** Stock and bins — /stores/stock — storekeeper — REQ-INV-001
- **SCR-INV-003** Reservations — /stores/reservations — storekeeper, planner — REQ-INV-002
- **SCR-INV-004** Issue and return (web) — /stores/issue — storekeeper, technician — REQ-INV-002
- **SCR-INV-005** Cycle counts — /stores/counts — storekeeper — REQ-INV-010
- **SCR-INV-006** Reorder policies and recommendations — /stores/policies — material planner — REQ-INV-006
- **SCR-INV-007** Criticality classification (ABC/XYZ/VED) — /stores/classify — material planner — REQ-INV-007
- **SCR-INV-008** Kits — /stores/kits — storekeeper, planner — REQ-PLN-009
- **SCR-INV-009** Rotables and repair loops — /stores/rotables — storekeeper — REQ-INV-008
- **SCR-INV-010** Tool crib — /stores/tools — storekeeper — REQ-INV-012
- **SCR-INV-011** Requisitions — /stores/requisitions — procurement, planner — REQ-PRC-001
- **SCR-INV-012** Vendors — /stores/vendors — procurement — REQ-PRC-003
- **SCR-INV-013** Stock-out risk — /stores/risk — planner, storekeeper — REQ-INV-011

## Workforce and contractors
- **SCR-WFR-001** Crews and work centers — /people/crews — supervisor — REQ-WFR-001
- **SCR-WFR-002** Skills and certifications — /people/skills — supervisor, HR liaison — REQ-WFR-002
- **SCR-WFR-003** Competency gaps — /people/gaps — supervisor — REQ-WFR-007
- **SCR-WFR-004** On-call rotations — /people/oncall — supervisor — REQ-WFR-010
- **SCR-WFR-005** Timesheets — /people/time — technician, supervisor — REQ-WFR-005
- **SCR-WFR-006** Contractor registry — /people/contractors — procurement, EHS — REQ-CTR-001
- **SCR-WFR-007** Contractor portal — /portal/contractor — contractor — REQ-CTR-003
- **SCR-WFR-008** Productivity analytics — /people/productivity — manager — REQ-WFR-008

## Inspection, calibration, quality
- **SCR-QAL-001** Inspection plans and forms — /quality/inspections — quality, reliability — REQ-QAL-001
- **SCR-QAL-002** Inspection execution — /quality/inspections/:id — technician — REQ-QAL-001
- **SCR-QAL-003** Instrument register — /quality/instruments — calibration officer — REQ-QAL-004
- **SCR-QAL-004** Calibration events — /quality/calibrations — calibration officer — REQ-QAL-005
- **SCR-QAL-005** Out-of-tolerance impact — /quality/oot — calibration officer — REQ-QAL-005
- **SCR-QAL-006** NCR and CAPA — /quality/capa — quality — REQ-QAL-007
- **SCR-QAL-007** Hold points — /quality/holds — quality — REQ-QAL-008
- **SCR-QAL-008** Test records — /quality/tests — technician, quality — REQ-QAL-009

## Safety and permits
- **SCR-SAF-001** Permit board — /safety/permits — EHS, supervisor — REQ-SAF-002
- **SCR-SAF-002** Permit editor and conflicts — /safety/permits/:id — EHS — REQ-SAF-002
- **SCR-SAF-003** Isolation certificates and lock registry — /safety/isolations — EHS, technician — REQ-SAF-003
- **SCR-SAF-004** Hazard and isolation library — /safety/library — EHS — REQ-SAF-004
- **SCR-SAF-005** Stop-work flags — /safety/stopwork — all — REQ-SAF-006
- **SCR-SAF-006** Incidents and near misses — /safety/incidents — EHS, all — REQ-SAF-007
- **SCR-SAF-007** Safety-critical equipment impairments — /safety/impairments — EHS, reliability — REQ-SAF-009
- **SCR-SAF-008** Permit and isolation view — /safety/work-orders/:woId — technician — REQ-FLD-004
- **SCR-SAF-009** Permit completeness check (agent card) — card — EHS — REQ-SAF-010

## Disciplines, integrity, finance, knowledge
- **SCR-DSC-001** Lubrication routes and points — /disciplines/lube — technician, reliability — REQ-LUB-001
- **SCR-DSC-002** Oil analysis — /disciplines/oil — reliability — REQ-LUB-002
- **SCR-DSC-003** Energy monitoring — /disciplines/energy — energy manager — REQ-ENE-001
- **SCR-DSC-004** Operator care checklists (K/M) — /operator/care — operator — REQ-TPM-001
- **SCR-DSC-005** Abnormality tags — /operator/tags — operator, supervisor — REQ-TPM-002
- **SCR-DSC-006** Warranty and claims — /disciplines/warranty — manager, procurement — REQ-WAR-002
- **SCR-INT-001** Integrity registry — /integrity/equipment — integrity engineer — REQ-RBI-001
- **SCR-INT-002** TML and corrosion trends — /integrity/tml — integrity engineer — REQ-RBI-002
- **SCR-INT-003** RBI plans — /integrity/rbi — integrity engineer — REQ-RBI-003
- **SCR-INT-004** Statutory calendar — /integrity/statutory — integrity engineer, EHS — REQ-RBI-004
- **SCR-FIN-001** Cost estimates and actuals — /finance/costs — manager, planner — REQ-FIN-002
- **SCR-FIN-002** Budget variance — /finance/budget — manager — REQ-FIN-004
- **SCR-FIN-003** Lifecycle cost — /finance/lcc — reliability, manager — REQ-FIN-005
- **SCR-KNW-001** Document library — /knowledge/docs — all — REQ-DOC-001
- **SCR-KNW-002** Procedure authoring — /knowledge/procedures — planner, EHS — REQ-DOC-007
- **SCR-KNW-003** Lessons learned — /knowledge/lessons — all — REQ-DOC-008
- **SCR-KNW-004** Knowledge ingestion monitor — /knowledge/ingest — admin, data steward — REQ-DOC-004
- **SCR-KNW-005** Outdated documents — /knowledge/outdated — document owner — REQ-DOC-006

## Analytics and reports
- **SCR-ANL-001** KPI catalog and definitions — /insights/kpis — manager, reliability — REQ-KPI-001
- **SCR-ANL-002** Dashboard builder — /insights/dashboards — manager — REQ-KPI-007
- **SCR-ANL-003** Reports and schedules — /insights/reports — all — REQ-KPI-008
- **SCR-ANL-004** Benchmarks — /insights/benchmarks — executive — REQ-KPI-014
- **SCR-ANL-005** Data-quality scorecards — /insights/dq — data steward — REQ-KPI-013
- **SCR-ANL-006** Agent performance — /insights/agents — manager, AI steward — REQ-KPI-012

## Agent Hub
- **SCR-AGH-001** Proposals inbox — /agents/proposals — manager, planner — REQ-AGT-103
- **SCR-AGH-002** Agent registry — /agents — admin, AI steward — REQ-AGT-101
- **SCR-AGH-003** Autonomy matrix — /agents/autonomy — AI steward — REQ-AGT-102
- **SCR-AGH-004** Delegations admin — /agents/delegations — admin — REQ-COL-011
- **SCR-AGH-005** Run console and replay — /agents/runs — AI steward, auditor — REQ-AGT-104
- **SCR-AGH-006** Policy simulator — /agents/simulator — AI steward — REQ-AGT-105
- **SCR-AGH-007** Eval dashboards — /agents/evals — AI steward — REQ-AGT-108
- **SCR-AGH-008** Improvement candidates — /agents/improvements — AI steward — REQ-AGT-109
- **SCR-AGH-009** Memory browser — /agents/memory — AI steward — REQ-AGT-110
- **SCR-AGH-010** Model registry — /agents/models — AI steward — REQ-AGT-114
- **SCR-AGH-011** Prompt and playbook library — /agents/prompts — AI steward — REQ-AGT-115
- **SCR-AGH-012** Budgets and kill switch — /agents/controls — admin — REQ-AGT-106
- **SCR-AGH-013** Shadow comparisons — /agents/shadow — AI steward — REQ-AGT-116
- **SCR-AGH-014** Agent transparency page — /agents/:id/about — all — REQ-AGT-112

## Integration, data, administration
- **SCR-INT-101** ERP ledger and reconciliation — /integrations/erp — admin, finance liaison — REQ-ERP-003
- **SCR-INT-102** Adapters and health — /integrations/adapters — admin — REQ-ERP-012
- **SCR-INT-103** Mapping studio — /integrations/mapping — admin, data steward — REQ-ERP-013
- **SCR-INT-104** Webhooks — /integrations/webhooks — admin — REQ-PLT-116
- **SCR-INT-105** Plugins — /integrations/plugins — admin — REQ-EXT-003
- **SCR-DAT-001** Data quality issues — /data/issues — data steward — REQ-DGM-002
- **SCR-DAT-002** Code sets and taxonomy — /data/codes — data steward — REQ-DGM-004
- **SCR-DAT-003** Duplicates and golden records — /data/duplicates — data steward — REQ-DGM-005
- **SCR-DAT-004** Migration studio — /data/migration — admin — REQ-DGM-009
- **SCR-DAT-005** Retention and legal hold — /data/retention — admin — REQ-DGM-007
- **SCR-ADM-001** Settings catalog — /admin/settings — admin — REQ-ADM-001
- **SCR-ADM-002** Industry profiles — /admin/profiles — admin — REQ-ADM-003
- **SCR-ADM-003** Users, roles, permissions — /admin/users — admin — REQ-PLT-101
- **SCR-ADM-004** Audit explorer — /admin/audit — auditor, admin — REQ-SEC-009
- **SCR-ADM-005** Jobs and scheduler — /admin/jobs — admin — REQ-PLT-108
- **SCR-ADM-006** Health and SLOs — /admin/health — admin — REQ-OPS-002
- **SCR-ADM-007** Localization and glossary — /admin/i18n — admin — REQ-I18-006
- **SCR-ADM-008** Notification rules and templates — /admin/notifications — admin — REQ-COL-009
