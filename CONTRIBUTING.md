# Contributing

Thank you for helping build Agentic CMMS. Human and AI-agent contributions follow the same safety and quality requirements.

## Before coding

- Read `AGENTS.md`, `docs/02-constitution.md`, and the target `specs/S<n>-*.md` slice.
- Work from a requirement/task ID (`REQ-*` / `TASK-Sn-*`). Do not claim a requirement is implemented merely because it is specified.
- Keep changes small and scoped; one concern per PR.
- Preserve all locale keys across English, Arabic and Simplified Chinese.

## Local gates

Run the relevant commands from the repository root:

```bash
make spec-lint
make coverage
make web-i18n-check
make web-lint
make web-typecheck
make web-test
make web-build
```

The web runtime currently uses Next.js/Drizzle for an early vertical slice. The core ADRs still describe the target Python/FastAPI architecture; do not create a second backend or migrate frameworks without an approved ADR.

## Safety, data and agents

- Never add write paths to PLC/SCADA/DCS systems.
- Keep work-order, inventory, permit, authorization and finance rules deterministic.
- Agents call tools through the policy gateway; they do not query databases or external services directly.
- Do not route raw sensor time-series to an LLM.
- Preserve proposal review and audit attribution.
- Do not add secrets or customer data.

## Pull requests

Use `.github/PULL_REQUEST_TEMPLATE.md`. Include changed requirement IDs, tests run, residual risks, and explicit notes for any unverified behavior. Sign commits with `git commit -s` (DCO).
