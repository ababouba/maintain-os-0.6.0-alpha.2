# ADR-0012: Web workspace in React, TypeScript, Vite with Tailwind, Radix/shadcn, TanStack

## Status
Accepted

## Context
A dense, accessible, desktop-class workspace with strong ecosystem support, and a wrapper option for a desktop shell.

## Decision
React + TypeScript SPA, Vite, Tailwind, Radix/shadcn, TanStack Query/Table/Router, uPlot and ECharts, React Flow, MapLibre; tokens as the single design source.

## Consequences
Large ecosystem and hiring pool; bundle discipline needed; license verification via SBOM.

## Alternatives considered
Next.js (SSR not needed for an authenticated app, adds complexity); Vue/Svelte (smaller ecosystem for needed components).

## Links
REQ-UXD-501, REQ-UXD-503
