# Security Policy

## Supported versions
Security fixes are provided for the latest minor release and, once 1.0 is reached, the previous minor release.

## Reporting a vulnerability
Please **do not** open a public issue. Use GitHub private vulnerability reporting for this repository, or email the address published in the repository security advisory settings. Include: affected version, reproduction steps, impact, and any proof of concept. We aim to acknowledge reports within 3 business days and to provide a remediation plan within 14 days (targets, not guarantees).

## Scope
In scope: this repository, published container images, and the edge gateway. Of special concern: anything that could cause a write to operational technology, privilege escalation through the tool gateway, prompt-injection paths that lead to unauthorized actions, tenant isolation failures, and secret leakage.

## Disclosure
Coordinated disclosure. Credit is given unless you prefer otherwise.

## Operational technology note
This product is designed so that it cannot write to PLC, SCADA, or DCS systems (CON-001). Any report demonstrating otherwise is treated as critical.

See `docs/architecture/17-security-architecture.md` for the threat model and controls.
