# D23 — Digital Twin Readiness and Spatial Views (module `twin`)

**Purpose:** purpose-specific digital representations and spatial navigation. A digital twin is more than a 3D model or dashboard: it needs stable identifiers, configuration history, time-series links, maintenance events, and documented APIs (source §15.7). [STD] ISO 23247 framework, IEC 63278 AAS [UNVERIFIED 23247-6:2026].

## Requirements
- **REQ-TWN-001** [P2|S6|T] Spatial hierarchy: sites, buildings, floors, rooms/areas with floor-plan images/SVG and map layers; asset placement and links.
- **REQ-TWN-002** [P1|S2|D] Live health overlay on floor plans and site maps: health, events, gateway status, work status.
- **REQ-TWN-003** [P2|S6|T] Process and system diagrams (simplified flow views) built from asset relationships (REQ-AST-022) with status overlays.
- **REQ-TWN-004** [P2|S6|T] Twin bindings: stable identifiers, configuration revisions, signal links, event and work history exposed through documented APIs.
- **REQ-TWN-005** [P2|S7|T] Export/import of asset structure and state in AAS-aligned and MIMOSA CCOM-aligned forms (D25).
- **REQ-TWN-006** [P2|S7|T] Read-only what-if hooks: maintenance and schedule scenarios against asset state; no feedback to control systems (CON-001).
- **REQ-TWN-007** [P2|S7|D] Optional 3D/BIM viewer integration via plugin.
