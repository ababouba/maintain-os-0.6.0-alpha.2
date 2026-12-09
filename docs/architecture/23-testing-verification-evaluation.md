# 23 — Testing, Verification, and Evaluation Strategy

## 1. Pyramid and gates
Unit (domain logic, state machines, rules); property-based tests (scheduling, units, idempotency); integration with testcontainers (Postgres, broker) for the production profile; contract tests (OpenAPI via schema-based fuzzing; AsyncAPI payload validation); browser end-to-end (Playwright) with axe accessibility checks and RTL/LTR visual regression; responsive viewport, keyboard-only, session-revocation, optimistic-concurrency and idempotency-replay tests; load tests (ingestion and API); security tests (SAST, dependency, container, secrets, DAST, tenant isolation, injection suites); mutation testing for state machines and policy engine; chaos and fault-injection for adapters and queues; **OT replay tests** against the simulator; **agent evals** (section 3). Native-app and offline-sync test suites are not part of the browser-only product scope proposed in ADR-0027.

## 2. Verification methods
`T` test, `A` analysis, `I` inspection, `D` demonstration, as tagged on each requirement. `make coverage` reports requirement-to-scenario/test coverage; targets rise by slice: S1 60% of P0/P1 verified by automated tests, S3 80%, S5 90%, 1.0 100% of P0 and P1.

## 3. Agent and model evaluation
- **Golden scenarios** `SCN-nnn` in `evals/scenarios/*.yaml`: input fixtures (events, WOs, documents), expected properties (must/must-not), rubric, tools expected, policy outcome, locale variants, linked `REQ-*`.
- **Layers**: unit prompts (extraction, classification), trajectory (tool order and arguments), end-to-end graph runs, adversarial (prompt injection, tool misuse, poisoned memory, privilege escalation), multilingual, cost/latency.
- **Metrics** in `evals/metrics.yaml`: task success, groundedness (every claim traceable to evidence), citation accuracy, calibration of confidence, refusal/abstention correctness, tool-argument validity, policy-violation count (must be 0), cost, latency.
- **Release rule**: zero regression on safety and policy scenarios; thresholds per agent; eval results are attached to PRs touching prompts, models, policies, or graphs.
- **Shadow and online**: shadow comparison before activation; online acceptance and edit-distance dashboards; human review sampling.
- **Domain benchmark**: adapt AssetOpsBench-style scenarios to our schema as an external sanity check [VERIFIED-2026-12 existence].

## 4. Source reference test sets
The seven worked examples in the source reference (§31) are converted into end-to-end scenarios `SCN-001..SCN-007`: corrective repair, preventive maintenance, condition alert to work, calibration with nonconformance, repairable motor loop, engineering modification, and the emergency work path. Business rules in §22 map to requirements and property tests.

## 5. Requirements
- **REQ-NFR-101** [P0|S0|T] CI shall run lint, type checks, unit, contract, and spec-lint on every PR; failing gates block merge and are never bypassed (CON-083).
- **REQ-NFR-102** [P0|S3|T] Eval scenarios linked to requirements shall run in CI; policy and safety scenario regressions block merge.
- **REQ-NFR-103** [P1|S1|T] Accessibility and RTL/LTR visual checks shall run for every UI PR.
- **REQ-NFR-104** [P1|S2|T] OT replay tests shall run against the simulator for each scenario in `simulator/README.md`.
- **REQ-NFR-105** [P1|S1|T] Mutation testing shall cover state machines and the policy engine with a minimum score [ASSUME: 80%].
- **REQ-NFR-106** [P1|S2|T] Load tests shall verify REQ-NFR-001..003 on reference hardware before each slice gate.
