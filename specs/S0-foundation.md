# S0 — Foundation

> Requirement ranges below are **module ranges**: implement only the requirements tagged with this slice (`[P|S<n>|V]`); other IDs inside a range belong to later slices.

## Goal
A buildable, testable, observable skeleton with the platform kernel (tenancy, authorization, audit, idempotency), contract pipeline, design-token pipeline, plant simulator v0, and CI gates, so every later slice can be built by coding agents safely.

## Entry conditions
This repository at v0.1.0; OPEN-QUESTIONS reviewed; maintainers assigned.

## Gating scenarios
SCN-031 (plus all earlier slices' scenarios; absolute metrics in `evals/metrics.yaml` must hold).

## Tasks (Task Contracts)

Each task is a Task Contract: read the listed docs first, touch only the listed paths, satisfy the listed requirements, run the verification, and respect `AGENTS.md` hard rules.

- **TASK-S0-001** Repository scaffold and toolchain
  - Goal: Create the monorepo layout and make every `Makefile` target real: bootstrap, dev, lint, test, test-contract, eval, sim, spec-lint, sbom. Python (uv/pip-tools, ruff, mypy strict, pytest), Node (pnpm workspaces, eslint, tsc, vitest), pre-commit hooks.
  - Read first: `AGENTS.md`, `docs/architecture/11-architecture-overview.md`
  - Scope (paths): `src/cmms/`, `apps/`, `packages/`, `infra/`, `tests/`, `Makefile`
  - Requirements: `REQ-PLT-001`, `REQ-PLT-003`, `REQ-PLT-018`
  - Verification: make bootstrap lint test
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-002** Module skeletons and import boundaries
  - Goal: Create `src/cmms/<module>/` packages (api, domain, service, repo, events) for all modules in architecture 11 with README ownership notes; configure import-linter contracts for the dependency rules.
  - Read first: `docs/architecture/11-architecture-overview.md`
  - Scope (paths): `src/cmms/*`, `pyproject.toml`
  - Requirements: `REQ-PLT-010`
  - Verification: import-linter fails on a deliberate violation test
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-003** Contract pipeline
  - Goal: Lint OpenAPI (Spectral) and AsyncAPI, generate Python server stubs and TypeScript client SDK, run schema-based contract tests (Schemathesis), validate JSON Schemas and event payloads.
  - Read first: `contracts/openapi/openapi.yaml`, `contracts/asyncapi/`, `contracts/jsonschema/`
  - Scope (paths): `packages/api-client/`, `tests/contract/`, `tools/`
  - Requirements: `REQ-PLT-011`
  - Verification: make lint test-contract
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-004** Entity identity and base types
  - Goal: UUIDv7 generation, base entity classes, units registry skeleton, quantity type, error taxonomy, shared kernel package.
  - Read first: `docs/architecture/12-domain-model.md`
  - Scope (paths): `src/cmms/platform/kernel/`
  - Requirements: `REQ-PLT-020`
  - Verification: unit tests for id ordering and uniqueness
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-005** Tenancy, RLS, and tenant context
  - Goal: Implement tenant/organization/site tables from `contracts/sql/0001_core.sql` via Alembic, tenant context middleware for requests, jobs, and agent runs, RLS policies, and an automatic cross-tenant test generator over all tenant-scoped tables.
  - Read first: `docs/architecture/13-data-architecture.md`, `contracts/sql/0001_core.sql`
  - Scope (paths): `src/cmms/platform/tenancy/`, `alembic/`, `tests/integration/`
  - Requirements: `REQ-PLT-030`, `REQ-PLT-100`, `REQ-SEC-003`
  - Verification: cross-tenant tests green; CI fails if a tenant table lacks RLS
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-006** Authorization skeleton
  - Goal: Permission registry, `x-permissions` extraction from OpenAPI, request-time checks, CI check that fails when an endpoint lacks declared permissions.
  - Read first: `docs/architecture/17-security-architecture.md`
  - Scope (paths): `src/cmms/platform/authz/`, `tools/`
  - Requirements: `REQ-SEC-001`
  - Verification: CI fails on undeclared endpoint test
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-007** Audit event hash chain and verifier
  - Goal: Append-only audit with per-tenant sequence, hash chain, immutability trigger, verifier job, signed digest export stub.
  - Read first: `docs/architecture/13-data-architecture.md`, `evals/scenarios/security-safety.yaml`
  - Scope (paths): `src/cmms/platform/audit/`
  - Requirements: `REQ-PLT-031`
  - Verification: SCN-031 passes
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-008** Idempotency, ETag, problem details, trace propagation
  - Goal: Idempotency-Key middleware with request hashing and response replay, ETag/If-Match, RFC 9457 errors with codes, trace id propagation into logs and audit.
  - Read first: `docs/architecture/11-architecture-overview.md`
  - Scope (paths): `src/cmms/platform/http/`
  - Requirements: `REQ-PLT-012`, `REQ-PLT-013`, `REQ-PLT-014`, `REQ-PLT-016`
  - Verification: replay and conflict tests
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-009** Internationalization scaffold
  - Goal: ICU message catalogs for en, zh-Hans, ar; key extraction; CI checks for missing/unused keys and placeholder mismatches; locale negotiation.
  - Read first: `docs/architecture/22-i18n-l10n.md`
  - Scope (paths): `packages/i18n/`, `tools/`
  - Requirements: `REQ-I18-001`
  - Verification: CI fails when a key is missing in a locale
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-010** Design tokens pipeline
  - Goal: Single JSON token source generating CSS variables and browser theme tokens from `docs/ux/UX-05-design-system.md`; native platform token outputs are excluded from the browser-only product build.
  - Read first: `docs/ux/UX-05-design-system.md`
  - Scope (paths): `packages/design-tokens/`, `design/`
  - Requirements: `REQ-UXD-501`, `REQ-UXD-801`, `REQ-UXD-802`
  - Verification: token build reproducible; snapshot test
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-011** Observability baseline
  - Goal: OpenTelemetry SDK and collector wiring for API, workers, and later agents; structured logs with redaction; trace id in logs.
  - Read first: `docs/architecture/20-observability-operations-sre.md`
  - Scope (paths): `src/cmms/platform/telemetry/`, `infra/otel/`
  - Requirements: `REQ-OPS-001`
  - Verification: trace visible end to end in dev stack
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-012** Plant simulator v0 and replay harness
  - Goal: Implement the simulator per `simulator/README.md`: OPC UA server, Modbus, MQTT/Sparkplug publisher, scenario scripting with seeds, control API, ground-truth channel, write-attempt probe.
  - Read first: `simulator/README.md`, `docs/architecture/14-ot-integration-and-signal-intelligence.md`
  - Scope (paths): `simulator/`
  - Requirements: `REQ-CMN-120`
  - Verification: `make sim` runs all listed scenarios deterministically in CI
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-013** CI gates, SBOM, and license policy
  - Goal: GitHub Actions: lint, type, unit, contract, spec-lint, coverage; CycloneDX SBOM; license allow-list gate; secret scanning; CodeQL; OpenSSF Scorecard; signed provenance for releases.
  - Read first: `docs/architecture/24-licensing-and-dependencies.md`, `docs/architecture/17-security-architecture.md`
  - Scope (paths): `.github/workflows/`, `tools/`
  - Requirements: `REQ-NFR-101`, `REQ-SEC-005`, `REQ-PLT-040`, `REQ-PLT-041`, `REQ-PLT-042`
  - Verification: a deliberate GPL dependency fails CI
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

- **TASK-S0-014** Slice governance and coverage reporting
  - Goal: Ensure `make coverage` reports requirement verification by slice and enforces targets from architecture 23; publish slice gate checklists.
  - Read first: `docs/architecture/26-roadmap-slices.md`, `docs/architecture/23-testing-verification-evaluation.md`
  - Scope (paths): `tools/spec_lint.py`, `.github/`
  - Requirements: `REQ-PLT-050`, `REQ-PLT-051`
  - Verification: coverage target check in CI
  - Forbidden: touching paths outside scope without an OPEN-QUESTION; weakening tests; breaking `AGENTS.md` hard rules.

## Exit gate checklist
- [ ] All tasks merged; all requirements tagged for this slice have automated verification or an approved inspection/demonstration record.
- [ ] `make lint test test-contract eval spec-lint sbom` green; gating scenarios pass; absolute eval metrics are zero-violation.
- [ ] Accessibility, RTL/LTR visual, performance, and security checks for new UI and APIs pass.
- [ ] Documentation, contracts, ADRs, risk register, and OPEN-QUESTIONS updated; changelog entry written.
- [ ] Pilot or demonstration with representative users completed for user-facing slices; findings triaged.
