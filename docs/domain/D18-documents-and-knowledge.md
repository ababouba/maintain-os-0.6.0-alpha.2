# D18 — Documents and Knowledge (module `knowledge`)

**Purpose:** controlled documents and a retrieval layer so agents and people can find the right procedure, manual, or history with citations.
**Source lineage:** reference §16 (Document/DocumentRevision, Attachment/Media), §17 (document control), architecture 15 (RAG).

## Requirements
- **REQ-DOC-001** [P1|S1|T] Document repository for manuals, drawings, procedures, certificates, datasheets, and photos with metadata, versions, approvals, validity, review dates, classification, and access rules.
- **REQ-DOC-002** [P1|S1|T] Links from documents to assets, classes, work types, and job plans; effective-dated revisions.
- **REQ-DOC-003** [P1|S1|T] Preview for PDF, images, and common office formats; CAD/BIM links where licenses permit.
- **REQ-DOC-004** [P1|S3|T] RAG ingestion pipeline: OCR, language detection, chunking by structure, metadata propagation, multilingual embeddings with model versioning, deduplication, malware scan, classification inheritance (AGT-11).
- **REQ-DOC-005** [P1|S3|T] Retrieval returns chunks with source, page, revision, and effective status; agents must cite retrieved sources; superseded revisions are excluded unless requested.
- **REQ-DOC-006** [P1|S3|T] Outdated or conflicting document detection with owner notification.
- **REQ-DOC-007** [P2|S4|T] Procedure authoring with templates, steps, safety blocks (approved text), versions, and approval workflow; publish to the approved browser execution view.
- **REQ-DOC-008** [P1|S4|T] Failure knowledge base: lessons learned, case histories (from RCA and completed work orders), searchable by asset class, symptom, cause, and remedy.
- **REQ-DOC-009** [P2|S1|T] External DMS integration (link and metadata sync) without duplicating authoritative storage.
- **REQ-DOC-010** [P1|S1|T] E-signature and retention policies for regulated documents.
- **REQ-DOC-011** [P1|S3|T] Retrieval quality evaluation sets per locale (recall, citation accuracy) run in CI (REQ-NFR-102).
