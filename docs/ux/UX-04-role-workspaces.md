# UX-04 — Role-Based Workspaces

Each role gets a default layout composed from the same module widgets (SET-UXD-001). All roles have the agent dock.

| Role | Landing workspace | Primary widgets | Typical agent interactions |
|---|---|---|---|
| Maintenance manager | Control Tower | Decisions queue, plant health, backlog weeks, PM compliance with guardrails, cost vs budget, alert budget, agent performance | "What needs my decision?", "Summarize last night", "Why did backlog grow?", delegate classes of low-risk actions |
| Planner | Planning board | Backlog by readiness, work packages, job plan drafts, parts gaps, permit prep, proposals | "Draft a work package for WO-xxxx", "What blocks readiness?", "Find similar jobs" |
| Scheduler / supervisor | Schedule board | Capacity by craft/shift, drag-and-drop schedule, break-ins, crew status, solver proposals | "Propose next week's schedule", "What if we lose crew B?" |
| Technician | Browser My work workspace | Assigned tasks, procedures, safety, parts, scan, voice, chat | "Show the procedure", "What spare fits?", "Log this finding" |
| Machine operator | Operator panel (kiosk/tablet) | Machine status, care checklists, quick request, condition alerts for my machines, shift notes | "Report an abnormality", "What did maintenance do on this machine?" |
| Reliability engineer | Reliability workspace | Bad actors, repeat failures, FMEA/strategy governance, event outcomes, model performance, analytics | "Compare failure modes across pumps", "Propose PM changes" |
| Storekeeper / material planner | Stores workspace | Reservations, stock-outs, counts, requisitions, kits, rotables | "Which jobs are at risk from stock?", "Draft a requisition" |
| Procurement officer | Requisition inbox | ERP status, vendor lead times, drafts from agents | "Status of PR-xxxx" |
| EHS / permit authority | Permits and isolations | Active permits, conflicts, stop-work flags, impairments, incidents | "Check permit completeness" (L1), "Show simultaneous operations" |
| Quality / calibration officer | Calibration workspace | Due/overdue instruments, out-of-tolerance impacts, NCR/CAPA | "What is impacted by this OOT result?" |
| OT / automation engineer | Machine Tracking | Gateways, sources, bindings, signal quality, alarms mirror, models | "Propose bindings for this tag list", "Why is this signal stale?" |
| Executive | Executive dashboard | KPIs, risk, cost, trends, shutdown status | "Summarize maintenance performance this quarter" |
| Contractor | Restricted web portal | Assigned jobs, permits, inductions, documents | Limited, scoped Q and A |
| Administrator / data steward | Admin and data governance | Settings, users, jobs, integrations, data quality, retention | "Which sites lack failure coding?" |
| Auditor | Audit explorer | Audit trail, agent runs, approvals, evidence packs | Read-only exploration |

## Requirements
- **REQ-UXD-401** [P1|S1|D] Default workspaces per role shall exist and be configurable (SET-UXD-001).
- **REQ-UXD-402** [P1|S1|T] Widgets shall be permission-aware and shall not reveal data a user cannot access.
- **REQ-UXD-403** [P1|S4|D] The operator panel shall run on shared kiosks with minimal inputs, large targets, and no access beyond assigned machines.
- **REQ-UXD-404** [P1|S1|D] Contractor views shall be restricted to assigned work, documents, permits, and induction status.
