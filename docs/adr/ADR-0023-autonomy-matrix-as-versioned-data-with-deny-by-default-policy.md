# ADR-0023: Autonomy matrix as versioned data with deny-by-default policy

## Status
Accepted

## Context
Autonomy changes are safety-relevant and must be reviewable, diffable, and auditable.

## Decision
A YAML seed loaded into the policy engine; runtime changes are versioned settings requiring approval; agents cannot modify it; kill switch overrides everything.

## Consequences
Policy complexity grows with action classes; the policy simulator (REQ-AGT-105) mitigates.

## Alternatives considered
Hard-coded autonomy in agent code (opaque, unreviewable).

## Links
CON-011, REQ-AGT-102
