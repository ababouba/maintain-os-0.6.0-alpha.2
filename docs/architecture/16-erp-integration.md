# 16 — ERP and Enterprise Integration Architecture

Principles (source reference §20): use native ERP capabilities where the product is embedded; avoid parallel ledgers, material masters, and employee masters; no direct writes into another domain's authoritative database; integration events are idempotent and traceable; failed postings stay visible and reconcilable; map concepts to the host ERP's actual objects rather than assuming equivalence.

## 1. Modes
| Mode | Description |
|---|---|
| Standalone + adapters | Our system is the maintenance system of record; adapters exchange with ERP for finance, procurement, inventory, HR, fixed assets, projects |
| ERP-embedded | Hosted behind the ERP using its supported extension APIs; our UI and agent layer sit on top; the ERP's objects are authoritative |
| Sidecar | Agent and signal layer over an existing CMMS/EAM via its APIs or MCP; our core is optional |

## 2. Ownership matrix (default)
| Data | Authoritative | Our role |
|---|---|---|
| Chart of accounts, cost centers, GL postings | ERP finance | Read, reference, propose postings |
| Materials master, stock levels, reservations, issues | ERP inventory (or ours when standalone, in "inventory-lite" mode) | Query, reserve, issue via adapter |
| Purchase requisitions, POs, receipts, invoices | ERP procurement | Draft requisitions; track status |
| Employees, rates, calendars | ERP HR / identity | Reference only; no hard-coded rates |
| Technical assets, functional locations, strategies, work orders | Our system (standalone) or ERP plant maintenance (embedded) | System of record per mode |
| Fixed assets | ERP | Link, not duplicate (financial/technical many-to-many) |
| Documents, QMS, EHS, MES | The existing authoritative system | Link and sync status |

## 3. Integration patterns
Synchronous APIs for authoritative answers (reservation validation); asynchronous events for committed changes (WO released, operation completed); batch for periodic loads, reconciliation, and analytics. Sequencing rules: a reservation request returns an authoritative result from inventory; WO release is recorded before the release event is published; cost posting uses the transaction identifier returned by finance; sensor events are deduplicated by source/event identity; retries never duplicate issue, labor confirmation, or posting.

## 4. Canonical messages (typed; JSON Schema in `contracts/jsonschema/erp/`)
`MaterialReservationRequest/Result`, `MaterialIssue`, `MaterialReturn`, `RequisitionDraft`, `RequisitionStatus`, `PurchaseReceiptNotice`, `LaborConfirmation`, `WorkCostPosting`, `ServiceEntryAcceptance`, `AssetMasterSync`, `LocationSync`, `CostCenterSync`, `WorkerReferenceSync`, `BudgetCheck`, `DowntimeToProductionLoss`. Each carries: message id, idempotency key, source system and reference, tenant, correlation/trace ids, effective time and record time, units and currency, schema version.

## 5. Adapter contract
Interface: `validate`, `send`, `reconcile`, `health`, `capabilities`. Adapters never expose ERP internals upward. Provided adapters: generic REST (OpenAPI-described), CSV/SFTP batch, OData, and one open-source ERP reference adapter (OQ-02). Commercial ERP adapters are partner-built against the same contract. Adapters run out-of-process with their own credentials and are tested against a mock ERP with fault injection (timeouts, duplicates, partial failures).

## 6. Reconciliation and failure handling
Every outbound message has a ledger entry (pending, sent, acknowledged, failed, compensated) visible in the Integration Console; dead-letter queues with replay; reconciliation jobs compare ERP and local aggregates (open reservations, costs by WO) and produce discrepancy tasks; compensating transactions for reversals; failed postings never disappear silently.

## 7. Segregation of duties and approvals
Posting policies (thresholds, cost centers, material classes) require configured approvals; the requester, approver, and poster must differ where policy demands; agents may only create drafts or proposals for financial and procurement actions (CON-005, R3).

## 8. Requirements
- **REQ-ERP-101** [P0|S5|T] Adapters shall implement the adapter contract and pass the shared contract test suite against the mock ERP.
- **REQ-ERP-102** [P0|S5|T] Outbound messages shall be idempotent via keys; retries shall not duplicate issues, confirmations, or postings.
- **REQ-ERP-103** [P1|S5|T] Each message shall be recorded in a ledger with status and correlation; failures shall be visible and reconcilable.
- **REQ-ERP-104** [P1|S5|T] Reconciliation jobs shall detect discrepancies and open tasks.
- **REQ-ERP-105** [P1|S5|T] Financial and procurement actions initiated by agents shall be drafts requiring human approval.
- **REQ-ERP-106** [P1|S5|T] The system shall not store hard-coded labor rates or maintain parallel masters when an authoritative source is configured.
- **REQ-ERP-107** [P2|S5|T] Mock-ERP fault injection (timeouts, duplicates, partial success) shall be part of CI.
- **REQ-ERP-108** [P2|S5|D] An ERP-embedded mode design and a sidecar mode shall be demonstrated with the reference adapter.
