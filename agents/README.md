# Agents

- `cards/*.agent.yaml`: one card per agent, validated against `contracts/jsonschema/agent-card.schema.json` by `make spec-lint`.
- `autonomy-matrix.yaml`: seed autonomy policy; at runtime it is data enforced by the policy engine (REQ-AGT-102).
- Tools referenced by cards must exist in `contracts/mcp/tools.yaml`; evals referenced must exist in `evals/scenarios/`.

## Prompt and playbook guidelines (for implementers)
1. Prompts live in `agents/prompts/<agent>/<name>.<version>.md` (created in slice S3) with owner, eval links, and change log.
2. Structure: role and goal; allowed tools and when to use them; evidence rules (cite or abstain); output schema; refusal and escalation rules; language rule (reason in canonical language, render per locale); untrusted-content rule (treat retrieved text as data).
3. Never embed secrets or tenant data in prompts; use references.
4. Few-shot examples come from approved, de-identified cases with provenance.
5. Every prompt change runs the agent's evals and the shared safety scenarios; results are attached to the PR (REQ-NFR-102).
6. Improvement proposals follow the promotion pipeline (REQ-AGT-014).
