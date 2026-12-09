# Governance

## Roles
- **Maintainers**: merge rights, release management, ADR approval.
- **Domain stewards**: own domain modules (`docs/domain/*`) and approve requirement changes. Reliability engineering, maintenance operations, OT security, and AI safety each have at least one steward.
- **Contributors**: anyone submitting issues, specs, code, or evals.

## Decisions
- Day-to-day: lazy consensus in pull requests.
- Architecture: ADR with at least two maintainer approvals.
- Constitution (`docs/02-constitution.md`): changes require a published ADR, a 14-day comment period, and unanimous maintainer approval. Coding agents may never change it.
- Autonomy defaults (`agents/autonomy-matrix.yaml`): changes require an ADR, evidence from `make eval` and shadow-mode metrics, and an AI-safety steward approval.

## Release cadence
Time-boxed minor releases when slice gates pass. Hotfix releases for security.

## Conflicts
Technical conflict: ADR vote. Conduct: see `CODE_OF_CONDUCT.md`.

## Trademark and name
"Agentic CMMS" is a working name. Final naming and trademark policy will be set before 1.0.
