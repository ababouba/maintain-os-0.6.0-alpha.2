# 14 — OT Integration and Signal Intelligence (SCADA, PLC, Sensors)

Principle from the source reference (§15): this is a **conceptual information path, not a mandatory topology**. Protocol and topology are chosen per site through OT architecture and security review. The CMMS is not SCADA and must not behave like it (CON-001, CON-004).

## 1. Zoning and read-only guarantee
- Zones and conduits follow IEC 62443 vocabulary; Purdue levels are a reference, not a mandate. Edge gateways sit in the OT zone (or the site DMZ per site design) and **initiate outbound connections only** to the site broker in the DMZ.
- Read-only is enforced in **four independent layers** (defense in depth):
  1. Credentials: dedicated read-only accounts/roles on OPC UA servers, historians, and PLC gateways.
  2. Driver: write functions are absent or hard-blocked (Modbus function codes 5, 6, 15, 16, 22, 23 never compiled in; OPC UA Write/Call services not invoked); a code-level allow-list of permitted service calls.
  3. Network: firewall rules allow only the required read flows; optional unidirectional gateway (data diode) for high-assurance sites.
  4. Verification: automated egress tests (a packet-capture test in CI against the simulator proving no write operations leave the gateway) and runtime guard that raises a critical security event if a write-class call is attempted.
- Configuration reaches edge gateways by **pull** (the gateway polls a signed configuration bundle from the config service); there is no inbound control channel.

## 2. Edge gateway
Responsibilities: protocol adapters, normalization (units, scaling, quality), timestamping (source and ingest), deadband/exception reporting, buffering with store-and-forward (disk-backed queue with size and age limits), local feature computation (RMS, kurtosis, band energies, temperatures deltas) for high-rate signals, snapshot capture on request-by-pull or event, health reporting, certificate-based identity (mTLS), signed software updates (pulled), resource limits.

Adapters (each declares supported read operations and an allow-list):
| Source | Mechanism | Notes |
|---|---|---|
| OPC UA servers | Client subscriptions (monitored items, sampling and publishing intervals), SignAndEncrypt, certificate trust lists | Library choice and license: OQ-07 |
| Modbus TCP/RTU | Read coils/discretes/registers only | Scaling and word-order profiles per device |
| PLC protocols | Read-only drivers (Apache PLC4X where suitable) | Vendor-specific S7, EtherNet/IP, etc. [UNVERIFIED support matrix] |
| MQTT / Sparkplug B | Subscribe to site or plant brokers; interpret birth/death certificates | NBIRTH/DBIRTH define metrics and units; NDEATH/DDEATH set quality to bad/stale |
| Historians / SCADA | Read-only query API or export | Backfill, gap fill |
| Alarm/event feeds | Mirror native alarms and events as read-only records | Never acknowledge, shelve, or suppress natively (CON-004) |
| Manual and hybrid | Operator rounds, portable vibration collectors, thermography, oil analysis imports (CSV/API), LoRaWAN/BLE IoT via gateways, handheld calibrators | Same signal model, source flagged `manual` |

## 3. Unified Namespace
- Topic hierarchy: `{enterprise}/{site}/{area}/{line}/{cell}/{asset}/{signal}` (ISA-95-style), mapped to our asset hierarchy; Sparkplug B topics (`spBv1.0/{group}/{message_type}/{edge_node}/{device}`) are accepted and translated.
- Payload contract: `contracts/jsonschema/signal-sample.json` (value, unit, quality, source timestamp, sequence); AsyncAPI in `contracts/asyncapi/uns.asyncapi.yaml`.
- Topic ACLs: edge identities may publish only to their namespace; ingestion subscribes read-only; no component can publish to OT command topics (CON-001).

## 4. Signal catalog and binding
Entities: DataSource, Sensor, Tag, Signal, SignalBinding, SignalQualityState (arch 12). Each Signal has: stable id, kind (vibration velocity, acceleration, temperature, pressure, flow, current, voltage, power, speed, level, position, counter, state, discrete, vibration waveform reference), unit (SI-normalized), scaling, expected range, deadband, sampling class, criticality, quality policy, binding(s) to equipment/component/measurement point with valid time, calibration link, owner.

Onboarding workflow: discovery (browse OPC UA address space / import tag list) -> **proposed bindings** (rules and AGT-07 suggest matches by name patterns and units; confidence shown) -> OT/automation engineer review and approval -> activation -> validation window (shadow) -> live. Every binding change is audited and bitemporal.

## 5. Signal intelligence pipeline (ISO 13374 layers)
| Layer | Our component | Behavior |
|---|---|---|
| Data acquisition | Edge gateway, ingestion | Receive, authenticate, timestamp, buffer |
| Data manipulation | Validation and feature service | Range, rate-of-change, flatline, stale, unit, outlier checks; regime detection; feature extraction (time domain, spectral bands, envelope) |
| State detection | Detector service | Baselines per regime; control charts (EWMA, CUSUM); robust z-scores; multivariate distance (PCA/Mahalanobis); optional learned detectors; persistence logic (n of m) |
| Health assessment | Health service | Indicators combined into a health index with confidence and contributing factors; instrument-health separated from machine-health |
| Prognostics assessment | Trend service | Trend slope, time-to-threshold extrapolation with intervals; RUL models only where validated (arch 14 section 8); never presented as certainty |
| Advisory generation | Event builder | Rules and models yield `ConditionEvent` with severity, evidence references, confidence, suggested follow-up; events are **assessed before creating maintenance demand** unless an approved rule requires immediate action (source §15.4) |

Agents enter **after** advisory generation (CON-003): they receive events, features, trends, and references.

## 6. Operating regimes and baselines
Machines behave differently by load, speed, product, and ambient conditions. Regimes are defined from PLC state, speed, current, and recipe; baselines and thresholds are per regime and versioned (`BaselineProfile`, `ThresholdProfile`). Startup/shutdown transients are excluded or handled separately.

## 7. Alarm and event discipline
- Native SCADA/DCS alarms are mirrored for context; our system never acknowledges, shelves, or modifies them (CON-004).
- Our events inherit alarm-management principles (ISA-18.2/IEC 62682, EEMUA 191): each event requires an expected response; chattering and repeating events are consolidated; floods (more than 10 new events in 10 minutes for an operator audience) trigger incident grouping (`EventIncident`) and suppression of duplicates; review reports track rate per recipient, stale events, and top contributors.
- Outbound budgets: average at most 1 notification per recipient per 10 minutes; hard cap 2; critical safety-relevant events bypass batching but not rationalization (REQ-COL-010).

## 8. Models and prognostics governance (source §15.6)
Every deployed model records: id/version/owner; asset class and operating-context applicability; training and validation data scope; data-quality and missing-data handling; metrics and uncertainty; false-positive/negative behavior; alert/action thresholds and rationale; human review/override; drift monitoring and retraining approval; audit trace from input to recommendation to work outcome. Validation uses **temporal splits** (never random splits for time-dependent data); new models run in shadow mode before affecting users; champion/challenger comparison; no deployment for safety-critical or high-consequence decisions without domain validation, independent review, and required approvals. [RES: PdM review evidence; data scarcity, non-stationarity, opacity]

## 9. Sensor and instrument health
Detect flatline, drift, saturation, noise floor change, impossible rates, and dropouts; distinguish sensor failure from machine degradation using cross-signal checks (for example, current, speed, and vibration agreement); link to calibration records and due dates; raise `instrument.health` events routed to instrumentation technicians.

## 10. PLC state, counters, and meters
Run/stop and fault-state transitions create `PLCStateSample` and optional failure-code suggestions; run hours, starts, cycles, and production counters feed `Meter` records with rollover and reset handling; meter-based PM uses validated meters only (REQ-PMP-*).

## 11. Time
UTC everywhere; source and ingest timestamps both stored; clock-skew detection raises quality warnings; late data backfills respect idempotency.

## 12. Simulator (mandatory for development and CI)
`simulator/README.md` defines an OPC UA server, Modbus device, and MQTT/Sparkplug publisher with scripted scenarios (healthy, bearing wear, misalignment, overheating, sensor drift, flatline, comms outage, alarm flood, regime change). Coding agents must be able to run all OT features without hardware (REQ-CMN-120).

## 13. Requirements
- **REQ-CMN-101** [P0|S2|T] Read-only shall be enforced by credentials, driver allow-lists, network policy, and automated verification (CON-001).
- **REQ-CMN-102** [P0|S2|T] A runtime guard shall block and report any write-class OT call and emit a critical security event.
- **REQ-CMN-103** [P1|S2|T] Edge gateways shall buffer on disk with bounded size/age and replay in order with deduplication after outages.
- **REQ-CMN-104** [P1|S2|T] Gateway configuration shall be pulled as signed bundles; no inbound control channel shall exist.
- **REQ-CMN-105** [P1|S2|T] UNS topic ACLs shall restrict publishers to their namespace and forbid any command-topic publication.
- **REQ-CMN-106** [P1|S2|T] Sparkplug B birth/death certificates shall set signal quality and metadata.
- **REQ-CMN-107** [P1|S2|T] Signal bindings shall follow propose-review-activate with audit and bitemporal history.
- **REQ-CMN-108** [P1|S2|T] The pipeline shall implement ISO 13374 layers as separable stages with persisted intermediate indicators.
- **REQ-CMN-109** [P1|S2|T] Baselines and thresholds shall be per operating regime and versioned.
- **REQ-CMN-110** [P1|S2|T] Events shall be assessed before creating maintenance demand unless an approved rule mandates immediate action.
- **REQ-CMN-111** [P1|S2|T] Floods shall be grouped into incidents with duplicate suppression; rates per recipient shall be reported.
- **REQ-CMN-112** [P1|S2|T] Models shall carry governance metadata and run in shadow before activation; validation shall use temporal splits.
- **REQ-CMN-113** [P2|S4|T] Sensor-versus-machine disambiguation shall use cross-signal consistency checks.
- **REQ-CMN-114** [P1|S2|T] All timestamps shall be UTC with both source and ingest times; clock skew shall be flagged.
- **REQ-CMN-120** [P0|S0|T] The plant simulator shall support the scenarios in `simulator/README.md` and run in CI.
