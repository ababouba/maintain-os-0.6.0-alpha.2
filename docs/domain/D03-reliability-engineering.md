# D03 — Reliability Engineering (module `reliability`)

**Purpose:** turn failure knowledge into maintenance strategy: failure taxonomy, FMEA/FMECA, RCM, strategy governance, RCA, bad-actor analysis, reliability analytics, continuous improvement.
**Source lineage:** reference §6 (functions, failure modes, FMEA, RCM, P-F, RCA, bad actors, reviews), §18. [STD] IEC 60812, IEC 60300-3-11, SAE JA1011, ISO 14224. [RES] Nowlan and Heap failure patterns.

## Requirements
- **REQ-REL-001** [P1|S1|T] Versioned failure taxonomy code sets (failure mode, mechanism, cause, remedy, effect) aligned to ISO 14224 and extensible per class; controlled vocabularies (CON-071).
- **REQ-REL-002** [P0|S1|T] Work-order completion captures failure mode, mechanism, cause, and remedy using the taxonomy, with validation by asset class and "unknown" governed by review.
- **REQ-REL-003** [P1|S4|T] Asset functions and functional failures with performance standards, linked to classes and equipment.
- **REQ-REL-004** [P1|S4|T] FMEA/FMECA records with scope, version, owner, review dates, severity/occurrence/detection or consequence scoring configurable, and approval workflow (rule §22).
- **REQ-REL-005** [P1|S4|T] RCM analysis workflow: functions, failure modes, effects, consequences (hidden, safety, environmental, operational, non-operational), task selection logic, and default action when no effective task exists; versioned with review record.
- **REQ-REL-006** [P1|S4|T] Maintenance strategy records: strategy per failure mode with task type (time-based, condition-based, failure-finding, run-to-failure, redesign), interval, rationale, source (analysis, regulation, OEM, condition finding, operational standard, local policy) — **source mandatory** (rule §22).
- **REQ-REL-007** [P1|S4|T] High-consequence strategies require designated engineering review; interval changes require versioning and approval (rule §22).
- **REQ-REL-008** [P1|S4|T] Strategy-to-plan generation: approved strategy tasks produce PM plan items and job plan references (D04, D07).
- **REQ-REL-009** [P1|S4|T] Strategy templates by asset class with defaults that respect the evidence that most failure modes are not age-related: condition-based and failure-finding options are first-class; time-based intervals require justification.
- **REQ-REL-010** [P1|S4|T] P-F interval records for condition tasks with source and uncertainty; linked to condition indicators (D13) and inspection frequency.
- **REQ-REL-011** [P1|S4|T] Failure and condition evidence triggers a strategy **review**, not an automatic change (rule §22).
- **REQ-REL-012** [P1|S4|T] RCA workflow with triggers (severity, repeat failures, downtime thresholds, safety), team, evidence collection, methods (timeline, 5-why, fishbone, fault tree), causal factors, root causes, corrective actions with owners and due dates, effectiveness verification.
- **REQ-REL-013** [P1|S4|T] Corrective action tracking with status, evidence, verification, and links to work orders and MOC.
- **REQ-REL-014** [P1|S4|T] Bad-actor analysis by cost, downtime, frequency, and risk with Pareto views and configurable windows.
- **REQ-REL-015** [P1|S4|T] Repeat-failure detection by asset, class, component, and cause with alerts to reliability engineers.
- **REQ-REL-016** [P1|S6|T] Reliability analytics: Weibull life-data analysis (with censoring), Crow-AMSAA/power-law for repairable systems, MTBF/MTTF/MTTR with explicit definitions, Pareto, reliability block diagrams, fault trees; each analysis shows data sufficiency and uncertainty and refuses when data is inadequate.
- **REQ-REL-017** [P1|S6|T] MTBF and failure-rate calculations shall document inclusion/exclusion rules (planned work, censored intervals, operating-time basis) and be reproducible (D14).
- **REQ-REL-018** [P2|S6|T] Periodic reliability review cadence with agenda generated from data (AGT-04), minutes, decisions, and action tracking.
- **REQ-REL-019** [P2|S4|T] Failure-finding tasks for hidden functions (protective devices) with required test intervals and records.
- **REQ-REL-020** [P2|S6|T] PM optimization loop: PM effectiveness (findings per task, failures after PM) feeds recommendations to keep, change, or remove tasks, as proposals (AGT-04 at L2).
- **REQ-REL-021** [P2|S4|T] Vendor and OEM failure feedback packages with evidence for warranty or design change (D21).
- **REQ-REL-022** [P1|S2|T] Condition events and sensor-detected faults link to failure modes for as-found validation after maintenance (feedback to models, D13).
- **REQ-REL-023** [P2|S4|T] FMEA library by asset class importable/exportable (JSON/CSV) with version diff.
- **REQ-REL-024** [P1|S4|T] Strategy governance dashboard: tasks without source, overdue reviews, high-consequence strategies pending review.
