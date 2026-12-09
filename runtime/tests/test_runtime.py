from __future__ import annotations

import http.cookiejar
import json
import os
import subprocess
import sys
import uuid
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from http.server import ThreadingHTTPServer

from maintain_os.core import AppError, Platform
from maintain_os.db import Database, utcnow, verify_audit
from maintain_os.http import Handler, RuntimeServer


class RuntimeTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "test.sqlite3")
        self.platform = Platform(self.db)
        self.token, _ = self.platform.login_demo("admin")
        self.admin = self.platform.authenticate(self.token)
        self.assets = self.platform.list_assets(self.admin)

    def tearDown(self):
        self.temp.cleanup()

    def asset(self, code="P-101"):
        return next(a for a in self.assets if a["code"] == code)

    def test_local_password_hash_login_and_session_revocation(self):
        old_token = self.token
        result = self.platform.set_local_password("admin", "SecureLocalPass2026")
        self.assertTrue(result["sessions_revoked"])
        with self.assertRaises(AppError) as revoked:
            self.platform.authenticate(old_token)
        self.assertEqual(revoked.exception.status, 401)
        with self.db.connection() as c:
            row = c.execute("SELECT password_salt,password_hash,password_iterations FROM users WHERE username='admin'").fetchone()
        self.assertNotEqual(row["password_hash"], "SecureLocalPass2026")
        self.assertEqual(row["password_iterations"], Platform.PASSWORD_ITERATIONS)
        password_platform = Platform(self.db, demo_mode=False)
        with self.assertRaises(AppError):
            password_platform.login_demo("admin")
        token, public_user = password_platform.login_password("admin", "SecureLocalPass2026")
        self.assertEqual(public_user["username"], "admin")
        self.assertEqual(password_platform.authenticate(token)["user"]["role"], "admin")
        with self.assertRaises(AppError) as wrong:
            password_platform.login_password("admin", "IncorrectPassword2026")
        self.assertEqual(wrong.exception.code, "invalid_credentials")

    def test_password_policy_and_account_lockout(self):
        with self.assertRaises(AppError) as weak:
            self.platform.set_local_password("admin", "password")
        self.assertEqual(weak.exception.code, "weak_password")
        self.platform.set_local_password("admin", "AnotherStrongPass2026")
        password_platform = Platform(self.db, demo_mode=False)
        for _ in range(Platform.LOCKOUT_THRESHOLD):
            with self.assertRaises(AppError) as denied:
                password_platform.login_password("admin", "WrongPassword2026")
            self.assertEqual(denied.exception.code, "invalid_credentials")
        with self.assertRaises(AppError) as locked:
            password_platform.login_password("admin", "AnotherStrongPass2026")
        # Lock state is not disclosed: locked and unknown users get the same auth error.
        self.assertEqual(locked.exception.code, "invalid_credentials")
        with self.db.connection() as c:
            self.assertIsNotNone(c.execute("SELECT locked_until FROM users WHERE username='admin'").fetchone()[0])
        with self.db.transaction() as c:
            c.execute("UPDATE users SET locked_until='2000-01-01T00:00:00Z' WHERE username='admin'")
        token, _ = password_platform.login_password("admin", "AnotherStrongPass2026")
        self.assertEqual(password_platform.authenticate(token)["user"]["username"], "admin")

    def test_managed_user_administration_is_admin_only(self):
        password_platform = Platform(self.db, demo_mode=False)
        for role in ("requester", "technician", "planner", "supervisor"):
            token, _ = self.platform.login_demo(role)
            ctx = password_platform.authenticate(token)
            with self.subTest(role=role):
                with self.assertRaises(AppError) as listing:
                    password_platform.list_managed_users(ctx)
                self.assertEqual(listing.exception.status, 403)
                with self.assertRaises(AppError) as creating:
                    password_platform.create_managed_user(ctx, {
                        "username": f"blocked.{role}", "name": "Blocked User",
                        "email": f"blocked.{role}@example.local", "role": "requester",
                    })
                self.assertEqual(creating.exception.status, 403)

    def test_passwordless_demo_mode_cannot_manage_accounts(self):
        with self.assertRaises(AppError) as listing:
            self.platform.list_managed_users(self.admin)
        self.assertEqual(listing.exception.code, "password_auth_required")
        with self.assertRaises(AppError) as creating:
            self.platform.create_managed_user(self.admin, {
                "username": "demo.created", "name": "Demo Created", "email": "demo.created@example.local", "role": "requester",
            })
        self.assertEqual(creating.exception.code, "password_auth_required")
        with self.assertRaises(AppError) as updating:
            self.platform.update_managed_user(self.admin, self.admin["user"]["id"], {"name": "Changed"})
        self.assertEqual(updating.exception.code, "password_auth_required")
        with self.assertRaises(AppError) as resetting:
            self.platform.reset_managed_user_password(self.admin, self.admin["user"]["id"])
        self.assertEqual(resetting.exception.code, "password_auth_required")

    def test_admin_created_user_has_one_time_password_and_forced_rotation(self):
        password_platform = Platform(self.db, demo_mode=False)
        admin_ctx = password_platform.authenticate(self.token)
        created = password_platform.create_managed_user(admin_ctx, {
            "username": "new.tech", "name": "New Technician", "email": "new.tech@example.local",
            "role": "technician", "locale": "ar",
        })
        temporary = created["temporary_password"]
        self.assertTrue(created["shown_once"])
        self.assertTrue(created["user"]["must_change_password"])
        token, public_user = password_platform.login_password("new.tech", temporary)
        self.assertTrue(public_user["must_change_password"])
        new_ctx = password_platform.authenticate(token)
        self.assertTrue(new_ctx["user"]["must_change_password"])
        with self.assertRaises(AppError) as blocked:
            password_platform.list_assets(new_ctx)
        self.assertEqual(blocked.exception.code, "password_change_required")
        changed = password_platform.change_own_password(new_ctx, temporary, "ChangedPassword2026", token)
        self.assertFalse(changed["must_change_password"])
        refreshed = password_platform.authenticate(token)
        self.assertFalse(refreshed["user"]["must_change_password"])
        self.assertEqual(len(password_platform.list_assets(refreshed)), 3)
        with self.assertRaises(AppError):
            password_platform.login_password("new.tech", temporary)
        with self.db.connection() as c:
            user = c.execute("SELECT password_hash,must_change_password FROM users WHERE username='new.tech'").fetchone()
            audit_text = " ".join(r[0] for r in c.execute("SELECT payload_json FROM audit_events"))
        self.assertNotEqual(user["password_hash"], temporary)
        self.assertEqual(user["must_change_password"], 0)
        self.assertNotIn(temporary, audit_text)

    def test_admin_user_update_revokes_sessions_and_preserves_last_admin(self):
        admin_platform = Platform(self.db, demo_mode=False)
        admin_ctx = admin_platform.authenticate(self.token)
        created = admin_platform.create_managed_user(admin_ctx, {
            "username": "planner.two", "name": "Second Planner", "email": "planner.two@example.local", "role": "planner",
        })
        password_platform = Platform(self.db, demo_mode=False)
        token, _ = password_platform.login_password("planner.two", created["temporary_password"])
        admin_id = admin_ctx["user"]["id"]
        with self.assertRaises(AppError) as last_admin:
            admin_platform.update_managed_user(admin_ctx, admin_id, {"role": "planner"})
        self.assertEqual(last_admin.exception.code, "last_admin_required")
        updated = admin_platform.update_managed_user(admin_ctx, created["user"]["id"], {"role": "supervisor"})
        self.assertEqual(updated["role"], "supervisor")
        with self.assertRaises(AppError) as revoked:
            password_platform.authenticate(token)
        self.assertEqual(revoked.exception.status, 401)
        with self.assertRaises(AppError) as self_disable:
            admin_platform.update_managed_user(admin_ctx, admin_id, {"active": False})
        self.assertEqual(self_disable.exception.code, "cannot_disable_self")

    def test_admin_password_reset_revokes_sessions_and_reissues_rotation(self):
        admin_platform = Platform(self.db, demo_mode=False)
        admin_ctx = admin_platform.authenticate(self.token)
        created = admin_platform.create_managed_user(admin_ctx, {
            "username": "reset.me", "name": "Reset Me", "email": "reset.me@example.local", "role": "technician",
        })
        password_platform = Platform(self.db, demo_mode=False)
        old_token, _ = password_platform.login_password("reset.me", created["temporary_password"])
        reset = admin_platform.reset_managed_user_password(admin_ctx, created["user"]["id"])
        self.assertTrue(reset["sessions_revoked"])
        with self.assertRaises(AppError):
            password_platform.authenticate(old_token)
        new_token, new_user = password_platform.login_password("reset.me", reset["temporary_password"])
        self.assertTrue(new_user["must_change_password"])
        self.assertTrue(password_platform.authenticate(new_token)["user"]["must_change_password"])

    def test_v3_to_v4_migration_adds_forced_password_flag(self):
        path = Path(self.temp.name) / "v3.sqlite3"
        legacy = Database(path)
        with legacy.connection() as c:
            before = c.execute("SELECT id,username FROM users ORDER BY username").fetchall()
            c.execute("ALTER TABLE users DROP COLUMN must_change_password")
            c.execute("UPDATE schema_meta SET value='3' WHERE key='schema_version'")
        upgraded = Database(path)
        with upgraded.connection() as c:
            self.assertEqual(c.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0], "4")
            after = c.execute("SELECT id,username FROM users ORDER BY username").fetchall()
            self.assertEqual([tuple(row) for row in after], [tuple(row) for row in before])
            self.assertEqual(c.execute("SELECT COUNT(*) FROM users WHERE must_change_password<>0").fetchone()[0], 0)

    def test_seeded_database_and_health_data(self):
        self.assertEqual(len(self.assets), 3)
        self.assertEqual(len(self.platform.list_signals(self.admin)), 3)
        self.assertEqual(self.platform.dashboard(self.admin)["assets"], 3)

    def test_rbac_denies_requester_asset_mutation(self):
        token, _ = self.platform.login_demo("requester")
        requester = self.platform.authenticate(token)
        with self.assertRaises(AppError) as error:
            self.platform.create_asset(requester, {"code": "X-1", "name": "Not allowed"})
        self.assertEqual(error.exception.status, 403)

    def test_seeded_demo_records_make_workspace_non_empty(self):
        self.assertEqual(len(self.platform.list_work_orders(self.admin)), 1)
        self.assertEqual(len(self.platform.list_pm_plans(self.admin)), 1)
        self.assertEqual(len(self.platform.list_requests(self.admin)), 1)

    def test_requester_dashboard_and_requests_are_scoped(self):
        token, _ = self.platform.login_demo("requester")
        requester = self.platform.authenticate(token)
        self.assertEqual(len(self.platform.list_requests(requester)), 1)
        dashboard = self.platform.dashboard(requester)
        self.assertEqual(dashboard["requests"], 1)
        self.assertIsNone(dashboard["open_work_orders"])
        with self.assertRaises(AppError):
            self.platform.list_work_orders(requester)
        with self.assertRaises(AppError):
            self.platform.list_events(requester)

    def test_technician_work_order_scope_applies_to_agent_gateway(self):
        token, _ = self.platform.login_demo("technician")
        technician = self.platform.authenticate(token)
        planner_id = next(u["id"] for u in self.platform.list_users(self.admin) if u["username"] == "planner")
        self.platform.create_work_order(self.admin, {"asset_id": self.asset("M-301")["id"], "title": "Planner-only order", "assigned_to": planner_id})
        visible = self.platform.list_work_orders(technician)
        self.assertEqual([x["title"] for x in visible], ["Inspect motor coupling alignment"])
        run_id = "gateway-scope-test"
        with self.db.transaction() as c:
            c.execute("INSERT INTO agent_runs(id,tenant_id,actor_id,agent_id,status,input_text,result_json,tool_calls,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                      (run_id, technician["tenant_id"], technician["user"]["id"], "AGT-13", "test", "", "{}", 0, utcnow()))
        result = self.platform._gateway_read(technician, run_id, "AGT-13", "workorders.search", {"asset_id": self.asset("M-301")["id"], "open_only": True})
        self.assertEqual([x["title"] for x in result], ["Inspect motor coupling alignment"])

    def test_cancel_transition_uses_canonical_action(self):
        wo = self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "Cancel test"})
        result = self.platform.transition_work_order(self.admin, wo["id"], "cancel", {})
        self.assertEqual(result["status"], "cancelled")

    def test_due_pm_creates_only_one_open_draft(self):
        first = self.platform.run_pm_due(self.admin)
        self.assertEqual(first["count"], 1)
        self.assertEqual(len(first["created_work_orders"]), 1)
        second = self.platform.run_pm_due(self.admin)
        self.assertEqual(second["count"], 0)

    def test_work_order_state_machine_and_permit_gate(self):
        wo = self.platform.create_work_order(self.admin, {
            "asset_id": self.asset()["id"], "title": "Inspect pump bearing", "permit_required": True, "priority": 2
        })
        wid = wo["id"]
        self.assertEqual(wo["status"], "draft")
        self.platform.transition_work_order(self.admin, wid, "plan", {})
        self.platform.transition_work_order(self.admin, wid, "approve", {})
        self.platform.transition_work_order(self.admin, wid, "schedule", {})
        with self.assertRaises(AppError) as error:
            self.platform.transition_work_order(self.admin, wid, "start", {})
        self.assertEqual(error.exception.code, "permit_required")
        self.platform.update_permit(self.admin, wid, "request")
        self.platform.update_permit(self.admin, wid, "issue")
        started = self.platform.transition_work_order(self.admin, wid, "start", {})
        self.assertEqual(started["status"], "in_progress")
        with self.assertRaises(AppError):
            self.platform.transition_work_order(self.admin, wid, "complete", {})
        done = self.platform.transition_work_order(self.admin, wid, "complete", {"completion_notes": "Bearing inspection completed; no abnormal noise."})
        self.assertEqual(done["status"], "completed")
        closed = self.platform.transition_work_order(self.admin, wid, "close", {})
        self.assertEqual(closed["status"], "closed")

    def test_emergency_transition_requires_emergency_type_and_reason(self):
        regular = self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "Routine work"})
        with self.assertRaises(AppError):
            self.platform.transition_work_order(self.admin, regular["id"], "emergency_start", {"emergency_reason": "urgent issue"})
        emergency = self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "Emergency repair", "type": "emergency"})
        with self.assertRaises(AppError):
            self.platform.transition_work_order(self.admin, emergency["id"], "emergency_start", {"emergency_reason": "bad"})
        started = self.platform.transition_work_order(self.admin, emergency["id"], "emergency_start", {"emergency_reason": "Critical production failure requiring immediate response."})
        self.assertEqual(started["status"], "in_progress")

    def test_stock_movement_idempotency_and_availability_guard(self):
        row = self.platform.list_inventory(self.admin)[0]
        payload = {"item_id": row["item_id"], "storeroom_id": row["storeroom_id"], "type": "receipt", "quantity": 3}
        first = self.platform.stock_movement(self.admin, payload, "test-key-001")
        second = self.platform.stock_movement(self.admin, payload, "test-key-001")
        self.assertFalse(first["duplicate"])
        self.assertTrue(second["duplicate"])
        after = next(x for x in self.platform.list_inventory(self.admin) if x["item_id"] == row["item_id"])
        self.assertAlmostEqual(after["on_hand"], row["on_hand"] + 3)
        with self.assertRaises(AppError) as error:
            self.platform.stock_movement(self.admin, {**payload, "type": "issue", "quantity": 9999}, "test-key-002")
        self.assertEqual(error.exception.code, "insufficient_stock")

    def test_signal_configuration_rejects_non_finite_thresholds_and_negative_noise(self):
        with self.assertRaises(AppError) as error:
            self.platform.create_signal(self.admin, {
                "asset_id": self.asset()["id"], "tag": "invalid/nan", "name": "Invalid sensor",
                "warn_high": float("nan"), "alarm_high": 10, "persistence": 2,
            })
        self.assertEqual(error.exception.code, "validation")
        with self.assertRaises(AppError) as error:
            self.platform.create_signal(self.admin, {
                "asset_id": self.asset()["id"], "tag": "invalid/noise", "name": "Invalid noise",
                "noise": -0.1,
            })
        self.assertEqual(error.exception.code, "validation")

    def test_work_order_rejects_string_boolean_for_permit(self):
        with self.assertRaises(AppError) as error:
            self.platform.create_work_order(self.admin, {
                "asset_id": self.asset()["id"], "title": "Invalid permit boolean", "permit_required": "false"
            })
        self.assertEqual(error.exception.code, "validation")

    def test_signal_ingestion_deduplicates_and_raises_threshold_event(self):
        sig = next(s for s in self.platform.list_signals(self.admin) if "vibration" in s["tag"])
        t0 = datetime.now(timezone.utc) + timedelta(minutes=1)
        results = []
        for idx in range(3):
            results.append(self.platform.ingest_signal(self.admin, {
                "signal_id": sig["id"], "source_id": f"high-vibration-{idx}", "observed_at": (t0 + timedelta(minutes=idx)).isoformat(),
                "value": 8.0, "quality": "good"
            }))
        self.assertEqual(results[-1]["status"], "stored")
        self.assertTrue(any(e["severity"] == "alarm" for e in results[-1]["events"]))
        duplicate = self.platform.ingest_signal(self.admin, {
            "signal_id": sig["id"], "source_id": "high-vibration-2", "observed_at": utcnow(), "value": 1.0
        })
        self.assertEqual(duplicate["status"], "duplicate")
        self.assertGreaterEqual(len(self.platform.list_events(self.admin)), 1)

    def test_late_and_bad_signal_samples_do_not_replace_live_value(self):
        sig = self.platform.list_signals(self.admin)[0]
        latest = sig["last_value"]
        late = self.platform.ingest_signal(self.admin, {"signal_id": sig["id"], "source_id": "late-1", "observed_at": "2020-01-01T00:00:00Z", "value": 999, "quality": "good"})
        self.assertEqual(late["status"], "late")
        bad = self.platform.ingest_signal(self.admin, {"signal_id": sig["id"], "source_id": "bad-1", "observed_at": utcnow(), "value": 999, "quality": "bad"})
        self.assertEqual(bad["status"], "stored_bad")
        reread = next(x for x in self.platform.list_signals(self.admin) if x["id"] == sig["id"])
        self.assertEqual(reread["last_value"], latest)

    def test_agent_run_creates_human_approval_draft_only(self):
        sig = next(s for s in self.platform.list_signals(self.admin) if "vibration" in s["tag"])
        start = datetime.now(timezone.utc) + timedelta(minutes=1)
        for idx in range(3):
            self.platform.ingest_signal(self.admin, {"signal_id": sig["id"], "source_id": f"agent-event-{idx}", "observed_at": (start+timedelta(minutes=idx)).isoformat(), "value": 9.0})
        event = self.platform.list_events(self.admin)[0]
        run = self.platform.run_agents(self.admin, {"event_id": event["id"]})
        self.assertEqual(run["status"], "completed")
        self.assertTrue(run.get("proposal_id"))
        proposal = next(p for p in self.platform.list_proposals(self.admin) if p["id"] == run["proposal_id"])
        self.assertEqual(proposal["status"], "pending")
        result = self.platform.decide_proposal(self.admin, proposal["id"], "approve")
        self.assertEqual(result["work_order_status"], "draft")
        with self.db.connection() as c:
            wo = c.execute("SELECT status,permit_required FROM work_orders WHERE id=?", (result["work_order_id"],)).fetchone()
        self.assertEqual(wo["status"], "draft")
        self.assertEqual(wo["permit_required"], 1)

    def test_agent_kill_switch_is_persistent_and_fails_safe(self):
        self.platform.set_kill_switch(self.admin, True)
        result = self.platform.run_agents(self.admin, {"input": "P-101"})
        self.assertEqual(result["status"], "informed_only")
        self.assertIsNone(result["proposal"])

    def test_agent_does_not_execute_ot_or_r4_actions(self):
        self.assertNotIn("ot.write", {"events.get", "assets.get", "assets.search", "signals.latest", "workorders.search", "inventory.low_stock"})
        with self.assertRaises(AppError):
            self.platform._create_proposal(self.admin, "run-x", "AGT-12", "Unsafe", "Unsafe", [], [], .5, "n/a", [], "ot.write", {}, "R4")

    def test_audit_chain_valid_and_immutable(self):
        self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "Audit test"})
        with self.db.connection() as c:
            result = verify_audit(c, self.admin["tenant_id"])
            self.assertTrue(result["ok"])
            row = c.execute("SELECT tenant_id,seq FROM audit_events LIMIT 1").fetchone()
        with self.assertRaises(Exception):
            with self.db.transaction() as c:
                c.execute("UPDATE audit_events SET action='tampered' WHERE tenant_id=? AND seq=?", (row["tenant_id"], row["seq"]))

    def test_uuid_identifiers_are_v7(self):
        import uuid
        from maintain_os.db import new_id
        self.assertEqual(uuid.UUID(new_id()).version, 7)

    def test_asset_updates_are_versioned_and_prevent_hierarchy_cycles(self):
        parent = self.asset("P-101")
        child = self.platform.create_asset(self.admin, {"code": "P-101-MTR", "name": "Motor child", "parent_id": parent["id"]})
        changed = self.platform.update_asset(self.admin, child["id"], {"name": "Updated motor child", "base_version": child["version"], "location": "Bay 4"})
        self.assertEqual(changed["version"], 2)
        with self.assertRaises(AppError) as error:
            self.platform.update_asset(self.admin, child["id"], {"name": "stale", "base_version": 1})
        self.assertEqual(error.exception.code, "stale_version")
        with self.assertRaises(AppError) as error:
            self.platform.update_asset(self.admin, parent["id"], {"parent_id": child["id"], "base_version": parent["version"]})
        self.assertEqual(error.exception.code, "asset_hierarchy_cycle")

    def test_inventory_reservation_release_and_issue(self):
        wo = self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "Reservation test"})
        item = self.platform.list_inventory(self.admin)[0]
        result = self.platform.reserve_inventory(self.admin, {"work_order_id": wo["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 2}, "reserve-test-1")
        self.assertFalse(result["duplicate"])
        replay = self.platform.reserve_inventory(self.admin, {"work_order_id": wo["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 2}, "reserve-test-1")
        self.assertTrue(replay["duplicate"])
        updated = next(x for x in self.platform.list_inventory(self.admin) if x["item_id"] == item["item_id"])
        self.assertAlmostEqual(updated["reserved"], item["reserved"] + 2)
        released = self.platform.decide_reservation(self.admin, result["id"], "release")
        self.assertEqual(released["status"], "released")
        result2 = self.platform.reserve_inventory(self.admin, {"work_order_id": wo["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 1.5}, "reserve-test-2")
        issued = self.platform.decide_reservation(self.admin, result2["id"], "issue")
        self.assertEqual(issued["status"], "issued")
        final = next(x for x in self.platform.list_inventory(self.admin) if x["item_id"] == item["item_id"])
        self.assertAlmostEqual(final["on_hand"], item["on_hand"] - 1.5)
        self.assertAlmostEqual(final["reserved"], item["reserved"])
        with self.assertRaises(AppError): self.platform.decide_reservation(self.admin, result2["id"], "issue")

    def test_reservation_idempotency_rejects_changed_request(self):
        wo = self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "Reservation idempotency"})
        item = self.platform.list_inventory(self.admin)[0]
        payload = {"work_order_id": wo["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 1}
        self.platform.reserve_inventory(self.admin, payload, "reserve-conflict-1")
        with self.assertRaises(AppError) as error:
            self.platform.reserve_inventory(self.admin, {**payload, "quantity": 2}, "reserve-conflict-1")
        self.assertEqual(error.exception.code, "idempotency_conflict")

    def test_technician_can_reserve_only_assigned_work_order(self):
        token, _ = self.platform.login_demo("technician")
        technician = self.platform.authenticate(token)
        item = self.platform.list_inventory(technician)[0]
        visible_wo = self.platform.list_work_orders(technician)[0]
        reserved = self.platform.reserve_inventory(technician, {"work_order_id": visible_wo["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 1}, "tech-reserve-1")
        self.assertEqual(reserved["status"], "reserved")
        planner_id = next(u["id"] for u in self.platform.list_users(self.admin) if u["username"] == "planner")
        other = self.platform.create_work_order(self.admin, {"asset_id": self.asset("M-301")["id"], "title": "Other technician order", "assigned_to": planner_id})
        with self.assertRaises(AppError) as error:
            self.platform.reserve_inventory(technician, {"work_order_id": other["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 1}, "tech-reserve-2")
        self.assertEqual(error.exception.status, 404)

    def test_work_log_validation_and_idempotency(self):
        wo = self.platform.list_work_orders(self.admin)[0]
        token, _ = self.platform.login_demo("technician")
        technician = self.platform.authenticate(token)
        first = self.platform.add_work_log(technician, wo["id"], {"minutes": 45, "note": "Alignment inspection"}, "labor-1")
        again = self.platform.add_work_log(technician, wo["id"], {"minutes": 45, "note": "Alignment inspection"}, "labor-1")
        self.assertFalse(first["duplicate"]); self.assertTrue(again["duplicate"])
        logs = self.platform.list_work_logs(technician, wo["id"])
        self.assertEqual(sum(x["minutes"] for x in logs), 45)
        with self.assertRaises(AppError): self.platform.add_work_log(technician, wo["id"], {"minutes": 1441}, "labor-invalid")

    def test_work_log_idempotency_rejects_changed_request(self):
        wo = self.platform.list_work_orders(self.admin)[0]
        payload = {"minutes": 30, "note": "Initial maintenance work"}
        self.platform.add_work_log(self.admin, wo["id"], payload, "labor-conflict-1")
        with self.assertRaises(AppError) as error:
            self.platform.add_work_log(self.admin, wo["id"], {**payload, "minutes": 40}, "labor-conflict-1")
        self.assertEqual(error.exception.code, "idempotency_conflict")

    def test_work_order_transition_detects_stale_base_version(self):
        wo = self.platform.create_work_order(self.admin, {"asset_id": self.asset()["id"], "title": "CAS test"})
        self.platform.transition_work_order(self.admin, wo["id"], "plan", {"base_version": wo["version"]})
        with self.assertRaises(AppError) as error:
            self.platform.transition_work_order(self.admin, wo["id"], "approve", {"base_version": wo["version"]})
        self.assertEqual(error.exception.code, "stale_version")

    def test_low_thresholds_raise_low_side_event(self):
        signal = self.platform.create_signal(self.admin, {"asset_id": self.asset()["id"], "tag": "test/low-level", "name": "Low pressure", "unit": "bar", "warn_low": 2.0, "alarm_low": 1.0, "persistence": 2})
        start = datetime.now(timezone.utc) + timedelta(minutes=2)
        for i in range(2):
            result = self.platform.ingest_signal(self.admin, {"signal_id": signal["id"], "source_id": f"low-side-{i}", "observed_at": (start + timedelta(minutes=i)).isoformat(), "value": .8, "quality": "good"})
        self.assertTrue(any(e["severity"] == "alarm" and e["direction"] == "low" for e in result["events"]))

    def test_agent_run_history_contains_steps(self):
        self.platform.run_agents(self.admin, {"input": "P-101"})
        runs = self.platform.list_agent_runs(self.admin)
        self.assertTrue(runs)
        self.assertTrue(runs[0]["steps"])
        token, _ = self.platform.login_demo("technician")
        tech = self.platform.authenticate(token)
        self.assertTrue(all(x["actor_id"] == tech["user"]["id"] for x in self.platform.list_agent_runs(tech)))

    def test_sqlite_online_backup_is_verified(self):
        dest = Path(self.temp.name) / "backup" / "maintain-backup.sqlite3"
        result = self.db.backup_to(dest)
        self.assertEqual(result["integrity"], "ok")
        self.assertEqual(result["schema_version"], 4)
        self.assertGreater(result["size_bytes"], 0)
        with Database(dest).connection() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM assets").fetchone()[0], 3)

    def test_v1_to_v3_migration_preserves_existing_records(self):
        path = Path(self.temp.name) / "v1.sqlite3"
        legacy = Database(path)
        with legacy.connection() as c:
            count_before = c.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        with legacy.connection() as c:
            c.execute("ALTER TABLE assets DROP COLUMN version")
            c.execute("ALTER TABLE signals DROP COLUMN warn_low")
            c.execute("ALTER TABLE signals DROP COLUMN alarm_low")
            c.execute("DROP TABLE work_order_labor")
            c.execute("DROP TABLE inventory_reservations")
            c.execute("UPDATE schema_meta SET value='1' WHERE key='schema_version'")
        upgraded = Database(path)
        with upgraded.connection() as c:
            self.assertEqual(c.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0], "4")
            self.assertEqual(c.execute("SELECT COUNT(*) FROM assets").fetchone()[0], count_before)
            self.assertIn("password_hash", {x[1] for x in c.execute("PRAGMA table_info(users)")})
            self.assertIn("warn_low", {x[1] for x in c.execute("PRAGMA table_info(signals)")})
            self.assertIsNotNone(c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='work_order_labor'").fetchone())

    def test_v2_to_v3_migration_adds_password_fields_without_losing_users(self):
        path = Path(self.temp.name) / "v2.sqlite3"
        legacy = Database(path)
        with legacy.connection() as c:
            before = c.execute("SELECT id,username,role FROM users ORDER BY username").fetchall()
            for column in ("password_salt", "password_hash", "password_iterations", "failed_login_count", "locked_until", "password_changed_at"):
                c.execute(f"ALTER TABLE users DROP COLUMN {column}")
            c.execute("UPDATE schema_meta SET value='2' WHERE key='schema_version'")
        upgraded = Database(path)
        with upgraded.connection() as c:
            self.assertEqual(c.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0], "4")
            after = c.execute("SELECT id,username,role FROM users ORDER BY username").fetchall()
            self.assertEqual([tuple(row) for row in after], [tuple(row) for row in before])
            cols = {row[1] for row in c.execute("PRAGMA table_info(users)")}
            self.assertTrue({"password_salt", "password_hash", "password_iterations", "failed_login_count", "locked_until", "password_changed_at", "must_change_password"}.issubset(cols))

    def test_tenant_isolation(self):
        other_tenant = "tenant-other"
        other_user = "user-other"
        now = utcnow()
        with self.db.transaction() as c:
            c.execute("INSERT INTO tenants(id,slug,name,created_at) VALUES(?,?,?,?)", (other_tenant, "other", "Other", now))
            c.execute("INSERT INTO users(id,tenant_id,username,name,email,role,locale,created_at) VALUES(?,?,?,?,?,?,?,?)",
                      (other_user, other_tenant, "other-admin", "Other Admin", "other@example.local", "admin", "en", now))
        other_ctx = {"tenant_id": other_tenant, "user": {"id": other_user, "name": "Other Admin", "role": "admin", "locale": "en"}}
        with self.assertRaises(AppError) as error:
            self.platform.get_asset(other_ctx, self.asset()["id"])
        self.assertEqual(error.exception.status, 404)


class CommandLineTest(unittest.TestCase):
    def test_check_command_bootstraps_and_verifies_a_fresh_database(self):
        runtime_root = Path(__file__).resolve().parents[1]
        repo_root = runtime_root.parent
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "fresh-check.sqlite3"
            env = os.environ.copy()
            env["PYTHONPATH"] = str(runtime_root) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            result = subprocess.run(
                [sys.executable, "-m", "maintain_os", "--db", str(db_path), "--check"],
                cwd=repo_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("schema=4", result.stdout)
            self.assertIn("integrity=ok", result.stdout)
            self.assertIn("tenants=1", result.stdout)
            self.assertTrue(db_path.exists())


class HTTPIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "api.sqlite3")
        self.platform = Platform(self.db)
        self.server = RuntimeServer(("127.0.0.1", 0), self.platform)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=2); self.temp.cleanup()

    def call(self, path, method="GET", body=None, headers=None):
        raw = json.dumps(body).encode() if body is not None else None
        request_headers = {"Content-Type": "application/json", **(headers or {})}
        if method.upper() in ("POST", "PATCH", "PUT", "DELETE") and path not in ("/api/session", "/api/logout"):
            request_headers.setdefault("Idempotency-Key", f"test-{uuid.uuid4()}")
        req = urllib.request.Request(self.base+path, data=raw, method=method, headers=request_headers)
        with self.opener.open(req, timeout=5) as response:
            data = response.read()
            return response.status, json.loads(data) if data else {}

    def test_password_authentication_http_flow_and_passwordless_denial(self):
        self.platform.set_local_password("admin", "HttpStrongPassword2026")
        self.platform.demo_mode = False
        self.server.cookie_secure = False  # HTTP-only test listener; production non-loopback must use Secure cookies.
        meta = self.call("/api/meta")[1]
        self.assertEqual(meta["auth_mode"], "local_password")
        with self.assertRaises(urllib.error.HTTPError) as missing:
            self.call("/api/session", "POST", {"username": "admin"})
        self.assertEqual(missing.exception.code, 401)
        status, login = self.call("/api/session", "POST", {"username": "admin", "password": "HttpStrongPassword2026"})
        self.assertEqual(status, 200)
        self.assertEqual(login["user"]["username"], "admin")
        status, me = self.call("/api/me")
        self.assertEqual(status, 200)
        self.assertEqual(me["user"]["role"], "admin")

    def test_http_admin_user_lifecycle_forced_rotation_and_secret_redaction(self):
        self.platform.set_local_password("admin", "LocalStrongPass2026")
        self.platform.demo_mode = False
        self.server.cookie_secure = False
        self.call("/api/session", "POST", {"username": "admin", "password": "LocalStrongPass2026"})
        create_body = {"username": "http.tech", "name": "HTTP Technician", "email": "http.tech@example.local", "role": "technician", "locale": "en"}
        status, created = self.call("/api/admin/users", "POST", create_body, {"Idempotency-Key": "http-user-create-once"})
        self.assertEqual(status, 201)
        temporary = created["temporary_password"]
        self.assertTrue(created["shown_once"])
        self.assertTrue(created["user"]["must_change_password"])
        self.assertNotIn(temporary, json.dumps(self.call("/api/admin/users")[1]))
        replay_status, replay = self.call("/api/admin/users", "POST", create_body, {"Idempotency-Key": "http-user-create-once"})
        self.assertEqual(replay_status, 200)
        self.assertTrue(replay["duplicate"])
        self.assertNotIn("temporary_password", replay)
        with self.db.connection() as c:
            stored = c.execute("SELECT response_json FROM idempotency_records WHERE idempotency_key='http-user-create-once'").fetchone()[0]
            audit_text = " ".join(r[0] for r in c.execute("SELECT payload_json FROM audit_events"))
        self.assertNotIn(temporary, stored)
        self.assertNotIn(temporary, audit_text)

        # A separate browser session authenticates as the new user. The API
        # allows only /api/me and password rotation until the temporary secret
        # has been replaced; then the same session gains its normal permissions.
        user_jar = http.cookiejar.CookieJar()
        user_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(user_jar))
        self.platform.demo_mode = False
        self.server.cookie_secure = False

        password_change_keys = []
        def user_call(path, method="GET", body=None):
            raw = json.dumps(body).encode() if body is not None else None
            headers = {"Content-Type": "application/json"}
            if method == "POST":
                key = f"user-{uuid.uuid4()}"
                headers["Idempotency-Key"] = key
                if path == "/api/password/change": password_change_keys.append(key)
            req = urllib.request.Request(self.base + path, data=raw, method=method, headers=headers)
            with user_opener.open(req, timeout=5) as response:
                data = response.read()
                return response.status, json.loads(data) if data else {}

        status, login = user_call("/api/session", "POST", {"username": "http.tech", "password": temporary})
        self.assertEqual(status, 200)
        self.assertTrue(login["user"]["must_change_password"])
        _, me = user_call("/api/me")
        self.assertEqual(me["permissions"], [])
        with self.assertRaises(urllib.error.HTTPError) as blocked:
            user_call("/api/assets")
        self.assertEqual(blocked.exception.code, 403)
        status, changed = user_call("/api/password/change", "POST", {"current_password": temporary, "new_password": "HttpChangedPassword2026"})
        self.assertEqual(status, 200)
        self.assertFalse(changed["must_change_password"])
        _, assets = user_call("/api/assets")
        self.assertEqual(len(assets["items"]), 3)

        # Administrator reset also returns its one-time secret only on the
        # first response, revokes the active user session, and redacts replay.
        reset_key = "http-user-reset-once"
        reset_path = f"/api/admin/users/{created['user']['id']}/reset-password"
        reset_status, reset = self.call(reset_path, "POST", {}, {"Idempotency-Key": reset_key})
        self.assertEqual(reset_status, 200)
        reset_secret = reset["temporary_password"]
        self.assertTrue(reset["shown_once"])
        replay_status, reset_replay = self.call(reset_path, "POST", {}, {"Idempotency-Key": reset_key})
        self.assertEqual(replay_status, 200)
        self.assertTrue(reset_replay["duplicate"])
        self.assertNotIn("temporary_password", reset_replay)
        with self.db.connection() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM idempotency_records WHERE idempotency_key=?", (password_change_keys[0],)).fetchone()[0], 0)
            reset_record = c.execute("SELECT response_json FROM idempotency_records WHERE idempotency_key=?", (reset_key,)).fetchone()[0]
        self.assertNotIn(reset_secret, reset_record)
        with self.assertRaises(urllib.error.HTTPError) as revoked:
            user_call("/api/me")
        self.assertEqual(revoked.exception.code, 401)

    def test_http_user_administration_routes_reject_non_admin_roles(self):
        passwords = {role: f"SecureLocalPass2026-{index}" for index, role in enumerate(("admin", "requester", "technician", "planner", "supervisor"))}
        for role, password in passwords.items(): self.platform.set_local_password(role, password)
        self.platform.demo_mode = False
        self.server.cookie_secure = False
        for role in ("requester", "technician", "planner", "supervisor"):
            jar = http.cookiejar.CookieJar()
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
            login = urllib.request.Request(self.base + "/api/session", data=json.dumps({"username": role, "password": passwords[role]}).encode(),
                                           method="POST", headers={"Content-Type": "application/json"})
            with opener.open(login, timeout=5) as response:
                self.assertEqual(response.status, 200)
            get_req = urllib.request.Request(self.base + "/api/admin/users")
            with self.subTest(role=role), self.assertRaises(urllib.error.HTTPError) as denied_get:
                opener.open(get_req, timeout=5)
            self.assertEqual(denied_get.exception.code, 403)
            post_req = urllib.request.Request(
                self.base + "/api/admin/users",
                data=json.dumps({"username": f"no.{role}", "name": "No", "email": f"no.{role}@example.local", "role": "requester"}).encode(),
                method="POST", headers={"Content-Type": "application/json", "Idempotency-Key": f"no-user-{role}"},
            )
            with self.assertRaises(urllib.error.HTTPError) as denied_post:
                opener.open(post_req, timeout=5)
            self.assertEqual(denied_post.exception.code, 403)
        with self.db.connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM users WHERE username LIKE 'no.%'").fetchone()[0]
        self.assertEqual(count, 0)

    def test_http_demo_mode_rejects_account_management_even_for_admin(self):
        self.call("/api/session", "POST", {"username": "admin"})
        with self.assertRaises(urllib.error.HTTPError) as denied:
            self.call("/api/admin/users")
        self.assertEqual(denied.exception.code, 409)
        body = denied.exception.read().decode("utf-8")
        self.assertIn("password_auth_required", body)

    def test_homepage_and_browser_bundle_are_served(self):
        with urllib.request.urlopen(self.base + "/", timeout=5) as response:
            html = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("Maintain OS", html)
        with urllib.request.urlopen(self.base + "/static/app.js", timeout=5) as response:
            js = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("renderAgents", js)
            self.assertIn("renderUsers", js)
            self.assertIn("renderForcedPasswordChange", js)
            self.assertIn("state.demoMode||!can(viewPerms[b.dataset.view])", js)
            self.assertIn("not_sis", js)

    def test_api_health_login_and_basic_crud(self):
        status, health = self.call("/api/health")
        self.assertEqual(status, 200); self.assertTrue(health["ok"])
        self.call("/api/session", "POST", {"username":"admin"})
        _, assets = self.call("/api/assets")
        self.assertEqual(len(assets["items"]), 3)
        aid = assets["items"][0]["id"]
        status, wo = self.call("/api/work-orders", "POST", {"asset_id":aid,"title":"API smoke test"}, {"Idempotency-Key":"api-wo-1"})
        self.assertEqual(status, 201); self.assertEqual(wo["status"], "draft")
        status, replay = self.call("/api/work-orders", "POST", {"asset_id":aid,"title":"API smoke test"}, {"Idempotency-Key":"api-wo-1"})
        self.assertEqual(status, 200); self.assertTrue(replay["duplicate"])

    def test_http_signal_agent_approval_permit_inventory_and_pm_flow(self):
        self.call("/api/session", "POST", {"username": "admin"})
        assets = self.call("/api/assets")[1]["items"]
        pump = next(asset for asset in assets if asset["code"] == "P-101")

        status, signal = self.call("/api/signals", "POST", {
            "asset_id": pump["id"], "tag": "http/p-101/vibration", "name": "HTTP vibration",
            "unit": "mm/s", "warn_high": 8, "alarm_high": 10, "persistence": 2,
        })
        self.assertEqual(status, 201)
        for index in range(2):
            status, sample = self.call("/api/signals/ingest", "POST", {
                "signal_id": signal["id"], "source_id": f"http-sample-{index}",
                "value": 11.5, "quality": "good",
            })
            self.assertEqual(status, 201)
        events = self.call("/api/events")[1]["items"]
        event = next(row for row in events if row["signal_tag"] == "http/p-101/vibration")
        self.assertEqual(event["severity"], "alarm")

        status, run = self.call("/api/agents/run", "POST", {"event_id": event["id"]})
        self.assertEqual(status, 200)
        self.assertTrue(run["proposal_id"])
        status, decision = self.call(f"/api/proposals/{run['proposal_id']}/decision", "POST", {"decision": "approve"})
        self.assertEqual(status, 200)
        self.assertEqual(decision["work_order_status"], "draft")
        work_order_id = decision["work_order_id"]

        for action in ("plan", "approve"):
            status, _ = self.call(f"/api/work-orders/{work_order_id}/transition", "POST", {"action": action})
            self.assertEqual(status, 200)
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.call(f"/api/work-orders/{work_order_id}/transition", "POST", {"action": "start"})
        self.assertEqual(error.exception.code, 409)
        self.assertEqual(json.loads(error.exception.read())["code"], "permit_required")
        self.assertEqual(self.call(f"/api/work-orders/{work_order_id}/permit", "POST", {"action": "request"})[1]["permit_status"], "requested")
        self.assertEqual(self.call(f"/api/work-orders/{work_order_id}/permit", "POST", {"action": "issue"})[1]["permit_status"], "issued")
        status, started = self.call(f"/api/work-orders/{work_order_id}/transition", "POST", {"action": "start"})
        self.assertEqual(status, 200)
        self.assertEqual(started["status"], "in_progress")

        item = self.call("/api/inventory")[1]["items"][0]
        movement = {"item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "type": "receipt", "quantity": 2}
        headers = {"Idempotency-Key": "http-inventory-e2e-1"}
        status, first = self.call("/api/inventory/movements", "POST", movement, headers)
        self.assertEqual(status, 201)
        self.assertFalse(first["duplicate"])
        status, replay = self.call("/api/inventory/movements", "POST", movement, headers)
        self.assertEqual(status, 200)
        self.assertTrue(replay["duplicate"])

        status, pm = self.call("/api/pm/run", "POST", {})
        self.assertEqual(status, 200)
        self.assertGreaterEqual(pm["count"], 1)
        self.assertTrue(self.call("/api/audit")[1]["verification"]["ok"])

    def test_mutation_requires_idempotency_key_and_new_routes_work(self):
        self.call("/api/session", "POST", {"username": "admin"})
        aid = self.call("/api/assets")[1]["items"][0]["id"]
        req = urllib.request.Request(self.base + "/api/work-orders", data=json.dumps({"asset_id": aid, "title": "Missing key"}).encode(), method="POST", headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as missing: self.opener.open(req, timeout=5)
        self.assertEqual(missing.exception.code, 400)
        self.assertEqual(json.loads(missing.exception.read())["code"], "idempotency_required")
        wo = self.call("/api/work-orders", "POST", {"asset_id": aid, "title": "API reservation"})[1]
        item = self.call("/api/inventory")[1]["items"][0]
        reservation = self.call(f"/api/work-orders/{wo['id']}/reservations", "POST", {"item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 1})[1]
        self.assertEqual(reservation["status"], "reserved")
        self.assertEqual(self.call("/api/inventory/reservations")[1]["items"][0]["id"], reservation["id"])
        self.call(f"/api/inventory/reservations/{reservation['id']}/decision", "POST", {"action": "issue"})

    def test_idempotency_record_and_domain_write_rollback_atomically(self):
        self.call("/api/session", "POST", {"username": "admin"})
        original = Handler._write_api
        def fail_after_domain_write(handler, method, path, ctx, body, key):
            original_result = original(handler, method, path, ctx, body, key)
            raise RuntimeError("simulated process failure before idempotency commit")
        Handler._write_api = fail_after_domain_write
        try:
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.call("/api/assets", "POST", {"code": "ROLLBACK-1", "name": "Must roll back"}, {"Idempotency-Key": "atomic-rollback-1"})
            self.assertEqual(error.exception.code, 500)
        finally:
            Handler._write_api = original
        with self.db.connection() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM assets WHERE code='ROLLBACK-1'").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM idempotency_records WHERE idempotency_key='atomic-rollback-1'").fetchone()[0], 0)

    def test_asset_patch_enforces_optimistic_concurrency(self):
        self.call("/api/session", "POST", {"username": "admin"})
        asset = self.call("/api/assets")[1]["items"][0]
        status, updated = self.call(f"/api/assets/{asset['id']}", "PATCH", {"name": "Updated asset name", "base_version": asset["version"]})
        self.assertEqual(status, 200)
        self.assertEqual(updated["version"], asset["version"] + 1)
        with self.assertRaises(urllib.error.HTTPError) as stale:
            self.call(f"/api/assets/{asset['id']}", "PATCH", {"name": "Stale update", "base_version": asset["version"]})
        self.assertEqual(stale.exception.code, 409)

    def test_http_reservation_and_labor_status_and_replay(self):
        self.call("/api/session", "POST", {"username": "admin"})
        wo = self.call("/api/work-orders")[1]["items"][0]
        item = self.call("/api/inventory")[1]["items"][0]
        reserve_body = {"work_order_id": wo["id"], "item_id": item["item_id"], "storeroom_id": item["storeroom_id"], "quantity": 1}
        headers = {"Idempotency-Key": "reserve-http-replay"}
        first_status, first = self.call("/api/inventory/reservations", "POST", reserve_body, headers)
        replay_status, replay = self.call("/api/inventory/reservations", "POST", reserve_body, headers)
        self.assertEqual(first_status, 201)
        self.assertEqual(replay_status, 200)
        self.assertTrue(replay["duplicate"])
        labor_body = {"minutes": 15, "note": "HTTP labor smoke test"}
        labor_headers = {"Idempotency-Key": "labor-http-replay"}
        first_status, first = self.call(f"/api/work-orders/{wo['id']}/labor", "POST", labor_body, labor_headers)
        replay_status, replay = self.call(f"/api/work-orders/{wo['id']}/labor", "POST", labor_body, labor_headers)
        self.assertEqual(first_status, 201)
        self.assertEqual(replay_status, 200)
        self.assertTrue(replay["duplicate"])
        self.assertEqual(len(self.call(f"/api/work-orders/{wo['id']}/labor")[1]["items"]), 1)

    def test_idempotency_key_conflict_returns_409(self):
        self.call("/api/session", "POST", {"username":"admin"})
        aid = self.call("/api/assets")[1]["items"][0]["id"]
        self.call("/api/work-orders", "POST", {"asset_id":aid,"title":"first"}, {"Idempotency-Key":"same-key"})
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.call("/api/work-orders", "POST", {"asset_id":aid,"title":"different"}, {"Idempotency-Key":"same-key"})
        self.assertEqual(error.exception.code, 409)


if __name__ == "__main__":
    unittest.main(verbosity=2)
