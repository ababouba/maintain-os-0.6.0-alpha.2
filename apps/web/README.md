# Maintain OS — optional legacy web reference slice

This directory retains the earlier Next.js App Router + TypeScript + Drizzle + PostgreSQL vertical slice for architectural reference. It is **not the default runnable application** in this repository. The default local application is the dependency-free Python/SQLite runtime under `runtime/maintain_os/`; see the root README and ADR-0026.

## Optional local development

This reference application requires Node.js 22+, npm and PostgreSQL 16. It is not started by `make dev` and its checks are not included in the SQLite runtime test result.

```bash
cp .env.example .env.local
npm install
npm run db:push       # development schema sync only; not a production migration strategy
npm run dev
```

## Reference modules

- Assets and meter readings
- Work requests and screening
- Work orders and state transitions
- Preventive maintenance plans
- Inventory receipts and issues
- Sample OT signals and condition events
- Deterministic agent flows, policy gateway, proposals and approvals
- Audit, notifications, jobs, KPIs and settings

## Important limits

- No OIDC/production authentication and no PostgreSQL RLS.
- No production OT connector; sample/simulator paths do not command field devices.
- Agent logic is deterministic. No LLM provider, LangGraph, RAG or MCP server process is configured.
- No working ERP adapter/financial posting or digital-twin runtime.
- No production migration or validated production deployment profile.

See [`../../docs/implementation-status.md`](../../docs/implementation-status.md), [ADR-0025](../../docs/adr/ADR-0025-web-runtime-vertical-slice.md) and [ADR-0026](../../docs/adr/ADR-0026-sqlite-local-runtime-profile.md).
