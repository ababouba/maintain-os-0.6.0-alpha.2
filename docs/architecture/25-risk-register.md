# 25 — Risk Register

Likelihood/impact are assessed during S0 triage. Each risk has an owner assigned in GOVERNANCE.

- **RISK-01** Poor work-order and failure-code data quality limits agent value. Mitigate: capture-time validation, AGT-07, controlled vocabularies, data-quality KPIs, pilot data audit (S1).
- **RISK-02** Alert fatigue and loss of trust. Mitigate: budgets, flood grouping, expected-response rule, shadow before activation (REQ-COL-010, REQ-CMN-111).
- **RISK-03** Scope explosion ("everything for everyone"). Mitigate: vertical slices with gates, capability tiers, P-tags, WIP limits.
- **RISK-04** OT cybersecurity incident or accidental write. Mitigate: four-layer read-only, DMZ, runtime guard, security reviews (CON-001).
- **RISK-05** LLM cost and latency on event streams. Mitigate: events not streams, small-model routing, batching, budgets (REQ-AGT-016, REQ-NFR-014).
- **RISK-06** Multilingual quality gaps in technical terminology. Mitigate: glossaries, native review, locale evals (REQ-I18-006).
- **RISK-07** UI craft versus mature competitors. Mitigate: design system, usability tests with technicians each slice, clear browser workspaces and responsive web layouts.
- **RISK-08** Open-source sustainability. Mitigate: governance, modular contribution paths, clear slices, funding options evaluated by 1.0.
- **RISK-09** Liability for erroneous recommendations. Mitigate: advisory positioning, evidence and uncertainty display, human approval, audit, terms and disclaimers, safety classes capped at L2.
- **RISK-10** Single model vendor dependence or model drift. Mitigate: gateway abstraction, pinning, eval-gated swaps, on-prem option.
- **RISK-11** Prediction overpromise (RUL) without data. Mitigate: shadow mode, temporal validation, labeled research-grade, no safety use without validation (REQ-CMN-112).
- **RISK-12** Memory poisoning or prompt injection leading to harmful actions. Mitigate: CON-014, quarantine, policy gate, injection suites (REQ-SEC-008).
- **RISK-13** Offline requirement conflict with browser-only scope. Mitigate: resolve CON-062 through governance; until then keep offline capability explicitly unimplemented and retain server-side gates and version-conflict tests (REQ-FLD-102).
- **RISK-14** ERP integration variability. Mitigate: canonical contract, adapter tests, reconciliation, partner program.
- **RISK-15** License contamination of dependencies. Mitigate: SBOM gate, allow-lists, optional external services only.
- **RISK-16** Coding-agent errors compound (spec drift, weakened tests). Mitigate: AGENTS.md rules, spec-lint, small PRs, gates, human review of contracts and constitution.
- **RISK-17** Time-series scale beyond Postgres comfort. Mitigate: partitioning, rollups, adapter interface, load tests, OQ-04.
- **RISK-18** Regulatory change (AI, data protection, OT). Mitigate: compliance watch, configurable policies, data residency controls.
