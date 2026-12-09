# ADR-0011: OIDC identity with RBAC plus ABAC authorization

## Status
Accepted

## Context
Industrial customers bring their own IdPs; fine-grained context-dependent authorization is required, including for agents.

## Decision
OIDC/SAML via IdP (Keycloak or any); service and agent identities; permissions declared on every endpoint (x-permissions); policy checks centralized; step-up for sensitive approvals.

## Consequences
Requires careful permission modeling and tests; local fallback auth for small installs.

## Alternatives considered
Custom auth (security risk); RBAC only (insufficient context).

## Links
REQ-SEC-001, REQ-SEC-002
