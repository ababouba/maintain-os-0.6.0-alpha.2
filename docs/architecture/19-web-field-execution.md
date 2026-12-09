# 19 — Web Field Execution Architecture

## 1. Product client
The current runnable product has one client: a same-origin browser application. It is role-aware and may use responsive layouts, but there is no native Android/iOS application, React Native/Expo workspace, application-store package, local native database, or mobile-specific synchronization service.

Technicians use the same browser application as planners and supervisors. The server is authoritative for identity, authorization, work-order state, permit gates, stock balances, agent proposals, and audit records.

## 2. Command and concurrency model
- Every state-changing request must include an `Idempotency-Key`.
- The local SQLite runtime commits its domain mutation and HTTP replay record in one transaction; nested domain operations use savepoints.
- Editable aggregates use optimistic version checks (`base_version`). Stale updates return a conflict and require the user to reload before retrying.
- Append-only work facts such as work logs and signal samples have unique idempotency keys and are not silently duplicated.
- The server revalidates inventory availability and permit state at the moment of issue/start; the browser display is never the final authority.
- File and media evidence must be validated and stored server-side before being linked to a work order. Resumable uploads remain a future requirement.

## 3. Current web execution capabilities
The local runtime supports assigned work-order views, deterministic transitions, permit preconditions, work-time logging, parts reservation/issue/release, and a role-aware agent run history. It does not yet implement full procedures/checklists, evidence/media repository, electronic signatures, QR camera scanning, push delivery, contractor portal, or native device capabilities.

## 4. Offline requirement and governance blocker
The product's browser-only scope is inconsistent with the current text of CON-062, which requires offline field workflows. The scope change is recorded in proposed ADR-0027. The coding baseline cannot amend the constitution: the governance process requires a public ADR, a 14-day comment period, and unanimous maintainer approval. Until that decision is approved, offline operation remains an explicitly unimplemented constitutional requirement; the runtime must not claim compliance.

## 5. Requirements traceability
Requirement identifiers REQ-FLD-101 through REQ-FLD-106 are canonically defined in [`docs/domain/D08-web-field-execution.md`](../domain/D08-web-field-execution.md). This architecture document describes their implementation boundaries and governance constraints but does not redefine those identifiers.
