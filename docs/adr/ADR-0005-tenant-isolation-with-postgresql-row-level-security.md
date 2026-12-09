# ADR-0005: Tenant isolation with PostgreSQL row-level security

## Status
Accepted

## Context
Hosted and consolidated deployments need strong isolation that survives application bugs.

## Decision
tenant_id on every tenant-scoped table; RLS forced; tenant context set per request, job, and agent run; optional schema/database per tenant for regulated customers; CI generates cross-tenant tests.

## Consequences
Defense in depth; requires disciplined connection handling and tests for vector, search, cache, and object paths.

## Alternatives considered
Application-level filtering only (fragile); database per tenant only (operational cost).

## Links
CON-041, REQ-SEC-003, REQ-PLT-030
