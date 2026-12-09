# D24 — Settings Catalog and Administration (module `admin`)

**Purpose:** a large, structured set of configurable options that make the product specialized without code changes. Each setting has an id, scope (P platform, T tenant, S site, C asset class, R role, U user), default, valid values, approval requirement, and audit (REQ-PLT-113).

## Requirements
- **REQ-ADM-001** [P0|S1|T] Settings are declared in a registry (id, type, scope, default, validation, sensitivity, localization of labels); the admin UI is generated from the registry.
- **REQ-ADM-002** [P1|S1|T] Sensitive settings (autonomy, notification budgets, safety templates, retention, integration endpoints) require approval and are audited with diffs.
- **REQ-ADM-003** [P1|S1|T] Industry and site profiles (generic, oil and gas, utilities, discrete manufacturing, process, food and beverage, facilities) apply bundles of settings, code sets, templates, and KPIs.
- **REQ-ADM-004** [P1|S1|T] Settings export/import for environment promotion with diff and dry run.
- **REQ-ADM-005** [P2|S1|T] Branding (logo, colors within accessibility constraints, names) per tenant.
- **REQ-ADM-006** [P1|S1|T] Search within settings; deep links; recently changed view.

## Settings catalog (initial)

### Work demand and orders
- **SET-DEM-001** Priority matrix dimensions and weights (S,C) — default: safety, environment, production, cost, time.
- **SET-DEM-002** Response and resolution SLA by priority and criticality (S,C).
- **SET-DEM-003** Request intake channels enabled (S).
- **SET-DEM-004** Duplicate-detection sensitivity (S) — default medium.
- **SET-WOR-001** Work order types and default workflows (T,S).
- **SET-WOR-002** Header state set and transition rules (T,S) — constrained by invariants.
- **SET-WOR-003** Required fields by work type (T,S).
- **SET-WOR-004** Approval thresholds by cost, risk, criticality (T,S).
- **SET-WOR-005** Emergency path policy and monitoring threshold (S).
- **SET-WOR-006** Deferral limits by priority and safety flag (S).
- **SET-WOR-007** Number sequence patterns and gap policy (S).
- **SET-WOR-008** Close-out validations (failure coding mandatory, labor mandatory, parts reconciliation) (S,C).
- **SET-WOR-009** Return-to-service roles by asset class (S,C).
- **SET-WOR-010** E-signature requirements by work type (T,S).

### Preventive programs and planning
- **SET-PMP-001** PM generation call horizon and forecast horizon (S).
- **SET-PMP-002** Overdue policy: skip, catch-up, cumulative (C).
- **SET-PMP-003** Early/late tolerance defaults (C).
- **SET-PMP-004** Seasonal profile calendars (S).
- **SET-PLN-001** Frozen window length and exception roles (S).
- **SET-PLN-002** Readiness checks required by work type and criticality (S,C).
- **SET-PLN-003** Scheduler objective weights (priority, risk, window use, overtime) (S).
- **SET-PLN-004** Working calendars, shifts, holidays (S).
- **SET-PLN-005** Backlog target range in weeks by craft (S).

### Assets and reliability
- **SET-AST-001** Asset tag patterns and validation (S).
- **SET-AST-002** Criticality method, scales, and review cadence (T,S).
- **SET-AST-003** Class attribute sets and required attributes (C).
- **SET-AST-004** Label formats and printers (S).
- **SET-REL-001** Failure taxonomy version and local extensions (T,C).
- **SET-REL-002** RCA triggers (downtime, cost, repeats, safety) (S).
- **SET-REL-003** Strategy review cadence by criticality (S,C).
- **SET-REL-004** Analytics inclusion/exclusion rules (T,S).

### Inventory and procurement
- **SET-INV-001** Reorder policies by item class (S,C).
- **SET-INV-002** ABC/XYZ/VED thresholds (T).
- **SET-INV-003** Count cycles and tolerance (S).
- **SET-INV-004** Substitution approval rules (C).
- **SET-PRC-001** Requisition approval thresholds and delegation (S).
- **SET-PRC-002** Emergency purchase policy (S).

### Field, safety, quality
- **SET-FLD-001** Browser draft expiration and transient-cache policy (S,U); this does not enable offline work execution.
- **SET-FLD-002** Required evidence by step type (S,C).
- **SET-FLD-003** Lone-worker check-in intervals (S).
- **SET-FLD-004** Browser session policy and shared-workstation timeout (T); native device management and remote wipe are out of scope.
- **SET-SAF-001** Permit types, validity, and approvers (S).
- **SET-SAF-002** Safety template library and approvals (T,S).
- **SET-SAF-003** Stop-work notification routing (S).
- **SET-QAL-001** Calibration intervals by instrument class (C).
- **SET-QAL-002** Hold-point rules by work type (S,C).

### Condition monitoring and OT
- **SET-CMN-001** Operating regime definitions (C,S).
- **SET-CMN-002** Baseline learning windows and minimum data (C).
- **SET-CMN-003** Threshold profiles and persistence logic (C,S).
- **SET-CMN-004** Event-to-demand rules and immediate-action rules (S).
- **SET-CMN-005** Flood detection thresholds and grouping window (S) — default more than 10 events in 10 minutes.
- **SET-CMN-006** Signal retention: raw days and rollup years (S).
- **SET-CMN-007** Snapshot policies (frequency, event-triggered capture) (C).
- **SET-CMN-008** Gateway buffer limits and alerting (S).
- **SET-CMN-009** Model deployment policy: shadow duration and promotion approvers (T).

### Collaboration and notifications
- **SET-COL-001** Notification rules by event type, severity, role (T,S).
- **SET-COL-002** Notification budget: average and hard cap per recipient (T,S,U) — default 1 and 2 per 10 minutes.
- **SET-COL-003** Quiet hours and critical override policy (T,S,U).
- **SET-COL-004** Escalation chains and timers (S).
- **SET-COL-005** Channel enablement and connectors (T).
- **SET-COL-006** Digest schedules (S,U).
- **SET-COL-007** Message template library and languages (T).

### Agents
- **SET-AGT-001** Autonomy matrix (T,S) — approval: AI-safety steward.
- **SET-AGT-002** Delegation maximum duration and scopes (T).
- **SET-AGT-003** Agent budgets (tokens, calls, cost) (T,agent).
- **SET-AGT-004** Model routing and data-classification eligibility (T).
- **SET-AGT-005** Shadow-mode requirements before activation (T).
- **SET-AGT-006** Memory policy: retention, quarantine rules (T).
- **SET-AGT-007** Proposal expiry and reminder policy (T,S).
- **SET-AGT-008** Kill-switch authority and fail-safe level (T).
- **SET-AGT-009** Agent-visible data classes (T) — default excludes OT-sensitive for external models.

### Integration, data, security, localization
- **SET-ERP-001** Integration mode and system-of-record by object (T).
- **SET-ERP-002** Adapter endpoints, credentials references, retry and DLQ policy (T).
- **SET-ERP-003** Posting approval policy and SoD matrix (T).
- **SET-DGM-001** Retention schedules and legal hold (T).
- **SET-DGM-002** Data classification defaults by entity (T).
- **SET-DGM-003** Data-quality rule set and SLAs (T,S).
- **SET-SEC-001** Authentication methods, MFA, step-up thresholds (T).
- **SET-SEC-002** Session and token lifetimes (T).
- **SET-SEC-003** Audit retention and anchoring (T).
- **SET-I18-001** Supported locales and fallback chains (T).
- **SET-I18-002** Numeral system, calendar, first day of week defaults (T,S,U).
- **SET-I18-003** Glossary versions and approval (T).
- **SET-KPI-001** KPI definitions in force and guardrail pairings (T).
- **SET-KPI-002** Report schedules and recipients (S,U).
- **SET-UXD-001** Default workspace layout per role (T,R).
- **SET-UXD-002** Chat dock default state, width, and shortcuts (U).
- **SET-UXD-003** Density mode (comfortable, compact) and theme (U).
- **SET-UXD-004** Command palette and slash-command enablement (T).
