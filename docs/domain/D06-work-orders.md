# D06 — Work Orders (module `orders`)

**Purpose:** authorize, track, and complete work with configurable state machines, evidence, cost, and history.
**Source lineage:** reference §8.7-8.10 (work order objects, operations, state model, emergency work), §22 rules.

## Requirements
- **REQ-WOR-001** [P0|S1|T] Work orders have header, operations, assignments, materials, tools, permits, comments, attachments, costs, source links, and status history.
- **REQ-WOR-002** [P1|S1|T] Work types: corrective, preventive, condition-based/predictive, inspection, calibration, lubrication, operator care, modification/project, shutdown, emergency, safety, general service; each with default workflow and required fields.
- **REQ-WOR-003** [P0|S1|T] Separate state machines for header, operations, material transactions, permits, inspections, and cost settlement; header states configurable (Draft through Business closed, On hold, Cancelled, Rejected, Reopened) (REQ-PLT-022/023).
- **REQ-WOR-004** [P0|S1|T] State transitions shall define entry criteria, allowed roles, required evidence, side effects, and reversal rules; unit and mutation tests cover guards.
- **REQ-WOR-005** [P0|S1|T] An order must have sufficient scope and a valid asset/location/context (rule §22).
- **REQ-WOR-006** [P0|S4|T] A released job must reference an approved method (job plan) or a documented exception (rule §22).
- **REQ-WOR-007** [P1|S4|T] Required materials, resources, permits, and quality checks are derived from job scope and risk (rule §22).
- **REQ-WOR-008** [P0|S1|T] Work performed and completion evidence are attributable to a user/crew and time (rule §22).
- **REQ-WOR-009** [P1|S1|T] Status changes obey role and prerequisite rules; direct state edits are impossible outside the engine.
- **REQ-WOR-010** [P1|S1|T] Reopening and cancellation retain prior history and reason (rule §22).
- **REQ-WOR-011** [P1|S1|T] Technical completion and business closure are distinct where cost or acceptance processes require it (rule §22).
- **REQ-WOR-012** [P1|S1|T] Completion record: work performed, failure coding (D03), as-found/as-left, causes, remedies, measurements, downtime link, parts used, labor, follow-up work, return-to-service request.
- **REQ-WOR-013** [P1|S1|T] Critical evidence cannot be removed by ordinary closeout (rule §22).
- **REQ-WOR-014** [P1|S1|T] Emergency work path: immediate hazard/risk assessment, authorized decision with time, asset/condition identification, scope and safety constraints, minimum labor/material capture, permit/isolation evidence where required, post-event completion, review, and RCA triggers; emergency use is monitored so it does not become the normal route (§8.10).
- **REQ-WOR-015** [P1|S1|T] Parent-child and follow-up work orders; sub-tasks; dependency between operations.
- **REQ-WOR-016** [P1|S1|T] Priority and overrides with reason; priority history; aging indicators.
- **REQ-WOR-017** [P1|S1|T] Assignments to crews, individuals, and contractors with qualification checks (D10).
- **REQ-WOR-018** [P1|S1|T] Deferral and postponement with reason, approver, and risk acknowledgement; deferral limits for safety-relevant work.
- **REQ-WOR-019** [P1|S1|T] Work order templates and cloning; bulk operations with permission checks.
- **REQ-WOR-020** [P1|S1|T] Print/PDF work order and QR on the order; lookup opens the browser work-order view.
- **REQ-WOR-021** [P1|S1|T] Cost rollups (estimate vs actual) from labor, material, and service references (D20).
- **REQ-WOR-022** [P1|S1|T] Return-to-service approval by designated operational role with verification evidence (rule §22).
- **REQ-WOR-023** [P1|S3|T] Work orders created or modified by agents record the proposal, delegation, and approval chain (CON-020).
- **REQ-WOR-024** [P2|S1|T] Chat thread anchored to each work order with mentions, voice notes, and photo threads; messages are part of the audit trail.
- **REQ-WOR-025** [P1|S1|T] A digital status does not replace field verification: configurable verification steps for controlled work (rule §22).
- **REQ-WOR-026** [P2|S4|T] E-signature capture for approvals, completion, and regulated work with re-authentication.
- **REQ-WOR-027** [P1|S1|T] Work order numbering and external references (ERP order id) with uniqueness and sync status.
