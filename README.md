# Agentic CMMS — Maintain OS

**An open-source CMMS/EAM foundation with a governed agent layer and an ERP-integration roadmap.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE) · [العربية](README.ar.md)

> **Project status:** `0.6.0-alpha.2` — local SQLite application profile. S0–S3 have a working, deliberately limited browser-based vertical slice; the full S0–S3 specification and all S4–S7 work are not complete. The product build has no native mobile application. This is not an industrial production system, a full ERP, a live OT gateway, or a generative multi-agent platform.

**Languages:** English, Arabic (RTL), Simplified Chinese.  
**License:** Apache License 2.0.

## Start the application

Requirements: Python 3.10+ and `make` (or run the Python command below). The default runtime has **no third-party Python, npm, PostgreSQL or Docker dependency**.

```bash
make bootstrap   # create/check the SQLite database
make dev         # start the local app on 127.0.0.1:8000
```

On Windows, run `run-local.ps1` from PowerShell (or `run-local.bat` from Command Prompt) instead of using Make. Open <http://127.0.0.1:8000>. The first start creates `./data/maintain-os.sqlite3` and synthetic demo records. Select one of the local roles:

| User | Purpose |
|---|---|
| `admin` | Tenant administrator and agent kill switch |
| `planner` | Work planning, PM, inventory and proposal decisions |
| `supervisor` | Work execution oversight and permit-state demonstration |
| `technician` | Assigned work, read-only asset/signal/inventory access |
| `requester` | Create and view own maintenance requests |

The product client is a single browser application for all roles; no native Android/iOS application is shipped. The role selector is passwordless **demo identity**, not authentication. The server binds to loopback by default and refuses a non-loopback bind while demo mode is enabled unless an explicit unsafe override is provided. Never expose demo mode to the public internet or use it with real plant data.

### Optional local-password mode

A local account-password mode is available for controlled testing. It is not OIDC/SSO or enterprise identity. To provision the seeded administrator from a trusted local console (no password is placed in shell history):

```powershell
$env:MAINTAIN_DEMO_MODE = 'false'
$env:MAINTAIN_COOKIE_SECURE = 'false'  # loopback HTTP only; do not use for remote access
$env:PYTHONPATH = 'runtime'
python -m maintain_os --db ./data/maintain-os.sqlite3 --set-password admin
python -m maintain_os --db ./data/maintain-os.sqlite3
```

The UI switches to username/password login automatically. Repeat `--set-password` for each local account that needs password access (for example, `planner` or `technician`). In local-password mode only (account administration is disabled in passwordless demo mode), an administrator can create tenant users, change role/locale, disable or re-enable accounts and reset passwords. Creation and reset return a random temporary password once; the user must change it before entering the workspace. The one-time secret is excluded from audit and idempotency storage. A reset revokes all active sessions for that account. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; after five failed attempts an account is temporarily locked for 15 minutes. For access beyond loopback, put the server behind an HTTPS reverse proxy and keep `MAINTAIN_COOKIE_SECURE=true` (the default in password mode). Do not turn off Secure cookies on a network interface. This local password mechanism still lacks MFA, OIDC/SSO, account recovery, breached-password screening and enterprise lifecycle controls; it is not a production identity provider.

Equivalent command without Make:

```bash
PYTHONPATH=runtime python3 -m maintain_os --db ./data/maintain-os.sqlite3
```

To create a verified online backup, run `PYTHONPATH=runtime python3 -m maintain_os --db ./data/maintain-os.sqlite3 --backup ./backups/maintain-os.sqlite3`. To reset the demo, stop the server and remove `data/maintain-os.sqlite3` together with any `-wal` / `-shm` sidecar files, then start it again.

## What works in this release

| Slice | Working local implementation | Important boundary |
|---|---|---|
| S0 — foundation | SQLite persistence, synthetic tenant, role-based authorization, expiring hashed sessions, optional PBKDF2 local-password login with lockout and reset revocation, tenant-scoped queries, append-only SHA-256 audit chain, request IDs, API problem responses and idempotent inventory movement | No OIDC/MFA, account recovery, PostgreSQL RLS, general migration rollback or HA database |
| S1 — CMMS | Versioned asset hierarchy, work requests, guarded work orders, permit precondition, due PM generation, stock receipts/issues/reservations, web labor capture and EN/AR/ZH UI | No native mobile app, complete workforce, documents, procurement, finance or full EAM scope |
| S2 — OT and condition | Signal catalogue, sample ingestion, source dedupe, quality/late-data handling, high/low-side threshold events and deterministic simulator | Sample/simulator only; no OPC UA, Modbus, MQTT, PLC, SCADA or DCS adapter; no OT write path |
| S3 — agents | Deterministic multi-role workflow, read-only tool allow-list, evidence records, kill switch and human proposal approval | No LLM, LangGraph, MCP server, RAG or autonomous field action; approval creates a draft work order only |

The current regression suite contains 44 unit/HTTP integration and CLI smoke tests. These cover v1-to-v3 and v2-to-v3 SQLite migrations, backup integrity, atomic idempotency, asset/work-order optimistic concurrency, reservations and labor capture, low-side signal alarms, agent-run scope, and the end-to-end event-to-approved-work-order-draft path. The UI visibly states that this software is **not a Safety Instrumented System (SIS)** and must not replace, acknowledge, suppress or modify native SCADA/DCS alarms or protections.

See [`docs/implementation-status.md`](docs/implementation-status.md) for a detailed code-versus-specification map and outstanding requirements. Full S0–S3 exit gates are not met. The requested browser-only scope is recorded in proposed [ADR-0027](docs/adr/ADR-0027-browser-only-client-scope.md); CON-062 still calls for offline field workflows and requires formal governance resolution. This alpha does not claim to satisfy CON-062.

## Verification

From the repository root:

```bash
make dev-deps  # one-time install of YAML/JSON Schema validation tools
make check
make sbom
# or see each stage individually:
make lint test test-contract eval spec-lint coverage sbom
```

`make check` performs Python compilation, JavaScript syntax validation when Node is available, standard-library unit/HTTP integration tests, contract parsing, selected agent safety evaluations, and specification lint/coverage checks. The application itself does not require these development tools; install them once with `make dev-deps` to run the repository-wide checks. `make sbom` writes a CycloneDX SBOM for the **stdlib-only local runtime profile**; it does not inventory the optional legacy Node app.

The tests include tenant isolation, requester and technician scoping (including agent gateway reads), work-order transitions and permit gates, PM generation, inventory idempotency and stock limits, signal dedupe/quality/late data, audit immutability, agent kill switch, proposal approval creating a draft only, and HTTP/static asset smoke tests. Passing these tests is not a browser accessibility, penetration, load, plant integration or safety certification.

## Architecture and ADRs

The default demonstration runtime is documented in [ADR-0026 — SQLite local runtime profile](docs/adr/ADR-0026-sqlite-local-runtime-profile.md). It is deliberately a single-node evaluation profile and **does not replace** the target production architecture decision: PostgreSQL with database-enforced tenant isolation remains the intended direction unless a future ADR changes it.

The repository also retains [`apps/web/`](apps/web/) — a previous Next.js + TypeScript + Drizzle + PostgreSQL vertical slice. It is a non-default reference application and is not exercised by `make dev` or the local-runtime test result. It is browser-based as well; there is no native mobile application. The transition is documented by [ADR-0025](docs/adr/ADR-0025-web-runtime-vertical-slice.md) and ADR-0026. The Compose files and `make web-*` targets apply only to that optional reference application, not to the lightweight local runtime.

The target architecture remains a deterministic CMMS core plus a controlled tool gateway, bounded agents and human approval. An LLM must never own work-order state transitions, PM due dates, inventory arithmetic, permit issuance, authorization, or financial posting. OT remains read-only. Agents do not have direct database or field-system access.

## Repository map

- `runtime/maintain_os/` — default Python + SQLite runtime and browser UI.
- `runtime/tests/` — standard-library unit and HTTP integration tests.
- `specs/S0`–`S7/` — target implementation slices, task contracts and acceptance gates.
- `docs/` — vision, constitution, architecture, domain modules, UX, ADRs, risks and implementation status.
- `contracts/` — target OpenAPI, AsyncAPI, JSON Schema, SQL and MCP contracts.
- `agents/` — agent cards and autonomy matrix.
- `evals/` — golden scenarios and evaluation rubrics.
- `apps/web/` — optional legacy Next.js browser reference slice (not part of the default runtime).
- `AGENTS.md` — instructions for human and coding-agent contributors.

## Contributing

Read [`AGENTS.md`](AGENTS.md), [`docs/02-constitution.md`](docs/02-constitution.md), and [`CONTRIBUTING.md`](CONTRIBUTING.md). Preserve requirement IDs, update tests and evidence, and do not weaken safety, access-control or audit controls. Before adding dependencies, review licenses and update the SBOM.

## License and third-party software

This project is licensed under Apache-2.0; see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). The default local runtime uses only the Python standard library. The optional `apps/web` reference slice has a separate Node dependency tree; review its package licenses and publish a complete SBOM before distributing a build of that app.
