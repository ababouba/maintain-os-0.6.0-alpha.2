# ADR-0022: Spec-first repository with layered context for coding agents

## Status
Accepted

## Context
Evidence on repository context files for coding agents is mixed: large generated context can raise cost or reduce quality; short human-written guidance plus executable checks works better.

## Decision
A short AGENTS.md (read order, commands, hard rules, DoD), a constitution, per-slice specs, stable IDs, contracts and tests as executable truth, and spec-lint in CI. Do not load the whole documentation tree.

## Consequences
Spec maintenance is real work; the linter reduces drift. Context stays small.

## Alternatives considered
One monolithic specification file loaded into every session (context rot, cost).

## Links
REQ-PLT-050, REQ-PLT-051
