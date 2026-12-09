# Changelog

## 0.6.0-alpha.2 — 2026-12-09

- Completed and verified the browser-based tenant user-management flow: create, list, edit, enable/disable, reset, forced first-login password rotation, and self-service password change.
- Enforced administrator-only account management in the service layer and HTTP API; account management is also blocked in passwordless demo mode. Added negative authorization tests for requester, technician, planner and supervisor roles.
- Prevented role self-change and self-disable; preserved the last-active-administrator invariant and revoked sessions after role, active-state or password-reset changes.
- Added one-time temporary-secret handling: the secret is returned only in the initial response and excluded from audit and idempotency persistence.
- Expanded verification to 53 tests, including HTTP authorization denials and browser-bundle presence checks. The 77/471 P0/P1 scenario-coverage warning remains open.

## 0.6.0-alpha.1 — 2026-12-09

- Added SQLite schema v4 and a forward-only v3→v4 migration for `must_change_password`; earlier v1/v2 migration paths now chain through v4 without dropping user records.
- Added tenant-scoped administrator user management: create, list, update role/name/email/locale, enable/disable, reset passwords, and prevent removal of the last active administrator.
- New and reset accounts receive a cryptographically random temporary password shown only in the first response; the user must rotate it before accessing any application capability.
- Added self-service password rotation that preserves the current browser session and revokes other sessions.
- One-time temporary passwords are excluded from audit and idempotency response storage. Password-change requests do not persist even a fast digest of the password-bearing request, preventing an offline guessing oracle.
- Added a browser-only user administration view and mandatory password-change screen, plus OpenAPI schemas and endpoint contracts.
- Added unit, migration and HTTP coverage for account creation, forced rotation, session revocation, duplicate replay redaction, and last-admin protection.

## 0.5.0-alpha.1 — 2026-12-09

- Added optional local-password authentication with per-user random salts and PBKDF2-HMAC-SHA256 password hashes (310,000 iterations).
- Added a CLI password provisioning/reset command that reads passwords without terminal echo and revokes existing sessions after reset.
- Added temporary account lockout after five failed passwords, generic credential errors, and a tighter per-IP login rate limit.
- Added mode-aware browser login: demo role selector remains for loopback evaluation; password mode shows username/password fields.
- Added SQLite schema v3 and data-preserving v2→v3 credential-field migration; the v1 path now chains v1→v2→v3.
- Added Secure session-cookie configuration; non-loopback use refuses insecure cookies and requires deployment behind HTTPS.
- Expanded the suite to 44 tests, including password hashing, lockout, HTTP authentication, session revocation and v2→v3 migration.
- Local-password auth remains an alpha bootstrap mechanism, not OIDC/SSO, MFA or a production identity provider.

## 0.4.0-alpha.2 — 2026-12-09

- Removed the retired `/sync/push` and `/sync/pull` device-sync operations and their request/response schemas from the published OpenAPI contract.
- Rewrote the S3-009 task as browser-based safety and governed proposal integration; removed native token generation from the active S0 token pipeline.
- Added a contract lint guard that fails if retired device-sync paths or schemas are reintroduced.
- Verified a fresh SQLite database by launching the actual HTTP server, fetching the browser home and health endpoint, logging in to the local demo, reading seeded assets, then creating and integrity-checking an online backup.
- Fixed the fresh-database `--check` CLI path after a real startup smoke test exposed a connection-handling defect; added a regression test and confirmed 40/40 tests pass; the 77/471 P0/P1 scenario coverage warning remains informational and is not represented as a completed slice gate.

## 0.4.0-alpha.1 — 2026-12-09

- Extended the SQLite runtime to schema v2 with a data-preserving v1→v2 migration, UUIDv7 IDs, asset hierarchy/version checks, inventory reservations, web labor logs, and low-side signal thresholds.
- Made HTTP domain writes and their idempotency replay records atomic within one SQLite transaction; nested service calls use savepoints. Reusing a reservation or labor key with different data now returns a conflict.
- Added reservation and labor endpoints, agent run/step history, online SQLite backup with integrity verification, and browser controls for time entry and parts reservation.
- Changed the active product client scope to a single browser application and removed the native/mobile prototype and mobile-specific S1 implementation task. ADR-0027 is a proposal; CON-062 remains unchanged and unresolved pending governance approval.
- Expanded local verification to 39 unit and HTTP integration tests, including rollback atomicity, stale-version checks, migration preservation, and API replay behavior.


## 0.3.0-alpha.2 — 2026-12-09

- Expanded verification to 23 unit/HTTP tests, including a full HTTP workflow from threshold event through governed agent approval, permit-gated work order execution, idempotent stock movement, PM generation and audit verification.
- Added finite-value validation for signal thresholds/noise and strict boolean validation for permit requirements.
- Corrected bootstrap and CI so the default SQLite runtime no longer depends on PostgreSQL or npm. Added explicit development-only validation dependencies.
- Added native Windows PowerShell and Command Prompt launch scripts.

## 0.3.0-alpha.1 — 2026-12-09

- Added a dependency-free Python HTTP runtime and local SQLite persistence profile as the default application path.
- Added seeded demo data for role-scoped work execution, work requests, inventory, signals and a due preventive-maintenance plan.
- Added tenant-scoped application services, role permissions, hashed demo sessions, immutable hash-chained audit records, outbox entries and request-level safeguards.
- Implemented basic asset, request, work-order, permit-precondition, preventive-maintenance, stock-movement and signal-ingestion workflows.
- Added deterministic, read-only agent coordination with structured evidence, kill switch, bounded tools and human approval that creates a draft work order only.
- Added bilingual/trilingual UI shell (English, Arabic/RTL and Simplified Chinese), an explicit non-SIS warning, API/static smoke tests and security permission tests.
- Added contract-check and local-runtime SBOM scripts; updated local startup and CI to use the SQLite runtime.
- Retained the earlier Next.js/Drizzle/PostgreSQL slice as a non-default reference application; documented the two-runtime decision in ADR-0026.
- Explicitly documented remaining S0–S3 requirements and the non-production status.

## 0.2.0-alpha.1 — 2026-12-07

- Combined the expanded S0–S7 specification tree with the existing Maintain OS S0–S3 web vertical slice.
- Added local PostgreSQL + web development Compose setup and environment-based Drizzle configuration.
- Added initial unit tests for work-order transitions and agent autonomy defaults.
- Documented the Next.js runtime deviation, demo-only identity model and unimplemented ERP/LLM/RLS features.
