# Master Index and Reading Guide

This package is **one logical specification** stored as modular files with stable IDs. A build step (`tools/spec_lint.py --bundle`, slice S0) can concatenate it into a single-file edition for human reading. Coding agents should **not** load everything; they follow the read order in `AGENTS.md`.

## 1. Document map

| # | Document | Purpose |
|---|---|---|
| 01 | `01-vision-scope.md` | Vision, personas, scope tiers, non-goals, success metrics |
| 02 | `02-constitution.md` | Non-negotiable rules `CON-*` |
| 03 | `03-glossary.md` | Specialized terms |
| 04 | `04-standards-and-references.md` | Standards map with verification status |
| 10-26 | `architecture/` | System context, layers, domain model, data, OT, agents, ERP, security, UX, mobile, ops, NFR, i18n, testing, licensing, risks, roadmap |
| D01-D26 | `domain/` | Functional specification by module, with `REQ-*` |
| UX-01..08 | `ux/` | Information architecture, workspaces and chat fusion, asset command center, role workspaces, design system, screen inventory, agent UI registry, prototype and design assets |
| design | `../design/`, `../packages/design-tokens/` | Visual reference prototypes and token source |
| ADR-* | `adr/` | Decisions |
| S0-S7 | `../specs/` | Slice specifications and tasks |
| contracts | `../contracts/` | OpenAPI, AsyncAPI, JSON Schema, SQL, MCP tools |
| agents | `../agents/` | Agent cards, autonomy matrix |
| evals | `../evals/` | Golden scenarios `SCN-*` |

## 2. ID scheme (stable, never reused)

| Prefix | Meaning | Defined in |
|---|---|---|
| `CON-nnn` | Constitution rule | `02-constitution.md` |
| `REQ-<MOD>-nnn` | Requirement. Tag: `[P0..P3 \| S0..S7 \| T/A/I/D]` = priority, slice, verification (Test, Analysis, Inspection, Demonstration) | `domain/*.md`, `architecture/*.md`, `ux/*.md` |
| `ADR-nnnn` | Architecture decision | `adr/` |
| `SCN-nnn` | Golden evaluation scenario | `evals/scenarios/` |
| `AGT-nn` | Agent | `agents/cards/` |
| `TOOL-<area>-nn` | MCP tool | `contracts/mcp/tools.yaml` |
| `EVT-<area>-nn` | Domain or OT event type | `contracts/asyncapi/` |
| `SET-<area>-nnn` | Configurable setting | `domain/D24-settings-catalog.md` |
| `SCR-<area>-nnn` | UI screen | `ux/UX-06-screen-inventory.md` |
| `RISK-nn` | Risk | `architecture/25-risk-register.md` |
| `OQ-nn` | Open question | `decisions/OPEN-QUESTIONS.md` |

Module codes: AST assets, REL reliability, PMP preventive programs, DEM work demand, WOR work orders, PLN planning and scheduling, FLD field execution, INV inventory, PRC procurement, WFR workforce, QAL inspection/calibration/quality, SAF safety, CMN condition monitoring and OT, KPI analytics, DGM data governance, COL collaboration and notifications, DOC documents, ADM administration, AGT agents, ERP integration, FIN cost and budget, LUB lubrication and oil analysis, ENE energy and utilities, TPM operator care, WAR warranty, RBI inspection integrity, SHD shutdowns, CTR contractors, TWN digital twin, EXT extensibility, SEC security, UXD user experience, I18 localization, NFR non-functional, OPS operations, PLT platform.

## 3. Evidence labels (as in the source reference)

`[STD]` standard clause or definition. `[PRAC]` widely accepted practice. `[RES]` research evidence. `[VEND]` vendor documentation. `[ASSUME]` working assumption to validate. `[VERIFIED-2026-12]` confirmed against an official source during this project's December 2026 research. `[UNVERIFIED]` carried from source documents, not independently checked. Numeric targets in this package are **initial targets** unless labelled otherwise and must be validated in slice gates.

## 4. Normative language

MUST, MUST NOT, SHOULD, SHOULD NOT, MAY follow RFC 2119 / RFC 8174 (uppercase only). Requirements use "shall" with a priority tag; priority P0 = constitutional or safety-critical, P1 = release-blocking for its slice, P2 = important, P3 = later.

## 5. Source lineage

This package integrates three source documents:
1. *ERP-Embedded CMMS Maintenance and Reliability Master Reference v1.0* (domain knowledge).
2. *Adaptive Hybrid Agentic Engineering Platform* (agent platform patterns: control/execution/data planes, quality gates, ADR/risk discipline, security, AgentOps). Re-scoped: its software-factory platform is **not** built; its in-product agent runtime patterns are adopted.
3. *UPEIS Master Blueprint* (spec-for-coding-agents method: depth profiles, evidence ladder, task contracts, ready-to-code gates). Compressed into a repository structure.

`docs/traceability/source-coverage.md` is a maintained thematic map from the source strands to the current repository modules. Requirement-level traceability is handled by stable `REQ-*` IDs and slice task contracts; the thematic map is not a line-by-line equivalence claim.
