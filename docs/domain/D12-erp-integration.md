# D12 — ERP Integration (module `erp`) — Domain Requirements

Architecture and adapter contracts: `architecture/16-integration-erp.md`. Domain rules below.

**Source lineage:** reference §20 (integration architecture, ERP-embedded vs standalone, API design, event patterns), rules §22 (integration rules).

## Requirements
- **REQ-ERP-001** [P0|S5|T] No direct writes into another domain's authoritative database (rule §22); integration only via contracts.
- **REQ-ERP-002** [P0|S5|T] Integration events are idempotent and traceable; every official transaction has a source reference (rules §22).
- **REQ-ERP-003** [P1|S5|T] Failed postings remain visible and reconcilable in an Integration Console with retry, correction, and discard-with-reason (rule §22).
- **REQ-ERP-004** [P1|S5|T] Master data sync: cost centers, financial assets, locations, materials, vendors, workers (reference only), calendars, units, currencies; direction and ownership per object configured.
- **REQ-ERP-005** [P1|S5|T] Material reservation, issue, and return through ERP inventory with authoritative responses; failures surfaced to the user with remediation options.
- **REQ-ERP-006** [P1|S5|T] Requisition creation and status tracking through ERP procurement.
- **REQ-ERP-007** [P1|S5|T] Labor confirmation and cost postings use transaction identifiers returned by finance; no duplicate posting on retry.
- **REQ-ERP-008** [P1|S5|T] Budget checks before commitments where configured, with explainable results.
- **REQ-ERP-009** [P2|S5|T] Downtime events link to production loss references in ERP/MES.
- **REQ-ERP-010** [P2|S5|T] Service entry and acceptance for contractor work.
- **REQ-ERP-011** [P1|S5|T] Corrections retain old value, new value, user, time, and reason (rule §22).
- **REQ-ERP-012** [P1|S5|T] Integration monitoring: lag, error rates, queue depth, reconciliation state, per adapter and tenant.
- **REQ-ERP-013** [P2|S5|T] Mapping studio: field and code mappings with test payloads, versioning, and approval.
- **REQ-ERP-014** [P1|S5|T] Mode support: standalone with adapters, ERP-embedded, sidecar (architecture 16 section 1).
