# AGENTS.md — contributor and coding-agent entry point

Build **Agentic CMMS / Maintain OS** as a safety-conscious CMMS foundation with a governed agent layer. This repository combines a detailed S0–S7 target specification, a default local Python/SQLite runtime, and a retained Next.js reference vertical slice. Never describe specified work as implemented work.

## 1. Read order

1. This file and `docs/02-constitution.md`.
2. The relevant `specs/S<n>-*.md` task contract.
3. Only the cited `docs/domain/`, `docs/architecture/`, and `docs/ux/` files.
4. Related contracts under `contracts/` and agent policy under `agents/`.
5. For the default runtime, inspect `runtime/README.md`, `runtime/maintain_os/`, and `runtime/tests/`.
6. For the optional legacy web slice, inspect `apps/web/README.md` and its server/routes/pages.
7. For unfamiliar terms, use `docs/03-glossary.md`.

## 2. Runtime profiles and architecture decisions

- **Default local application:** Python 3.10+ standard library HTTP runtime, SQLite, browser UI under `runtime/maintain_os/`. Start with `make dev`; no Docker, PostgreSQL, npm or third-party Python package is required.
- **SQLite is local-only:** single-node demo/evaluation profile, not the production database decision. It does not provide database RLS, multi-node HA, production migration operations or industrial historian throughput. Queries are tenant-scoped in application services and tests.
- **Optional reference app:** `apps/web/` contains the earlier Next.js/TypeScript/Drizzle/PostgreSQL vertical slice. It is not the default app and is not covered by `make dev` or the Python runtime tests.
- ADR-0025 documents the original Next.js reference slice. ADR-0026 explicitly authorizes the separate SQLite local profile and retains PostgreSQL as the intended production direction. Do not create additional competing backends without a new ADR.
- Current local agents are deterministic rules; no LLM provider, LangGraph, MCP server, RAG or production evaluation harness is configured.

## 3. Non-negotiable rules

1. **OT is read-only.** Never add OPC UA, Modbus, MQTT or other command/write paths to field-control systems. Keep refusal and audit behavior covered by tests.
2. **Not an SIS.** The product must never replace, acknowledge, suppress or modify native SCADA/DCS alarms, interlocks or protections. Preserve the visible warning.
3. **Deterministic decisions stay in code.** LLM output must not determine work-order state, PM due dates, inventory arithmetic, permit issuance, authorization or financial posting.
4. **No raw time-series to LLMs.** Agents may receive events, aggregates, features and references only.
5. **Agents do not touch databases or external systems directly.** They act through a governed tool gateway with permission parity, risk classification, idempotency and audit.
6. **Humans approve consequential operations.** Do not raise autonomy levels or bypass proposal decisions without evidence and an approved ADR.
7. **Audit every mutation.** Preserve actor attribution, trace IDs, idempotency and replayable evidence.
8. **Safety content is controlled.** LOTO, stop-work and permit conditions must come from approved deterministic templates, never free-form model generation.
9. **No secrets or customer data in source control.** Use environment variables and secret stores.
10. **Check dependency licenses** before adding packages; do not bundle AGPL/GPL/BSL/SSPL/proprietary components without an approved decision.
11. **Never weaken or remove tests** to obtain a green build. If the specification is incomplete, record an OPEN-QUESTION.

## 4. Commands

From the repository root:

```bash
make bootstrap
make dev
make check
make lint test test-contract eval spec-lint coverage sbom
```

The default path is local Python + SQLite. `make web-*` and root Compose files are retained only for the optional legacy Next.js reference app. Do not use the web `db:push` command as a production migration strategy.

## 5. Task protocol

1. State the `REQ-*` IDs and task IDs addressed.
2. Keep the change within one slice and a small PR.
3. Update contracts before implementation when an interface changes.
4. Add tests for behavior and negative safety cases.
5. Preserve EN / Simplified Chinese / Arabic parity and RTL correctness.
6. Update `docs/implementation-status.md`, ADRs and audit evidence when runtime scope changes.
7. Run applicable commands and include exact results in the PR.

## 6. Do not claim

- The current product client is browser-only. Do not add a native Android/iOS or React Native/Expo application without approved ADR and governance resolution. Do not claim offline field capability, ERP connectivity, financial posting, live OT connectivity, LangGraph, LLM-based multi-agent intelligence, RLS, OIDC or production readiness unless those behaviors exist in code and have automated evidence.
- Do not call the S0–S7 specification a completed implementation.
- Passing local unit/HTTP tests does not certify safety, plant suitability, cybersecurity or regulatory compliance.
