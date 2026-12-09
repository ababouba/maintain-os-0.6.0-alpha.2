# UX-01 — Information Architecture and Navigation

## 1. Navigation model
Three coordinated surfaces: the **icon rail** (modules, always visible), the **workspace** (module content), and the **agent dock** (chat, always visible). The command palette (Ctrl/Cmd K) searches entities, screens, settings, and commands, and falls back to "ask the agents".

## 2. Icon rail (primary modules, top to bottom)
| Icon | Module | Sub-navigation (secondary tabs) | Domain |
|---|---|---|---|
| Tower | Control Tower | My day, Decisions, Plant health, Alerts, Shift | D14, D13 |
| Assets | Assets and Equipment | Hierarchy, Equipment, Classes, BOMs, Meters, Criticality, Warranty, MOC | D02 |
| Machines | Machine Tracking (OT) | Plant Health Map, Signal Explorer, PLC console, Sensors, Gateways, Events and incidents, OT data quality, Models | D13, D23 |
| Work | Work Management | Requests, Work orders, Board, My work, Emergency, Templates | D05, D06 |
| Plan | Planning and Scheduling | Backlog, Readiness, Schedule, Capacity, Shutdowns, Job plans | D07 |
| PM | Preventive Programs | Plans, Forecast, Routes, Triggers and meters, Compliance | D04 |
| Reliability | Reliability Engineering | Failure taxonomy, FMEA/RCM, Strategies, RCA, Bad actors, Analytics, Reviews | D03 |
| Stores | Inventory and Procurement | Items, Stock, Reservations, Counts, Kits, Rotables, Requisitions, Vendors | D09 |
| People | Workforce and Contractors | Crews, Skills and certifications, Capacity, Tools, On-call, Contractors | D10 |
| Quality | Inspection and Calibration | Inspections and rounds, Instruments, Calibrations, NCR/CAPA, Tests | D11 |
| Safety | Safety and Permits | Permits, Isolations, Hazards, Stop-work, Incidents, MOC | D16 |
| Lube/Energy | Disciplines | Lubrication, Oil analysis, Energy, Operator care, Warranty | D21 |
| Integrity | Integrity (optional) | Equipment registry, TML, RBI plans, Statutory calendar | D22 |
| Finance | Cost and Budget | Estimates, Actuals, Budgets, Lifecycle cost | D20 |
| Knowledge | Documents and Knowledge | Library, Procedures, Lessons learned, Search | D18 |
| Insights | Analytics and Reports | KPIs, Dashboards, Reports, Benchmarks | D14 |
| Agents | Agent Hub | Proposals, Agents, Autonomy, Delegations, Runs, Evals, Memory, Models, Prompts | D19 |
| Integrations | Integration Console | ERP ledger, Adapters, Mapping studio, Webhooks, Plugins | D12, D25 |
| Data | Data Governance | Quality, Code sets, Duplicates, Migration, Retention | D15 |
| Settings | Administration | Settings catalog, Profiles, Users and roles, Audit, Jobs, Health | D24, D01 |

The rail shows icons with labels on hover/focus and expands to labeled mode; items are role-filtered and user-reorderable (SET-UXD-001).

## 3. Cross-cutting UI regions
Top bar: command palette, site selector, OT status (read-only badge, signal counts, stale count), alert-budget indicator, role switch (for users with multiple roles), delegation indicator, language, notifications, profile. Status bar: UNS broker, gateways online, sync state, autonomy matrix version, eval gate status, alert budget, build version.

## 4. Requirements
- **REQ-UXD-101** [P1|S1|D] The rail shall expose the modules above, filtered by permission and profile, with keyboard navigation and accessible names.
- **REQ-UXD-102** [P1|S1|T] Every screen has a stable route, is deep-linkable, and restores context (filters, selection, tab) after reload.
- **REQ-UXD-103** [P1|S1|T] The command palette shall search entities, screens, settings, and commands, and shall support "ask the agents" with the current context.
- **REQ-UXD-104** [P1|S2|D] The top bar shall always show the read-only OT badge and stale-signal count when OT is configured.
