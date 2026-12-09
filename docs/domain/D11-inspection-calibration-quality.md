# D11 — Inspection, Calibration, Quality (module `quality`)

**Purpose:** structured inspections and rounds, calibration management, nonconformance and CAPA, test and hold-point control.
**Source lineage:** reference §13 (inspection, calibration, quality), rules §22.

## Requirements
- **REQ-QAL-001** [P1|S4|T] Inspection plans with forms, typed fields, limits, required evidence, and routes/rounds; browser-based inspection execution; offline support is not implemented and remains subject to CON-062.
- **REQ-QAL-002** [P1|S4|T] Failed inspection or test results create a defined disposition path (rework, repair work order, deferral with approval, nonconformance) (rule §22).
- **REQ-QAL-003** [P1|S4|T] Measurement results with unit, tolerance, and uncertainty where applicable.
- **REQ-QAL-004** [P1|S4|T] Instrument register with calibration intervals, procedures, standards used, traceability, certificates, and location/status.
- **REQ-QAL-005** [P1|S4|T] Calibration events capture as-found and as-left values, adjustments, pass/fail, next due, and out-of-tolerance impact assessment on affected measurements and products.
- **REQ-QAL-006** [P1|S4|T] Calibration due scheduling and alerts; overdue instruments flagged and optionally blocked from use.
- **REQ-QAL-007** [P1|S4|T] Nonconformance reports and CAPA workflow with root cause, actions, verification, and links to work and assets.
- **REQ-QAL-008** [P1|S4|T] Quality hold points on work orders requiring independent sign-off before proceeding.
- **REQ-QAL-009** [P1|S4|T] Test records (functional tests, commissioning, megger, insulation resistance, etc.) with templates and acceptance criteria.
- **REQ-QAL-010** [P0|S4|T] Return-to-service approval by the designated role after verification (rule §22).
- **REQ-QAL-011** [P2|S4|T] Regulated records: immutable retention, e-signatures, reason-for-change, and export for audits.
- **REQ-QAL-012** [P2|S6|T] Quality KPIs: first-pass yield of maintenance, rework rate, calibration compliance, CAPA closure time.
- **REQ-QAL-013** [P1|S2|T] Sensor calibration status links to signal quality (D13): overdue calibration lowers signal confidence and raises instrument tasks.
