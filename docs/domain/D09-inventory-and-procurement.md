# D09 — Inventory and Procurement (modules `inventory`, `procurement`)

**Purpose:** spare-parts availability, reservation, issue, return, planning, and purchasing flow. In ERP-integrated deployments the ERP is authoritative; in standalone mode this is an "inventory-lite" authoritative store.
**Source lineage:** reference §11 (spares, MRO, reservations, repairables, substitutes), rules §22.

## Requirements — inventory
- **REQ-INV-001** [P0|S1|T] Storerooms, bins, items (maintenance material list), units, and stock levels with availability, reserved, on-order, and in-transit quantities.
- **REQ-INV-002** [P0|S1|T] Reservation, issue, and return transactions with unique transaction references; duplicate browser/API submissions cannot post duplicate movements (rule §22).
- **REQ-INV-003** [P1|S1|T] Stock availability is checked in the authoritative inventory domain (rule §22) via synchronous API or adapter.
- **REQ-INV-004** [P1|S1|T] Substitute and alternate parts require approved equivalence for the application (rule §22), recorded per asset class/application.
- **REQ-INV-005** [P1|S1|T] Serialized and lot-controlled materials preserve traceability from receipt to installation and removal (rule §22).
- **REQ-INV-006** [P1|S1|T] Min/max, reorder point, and economic order policies configurable by item class; deterministic policy engine (CON-002).
- **REQ-INV-007** [P1|S4|T] Criticality-based stocking: ABC (value), XYZ (demand variability), VED (criticality) classification with recommended policies; recommendations as proposals (AGT-05 at L2).
- **REQ-INV-008** [P1|S4|T] Rotables and repairables: repair loops, core tracking, exchange, repair vendor status, and cost (rule §11, `RepairLoopRecord`).
- **REQ-INV-009** [P1|S1|T] Kits and BOM-linked parts: parts lists from equipment BOM suggest items for job plans.
- **REQ-INV-010** [P1|S1|T] Cycle counts, adjustments with reasons, approvals, and audit.
- **REQ-INV-011** [P1|S1|T] Stock-out and low-stock alerts routed with budgets (D17); impact analysis on scheduled work.
- **REQ-INV-012** [P2|S4|T] Tool crib: tool checkout/return, calibration status, reservations (D10).
- **REQ-INV-013** [P2|S6|T] Obsolescence and slow-moving analysis; consumption forecasting from PM and history.
- **REQ-INV-014** [P1|S5|T] In ERP-integrated mode, the CMMS holds no parallel stock ledger; it caches read models only (D12).
- **REQ-INV-015** [P2|S1|T] Multi-warehouse transfers, in-transit tracking, and receiving with discrepancy handling.

## Requirements — procurement
- **REQ-PRC-001** [P1|S1|T] Requisition drafting from work orders and low-stock; approval workflow with thresholds; agents may only draft (CON-005).
- **REQ-PRC-002** [P1|S5|T] Requisition, PO, receipt, and invoice status tracked from the ERP with reconciliation (D12).
- **REQ-PRC-003** [P2|S5|T] Vendor catalog, lead times, price history, and preferred vendors; supplier performance feedback.
- **REQ-PRC-004** [P2|S5|T] Emergency purchase path with after-the-fact documentation and review.
- **REQ-PRC-005** [P2|S5|T] Service requisitions and service entry/acceptance for external work (D10).
- **REQ-PRC-006** [P2|S5|T] Consignment and vendor-managed stock support through ERP mappings.
