# 21 — Non-Functional Requirements

| ID | Quality | Requirement |
|---|---|---|
- **REQ-NFR-001** [P1|S1|T] Core screens shall respond with p95 interaction latency under 300 ms at 500 concurrent users and 5 million work-order rows on reference hardware.
- **REQ-NFR-002** [P1|S2|T] Ingestion shall sustain at least 50,000 samples per second per node (batched) and 5,000 signals at 1 Hz per gateway without loss, with p99 lag under 10 s.
- **REQ-NFR-003** [P1|S2|T] The time-series store shall serve a 7-day, 1-minute-rollup chart for any signal in under 500 ms (p95) and a 1-hour raw view in under 1 s.
- **REQ-NFR-004** [P1|S1|T] The system shall support at least 100 sites and 1 million assets per tenant with hierarchy navigation latency under 300 ms.
- **REQ-NFR-005** [P1|S1|T] Availability 99.9% monthly (T2); planned maintenance windows excluded and announced.
- **REQ-NFR-006** [P1|S1|T] RPO 5 minutes and RTO 1 hour for T2, verified by restore drills.
- **REQ-NFR-007** [P1|S1|T] Horizontal scaling of stateless processes; Postgres vertical scaling with documented read-replica and partitioning strategy.
- **REQ-NFR-008** [P1|S1|T] Browser workspace first meaningful render under the agreed SLO; lists remain responsive at 1,000 rows.
- **REQ-NFR-009** [P1|S3|T] Chat time to first token p95 under 3 s; tool-call round trip p95 under 800 ms excluding model time.
- **REQ-NFR-010** [P1|S1|T] Accessibility: WCAG 2.2 AA automated and manual audits pass for core flows (CON-061).
- **REQ-NFR-011** [P1|S1|T] Browser support: current and previous major versions of Chromium, Firefox, and Safari; responsive layouts shall support workstation, tablet, and phone-sized browser viewports.
- **REQ-NFR-012** [P2|S2|T] Energy and resource efficiency: edge gateway runs on 2 CPU cores and 1 GB RAM for the reference signal load.
- **REQ-NFR-013** [P1|S1|T] Data durability: no acknowledged write is lost on single-node failure (synchronous commit settings documented).
- **REQ-NFR-014** [P2|S3|T] Cost: agent cost per resolved event and per active user per month shall be measured and capped by tenant budgets.
- **REQ-NFR-015** [P2|S1|A] Maintainability: modules meet complexity and coverage thresholds defined in CI (mypy strict; coverage at least 80% on domain logic; mutation testing on state machines and policy engine).
