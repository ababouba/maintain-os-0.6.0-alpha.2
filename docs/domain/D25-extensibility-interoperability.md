# D25 — Extensibility and Interoperability (module `extensions`)

**Purpose:** make the platform an ecosystem: public APIs, events, plugins, importers, standards-based export, and controlled external-agent access.

## Requirements
- **REQ-EXT-001** [P1|S1|T] Public REST API covering all primary resources with scopes, pagination, filtering, and OpenAPI documentation; SDKs generated for Python and TypeScript.
- **REQ-EXT-002** [P1|S1|T] Webhooks and event subscriptions for domain events (EVT catalog) with signing and replay (REQ-PLT-116).
- **REQ-EXT-003** [P1|S5|T] Plugin SDK with extension points: UI widgets and pages, agent tools, importers/exporters, ERP adapters, signal-processing indicators, report definitions; plugins declare permissions and are sandboxed.
- **REQ-EXT-004** [P1|S7|T] Plugin registry with signing, compatibility ranges, security review levels, and tenant-level allow-lists.
- **REQ-EXT-005** [P2|S5|T] Custom workflows and state-machine overlays configured as data within invariants.
- **REQ-EXT-006** [P2|S5|T] Report and dashboard definitions as portable, versioned artifacts.
- **REQ-EXT-007** [P2|S7|T] Export of asset and condition data aligned with MIMOSA CCOM/OSA-CBM structures and ISO 14224 coding; import mapping for the same.
- **REQ-EXT-008** [P2|S7|T] Optional OPC UA information-model exposure of asset and maintenance status in read-only mode for SCADA/HMI display (no write methods).
- **REQ-EXT-009** [P1|S7|T] MCP server exposure for approved external agents through the same gateway, scopes, policy, and audit (REQ-AGT-117).
- **REQ-EXT-010** [P2|S7|T] A2A interoperability evaluated for cross-vendor agents; adopted only through ADR [UNVERIFIED protocol version].
- **REQ-EXT-011** [P2|S5|T] Bulk data export (parquet/CSV) and CDC streams for external analytics warehouses with classification enforcement.
- **REQ-EXT-012** [P1|S5|T] API and plugin compatibility policy with deprecation windows and conformance tests.
