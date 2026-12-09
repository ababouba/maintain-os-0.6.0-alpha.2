# ADR-0027: Browser-only product client; retire native mobile application scope

## Status
Proposed — implementation scope requested by the product owner; pending maintainer review and constitutional resolution. This ADR does not amend the constitution or supersede accepted ADRs until governance approval.

## Context
The project currently has a runnable same-origin browser client. The repository also contains historical design/specification material for a React Native/Expo field application and offline synchronization. The product owner explicitly requested that the mobile application be removed and that the S0–S3 effort continue on the browser-based application.

The current constitution contains CON-062, which requires offline field workflows with deterministic conflict handling. The current browser runtime requires server connectivity and does not satisfy that requirement. The existing ADR-0014 is Accepted and recommends React Native/Expo; governance forbids silently changing accepted architectural decisions or the constitution.

## Decision
1. The active product build and release packages contain only the browser client; no native Android/iOS or React Native/Expo application is built, distributed, or maintained.
2. Technician, planner, supervisor, requester, and future contractor workflows are delivered through the same role-scoped web application.
3. Mobile-specific prototype assets and active S1 tasks are removed from the implementation scope. Historical ADRs are retained for traceability.
4. Browser mutations use server-side idempotency, optimistic concurrency, and authoritative permit/inventory checks.
5. Full adoption of the browser-only scope requires maintainers to decide how CON-062 is handled: either approve a browser-based offline design without a native app, or amend CON-062 through the constitutional process. Until then this is a proposed scope exception and is not full constitutional compliance.

## Consequences
- The repository has one supported executable client and a smaller dependency/security surface.
- Native app-store builds, device MDM, remote wipe, native NFC/background scanning, native push, and local native SQLite synchronization are out of scope.
- A responsive browser layout may be used on tablets or phone-sized screens; that remains a web client, not a separate mobile application.
- Offline field execution remains an open governance and product requirement until CON-062 is resolved. The runtime must not claim offline capability.
- ADR-0014 remains an accepted historical decision until this proposal is approved by the maintainers. ADR-0015 remains historical/proposed protocol research and does not imply an implemented sync client.

## Alternatives considered
- Keep React Native/Expo: rejected by the product owner's explicit scope request.
- Build a PWA with full offline operations immediately: deferred; it needs a separate threat model, deterministic conflict design, and a governance decision against CON-062.
- Treat a responsive web UI as a native mobile app: rejected; the delivery artifact and runtime remain browser-based.

## Required approvals
At least two maintainer approvals are required for architecture decisions. Any change to CON-062 additionally requires the 14-day comment period and unanimous maintainer approval defined in `GOVERNANCE.md`.
