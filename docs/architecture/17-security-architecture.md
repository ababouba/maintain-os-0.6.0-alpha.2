# 17 — Security Architecture and Threat Model

Targets: OWASP ASVS Level 2 for the application; IEC 62443 zoning concepts for OT interfaces; NIST SSDF for the software lifecycle; OWASP agentic threat coverage for the agent layer.

## 1. Identity and access
- OIDC (and SAML via IdP) for humans; service identities with workload identity/mTLS; per-agent identities (CON-013).
- RBAC for roles and permissions, ABAC for context (site, asset class, criticality, work type, time, delegation). Permission checks are centralized in `platform.authz`; every endpoint declares required permissions in OpenAPI (`x-permissions`).
- Short-lived access tokens, refresh rotation, step-up authentication for approvals above thresholds, browser session binding and revocation, session revocation.
- Four-eyes and segregation-of-duties policies for sensitive actions (approval of high-risk work, ERP postings, autonomy changes).

## 2. Tenant isolation
RLS on every tenant-scoped table; tenant context bound at connection/transaction; vector, search, object paths, caches, and queues are tenant-scoped; cross-tenant tests are mandatory (REQ-SEC-003).

## 3. Data protection
TLS 1.2+ (prefer 1.3) for network deployments; mTLS between processes and edge; encryption at rest (disk/database/object store); field-level encryption for secrets and sensitive attributes; browser clients must not persist secrets or authoritative operational records in local storage; secrets in a vault; no secrets in logs, prompts, or traces (CON-040); PII minimization; data-classification propagation (REQ-PLT-037). The local SQLite profile is loopback-only demo software and is not a production security deployment.

## 4. Network and OT security
Zones and conduits; edge outbound-only; DMZ broker; allow-listed egress; unidirectional gateway option; OT credentials read-only; runtime guard for write-class calls (REQ-CMN-102). OT security guidance referenced: IEC 62443 and NIST SP 800-82 Rev. 4 (initial public draft) [VERIFIED-2026-12 for the draft].

## 5. Software supply chain
Pinned dependencies with hashes; Dependabot; CodeQL/SAST; secret scanning; container image scanning and minimal base images; SBOM (CycloneDX) per release; SLSA provenance and signed images/artifacts; OpenSSF Scorecard tracked; license policy gate (CON-050); reproducible builds as a goal.

## 6. Threat model (STRIDE plus agentic and OT)
| Threat | Example | Controls |
|---|---|---|
| Spoofing | Fake edge gateway publishes signals | mTLS identity per gateway, topic ACLs, signed config |
| Tampering | Altered audit or signals | Hash-chained audit, signal provenance, write-once raw samples |
| Repudiation | Disputed approval | Attributable audit, step-up auth, signed decisions |
| Information disclosure | Cross-tenant leak, secrets in prompts | RLS tests, classification routing, secret scanning, redaction |
| Denial of service | Alarm flood or LLM cost exhaustion | Rate limits, backpressure, flood grouping, budgets, circuit breakers |
| Elevation of privilege | Agent uses tool beyond scope | Risk classes, scopes, policy deny-by-default, R4 impossible |
| Prompt injection | Malicious text in a work-order comment or manual | Untrusted-content isolation, output validation, policy gate, injection evals |
| Memory poisoning | Persisted false "fact" biases later actions | Provenance, quarantine, human-gated promotion |
| Supply-chain compromise | Malicious dependency or model | Pinning, scanning, SBOM, signed artifacts, tool allow-list |
| OT write attempt | Bug or attacker triggers PLC write | Four-layer read-only enforcement, tests, runtime guard |
| Safety content corruption | LLM-altered LOTO text | Approved templates, hash-verified, no LLM generation |
| Insider misuse | Excessive approvals | SoD, anomaly detection on approvals, audit reviews |

## 7. Logging, monitoring, response
Security events (auth failures, policy denials, OT guard trips, injection detections) are structured, routed to the SIEM-ready log stream, and alerted. Incident response runbook in `docs/architecture/20-observability-and-ops.md`; vulnerability disclosure in `SECURITY.md`.

## 8. Requirements
- **REQ-SEC-001** [P0|S0|T] Every endpoint shall declare required permissions; a CI check shall fail on undeclared endpoints.
- **REQ-SEC-002** [P1|S1|T] OIDC login, token lifecycle, session revocation, and step-up authentication shall be implemented.
- **REQ-SEC-003** [P0|S0|T] Cross-tenant access tests shall cover every tenant-scoped table, search index, vector namespace, cache key, and object path.
- **REQ-SEC-004** [P1|S1|T] Secrets shall be stored in a vault abstraction; secret scanning shall run in CI and pre-commit.
- **REQ-SEC-005** [P1|S0|T] SBOM, license policy, dependency and container scanning, and signed provenance shall run in CI.
- **REQ-SEC-006** [P1|S1|T] Segregation-of-duties policies shall be configurable and enforced for listed sensitive actions.
- **REQ-SEC-007** [P1|S2|T] Browser clients shall not persist secrets or authoritative operational records in local storage; session revocation shall invalidate server-side access.
- **REQ-SEC-008** [P1|S3|T] Prompt-injection and tool-misuse test suites shall run in CI against all graphs.
- **REQ-SEC-009** [P1|S1|T] Audit read access shall be permissioned; audit export shall be signed.
- **REQ-SEC-010** [P2|S4|A] A documented threat model shall be reviewed each release and after architecture changes.
- **REQ-SEC-011** [P1|S1|T] Rate limiting and abuse protection shall apply to API, auth, and agent endpoints.
