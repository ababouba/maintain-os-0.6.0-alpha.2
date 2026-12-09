# Open Questions

Format: `OQ-nn` | owner | needed-by slice | default if unanswered. Agents MUST NOT silently decide safety-relevant questions.

- **OQ-01** Pilot industry and first asset class. Default: rotating equipment (pumps, motors, compressors, fans) with vibration, temperature, current. Needed by S2.
- **OQ-02** First ERP adapter targets. Default: generic REST/CSV/SFTP plus one open-source ERP as reference. Needed by S5.
- **OQ-03** Offline sync engine: custom outbox protocol (baseline) vs PowerSync/ElectricSQL/Zero (license and fit to verify). Needed by S1 spike. See ADR-0015.
- **OQ-04** Time-series storage threshold at which to adopt an adapter (TimescaleDB TSL features, ClickHouse, VictoriaMetrics). Default: PostgreSQL partitioning. Needed by S2 load test.
- **OQ-05** Default on-premises LLM family and embedding model for sensitive tenants; license check of chosen weights. Needed by S3.
- **OQ-06** Final product name and trademark policy. Needed before 1.0.
- **OQ-07** OPC UA client library choice and license posture (candidates: asyncua LGPL-3.0 unmodified dependency, open62541 MPL-2.0, node-opcua MIT, Eclipse Milo EPL-2.0). Needed by S2. [UNVERIFIED licenses]
- **OQ-08** Regulated-industry profiles to ship first (oil and gas, pharma, nuclear-adjacent, food, utilities). Default: generic plus oil and gas overlay (ISO 14224 taxonomy). Needed by S4.
- **OQ-09** Chat connectors for China (WeCom, DingTalk, Feishu) and WhatsApp/Telegram: legal and API terms review. Needed by S4.
- **OQ-10** Data residency defaults and retention schedules per jurisdiction. Needed by S1.
