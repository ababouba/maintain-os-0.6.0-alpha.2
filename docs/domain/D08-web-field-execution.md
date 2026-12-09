# D08 — Web Field Execution (module `field`)

**Purpose:** technician-first work execution through the single browser-based application. The product does not ship a native Android/iOS application, React Native client, app-store package, or mobile-specific synchronization service.
**Source lineage:** reference §10 (field execution, PTW/LOTO, execution capture, as-found/as-left, completion). Native-app design history remains in ADR-0014 and ADR-0015; the proposed web-only scope is recorded in ADR-0027.

## Product boundary
- Technicians, supervisors, planners, and contractors use the same browser application with role-scoped workspaces.
- The web interface may be responsive and usable on desktop, tablet, and phone-sized browsers; this does **not** create or imply a native application.
- Mutations are submitted to the server. The server remains authoritative for permissions, stock, work-order state, permits, and approvals.
- There is no native device database, device-management agent, app-store release, offline work queue, background sync, or remote-wipe capability in the current product.
- **Governance exception required:** this product boundary conflicts with the current wording of CON-062 (offline field workflows). ADR-0027 is a proposal only; changing CON-062 requires the 14-day comment period and unanimous maintainer approval in `GOVERNANCE.md`. Until then, the project must not claim full constitutional compliance.

## Requirements
- **REQ-FLD-001** [P0|S1|T] The browser application shall provide a technician "My work" list ordered by schedule and priority with filters and search.
- **REQ-FLD-002** [P0|S1|T] Technicians shall record work start/hold/resume/completion and submit time entries through the browser UI; the server validates status and time rules.
- **REQ-FLD-003** [P1|S1|T] The web work-order view shall present approved procedures and checklists with typed inputs, limits, and conditional steps.
- **REQ-FLD-004** [P0|S1|T] Safety steps, permit and isolation status, and hazards shall be displayed before work; controlled work cannot start without the deterministic server-side gate (CON-031).
- **REQ-FLD-005** [P1|S1|T] Safety text shall come from approved, versioned templates in the worker's selected language (CON-030).
- **REQ-FLD-006** [P1|S1|T] The web UI shall support as-found/as-left capture and measurements with unit validation and tolerance feedback.
- **REQ-FLD-007** [P1|S1|T] The browser workflow shall support parts reservation, issue/return requests, and consumption capture; unused parts are returned through an official transaction.
- **REQ-FLD-008** [P1|S1|T] The web application shall support attachment upload and link evidence to work-order steps, subject to server-side size/type validation.
- **REQ-FLD-009** [P1|S1|T] Asset and part records shall expose printable QR/barcode references resolvable by the browser application; native NFC/background scanning is out of scope.
- **REQ-FLD-010** [P1|S1|T] Findings captured in the browser shall create maintenance requests with prefilled asset/work-order context.
- **REQ-FLD-011** [P1|S1|T] The web workflow shall provide completion sign-off records and a supervisor review queue; legally binding e-signatures require a separately approved integration.
- **REQ-FLD-012** [P1|S1|T] The browser application shall support shift handover notes and open-work summaries.
- **REQ-FLD-013** [P1|S1|T] The web application shall provide an in-app inbox with acknowledgement and escalation metadata; native push delivery is out of scope.
- **REQ-FLD-014** [P1|S3|T] Agent assistance shall appear in the browser workspace with context from the current work order and asset; answers must cite available evidence and may not bypass policy.
- **REQ-FLD-015** [P2|S4|T] Contractor execution shall use a restricted web portal with assignment, induction, document, and permit visibility.
- **REQ-FLD-016** [P2|S4|T] The web UI may show assets by manually selected site/location; background device tracking and lone-worker device check-ins are out of scope.
- **REQ-FLD-017** [P2|S4|T] Administrators shall be able to revoke browser sessions and review active sessions; native MDM, remote wipe, and app-version enforcement are out of scope.
- **REQ-FLD-018** [P1|S1|T] Browser workflows shall meet accessible interaction targets, keyboard operation, high contrast, and zoom/text resizing requirements.
- **REQ-FLD-019** [P2|S6|T] Augmented-guidance integration hooks may be reserved in APIs; no native AR application is planned before S6.
- **REQ-FLD-020** [P1|S1|T] Technicians shall submit web-based time entries under approved time rules.

## API consistency and connectivity requirements
- **REQ-FLD-101** [P0|S1|T] Every state-changing browser API request shall carry an idempotency key; its domain mutation and replay record shall commit atomically.
- **REQ-FLD-102** [P1|S1|T] Editable browser views shall submit a base version; stale updates shall return a conflict and shall never silently overwrite newer state.
- **REQ-FLD-103** [P1|S1|D] Native mobile/offline clients are excluded from the product deliverable. The current browser runtime requires server connectivity; this scope change is subject to ADR-0027 and resolution of CON-062.
- **REQ-FLD-104** [P1|S2|T] Future web attachment uploads shall support resumable transfer and checksum verification for large evidence files.
- **REQ-FLD-105** [P1|S1|T] The browser shall treat server permit/isolation state as authoritative and revalidate the gate at every controlled work transition.
- **REQ-FLD-106** [P2|S3|D] Agent chat is an online browser workflow; no local offline queue or reconnection replay is included in the current client.
