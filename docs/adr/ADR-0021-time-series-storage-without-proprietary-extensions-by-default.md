# ADR-0021: Time-series storage without proprietary extensions by default

## Status
Accepted

## Context
Some time-series extensions place advanced features under non-OSI licenses.

## Decision
Native partitioning plus rollup jobs by default; optional adapters (TimescaleDB with its license terms, ClickHouse, VictoriaMetrics) behind repository interfaces with contract tests.

## Consequences
More application code for rollups and retention; clean licensing and portability.

## Alternatives considered
Require TimescaleDB features (license posture conflicts with CON-050 for bundled use).

## Links
REQ-PLT-033, REQ-PLT-036, OQ-04
