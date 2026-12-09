# ADR-0008: OT ingestion via MQTT Unified Namespace; read-only enforced in four layers

## Status
Accepted

## Context
Plant data must reach the CMMS without creating a path for writes into control systems.

## Decision
Edge gateways read via OPC UA/Modbus/PLC drivers and publish outbound-only to a site MQTT 5 broker (Sparkplug B accepted). Read-only enforced by credentials, driver allow-lists, network policy, and automated verification.

## Consequences
Adds an edge component and broker to operate; benefits: decoupling, buffering, and a security story. Library and license choices tracked in OQ-07.

## Alternatives considered
Direct polling by the application tier (couples networks); historian-only integration (latency, coverage).

## Links
CON-001, REQ-CMN-101..106
