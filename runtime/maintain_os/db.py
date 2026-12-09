"""SQLite persistence for the Maintain OS local runtime.

The runtime intentionally uses only Python's standard library. SQLite is the
single-node/demo deployment profile; it is not a substitute for a clustered
production database.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
import secrets
import time
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA_VERSION = 4


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def new_id() -> str:
    """Generate a time-sortable UUIDv7 identifier (RFC 9562 layout)."""
    timestamp_ms = int(time.time_ns() // 1_000_000) & ((1 << 48) - 1)
    random_bits = secrets.randbits(74)
    rand_a = random_bits >> 62
    rand_b = random_bits & ((1 << 62) - 1)
    raw = (timestamp_ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=raw))


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


SCHEMA = r"""
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS schema_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tenants (
  id TEXT PRIMARY KEY, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sites (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), code TEXT NOT NULL,
  name TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(tenant_id, code)
);
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), username TEXT NOT NULL,
  name TEXT NOT NULL, email TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','planner','supervisor','technician','requester')),
  locale TEXT NOT NULL DEFAULT 'en', active INTEGER NOT NULL DEFAULT 1,
  password_salt TEXT, password_hash TEXT, password_iterations INTEGER,
  failed_login_count INTEGER NOT NULL DEFAULT 0, locked_until TEXT, password_changed_at TEXT,
  must_change_password INTEGER NOT NULL DEFAULT 0 CHECK(must_change_password IN (0,1)),
  created_at TEXT NOT NULL, UNIQUE(tenant_id, username), UNIQUE(tenant_id, email)
);
CREATE INDEX IF NOT EXISTS users_tenant_active_idx ON users(tenant_id, active, role);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), user_id TEXT NOT NULL REFERENCES users(id),
  expires_at TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_expiry_idx ON sessions(expires_at);
CREATE TABLE IF NOT EXISTS assets (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), site_id TEXT REFERENCES sites(id),
  parent_id TEXT REFERENCES assets(id), code TEXT NOT NULL, name TEXT NOT NULL, class_code TEXT NOT NULL DEFAULT 'GENERIC',
  criticality TEXT NOT NULL DEFAULT 'C' CHECK(criticality IN ('A','B','C')), status TEXT NOT NULL DEFAULT 'operating'
    CHECK(status IN ('operating','down','standby','maintenance')),
  location TEXT, manufacturer TEXT, serial TEXT, version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  UNIQUE(tenant_id, code)
);
CREATE INDEX IF NOT EXISTS assets_tenant_idx ON assets(tenant_id, code);
CREATE TABLE IF NOT EXISTS work_requests (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), number TEXT NOT NULL,
  asset_id TEXT REFERENCES assets(id), title TEXT NOT NULL, description TEXT, priority INTEGER NOT NULL DEFAULT 3 CHECK(priority BETWEEN 1 AND 4),
  status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','screened','converted','rejected','duplicate')),
  source TEXT NOT NULL DEFAULT 'portal', requester_id TEXT REFERENCES users(id), work_order_id TEXT,
  created_at TEXT NOT NULL, UNIQUE(tenant_id, number)
);
CREATE INDEX IF NOT EXISTS requests_tenant_idx ON work_requests(tenant_id, status, created_at);
CREATE TABLE IF NOT EXISTS work_orders (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), number TEXT NOT NULL,
  asset_id TEXT NOT NULL REFERENCES assets(id), title TEXT NOT NULL, description TEXT,
  type TEXT NOT NULL DEFAULT 'corrective' CHECK(type IN ('corrective','preventive','inspection','emergency','condition')),
  priority INTEGER NOT NULL DEFAULT 3 CHECK(priority BETWEEN 1 AND 4),
  status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','planned','approved','scheduled','in_progress','on_hold','completed','closed','cancelled')),
  assigned_to TEXT REFERENCES users(id), permit_required INTEGER NOT NULL DEFAULT 0,
  permit_status TEXT NOT NULL DEFAULT 'none' CHECK(permit_status IN ('none','requested','issued','closed')),
  scheduled_start TEXT, due_at TEXT, started_at TEXT, completed_at TEXT, closed_at TEXT,
  failure_mode TEXT, failure_cause TEXT, remedy TEXT, completion_notes TEXT, emergency_reason TEXT,
  created_by TEXT REFERENCES users(id), pm_plan_id TEXT, version INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(tenant_id, number)
);
CREATE INDEX IF NOT EXISTS workorders_tenant_status_idx ON work_orders(tenant_id, status, priority);
CREATE INDEX IF NOT EXISTS workorders_asset_idx ON work_orders(asset_id, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS wo_open_pm_uq ON work_orders(tenant_id, pm_plan_id)
  WHERE pm_plan_id IS NOT NULL AND status NOT IN ('completed','closed','cancelled');
"""
# The PM plan FK column is added in the second schema segment to keep the
# table declaration readable and preserve SQLite's partial-index semantics.
SCHEMA += r"""
CREATE TABLE IF NOT EXISTS pm_plans (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), asset_id TEXT NOT NULL REFERENCES assets(id),
  name TEXT NOT NULL, interval_days INTEGER NOT NULL CHECK(interval_days > 0), last_done_at TEXT,
  next_due_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pm_due_idx ON pm_plans(tenant_id, active, next_due_at);
CREATE TABLE IF NOT EXISTS inventory_items (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), sku TEXT NOT NULL, name TEXT NOT NULL,
  uom TEXT NOT NULL DEFAULT 'ea', min_qty REAL NOT NULL DEFAULT 0 CHECK(min_qty >= 0), unit_cost REAL NOT NULL DEFAULT 0 CHECK(unit_cost >= 0),
  created_at TEXT NOT NULL, UNIQUE(tenant_id, sku)
);
CREATE TABLE IF NOT EXISTS storerooms (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), name TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE(tenant_id, name)
);
CREATE TABLE IF NOT EXISTS stock (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), storeroom_id TEXT NOT NULL REFERENCES storerooms(id),
  item_id TEXT NOT NULL REFERENCES inventory_items(id), on_hand REAL NOT NULL DEFAULT 0 CHECK(on_hand >= 0),
  reserved REAL NOT NULL DEFAULT 0 CHECK(reserved >= 0), UNIQUE(storeroom_id, item_id)
);
CREATE TABLE IF NOT EXISTS stock_movements (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), item_id TEXT NOT NULL REFERENCES inventory_items(id),
  storeroom_id TEXT NOT NULL REFERENCES storerooms(id), movement_type TEXT NOT NULL CHECK(movement_type IN ('receipt','issue','return','adjust')),
  quantity REAL NOT NULL CHECK(quantity > 0), work_order_id TEXT REFERENCES work_orders(id), idempotency_key TEXT,
  actor_id TEXT REFERENCES users(id), created_at TEXT NOT NULL, UNIQUE(tenant_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS inventory_reservations (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), stock_id TEXT NOT NULL REFERENCES stock(id),
  work_order_id TEXT NOT NULL REFERENCES work_orders(id), item_id TEXT NOT NULL REFERENCES inventory_items(id),
  storeroom_id TEXT NOT NULL REFERENCES storerooms(id), quantity REAL NOT NULL CHECK(quantity > 0),
  status TEXT NOT NULL DEFAULT 'reserved' CHECK(status IN ('reserved','issued','released')),
  idempotency_key TEXT, actor_id TEXT REFERENCES users(id), created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  UNIQUE(tenant_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS reservations_workorder_idx ON inventory_reservations(tenant_id,work_order_id,status);
CREATE TABLE IF NOT EXISTS work_order_labor (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), work_order_id TEXT NOT NULL REFERENCES work_orders(id),
  worker_id TEXT NOT NULL REFERENCES users(id), minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
  work_date TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'web',
  idempotency_key TEXT, created_at TEXT NOT NULL, UNIQUE(tenant_id,idempotency_key)
);
CREATE INDEX IF NOT EXISTS wo_labor_idx ON work_order_labor(tenant_id,work_order_id,work_date);
CREATE TABLE IF NOT EXISTS signals (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), asset_id TEXT NOT NULL REFERENCES assets(id),
  tag TEXT NOT NULL, name TEXT NOT NULL, unit TEXT NOT NULL, warn_high REAL, alarm_high REAL, warn_low REAL, alarm_low REAL,
  persistence INTEGER NOT NULL DEFAULT 3 CHECK(persistence BETWEEN 1 AND 100), noise REAL NOT NULL DEFAULT 0,
  last_value REAL, last_at TEXT, last_quality TEXT, active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL, UNIQUE(tenant_id, tag)
);
CREATE TABLE IF NOT EXISTS signal_samples (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), signal_id TEXT NOT NULL REFERENCES signals(id),
  source_id TEXT NOT NULL, observed_at TEXT NOT NULL, value REAL NOT NULL,
  quality TEXT NOT NULL CHECK(quality IN ('good','uncertain','bad')), received_at TEXT NOT NULL,
  UNIQUE(tenant_id, source_id)
);
CREATE INDEX IF NOT EXISTS signal_samples_time_idx ON signal_samples(tenant_id, signal_id, observed_at DESC);
CREATE TABLE IF NOT EXISTS condition_events (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), signal_id TEXT REFERENCES signals(id),
  asset_id TEXT NOT NULL REFERENCES assets(id), severity TEXT NOT NULL CHECK(severity IN ('info','warning','alarm','critical')),
  event_type TEXT NOT NULL, message TEXT NOT NULL, observed_value REAL, threshold REAL,
  status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','acknowledged','assessed','dismissed','converted')),
  dedupe_key TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(tenant_id, dedupe_key)
);
CREATE INDEX IF NOT EXISTS events_tenant_idx ON condition_events(tenant_id, status, created_at DESC);
CREATE TABLE IF NOT EXISTS audit_events (
  tenant_id TEXT NOT NULL REFERENCES tenants(id), seq INTEGER NOT NULL, actor_id TEXT, actor_type TEXT NOT NULL,
  action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, payload_json TEXT NOT NULL,
  trace_id TEXT, prev_hash TEXT NOT NULL, hash TEXT NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY(tenant_id, seq)
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_events BEGIN SELECT RAISE(ABORT, 'audit events are immutable'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_events BEGIN SELECT RAISE(ABORT, 'audit events are immutable'); END;
CREATE TABLE IF NOT EXISTS outbox_events (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL, created_at TEXT NOT NULL, published_at TEXT
);
CREATE INDEX IF NOT EXISTS outbox_pending_idx ON outbox_events(published_at, created_at);
CREATE TABLE IF NOT EXISTS idempotency_records (
  tenant_id TEXT NOT NULL REFERENCES tenants(id), idempotency_key TEXT NOT NULL, request_hash TEXT NOT NULL,
  response_status INTEGER NOT NULL, response_json TEXT NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY(tenant_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS settings (
  tenant_id TEXT NOT NULL REFERENCES tenants(id), key TEXT NOT NULL, value_json TEXT NOT NULL,
  updated_by TEXT, updated_at TEXT NOT NULL, PRIMARY KEY(tenant_id, key)
);
CREATE TABLE IF NOT EXISTS agent_runs (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), actor_id TEXT REFERENCES users(id),
  agent_id TEXT NOT NULL, status TEXT NOT NULL, input_text TEXT NOT NULL, result_json TEXT NOT NULL,
  tool_calls INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, completed_at TEXT
);
CREATE TABLE IF NOT EXISTS agent_steps (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), run_id TEXT NOT NULL REFERENCES agent_runs(id),
  agent_id TEXT NOT NULL, step_name TEXT NOT NULL, tool_name TEXT, input_json TEXT NOT NULL,
  output_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS proposals (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), run_id TEXT NOT NULL REFERENCES agent_runs(id),
  agent_id TEXT NOT NULL, title TEXT NOT NULL, summary TEXT NOT NULL, rationale_json TEXT NOT NULL,
  evidence_json TEXT NOT NULL, confidence REAL NOT NULL CHECK(confidence BETWEEN 0 AND 1),
  uncertainty TEXT NOT NULL, alternatives_json TEXT NOT NULL, action_name TEXT NOT NULL,
  action_payload_json TEXT NOT NULL, risk_class TEXT NOT NULL CHECK(risk_class IN ('R0','R1','R2','R3','R4')),
  policy_decision TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','executed','denied','expired')),
  decided_by TEXT REFERENCES users(id), decided_at TEXT, result_ref TEXT, expires_at TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS proposals_pending_idx ON proposals(tenant_id, status, created_at DESC);
CREATE TABLE IF NOT EXISTS notifications (
  id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), user_id TEXT REFERENCES users(id),
  title TEXT NOT NULL, body TEXT NOT NULL, href TEXT, created_at TEXT NOT NULL, read_at TEXT
);
"""


class Database:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self._local = threading.local()
        if self.path != ":memory:":
            Path(self.path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=15, isolation_level=None, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=15000")
        if self.path != ":memory:":
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        # Service reads inside a transaction share the same connection, so
        # nested service calls see uncommitted writes and remain atomic.
        current = getattr(self._local, "connection", None)
        if current is not None:
            yield current
            return
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self, immediate: bool = True) -> Iterator[sqlite3.Connection]:
        current = getattr(self._local, "connection", None)
        depth = getattr(self._local, "depth", 0)
        if current is not None:
            savepoint = f"maintain_os_sp_{depth}"
            current.execute(f"SAVEPOINT {savepoint}")
            self._local.depth = depth + 1
            try:
                yield current
                current.execute(f"RELEASE SAVEPOINT {savepoint}")
            except Exception:
                current.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                current.execute(f"RELEASE SAVEPOINT {savepoint}")
                raise
            finally:
                self._local.depth = depth
            return

        conn = self.connect()
        self._local.connection = conn
        self._local.depth = 1
        try:
            conn.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            self._local.connection = None
            self._local.depth = 0
            conn.close()

    def initialize(self) -> None:
        # executescript commits around its script; keep schema setup separate
        # from data migrations so an interrupted startup can be retried safely.
        with self.connection() as conn:
            exists = self._meta_exists(conn)
            version_row = conn.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone() if exists else None
            if version_row is None:
                conn.executescript(SCHEMA)
                conn.execute("INSERT OR REPLACE INTO schema_meta(key,value) VALUES('schema_version',?)", (str(SCHEMA_VERSION),))
            else:
                version = int(version_row[0])
                if version > SCHEMA_VERSION:
                    raise RuntimeError(f"Database schema version {version} is newer than this runtime supports ({SCHEMA_VERSION}).")
                while version < SCHEMA_VERSION:
                    if version == 1:
                        self._migrate_v1_to_v2(conn)
                        version = 2
                    elif version == 2:
                        self._migrate_v2_to_v3(conn)
                        version = 3
                    elif version == 3:
                        self._migrate_v3_to_v4(conn)
                        version = 4
                    else:
                        raise RuntimeError(f"No migration path from database schema version {version}.")
        self.seed_demo()

    @staticmethod
    def _migrate_v1_to_v2(conn: sqlite3.Connection) -> None:
        """Forward-only, data-preserving migration from the alpha.2 schema."""
        columns = {row[1] for row in conn.execute("PRAGMA table_info(assets)")}
        if "version" not in columns:
            conn.execute("ALTER TABLE assets ADD COLUMN version INTEGER NOT NULL DEFAULT 1")
        signal_columns = {row[1] for row in conn.execute("PRAGMA table_info(signals)")}
        if "warn_low" not in signal_columns:
            conn.execute("ALTER TABLE signals ADD COLUMN warn_low REAL")
        if "alarm_low" not in signal_columns:
            conn.execute("ALTER TABLE signals ADD COLUMN alarm_low REAL")
        conn.executescript("""
          CREATE TABLE IF NOT EXISTS inventory_reservations (
            id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), stock_id TEXT NOT NULL REFERENCES stock(id),
            work_order_id TEXT NOT NULL REFERENCES work_orders(id), item_id TEXT NOT NULL REFERENCES inventory_items(id),
            storeroom_id TEXT NOT NULL REFERENCES storerooms(id), quantity REAL NOT NULL CHECK(quantity > 0),
            status TEXT NOT NULL DEFAULT 'reserved' CHECK(status IN ('reserved','issued','released')),
            idempotency_key TEXT, actor_id TEXT REFERENCES users(id), created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            UNIQUE(tenant_id,idempotency_key)
          );
          CREATE INDEX IF NOT EXISTS reservations_workorder_idx ON inventory_reservations(tenant_id,work_order_id,status);
          CREATE TABLE IF NOT EXISTS work_order_labor (
            id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL REFERENCES tenants(id), work_order_id TEXT NOT NULL REFERENCES work_orders(id),
            worker_id TEXT NOT NULL REFERENCES users(id), minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
            work_date TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'web',
            idempotency_key TEXT, created_at TEXT NOT NULL, UNIQUE(tenant_id,idempotency_key)
          );
          CREATE INDEX IF NOT EXISTS wo_labor_idx ON work_order_labor(tenant_id,work_order_id,work_date);
        """)
        conn.execute("UPDATE schema_meta SET value='2' WHERE key='schema_version'")

    @staticmethod
    def _migrate_v2_to_v3(conn: sqlite3.Connection) -> None:
        """Add local-password credential and lockout fields without changing users."""
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        additions = {
            "password_salt": "TEXT",
            "password_hash": "TEXT",
            "password_iterations": "INTEGER",
            "failed_login_count": "INTEGER NOT NULL DEFAULT 0",
            "locked_until": "TEXT",
            "password_changed_at": "TEXT",
        }
        for name, declaration in additions.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE users ADD COLUMN {name} {declaration}")
        conn.execute("CREATE INDEX IF NOT EXISTS users_tenant_active_idx ON users(tenant_id, active, role)")
        conn.execute("UPDATE schema_meta SET value='3' WHERE key='schema_version'")

    @staticmethod
    def _migrate_v3_to_v4(conn: sqlite3.Connection) -> None:
        """Add forced first-login password rotation without changing accounts."""
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        if "must_change_password" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 0 CHECK(must_change_password IN (0,1))")
        conn.execute("UPDATE schema_meta SET value='4' WHERE key='schema_version'")

    def backup_to(self, destination: str | Path) -> dict[str, Any]:
        """Create a consistent SQLite online backup and verify it before return."""
        target = Path(destination).expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        if target == Path(self.path).expanduser().resolve():
            raise ValueError("Backup destination must differ from the live database path.")
        with self.connection() as source:
            with sqlite3.connect(str(target)) as backup:
                source.backup(backup)
                result = backup.execute("PRAGMA integrity_check").fetchone()[0]
                version = backup.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0]
        if result != "ok" or int(version) != SCHEMA_VERSION:
            target.unlink(missing_ok=True)
            raise RuntimeError("SQLite backup verification failed.")
        return {"path": str(target), "integrity": result, "schema_version": int(version), "size_bytes": target.stat().st_size}

    @staticmethod
    def _meta_exists(conn: sqlite3.Connection) -> bool:
        return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_meta'").fetchone() is not None

    def seed_demo(self) -> None:
        with self.transaction() as conn:
            if conn.execute("SELECT 1 FROM tenants WHERE slug='demo'").fetchone():
                return
            now = utcnow()
            tenant_id = new_id()
            site_id = new_id()
            conn.execute("INSERT INTO tenants(id,slug,name,created_at) VALUES(?,?,?,?)", (tenant_id, "demo", "Demo Industrial Site", now))
            conn.execute("INSERT INTO sites(id,tenant_id,code,name,created_at) VALUES(?,?,?,?,?)", (site_id, tenant_id, "SITE-01", "Utilities Plant", now))
            demo_users = [
                ("admin", "Site Administrator", "admin@example.local", "admin", "en"),
                ("planner", "Maintenance Planner", "planner@example.local", "planner", "en"),
                ("supervisor", "Maintenance Supervisor", "supervisor@example.local", "supervisor", "en"),
                ("technician", "Field Technician", "technician@example.local", "technician", "ar"),
                ("requester", "Operations Requester", "requester@example.local", "requester", "zh"),
            ]
            users: dict[str, str] = {}
            for username, name, email, role, locale in demo_users:
                uid = new_id(); users[username] = uid
                conn.execute("INSERT INTO users(id,tenant_id,username,name,email,role,locale,created_at) VALUES(?,?,?,?,?,?,?,?)",
                             (uid, tenant_id, username, name, email, role, locale, now))
            assets = [
                ("P-101", "Cooling Water Pump", "PUMP", "A", "operating", "Utilities / Bay 1"),
                ("C-201", "Air Compressor", "COMPRESSOR", "A", "operating", "Utilities / Bay 2"),
                ("M-301", "Main Drive Motor", "MOTOR", "B", "operating", "Production / Line 1"),
            ]
            asset_ids: dict[str, str] = {}
            for code, name, cls, crit, status, loc in assets:
                aid = new_id(); asset_ids[code] = aid
                conn.execute("INSERT INTO assets(id,tenant_id,site_id,code,name,class_code,criticality,status,location,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                             (aid, tenant_id, site_id, code, name, cls, crit, status, loc, now, now))
            items = [("BRG-6205", "Deep groove bearing 6205", "ea", 4, 18.5), ("SEAL-45", "Mechanical seal 45 mm", "ea", 2, 72.0), ("GREASE-EP2", "EP2 bearing grease", "kg", 5, 8.0)]
            store_id = new_id()
            conn.execute("INSERT INTO storerooms(id,tenant_id,name,created_at) VALUES(?,?,?,?)", (store_id, tenant_id, "Main Store", now))
            for sku, name, uom, min_qty, cost in items:
                iid = new_id()
                conn.execute("INSERT INTO inventory_items(id,tenant_id,sku,name,uom,min_qty,unit_cost,created_at) VALUES(?,?,?,?,?,?,?,?)",
                             (iid, tenant_id, sku, name, uom, min_qty, cost, now))
                qty = {"BRG-6205": 8.0, "SEAL-45": 1.0, "GREASE-EP2": 14.0}[sku]
                conn.execute("INSERT INTO stock(id,tenant_id,storeroom_id,item_id,on_hand,reserved) VALUES(?,?,?,?,?,0)",
                             (new_id(), tenant_id, store_id, iid, qty))
            signals = [
                ("P-101", "plant/utilities/p-101/vibration", "Pump bearing vibration", "mm/s", 4.5, 7.1, 3, 0.15, 2.2),
                ("P-101", "plant/utilities/p-101/bearing-temp", "Pump bearing temperature", "degC", 80, 95, 3, 1.2, 58.0),
                ("C-201", "plant/utilities/c-201/discharge-pressure", "Compressor discharge pressure", "bar", 8.8, 9.5, 3, 0.1, 7.5),
            ]
            for code, tag, name, unit, warn, alarm, persistence, noise, baseline in signals:
                sid = new_id()
                conn.execute("INSERT INTO signals(id,tenant_id,asset_id,tag,name,unit,warn_high,alarm_high,persistence,noise,last_value,last_at,last_quality,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             (sid, tenant_id, asset_ids[code], tag, name, unit, warn, alarm, persistence, noise, baseline, now, "good", now))
                for idx in range(6):
                    val = baseline + ((idx % 3) - 1) * noise * 0.25
                    conn.execute("INSERT INTO signal_samples(id,tenant_id,signal_id,source_id,observed_at,value,quality,received_at) VALUES(?,?,?,?,?,?,?,?)",
                                 (new_id(), tenant_id, sid, f"seed:{sid}:{idx}", now, val, "good", now))
            conn.execute("INSERT INTO settings(tenant_id,key,value_json,updated_by,updated_at) VALUES(?,?,?,?,?)",
                         (tenant_id, "agent.kill_switch", canonical({"enabled": False}), users["admin"], now))
            conn.execute("INSERT INTO settings(tenant_id,key,value_json,updated_by,updated_at) VALUES(?,?,?,?,?)",
                         (tenant_id, "agent.autonomy", canonical({"default": "propose", "R4": "deny", "safety_ceiling": "propose"}), users["admin"], now))
            # A small, clearly synthetic work queue demonstrates the role-scoped
            # technician view and the preventive scheduler on first launch.
            sample_wo = new_id()
            conn.execute("INSERT INTO work_orders(id,tenant_id,number,asset_id,title,description,type,priority,status,assigned_to,permit_required,started_at,created_by,version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (sample_wo, tenant_id, "WO-00001", asset_ids["M-301"], "Inspect motor coupling alignment", "Synthetic demo work order. Verify alignment and record findings.", "inspection", 2, "in_progress", users["technician"], 0, now, users["planner"], 1, now, now))
            conn.execute("INSERT INTO settings(tenant_id,key,value_json,updated_by,updated_at) VALUES(?,?,?,?,?)",
                         (tenant_id, "sequence:WO", canonical(1), users["admin"], now))
            sample_request = new_id()
            conn.execute("INSERT INTO work_requests(id,tenant_id,number,asset_id,title,description,priority,status,source,requester_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                         (sample_request, tenant_id, "RQ-00001", asset_ids["P-101"], "Review intermittent pump vibration", "Synthetic demonstration request for maintenance screening.", 2, "new", "portal", users["requester"], now))
            conn.execute("INSERT INTO settings(tenant_id,key,value_json,updated_by,updated_at) VALUES(?,?,?,?,?)",
                         (tenant_id, "sequence:RQ", canonical(1), users["admin"], now))
            conn.execute("INSERT INTO pm_plans(id,tenant_id,asset_id,name,interval_days,last_done_at,next_due_at,active,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                         (new_id(), tenant_id, asset_ids["C-201"], "Compressor monthly inspection", 30, None, now, 1, now))
            append_audit(conn, tenant_id, users["admin"], "system", "system.seeded", "tenant", tenant_id,
                         {"assets": len(assets), "users": len(demo_users), "store_items": len(items), "demo_work_orders": 1, "demo_requests": 1, "pm_plans": 1})


def append_audit(conn: sqlite3.Connection, tenant_id: str, actor_id: str | None, actor_type: str,
                 action: str, entity_type: str, entity_id: str, payload: dict[str, Any], trace_id: str | None = None) -> dict[str, Any]:
    last = conn.execute("SELECT seq,hash FROM audit_events WHERE tenant_id=? ORDER BY seq DESC LIMIT 1", (tenant_id,)).fetchone()
    seq = int(last["seq"] + 1) if last else 1
    prev_hash = str(last["hash"]) if last else "GENESIS"
    created_at = utcnow()
    actor = actor_id or "system"
    payload_json = canonical(payload)
    hash_input = "|".join([prev_hash, str(seq), tenant_id, actor, actor_type, action, entity_type, entity_id, payload_json, created_at])
    digest = sha256(hash_input)
    conn.execute("INSERT INTO audit_events(tenant_id,seq,actor_id,actor_type,action,entity_type,entity_id,payload_json,trace_id,prev_hash,hash,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                 (tenant_id, seq, actor, actor_type, action, entity_type, entity_id, payload_json, trace_id, prev_hash, digest, created_at))
    return {"seq": seq, "hash": digest, "created_at": created_at}


def verify_audit(conn: sqlite3.Connection, tenant_id: str) -> dict[str, Any]:
    rows = conn.execute("SELECT * FROM audit_events WHERE tenant_id=? ORDER BY seq", (tenant_id,)).fetchall()
    prev = "GENESIS"
    for expected, row in enumerate(rows, start=1):
        expected_input = "|".join([prev, str(row["seq"]), tenant_id, row["actor_id"] or "system", row["actor_type"],
                                   row["action"], row["entity_type"], row["entity_id"], row["payload_json"], row["created_at"]])
        digest = sha256(expected_input)
        if row["seq"] != expected or row["prev_hash"] != prev or row["hash"] != digest:
            return {"ok": False, "count": len(rows), "broken_at": row["seq"]}
        prev = digest
    return {"ok": True, "count": len(rows), "head": prev}
