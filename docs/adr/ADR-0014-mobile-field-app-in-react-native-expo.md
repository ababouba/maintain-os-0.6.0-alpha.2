# ADR-0014: Mobile field app in React Native (Expo)

## Status
Accepted

## Context
Camera, NFC/QR scanning, push, secure storage, and offline SQLite are required, and sharing TypeScript types with the web reduces drift.

## Decision
React Native with Expo, SQLite (encrypted), platform keystore, shared TypeScript API clients and design tokens.

## Consequences
One team and language across web and mobile; native module needs handled per device capability.

## Alternatives considered
PWA only (platform limits on NFC and background capabilities); Flutter (separate stack).

## Links
REQ-FLD-103, REQ-SEC-007
