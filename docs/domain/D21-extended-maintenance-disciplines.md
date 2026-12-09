# D21 — Extended Maintenance Disciplines (module `disciplines`)

**Purpose:** disciplines beyond the source reference that real maintenance operations need: lubrication and oil analysis, energy, operator care (TPM), warranty.

## Lubrication and oil analysis
- **REQ-LUB-001** [P2|S6|T] Lubrication points with lubricant specs, quantities, methods, intervals, routes, and consumption tracking.
- **REQ-LUB-002** [P2|S6|T] Oil sampling schedules, sample records, lab result import, limits (wear metals, viscosity, contamination, particle counts), trend, and alerts.
- **REQ-LUB-003** [P2|S6|T] Contamination control and lubricant storage/handling checklists.

## Energy and utilities
- **REQ-ENE-001** [P2|S6|T] Energy meters and readings (electric, gas, steam, water, compressed air) with baselines per regime and anomaly detection.
- **REQ-ENE-002** [P2|S6|T] Energy per unit and efficiency indicators per asset/system; link to condition and maintenance actions.
- **REQ-ENE-003** [P2|S6|T] Energy-saving opportunity tracking with verification; support for ISO 50001 evidence.

## Operator care (TPM / autonomous maintenance)
- **REQ-TPM-001** [P2|S4|T] Operator care checklists (clean, inspect, lubricate, tighten) with frequency, standards, photos, and abnormality tagging.
- **REQ-TPM-002** [P2|S4|T] Abnormality tags (red/white) as requests with owners and aging; quick-fix tracking.
- **REQ-TPM-003** [P2|S4|T] Operator quick-request screens on shop-floor kiosks and tablets with minimal fields.
- **REQ-TPM-004** [P2|S6|T] Operator-care effectiveness metrics (abnormality discovery, closure time, impact on breakdowns).

## Warranty
- **REQ-WAR-001** [P2|S6|T] Warranty coverage tracking per asset/component with start/end, terms, vendor contacts, and expiry alerts.
- **REQ-WAR-002** [P2|S6|T] Warranty claim workflow with evidence packages from failure records and condition data; claim status and recovery value.
- **REQ-WAR-003** [P2|S6|T] Vendor failure analytics and feedback to procurement and reliability.
