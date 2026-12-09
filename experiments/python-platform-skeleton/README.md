# Experimental Python platform skeleton (not an application runtime)

This directory preserves the partial Python platform source found in the uploaded workspace archive. It is retained as a reference for the normative FastAPI architecture, but it is **not wired into the current application** and is not claimed to be runnable.

The supplied tree contains platform/kernel services (audit, authz, identity, tenancy, workflow, outbox, jobs and HTTP helpers), but it does not contain the complete `cmms.main`, domain modules, migration set, agent gateway, simulator package or test suite referenced by the original packaging metadata. The original `pyproject.toml` is therefore retained as `pyproject.reference.toml` only and should not be used to install or publish this skeleton.

Use `docs/adr/ADR-0025-web-runtime-vertical-slice.md` to understand why the current app remains under `apps/web` until the backend-stack decision is made.
