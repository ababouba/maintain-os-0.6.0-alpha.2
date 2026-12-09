# Repository audit — specification and executable vertical slice

Audit basis: the uploaded specification package, the uploaded `Maintain OS` S0–S3 application archive, and checks run while assembling this GitHub-ready tree on 2026-12-07.

## 1. What is present

| Area | State in this repository |
|---|---|
| Product definition and architecture | Detailed specification across `docs/`, `contracts/`, `agents/`, `evals/`, and `specs/S0`–`S7` |
| S0/S1 CMMS runtime | Partial working vertical slice: assets, work requests, work orders, PM plans, stock, audit, jobs, settings, localization |
| S2 OT runtime | Sample signal ingestion and condition-event flows; OT write-attempt route refuses and audits; no live PLC/SCADA connector |
| S3 agent runtime | MCP-style governed tool gateway and three deterministic agents/rule flows (triage, diagnosis, concierge); human proposal approval |
| S4–S7 runtime | Specification and contracts only; not represented as completed runtime features |
| ERP | Architecture and contracts/specification only; no production ERP adapter or finance posting integration |
| Digital twin | Domain specification/readiness only; no spatial twin runtime in this web application |
| LLMs | No LLM provider configured; current agent logic is deterministic, not generative AI |
| License | Apache License 2.0 text and NOTICE included; third-party dependency notices still require generation/review before binary redistribution |

## 2. Important deviations and release limits

1. The executable vertical slice uses Next.js App Router, TypeScript, and Drizzle ORM. The normative ADR set describes Python/FastAPI plus a separate React client. This mismatch is explicitly recorded in [ADR-0025](../adr/ADR-0025-web-runtime-vertical-slice.md); it must be resolved before calling the runtime architecture final.
2. Tenant scoping is applied in application queries; PostgreSQL Row-Level Security is not implemented in this web runtime.
3. Identity is a local demo user switcher. It is not OIDC, production authentication, or safe for exposure to an untrusted network.
4. The agent layer currently uses deterministic rule logic. LangGraph, MCP server process, model gateway, RAG, LLM provider routing, and agent evaluations are not wired into this runtime.
5. The web runtime is a development/demo vertical slice, not a production-hardened CMMS and not a complete ERP.
6. The uploaded application archive did not include a package lockfile or automated application tests; this repository adds an initial Vitest suite for UUIDv7, work-order transitions and autonomy defaults. A local dependency installation was attempted during assembly but npm registry resolution failed (`EAI_AGAIN`), so the suite and a full Next.js build/typecheck were **not verified in this environment**.
7. The specification linter validates specification consistency. It does not prove that the application implements the requirements.

## 3. Verification performed during assembly

| Check | Result |
|---|---|
| Specification lint (`python tools/spec_lint.py`) | 0 errors; 1 informational warning about golden-scenario coverage (77/471 P0/P1 requirements). `--coverage` also completed with 0 errors and reported 600 requirements across S0–S7. |
| Locale catalog consistency | Passed: 279 keys across 3 locale catalogs |
| TypeScript syntax parsing | 72 TypeScript/TSX files parsed; 0 syntax errors. This is not a semantic typecheck. |
| Repository JSON/YAML configuration parsing | Package/TypeScript JSON and Docker/GitHub YAML files parsed successfully. |
| Application install/build/typecheck | Not verified here because npm registry DNS resolution failed |
| PostgreSQL integration / RLS tests | Not executed against the web runtime in this environment; RLS is not implemented in the web runtime |
| Production security review | Not performed; demo identity and missing RLS explicitly block production claims |

## 4. Next engineering gates

1. Choose and record the canonical backend runtime: FastAPI/SQLAlchemy as in the core ADRs, or a formally adopted Next.js/Drizzle modular monolith.
2. Replace demo identity with OIDC and enforce tenant isolation with PostgreSQL RLS and automated cross-tenant tests.
3. Add application unit, integration, API contract, security, and browser tests; make CI require all of them.
4. Implement S4 operations depth and then S5 ERP adapters with idempotent delivery, reconciliation, ledger, mapping, and a mock ERP before any live finance posting.
5. Integrate LangGraph and an explicitly configured model gateway only behind the existing deterministic policy/tool boundary; retain human approval for high-risk actions.
6. Implement S6 digital-twin bindings and S7 bounded autonomy only after telemetry, evaluations, rollback, and operational evidence exist.
7. Conduct domain reviews with maintenance/reliability, OT cybersecurity, EHS, ERP finance, and security practitioners before pilot use.
