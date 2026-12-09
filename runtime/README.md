# Maintain OS — local SQLite runtime

The default runnable application is a dependency-free Python 3.10+ HTTP server using the standard library and SQLite. The only product client is a same-origin browser application for all roles. No PostgreSQL, Docker, Node.js, npm, or third-party Python package is required for this local profile. No native Android/iOS or React Native/Expo app is shipped.

## Run

From the repository root:

```bash
make bootstrap
make dev
```

On Windows, run `run-local.ps1` or `run-local.bat` from the repository root. Open `http://127.0.0.1:8000`. The first start creates `./data/maintain-os.sqlite3` and synthetic demo records. Choose `admin`, `planner`, `supervisor`, `technician`, or `requester` on the sign-in screen. The passwordless role selector is strictly a local demonstration feature. By default, the server refuses a non-loopback bind while demo mode is enabled.

Equivalent command:

```bash
PYTHONPATH=runtime python3 -m maintain_os --db ./data/maintain-os.sqlite3
```

To enable optional local-password login, provision a password from the trusted machine console (the password is read with terminal echo disabled):

```powershell
$env:MAINTAIN_DEMO_MODE = 'false'
$env:MAINTAIN_COOKIE_SECURE = 'false'  # loopback HTTP only
$env:PYTHONPATH = 'runtime'
python -m maintain_os --db ./data/maintain-os.sqlite3 --set-password admin
python -m maintain_os --db ./data/maintain-os.sqlite3
```

Run `--set-password USERNAME` for each account that should be able to sign in. Password resets revoke that user's active sessions. For remote use, run behind an HTTPS reverse proxy and keep `MAINTAIN_COOKIE_SECURE=true`; the built-in HTTP server does not terminate TLS.

Repository-wide contract/specification checks use development-only PyYAML and jsonschema packages: run `make dev-deps` before `make check`. They are not imported by the local application runtime.

## Runtime capabilities

- **S0 subset:** SQLite schema v4, data-preserving v1→v2→v3→v4 migrations, UUIDv7 identifiers, tenant-scoped repositories, five demo roles, passwordless loopback demo sessions, optional salted PBKDF2-HMAC-SHA256 local passwords, account lockout, session revocation, administrator user creation/role/locale/enable-disable/reset controls in local-password mode only (disabled in passwordless demo mode), forced first-login password rotation, request IDs/problem responses, rate limiting, append-only SHA-256 audit chain, outbox records, mandatory HTTP idempotency key, atomic domain-write/replay transaction and optimistic concurrency for assets/work orders.
- **S1 subset:** tenant-scoped asset hierarchy create/update, work requests and conversion, guarded work-order state machine, permit precondition gate, preventive plans and due generation, inventory receipts/issues/returns, reservations and issue/release decisions, web-based labor/time capture, and EN/AR/ZH browser UI.
- **S2 subset:** tenant-scoped signal catalogue, sample ingestion, source identity dedupe, quality flags, late-sample handling, configurable high/low warning and alarm thresholds, persistent event dedupe, and deterministic simulator scenarios.
- **S3 subset:** deterministic Triage/Diagnosis/Work Planner/Parts/Safety/Concierge workflow, internal read-only gateway allow-list, role permission parity, bounded tool calls, run/step history, kill switch, structured evidence, and human approval that creates a **draft** work order only.

## Explicit limitations

This is a local single-node alpha runtime, not an industrial production deployment. The demo login is passwordless. Local password mode stores salted PBKDF2-HMAC-SHA256 hashes, rate-limits login attempts, locks accounts temporarily after repeated failures, and supports tenant-admin lifecycle management. Temporary passwords are shown once and must be rotated before application access; they are excluded from audit/idempotency storage. OIDC/SSO, MFA, ABAC/step-up, account recovery and a production identity provider remain unimplemented. SQLite is not a substitute for PostgreSQL RLS, multi-node HA, high-volume historian ingestion, automated backup retention/restore drills or production migration rollback. See ADR-0026.

The product build is browser-only. There is no native mobile app, native SQLite client database, device MDM, offline command queue, push service, or background synchronization. The current online browser runtime does not satisfy the constitution's CON-062 offline-field requirement; see proposed ADR-0027. This repository has not changed the constitution.

OT integration is sample/simulator ingestion only. There are no OPC UA, Modbus, MQTT, PLC, SCADA or DCS adapters and there are **no OT write routes**. This application is not an SIS and must not replace, acknowledge, suppress or modify native SCADA/DCS alarms or protections.

Agents are deterministic Python rules, not LLM-powered agents. There is no LangGraph, MCP protocol server, model gateway, RAG, embedding store or generative reasoning. Agent tools are read-only; human approval can create a draft work order but cannot release/start work, issue a permit, confirm isolation or interact with OT.

Full workforce, documents, inspections/checklists, quality, complete EAM reliability workflows, procurement, ERP adapters, accounting, digital twin, live simulator protocols, formal certification and production operations are not implemented. See `docs/implementation-status.md`.

## Data and backup

The database file defaults to `./data/maintain-os.sqlite3`. SQLite uses WAL mode. Prefer the online backup API rather than copying a live database file:

```bash
PYTHONPATH=runtime python3 -m maintain_os --db ./data/maintain-os.sqlite3 --backup ./backups/maintain-os.sqlite3
```

The command uses SQLite's backup API and verifies the result with `PRAGMA integrity_check` and the schema version. This is a verified backup operation, not an automated retention policy or a completed disaster-recovery/restore drill.
