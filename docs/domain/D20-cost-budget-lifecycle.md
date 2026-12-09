# D20 — Cost, Budget, Lifecycle Cost (module `finance`)

**Purpose:** transparent maintenance cost views using authoritative finance data; no parallel ledger.
**Source lineage:** reference §14 (cost and budget), §16 cost entities, rules §22.

## Requirements
- **REQ-FIN-001** [P1|S1|T] Work cost estimates (labor, materials, services, tools, other) with rates from authoritative sources.
- **REQ-FIN-002** [P1|S5|T] Actual costs from references to ERP transactions; accrual and posting status visible; discrepancies flagged.
- **REQ-FIN-003** [P1|S5|T] Cost allocation references to cost centers, orders, projects; capex versus opex tagging.
- **REQ-FIN-004** [P1|S5|T] Budget references and variance views by site, class, and period; budget checks before commitments where configured.
- **REQ-FIN-005** [P2|S6|T] Lifecycle cost view per asset class and asset: acquisition (reference), maintenance, downtime cost estimates, retirement.
- **REQ-FIN-006** [P2|S4|T] Downtime cost estimates using configurable loss models, explicitly labeled as estimates.
- **REQ-FIN-007** [P2|S4|T] Cost-benefit summary on proposals (repair vs replace, deferral risk) with assumptions displayed; never presented as certainty.
- **REQ-FIN-008** [P1|S5|T] No hard-coded labor rates; rates from the authoritative model (rule §22).
