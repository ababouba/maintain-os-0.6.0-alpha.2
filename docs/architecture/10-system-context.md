# 10 — System Context, Containers, Key Flows, Trust Boundaries

> Current product client: browser application only. Native Android/iOS and React Native/Expo are not part of the build. Offline field execution remains a constitutional requirement (CON-062) and is not implemented in the current browser runtime; see proposed ADR-0027.

## 1. Context (C4 level 1)

```mermaid
flowchart LR
  subgraph People
    MGR[Maintenance manager]; PLN[Planner / scheduler]; TEC[Technician]; OPR[Machine operator]
    REL[Reliability engineer]; STO[Storekeeper]; EHS[EHS / permit authority]; ADM[Admin / data steward]; AUD[Auditor]
  end
  subgraph Ext[External systems]
    ERP[ERP: finance, procurement, inventory, HR, fixed assets]
    OT[OT: sensors, PLC, SCADA/DCS, historian]
    IDP[Identity provider OIDC/SAML]
    CH[Channels: email, SMS, push, chat connectors]
    LLM[Model providers: on-prem or external]
    DOCS[Document / PLM / CAD systems]
    QMS[QMS / EHS / MES]
  end
  SYS[(Agentic CMMS)]
  People --> SYS
  OT -- read-only --> SYS
  SYS <--> ERP
  SYS <--> IDP
  SYS --> CH
  SYS <--> LLM
  SYS <--> DOCS
  SYS <--> QMS
```

## 2. Containers (C4 level 2)

```mermaid
flowchart TB
  subgraph Clients
    WEB[Single browser workspace: HTML/CSS/JavaScript]
  end
  subgraph Edge[OT zone / edge]
    GW[Edge gateway: OPC UA, Modbus, PLC drivers, outbound-only]
  end
  subgraph Plant[Site / DMZ]
    BRK[MQTT broker: UNS, Sparkplug B]
  end
  subgraph Core[Application tier - one repository, several process types]
    API[API server: FastAPI]
    WRK[Worker: jobs, schedulers, PM engine, outbox relay]
    ING[Ingestion and signal intelligence]
    AGT[Agent runtime: LangGraph]
    TGW[MCP tool gateway + policy engine]
    MG[Model gateway]
    ERPA[ERP adapters]
    NTF[Notification dispatcher]
  end
  subgraph Data
    PG[(PostgreSQL: OLTP, audit, partitioned time-series, pgvector)]
    OBJ[(Object storage S3 API)]
    OBS[(Observability: OTel collector, traces, metrics, logs)]
  end
  WEB --> API
  GW --> BRK --> ING --> PG
  API --> PG; WRK --> PG; AGT --> TGW --> API
  AGT --> MG
  API --> OBJ; ERPA --> API; NTF --> API
  Core --> OBS
```

Process types (`api`, `worker`, `ingest`, `agent`, `gateway`) are deployed from one codebase (ADR-0002). The agent runtime is a separate process so that model egress, scaling, and failure domains are isolated (CON-010).

## 3. Key flows

| # | Flow | Steps |
|---|---|---|
| F1 | Signal to work | Edge reads tag -> MQTT UNS -> ingestion validates quality and units -> features and condition indicators -> event builder dedupes and suppresses floods -> `ConditionEvent` -> agent graph (triage, diagnosis) -> proposal -> policy gate -> human approval or bounded autonomy -> work request or WO via tool gateway -> execution -> as-found feedback -> evals and model review |
| F2 | Chat command | User message with context object -> intent -> tool plan -> dry-run -> policy gate -> confirmation card -> mutation (idempotent) -> audit -> result card |
| F3 | Browser work execution | Technician submits a work-order command in the browser -> idempotency and version checks -> server validation (permits, parts, qualifications) -> accepted or conflict response -> technical completion |
| F4 | ERP requisition | Parts agent drafts requisition proposal -> approval -> ERP adapter posts with idempotency key -> ERP returns transaction id -> reconciliation record -> status events |
| F5 | Learning promotion | Feedback and outcomes -> candidate improvement (threshold, prompt, playbook) -> offline eval on golden set -> shadow/canary -> human approval -> versioned promotion -> rollback ready |
| F6 | Delegation | Human grants scoped, time-boxed delegation -> policy engine records -> agent acts under it -> expiry or revoke -> immediate fail-safe |

## 4. Trust boundaries and zones

| Zone | Contents | Rules |
|---|---|---|
| OT (Purdue levels 0-3) | Sensors, PLC, SCADA, historian, edge gateway | We only read; outbound-only connections from edge to DMZ broker; no inbound to OT (CON-001) |
| DMZ | MQTT broker (site), optional protocol brokers | Mediates OT to IT; authenticated TLS; topic ACLs |
| IT (application) | API, worker, ingestion, agents, tool gateway, DB | Network policies; mTLS between processes; secrets in a vault |
| External | ERP, IdP, channels, model providers | Allow-list egress; data-classification checks before any external model call (CON-043) |
| Client | Single browser application | Same-origin API, short-lived sessions/tokens, server-side authorization; no native client or local native database |

## 5. Deployment topologies

| ID | Topology | Use |
|---|---|---|
| T1 | Single node, Docker Compose | Pilot, small plant, development |
| T2 | Kubernetes, HA Postgres, per-site edge | Production on-premises |
| T3 | Multi-tenant SaaS (RLS isolation) | Hosted offering |
| T4 | Edge buffering (store-and-forward) with intermittent link | Remote sites |
| T5 | Air-gapped with on-prem models | Sensitive facilities |

## 6. Requirements

- **REQ-PLT-001** [P0|S0|I] The repository shall ship C4 context and container views (this document) kept in sync with deployment manifests.
- **REQ-PLT-002** [P0|S2|T] Edge-to-broker links shall be outbound-only from the OT zone; automated network-policy tests shall prove no inbound path to OT.
- **REQ-PLT-003** [P1|S0|T] All process types shall run from a single codebase and image with different entrypoints.
- **REQ-PLT-004** [P1|S3|T] The agent runtime shall have no database credentials; it reaches data only through the tool gateway.
- **REQ-PLT-005** [P1|S1|D] Topologies T1 and T2 shall be deployable from published manifests; T3, T4, T5 shall be supported by configuration without code forks.
