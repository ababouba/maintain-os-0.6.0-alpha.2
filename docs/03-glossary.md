# 03 — Glossary

Terms follow EN 13306 and ISO 14224 usage where applicable. Source section references (e.g. "Ref §6.4") point to the CMMS master reference. Definitions are paraphrased.

## A. Asset and maintenance engineering
| Term | Definition |
|---|---|
| Asset | Item, thing, or entity that has potential or actual value to an organization (ISO 55000 sense). |
| Functional location (FLOC) | A place in the plant structure where an item performs a function; persists when equipment is replaced. Ref §5.2. |
| Equipment (technical asset) | Physical item installed at a functional location, with its own identity, history, and configuration. Ref §5.3. |
| Maintainable item (MI) | Part or assembly considered the unit of maintenance action. Ref §5.4. |
| Technical BOM / MML | Structure of parts of an equipment / the list of materials maintenance uses. Ref §5.5. |
| Criticality | Ranking of consequence of failure (safety, environment, production, cost, quality) combined with likelihood where used. Ref §5.10. |
| Function / functional failure | What an item must do to a stated standard / inability to do so. Ref §6.1. |
| Failure mode, effect, cause | How a function is lost, what happens, why. Ref §6.2-6.3. |
| FMEA / FMECA | Structured analysis of failure modes and effects (with criticality ranking). IEC 60812. Ref §6.4. |
| RCM | Reliability-centered maintenance: selecting tasks by failure consequence and technical feasibility. IEC 60300-3-11; SAE JA1011. Ref §6.5, §6.10. |
| P-F interval | Time between detectable potential failure and functional failure; basis for condition task frequency. Ref §6.11. |
| RCA | Root cause analysis. Ref §6.8. |
| Bad actor | Asset or failure mode with disproportionate cost or downtime. Ref §6.9. |
| Corrective / preventive / predictive / condition-based maintenance | EN 13306 categories; predictive uses forecasts from analysis; CBM uses actual condition. Ref §6.6. |
| Run-to-failure | Deliberate no-prevention strategy for low-consequence failures. |
| Failure-finding task | Scheduled check of hidden functions (protective devices). |
| PM program / plan / item / task | Hierarchy from strategy to schedulable tasks. Ref §7.1. |
| Trigger (time, meter, condition, event) | What makes a PM due. Ref §7.2. |
| Meter | Counter or measurement (hours, cycles, km) driving meter-based PM. Ref §7.3. |
| Job plan | Reusable task list with labor, parts, tools, safety, and duration. Ref §9.2. |
| Work package | Job plan instance bundled with permits, parts, access, and scheduling constraints. Ref §9.3. |
| Work readiness | State in which all prerequisites for execution are met. Ref §9.6. |
| Backlog | Approved, unexecuted work; measured in weeks of labor. Ref §9.7. |
| Frozen window | Schedule period protected from change. Ref §9.8. |
| Turnaround / shutdown | Planned, large-scope outage. Ref §9.9. |
| Work request / notification / finding | Raw demand records before screening. Ref §8.2. |
| Work order (WO) | Authorized unit of work with header, operations, resources, state, history. Ref §8.7-8.9. |
| Operation | A step within a work order assigned to a work center. Ref §8.8. |
| As-found / as-left | Condition before and after intervention. Ref §10.7. |
| PTW / LOTO | Permit to work / lockout-tagout isolation. Ref §10.4. |
| Technical completion vs business closure | Work done vs costs settled and records finalized. Ref §10.6. |
| Rotable / repairable | Spare that is repaired and returned to stock. Ref §11.5. |
| Calibration | Comparison of an instrument with a reference, with as-found/as-left and uncertainty. Ref §13.2. |
| NCR / CAPA | Nonconformance report / corrective and preventive action. Ref §13.3. |
| Management of change (MOC) | Controlled process for changes to equipment or procedure. Ref §5.7. |
| SAMP | Strategic asset management plan. ISO 55000. Ref §4.3. |
| SoD | Segregation of duties. Ref §21.2. |

## B. Reliability metrics
| Term | Definition |
|---|---|
| MTBF | Mean time between failures of repairable items: operating time divided by failures. Ref §18.2. |
| MTTF | Mean time to failure for non-repairable items. |
| MTTR | Mean time to repair/restore. Define whether it includes waiting; see REQ-KPI-003. |
| Availability | Fraction of time an item is able to perform. Inherent, achieved, and operational variants. |
| Failure rate | Failures per unit time, often hazard rate. |
| OEE | Overall equipment effectiveness: availability x performance x quality. Ref §18.7. |
| PM compliance, schedule compliance, backlog weeks, planned work ratio | Work-management KPIs. Ref §18.3. |
| Weibull / Crow-AMSAA | Life-data and repairable-system growth models used by reliability analytics. |
| Pareto, FTA, RBD | Ranking, fault tree analysis, reliability block diagram. |
| RUL | Remaining useful life estimate; research-grade, data-dependent. |

## C. Operational technology and condition monitoring
| Term | Definition |
|---|---|
| OT / IT | Operational technology (control systems) / information technology. |
| SCADA / DCS / PLC / HMI | Supervisory control and data acquisition / distributed control system / programmable logic controller / human-machine interface. |
| Historian | Time-series archive of process data. |
| Purdue model | Reference hierarchy of levels 0-5 for industrial networks; DMZ between OT and IT. |
| DMZ | Network segment mediating OT/IT traffic. |
| Edge gateway | Device or service in the OT zone that reads field data and publishes outbound-only to the namespace. |
| UNS | Unified Namespace: a single hierarchical topic space (usually MQTT) representing current plant state. |
| Sparkplug B | Eclipse specification for MQTT payloads, state, and topic namespace in industrial settings. |
| OPC UA | IEC 62541 platform-independent industrial interoperability standard. |
| Modbus | Serial/TCP protocol common in field devices. |
| Tag | Named process or device value in a control system. |
| Signal | Our normalized measurement stream bound to an asset, with unit, quality, and provenance. |
| Signal binding | Relation between signal, tag, asset or component, sensor, unit, and scaling. |
| Quality code | OPC-style indicator of value validity (good, uncertain, bad). |
| Operating regime / mode | Context (running, idle, startup, load band) used for baselines. |
| Condition indicator | Derived feature of a signal that tracks health (RMS, kurtosis, band energy, temperature delta). |
| ISO 13374 layers | Data acquisition, data manipulation, state detection, health assessment, prognostics assessment, advisory generation. |
| Health index | Normalized score combining indicators; always shown with confidence. |
| Alarm flood | Period with excessive new alarms; EEMUA 191 uses more than 10 in 10 minutes. |
| Alarm rationalization | Review that ensures each alarm is needed, actionable, and prioritized. |
| Digital twin | Fit-for-purpose digital representation synchronized with a physical entity (ISO 23247 framework). |
| Asset Administration Shell | IEC 63278 digital representation of an asset for interoperability. |

## D. Agents and AI
| Term | Definition |
|---|---|
| Agent | LLM-assisted component with a bounded goal, tools, and policy; not a free actor. |
| Tool | Typed function exposed via MCP with scopes, risk class, and idempotency. |
| MCP | Model Context Protocol; tool/context interface for agents. [VERIFIED-2026-12: spec 2026-07-28] |
| Tool gateway | Our MCP server enforcing RBAC/ABAC, approvals, dry-run, and audit. |
| LangGraph | Graph runtime for stateful, durable agent workflows with human interrupts. |
| Checkpoint | Persisted graph state enabling pause, resume, replay. |
| Interrupt (HITL) | Pause awaiting human decision. |
| Proposal | Structured recommendation with evidence, confidence, alternatives, and routing decision. |
| Delegation | Time-boxed, scoped grant from a human to an agent for an action class. |
| Autonomy level L0-L4 | L0 inform, L1 suggest, L2 draft for approval, L3 act within guardrails, L4 autonomous for defined classes. |
| Policy gate | Deterministic evaluator mapping (agent, action, risk, criticality, role) to inform/propose/act. |
| Shadow mode | Agent runs and logs outputs without user-visible effect, for evaluation. |
| Golden scenario | Versioned test case with inputs, expected properties, and rubric. |
| Prompt injection | Untrusted content manipulating model behavior. |
| Memory poisoning | Corrupting persisted agent memory to affect later actions. |
| AG-UI | Open protocol connecting agent backends to user-facing apps. [VERIFIED-2026-12] |
| A2A | Agent-to-agent protocol for cross-vendor agents. [UNVERIFIED version] |
| RAG | Retrieval-augmented generation over manuals, history, and procedures with citations. |
| Generative UI | Agent output rendered as typed UI components with embedded controls, grounded in system-of-record data. |

## E. Platform
| Term | Definition |
|---|---|
| Modular monolith | One deployable with enforced internal module boundaries. |
| Outbox | Transactional table of events published after commit for reliable integration. |
| RLS | PostgreSQL row-level security for tenant isolation. |
| Bitemporal | Records valid time and transaction time. |
| Idempotency key | Client token making retries safe. |
| SBOM / SLSA | Software bill of materials / supply-chain integrity framework. |
| ADR | Architecture decision record. |
| Slice | Vertical increment S0-S7 with entry/exit gates. |
