# 15 — Agent Architecture (In-Product Multi-Agent Layer)

Scope: agents **inside the product** that analyze signals and records, advise, remind, draft, communicate, and act within delegation. (Coding agents that build the product are governed by `AGENTS.md`.) The source platform document's software-factory platform is not built; its control/feedback, quality-gate, security, and AgentOps patterns are adopted here.

## 1. Design stance (evidence-based)
- Single-agent-with-tools first; multiple narrow agents only where tool separation, context isolation, or parallelism earns it. Research and vendor reports show multi-agent systems cost several times more tokens and help mainly on parallelizable work; sequential workflows degrade without central coordination. [RES: secondary summaries] The maintenance path is sequential, so the **coordinator is deterministic workflow code**, not an LLM.
- Agents are bounded: goal, tools, autonomy ceiling, budgets, evals. No debate/swarm patterns in v1.
- Domain benchmarks (AssetOpsBench-style) and our golden scenarios gate changes.

## 2. Runtime topology
LangGraph graphs with Postgres checkpointer (durable execution), `interrupt()` for human approval, streaming to the UI via AG-UI, OpenTelemetry tracing, and model calls through the model gateway.

```mermaid
flowchart LR
  EV[ConditionEvent / user message / schedule] --> CB[Context builder - deterministic]
  CB --> TR[AGT-01 Triage]
  TR --> DX[AGT-02 Diagnosis]
  DX --> PR[Proposal builder - structured]
  PR --> PG{Policy gate - deterministic}
  PG -- inform --> N[Notify]
  PG -- propose --> H[(interrupt: human decision)]
  PG -- act --> EX[Execute via tool gateway]
  H -- approved/edited --> EX
  EX --> CM[AGT-06 Comms: role + language rendering]
  EX --> AU[(Audit + trace)]
  CM --> FB[Feedback capture]
  FB --> EVL[Evals + improvement candidates]
```

Graphs (subgraphs share the policy gate): `signal_to_work`, `chat_concierge`, `work_package_drafting`, `parts_and_procurement`, `reliability_review` (periodic), `data_quality_sweep` (batch), `handover_and_reports` (scheduled), `schedule_assist`, `onboarding_migration`, `knowledge_ingest`.

State schema (typed, minimal): ids and references (event, asset, work order, proposal), context bundle references (not documents), step outputs (structured), budgets, policy decisions, locale. Large artifacts are stored and referenced.

## 3. Agent catalog
| ID | Agent | Purpose | Max autonomy |
|---|---|---|---|
| AGT-01 | Triage | Classify events/requests, link asset, suggest priority and routing, dedupe | L3 on classification and linking; L2 priority |
| AGT-02 | Diagnosis | Evidence-based cause hypotheses from signals, history, manuals, FMEA | L2 |
| AGT-03 | Work Planner | Draft job plans, work packages, parts and skill lists, permit requirements | L2 |
| AGT-04 | Reliability Analyst | Explain analytics, draft RCA, propose strategy or PM interval changes as change requests | L2 |
| AGT-05 | Parts and Procurement | Check stock, substitutes, draft reservations and requisitions | L2 (ERP-financial never above L2) |
| AGT-06 | Communications | Render messages by role and language; manage reminders and digests within budgets | L3 for informational messages; critical escalation per policy |
| AGT-07 | Data Quality | Detect issues, propose fixes and signal bindings, normalize free text to codes | L3 on comments/tags; L2 elsewhere |
| AGT-08 | Reporting and Handover | Shift handover, daily/weekly reports, management digests | L3 |
| AGT-09 | Scheduler Assistant | Invoke the optimization solver, explain trade-offs, propose schedule | L2 |
| AGT-10 | Onboarding and Migration | Map legacy data, propose codes, validate imports | L2 |
| AGT-11 | Knowledge Curator | Ingest manuals/procedures, chunk, cite, flag outdated documents | L3 on indexing; L2 on content changes |
| AGT-12 | Safety Checker | Advisory completeness check of permits/isolation/hazards | L1 (never approves) |
| AGT-13 | Concierge | Chat front door: intent routing, context handling, tool planning, confirmations | Inherits the called agent's ceiling |

Cards: `agents/cards/*.agent.yaml`. Deterministic engines (not agents): PM scheduler, WO state machine, inventory policy, permit/isolation gates, optimization solver, KPI calculation, notification scheduler.

## 4. Tool gateway (MCP)
- MCP specification 2026-07-28 (stateless core) [VERIFIED-2026-12]; tools described in `contracts/mcp/tools.yaml` with JSON Schema inputs/outputs.
- Risk classes: R0 read; R1 low-impact reversible write (comments, tags, links); R2 operational write (work request/WO draft, reservation, schedule proposal); R3 high-impact (priority of safety-relevant work, ERP posting, strategy change, notification to external parties); R4 prohibited for agents (permit issuance, isolation confirmation, OT writes, authorization changes, autonomy changes).
- Every call: authenticated agent identity, on-behalf-of user, delegation id, tenant, scopes, idempotency key, `dry_run` option, rate limit, budget, schema-validated output, data-classification filter, audit entry, trace span.
- `dry_run` returns the diff and the policy decision without effects; the UI shows it on confirmation cards.
- Tools return **references plus bounded summaries**, never raw bulk data (CON-003).

## 5. Policy engine
Input: (agent, action class/tool, risk class, asset criticality, event severity, actor/delegation, tenant policy, time context). Output: `inform | propose | act | deny` with reason, required approver roles, expiry. Autonomy matrix: `agents/autonomy-matrix.yaml`. Deny by default; safety-critical never above `propose`. Delegations are scoped by action class, asset set, and time. Kill switch sets everything to inform/deny immediately and survives restarts.

## 6. Context engineering
- Deterministic context builder assembles minimal context from IDs: asset summary, recent events and indicators (features), open WOs, failure history summary, applicable FMEA entries, relevant procedure chunks with citations, stock, delegation state.
- Progressive disclosure: start from summaries and references; tools fetch details on demand.
- Token budgets per node; hard caps; summarization of long threads; context versioned and logged for replay.
- Memory types: episodic (case history), semantic (asset and failure knowledge in RAG), procedural (approved playbooks). Memory writes carry provenance, are validated, and are never auto-promoted from untrusted content (CON-012, CON-014).

## 7. Prompts, outputs, languages
- Prompts and playbooks are repository artifacts with versions, owners, and evals; changes follow the promotion pipeline.
- Structured outputs (Pydantic/JSON Schema); mandatory fields: evidence, confidence, uncertainty, alternatives; abstain when evidence is insufficient.
- Language: reasoning in a canonical internal language; rendering per recipient locale (en, zh-Hans, ar) using glossaries; safety-critical text only from approved templates (CON-030).

## 8. Model gateway
Provider-agnostic; routing by task class (small models for classification/extraction, stronger models for diagnosis and drafting); data-classification gating (OT-sensitive content only to approved on-prem models); budgets and rate limits per tenant; fallbacks; response caching where safe; model/version pinning; swaps require eval pass (CON-016, OQ-05).

## 9. Proposals
Schema `contracts/jsonschema/proposal.json`: id, agent/version, subject refs, evidence list (type, ref, summary), confidence, uncertainty notes, alternatives, proposed actions (tool calls with dry-run diffs), impact (cost, downtime, risk), required approvals, expiry, policy decision, language variants. Human decisions: approve, edit-and-approve, reject (reason codes), defer. Decisions feed feedback loops.

## 10. Learning loops (governed)
A: data and model loop (labels from WO outcomes; champion/challenger; shadow; temporal validation; drift). B: agent behavior loop (prompt/playbook/few-shot proposals optimized offline on golden sets; canary; human approval; rollback). C: system loop (code, permissions, safety rules, autonomy matrix): humans only via PR/ADR. Memory poisoning, optimizer hijacking, and self-reinforcing injection are explicit threats (arch 17). [RES: 2026 safety studies of self-evolving agents; practice of splitting proposal from promotion]

## 11. Evaluation
- Golden scenarios (`evals/scenarios`): inputs, expected properties, forbidden behaviors, rubrics; trajectory and tool-use checks; multilingual variants; adversarial injection cases; regression gate in CI; shadow and online metrics (acceptance, edit distance, time-to-decision, false-alarm rate, cost per resolved event).
- Release gate: no regression on safety scenarios; thresholds in `evals/metrics.yaml`.

## 12. OWASP Agentic Top 10 mapping (2026 edition; category names to confirm against the official list)
| Risk | Controls here |
|---|---|
| Agent goal hijack | Untrusted-content isolation, instruction hierarchy, output validation, policy gate, evals |
| Tool misuse and exploitation | Risk-classed tools, schemas, dry-run, rate limits, argument validators |
| Identity and privilege abuse | Per-agent identities, least privilege, delegation scoping, short-lived credentials |
| Agentic supply chain | Pinned models/tools/prompts, SBOM, signed artifacts, tool allow-list |
| Unexpected code execution | No code-exec tools for agents in v1; sandbox if ever added |
| Memory and context poisoning | Provenance, validation, quarantine, human-gated promotion |
| Insecure inter-agent communication | Single coordinator, typed messages, no free-form agent-to-agent channels in v1 |
| Cascading failures | Budgets, circuit breakers, loop guards, idempotency, bulkheads |
| Human-agent trust exploitation | Evidence and uncertainty display, no persuasive language, approval UX with diffs |
| Rogue agents | Kill switch, anomaly detection on agent behavior, audit, shadow comparison |

## 13. Failure and degradation
Model outage -> deterministic features continue; agents degrade to L0/L1 with banner. Tool failure -> retry with backoff, then surface to human. Loop detection and step caps. Budget exhaustion -> stop and ask. Policy service unavailable -> deny.

## 14. When to add another agent (checklist)
Add only if: distinct tool set or permissions; context isolation benefit measured; parallelism measured; eval shows gain over single agent; cost within budget; owner assigned.

## 15. Requirements
- **REQ-AGT-001** [P0|S3|T] Agents shall call only tools exposed by the gateway; static analysis and tests shall prove no direct data access (CON-010).
- **REQ-AGT-002** [P0|S3|T] The policy engine shall decide inform/propose/act/deny deterministically for every tool call; deny by default.
- **REQ-AGT-003** [P0|S3|T] Risk class R4 actions shall be impossible for agents under any configuration.
- **REQ-AGT-004** [P1|S3|T] Tools shall support `dry_run`, idempotency keys, schema-validated outputs, and rate limits.
- **REQ-AGT-005** [P1|S3|T] Graph state shall be checkpointed in Postgres; human approvals shall use interrupts and survive restarts.
- **REQ-AGT-006** [P1|S3|T] Every agent run shall be traceable (run, steps, tool calls, model calls) and replayable from checkpoints (CON-023).
- **REQ-AGT-007** [P1|S3|T] The context builder shall be deterministic, token-budgeted, and shall never include raw time-series.
- **REQ-AGT-008** [P1|S3|T] Proposals shall conform to the proposal schema and include evidence, confidence, alternatives, and expiry; no fabricated facts or sources (CON-070).
- **REQ-AGT-009** [P1|S4|T] Delegations shall be scoped, time-boxed, revocable, and enforced by the policy engine; revocation takes effect within 5 seconds [ASSUME].
- **REQ-AGT-010** [P0|S3|T] A kill switch shall set all agents to inform/deny and persist across restarts.
- **REQ-AGT-011** [P1|S3|T] The model gateway shall enforce data-classification routing and per-tenant budgets.
- **REQ-AGT-012** [P1|S3|T] Safety-critical text shall bypass LLMs and use approved templates (CON-030).
- **REQ-AGT-013** [P1|S3|T] Untrusted content shall be delimited, never executed as instructions; injection test suites shall run in CI.
- **REQ-AGT-014** [P1|S6|T] Improvement candidates shall follow evaluate, shadow, canary, human approval, promotion, rollback.
- **REQ-AGT-015** [P1|S3|T] Memory writes shall carry provenance and pass validation; memory from untrusted sources shall be quarantined until reviewed.
- **REQ-AGT-016** [P1|S3|T] Per-run budgets (tokens, tool calls, wall time, cost) shall be enforced with circuit breakers.
- **REQ-AGT-017** [P2|S4|T] Agent outputs shall be rendered in the recipient's locale with glossary adherence tests.
- **REQ-AGT-018** [P1|S3|T] Raising an autonomy level shall require recorded eval evidence and approval (CON-016).
- **REQ-AGT-019** [P2|S3|A] Adding an agent shall follow the checklist in section 14 and be recorded in an ADR.
