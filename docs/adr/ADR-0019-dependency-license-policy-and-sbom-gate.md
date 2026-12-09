# ADR-0019: Dependency license policy and SBOM gate

## Status
Accepted

## Context
Apache-2.0 distribution requires a clean dependency set; several relevant components are source-available or copyleft.

## Decision
Green/Yellow/Orange/Red classes; CycloneDX SBOM and license scan in CI; optional external services documented (docs/architecture/24).

## Consequences
Some popular components are excluded from the bundle (for example BSL brokers, AGPL dashboards).

## Alternatives considered
Case-by-case review without automation (error-prone).

## Links
CON-050, REQ-PLT-040
