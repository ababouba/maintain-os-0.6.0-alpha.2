"""Application services for the single-node Maintain OS runtime."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from .db import Database, append_audit, canonical, new_id, utcnow, verify_audit


class AppError(Exception):
    def __init__(self, status: int, code: str, detail: str):
        super().__init__(detail)
        self.status, self.code, self.detail = status, code, detail


ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {"*"},
    "planner": {"assets.read", "assets.write", "requests.read", "requests.write", "workorders.read", "workorders.write", "workorders.execute", "pm.read", "pm.write", "inventory.read", "inventory.write", "signals.read", "signals.write", "events.read", "events.assess", "agents.run", "agents.read", "agents.decide", "audit.read", "settings.read"},
    "supervisor": {"assets.read", "assets.write", "requests.read", "requests.write", "workorders.read", "workorders.write", "workorders.execute", "pm.read", "pm.write", "inventory.read", "inventory.write", "signals.read", "signals.write", "events.read", "events.assess", "agents.run", "agents.read", "agents.decide", "audit.read", "settings.read"},
    "technician": {"assets.read", "requests.read", "requests.write", "workorders.read", "workorders.execute", "signals.read", "events.read", "inventory.read", "inventory.reserve", "agents.run", "agents.read"},
    "requester": {"assets.read", "requests.read", "requests.write"},
}

WO_TRANSITIONS: dict[str, tuple[set[str], str, str]] = {
    "plan": ({"draft"}, "planned", "workorders.write"),
    "approve": ({"planned"}, "approved", "workorders.write"),
    "schedule": ({"approved"}, "scheduled", "workorders.write"),
    "start": ({"approved", "scheduled"}, "in_progress", "workorders.execute"),
    "emergency_start": ({"draft", "planned"}, "in_progress", "workorders.execute"),
    "hold": ({"in_progress"}, "on_hold", "workorders.execute"),
    "resume": ({"on_hold"}, "in_progress", "workorders.execute"),
    "complete": ({"in_progress"}, "completed", "workorders.execute"),
    "close": ({"completed"}, "closed", "workorders.write"),
    "cancel": ({"draft", "planned", "approved", "scheduled", "on_hold"}, "cancelled", "workorders.write"),
}

AGENT_REGISTRY = [
    {"id": "AGT-01", "name": "Triage", "purpose": "Classify new maintenance demand and condition events", "ceiling": "L3"},
    {"id": "AGT-02", "name": "Diagnosis", "purpose": "Summarize signal evidence and recent maintenance history", "ceiling": "L2"},
    {"id": "AGT-03", "name": "Work Planner", "purpose": "Prepare a draft work-order recommendation", "ceiling": "L2"},
    {"id": "AGT-05", "name": "Parts and Procurement", "purpose": "Check availability and identify low-stock items", "ceiling": "L2"},
    {"id": "AGT-12", "name": "Safety Checker", "purpose": "Flag permit and isolation preconditions; never approves them", "ceiling": "L1"},
    {"id": "AGT-13", "name": "Concierge", "purpose": "Coordinate a bounded, transparent multi-agent run", "ceiling": "L2"},
]


def parse_time(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise AppError(422, "invalid_timestamp", "Timestamp must be an ISO-8601 date-time.")


def dtstr(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Platform:
    PASSWORD_ITERATIONS = 310_000
    PASSWORD_MIN_LENGTH = 12
    LOCKOUT_THRESHOLD = 5
    LOCKOUT_MINUTES = 15
    _DUMMY_SALT = b"MaintainOS-dummy-salt-v1"

    def __init__(self, db: Database, demo_mode: bool = True):
        self.db = db
        self.demo_mode = demo_mode

    @classmethod
    def _derive_password(cls, password: str, salt: bytes, iterations: int | None = None) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations or cls.PASSWORD_ITERATIONS)

    @classmethod
    def validate_local_password(cls, password: str, username: str = "") -> None:
        if not isinstance(password, str) or len(password) < cls.PASSWORD_MIN_LENGTH:
            raise AppError(422, "weak_password", f"Password must contain at least {cls.PASSWORD_MIN_LENGTH} characters.")
        if len(password) > 128:
            raise AppError(422, "weak_password", "Password must not exceed 128 characters.")
        if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
            raise AppError(422, "weak_password", "Password must contain at least one letter and one number.")
        if username and username.casefold() in password.casefold():
            raise AppError(422, "weak_password", "Password must not contain the username.")

    def set_local_password(self, username: str, password: str) -> dict[str, Any]:
        """Set or reset a local account password from the trusted server console."""
        username = (username or "").strip()
        self.validate_local_password(password, username)
        salt = secrets.token_bytes(16)
        digest = self._derive_password(password, salt)
        now = utcnow()
        with self.db.transaction() as conn:
            user = conn.execute("SELECT id,tenant_id,username,role FROM users WHERE username=? AND active=1", (username,)).fetchone()
            if not user:
                raise AppError(404, "user_not_found", "Active local user was not found.")
            conn.execute(
                "UPDATE users SET password_salt=?,password_hash=?,password_iterations=?,failed_login_count=0,locked_until=NULL,password_changed_at=? WHERE id=? AND tenant_id=?",
                (salt.hex(), digest.hex(), self.PASSWORD_ITERATIONS, now, user["id"], user["tenant_id"]),
            )
            # A password reset revokes every existing session for this account.
            conn.execute("DELETE FROM sessions WHERE user_id=? AND tenant_id=?", (user["id"], user["tenant_id"]))
            append_audit(conn, user["tenant_id"], user["id"], "user", "auth.local_password_set", "user", user["id"], {"iterations": self.PASSWORD_ITERATIONS})
        return {"username": username, "password_changed_at": now, "sessions_revoked": True}

    @classmethod
    def _new_temporary_password(cls, username: str) -> str:
        # Generate a one-time secret on the server. It is returned once to the
        # administrator and is never written to audit or idempotency storage.
        while True:
            password = secrets.token_urlsafe(24)
            try:
                cls.validate_local_password(password, username)
                return password
            except AppError:
                continue

    @classmethod
    def _password_record(cls, password: str, username: str) -> tuple[str, str, int]:
        cls.validate_local_password(password, username)
        salt = secrets.token_bytes(16)
        digest = cls._derive_password(password, salt)
        return salt.hex(), digest.hex(), cls.PASSWORD_ITERATIONS

    def change_own_password(self, ctx: dict[str, Any], current_password: str, new_password: str, session_token: str) -> dict[str, Any]:
        """Change the signed-in user's password and complete first-login rotation."""
        user_id, tenant_id = ctx["user"]["id"], ctx["tenant_id"]
        username = ctx["user"]["username"]
        self.validate_local_password(new_password, username)
        token_hash = hashlib.sha256(session_token.encode()).hexdigest()
        with self.db.transaction() as conn:
            user = conn.execute("SELECT * FROM users WHERE id=? AND tenant_id=? AND active=1", (user_id, tenant_id)).fetchone()
            if not user or not user["password_salt"] or not user["password_hash"]:
                raise AppError(409, "password_not_configured", "A local password is not configured for this account.")
            try:
                salt = bytes.fromhex(user["password_salt"])
                expected = bytes.fromhex(user["password_hash"])
                iterations = int(user["password_iterations"])
                calculated = self._derive_password(current_password, salt, iterations)
            except (ValueError, TypeError):
                raise AppError(401, "invalid_credentials", "Current password is incorrect.")
            if not hmac.compare_digest(calculated, expected):
                raise AppError(401, "invalid_credentials", "Current password is incorrect.")
            new_salt, new_hash, iterations = self._password_record(new_password, username)
            now = utcnow()
            conn.execute("UPDATE users SET password_salt=?,password_hash=?,password_iterations=?,password_changed_at=?,must_change_password=0,failed_login_count=0,locked_until=NULL WHERE id=? AND tenant_id=?",
                         (new_salt, new_hash, iterations, now, user_id, tenant_id))
            # Preserve the current browser session; invalidate all other sessions.
            conn.execute("DELETE FROM sessions WHERE user_id=? AND tenant_id=? AND token_hash<>?", (user_id, tenant_id, token_hash))
            append_audit(conn, tenant_id, user_id, "user", "auth.password_changed", "user", user_id, {"forced_rotation_completed": bool(user["must_change_password"])})
        return {"password_changed_at": now, "other_sessions_revoked": True, "must_change_password": False}

    def _require_local_password_mode(self) -> None:
        if self.demo_mode:
            raise AppError(409, "password_auth_required", "Disable passwordless demo mode and enable local-password authentication before managing user accounts.")

    def list_managed_users(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self._require_local_password_mode()
        self.require(ctx, "users.manage")
        with self.db.connection() as conn:
            rows = conn.execute("SELECT id,username,name,email,role,locale,active,must_change_password,created_at FROM users WHERE tenant_id=? ORDER BY active DESC,name COLLATE NOCASE",
                                (ctx["tenant_id"],)).fetchall()
            return [dict(row) for row in rows]

    def create_managed_user(self, ctx: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        self._require_local_password_mode()
        self.require(ctx, "users.manage")
        username = self.clean_text(payload, "username", 64)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,63}", username):
            raise AppError(422, "invalid_username", "Username must be 3–64 characters and use letters, numbers, dot, underscore or hyphen.")
        username = username.lower()
        name = self.clean_text(payload, "name", 160)
        email = self.clean_text(payload, "email", 254).lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise AppError(422, "invalid_email", "A valid email address is required.")
        role = payload.get("role", "requester")
        locale = payload.get("locale", "en")
        if role not in ROLE_PERMISSIONS or role == "admin" and ctx["user"]["role"] != "admin":
            raise AppError(422, "invalid_role", "A valid role is required.")
        if locale not in ("en", "ar", "zh"):
            raise AppError(422, "invalid_locale", "Locale must be en, ar or zh.")
        temporary_password = self._new_temporary_password(username)
        salt, digest, iterations = self._password_record(temporary_password, username)
        user_id, now = new_id(), utcnow()
        with self.db.transaction() as conn:
            duplicate = conn.execute("SELECT 1 FROM users WHERE tenant_id=? AND (lower(username)=? OR lower(email)=?)",
                                     (ctx["tenant_id"], username, email)).fetchone()
            if duplicate:
                raise AppError(409, "user_conflict", "Username or email is already in use in this tenant.")
            conn.execute("INSERT INTO users(id,tenant_id,username,name,email,role,locale,active,password_salt,password_hash,password_iterations,password_changed_at,must_change_password,created_at) VALUES(?,?,?,?,?,?,?,1,?,?,?,?,1,?)",
                         (user_id, ctx["tenant_id"], username, name, email, role, locale, salt, digest, iterations, now, now))
            append_audit(conn, ctx["tenant_id"], ctx["user"]["id"], "user", "user.created", "user", user_id, {"username": username, "role": role, "must_change_password": True})
        return {"user": {"id": user_id, "username": username, "name": name, "email": email, "role": role, "locale": locale, "active": True, "must_change_password": True},
                "temporary_password": temporary_password, "shown_once": True}

    def update_managed_user(self, ctx: dict[str, Any], user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_local_password_mode()
        self.require(ctx, "users.manage")
        allowed = {"name", "email", "role", "locale", "active"}
        if not payload or set(payload) - allowed:
            raise AppError(422, "invalid_user_patch", "Only name, email, role, locale and active can be changed.")
        with self.db.transaction() as conn:
            target = conn.execute("SELECT * FROM users WHERE tenant_id=? AND id=?", (ctx["tenant_id"], user_id)).fetchone()
            if not target:
                raise AppError(404, "user_not_found", "User was not found in this tenant.")
            updates: dict[str, Any] = {}
            if "name" in payload: updates["name"] = self.clean_text(payload, "name", 160)
            if "email" in payload:
                email = self.clean_text(payload, "email", 254).lower()
                if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                    raise AppError(422, "invalid_email", "A valid email address is required.")
                if conn.execute("SELECT 1 FROM users WHERE tenant_id=? AND lower(email)=? AND id<>?", (ctx["tenant_id"], email, user_id)).fetchone():
                    raise AppError(409, "user_conflict", "Email is already in use in this tenant.")
                updates["email"] = email
            if "role" in payload:
                if payload["role"] not in ROLE_PERMISSIONS:
                    raise AppError(422, "invalid_role", "A valid role is required.")
                updates["role"] = payload["role"]
            if "locale" in payload:
                if payload["locale"] not in ("en", "ar", "zh"):
                    raise AppError(422, "invalid_locale", "Locale must be en, ar or zh.")
                updates["locale"] = payload["locale"]
            if "active" in payload:
                if not isinstance(payload["active"], bool):
                    raise AppError(422, "invalid_active", "active must be a boolean.")
                if not payload["active"] and user_id == ctx["user"]["id"]:
                    raise AppError(409, "cannot_disable_self", "Use another administrator account to disable this account.")
                updates["active"] = int(payload["active"])
            resulting_role = updates.get("role", target["role"])
            resulting_active = updates.get("active", target["active"])
            if target["role"] == "admin" and target["active"] and (resulting_role != "admin" or not resulting_active):
                active_admins = conn.execute("SELECT COUNT(*) FROM users WHERE tenant_id=? AND role='admin' AND active=1", (ctx["tenant_id"],)).fetchone()[0]
                if active_admins <= 1:
                    raise AppError(409, "last_admin_required", "The tenant must retain at least one active administrator.")
            if user_id == ctx["user"]["id"] and "role" in updates and updates["role"] != target["role"]:
                raise AppError(409, "cannot_change_own_role", "Use another administrator account to change this account's role.")
            if updates:
                assignments = ",".join(f"{key}=?" for key in updates)
                conn.execute(f"UPDATE users SET {assignments} WHERE id=? AND tenant_id=?", (*updates.values(), user_id, ctx["tenant_id"]))
            security_change = ("role" in updates and updates["role"] != target["role"]) or ("active" in updates and updates["active"] != target["active"])
            if security_change:
                conn.execute("DELETE FROM sessions WHERE user_id=? AND tenant_id=?", (user_id, ctx["tenant_id"]))
            append_audit(conn, ctx["tenant_id"], ctx["user"]["id"], "user", "user.updated", "user", user_id,
                         {"changed_fields": sorted(updates), "sessions_revoked": bool(security_change)})
            row = conn.execute("SELECT id,username,name,email,role,locale,active,must_change_password,created_at FROM users WHERE id=? AND tenant_id=?", (user_id, ctx["tenant_id"])).fetchone()
        return dict(row)

    def reset_managed_user_password(self, ctx: dict[str, Any], user_id: str) -> dict[str, Any]:
        self._require_local_password_mode()
        self.require(ctx, "users.manage")
        if user_id == ctx["user"]["id"]:
            raise AppError(409, "use_self_password_change", "Use the signed-in password change flow for your own account.")
        with self.db.transaction() as conn:
            user = conn.execute("SELECT id,username,active FROM users WHERE tenant_id=? AND id=?", (ctx["tenant_id"], user_id)).fetchone()
            if not user or not user["active"]:
                raise AppError(404, "user_not_found", "Active user was not found in this tenant.")
            temporary_password = self._new_temporary_password(user["username"])
            salt, digest, iterations = self._password_record(temporary_password, user["username"])
            now = utcnow()
            conn.execute("UPDATE users SET password_salt=?,password_hash=?,password_iterations=?,password_changed_at=?,must_change_password=1,failed_login_count=0,locked_until=NULL WHERE id=? AND tenant_id=?",
                         (salt, digest, iterations, now, user_id, ctx["tenant_id"]))
            conn.execute("DELETE FROM sessions WHERE user_id=? AND tenant_id=?", (user_id, ctx["tenant_id"]))
            append_audit(conn, ctx["tenant_id"], ctx["user"]["id"], "user", "user.password_reset", "user", user_id, {"must_change_password": True, "sessions_revoked": True})
        return {"user_id": user_id, "temporary_password": temporary_password, "shown_once": True, "sessions_revoked": True}

    # ---------- authorization / sessions ----------
    @staticmethod
    def require(ctx: dict[str, Any], permission: str) -> None:
        if ctx["user"].get("must_change_password"):
            raise AppError(403, "password_change_required", "Change the temporary password before using the application.")
        role = ctx["user"]["role"]
        grants = ROLE_PERMISSIONS.get(role, set())
        if "*" not in grants and permission not in grants:
            raise AppError(403, "forbidden", f"Role '{role}' is not allowed to perform '{permission}'.")

    @staticmethod
    def _issue_session(conn: sqlite3.Connection, user: sqlite3.Row, action: str, details: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
        raw_token = secrets.token_urlsafe(36)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires = dtstr(datetime.now(timezone.utc) + timedelta(hours=8))
        conn.execute("INSERT INTO sessions(token_hash,tenant_id,user_id,expires_at,created_at) VALUES(?,?,?,?,?)",
                     (token_hash, user["tenant_id"], user["id"], expires, utcnow()))
        append_audit(conn, user["tenant_id"], user["id"], "user", action, "user", user["id"], details or {})
        return raw_token, Platform.public_user(dict(user))

    def login_demo(self, username: str) -> tuple[str, dict[str, Any]]:
        if not self.demo_mode:
            raise AppError(404, "not_found", "Demo login is disabled.")
        with self.db.transaction() as conn:
            user = conn.execute("SELECT * FROM users WHERE username=? AND active=1", (username,)).fetchone()
            if not user:
                raise AppError(401, "invalid_credentials", "Demo identity is not available.")
            return self._issue_session(conn, user, "auth.demo_login", {"role": user["role"]})

    def login_password(self, username: str, password: str) -> tuple[str, dict[str, Any]]:
        """Authenticate a local account with salted PBKDF2 and temporary lockout."""
        if self.demo_mode:
            raise AppError(404, "not_found", "Password login is disabled in demo mode.")
        username = (username or "").strip()[:128]
        if not isinstance(password, str) or len(password) > 128:
            # Still run the dummy derivation to reduce username/password timing leaks.
            self._derive_password("invalid-password-input", self._DUMMY_SALT)
            raise AppError(401, "invalid_credentials", "Username or password is incorrect.")
        now = utcnow()
        failure = False
        issued: tuple[str, dict[str, Any]] | None = None
        with self.db.transaction() as conn:
            user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            locked = bool(user and user["locked_until"] and user["locked_until"] > now)
            usable = bool(user and user["active"] and user["password_salt"] and user["password_hash"] and user["password_iterations"])
            if locked:
                # Keep the response and approximate work factor indistinguishable
                # from a regular bad credential attempt; do not reveal lock state.
                self._derive_password(password or "invalid", self._DUMMY_SALT)
                valid = False
            elif usable:
                try:
                    salt = bytes.fromhex(user["password_salt"])
                    expected = bytes.fromhex(user["password_hash"])
                    iterations = int(user["password_iterations"])
                    calculated = self._derive_password(password, salt, iterations)
                    valid = hmac.compare_digest(calculated, expected)
                except (ValueError, TypeError):
                    valid = False
            else:
                # Perform a derivation for unknown, inactive and unprovisioned accounts too.
                self._derive_password(password or "invalid", self._DUMMY_SALT)
                valid = False

            if not valid:
                failure = True
                if user and user["active"] and not locked:
                    prior_failures = int(user["failed_login_count"] or 0) if not (user["locked_until"] and user["locked_until"] <= now) else 0
                    failures = prior_failures + 1
                    locked_until = dtstr(datetime.now(timezone.utc) + timedelta(minutes=self.LOCKOUT_MINUTES)) if failures >= self.LOCKOUT_THRESHOLD else None
                    conn.execute("UPDATE users SET failed_login_count=?,locked_until=? WHERE id=?", (failures, locked_until, user["id"]))
                    append_audit(conn, user["tenant_id"], user["id"], "user", "auth.password_login_failed", "user", user["id"], {"failed_attempts": failures, "locked": bool(locked_until)})
            else:
                conn.execute("UPDATE users SET failed_login_count=0,locked_until=NULL WHERE id=?", (user["id"],))
                issued = self._issue_session(conn, user, "auth.password_login", {"role": user["role"], "iterations": int(user["password_iterations"])})

        # Raise only after the transaction commits, otherwise failed-attempt
        # counters and the corresponding audit event would be rolled back.
        if failure or issued is None:
            raise AppError(401, "invalid_credentials", "Username or password is incorrect.")
        return issued

    def logout(self, token: str) -> None:
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with self.db.transaction() as conn:
            row = conn.execute("SELECT tenant_id,user_id FROM sessions WHERE token_hash=?", (token_hash,)).fetchone()
            if row:
                conn.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))
                append_audit(conn, row["tenant_id"], row["user_id"], "user", "auth.logout", "user", row["user_id"], {})

    def authenticate(self, token: str | None) -> dict[str, Any]:
        if not token:
            raise AppError(401, "unauthenticated", "Sign in to continue.")
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with self.db.connection() as conn:
            row = conn.execute("SELECT u.*,s.expires_at FROM sessions s JOIN users u ON u.id=s.user_id AND u.tenant_id=s.tenant_id WHERE s.token_hash=?", (token_hash,)).fetchone()
            if not row or row["expires_at"] <= utcnow() or not row["active"]:
                raise AppError(401, "session_expired", "Session is invalid or expired.")
            return {"tenant_id": row["tenant_id"], "user": self.public_user(dict(row))}

    @staticmethod
    def public_user(user: dict[str, Any]) -> dict[str, Any]:
        return {"id": user["id"], "username": user["username"], "name": user["name"], "email": user["email"], "role": user["role"], "locale": user["locale"], "must_change_password": bool(user.get("must_change_password", 0))}

    # ---------- dashboard / master data ----------
    def me(self, ctx: dict[str, Any]) -> dict[str, Any]:
        permissions = [] if ctx["user"].get("must_change_password") else sorted(ROLE_PERMISSIONS[ctx["user"]["role"]])
        return {"user": ctx["user"], "tenant_id": ctx["tenant_id"], "permissions": permissions}

    def dashboard(self, ctx: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "assets.read")
        t = ctx["tenant_id"]
        with self.db.connection() as c:
            count = lambda q, p=(t,): c.execute(q, p).fetchone()[0]
            status_rows = c.execute("SELECT status,COUNT(*) n FROM work_orders WHERE tenant_id=? GROUP BY status", (t,)).fetchall()
            low = c.execute("SELECT COUNT(*) FROM stock s JOIN inventory_items i ON i.id=s.item_id WHERE s.tenant_id=? AND s.on_hand-s.reserved<=i.min_qty", (t,)).fetchone()[0]
            role = ctx["user"]["role"]
            request_count = count("SELECT COUNT(*) FROM work_requests WHERE tenant_id=? AND status IN ('new','screened') AND requester_id=?", (t, ctx["user"]["id"])) if role == "requester" else count("SELECT COUNT(*) FROM work_requests WHERE tenant_id=? AND status IN ('new','screened')")
            return {
                "assets": count("SELECT COUNT(*) FROM assets WHERE tenant_id=?"),
                "open_work_orders": count("SELECT COUNT(*) FROM work_orders WHERE tenant_id=? AND status NOT IN ('completed','closed','cancelled')") if "workorders.read" in ROLE_PERMISSIONS[role] or role == "admin" else None,
                "requests": request_count,
                "active_events": count("SELECT COUNT(*) FROM condition_events WHERE tenant_id=? AND status IN ('new','acknowledged','assessed')") if "events.read" in ROLE_PERMISSIONS[role] or role == "admin" else None,
                "low_stock_items": low if "inventory.read" in ROLE_PERMISSIONS[role] or role == "admin" else None,
                "work_orders_by_status": {r["status"]: r["n"] for r in status_rows} if "workorders.read" in ROLE_PERMISSIONS[role] or role == "admin" else {},
            }

    def list_users(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        if ctx["user"].get("must_change_password"):
            raise AppError(403, "password_change_required", "Change the temporary password before using the application.")
        if ctx["user"]["role"] not in ("admin", "planner", "supervisor"):
            raise AppError(403, "forbidden", "User directory is restricted to maintenance leads.")
        with self.db.connection() as c:
            return [dict(r) for r in c.execute("SELECT id,username,name,role,active FROM users WHERE tenant_id=? AND active=1 ORDER BY name", (ctx["tenant_id"],))]

    def list_assets(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "assets.read")
        with self.db.connection() as c:
            return [dict(r) for r in c.execute("SELECT a.*,s.name site_name FROM assets a LEFT JOIN sites s ON s.id=a.site_id WHERE a.tenant_id=? ORDER BY a.code", (ctx["tenant_id"],))]

    def create_asset(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "assets.write")
        code, name = self.clean_text(p, "code", 40), self.clean_text(p, "name", 160)
        crit = p.get("criticality", "C")
        if crit not in ("A", "B", "C"):
            raise AppError(422, "validation", "criticality must be A, B, or C.")
        now, aid = utcnow(), new_id()
        with self.db.transaction() as c:
            site = c.execute("SELECT id FROM sites WHERE tenant_id=? ORDER BY code LIMIT 1", (ctx["tenant_id"],)).fetchone()
            site_id = p.get("site_id") or (site["id"] if site else None)
            if site_id and not c.execute("SELECT 1 FROM sites WHERE id=? AND tenant_id=?", (site_id, ctx["tenant_id"])).fetchone():
                raise AppError(404, "site_not_found", "Site was not found in this tenant.")
            parent_id = p.get("parent_id")
            if parent_id and not c.execute("SELECT 1 FROM assets WHERE id=? AND tenant_id=?", (parent_id, ctx["tenant_id"])).fetchone():
                raise AppError(404, "parent_asset_not_found", "Parent asset was not found in this tenant.")
            try:
                c.execute("INSERT INTO assets(id,tenant_id,site_id,parent_id,code,name,class_code,criticality,status,location,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                          (aid, ctx["tenant_id"], site_id, parent_id, code, name, p.get("class_code", "GENERIC"), crit, p.get("status", "operating"), p.get("location"), now, now))
            except sqlite3.IntegrityError as exc:
                raise AppError(409, "asset_conflict", "Asset code already exists or the parent/site is invalid.") from exc
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "asset.created", "asset", aid, {"code": code, "criticality": crit})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.asset.created", canonical({"asset_id": aid}), now))
        return self.get_asset(ctx, aid)

    def get_asset(self, ctx: dict[str, Any], asset_id: str) -> dict[str, Any]:
        self.require(ctx, "assets.read")
        with self.db.connection() as c:
            row = c.execute("SELECT * FROM assets WHERE tenant_id=? AND id=?", (ctx["tenant_id"], asset_id)).fetchone()
            if not row:
                raise AppError(404, "not_found", "Asset not found.")
            return dict(row)

    def update_asset(self, ctx: dict[str, Any], asset_id: str, p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "assets.write")
        allowed = {"code", "name", "class_code", "criticality", "status", "location", "parent_id", "site_id"}
        updates = {key: p[key] for key in allowed if key in p}
        if not updates: raise AppError(422, "empty_update", "Provide at least one asset field to update.")
        if "code" in updates: updates["code"] = self.clean_text({"code": updates["code"]}, "code", 40)
        if "name" in updates: updates["name"] = self.clean_text({"name": updates["name"]}, "name", 160)
        if "criticality" in updates and updates["criticality"] not in ("A", "B", "C"):
            raise AppError(422, "validation", "criticality must be A, B, or C.")
        if "status" in updates and updates["status"] not in ("operating", "down", "standby", "maintenance"):
            raise AppError(422, "validation", "Unsupported asset status.")
        try: base_version = int(p.get("base_version"))
        except (ValueError, TypeError): raise AppError(428, "version_required", "base_version is required for asset updates.")
        with self.db.transaction() as c:
            row = c.execute("SELECT * FROM assets WHERE id=? AND tenant_id=?", (asset_id, ctx["tenant_id"])).fetchone()
            if not row: raise AppError(404, "not_found", "Asset not found.")
            if row["version"] != base_version:
                raise AppError(409, "stale_version", f"Asset has version {row['version']}; reload before editing.")
            parent_id = updates.get("parent_id", row["parent_id"])
            if parent_id:
                if not c.execute("SELECT 1 FROM assets WHERE id=? AND tenant_id=?", (parent_id, ctx["tenant_id"])).fetchone():
                    raise AppError(404, "parent_asset_not_found", "Parent asset was not found in this tenant.")
                cursor, visited = parent_id, set()
                while cursor:
                    if cursor == asset_id or cursor in visited:
                        raise AppError(409, "asset_hierarchy_cycle", "Asset hierarchy update would create a cycle.")
                    visited.add(cursor)
                    ancestor = c.execute("SELECT parent_id FROM assets WHERE id=? AND tenant_id=?", (cursor, ctx["tenant_id"])).fetchone()
                    cursor = ancestor["parent_id"] if ancestor else None
            if updates.get("site_id") and not c.execute("SELECT 1 FROM sites WHERE id=? AND tenant_id=?", (updates["site_id"], ctx["tenant_id"])).fetchone():
                raise AppError(404, "site_not_found", "Site was not found in this tenant.")
            updates["version"], updates["updated_at"] = base_version + 1, utcnow()
            columns = ",".join(f"{key}=?" for key in updates)
            try: changed = c.execute(f"UPDATE assets SET {columns} WHERE id=? AND tenant_id=? AND version=?", (*updates.values(), asset_id, ctx["tenant_id"], base_version)).rowcount
            except sqlite3.IntegrityError as exc: raise AppError(409, "asset_conflict", "Asset code or hierarchy conflicts with another record.") from exc
            if changed != 1: raise AppError(409, "stale_version", "Asset changed concurrently; reload before editing.")
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "asset.updated", "asset", asset_id, {"fields": sorted(updates), "version": base_version + 1})
        return self.get_asset(ctx, asset_id)

    # ---------- work requests ----------
    def list_requests(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "requests.read")
        with self.db.connection() as c:
            sql = "SELECT r.*,a.code asset_code FROM work_requests r LEFT JOIN assets a ON a.id=r.asset_id WHERE r.tenant_id=?"
            params: list[Any] = [ctx["tenant_id"]]
            if ctx["user"]["role"] == "requester":
                sql += " AND r.requester_id=?"; params.append(ctx["user"]["id"])
            sql += " ORDER BY r.created_at DESC"
            return [dict(r) for r in c.execute(sql, params)]

    def create_request(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "requests.write")
        title = self.clean_text(p, "title", 180)
        priority = self.priority(p.get("priority", 3))
        rid, now = new_id(), utcnow()
        with self.db.transaction() as c:
            asset_id = p.get("asset_id")
            if asset_id and not c.execute("SELECT 1 FROM assets WHERE id=? AND tenant_id=?", (asset_id, ctx["tenant_id"])).fetchone():
                raise AppError(404, "asset_not_found", "Asset was not found in this tenant.")
            number = self.next_number(c, ctx["tenant_id"], "RQ")
            c.execute("INSERT INTO work_requests(id,tenant_id,number,asset_id,title,description,priority,source,requester_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (rid, ctx["tenant_id"], number, asset_id, title, p.get("description", ""), priority, p.get("source", "portal"), ctx["user"]["id"], now))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "request.created", "work_request", rid, {"number": number, "priority": priority})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.request.created", canonical({"request_id": rid}), now))
        with self.db.connection() as c:
            return dict(c.execute("SELECT * FROM work_requests WHERE id=? AND tenant_id=?", (rid, ctx["tenant_id"])).fetchone())

    def screen_request(self, ctx: dict[str, Any], request_id: str, action: str) -> dict[str, Any]:
        self.require(ctx, "requests.write")
        if ctx["user"]["role"] not in ("admin", "planner", "supervisor"):
            raise AppError(403, "forbidden", "Only planners or supervisors can screen requests.")
        status = {"accept": "screened", "reject": "rejected"}.get(action)
        if not status:
            raise AppError(422, "invalid_action", "Action must be accept or reject.")
        with self.db.transaction() as c:
            row = c.execute("SELECT * FROM work_requests WHERE id=? AND tenant_id=?", (request_id, ctx["tenant_id"])).fetchone()
            if not row:
                raise AppError(404, "not_found", "Request not found.")
            if row["status"] not in ("new", "screened"):
                raise AppError(409, "invalid_state", "Request can no longer be screened.")
            c.execute("UPDATE work_requests SET status=? WHERE id=?", (status, request_id))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", f"request.{status}", "work_request", request_id, {})
        return {"id": request_id, "status": status}

    def convert_request(self, ctx: dict[str, Any], request_id: str) -> dict[str, Any]:
        self.require(ctx, "requests.write")
        if ctx["user"]["role"] not in ("admin", "planner", "supervisor"):
            raise AppError(403, "forbidden", "Only a planner or supervisor can convert a request.")
        with self.db.transaction() as c:
            req = c.execute("SELECT * FROM work_requests WHERE id=? AND tenant_id=?", (request_id, ctx["tenant_id"])).fetchone()
            if not req: raise AppError(404, "not_found", "Request not found.")
            if req["status"] == "converted" and req["work_order_id"]:
                return {"request_id": request_id, "work_order_id": req["work_order_id"], "duplicate": True}
            if req["status"] not in ("new", "screened"):
                raise AppError(409, "invalid_state", "Only new or screened requests can be converted.")
            if not req["asset_id"]:
                raise AppError(422, "asset_required", "Assign an asset before converting this request.")
            wid, number, now = new_id(), self.next_number(c, ctx["tenant_id"], "WO"), utcnow()
            c.execute("INSERT INTO work_orders(id,tenant_id,number,asset_id,title,description,type,priority,status,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                      (wid, ctx["tenant_id"], number, req["asset_id"], req["title"], req["description"], "corrective", req["priority"], "draft", ctx["user"]["id"], now, now))
            c.execute("UPDATE work_requests SET status='converted',work_order_id=? WHERE id=?", (wid, request_id))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "request.converted", "work_request", request_id, {"work_order_id": wid, "number": number})
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "work_order.created_from_request", "work_order", wid, {"request_id": request_id})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.request.converted", canonical({"request_id": request_id, "work_order_id": wid}), now))
        return {"request_id": request_id, "work_order_id": wid, "work_order_number": number, "work_order_status": "draft", "duplicate": False}

    # ---------- work orders ----------
    def list_work_orders(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "workorders.read")
        with self.db.connection() as c:
            sql = "SELECT w.*,a.code asset_code,a.name asset_name,u.name assignee_name FROM work_orders w JOIN assets a ON a.id=w.asset_id LEFT JOIN users u ON u.id=w.assigned_to WHERE w.tenant_id=?"
            params: list[Any] = [ctx["tenant_id"]]
            if ctx["user"]["role"] == "technician": sql += " AND w.assigned_to=?"; params.append(ctx["user"]["id"])
            sql += " ORDER BY CASE w.priority WHEN 1 THEN 0 WHEN 2 THEN 1 WHEN 3 THEN 2 ELSE 3 END,w.created_at DESC"
            return [dict(r) for r in c.execute(sql, params)]

    def create_work_order(self, ctx: dict[str, Any], p: dict[str, Any], agent_id: str | None = None) -> dict[str, Any]:
        if agent_id is None:
            self.require(ctx, "workorders.write")
            actor_type = "user"
        else:
            actor_type = "agent"
        asset_id = p.get("asset_id")
        title = self.clean_text(p, "title", 180)
        if not asset_id:
            raise AppError(422, "validation", "asset_id is required.")
        priority, now, wid = self.priority(p.get("priority", 3)), utcnow(), new_id()
        wo_type = p.get("type", "corrective")
        if wo_type not in ("corrective", "preventive", "inspection", "emergency", "condition"):
            raise AppError(422, "validation", "Unsupported work-order type.")
        permit_value = p.get("permit_required", False)
        if not isinstance(permit_value, (bool, int)) or permit_value not in (False, True, 0, 1):
            raise AppError(422, "validation", "permit_required must be a boolean.")
        with self.db.transaction() as c:
            if not c.execute("SELECT 1 FROM assets WHERE id=? AND tenant_id=?", (asset_id, ctx["tenant_id"])).fetchone():
                raise AppError(404, "asset_not_found", "Asset was not found in this tenant.")
            assigned_to = p.get("assigned_to")
            if assigned_to and not c.execute("SELECT 1 FROM users WHERE id=? AND tenant_id=?", (assigned_to, ctx["tenant_id"])).fetchone():
                raise AppError(404, "assignee_not_found", "Assignee was not found in this tenant.")
            number = self.next_number(c, ctx["tenant_id"], "WO")
            c.execute("INSERT INTO work_orders(id,tenant_id,number,asset_id,title,description,type,priority,status,assigned_to,permit_required,created_by,pm_plan_id,version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (wid, ctx["tenant_id"], number, asset_id, title, p.get("description", ""), wo_type, priority, "draft", assigned_to, int(bool(permit_value)), ctx["user"]["id"], p.get("pm_plan_id"), 1, now, now))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], actor_type, "work_order.draft_created", "work_order", wid,
                         {"number": number, "type": wo_type, "priority": priority, "agent_id": agent_id})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.work_order.created", canonical({"work_order_id": wid, "number": number}), now))
        return self.get_work_order(ctx, wid)

    def get_work_order(self, ctx: dict[str, Any], wo_id: str) -> dict[str, Any]:
        self.require(ctx, "workorders.read")
        with self.db.connection() as c:
            row = c.execute("SELECT w.*,a.code asset_code,a.name asset_name FROM work_orders w JOIN assets a ON a.id=w.asset_id WHERE w.id=? AND w.tenant_id=?", (wo_id, ctx["tenant_id"])).fetchone()
            if row and ctx["user"]["role"] == "technician" and row["assigned_to"] != ctx["user"]["id"]: row = None
            if not row:
                raise AppError(404, "not_found", "Work order not found.")
            return dict(row)

    def transition_work_order(self, ctx: dict[str, Any], wo_id: str, action: str, p: dict[str, Any]) -> dict[str, Any]:
        spec = WO_TRANSITIONS.get(action)
        if not spec:
            raise AppError(422, "invalid_transition", "Unknown work-order action.")
        from_states, target, perm = spec
        self.require(ctx, perm)
        now = utcnow()
        with self.db.transaction() as c:
            row = c.execute("SELECT * FROM work_orders WHERE id=? AND tenant_id=?", (wo_id, ctx["tenant_id"])).fetchone()
            if not row or (ctx["user"]["role"] == "technician" and row["assigned_to"] != ctx["user"]["id"]):
                raise AppError(404, "not_found", "Work order not found.")
            if p.get("base_version") is not None:
                try: expected_version = int(p["base_version"])
                except (ValueError, TypeError): raise AppError(422, "invalid_version", "base_version must be an integer.")
                if expected_version != row["version"]:
                    raise AppError(409, "stale_version", f"Work order has version {row['version']}; reload before applying this action.")
            if row["status"] not in from_states:
                raise AppError(409, "invalid_state", f"Cannot apply '{action}' from '{row['status']}'.")
            if action == "emergency_start" and row["type"] != "emergency":
                raise AppError(409, "not_emergency", "Emergency start is only available for emergency work orders.")
            if action in ("start", "emergency_start") and row["permit_required"] and row["permit_status"] != "issued":
                raise AppError(409, "permit_required", "A required permit must be issued before work can start.")
            updates: dict[str, Any] = {"status": target, "version": row["version"] + 1, "updated_at": now}
            if action in ("start", "emergency_start"):
                updates["started_at"] = now
            if action == "complete":
                notes = str(p.get("completion_notes", "")).strip()
                if len(notes) < 3:
                    raise AppError(422, "completion_notes_required", "Add completion notes before completing the work order.")
                updates["completion_notes"] = notes[:4000]
                updates["completed_at"] = now
                updates["failure_mode"] = p.get("failure_mode")
                updates["failure_cause"] = p.get("failure_cause")
                updates["remedy"] = p.get("remedy")
            if action == "close":
                updates["closed_at"] = now
                if row["permit_required"] and row["permit_status"] == "issued":
                    updates["permit_status"] = "closed"
            if action == "emergency_start":
                reason = str(p.get("emergency_reason", "")).strip()
                if len(reason) < 8:
                    raise AppError(422, "emergency_reason_required", "Emergency start requires a reason of at least 8 characters.")
                updates["emergency_reason"] = reason[:500]
            sql = ",".join(f"{k}=?" for k in updates)
            changed = c.execute(f"UPDATE work_orders SET {sql} WHERE id=? AND tenant_id=? AND version=?", (*updates.values(), wo_id, ctx["tenant_id"], row["version"])).rowcount
            if changed != 1: raise AppError(409, "stale_version", "Work order changed concurrently; reload before applying this action.")
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", f"work_order.{action}", "work_order", wo_id,
                         {"from": row["status"], "to": target, "version": row["version"] + 1})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.work_order.transitioned", canonical({"work_order_id": wo_id, "from": row["status"], "to": target}), now))
        return self.get_work_order(ctx, wo_id)

    def update_permit(self, ctx: dict[str, Any], wo_id: str, action: str, base_version: Any = None) -> dict[str, Any]:
        if ctx["user"]["role"] not in ("admin", "supervisor"):
            raise AppError(403, "forbidden", "Only a supervisor or administrator can manage permit status.")
        target = {"request": "requested", "issue": "issued", "close": "closed"}.get(action)
        if not target:
            raise AppError(422, "invalid_action", "Permit action must be request, issue, or close.")
        with self.db.transaction() as c:
            row = c.execute("SELECT * FROM work_orders WHERE id=? AND tenant_id=?", (wo_id, ctx["tenant_id"])).fetchone()
            if not row:
                raise AppError(404, "not_found", "Work order not found.")
            allowed = {"requested": {"none", "requested"}, "issued": {"requested"}, "closed": {"issued", "requested"}}
            if base_version is not None:
                try: expected_version = int(base_version)
                except (ValueError, TypeError): raise AppError(422, "invalid_version", "base_version must be an integer.")
                if expected_version != row["version"]: raise AppError(409, "stale_version", f"Work order has version {row['version']}; reload before updating permit status.")
            if row["permit_status"] not in allowed[target]:
                raise AppError(409, "invalid_permit_state", f"Cannot move permit from {row['permit_status']} to {target}.")
            if not row["permit_required"]:
                raise AppError(409, "permit_not_required", "This work order does not require a permit.")
            changed = c.execute("UPDATE work_orders SET permit_status=?,version=version+1,updated_at=? WHERE id=? AND tenant_id=? AND version=?", (target, utcnow(), wo_id, ctx["tenant_id"], row["version"])).rowcount
            if changed != 1: raise AppError(409, "stale_version", "Work order changed concurrently; reload before updating permit status.")
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", f"work_order.permit_{target}", "work_order", wo_id, {"status": target, "version": row["version"] + 1})
        return self.get_work_order(ctx, wo_id)

    # ---------- preventive maintenance ----------
    def list_pm_plans(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "pm.read")
        with self.db.connection() as c:
            return [dict(r) for r in c.execute("SELECT p.*,a.code asset_code,a.name asset_name FROM pm_plans p JOIN assets a ON a.id=p.asset_id WHERE p.tenant_id=? ORDER BY p.next_due_at", (ctx["tenant_id"],))]

    def create_pm_plan(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "pm.write")
        asset_id = p.get("asset_id")
        name = self.clean_text(p, "name", 160)
        try: days = int(p.get("interval_days", 30))
        except (ValueError, TypeError): raise AppError(422, "validation", "interval_days must be a positive integer.")
        if days < 1 or days > 3650: raise AppError(422, "validation", "interval_days must be between 1 and 3650.")
        now_dt, now, pid = datetime.now(timezone.utc), utcnow(), new_id()
        due = dtstr(parse_time(p.get("next_due_at")) if p.get("next_due_at") else now_dt + timedelta(days=days))
        with self.db.transaction() as c:
            if not c.execute("SELECT 1 FROM assets WHERE id=? AND tenant_id=?", (asset_id, ctx["tenant_id"])).fetchone():
                raise AppError(404, "asset_not_found", "Asset was not found in this tenant.")
            c.execute("INSERT INTO pm_plans(id,tenant_id,asset_id,name,interval_days,last_done_at,next_due_at,active,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                      (pid, ctx["tenant_id"], asset_id, name, days, None, due, 1, now))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "pm_plan.created", "pm_plan", pid, {"interval_days": days, "next_due_at": due})
        with self.db.connection() as c:
            return dict(c.execute("SELECT p.*,a.code asset_code FROM pm_plans p JOIN assets a ON a.id=p.asset_id WHERE p.id=?", (pid,)).fetchone())

    def run_pm_due(self, ctx: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "pm.write")
        now = utcnow(); created: list[str] = []
        with self.db.transaction() as c:
            plans = c.execute("SELECT * FROM pm_plans WHERE tenant_id=? AND active=1 AND next_due_at<=? ORDER BY next_due_at", (ctx["tenant_id"], now)).fetchall()
            for plan in plans:
                open_wo = c.execute("SELECT id FROM work_orders WHERE tenant_id=? AND pm_plan_id=? AND status NOT IN ('completed','closed','cancelled')", (ctx["tenant_id"], plan["id"])).fetchone()
                if not open_wo:
                    wid = new_id(); number = self.next_number(c, ctx["tenant_id"], "WO")
                    c.execute("INSERT INTO work_orders(id,tenant_id,number,asset_id,title,description,type,priority,status,created_by,pm_plan_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              (wid, ctx["tenant_id"], number, plan["asset_id"], f"PM: {plan['name']}", "Generated by preventive maintenance scheduler.", "preventive", 3, "draft", ctx["user"]["id"], plan["id"], now, now))
                    append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "system", "pm.work_order.generated", "work_order", wid, {"pm_plan_id": plan["id"], "number": number})
                    c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.pm.work_order.generated", canonical({"work_order_id": wid, "pm_plan_id": plan["id"]}), now))
                    created.append(wid)
                # Move the next due date ahead even when an open generated order exists,
                # preventing every scheduler run from trying to generate the same PM.
                c.execute("UPDATE pm_plans SET next_due_at=? WHERE id=?", (dtstr(parse_time(plan["next_due_at"]) + timedelta(days=plan["interval_days"])), plan["id"]))
        return {"created_work_orders": created, "count": len(created)}

    # ---------- inventory ----------
    def list_inventory(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "inventory.read")
        with self.db.connection() as c:
            return [dict(r) for r in c.execute("SELECT i.id item_id,i.sku,i.name,i.uom,i.min_qty,i.unit_cost,s.id stock_id,s.storeroom_id storeroom_id,s.on_hand,s.reserved,st.name storeroom_name,(s.on_hand-s.reserved) available FROM stock s JOIN inventory_items i ON i.id=s.item_id JOIN storerooms st ON st.id=s.storeroom_id WHERE s.tenant_id=? ORDER BY i.sku", (ctx["tenant_id"],))]

    def stock_movement(self, ctx: dict[str, Any], p: dict[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        self.require(ctx, "inventory.write")
        movement_type = p.get("type")
        if movement_type not in ("receipt", "issue", "return", "adjust"):
            raise AppError(422, "invalid_movement", "Movement type must be receipt, issue, return, or adjust.")
        try: qty = float(p.get("quantity"))
        except (ValueError, TypeError): raise AppError(422, "invalid_quantity", "quantity must be a positive number.")
        if qty <= 0 or qty != qty or qty == float("inf"):
            raise AppError(422, "invalid_quantity", "quantity must be a finite number greater than zero.")
        item_id, store_id = p.get("item_id"), p.get("storeroom_id")
        if not item_id or not store_id: raise AppError(422, "validation", "item_id and storeroom_id are required.")
        key = idempotency_key or p.get("idempotency_key")
        if not key: raise AppError(400, "idempotency_required", "Send an Idempotency-Key header for inventory movements.")
        with self.db.transaction() as c:
            prior = c.execute("SELECT * FROM stock_movements WHERE tenant_id=? AND idempotency_key=?", (ctx["tenant_id"], key)).fetchone()
            if prior:
                same = prior["item_id"] == item_id and prior["storeroom_id"] == store_id and prior["movement_type"] == movement_type and abs(prior["quantity"] - qty) < 1e-9
                if not same: raise AppError(409, "idempotency_conflict", "Idempotency key was already used with a different request.")
                return {"id": prior["id"], "duplicate": True, "type": prior["movement_type"], "quantity": prior["quantity"]}
            item = c.execute("SELECT * FROM inventory_items WHERE id=? AND tenant_id=?", (item_id, ctx["tenant_id"])).fetchone()
            store = c.execute("SELECT * FROM storerooms WHERE id=? AND tenant_id=?", (store_id, ctx["tenant_id"])).fetchone()
            if not item or not store: raise AppError(404, "inventory_not_found", "Item or storeroom not found in this tenant.")
            stock = c.execute("SELECT * FROM stock WHERE item_id=? AND storeroom_id=? AND tenant_id=?", (item_id, store_id, ctx["tenant_id"])).fetchone()
            if not stock:
                stock_id = new_id(); c.execute("INSERT INTO stock(id,tenant_id,storeroom_id,item_id,on_hand,reserved) VALUES(?,?,?,?,0,0)", (stock_id, ctx["tenant_id"], store_id, item_id))
                on_hand, reserved = 0.0, 0.0
            else: on_hand, reserved = float(stock["on_hand"]), float(stock["reserved"])
            delta = qty if movement_type in ("receipt", "return") else -qty
            if movement_type == "adjust":
                raise AppError(422, "adjustment_requires_review", "Direct stock adjustment is disabled in this runtime; use a count/reconciliation workflow.")
            if movement_type == "issue" and qty > on_hand - reserved:
                raise AppError(409, "insufficient_stock", f"Only {on_hand-reserved:g} {item['uom']} is available.")
            movement_id, now = new_id(), utcnow()
            c.execute("UPDATE stock SET on_hand=? WHERE item_id=? AND storeroom_id=? AND tenant_id=?", (on_hand + delta, item_id, store_id, ctx["tenant_id"]))
            c.execute("INSERT INTO stock_movements(id,tenant_id,item_id,storeroom_id,movement_type,quantity,work_order_id,idempotency_key,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (movement_id, ctx["tenant_id"], item_id, store_id, movement_type, qty, p.get("work_order_id"), key, ctx["user"]["id"], now))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", f"inventory.{movement_type}", "stock_movement", movement_id,
                         {"sku": item["sku"], "quantity": qty, "balance": on_hand + delta})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.inventory.movement", canonical({"movement_id": movement_id}), now))
        return {"id": movement_id, "duplicate": False, "type": movement_type, "quantity": qty, "balance": on_hand + delta}

    # ---------- inventory reservations and web work logs ----------
    def reserve_inventory(self, ctx: dict[str, Any], p: dict[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        role = ctx["user"]["role"]
        if role == "technician": self.require(ctx, "inventory.reserve")
        else: self.require(ctx, "inventory.write")
        try: quantity = float(p.get("quantity"))
        except (ValueError, TypeError): raise AppError(422, "invalid_quantity", "quantity must be a positive finite number.")
        if not math.isfinite(quantity) or quantity <= 0: raise AppError(422, "invalid_quantity", "quantity must be a positive finite number.")
        if not idempotency_key or len(idempotency_key) > 200: raise AppError(400, "idempotency_required", "An Idempotency-Key is required for inventory reservation.")
        work_order_id, item_id, storeroom_id = p.get("work_order_id"), p.get("item_id"), p.get("storeroom_id")
        rid, now = new_id(), utcnow()
        with self.db.transaction() as c:
            prior = c.execute("SELECT * FROM inventory_reservations WHERE tenant_id=? AND idempotency_key=?", (ctx["tenant_id"], idempotency_key)).fetchone()
            if prior:
                same = (prior["work_order_id"] == work_order_id and prior["item_id"] == item_id
                        and prior["storeroom_id"] == storeroom_id and abs(float(prior["quantity"]) - quantity) < 1e-9)
                if not same:
                    raise AppError(409, "idempotency_conflict", "Reservation key was already used with a different request.")
                return {"id": prior["id"], "status": prior["status"], "quantity": prior["quantity"], "duplicate": True}
            wo = c.execute("SELECT * FROM work_orders WHERE id=? AND tenant_id=?", (work_order_id, ctx["tenant_id"])).fetchone()
            if not wo: raise AppError(404, "work_order_not_found", "Work order was not found in this tenant.")
            if role == "technician" and wo["assigned_to"] != ctx["user"]["id"]: raise AppError(404, "not_found", "Work order not found.")
            if wo["status"] in ("completed", "closed", "cancelled"): raise AppError(409, "work_order_not_open", "Parts can only be reserved for an open work order.")
            stock = c.execute("SELECT * FROM stock WHERE tenant_id=? AND item_id=? AND storeroom_id=?", (ctx["tenant_id"], item_id, storeroom_id)).fetchone()
            if not stock: raise AppError(404, "stock_not_found", "Stock record was not found in this tenant.")
            available = stock["on_hand"] - stock["reserved"]
            if quantity > available + 1e-9: raise AppError(409, "insufficient_stock", f"Only {available:g} unit(s) are available.")
            c.execute("UPDATE stock SET reserved=reserved+? WHERE id=? AND tenant_id=?", (quantity, stock["id"], ctx["tenant_id"]))
            c.execute("INSERT INTO inventory_reservations(id,tenant_id,stock_id,work_order_id,item_id,storeroom_id,quantity,status,idempotency_key,actor_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,'reserved',?,?,?,?)",
                      (rid, ctx["tenant_id"], stock["id"], work_order_id, item_id, storeroom_id, quantity, idempotency_key, ctx["user"]["id"], now, now))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "inventory.reserved", "inventory_reservation", rid, {"work_order_id": work_order_id, "item_id": item_id, "quantity": quantity})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.inventory.reserved", canonical({"reservation_id": rid, "work_order_id": work_order_id}), now))
        return {"id": rid, "status": "reserved", "quantity": quantity, "duplicate": False}

    def decide_reservation(self, ctx: dict[str, Any], reservation_id: str, action: str) -> dict[str, Any]:
        if action not in ("issue", "release"): raise AppError(422, "invalid_action", "Action must be issue or release.")
        if action == "issue": self.require(ctx, "inventory.write")
        with self.db.transaction() as c:
            row = c.execute("SELECT r.*,w.assigned_to,w.status work_order_status,s.on_hand,s.reserved FROM inventory_reservations r JOIN work_orders w ON w.id=r.work_order_id JOIN stock s ON s.id=r.stock_id WHERE r.id=? AND r.tenant_id=?", (reservation_id, ctx["tenant_id"])).fetchone()
            if not row: raise AppError(404, "not_found", "Reservation not found.")
            if ctx["user"]["role"] == "technician" and (row["assigned_to"] != ctx["user"]["id"] or action != "release"): raise AppError(404, "not_found", "Reservation not found.")
            if row["status"] != "reserved": raise AppError(409, "reservation_not_active", "Only active reservations can be issued or released.")
            now = utcnow()
            if action == "release":
                changed = c.execute("UPDATE stock SET reserved=reserved-? WHERE id=? AND reserved>=?", (row["quantity"], row["stock_id"], row["quantity"])).rowcount
                status = "released"
            else:
                if row["work_order_status"] in ("completed", "closed", "cancelled"): raise AppError(409, "work_order_not_open", "Cannot issue reserved stock to a closed work order.")
                if row["on_hand"] < row["quantity"] or row["reserved"] < row["quantity"]: raise AppError(409, "stock_invariant", "Reserved stock is no longer available; reconcile stock before issuing.")
                c.execute("UPDATE stock SET on_hand=on_hand-?,reserved=reserved-? WHERE id=?", (row["quantity"], row["quantity"], row["stock_id"]))
                movement_key = f"reservation:{reservation_id}:issue"
                c.execute("INSERT INTO stock_movements(id,tenant_id,item_id,storeroom_id,movement_type,quantity,work_order_id,idempotency_key,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                          (new_id(), ctx["tenant_id"], row["item_id"], row["storeroom_id"], "issue", row["quantity"], row["work_order_id"], movement_key, ctx["user"]["id"], now))
                status = "issued"
            if action == "release" and changed != 1: raise AppError(409, "stock_invariant", "Reservation balance is inconsistent; reconcile before releasing.")
            c.execute("UPDATE inventory_reservations SET status=?,updated_at=? WHERE id=? AND tenant_id=?", (status, now, reservation_id, ctx["tenant_id"]))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", f"inventory.reservation_{status}", "inventory_reservation", reservation_id, {"quantity": row["quantity"], "work_order_id": row["work_order_id"]})
        return {"id": reservation_id, "status": status, "quantity": row["quantity"]}

    def list_reservations(self, ctx: dict[str, Any], work_order_id: str | None = None) -> list[dict[str, Any]]:
        self.require(ctx, "inventory.read")
        sql = "SELECT r.*,i.sku,i.name item_name,w.number work_order_number FROM inventory_reservations r JOIN inventory_items i ON i.id=r.item_id JOIN work_orders w ON w.id=r.work_order_id WHERE r.tenant_id=?"
        args: list[Any] = [ctx["tenant_id"]]
        if work_order_id: sql += " AND r.work_order_id=?"; args.append(work_order_id)
        if ctx["user"]["role"] == "technician": sql += " AND w.assigned_to=?"; args.append(ctx["user"]["id"])
        sql += " ORDER BY r.created_at DESC"
        with self.db.connection() as c: return [dict(r) for r in c.execute(sql, args)]

    def add_work_log(self, ctx: dict[str, Any], work_order_id: str, p: dict[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        self.require(ctx, "workorders.execute")
        try: minutes = int(p.get("minutes"))
        except (ValueError, TypeError): raise AppError(422, "invalid_minutes", "minutes must be an integer from 1 to 1440.")
        if minutes < 1 or minutes > 1440: raise AppError(422, "invalid_minutes", "minutes must be an integer from 1 to 1440.")
        work_date = str(p.get("work_date") or datetime.now(timezone.utc).date().isoformat())
        try: datetime.strptime(work_date, "%Y-%m-%d")
        except ValueError: raise AppError(422, "invalid_work_date", "work_date must use YYYY-MM-DD format.")
        if not idempotency_key or len(idempotency_key) > 200: raise AppError(400, "idempotency_required", "An Idempotency-Key is required for work-log entries.")
        note = str(p.get("note", "")).strip()[:1000]; log_id, now = new_id(), utcnow()
        with self.db.transaction() as c:
            prior = c.execute("SELECT * FROM work_order_labor WHERE tenant_id=? AND idempotency_key=?", (ctx["tenant_id"], idempotency_key)).fetchone()
            if prior:
                same = (prior["work_order_id"] == work_order_id and prior["worker_id"] == ctx["user"]["id"]
                        and prior["minutes"] == minutes and prior["work_date"] == work_date and prior["note"] == note)
                if not same:
                    raise AppError(409, "idempotency_conflict", "Work-log key was already used with a different request.")
                return {"id": prior["id"], "minutes": prior["minutes"], "duplicate": True}
            wo = c.execute("SELECT assigned_to,status FROM work_orders WHERE id=? AND tenant_id=?", (work_order_id, ctx["tenant_id"])).fetchone()
            if not wo or (ctx["user"]["role"] == "technician" and wo["assigned_to"] != ctx["user"]["id"]): raise AppError(404, "not_found", "Work order not found.")
            if wo["status"] not in ("in_progress", "on_hold") or (wo["status"] == "on_hold" and ctx["user"]["role"] == "technician"):
                raise AppError(409, "work_order_not_active", "Time can only be recorded while work is active.")
            c.execute("INSERT INTO work_order_labor(id,tenant_id,work_order_id,worker_id,minutes,work_date,note,source,idempotency_key,created_at) VALUES(?,?,?,?,?,?,?,'web',?,?)",
                      (log_id, ctx["tenant_id"], work_order_id, ctx["user"]["id"], minutes, work_date, note, idempotency_key, now))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "work_order.labor_logged", "work_order_labor", log_id, {"work_order_id": work_order_id, "minutes": minutes, "work_date": work_date})
        return {"id": log_id, "minutes": minutes, "duplicate": False}

    def list_work_logs(self, ctx: dict[str, Any], work_order_id: str) -> list[dict[str, Any]]:
        self.require(ctx, "workorders.read")
        with self.db.connection() as c:
            wo = c.execute("SELECT assigned_to FROM work_orders WHERE id=? AND tenant_id=?", (work_order_id, ctx["tenant_id"])).fetchone()
            if not wo or (ctx["user"]["role"] == "technician" and wo["assigned_to"] != ctx["user"]["id"]): raise AppError(404, "not_found", "Work order not found.")
            return [dict(r) for r in c.execute("SELECT l.*,u.name worker_name FROM work_order_labor l JOIN users u ON u.id=l.worker_id WHERE l.tenant_id=? AND l.work_order_id=? ORDER BY l.work_date DESC,l.created_at DESC", (ctx["tenant_id"], work_order_id))]

    def list_agent_runs(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "agents.read")
        with self.db.connection() as c:
            sql = "SELECT r.*,u.name actor_name FROM agent_runs r LEFT JOIN users u ON u.id=r.actor_id WHERE r.tenant_id=?"
            args: list[Any] = [ctx["tenant_id"]]
            if ctx["user"]["role"] == "technician": sql += " AND r.actor_id=?"; args.append(ctx["user"]["id"])
            sql += " ORDER BY r.created_at DESC LIMIT 50"; runs = c.execute(sql, args).fetchall()
            result = []
            for row in runs:
                item = dict(row); item["result"] = json.loads(item.pop("result_json") or "{}")
                item["steps"] = []
                for step in c.execute("SELECT * FROM agent_steps WHERE tenant_id=? AND run_id=? ORDER BY created_at", (ctx["tenant_id"], row["id"])):
                    part = dict(step); part["input"] = json.loads(part.pop("input_json")); part["output"] = json.loads(part.pop("output_json")); item["steps"].append(part)
                result.append(item)
            return result

    # ---------- OT signals / events ----------
    def list_signals(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "signals.read")
        with self.db.connection() as c:
            return [dict(r) for r in c.execute("SELECT s.*,a.code asset_code,a.name asset_name FROM signals s JOIN assets a ON a.id=s.asset_id WHERE s.tenant_id=? ORDER BY a.code,s.tag", (ctx["tenant_id"],))]

    def create_signal(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "signals.write")
        tag = self.clean_text(p, "tag", 180)
        name = self.clean_text(p, "name", 160)
        asset_id = p.get("asset_id")
        try:
            warn = float(p["warn_high"]) if p.get("warn_high") is not None else None
            alarm = float(p["alarm_high"]) if p.get("alarm_high") is not None else None
            warn_low = float(p["warn_low"]) if p.get("warn_low") is not None else None
            alarm_low = float(p["alarm_low"]) if p.get("alarm_low") is not None else None
            persistence = int(p.get("persistence", 3))
            noise = float(p.get("noise", 0))
        except (ValueError, TypeError): raise AppError(422, "validation", "Thresholds, noise and persistence must be numeric.")
        if any(v is not None and not math.isfinite(v) for v in (warn, alarm, warn_low, alarm_low)) or not math.isfinite(noise):
            raise AppError(422, "validation", "Thresholds and noise must be finite numbers.")
        if noise < 0: raise AppError(422, "validation", "noise cannot be negative.")
        if warn is not None and alarm is not None and alarm < warn: raise AppError(422, "threshold_order", "alarm_high must be greater than or equal to warn_high.")
        if warn_low is not None and alarm_low is not None and alarm_low > warn_low: raise AppError(422, "threshold_order", "alarm_low must be less than or equal to warn_low.")
        if not 1 <= persistence <= 100: raise AppError(422, "validation", "persistence must be between 1 and 100.")
        sid, now = new_id(), utcnow()
        with self.db.transaction() as c:
            if not c.execute("SELECT 1 FROM assets WHERE id=? AND tenant_id=?", (asset_id, ctx["tenant_id"])).fetchone():
                raise AppError(404, "asset_not_found", "Asset was not found in this tenant.")
            try:
                c.execute("INSERT INTO signals(id,tenant_id,asset_id,tag,name,unit,warn_high,alarm_high,warn_low,alarm_low,persistence,noise,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (sid, ctx["tenant_id"], asset_id, tag, name, str(p.get("unit", ""))[:32], warn, alarm, warn_low, alarm_low, persistence, noise, now))
            except sqlite3.IntegrityError as exc: raise AppError(409, "signal_conflict", "Signal tag already exists.") from exc
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "signal.created", "signal", sid, {"tag": tag})
        with self.db.connection() as c: return dict(c.execute("SELECT * FROM signals WHERE id=?", (sid,)).fetchone())

    def ingest_signal(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "signals.write")
        sig_id = p.get("signal_id")
        source_id = str(p.get("source_id", "")).strip()
        if not source_id or len(source_id) > 200: raise AppError(422, "source_id_required", "source_id is required and must be at most 200 characters.")
        try: value = float(p.get("value"))
        except (ValueError, TypeError): raise AppError(422, "invalid_value", "value must be numeric.")
        if value != value or abs(value) == float("inf"): raise AppError(422, "invalid_value", "value must be finite.")
        quality = p.get("quality", "good")
        if quality not in ("good", "uncertain", "bad"): raise AppError(422, "invalid_quality", "quality must be good, uncertain, or bad.")
        observed = dtstr(parse_time(p.get("observed_at")))
        now = utcnow()
        with self.db.transaction() as c:
            sig = c.execute("SELECT * FROM signals WHERE id=? AND tenant_id=? AND active=1", (sig_id, ctx["tenant_id"])).fetchone()
            if not sig: raise AppError(404, "signal_not_found", "Active signal not found in this tenant.")
            duplicate = c.execute("SELECT id FROM signal_samples WHERE tenant_id=? AND source_id=?", (ctx["tenant_id"], source_id)).fetchone()
            if duplicate: return {"status": "duplicate", "sample_id": duplicate["id"], "events": []}
            sample_id = new_id()
            c.execute("INSERT INTO signal_samples(id,tenant_id,signal_id,source_id,observed_at,value,quality,received_at) VALUES(?,?,?,?,?,?,?,?)",
                      (sample_id, ctx["tenant_id"], sig_id, source_id, observed, value, quality, now))
            last_at = sig["last_at"]
            if quality == "bad": return {"status": "stored_bad", "sample_id": sample_id, "events": []}
            if last_at and observed < last_at: return {"status": "late", "sample_id": sample_id, "events": []}
            c.execute("UPDATE signals SET last_value=?,last_at=?,last_quality=? WHERE id=?", (value, observed, quality, sig_id))
            raised: list[dict[str, Any]] = []
            if quality == "good":
                recent = c.execute("SELECT value,observed_at FROM signal_samples WHERE tenant_id=? AND signal_id=? AND quality='good' ORDER BY observed_at DESC LIMIT ?",
                                   (ctx["tenant_id"], sig_id, int(sig["persistence"]))).fetchall()
                samples = [float(r["value"]) for r in recent]
                count_ready = len(samples) >= sig["persistence"]
                candidates = []
                if count_ready and sig["alarm_high"] is not None and all(v >= sig["alarm_high"] for v in samples): candidates.append(("alarm", "high", sig["alarm_high"]))
                elif count_ready and sig["warn_high"] is not None and all(v >= sig["warn_high"] for v in samples): candidates.append(("warning", "high", sig["warn_high"]))
                if count_ready and sig["alarm_low"] is not None and all(v <= sig["alarm_low"] for v in samples): candidates.append(("alarm", "low", sig["alarm_low"]))
                elif count_ready and sig["warn_low"] is not None and all(v <= sig["warn_low"] for v in samples): candidates.append(("warning", "low", sig["warn_low"]))
                for severity, direction, threshold in candidates:
                    dedupe = f"{sig_id}:{severity}:{direction}:{int(datetime.now(timezone.utc).timestamp() // 300)}"
                    active = c.execute("SELECT id FROM condition_events WHERE tenant_id=? AND signal_id=? AND severity=? AND event_type='threshold' AND message LIKE ? AND status IN ('new','acknowledged','assessed')", (ctx["tenant_id"], sig_id, severity, f"%{direction} threshold%")).fetchone()
                    if not active:
                        eid = new_id(); message = f"{sig['name']} crossed {direction} {severity} threshold: {value:g} {sig['unit']} (limit {threshold:g})."
                        c.execute("INSERT OR IGNORE INTO condition_events(id,tenant_id,signal_id,asset_id,severity,event_type,message,observed_value,threshold,status,dedupe_key,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,'new',?,?,?)",
                                  (eid, ctx["tenant_id"], sig_id, sig["asset_id"], severity, "threshold", message, value, threshold, dedupe, now, now))
                        if c.execute("SELECT changes()").fetchone()[0]:
                            append_audit(c, ctx["tenant_id"], "signal-ingestion", "system", "condition_event.raised", "condition_event", eid, {"tag": sig["tag"], "severity": severity, "direction": direction, "value": value, "threshold": threshold})
                            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.condition_event.raised", canonical({"event_id": eid, "severity": severity, "direction": direction}), now))
                            raised.append({"id": eid, "severity": severity, "direction": direction, "message": message})
        return {"status": "stored", "sample_id": sample_id, "events": raised}

    def list_events(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "events.read")
        with self.db.connection() as c:
            return [dict(r) for r in c.execute("SELECT e.*,a.code asset_code,a.name asset_name,s.tag signal_tag,s.name signal_name FROM condition_events e JOIN assets a ON a.id=e.asset_id LEFT JOIN signals s ON s.id=e.signal_id WHERE e.tenant_id=? ORDER BY CASE e.severity WHEN 'critical' THEN 0 WHEN 'alarm' THEN 1 WHEN 'warning' THEN 2 ELSE 3 END,e.created_at DESC LIMIT 200", (ctx["tenant_id"],))]

    def assess_event(self, ctx: dict[str, Any], event_id: str, action: str) -> dict[str, Any]:
        self.require(ctx, "events.assess")
        target = {"acknowledge": "acknowledged", "assess": "assessed", "dismiss": "dismissed"}.get(action)
        if not target: raise AppError(422, "invalid_action", "Action must be acknowledge, assess, or dismiss.")
        with self.db.transaction() as c:
            row = c.execute("SELECT * FROM condition_events WHERE id=? AND tenant_id=?", (event_id, ctx["tenant_id"])).fetchone()
            if not row: raise AppError(404, "not_found", "Condition event not found.")
            if row["status"] == "converted": raise AppError(409, "already_converted", "Event is already converted to a work order.")
            c.execute("UPDATE condition_events SET status=?,updated_at=? WHERE id=?", (target, utcnow(), event_id))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", f"condition_event.{target}", "condition_event", event_id, {})
        return {"id": event_id, "status": target}

    def simulate_tick(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "signals.write")
        scenario = p.get("scenario", "normal")
        if scenario not in ("normal", "bearing_wear", "overheating", "sensor_flatline"):
            raise AppError(422, "invalid_scenario", "Supported scenarios: normal, bearing_wear, overheating, sensor_flatline.")
        now = datetime.now(timezone.utc)
        with self.db.transaction() as c:
            tenant = ctx["tenant_id"]
            row = c.execute("SELECT value_json FROM settings WHERE tenant_id=? AND key=?", (tenant, "simulator.state")).fetchone()
            state = json.loads(row["value_json"]) if row else {"step": 0, "scenario": scenario}
            step = int(state.get("step", 0)) + 1
            state = {"step": step, "scenario": scenario}
            c.execute("INSERT INTO settings(tenant_id,key,value_json,updated_by,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(tenant_id,key) DO UPDATE SET value_json=excluded.value_json,updated_by=excluded.updated_by,updated_at=excluded.updated_at",
                      (tenant, "simulator.state", canonical(state), ctx["user"]["id"], utcnow()))
            sigs = c.execute("SELECT * FROM signals WHERE tenant_id=? AND active=1 ORDER BY tag", (tenant,)).fetchall()
            signal_specs = [dict(s) for s in sigs]
        results = []
        for sig in signal_specs:
            base = float(sig["last_value"] if sig["last_value"] is not None else 1.0)
            noise = float(sig["noise"] or 0.0)
            digest = hashlib.sha256(f"{tenant}:{scenario}:{step}:{sig['id']}".encode()).digest()
            jitter = ((int.from_bytes(digest[:2], "big") / 65535) - 0.5) * 2 * noise
            if scenario == "bearing_wear" and "vibration" in sig["tag"]:
                value = base + 0.45 + jitter
            elif scenario == "overheating" and ("temp" in sig["tag"] or "temperature" in sig["name"].lower()):
                value = base + 3.0 + jitter
            elif scenario == "sensor_flatline" and "vibration" in sig["tag"]:
                value = base
            else:
                value = base + jitter
            result = self.ingest_signal(ctx, {"signal_id": sig["id"], "source_id": f"sim:{scenario}:{step}:{sig['id']}", "observed_at": dtstr(now), "value": round(value, 5), "quality": "good"})
            results.append({"tag": sig["tag"], "value": round(value, 5), "result": result["status"], "events": result["events"]})
        return {"scenario": scenario, "step": step, "samples": results, "read_only": True}

    # ---------- governed agents ----------
    def agent_status(self, ctx: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "agents.read")
        with self.db.connection() as c:
            row = c.execute("SELECT value_json FROM settings WHERE tenant_id=? AND key='agent.kill_switch'", (ctx["tenant_id"],)).fetchone()
            kill = json.loads(row["value_json"]) if row else {"enabled": True}
            pending = c.execute("SELECT COUNT(*) FROM proposals WHERE tenant_id=? AND status='pending'", (ctx["tenant_id"],)).fetchone()[0]
        return {"kill_switch": bool(kill.get("enabled", False)), "agents": AGENT_REGISTRY, "pending_proposals": pending,
                "runtime": "deterministic", "llm_configured": False, "langgraph_configured": False}

    def run_agents(self, ctx: dict[str, Any], p: dict[str, Any]) -> dict[str, Any]:
        self.require(ctx, "agents.run")
        text = str(p.get("input", "")).strip()
        event_id = p.get("event_id")
        if len(text) > 4000: raise AppError(413, "input_too_large", "Agent input must be at most 4000 characters.")
        if not text and not event_id: raise AppError(422, "input_required", "Provide input text or event_id.")
        run_id, now = new_id(), utcnow()
        tool_budget, tool_calls = 12, 0
        with self.db.transaction() as c:
            switch_row = c.execute("SELECT value_json FROM settings WHERE tenant_id=? AND key='agent.kill_switch'", (ctx["tenant_id"],)).fetchone()
            killed = json.loads(switch_row["value_json"]).get("enabled", True) if switch_row else True
            c.execute("INSERT INTO agent_runs(id,tenant_id,actor_id,agent_id,status,input_text,result_json,tool_calls,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                      (run_id, ctx["tenant_id"], ctx["user"]["id"], "AGT-13", "running", text, "{}", 0, now))
        if killed:
            result = {"status": "informed_only", "message": "Agent kill switch is engaged. No tools or proposals were created.", "steps": [], "proposal": None}
            self._finish_agent_run(ctx, run_id, result, "informed_only", 0)
            return {"run_id": run_id, **result}

        steps: list[dict[str, Any]] = []
        evidence: list[dict[str, Any]] = []
        event: dict[str, Any] | None = None
        asset: dict[str, Any] | None = None
        if event_id:
            event = self._gateway_read(ctx, run_id, "AGT-01", "events.get", {"event_id": event_id}); tool_calls += 1
            if not event: raise AppError(404, "event_not_found", "Condition event not found.")
            evidence.append({"type": "condition_event", "ref": event["id"], "severity": event["severity"], "message": event["message"]})
            steps.append({"agent_id": "AGT-01", "name": "Triage", "summary": f"Classified {event['severity']} event on {event['asset_code']}."})
            asset = self._gateway_read(ctx, run_id, "AGT-01", "assets.get", {"asset_id": event["asset_id"]}); tool_calls += 1
            if asset: evidence.append({"type": "asset", "ref": asset["id"], "code": asset["code"], "criticality": asset["criticality"], "status": asset["status"]})
            signal_rows = self._gateway_read(ctx, run_id, "AGT-02", "signals.latest", {"signal_id": event.get("signal_id")}); tool_calls += 1
            if signal_rows: evidence.append({"type": "signal_summary", "ref": signal_rows["signal_id"], "tag": signal_rows["tag"], "unit": signal_rows["unit"], **(signal_rows.get("summary") or {})})
            open_orders = self._gateway_read(ctx, run_id, "AGT-03", "workorders.search", {"asset_id": event["asset_id"], "open_only": True}); tool_calls += 1
            evidence.append({"type": "existing_work", "count": len(open_orders), "numbers": [x["number"] for x in open_orders[:5]]})
            low_stock = self._gateway_read(ctx, run_id, "AGT-05", "inventory.low_stock", {}); tool_calls += 1
            if low_stock: evidence.append({"type": "inventory_snapshot", "low_stock_items": low_stock[:5]})
            safety_note = "A human must confirm site-specific hazards, permit, and isolation. The agent cannot issue permits or confirm isolation."
            steps.extend([
                {"agent_id": "AGT-02", "name": "Diagnosis", "summary": "Reviewed bounded signal history and recent work-order context; no root cause was asserted."},
                {"agent_id": "AGT-05", "name": "Parts and Procurement", "summary": f"Checked stock snapshot; {len(low_stock)} item(s) are at or below minimum."},
                {"agent_id": "AGT-12", "name": "Safety Checker", "summary": safety_note},
            ])
            proposal_id = None
            if not open_orders and asset and event["status"] not in ("dismissed", "converted"):
                severity_priority = 1 if event["severity"] in ("alarm", "critical") else 2
                payload = {"asset_id": asset["id"], "title": f"Investigate {event.get('signal_name') or event['event_type']} on {asset['code']}",
                           "description": f"Agent-prepared draft based on event {event['id']}: {event['message']} Evidence must be reviewed by a maintainer.",
                           "priority": severity_priority, "type": "condition", "permit_required": True}
                proposal_id = self._create_proposal(ctx, run_id, "AGT-03", f"Draft condition work order for {asset['code']}",
                    "Create a draft work order for human review; no work will be released or started.",
                    ["No open work order was found for this asset in the current tenant." if not open_orders else ""], evidence,
                    0.74 if event["severity"] in ("alarm", "critical") else 0.66,
                    "This is a rule-based suggestion, not a confirmed diagnosis. Field inspection and safety review are required.",
                    ["Acknowledge and monitor the signal", "Create a work request instead of a work order"],
                    "workorder.create_draft", payload, "R2")
                steps.append({"agent_id": "AGT-03", "name": "Work Planner", "summary": "Prepared a draft work-order proposal for human approval."})
            result = {"status": "completed", "message": f"Reviewed event for asset {asset['code'] if asset else 'unknown'}; evidence is attached below.",
                      "steps": steps, "evidence": evidence, "proposal_id": proposal_id,
                      "safety_note": safety_note}
        else:
            # A bounded asset lookup is the only tool the concierge may call for free text.
            code = next((part for part in text.upper().split() if "-" in part and len(part) <= 24), None)
            found = self._gateway_read(ctx, run_id, "AGT-13", "assets.search", {"code": code}); tool_calls += 1
            if found:
                evidence.append({"type": "asset", "ref": found["id"], "code": found["code"], "name": found["name"], "status": found["status"]})
                result = {"status": "completed", "message": f"Found {found['code']} — {found['name']} ({found['status']}). Ask about its signals, work orders, or recent events for a deeper review.", "steps": [{"agent_id": "AGT-13", "name": "Concierge", "summary": "Resolved the asset reference through the read-only gateway."}], "evidence": evidence, "proposal_id": None}
            else:
                result = {"status": "completed", "message": "I could not resolve that text to a known asset or event. Provide an asset code or select a condition event; no action was taken.", "steps": [{"agent_id": "AGT-13", "name": "Concierge", "summary": "Abstained because there was not enough structured evidence."}], "evidence": [], "proposal_id": None}
        if tool_calls > tool_budget: raise AppError(429, "agent_budget_exceeded", "Agent tool-call budget exceeded.")
        self._finish_agent_run(ctx, run_id, result, "completed", tool_calls)
        return {"run_id": run_id, **result}

    def _gateway_read(self, ctx: dict[str, Any], run_id: str, agent_id: str, tool: str, p: dict[str, Any]) -> Any:
        # Allow-list + risk class check: only bounded R0 reads are implemented.
        allowed = {"events.get", "assets.get", "assets.search", "signals.latest", "workorders.search", "inventory.low_stock"}
        if tool not in allowed: raise AppError(403, "tool_denied", "Tool is not registered in the agent gateway.")
        required = {"events.get": "events.read", "assets.get": "assets.read", "assets.search": "assets.read",
                    "signals.latest": "signals.read", "workorders.search": "workorders.read", "inventory.low_stock": "inventory.read"}[tool]
        self.require(ctx, required)
        tenant = ctx["tenant_id"]
        with self.db.connection() as c:
            if tool == "events.get":
                row = c.execute("SELECT e.*,a.code asset_code,a.name asset_name,s.name signal_name FROM condition_events e JOIN assets a ON a.id=e.asset_id LEFT JOIN signals s ON s.id=e.signal_id WHERE e.id=? AND e.tenant_id=?", (p["event_id"], tenant)).fetchone()
                output = dict(row) if row else None
            elif tool == "assets.get":
                row = c.execute("SELECT id,code,name,class_code,criticality,status,location FROM assets WHERE id=? AND tenant_id=?", (p["asset_id"], tenant)).fetchone(); output = dict(row) if row else None
            elif tool == "assets.search":
                row = c.execute("SELECT id,code,name,class_code,criticality,status,location FROM assets WHERE tenant_id=? AND code=?", (tenant, p.get("code"))).fetchone() if p.get("code") else None
                output = dict(row) if row else None
            elif tool == "signals.latest":
                if not p.get("signal_id"): output = None
                else:
                    sig = c.execute("SELECT id,tag,name,unit,last_value,last_at,last_quality FROM signals WHERE id=? AND tenant_id=?", (p["signal_id"], tenant)).fetchone()
                    samples = c.execute("SELECT observed_at,value,quality FROM signal_samples WHERE signal_id=? AND tenant_id=? AND quality='good' ORDER BY observed_at DESC LIMIT 6", (p["signal_id"], tenant)).fetchall() if sig else []
                    values = [float(x["value"]) for x in samples]
                    summary = {"count": len(values), "latest": values[0], "minimum": min(values), "maximum": max(values), "mean": round(sum(values)/len(values), 4)} if values else None
                    output = {"signal_id": sig["id"], "tag": sig["tag"], "name": sig["name"], "unit": sig["unit"], "summary": summary} if sig else None
            elif tool == "workorders.search":
                sql = "SELECT id,number,title,type,status,priority FROM work_orders WHERE tenant_id=? AND asset_id=?"; args: list[Any] = [tenant, p["asset_id"]]
                if p.get("open_only"): sql += " AND status NOT IN ('completed','closed','cancelled')"
                if ctx["user"]["role"] == "technician":
                    sql += " AND assigned_to=?"; args.append(ctx["user"]["id"])
                sql += " ORDER BY created_at DESC LIMIT 10"; output = [dict(x) for x in c.execute(sql, args)]
            else:
                output = [dict(x) for x in c.execute("SELECT i.sku,i.name,s.on_hand,s.reserved,i.min_qty FROM stock s JOIN inventory_items i ON i.id=s.item_id WHERE s.tenant_id=? AND s.on_hand-s.reserved<=i.min_qty ORDER BY i.sku LIMIT 10", (tenant,))]
        with self.db.transaction() as c:
            c.execute("INSERT INTO agent_steps(id,tenant_id,run_id,agent_id,step_name,tool_name,input_json,output_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                      (new_id(), tenant, run_id, agent_id, "gateway_read", tool, canonical(p), canonical(output), utcnow()))
        return output

    def _create_proposal(self, ctx: dict[str, Any], run_id: str, agent_id: str, title: str, summary: str,
                         rationale: list[str], evidence: list[dict[str, Any]], confidence: float, uncertainty: str,
                         alternatives: list[str], action_name: str, payload: dict[str, Any], risk: str) -> str:
        # Deny by default. R4 is not present in any executable tool registry.
        if risk == "R4" or risk not in ("R1", "R2", "R3"):
            raise AppError(403, "agent_risk_denied", "Action is prohibited by the autonomy policy.")
        pid, now = new_id(), utcnow()
        with self.db.transaction() as c:
            c.execute("INSERT INTO proposals(id,tenant_id,run_id,agent_id,title,summary,rationale_json,evidence_json,confidence,uncertainty,alternatives_json,action_name,action_payload_json,risk_class,policy_decision,status,expires_at,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'pending',?,?)",
                      (pid, ctx["tenant_id"], run_id, agent_id, title, summary, canonical([x for x in rationale if x]), canonical(evidence), confidence, uncertainty,
                       canonical(alternatives), action_name, canonical(payload), risk, "propose", dtstr(datetime.now(timezone.utc) + timedelta(hours=24)), now))
            append_audit(c, ctx["tenant_id"], agent_id, "agent", "agent.proposal.created", "proposal", pid, {"agent_id": agent_id, "action": action_name, "risk": risk})
        return pid

    def _finish_agent_run(self, ctx: dict[str, Any], run_id: str, result: dict[str, Any], status: str, calls: int) -> None:
        with self.db.transaction() as c:
            c.execute("UPDATE agent_runs SET status=?,result_json=?,tool_calls=?,completed_at=? WHERE id=? AND tenant_id=?",
                      (status, canonical(result), calls, utcnow(), run_id, ctx["tenant_id"]))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "agent.run.completed", "agent_run", run_id, {"status": status, "tool_calls": calls})

    def list_proposals(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        self.require(ctx, "agents.read")
        with self.db.connection() as c:
            rows = c.execute("SELECT * FROM proposals WHERE tenant_id=? ORDER BY created_at DESC LIMIT 100", (ctx["tenant_id"],)).fetchall()
            return [self._proposal_dict(r) for r in rows]

    @staticmethod
    def _proposal_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        for key in ("rationale_json", "evidence_json", "alternatives_json", "action_payload_json"):
            d[key.removesuffix("_json")] = json.loads(d.pop(key))
        return d

    def decide_proposal(self, ctx: dict[str, Any], proposal_id: str, decision: str) -> dict[str, Any]:
        self.require(ctx, "agents.decide")
        if ctx["user"]["role"] not in ("admin", "planner", "supervisor"):
            raise AppError(403, "forbidden", "Only a planner, supervisor, or administrator may decide proposals.")
        if decision not in ("approve", "reject"): raise AppError(422, "invalid_decision", "Decision must be approve or reject.")
        with self.db.transaction() as c:
            switch = c.execute("SELECT value_json FROM settings WHERE tenant_id=? AND key='agent.kill_switch'", (ctx["tenant_id"],)).fetchone()
            killed = json.loads(switch["value_json"]).get("enabled", True) if switch else True
            row = c.execute("SELECT * FROM proposals WHERE id=? AND tenant_id=?", (proposal_id, ctx["tenant_id"])).fetchone()
            if not row: raise AppError(404, "not_found", "Proposal not found.")
            if row["status"] != "pending": raise AppError(409, "not_pending", "Proposal has already been decided.")
            if row["expires_at"] <= utcnow():
                c.execute("UPDATE proposals SET status='expired' WHERE id=?", (proposal_id,))
                raise AppError(409, "proposal_expired", "Proposal has expired; rerun the agent.")
            if decision == "reject":
                c.execute("UPDATE proposals SET status='rejected',decided_by=?,decided_at=? WHERE id=?", (ctx["user"]["id"], utcnow(), proposal_id))
                append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "agent.proposal.rejected", "proposal", proposal_id, {})
                return {"id": proposal_id, "status": "rejected"}
            if killed: raise AppError(423, "kill_switch_engaged", "Agent kill switch is engaged. Re-enable it before applying agent proposals.")
            if row["risk_class"] == "R4" or row["action_name"] != "workorder.create_draft":
                c.execute("UPDATE proposals SET status='denied',decided_by=?,decided_at=? WHERE id=?", (ctx["user"]["id"], utcnow(), proposal_id))
                append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "agent.proposal.denied", "proposal", proposal_id, {"reason": "action_not_allowed"})
                raise AppError(403, "action_denied", "The proposed action is not in the approved human-execution allow-list.")
            payload = json.loads(row["action_payload_json"])
            # Revalidate asset reference at decision time and create a draft only.
            asset = c.execute("SELECT id FROM assets WHERE id=? AND tenant_id=?", (payload.get("asset_id"), ctx["tenant_id"])).fetchone()
            if not asset: raise AppError(409, "stale_proposal", "Referenced asset no longer exists in this tenant.")
            wid, number, now = new_id(), self.next_number(c, ctx["tenant_id"], "WO"), utcnow()
            c.execute("INSERT INTO work_orders(id,tenant_id,number,asset_id,title,description,type,priority,status,permit_required,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (wid, ctx["tenant_id"], number, payload["asset_id"], payload["title"], payload.get("description", ""), payload.get("type", "condition"), self.priority(payload.get("priority", 2)), "draft", int(bool(payload.get("permit_required", True))), ctx["user"]["id"], now, now))
            c.execute("UPDATE proposals SET status='executed',decided_by=?,decided_at=?,result_ref=? WHERE id=?", (ctx["user"]["id"], now, wid, proposal_id))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "agent.proposal.approved_draft_created", "proposal", proposal_id, {"work_order_id": wid, "work_order_number": number})
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "work_order.agent_draft_created", "work_order", wid, {"proposal_id": proposal_id, "number": number})
            c.execute("INSERT INTO outbox_events(id,tenant_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?)", (new_id(), ctx["tenant_id"], "cmms.work_order.created_from_proposal", canonical({"work_order_id": wid, "proposal_id": proposal_id}), now))
            return {"id": proposal_id, "status": "executed", "work_order_id": wid, "work_order_number": number, "work_order_status": "draft"}

    def set_kill_switch(self, ctx: dict[str, Any], enabled: bool) -> dict[str, Any]:
        if ctx["user"]["role"] != "admin": raise AppError(403, "forbidden", "Only an administrator can change the agent kill switch.")
        value = canonical({"enabled": bool(enabled)})
        with self.db.transaction() as c:
            c.execute("INSERT INTO settings(tenant_id,key,value_json,updated_by,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(tenant_id,key) DO UPDATE SET value_json=excluded.value_json,updated_by=excluded.updated_by,updated_at=excluded.updated_at",
                      (ctx["tenant_id"], "agent.kill_switch", value, ctx["user"]["id"], utcnow()))
            append_audit(c, ctx["tenant_id"], ctx["user"]["id"], "user", "agent.kill_switch.changed", "setting", "agent.kill_switch", {"enabled": bool(enabled)})
        return {"kill_switch": bool(enabled)}

    # ---------- audit / reports ----------
    def audit_log(self, ctx: dict[str, Any], limit: int = 100) -> dict[str, Any]:
        self.require(ctx, "audit.read")
        limit = max(1, min(500, limit))
        with self.db.connection() as c:
            rows = [dict(r) for r in c.execute("SELECT * FROM audit_events WHERE tenant_id=? ORDER BY seq DESC LIMIT ?", (ctx["tenant_id"], limit))]
            for r in rows: r["payload"] = json.loads(r.pop("payload_json"))
            check = verify_audit(c, ctx["tenant_id"])
        return {"items": rows, "verification": check}

    # ---------- utility ----------
    @staticmethod
    def clean_text(p: dict[str, Any], key: str, max_len: int) -> str:
        value = str(p.get(key, "")).strip()
        if not value or len(value) > max_len: raise AppError(422, "validation", f"{key} is required and must be at most {max_len} characters.")
        return value

    @staticmethod
    def priority(value: Any) -> int:
        try: number = int(value)
        except (ValueError, TypeError): raise AppError(422, "invalid_priority", "priority must be an integer from 1 (urgent) to 4 (low).")
        if number not in (1, 2, 3, 4): raise AppError(422, "invalid_priority", "priority must be 1, 2, 3, or 4.")
        return number

    @staticmethod
    def next_number(conn: sqlite3.Connection, tenant_id: str, prefix: str) -> str:
        key = f"sequence:{prefix}"
        row = conn.execute("SELECT value_json FROM settings WHERE tenant_id=? AND key=?", (tenant_id, key)).fetchone()
        value = int(json.loads(row["value_json"]) if row else 0) + 1
        conn.execute("INSERT INTO settings(tenant_id,key,value_json,updated_at) VALUES(?,?,?,?) ON CONFLICT(tenant_id,key) DO UPDATE SET value_json=excluded.value_json,updated_at=excluded.updated_at",
                     (tenant_id, key, canonical(value), utcnow()))
        return f"{prefix}-{value:05d}"
