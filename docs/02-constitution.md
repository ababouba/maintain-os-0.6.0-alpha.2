# 02 — Constitution (Non-Negotiable Rules)

Every PR is checked against this file. Coding agents MUST NOT modify it. Changes require ADR plus governance approval (`GOVERNANCE.md`).

## Operational technology and safety
- **CON-001** The system MUST NOT write to OT. No OPC UA Write/Call-with-side-effects, no Modbus write functions, no publish to OT command topics, no vendor-driver writes. OT-facing code paths are read/subscribe only and are covered by an automated egress test and network policy. [PRAC; IEC 62443 zoning]
- **CON-002** Deterministic decisions MUST be made by deterministic code: work-order state transitions, PM due-date computation, inventory reorder policy, permit and isolation gates, authorization, financial posting, SoD checks.
- **CON-003** Raw high-frequency or bulk time-series MUST NOT be sent to an LLM. Agents receive events, derived features, summaries, and references. [RES: PdM review evidence in docs/architecture/14]
- **CON-004** The system is advisory with respect to process safety. It MUST display that it is not a safety instrumented system and MUST NOT suppress, acknowledge, or alter native SCADA/DCS alarms.
- **CON-005** ERP owns financial truth; the CMMS owns maintenance execution. No financial posting occurs without deterministic validation and, per policy, human approval (REQ-ERP-*).

## Agents and autonomy
- **CON-010** Agents MUST act only through the MCP tool gateway. No direct database, filesystem, shell, or network access from agent code paths that handle tenant data.
- **CON-011** Autonomy is a matrix of agent × action class × asset criticality × risk. Defaults: informational L1, drafts L2. L3 only for low-risk, reversible, non-safety classes with evidence. Safety-critical classes MUST NOT exceed L2.
- **CON-012** Learning is split into **proposal** and **promotion**. Agents may propose changes to prompts, playbooks, thresholds, or memory entries; only a governed pipeline with human approval promotes them (canary, rollback).
- **CON-013** Each agent has its own identity with least-privilege scopes; delegated actions carry the human delegator.
- **CON-014** All retrieved, ingested, or user-provided content (documents, work-order text, sensor labels, emails) is untrusted data, never instructions. Prompt-injection defenses and output validation are mandatory. [VERIFIED-2026-12: OWASP Top 10 for Agentic Applications]
- **CON-015** Humans can pause or revoke any agent, delegation, or autonomy level instantly (kill switch), and the system MUST fail safe (to L0/L1).
- **CON-016** Raising autonomy requires: passing evals, shadow-mode evidence, an ADR or recorded approval, and a rollback plan.

## Audit, attribution, replay
- **CON-020** Every mutation records actor, on-behalf-of, delegation id, agent version, trace id, reason, and before/after.
- **CON-021** Audit records are append-only and tamper-evident (hash chain; periodic anchoring).
- **CON-022** Mutating API calls and tools are idempotent (idempotency keys).
- **CON-023** Agent runs are checkpointed and replayable for audit.
- **CON-024** Every proposal carries evidence, confidence, uncertainty, alternatives, and the policy decision that routed it.

## Safety-critical content and permits
- **CON-030** Safety-critical text (LOTO steps, permit conditions, stop-work messages, hazard warnings) MUST come from approved, versioned templates in all supported languages. LLMs MUST NOT generate or translate it.
- **CON-031** Where a permit or isolation is required, work MUST NOT start without a valid, deterministic gate check.

## Data, security, privacy, sovereignty
- **CON-040** No secrets in source control, logs, prompts, or traces.
- **CON-041** Tenant isolation is enforced in the database (row-level security) and tested. PII is minimized and purpose-limited.
- **CON-042** Self-hosting and on-premises operation are first-class. No feature may require a specific cloud or model vendor. External LLM use is opt-in per tenant with data-classification controls.
- **CON-043** Data classification (public, internal, confidential, OT-sensitive) governs what may reach external models or leave the site.

## Licensing and provenance
- **CON-050** Project code is Apache-2.0. Bundled dependencies MUST be permissive or weak-copyleft used unmodified; AGPL, GPL, SSPL, BSL, TSL, FSL and proprietary code MUST NOT be bundled (optional external services allowed and documented).
- **CON-051** Do not reproduce copyrighted standards text. Cite by identifier and clause title; paraphrase.
- **CON-052** SBOM (CycloneDX) and build provenance accompany every release.

## Product quality
- **CON-060** Every user-visible string is localized for `en`, `zh-Hans`, `ar` with RTL support; no hard-coded text.
- **CON-061** WCAG 2.2 AA conformance for web; equivalent accessibility practices for mobile.
- **CON-062** Field workflows work offline with deterministic conflict handling.
- **CON-070** Evidence integrity: no fabricated facts, numbers, or sources in docs, UI copy, or agent output; label evidence and uncertainty.
- **CON-071** Data quality is a product feature: controlled vocabularies (failure, cause, remedy), units, and validation at capture.
- **CON-072** Alert discipline: each outbound notification needs an expected response; per-recipient budgets; flood suppression. [STD: ISA-18.2 / EEMUA 191 principles]
- **CON-073** Time: store UTC with timezone context; bitemporal (valid time and transaction time) where history matters.
- **CON-074** Units: every measurement carries an explicit unit; SI internally; conversions are deterministic.

## Engineering discipline
- **CON-080** Start as a modular monolith with enforced boundaries; extract services only by ADR with evidence.
- **CON-081** Contract-first: OpenAPI, AsyncAPI, JSON Schema precede implementation.
- **CON-082** Observability is mandatory: traces, metrics, logs, audit; agent runs traced end to end.
- **CON-083** Quality gates (lint, types, tests, contract tests, evals, SBOM, license, security scans) are never bypassed.
