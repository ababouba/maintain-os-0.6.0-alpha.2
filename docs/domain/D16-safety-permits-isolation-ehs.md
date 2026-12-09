# D16 — Safety, Permits, Isolation, EHS (module `safety`)

**Purpose:** integrate permit-to-work and lockout-tagout control, hazard information, management of change, and incident learning with maintenance execution. The system is advisory for process safety (CON-004); permits are issued by authorized humans (R4 for agents).
**Source lineage:** reference §10.4 (PTW, LOTO), §5.7 (MOC), rules §22 (permit gates). [STD] ISO 45001, ISO 31000.

## Requirements
- **REQ-SAF-001** [P0|S1|T] Permit references and states (draft, issued, active, suspended, closed, cancelled) from native PTW or integrated external PTW; permit gates evaluated deterministically before controlled execution (rule §22, CON-031).
- **REQ-SAF-002** [P1|S4|T] Native PTW module: permit types (hot work, confined space, electrical, work at height, excavation, general), conditions, validity, authorizations, simultaneous-operations conflict checks, hand-over between shifts, extension and cancellation, audit.
- **REQ-SAF-003** [P1|S4|T] LOTO isolation certificates: isolation points, lock/tag registry, verification (try-start), multi-person locks, de-isolation sequence, return-to-service interlock.
- **REQ-SAF-004** [P1|S4|T] Isolation and hazard library per asset class (energy sources, isolation methods, hazards, PPE) with versioning; templates are approved text (CON-030).
- **REQ-SAF-005** [P1|S4|T] Job safety analysis/risk assessment references on work orders with required acknowledgments before start.
- **REQ-SAF-006** [P1|S4|T] Stop-work authority: any worker can raise a stop-work flag with immediate notification and audit; resumption requires authorized clearance.
- **REQ-SAF-007** [P1|S4|T] Incident and near-miss capture from the field with photos; triggers RCA (D03) based on severity; learning shared via knowledge base (D18).
- **REQ-SAF-008** [P1|S4|T] Management of change linkage (D02 MOC): safety review gates before modifications are released.
- **REQ-SAF-009** [P1|S4|T] Safety-critical equipment flags and extra gates (impairment tracking, compensating measures, testing evidence) for safety instrumented functions and critical protection devices; alerts when impaired.
- **REQ-SAF-010** [P1|S4|T] AGT-12 Safety Checker (L1): advisory completeness check of permits, isolations, hazards, and required qualifications; never approves or issues.
- **REQ-SAF-011** [P2|S4|T] Contractor safety: induction status, permit visibility, restricted actions.
- **REQ-SAF-012** [P2|S4|T] Regulatory inspection and statutory test tracking with evidence (links to D22).
- **REQ-SAF-013** [P1|S1|T] The UI shall show that the system is not a safety instrumented system and that native alarms and permits remain authoritative where integrated (CON-004).
- **REQ-SAF-014** [P1|S4|T] Environmental event capture (spill, emission exceedance) linked to assets and corrective actions.
