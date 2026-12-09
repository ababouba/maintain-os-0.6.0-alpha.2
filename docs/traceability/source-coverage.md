# Source coverage map (maintained index)

This map identifies where the three source strands are represented in the current, expanded repository. It is a **thematic index**, not a claim that every sentence in the source files has been independently validated or implemented in software. Requirement-level traceability is carried by stable `REQ-*` IDs and the S0–S7 task contracts.

| Source strand | Topic | Current repository locations |
|---|---|---|
| CMMS/EAM master reference | Product scope, assets, maintenance, demand, work orders, inventory, workforce, quality, safety, costs, records | [Vision and scope](../01-vision-scope.md); [D02 Assets](../domain/D02-assets-locations-configuration.md); [D03 Reliability](../domain/D03-reliability-engineering.md); [D04 Preventive](../domain/D04-preventive-and-condition-based-programs.md); [D05 Demand](../domain/D05-work-demand.md); [D06 Work orders](../domain/D06-work-orders.md); [D07 Planning](../domain/D07-planning-scheduling-shutdowns.md); [D08 Field execution](../domain/D08-web-field-execution.md); [D09 Inventory](../domain/D09-inventory-and-procurement.md); [D10 Workforce](../domain/D10-workforce-resources-contractors.md); [D11 Quality](../domain/D11-inspection-calibration-quality.md); [D16 Safety](../domain/D16-safety-permits-isolation-ehs.md); [D20 Cost and budget](../domain/D20-cost-budget-lifecycle.md) |
| CMMS/EAM master reference | OT, condition monitoring, KPI, migration, digital twin, extensibility | [Architecture 14: OT](../architecture/14-ot-integration-and-signal-intelligence.md); [D13 Condition monitoring](../domain/D13-condition-monitoring-ot.md); [D14 Analytics](../domain/D14-kpis-analytics-reporting.md); [D15 Data governance](../domain/D15-data-governance-and-migration.md); [D23 Digital twin](../domain/D23-digital-twin-spatial.md); [D25 Extensibility](../domain/D25-extensibility-interoperability.md) |
| Adaptive hybrid agentic engineering blueprint | Agent runtime, policy, tool gateway, evals, security, audit, learning loops | [Architecture 15: Agents](../architecture/15-agent-architecture.md); [Architecture 17: Security](../architecture/17-security-architecture.md); [D19 Agent domain objects](../domain/D19-agents-domain-objects.md); [Agent cards](../../agents/cards/); [Autonomy matrix](../../agents/autonomy-matrix.yaml); [Evaluation scenarios](../../evals/scenarios/) |
| UPEIS / spec-first engineering method | Constitution, evidence labels, task contracts, progressive context, risks, ADRs, gates | [Constitution](../02-constitution.md); [AGENTS.md](../../AGENTS.md); [Architecture 23: Verification](../architecture/23-testing-verification-evaluation.md); [Architecture 25: Risk register](../architecture/25-risk-register.md); [ADR index](../adr/README.md); [Slice S0](../../specs/S0-foundation.md) through [S7](../../specs/S7-bounded-autonomy-extensibility.md) |

## Traceability rules

- Requirements retain stable IDs; IDs must not be silently re-used.
- Every requirement assigned to a slice must be linked to a task and a verification method.
- A requirement being specified does not mean the corresponding runtime behavior is implemented.
- An implementation claim must cite code, tests, or an explicit demonstration record; specification presence alone is not implementation evidence.
