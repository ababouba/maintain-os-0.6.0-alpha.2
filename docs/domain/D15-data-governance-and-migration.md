# D15 — Data Governance and Migration (module `dataquality`)

**Purpose:** make data trustworthy and migration safe.
**Source lineage:** reference §17 (data governance, quality dimensions, migration), §16 shared support entities. [STD] ISO 8000.

## Requirements
- **REQ-DGM-001** [P1|S1|T] Data domains with owners and stewards; responsibilities and review cadence.
- **REQ-DGM-002** [P0|S1|T] Quality rules (completeness, validity, uniqueness, consistency, timeliness, accuracy) executed at capture, nightly, and at import; violations become `DataQualityIssue` with owner and SLA.
- **REQ-DGM-003** [P1|S1|T] Data-quality dashboard by domain, site, and user group.
- **REQ-DGM-004** [P1|S1|T] Controlled code sets, taxonomy management with versioning, deprecation, and mapping to legacy codes.
- **REQ-DGM-005** [P1|S1|T] Deduplication and golden-record workflows with merge history and rollback.
- **REQ-DGM-006** [P1|S4|T] Data lineage for imports, integrations, and agent changes (REQ-PLT-123).
- **REQ-DGM-007** [P1|S1|T] Retention policies by entity class, legal hold, archival, and governed deletion; audit of deletions.
- **REQ-DGM-008** [P1|S1|T] Data classification (public, internal, confidential, OT-sensitive) with enforcement hooks (CON-043).
- **REQ-DGM-009** [P1|S5|T] Migration toolkit: extract templates, mapping studio, validation reports, dry runs, reconciliation (counts, sums, referential checks), cutover plan, rollback.
- **REQ-DGM-010** [P1|S5|T] Importers for common legacy exports (CSV/XLSX and mappings for typical EAM/ERP maintenance tables); templates versioned [UNVERIFIED vendor table layouts].
- **REQ-DGM-011** [P1|S5|T] Migration agent (AGT-10 at L2) proposes class mapping, code normalization, and hierarchy repair; humans approve.
- **REQ-DGM-012** [P2|S1|T] Privacy workflows: PII inventory, subject export, erasure/anonymization where lawful, with retention interplay.
- **REQ-DGM-013** [P1|S3|T] Data-quality agent (AGT-07) proposes fixes and normalizations with evidence; auto-applies only comment/tag-class changes at L3.
- **REQ-DGM-014** [P2|S1|T] Free-text to code normalization suggestions at capture with user confirmation.
