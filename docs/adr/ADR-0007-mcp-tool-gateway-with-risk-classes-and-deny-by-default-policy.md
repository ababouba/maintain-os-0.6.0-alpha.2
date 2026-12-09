# ADR-0007: MCP tool gateway with risk classes and deny-by-default policy

## Status
Accepted

## Context
Agents must never access systems directly. A standard tool protocol enables auditing, scoping, dry-run, and external-agent access later.

## Decision
Our MCP server (spec 2026-07-28, stateless core) fronts the domain API. Tools carry risk classes R0-R4, scopes, idempotency, dry-run, and approvals. The policy engine decides inform/propose/act/deny.

## Consequences
Single choke point for control and audit; tool schema evolution must be versioned; protocol changes tracked.

## Alternatives considered
Direct database or API access by agents (unsafe); ad-hoc function calling per agent (inconsistent control).

## Links
CON-010, REQ-AGT-001..004
