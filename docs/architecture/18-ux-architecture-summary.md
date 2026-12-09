# 18 — UX Architecture Summary

Detailed UX specification is in `docs/ux/` (UX-01..UX-07). This document states the architectural consequences.

## 1. Fusion model: chat is the steering wheel, modules are the dashboard
- **One context object** (`WorkspaceContext`: tenant, site, selected entities, filters, role, locale, time window, active proposal) is shared by the chat panel and the module views. Selecting a machine in any view adds it to chat context; chat actions can navigate and highlight in the workspace.
- **One action layer**: buttons in modules, quick actions, and chat commands all call the same command API (and for agents, the same tool gateway) with the same permissions, confirmations, and audit.
- **Generative UI with typed components**: agents return structured payloads that render as predefined components (proposal card, signal chart, WO draft, schedule diff, parts availability, comparison table), grounded in system-of-record data with drill-through to source. No free-form HTML from models.
- **Progressive depth**: the same entity is reachable as a chat answer, a card, a side panel, or a full module page.

## 2. Shell
Browser workspace: top bar (global search/command palette, OT status, role, delegation, language), icon rail (modules), center workspace (classic CMMS views), right dock (agent chat, resizable, collapsible), bottom status bar (UNS, gateways, autonomy matrix version, eval gate, alert budget). Technician tasks use a role-scoped browser workspace and responsive layouts; there is no separate native mobile application or offline client. Role workspaces compose widgets differently.

## 3. Frontend architecture
React + TypeScript SPA; route-per-module with code splitting; server-state via TanStack Query; local UI state minimal; real-time via SSE/WebSocket subscriptions (signals, events, proposals, chat tokens via AG-UI); virtualized tables; chart layer (uPlot for dense time-series, ECharts for dashboards); diagram layer (React Flow); map/floorplan layer (MapLibre and SVG floorplans); design tokens (UX-05); i18n and RTL by logical properties; accessibility testing in CI; optional desktop shell (Tauri/Electron) wrapping the same SPA.

## 4. Requirements
- **REQ-UXD-001** [P0|S1|T] A shared `WorkspaceContext` shall connect module views and chat; selection in a module shall appear as a context chip in chat.
- **REQ-UXD-002** [P0|S3|T] Chat actions and module actions shall use the same command API/tool gateway, permission checks, and confirmation flows.
- **REQ-UXD-003** [P1|S3|T] Agent outputs shall render only through the typed component registry; unknown components shall degrade to safe text.
- **REQ-UXD-004** [P1|S1|T] The desktop shell shall provide the rail, top bar, status bar, and resizable chat dock described in UX-02.
- **REQ-UXD-005** [P1|S1|T] Every module screen shall be reachable by keyboard and command palette.
