# S3 — Agents, Chat, Proposals

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
Governed agents with a tool gateway, policy engine, evals, proposals, RAG with citations, and the always-visible chat dock fused with the workspace.

## Entry conditions
S2 exit gate passed; OQ-05 resolved or defaulted by ADR.

## Gating scenarios
SCN-003, SCN-012, SCN-013, SCN-014, SCN-016, SCN-017, SCN-021, SCN-022, SCN-028, SCN-032, SCN-035, SCN-040 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S3-001** MCP tool gateway and policy engine
  - Goal: Implement the gateway from `contracts/mcp/tools.yaml`: auth, scopes, risk classes, dry-run, idempotency, rate limits, budgets, output validation, classification filter, audit; policy engine with autonomy matrix, delegations (basic), kill switch, deny-by-default.
  - Read first: `docs/architecture/15-agent-architecture.md`, `contracts/mcp/tools.yaml`, `agents/autonomy-matrix.yaml`
  - Scope (paths): `src/cmms/gateway/`
  - Requirements: `REQ-AGT-001..004`, `REQ-AGT-010`, `REQ-AGT-018`, `REQ-PLT-004`
  - Verification: SCN-013, SCN-016
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-002** Model gateway
  - Goal: Provider abstraction, routing by task and classification, budgets, fallbacks, pinning, model registry with licenses, caching where safe.
  - Read first: `docs/architecture/15-agent-architecture.md`
  - Scope (paths): `src/cmms/agents/models/`
  - Requirements: `REQ-AGT-011`, `REQ-AGT-114`, `REQ-PLT-043`
  - Verification: routing and budget tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-003** Graph runtime and context builder
  - Goal: LangGraph runtime with Postgres checkpointer, interrupts, tracing, replay; deterministic context builder with token budgets; per-run budgets and circuit breakers; memory with provenance and quarantine.
  - Read first: `docs/architecture/15-agent-architecture.md`
  - Scope (paths): `src/cmms/agents/runtime/`
  - Requirements: `REQ-AGT-005..008`, `REQ-AGT-015`, `REQ-AGT-016`
  - Verification: replay test; budget breaker test
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-004** Specialist graphs: triage, diagnosis
  - Goal: Implement AGT-01 and AGT-02 graphs and prompts; proposal builder; feedback capture; shadow mode wiring.
  - Read first: `agents/cards/agt-01-triage.agent.yaml`, `agents/cards/agt-02-diagnosis.agent.yaml`
  - Scope (paths): `src/cmms/agents/graphs/`
  - Requirements: `REQ-AGT-019`, `REQ-DEM-010`, `REQ-DGM-013`
  - Verification: SCN-003, SCN-021, SCN-022
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-005** Concierge and typed cards
  - Goal: AGT-13 graph; AG-UI streaming endpoint; typed component payload validation; navigation actions; confirmation and dry-run flows.
  - Read first: `docs/ux/UX-02-workspace-and-agent-fusion.md`, `docs/ux/UX-07-agent-ui-component-registry.md`
  - Scope (paths): `src/cmms/agents/graphs/concierge/`, `apps/web/src/agent-dock/`
  - Requirements: `REQ-UXD-002`, `REQ-UXD-003`, `REQ-UXD-201..205`, `REQ-UXD-207..209`, `REQ-UXD-701..704`, `REQ-COL-002`
  - Verification: SCN-035, SCN-040
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-006** Knowledge and RAG
  - Goal: Ingestion pipeline (OCR, chunking, multilingual embeddings, classification inheritance), retrieval with citations and revision awareness, outdated detection, retrieval evals per locale; AGT-11.
  - Read first: `docs/domain/D18-documents-knowledge.md`
  - Scope (paths): `src/cmms/knowledge/rag/`
  - Requirements: `REQ-DOC-004..006`, `REQ-DOC-011`, `REQ-PLT-034`
  - Verification: SCN-032
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-007** Agent Hub UI
  - Goal: Proposals inbox, run console and replay, policy simulator (basic), eval dashboards, memory browser, model/prompt registries, budgets and kill switch UI, transparency page.
  - Read first: `docs/domain/D19-agents-domain.md`
  - Scope (paths): `apps/web/src/agents/`
  - Requirements: `REQ-AGT-101..108`, `REQ-AGT-110..115`, `REQ-UXD-506`
  - Verification: accessibility and kill switch tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-008** Evals harness and security suites
  - Goal: Run `evals/` scenarios in CI; injection, tool-misuse, privilege, and memory-poisoning suites; locale evals; thresholds per `evals/metrics.yaml`.
  - Read first: `docs/architecture/23-testing-verification-evaluation.md`, `evals/`
  - Scope (paths): `tests/eval/`
  - Requirements: `REQ-NFR-102`, `REQ-SEC-008`, `REQ-AGT-013`, `REQ-I18-006`, `REQ-KPI-012`, `REQ-NFR-009`, `REQ-NFR-014`, `REQ-OPS-006`
  - Verification: SCN-012, SCN-014 and absolute metrics = 0
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S3-009** Safety, drafting, and browser integration
  - Goal: Enforce approved safety templates in agent outputs (CON-030), create draft work orders through a human approval chain, and present agent assistance in the current browser workspace. Agent chat is online and browser-based; no native client, device queue, offline replay, or mobile synchronization service is part of this task.
  - Read first: `docs/architecture/15-agent-architecture.md`, `docs/domain/D08-web-field-execution.md`, `docs/adr/ADR-0027-browser-only-client-scope.md`
  - Scope (paths): `runtime/maintain_os/`, `apps/web/`, `docs/`
  - Requirements: `REQ-AGT-012`, `REQ-WOR-023`, `REQ-FLD-014`, `REQ-FLD-106`, `REQ-COL-016`
  - Verification: SCN-017; safety-template and proposal-approval tests in the browser/API runtime.
  - Forbidden: adding a native mobile application, offline client queue, device synchronization protocol, or direct agent execution of controlled work; touching unrelated paths without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
