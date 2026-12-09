# UX-07 — Agent UI Component Registry (Generative UI Contract)

Agents never emit HTML. They emit **typed payloads** validated against JSON Schemas (`contracts/jsonschema/ui-*.json`) that render as registered components. Unknown types degrade to safe text. Data inside cards is fetched from systems of record by reference id at render time where possible.

| Component | Purpose | Key fields | Actions |
|---|---|---|---|
| ProposalCard | Recommendation needing a decision | title, agent, autonomy, confidence, evidence refs, alternatives, impact, required approvals, expiry | Approve, Edit, Reject, Defer, Delegate, Simulate |
| EvidenceDrawer | Show why | evidence list with type, ref, excerpt, page/revision | Open source, Copy citation |
| DiffCard | Dry-run of a mutation | entity, field changes, policy decision | Confirm, Cancel |
| WorkOrderDraftCard | Draft WO or package | scope, operations, parts, skills, permits, estimate | Create draft, Edit, Open |
| ScheduleDiffCard | Proposed schedule changes | moved items, KPI impact, constraint explanations | Accept, Edit, Reject |
| PartsAvailabilityCard | Stock and substitutes | item, available, reserved, lead time, substitutes | Reserve (dry-run), Draft requisition |
| SignalChartCard | Compact signal chart | signal refs, window, markers, baseline | Open in Signal Explorer |
| ComparisonTable | Compare assets or periods | columns, metrics | Open |
| IncidentCard | Grouped events | contributors, timeline, status | Assess, Merge |
| NoticePreviewCard | Messages queued by Comms | audience, languages, channel, template version | Approve, Edit, Cancel |
| KpiSummaryCard | KPI snapshot with guardrail pair | definition version, values | Open definition |
| CitationChip | Inline source | label, ref | Open |
| TraceDisclosure | Agent trace summary | steps, tools, time, cost | Open run console |
| NavigationAction | Deep link into workspace | route, params, highlight | Navigate |

## Requirements
- **REQ-UXD-701** [P0|S3|T] Components shall validate against their JSON Schemas; invalid payloads render as safe text and raise a telemetry event.
- **REQ-UXD-702** [P1|S3|T] All actions on cards shall invoke the same command API/tool gateway paths with policy checks (REQ-UXD-002).
- **REQ-UXD-703** [P1|S3|T] Card text is localized; safety-critical text only from approved templates (CON-030).
- **REQ-UXD-704** [P1|S3|T] Card interactions shall be fully keyboard accessible and announced to assistive technology.
