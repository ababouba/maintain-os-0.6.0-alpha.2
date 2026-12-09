# S2 — OT Ingestion and Signal Intelligence

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
Read-only OT data spine: edge gateway, UNS, signal catalog and binding, ISO 13374-style pipeline, events and incidents, PLC console, sensor/gateway registries, and the Asset Command Center.

## Entry conditions
S1 exit gate passed; OQ-01, OQ-04, OQ-07 resolved or defaulted by ADR.

## Gating scenarios
SCN-008, SCN-009, SCN-010, SCN-011, SCN-036, SCN-038 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S2-001** Edge gateway
  - Goal: Implement the gateway: read-only adapters (OPC UA, Modbus, MQTT/Sparkplug), normalization, buffering with store-and-forward, signed config pull, mTLS identity, health reporting, runtime write guard, packet-capture verification.
  - Read first: `docs/architecture/14-ot-integration-and-signal-intelligence.md`, `docs/architecture/19-web-field-execution.md`
  - Scope (paths): `apps/edge-gateway/`
  - Requirements: `REQ-CMN-101..106`, `REQ-PLT-002`, `REQ-NFR-012`
  - Verification: SCN-011; replay tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-002** Broker, topics, and ACLs
  - Goal: Site broker configuration with TLS, per-client ACLs, namespace rules; UNS topic validation; Sparkplug translation.
  - Read first: `contracts/asyncapi/uns.asyncapi.yaml`
  - Scope (paths): `infra/broker/`, `src/cmms/signals/`
  - Requirements: `REQ-CMN-105`, `REQ-CMN-106`
  - Verification: ACL tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-003** Ingestion service and storage
  - Goal: Subscribe, validate quality/units, dedupe by source identity, late/out-of-order handling, partitioned time-series, rollups, retention, query API with decimation, storage adapter interface.
  - Read first: `docs/architecture/13-data-architecture.md`
  - Scope (paths): `src/cmms/signals/`
  - Requirements: `REQ-PLT-017`, `REQ-PLT-032`, `REQ-PLT-033`, `REQ-PLT-036`, `REQ-NFR-002`, `REQ-NFR-003`, `REQ-CMN-114`
  - Verification: load tests REQ-NFR-002/003
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-004** Signal catalog, binding, registries
  - Goal: Data source and sensor registries, tag browser, signal catalog, propose-review-activate bindings (bitemporal), manual/hybrid inputs, signal groups, snapshots handling, gateway fleet.
  - Read first: `docs/domain/D13-condition-monitoring-ot.md`
  - Scope (paths): `src/cmms/signals/`
  - Requirements: `REQ-CMN-001..008`, `REQ-CMN-107`
  - Verification: SCN-036
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-005** Signal intelligence pipeline
  - Goal: Validation and features, regimes, baselines, thresholds with persistence, state detection, health assessment, trend/time-to-threshold, advisory generation; per-class templates.
  - Read first: `docs/architecture/14-ot-integration-and-signal-intelligence.md`
  - Scope (paths): `src/cmms/conditions/`
  - Requirements: `REQ-CMN-010..013`, `REQ-CMN-108..110`
  - Verification: SCN-010
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-006** Events, incidents, assessment, alarm mirror
  - Goal: ConditionEvent lifecycle, incident grouping and suppression, inbox and assessment workflow, native alarm mirror (read-only), instrument-health events, demand integration, outcome capture.
  - Read first: `docs/domain/D13-condition-monitoring-ot.md`, `docs/domain/D05-work-demand.md`
  - Scope (paths): `src/cmms/conditions/`
  - Requirements: `REQ-CMN-020..025`, `REQ-CMN-111`, `REQ-DEM-009`, `REQ-PMP-017`, `REQ-REL-022`
  - Verification: SCN-008, SCN-009
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-007** PLC and machine state
  - Goal: PLC console data, fault-code library and mapping, counters and meters with rollover handling, meter publication to PM.
  - Read first: `docs/domain/D13-condition-monitoring-ot.md`
  - Scope (paths): `src/cmms/signals/`
  - Requirements: `REQ-CMN-030..032`
  - Verification: counter rollover tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-008** Models, shadow, governance
  - Goal: Model registry with governance fields, shadow mode, comparison dashboards, promotion workflow, temporal validation tooling, no-deployment rule for safety-critical use.
  - Read first: `docs/architecture/14-ot-integration-and-signal-intelligence.md`
  - Scope (paths): `src/cmms/conditions/models/`
  - Requirements: `REQ-CMN-040`, `REQ-CMN-041`, `REQ-CMN-044`, `REQ-CMN-112`
  - Verification: SCN-038
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-009** Asset Command Center and machine-tracking UI
  - Goal: Asset Command Center tabs, Signal Explorer, Plant Health Map (hierarchy and floor plan), registries, event inbox, OT data quality dashboard, top-bar OT badge; sensor calibration link to signal confidence.
  - Read first: `docs/ux/UX-03-asset-command-center.md`, `docs/domain/D13-condition-monitoring-ot.md`
  - Scope (paths): `apps/web/src/machines/`, `design/prototype/`
  - Requirements: `REQ-CMN-060..065`, `REQ-UXD-104`, `REQ-UXD-301..306`, `REQ-UXD-805`, `REQ-TWN-002`, `REQ-AST-028`, `REQ-QAL-013`, `REQ-KPI-011`
  - Verification: visual and accessibility tests; SCN-003 events portion
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S2-010** Evidence uploads and OT operations
  - Goal: Resumable browser evidence uploads with checksums, runbooks and game days for OT incidents, and load tests with ingestion. No native app encryption, device wipe, offline queue, or mobile synchronization is in scope.
  - Read first: `docs/architecture/20-observability-operations-sre.md`, `docs/architecture/17-security-architecture.md`
  - Scope (paths): `runtime/`, `docs/`, `tests/`
  - Requirements: `REQ-FLD-104`, `REQ-SEC-007`, `REQ-OPS-004`, `REQ-NFR-104`, `REQ-NFR-106`
  - Verification: checksum/resume integration tests and OT incident game-day report
  - Forbidden: adding a native mobile application or offline sync client; touching unrelated paths without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
