# ADR-0002: Modular monolith deployed as multiple process types

## Status
Accepted

## Context
A small team and coding agents need low coordination cost, but the system has distinct failure and scaling domains: API, workers, ingestion, agents.

## Decision
One repository and image. Modules with enforced import boundaries. Process types (api, worker, ingest, agent, gateway) selected by entrypoint. Extract a service only via ADR with evidence.

## Consequences
Simple local development and refactoring; strict boundary tooling required (import-linter). Independent scaling per process type is still possible.

## Alternatives considered
Microservices from day one (high coordination cost); single process (couples LLM egress and ingestion to the API).

## Links
CON-080, REQ-PLT-010, REQ-PLT-003
