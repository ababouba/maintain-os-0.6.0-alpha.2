# 24 — Licensing and Dependency Policy (Apache-2.0)

## 1. Policy
Project code is Apache-2.0 (CON-050). Contributions are under Apache-2.0 with DCO sign-off. The dependency policy is enforced by `make sbom` (license scan and allow-list).

| Class | Examples | Rule |
|---|---|---|
| Green: permissive | Apache-2.0, MIT, BSD-2/3, ISC, PostgreSQL License, Python PSF, MPL-2.0 (file-level), EPL-2.0 when used as a separately installed service | May be bundled |
| Yellow: weak copyleft | LGPL-2.1/3.0 | Only as unmodified, dynamically linked or separately installed dependency; listed in NOTICE; OQ-07 for OPC UA libraries |
| Orange: source-available | BSL, TSL, FSL, SSPL | Never bundled; allowed only as optional, separately installed external service; documented |
| Red: strong copyleft or proprietary | GPL, AGPL, proprietary SDKs | Never bundled; never linked |

Models and data: model weights and datasets carry their own licenses; an allow-list governs which may be recommended or shipped; no model is bundled by default.

## 2. Component posture (verify before adoption)
| Component | Posture |
|---|---|
| PostgreSQL, pgvector, pg_trgm | Green |
| TimescaleDB | Core Apache-2.0, but compression and continuous aggregates are under the Timescale License: **optional external adapter only**; default is native partitioning [VERIFIED-2026-12] |
| MQTT brokers | Mosquitto (EPL/EDL) and HiveMQ CE, VerneMQ (Apache-2.0) acceptable; EMQX is under BSL 1.1 since 5.9.0: not bundled [VERIFIED-2026-12] |
| Grafana | AGPL: optional external dashboards only, never embedded or modified in our distribution [UNVERIFIED current terms] |
| LangGraph, FastAPI, SQLAlchemy, Pydantic, React, Radix, Tailwind, TanStack, ECharts, uPlot, React Flow, MapLibre, CopilotKit, AG-UI | Expected permissive; confirm per release via SBOM |
| Keycloak | Apache-2.0 expected; optional |
| PLC4X | Apache-2.0 expected; confirm driver coverage |
| OPC UA libraries | Candidates with differing licenses: OQ-07 |
| Native mobile/offline client SDKs | Excluded from the active browser-only product build under proposed ADR-0027; no mobile SDK is bundled. Any future reintroduction requires architecture and governance approval. |
| Object storage | S3-compatible API with permissively licensed implementations; avoid AGPL servers in the distribution |

## 3. Requirements
- **REQ-PLT-040** [P0|S0|T] CI shall generate a CycloneDX SBOM and fail on Orange/Red licenses in bundled dependencies.
- **REQ-PLT-041** [P1|S0|T] `NOTICE` and `THIRD_PARTY_NOTICES.md` shall be generated for each release, with SBOM and provenance (CON-052).
- **REQ-PLT-042** [P1|S0|I] Every dependency addition shall record license and rationale in the PR.
- **REQ-PLT-043** [P1|S3|I] Model and dataset licenses shall be recorded in the model registry before use.
