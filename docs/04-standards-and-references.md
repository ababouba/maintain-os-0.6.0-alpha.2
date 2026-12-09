# 04 — Standards and References Map

**Rule (CON-051):** cite by identifier and clause title; do not copy standard text. "Status" records how this project treated each reference. Editions are indicative; confirm the edition in force before claiming conformance.

| Area | Reference | Used for | Status |
|---|---|---|---|
| Asset management | ISO 55000 / 55001 / 55002 (overview, requirements, guidance) | Strategy hierarchy, SAMP, value, decision hierarchy (D02, D03) | [STD][UNVERIFIED edition] |
| Terminology | EN 13306 Maintenance terminology | Definitions, categories | [STD] |
| Reliability data | ISO 14224 Collection and exchange of reliability and maintenance data for equipment | Equipment taxonomy, failure/cause/remedy coding (REQ-REL, REQ-DGM) | [STD] |
| Condition monitoring | ISO 17359 (general guidelines), ISO 13374 (data processing, communication, presentation), ISO 13379 (diagnostics), ISO 13381 (prognostics) | Signal-intelligence pipeline, advisory generation (D13) | [STD][13374 confirmed via MIMOSA mapping in research] |
| Vibration | ISO 20816 series (mechanical vibration evaluation; successor to ISO 10816) | Severity zones for rotating machines | [STD] |
| FMEA / RCM | IEC 60812; IEC 60300-3-11; SAE JA1011 and JA1012 | D03 | [STD] |
| Reliability analytics | IEC 61649 (Weibull), IEC 61710 (power law), IEC 61025 (FTA), IEC 61078 (RBD) | Analytics module (REQ-KPI, REQ-REL) | [STD][UNVERIFIED] |
| Metrics | EN 15341 maintenance KPIs; SMRP Best Practice Metrics | D14 | [PRAC] |
| OT security | IEC 62443 series; NIST SP 800-82 Rev. 4 (initial public draft, September 2026) | Zoning, DMZ, read-only egress (arch 14, 17) | [STD][VERIFIED-2026-12 for the NIST IPD] |
| Enterprise-control integration | ISA-95 / IEC 62264 (maintenance operations management activities) | ERP/MES boundary (D12) | [STD] |
| Alarm management | ISA-18.2 / IEC 62682; EEMUA 191 | Notification budgets and flood rules (REQ-COL-010) | [STD][VERIFIED-2026-12: rate guidance and flood definition] |
| Industrial connectivity | OPC UA (IEC 62541); MQTT 5.0 (OASIS); Sparkplug (Eclipse) | OT ingestion (arch 14) | [STD][VERIFIED-2026-12: UNS on MQTT/Sparkplug practice] |
| Interoperability | MIMOSA CCOM, OSA-EAI, OSA-CBM; ISO 18101; ISO 15926 | Canonical asset/condition exchange, export mapping (REQ-CMN, REQ-EXT) | [STD][VERIFIED-2026-12: CCOM/OSA-CBM/ISO 18101 relationships] |
| Digital twin | ISO 23247 series; IEC 63278 (Asset Administration Shell) | D23 | [STD][UNVERIFIED 23247-6:2026] |
| Safety management | ISO 45001; ISO 31000; ISO 9001; ISO 14001; ISO 50001; ISO/IEC 27001 | Safety, risk, quality, environment, energy, security (D16, D22, D19) | [STD] |
| Inspection integrity | API 580/581 (RBI) and related inspection codes | D22 optional profile | [PRAC][UNVERIFIED editions] |
| Data quality | ISO 8000 series | D15 | [STD] |
| Units, time, language | SI (ISO 80000), ISO 8601, BCP 47, Unicode CLDR, UAX #9 (bidi) | CON-073, CON-074, I18 | [STD] |
| Accessibility | WCAG 2.2 (AA) | UX | [STD] |
| AI governance | NIST AI RMF 1.0; ISO/IEC 42001; EU AI Act (Regulation (EU) 2024/1689) | Agent governance, risk classification | [STD][UNVERIFIED applicability timelines] |
| Agent security | OWASP Top 10 for Agentic Applications (published December 2025); OWASP LLM Top 10; OWASP ASVS | Threat model, test cases (arch 17) | [VERIFIED-2026-12 for the agentic list] |
| Agent protocols | MCP specification version 2026-07-28 (stateless core; hosted under Agentic AI Foundation); AG-UI; A2A; AGENTS.md | Tool gateway, UI, repository convention | [VERIFIED-2026-12 for MCP, AG-UI, AGENTS.md and AAIF] |
| Multi-agent evidence | Anthropic multi-agent research system report (cost and fit); Google/DeepMind study of agent-system scaling (Dec 2025) | Justification to keep agents narrow, central coordination | [RES][secondary summaries] |
| Industrial agent benchmarks | AssetOpsBench (IBM Research) | Eval design | [VERIFIED-2026-12 existence; details to confirm] |
| Failure patterns | Nowlan and Heap, *Reliability-Centered Maintenance* (1978): only a minority of failure patterns are age-related | PM strategy defaults (REQ-REL-009) | [RES] |
| Supply chain | NIST SSDF (SP 800-218); SLSA; CycloneDX; SPDX; OpenSSF Scorecard | CI/CD, releases | [STD/PRAC] |
| Observability | OpenTelemetry (traces, metrics, logs); GenAI semantic conventions | AgentOps | [PRAC][UNVERIFIED convention stability] |
| Predictive maintenance reality | 2026 systematic review (89 studies): data scarcity, non-stationarity, compute limits, opacity; frequent use of non-temporal splits | Model governance (REQ-CMN-030..) | [RES][VERIFIED-2026-12 existence via search] |
| Spec-for-agents evidence | Studies on repository context files (mixed results: higher cost or lower quality debt depending on study); spec-driven tooling landscape | AGENTS.md size and layering policy | [RES][secondary summaries] |
| Licensing | Apache License 2.0; DCO 1.1 | CON-050 | [STD] |
