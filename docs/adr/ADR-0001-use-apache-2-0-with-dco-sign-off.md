# ADR-0001: Use Apache-2.0 with DCO sign-off

## Status
Accepted

## Context
The product targets industrial adoption, ecosystem plugins, and commercial support offerings by third parties. A permissive license with an explicit patent grant lowers adoption friction.

## Decision
Project code is Apache-2.0. Contributions are accepted under Apache-2.0 with DCO sign-off. NOTICE and third-party notices are generated per release.

## Consequences
Competitors may build proprietary offerings on the code. Dependency policy must keep the bundle clean (ADR-0019). Derivation from GPL projects is not allowed.

## Alternatives considered
AGPL (protects hosted offerings but deters industrial adopters); BSL/open-core (not open source); MPL-2.0.

## Links
CON-050, REQ-PLT-040
