# 20 — Observability, Operations, SRE, Deployment

## 1. Telemetry
OpenTelemetry for traces, metrics, and logs; correlation by trace id across HTTP, jobs, events, MQTT ingestion, and agent runs; structured JSON logs with redaction; RED metrics per endpoint; USE metrics per resource; domain metrics (events per minute, ingestion lag, proposals pending, acceptance rate, notification budget use, sync queue depth); agent metrics (steps, tokens, cost, latency, tool errors, policy denials, injection detections, eval scores).

## 2. SLOs (initial; validate in slice gates)
| Service | SLI | Target |
|---|---|---|
| API reads | p95 latency | < 300 ms |
| API writes | p95 latency | < 500 ms |
| Signal ingestion | End-to-end lag p99 (edge to stored) | < 10 s on-prem LAN |
| Event to notification | p95 (event created to message queued) | < 30 s |
| Web mutation API | p95 request latency for idempotent writes | tracked by SLO policy |
| Availability | Monthly API availability | 99.9% (T2) |
| Agent response | p95 time to first token in chat | < 3 s |

## 3. Operations
Runbooks: ingestion backlog, broker outage, DB failover, model provider outage, flood mode, kill switch use, tenant restore, key rotation, OT guard trip. Backup and DR: PITR for Postgres, object-store versioning, tested restores, RPO/RTO targets per topology [ASSUME: RPO 5 min, RTO 1 h for T2]. Capacity: ingestion benchmarks per gateway and per node; partition and retention automation.

## 4. Deployment
Containers; Helm charts and Compose; migrations with expand/contract; blue/green or rolling; feature flags and kill switches; canary for agent and model changes; configuration as code; environments: dev, test, staging, prod; air-gapped installation bundle.

## 5. Release engineering
Conventional commits; semantic versions; automated changelog; SBOM and provenance; signed images; upgrade tests across versions; deprecation policy; LTS lines after 1.0.

## 6. Requirements
- **REQ-OPS-001** [P1|S0|T] OpenTelemetry shall instrument API, workers, ingestion, and agents with correlated trace ids.
- **REQ-OPS-002** [P1|S1|I] SLO dashboards and alerts shall exist for the SLIs above.
- **REQ-OPS-003** [P1|S1|T] Backups with PITR and restore drills shall be automated and documented.
- **REQ-OPS-004** [P1|S2|D] Runbooks listed in section 3 shall exist and be exercised in game days.
- **REQ-OPS-005** [P1|S1|T] Database migrations shall be backward-compatible (expand/contract) and tested for upgrade and rollback.
- **REQ-OPS-006** [P2|S3|T] Agent and model changes shall support canary and instant rollback.
- **REQ-OPS-007** [P2|S1|T] An air-gapped installation bundle shall be buildable and tested.
