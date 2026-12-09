# D05 — Work Demand: Requests, Findings, Screening (module `demand`)

**Purpose:** capture and screen maintenance needs from any source before they become work.
**Source lineage:** reference §8 (demand intake, requests, notifications/findings, screening, rules §22).

## Requirements
- **REQ-DEM-001** [P0|S1|T] Every request/finding has an origin and reporter/source (person, system, signal, inspection, agent) (rule §22).
- **REQ-DEM-002** [P1|S1|T] Intake channels: browser form, browser-based asset code lookup, email-to-request, chat (concierge), voice note, operator quick form, inspection finding, condition event, public requester portal (optional).
- **REQ-DEM-003** [P0|S1|T] Initial symptom text and media shall never be overwritten by later diagnosis; diagnosis is added separately (rule §22).
- **REQ-DEM-004** [P1|S1|T] Screening workflow with roles, SLAs, and decisions: convert, combine, defer, reject; reason retained (rule §22).
- **REQ-DEM-005** [P1|S1|T] Duplicate requests may be linked without deleting originals; suggested duplicates by asset, time, symptom similarity (AGT-01 at L3 for linking).
- **REQ-DEM-006** [P1|S1|T] Priority assessment matrix (safety, environment, production, cost, time) configurable; overrides require reason and authorized role (rule §22).
- **REQ-DEM-007** [P1|S1|T] Response and resolution targets (SLA clocks) by priority, site, and asset criticality with breach alerts.
- **REQ-DEM-008** [P1|S1|T] Requester feedback: acknowledgment, status updates, and closure confirmation in the requester's language.
- **REQ-DEM-009** [P1|S2|T] Condition events appear in the demand inbox with evidence references and assessment status; they are assessed before conversion unless an approved rule requires immediate action (REQ-CMN-110).
- **REQ-DEM-010** [P1|S3|T] Triage agent proposals for asset linking, classification, priority, and routing with evidence and confidence (AGT-01).
- **REQ-DEM-011** [P1|S1|T] Emergency fast path: hazard assessment prompt, authorized decision, minimal capture, deferred completion of administrative data, and review (D06 emergency rules).
- **REQ-DEM-012** [P2|S1|T] Request templates and guided forms per asset class and request type.
- **REQ-DEM-013** [P2|S1|T] Bulk screening actions and saved filters for supervisors.
- **REQ-DEM-014** [P1|S1|T] Conversion to work order creates a source link preserving the request, reporter, and evidence.
