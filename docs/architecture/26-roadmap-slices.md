# 26 — Roadmap: Vertical Slices S0-S7 with Gates

Each slice is a releasable vertical increment. A slice may start only when its entry conditions hold and closes only when its exit gate passes. Slice specs: `specs/S<n>-*.md`.

```mermaid
flowchart LR
  S0[S0 Foundation] --> S1[S1 Core CMMS + browser client + trilingual shell]
  S1 --> S2[S2 OT ingestion + signal intelligence]
  S1 --> S4[S4 Professional work, reliability, safety]
  S2 --> S3[S3 Agents + chat + proposals]
  S3 --> S4b[S4 governed comms + delegation]
  S4 --> S5[S5 ERP integration + finance]
  S4b --> S5
  S5 --> S6[S6 Learning loops + analytics + twin + disciplines]
  S6 --> S7[S7 Bounded autonomy + extensibility + 1.0 hardening]
```
(S4 contains two parallel tracks: professional work management and governed communications.)

| Slice | Theme | Principal modules | Exit gate (all must hold) |
|---|---|---|---|
| S0 | Foundation | PLT (tenancy, authz, audit hash chain, outbox, jobs, settings, i18n scaffold), design-system skeleton, contract pipeline, simulator, CI, spec-lint, SBOM | CI gates green; RLS test generator; audit verifier; simulator runs scenarios; spec-lint clean; `make` targets real |
| S1 | Core CMMS, browser client, trilingual shell | AST, DEM, WOR, PMP (basic), FLD, INV (lite), WFR (basic), DOC, KPI (basic), COL (basic), SAF (permit references), ADM, DGM (validation), desktop workspace shell | SCN-001, SCN-002, SCN-007 pass end to end; browser concurrency/idempotency test; WCAG audit; RTL/LTR visual tests; REQ-NFR-001 on reference load; 3 locales complete |
| S2 | OT ingestion and signal intelligence | CMN (edge gateway, UNS, catalog, binding, pipeline, events, instrument health), Asset Command Center (signals, PLC console, sensor registry, gateway fleet) | Read-only proof tests; replay scenarios; ingestion SLO; shadow mode events; SCN-003 events portion passes |
| S3 | Agents, chat, proposals | AGT (gateway, policy, graphs: triage, diagnosis, concierge), KNW/RAG, proposals UI, evals harness, chat dock | Injection and policy suites 100%; SCN-003 end-to-end with agents at L2; eval thresholds; shadow acceptance baseline |
| S4 | Professional work + governed comms | PLN, SHD, REL (FMEA/RCM/RCA), QAL, SAF (full PTW/LOTO), CTR, WFR (skills/capacity), COL (budgets, escalations), AGT-03, 06, 09, 12, delegations | SCN-004..006 pass; alert-budget metrics within limits in pilot; schedule optimization benchmark; delegation revoke test |
| S5 | ERP integration and finance | ERP, FIN, INV/PRC integration, DGM migration, EXT (webhooks), AGT-05, AGT-10 | Mock-ERP contract suite; reconciliation drills; SoD tests; SCN-005 posting path |
| S6 | Learning, analytics, twin, disciplines | AGT improvement pipeline, KPI/analytics advanced, TWN, LUB, ENE, TPM, WAR, RPT | Candidate promotion dry run with canary and rollback; model governance audit; analytics accuracy tests |
| S7 | Bounded autonomy, extensibility, hardening | L3 for approved classes, RBI/integrity profile, plugin SDK, MIMOSA/CCOM export, upgrade/LTS, security review | External security review; 30-day shadow-to-L3 evidence per class; upgrade tests; docs complete; 1.0 criteria |

> Native mobile applications are excluded from the current product build by proposed ADR-0027. The online browser runtime does not satisfy CON-062; constitutional resolution is required before claiming the S1 exit gate.

## Entry conditions
S(n+1) requires S(n) exit gate passed, open P0/P1 defects closed, OPEN-QUESTIONS needed-by items resolved or defaulted by ADR, and updated risk register.

## Parallelism for coding agents
Within a slice, tasks are independent where module boundaries and contracts allow; each task has a Task Contract (`specs/`), file scope, tests, and acceptance. Contracts land before implementations. Cross-module changes need an ADR.

## Requirements
- **REQ-PLT-050** [P0|S0|I] Each slice shall have a published spec, task list, acceptance criteria, and gate checklist.
- **REQ-PLT-051** [P1|S0|T] `make coverage` shall report requirement verification coverage and fail when below the slice target.
