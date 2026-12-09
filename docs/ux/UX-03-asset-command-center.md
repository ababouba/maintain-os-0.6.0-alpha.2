# UX-03 — Asset Command Center and Machine-Tracking Places

Dedicated places for every machine, PLC, sensor, gateway, signal, event, and model. These screens deliver D13 section G and the "everything about this machine" experience.

## 1. Asset Command Center (per asset)
Header: tag, name, class, location breadcrumb, criticality, status, condition chip, PLC state chip, edge/online chip, owner/crew, quick actions (Create work order, Ask about this, Subscribe, Print label, Open P&ID/floor plan).

Tabs:
1. **Overview**: health index with confidence and contributors; top indicators; open work and PM due; active events; recent proposals; production context; quick KPIs (MTBF, availability, backlog, cost last 12 months).
2. **Signals**: bound signals table (name, kind, unit, tag, source, quality, last value, regime), mini trends, filters by kind/quality; "Open in Signal Explorer"; binding status and proposed bindings.
3. **PLC state**: run state, mode, speed/load, counters (starts, run hours, cycles), fault code timeline with mapped failure-mode suggestions, state-change timeline.
4. **Sensors**: physical sensors with mounting points, health, calibration due, replacement history, spare mapping; instrument-health events.
5. **Events**: condition events and incidents with assessment workflow and evidence previews.
6. **Work**: open and historical work orders, requests, inspections, calibrations; filters; timeline.
7. **PM**: plans, due dates, forecasts, compliance, routes, condition-based triggers.
8. **Parts**: BOM, stock, reservations, substitutes, repair loops, usage history, suggested spares.
9. **Failure modes**: taxonomy, FMEA entries, strategy tasks and sources, P-F intervals, repeat failures, RCA records.
10. **Documents**: manuals, drawings, procedures, certificates with revision status.
11. **Models**: models applied to the asset (status, performance, shadow comparison), baselines, thresholds, regimes.
12. **Settings**: signal bindings, thresholds, regimes, notification rules for this asset, agent permissions and delegations scoped to this asset, label printing, data-classification.

A timeline rail (events, work, configuration, document changes) sits beneath the header and is filterable.

## 2. Signal Explorer
Multi-signal time-series with synchronized zoom, regime shading, event and work-order markers, annotations, aggregation level selection (raw/1 min/15 min/1 h/1 d), overlay of baselines and thresholds, comparison across sister machines and periods, derived indicators, waveform/spectrum/envelope viewer for snapshots, export (CSV/PNG), saved views, shareable links. Rendering uses decimation and WebGL/Canvas for dense data.

## 3. Plant Health Map
Hierarchy treemap and floor-plan/site-map overlays with health color plus shape, event badges, gateway and signal-quality layers, filters by class, criticality, and condition, click-through to Asset Command Center, time slider (replay).

## 4. Registries
- **Sensor registry**: table with type, location, health, calibration due, last data, bindings; bulk actions; lifecycle (planned, installed, calibrated, failed, replaced).
- **Gateway fleet**: gateways with version, last seen, buffer depth, certificate expiry, config bundle status, connected sources, throughput; actions limited to pull-based configuration and disable (no remote control of OT devices).
- **Data sources**: OPC UA endpoints, Modbus devices, MQTT namespaces, historians; connection health and error history.
- **Tag browser** and **signal onboarding**: discover, propose bindings (with confidence), review, approve, activate.

## 5. Event and Incident Inbox
Event list with severity, confidence, asset, indicator, age, status; evidence drawer (trend, spectrum, indicators, related alarms); assessor actions (confirm, dismiss with reason, link/create demand, merge into incident); incident view with contributors and timeline; outcome capture after work (as-found, true/false positive).

## 6. Models and shadow
Model registry; performance dashboards from as-found outcomes; shadow comparison tables; promotion workflow with approvals.

## 7. OT Data Quality Dashboard
Stale signals, bad quality, clock skew, binding gaps, coverage by criticality, sensor-health backlog, top noisy sources.

## 8. Requirements
- **REQ-UXD-301** [P1|S2|D] The Asset Command Center shall provide the tabs above for every asset and class-aware defaults.
- **REQ-UXD-302** [P1|S2|T] Signal Explorer shall render 1 million points per series smoothly through decimation and support synchronized zoom, markers, and annotations.
- **REQ-UXD-303** [P1|S2|D] Plant Health Map shall support hierarchy and floor-plan modes with time replay.
- **REQ-UXD-304** [P1|S2|D] Sensor, gateway, and data-source registries shall provide the fields and actions above without any OT write capability.
- **REQ-UXD-305** [P1|S2|D] Event and Incident Inbox shall implement the assessment workflow and outcome capture.
- **REQ-UXD-306** [P1|S2|T] Health indicators shall never rely on color alone and shall show confidence.
- **REQ-UXD-307** [P2|S6|D] Waveform/spectrum/envelope viewers shall support snapshot analysis and comparison.
