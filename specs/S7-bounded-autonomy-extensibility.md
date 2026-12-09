# S7 — Bounded Autonomy, Extensibility, 1.0 Hardening

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
Evidence-based L3 for approved action classes, integrity profile, plugin registry, standards-based exports, external agent access, upgrade/LTS readiness, and external security review.

## Entry conditions
S6 exit gate passed; 30 days of shadow-to-L3 evidence per candidate class.

## Gating scenarios
SCN-016 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S7-001** Bounded autonomy rollout
  - Goal: Enable L3 only for classes meeting evidence thresholds with canary and rollback; monitoring and alerts.
  - Read first: `agents/autonomy-matrix.yaml`, `docs/architecture/15-agent-architecture.md`
  - Scope (paths): `src/cmms/agents/`, `agents/`
  - Requirements: `REQ-AGT-117`
  - Verification: evidence report; SCN-016
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S7-002** Integrity and regulated profiles
  - Goal: RBI registry, TML and corrosion trends, risk-based planning, statutory calendar, overlay profiles.
  - Read first: `docs/domain/D22-inspection-integrity-regulated.md`
  - Scope (paths): `src/cmms/integrity/`
  - Requirements: `REQ-RBI-001..006`
  - Verification: profile tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S7-003** Extensibility and standards exports
  - Goal: Plugin registry with signing and allow-lists; MIMOSA CCOM/OSA-CBM-aligned export/import mapping; read-only OPC UA information-model exposure; MCP exposure for approved external agents; A2A evaluation ADR; twin export and what-if hooks, optional 3D viewer plugin.
  - Read first: `docs/domain/D25-extensibility.md`, `docs/domain/D23-digital-twin-spatial.md`
  - Scope (paths): `src/cmms/extensions/`, `src/cmms/twin/`
  - Requirements: `REQ-EXT-004`, `REQ-EXT-007..010`, `REQ-TWN-005..007`
  - Verification: conformance and security tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
