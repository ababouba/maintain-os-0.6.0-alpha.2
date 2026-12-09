# UX-08 — Prototype, Design Assets, and UI Traceability

The repository ships visual reference prototypes and the token source so that the interface, the specification, and the code stay one coherent project. Prototypes are **references with sample data**, not production code and not the source of truth: the specification (UX-01..UX-07) and `packages/design-tokens/tokens.json` are.

## 1. Assets
| Asset | Path | Shows |
|---|---|---|
| Desktop workspace prototype | `design/prototype/desktop-workspace.html` | Shell (top bar, 20-module icon rail, status bar), always-visible agent dock with typed cards and context chips, Asset Command Center overview (SCR-AST-003) for one pump with signal chart, PLC state, bound sensors/signals, work, strategy, and parts |
| Design tokens | `packages/design-tokens/tokens.json` | Colors (light, dark, chrome), type scale, spacing, radius, shadow, layout, motion, contrast pairs |
| Design system spec | `docs/ux/UX-05-design-system.md` | Rules and component registry |

Open the browser workspace prototype in a browser. Fonts load from a public font service in the prototype only; production bundles fonts locally (including air-gapped installs). No native/mobile prototype is shipped.

## 2. Mapping from prototype regions to the specification
| Prototype region | Specification | Requirements |
|---|---|---|
| Icon rail (20 modules) | UX-01 section 2 | REQ-UXD-101, REQ-UXD-801 |
| Top bar (site, OT read-only badge, alert budget, role, delegation, language, inbox, profile) | UX-01 section 3 | REQ-UXD-104, REQ-COL-010, REQ-COL-011 |
| Agent dock: agents row, autonomy badge, trace line, citations, ProposalCard, chips, composer with context chips | UX-02, UX-07 | REQ-UXD-201..205, REQ-UXD-701 |
| Asset header chips (condition, criticality, PLC state, edge status) and tabs | UX-03 section 1 | REQ-UXD-301, REQ-CMN-060 |
| Signal chart with baseline, alert threshold, and agent-event marker | UX-03 section 2 | REQ-UXD-302, REQ-UXD-306 |
| Machine state (PLC via OPC UA), bound signals table with source and quality | UX-03, D13 | REQ-CMN-030, REQ-CMN-005 |
| Status bar (UNS, gateways, sync, matrix version, eval gate, alert budget, build) | UX-01 section 3 | REQ-UXD-104 |

## 3. Consistency rules (checked by `make spec-lint`)
1. Every module in the UX-01 rail table appears in the desktop prototype with the same accessible name.
2. Required top-bar and status-bar items from UX-01 section 3 are present.
3. Every hex color used by the shipped browser prototype is a token in `tokens.json`.
4. Token contrast pairs are recomputed; pairs marked `expected_pass` meet their minimum, and documented exclusions still fail as documented.
5. The browser prototype displays the read-only OT statement; Arabic localization and RTL behavior are checked in the runtime dictionaries and layout.

## 4. Next prototypes to produce (priority order, before their slices start)
Signal Explorer and Plant Health Map (S2), Event and Incident Inbox (S2), Proposals Inbox and policy simulator (S3), Planner backlog and Schedule board (S4), Work order detail (S1), Control Tower (S1), Operator panel kiosk (S4), Chinese-language variant of the dock (S3).

## 5. Requirements
- **REQ-UXD-801** [P1|S0|T] Prototype shell regions shall match UX-01/UX-02 (rail modules, top-bar and status-bar items); spec-lint shall fail on drift.
- **REQ-UXD-802** [P1|S0|T] Token contrast pairs shall be recomputed in CI from `tokens.json`; colors used by prototypes and components shall be tokens.
- **REQ-UXD-803** [P2|S1|I] As screens are implemented, each shall reference its `SCR-*` id in its route manifest and tests; the corresponding prototype region is then retired or linked to the implementation.
- **REQ-UXD-804** [P2|S1|D] Each slice shall include a design review and usability test with representative roles; notes are stored in `docs/ux/research/`.
- **REQ-UXD-805** [P2|S2|D] Prototypes for the next priority screens (section 4) shall be delivered and reviewed before their slice starts.
