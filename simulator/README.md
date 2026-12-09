# Plant Simulator Specification

Mandatory for development and CI (REQ-CMN-120). Implemented in slice S0; extended in S2.

## Components
- **OPC UA server** exposing a simulated address space (pumps, motors, compressors, fans) with read-only access for our client; an optional "write-enabled" test mode exists only to prove that our gateway never writes (SCN-011).
- **Modbus TCP device** simulators with register maps and word-order variants.
- **MQTT/Sparkplug B publisher** with birth/death certificates and metric metadata.
- **Historian stub** serving backfill queries.
- **Manual input generator** (rounds, handheld readings, lab results).

## Scenario scripting (YAML)
Each scenario defines assets, signals (kind, unit, range, noise model), regimes, and injected events over time with seed control for determinism.

## Required scenarios
1. `healthy`: stable operation with regime changes.
2. `bearing_wear`: DE vibration and temperature drift upward over six simulated days (SCN-003).
3. `misalignment`: 2x running-speed vibration component growth.
4. `overheating`: bearing/motor temperature rise with current change.
5. `sensor_drift`: slow offset on one transmitter without machine change.
6. `sensor_flatline`: accelerometer stuck at constant value (SCN-009).
7. `comms_outage`: gateway link loss and recovery with buffered replay (REQ-CMN-103).
8. `alarm_flood`: cascading alarms from a trip (SCN-008).
9. `regime_change`: step load change (SCN-010).
10. `plc_fault_codes`: fault code sequences mapped to failure modes.
11. `clock_skew`: source timestamps drifting.
12. `write_attempt_probe`: instrumentation that records any write-class request received (SCN-011).

## Interfaces
- Control API (HTTP) to start/stop scenarios and advance simulated time; deterministic with seeds.
- Emits ground-truth labels for evals (onset times, root causes) to a separate channel not visible to the system under test.
- Packet-capture helper for egress verification.

## Outputs
Docker image `plant-simulator`, Compose profile `sim`, CLI `make sim`, fixtures for `evals/`.
