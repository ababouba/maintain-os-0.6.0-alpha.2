# D02 — Assets, Locations, Configuration (module `assets`)

**Purpose:** authoritative technical structure of the plant: functional locations, equipment, components, BOMs, installation history, criticality, meters and measurement points, documents, warranty, and lifecycle.
**Source lineage:** reference §5 (asset model), §16 entities, §22 asset rules. Evidence labels: [STD] ISO 14224 taxonomy, [PRAC].

## Requirements
- **REQ-AST-001** [P0|S1|T] Functional location hierarchy of arbitrary depth with typed levels (enterprise, site, area, line/system, unit, functional location) and move/reparent operations preserving history.
- **REQ-AST-002** [P0|S1|T] Equipment records with immutable id, human-readable tag, class, manufacturer, model, serial, status, installation date, and specifications driven by class attributes.
- **REQ-AST-003** [P1|S1|T] Asset class library with attribute definitions, validation, units, and failure-taxonomy association; ISO 14224-aligned starter classes (pumps, compressors, motors, fans, valves, heat exchangers, gearboxes, conveyors, transformers, switchgear, instruments, and more).
- **REQ-AST-004** [P0|S1|T] Asset IDs shall be unique within a defined namespace (rule §22).
- **REQ-AST-005** [P0|S1|T] Equipment cannot have two conflicting active primary installation locations unless the model explicitly supports multiple relationships (rule §22).
- **REQ-AST-006** [P1|S1|T] Installation and movement history shall be effective-dated and bitemporal (REQ-PLT-021).
- **REQ-AST-007** [P1|S1|T] Retired assets shall not receive normal new work without an authorized exception with reason (rule §22).
- **REQ-AST-008** [P1|S1|T] Changes to criticality, class, technical configuration, and strategy shall be auditable with reason.
- **REQ-AST-009** [P1|S1|T] Components and maintainable items with parent-child structure and BOM (technical bill of materials) linked to inventory items.
- **REQ-AST-010** [P1|S1|T] Configuration revisions for equipment (firmware, setpoints, modifications) with effective dates and links to engineering change/MOC.
- **REQ-AST-011** [P1|S1|T] Criticality assessment with configurable method (matrix across safety, environment, production, quality, cost; likelihood optional), versioned assessments, reviewer, and next-review date.
- **REQ-AST-012** [P1|S1|T] Technical-to-financial asset linkage as many-to-many without forcing one-to-one (rule §22).
- **REQ-AST-013** [P1|S1|T] Meters and counters (hours, cycles, distance, production units, energy) with rollover/reset handling and validation (feeds D04).
- **REQ-AST-014** [P1|S1|T] Measurement points with units, limits, and links to signals (D13) and manual readings.
- **REQ-AST-015** [P1|S1|T] Asset documents linked with revisions, validity dates, and access rules (D18).
- **REQ-AST-016** [P1|S1|T] Warranty and service-contract records with coverage, start/end, vendor, claim linkage (D21).
- **REQ-AST-017** [P1|S1|T] Asset labels: QR and barcode references with label-printing templates; a code resolves to the asset in the browser application. Native NFC/background scanning is outside the current product scope; QR/barcode values may also be entered manually.
- **REQ-AST-018** [P1|S1|T] Asset 360 timeline: events, work orders, inspections, calibrations, signals/events, proposals, document changes, configuration revisions, in one filterable chronology.
- **REQ-AST-019** [P1|S1|T] Duplicate detection (tag, serial, fuzzy name/spec) with merge workflow retaining history.
- **REQ-AST-020** [P1|S1|T] Asset search and filter by hierarchy, class, status, criticality, attributes, location, signals, open work, and alerts.
- **REQ-AST-021** [P2|S1|T] Photo nameplate capture with OCR-assisted attribute proposals (AGT-07 at L2).
- **REQ-AST-022** [P2|S4|T] Process-system and dependency relationships (feeds, depends-on, redundancy groups) for impact analysis and bad-actor views.
- **REQ-AST-023** [P2|S4|T] Linear assets and geospatial referencing (pipelines, conveyors, roads) with segment-based work and inspection.
- **REQ-AST-024** [P2|S4|T] Mobile and fleet assets with usage meters and location history.
- **REQ-AST-025** [P1|S4|T] Management of change workflow for engineering modifications with review, approvals, document updates, and strategy review triggers.
- **REQ-AST-026** [P1|S1|T] Bulk asset import with validation, hierarchy resolution, class mapping, and reconciliation report.
- **REQ-AST-027** [P2|S1|T] Asset naming/tagging rules configurable per site (patterns, validation).
- **REQ-AST-028** [P1|S2|T] Each asset shows bound signals, PLC state, sensor health, and active condition events in the Asset Command Center (UX-03).
- **REQ-AST-029** [P2|S6|T] Asset lifecycle states (planned, commissioning, operating, standby, decommissioned, retired) with gate checks and cost-of-ownership summary (D20).
- **REQ-AST-030** [P1|S1|T] Asset class determines applicable attributes, strategies, job plans, and failure codes (rule §22).
