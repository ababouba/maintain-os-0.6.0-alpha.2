# D13 — Condition Monitoring, OT Data, Machine Tracking (modules `signals`, `conditions`)

Architecture: `architecture/14-ot-integration.md` (REQ-CMN-101..120). This module defines user-facing and domain behaviors: **dedicated places for machines, PLCs, sensors, gateways, signals, events, and models**.
**Source lineage:** reference §15 (OT/SCADA integration, condition monitoring workflow, CBM/PdM, model governance, digital twin readiness).

## A. Sources, gateways, sensors, signals
- **REQ-CMN-001** [P1|S2|T] Data source registry: OPC UA endpoints, Modbus devices, MQTT/Sparkplug namespaces, historians, manual/handheld sources, IoT gateways; connection health, last seen, error history.
- **REQ-CMN-002** [P1|S2|T] Edge gateway fleet management: inventory, versions, health, buffer depth, certificate status, configuration bundle status, pull-based updates, and decommissioning.
- **REQ-CMN-003** [P1|S2|T] Sensor registry: physical sensor id, type (accelerometer, velocity probe, RTD/thermocouple, pressure/flow/level transmitter, current transformer, proximity probe, ultrasonic, acoustic, thermal camera, oil particle counter, humidity, gas, position, encoder), range, accuracy, install point, mounting, cable/channel, calibration link, replacement history, spare mapping.
- **REQ-CMN-004** [P1|S2|T] Tag browser (OPC UA address-space browse, Modbus map import, Sparkplug metric discovery) producing proposed signals.
- **REQ-CMN-005** [P1|S2|T] Signal catalog with bindings per REQ-CMN-107: unit, scaling, deadband, sampling class, expected range, criticality, owner, quality policy.
- **REQ-CMN-006** [P1|S2|T] Waveform and image/thermal snapshot handling: edge-computed features continuously; raw snapshots on event or request, stored as objects with metadata and retention.
- **REQ-CMN-007** [P1|S2|T] Manual and hybrid inputs (rounds, handhelds, lab imports) share the signal model with source flag and reviewer.
- **REQ-CMN-008** [P2|S2|T] Signal groups per asset, per component, per process system, and per measurement point; templates by asset class (for example pump: DE/NDE vibration, bearing temperatures, motor current, discharge pressure, flow).

## B. Indicators, regimes, baselines, thresholds
- **REQ-CMN-010** [P1|S2|T] Indicator definitions (RMS, peak, crest factor, kurtosis, band energies, envelope, temperature delta, current imbalance, efficiency proxies) per asset class with parameters and versions.
- **REQ-CMN-011** [P1|S2|T] Operating regime definitions from PLC state, speed, current, recipe, and load bands; transients handled.
- **REQ-CMN-012** [P1|S2|T] Baseline profiles learned per regime with minimum data requirements and manual approval; baseline version history.
- **REQ-CMN-013** [P1|S2|T] Threshold profiles: static limits (including ISO 20816-style severity zones), statistical limits, and persistence logic (n of m), with engineering validation record (source §15.4 step 5).
- **REQ-CMN-014** [P2|S6|T] Multivariate detectors and comparative analysis against sister machines with explainable contributors.

## C. Events, incidents, assessment
- **REQ-CMN-020** [P1|S2|T] `ConditionEvent` lifecycle: detected, assessed, linked to demand/work, resolved, with as-found outcome capture and false-positive/negative labels.
- **REQ-CMN-021** [P1|S2|T] Event inbox with filters, severity, confidence, evidence preview (trend, spectrum, indicators), and assessor workflow.
- **REQ-CMN-022** [P1|S2|T] Incident grouping for floods and cascading events with duplicate suppression and contributor lists.
- **REQ-CMN-023** [P1|S2|T] Native alarm mirror: read-only display of SCADA/DCS alarms and states with context; no acknowledgment or suppression from our system (CON-004).
- **REQ-CMN-024** [P2|S4|T] Alarm and event analytics: rate per recipient, stale events, chattering sources, top contributors, rationalization worklist.
- **REQ-CMN-025** [P1|S2|T] Instrument-health events (flatline, drift, noise, dropout, saturation) route to instrumentation roles and affect signal confidence.

## D. PLC and machine state
- **REQ-CMN-030** [P1|S2|T] PLC/machine console per asset: run state, mode, speed/load, counters (starts, run hours, cycles), fault codes with description mapping, last state changes timeline.
- **REQ-CMN-031** [P1|S2|T] Fault-code library mapping PLC codes to failure-mode suggestions (human-approved) and procedures.
- **REQ-CMN-032** [P1|S2|T] Counter and meter feeds validated and published to D02/D04 with rollover/reset detection.
- **REQ-CMN-033** [P2|S4|T] Production context (product, rate, shift) joined to condition data for regime and loss analysis (via ERP/MES references).

## E. Models and prognostics
- **REQ-CMN-040** [P1|S2|T] Model registry with governance fields (REQ-CMN-112), deployment status (draft, shadow, active, retired), owner, and audit trace.
- **REQ-CMN-041** [P1|S2|T] Shadow mode comparisons and promotion workflow; performance dashboards (precision, recall estimates from as-found outcomes, lead time).
- **REQ-CMN-042** [P2|S6|T] Trend and time-to-threshold forecasts with uncertainty bands; prognostic outputs labeled by validation status; RUL only for validated asset classes.
- **REQ-CMN-043** [P1|S6|T] Drift monitoring and retraining proposals; retraining requires approval.
- **REQ-CMN-044** [P1|S2|T] No model output is deployed to safety-critical or high-consequence decisions without domain validation, independent review, and required approvals (source §15.6).

## F. Specialist techniques (data model and workflows; analysis depth by plugin or specialist tools)
- **REQ-CMN-050** [P2|S6|T] Vibration: spectrum, waveform, envelope, orbit views; route-based collection; ISO 20816 severity display.
- **REQ-CMN-051** [P2|S6|T] Thermography: image attach with temperature reference points, delta-T rules, route support.
- **REQ-CMN-052** [P2|S6|T] Oil and fluid analysis: lab results import, limits, trend, link to lubrication (D21).
- **REQ-CMN-053** [P2|S6|T] Ultrasound/acoustic, motor current signature, and electrical testing result capture as measurement series.
- **REQ-CMN-054** [P2|S6|T] Export of condition data in MIMOSA CCOM/OSA-CBM-aligned structures (D25).

## G. Dedicated machine-tracking places (UI contract; see UX-03)
- **REQ-CMN-060** [P1|S2|D] **Asset Command Center** per machine with tabs: Overview, Signals, PLC state, Sensors, Events, Work, PM, Parts, Failure modes, Documents, Models, Settings (bindings, thresholds, regimes, notifications, agent permissions for this asset).
- **REQ-CMN-061** [P1|S2|D] **Signal Explorer**: multi-signal time-series comparison with regime shading, event markers, work-order markers, annotations, and export.
- **REQ-CMN-062** [P1|S2|D] **Plant Health Map**: hierarchy/floor-plan overlay of health, events, gateway status, and signal quality.
- **REQ-CMN-063** [P1|S2|D] **Sensor and Gateway Registry** views with health and lifecycle.
- **REQ-CMN-064** [P1|S2|D] **Event and Incident Inbox** (REQ-CMN-021) with assessment workflow.
- **REQ-CMN-065** [P2|S2|D] **OT Data Quality Dashboard**: stale signals, bad quality, clock skew, binding gaps, coverage by criticality.
