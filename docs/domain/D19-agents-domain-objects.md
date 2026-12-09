# D19 — Agents: Domain Objects and Experiences (modules `agents`, `gateway`)

Architecture and controls: `architecture/15-agent-architecture.md` (REQ-AGT-001..019). This module defines the user-facing and administrative capabilities.

## Requirements
- **REQ-AGT-101** [P1|S3|T] Agent registry: agents, versions, cards (purpose, tools, autonomy ceiling, budgets, evals, owner), status (draft, shadow, active, retired).
- **REQ-AGT-102** [P0|S3|T] Autonomy matrix administration with matrix versioning, diff, approval, and audit; matrix is data (`agents/autonomy-matrix.yaml` seed) enforced by the policy engine.
- **REQ-AGT-103** [P1|S3|T] Proposals inbox: filter by agent, asset, risk, age; approve, edit-and-approve, reject (reason codes), defer, delegate; bulk actions with confirmation; evidence drawer; diffs of proposed changes.
- **REQ-AGT-104** [P1|S3|T] Run console: trace view of steps, tool calls, model calls, tokens, cost, latency; replay from checkpoints; link to audit.
- **REQ-AGT-105** [P1|S3|T] Policy simulator ("what would happen if"): evaluate a hypothetical action against the matrix and delegations with the decision and reasons.
- **REQ-AGT-106** [P1|S3|T] Kill switch and per-agent pause with immediate effect (CON-015); status banner for all users.
- **REQ-AGT-107** [P1|S3|T] Budgets per tenant, agent, and user with alerts and hard stops.
- **REQ-AGT-108** [P1|S3|T] Eval dashboards: scenario results by agent, version, locale; regression diff; links to requirements.
- **REQ-AGT-109** [P1|S6|T] Improvement candidates console: candidate diff, eval results, shadow/canary status, approvals, promotion, rollback.
- **REQ-AGT-110** [P1|S3|T] Memory browser with provenance, quarantine, approval, and deletion.
- **REQ-AGT-111** [P1|S3|T] Feedback capture on every agent output: usefulness, correctness, reason codes, free text; stored and linked to runs.
- **REQ-AGT-112** [P2|S3|T] Transparency page per agent: what it can do, tools, autonomy, data it sees, and recent actions.
- **REQ-AGT-113** [P2|S3|T] Per-user preferences: verbosity, language, opt-out of agent suggestions for specified domains (where policy allows).
- **REQ-AGT-114** [P1|S3|T] Model registry: models, versions, licenses, data-classification eligibility, evals, status.
- **REQ-AGT-115** [P1|S3|T] Prompt and playbook library with versions, owners, evals, and promotion status.
- **REQ-AGT-116** [P1|S4|T] Shadow comparisons: agent output vs human decision, with metrics and disagreement review.
- **REQ-AGT-117** [P2|S7|T] External agent access: MCP server exposure to approved external agents with the same gateway, scopes, and audit (D25).
