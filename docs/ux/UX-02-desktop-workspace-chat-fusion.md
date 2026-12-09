# UX-02 — Desktop Workspace and Chat–CMMS Fusion

## 1. Layout (desktop, 1280 px and up)
```
+--------------------------------------------------------------------------------+
| Top bar: command palette | site | OT badge | budget | role | delegation | lang  |
+----+---------------------------------------------------+-----------------------+
| R  | Workspace (classic module views)                  | Agent dock (chat)      |
| A  |  - page header, tabs, filters                     |  - agent status row    |
| I  |  - tables, boards, charts, forms                  |  - conversation        |
| L  |  - side panels (entity quick view)                |  - embedded cards      |
|    |                                                   |  - composer + context  |
+----+---------------------------------------------------+-----------------------+
| Status bar: UNS | gateways | sync | autonomy matrix vX | evals | alert budget    |
+--------------------------------------------------------------------------------+
```
The agent dock is **always visible** (default width 456 px, resizable 360-720, collapsible to a slim bar, detachable to a second window). Below 1280 px it becomes an overlay panel. At narrow browser widths it becomes a full-screen web overlay.

## 2. The fusion model
1. **Shared WorkspaceContext**: current site, selection (assets, work orders, events, proposals), filters, time window, role, locale. The composer shows **context chips** (for example `@Pump P-204`, `Plant 2`, `Last 7 days`). Selecting rows in any module adds or replaces chips; chips are removable.
2. **Ask about this**: every entity page and table row has an "Ask" action that opens the dock with that entity as context and a suggested prompt.
3. **Chat-driven navigation**: agent answers include **deep links and highlight actions** ("Open Signal Explorer for P-204 with DE vibration and bearing temperature"); one click updates the workspace without losing the conversation.
4. **One action layer**: buttons, bulk actions, slash commands, and agent proposals all call the same command API/tool gateway with the same permission checks, confirmations, and audit. A chat action never has more power than the user plus the delegation.
5. **Cards over paragraphs**: agent output is structured, typed cards (UX-07) grounded in system-of-record data with drill-through. Free-form HTML from models is never rendered.
6. **Diff before commit**: any mutation shows a dry-run diff card (what changes, which policy applies, who must approve) and requires explicit confirmation unless delegated.
7. **Evidence everywhere**: each claim links to sources (signals, work orders, documents with page and revision). Confidence and uncertainty are shown; the agent can say "I don't know".
8. **Autonomy visibility**: each card shows the agent, autonomy level, and policy decision; a persistent indicator shows active delegations with one-click revoke.
9. **Progressive depth**: summary card -> side panel -> full module page, same entity.
10. **Safety posture**: safety-critical content uses approved templates visually marked as such; permit/isolation state shows source and staleness.

## 3. Chat dock anatomy
- **Header**: agents row (Triage, Diagnosis, Planner, Reliability, Parts, Comms, Data quality, and others as active), autonomy badge for the session, settings, history, new thread, pin, detach.
- **Thread list** (collapsible): pinned, recent, per-entity threads (threads anchored on work orders and assets appear in both places).
- **Conversation**: user messages, agent messages with "worked for N s, K tools, M sources" expandable trace, embedded cards, inline citations, feedback (useful / not useful with reasons), and retry with different scope.
- **Composer**: multiline, context chips, slash commands (`/create`, `/explain`, `/compare`, `/schedule`, `/find`, `/summarize`, `/delegate`, `/handover`, `/report`), @mentions for people/assets/work orders, attachments (photo, document, log), voice input, language toggle, send; suggested follow-ups chips.
- **Footer notice**: "Agents read OT and never write to it. Every action is audited."

## 4. Interaction patterns
Approve/Edit/Reject on proposal cards with required reason on reject; multi-select proposals for bulk approval with confirmation summary; snooze/defer; delegate with scope and duration; "show me why" opens evidence drawer; "simulate" runs the policy simulator; keyboard shortcuts for the dock (focus, send, next proposal, approve with confirm).

## 5. Responsiveness and modes
Comfortable/compact density; light/dark; reduced motion; high contrast; RTL mirroring for Arabic including dock side (dock stays on the inline-end side); CJK typography adjustments.

## 6. Requirements
- **REQ-UXD-201** [P0|S3|T] The agent dock is always available on desktop and shares WorkspaceContext with modules (REQ-UXD-001).
- **REQ-UXD-202** [P1|S3|T] Context chips reflect selection and are editable; the context sent to agents is exactly what chips show plus policy-derived minimal data.
- **REQ-UXD-203** [P1|S3|T] Agent answers may include navigation actions; executing one updates the workspace without leaving the conversation.
- **REQ-UXD-204** [P0|S3|T] Mutations from chat show dry-run diff cards and policy decisions before confirmation.
- **REQ-UXD-205** [P1|S3|T] Each claim has citations; absence of evidence yields an explicit uncertainty statement.
- **REQ-UXD-206** [P1|S4|T] Active delegations are visible persistently with one-click revoke.
- **REQ-UXD-207** [P1|S3|T] The dock supports resize, collapse, detach, thread history, per-entity threads, and slash commands.
- **REQ-UXD-208** [P1|S3|T] Bulk approval of proposals requires a summary and explicit confirmation and respects per-proposal permissions.
- **REQ-UXD-209** [P2|S3|T] Feedback controls on every agent output feed REQ-AGT-111.
- **REQ-UXD-210** [P1|S1|T] The dock mirrors correctly in RTL and remains on the inline-end side.
