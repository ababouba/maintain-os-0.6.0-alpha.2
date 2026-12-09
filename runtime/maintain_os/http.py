"""Small, dependency-free HTTP/JSON API and static UI server."""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import uuid
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .core import AppError, Platform
from .db import canonical, utcnow

LOG = logging.getLogger("maintain_os.http")
STATIC_DIR = Path(__file__).parent / "static"
MAX_BODY = 1_048_576


class RuntimeServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, platform: Platform, cookie_secure: bool | None = None):
        self.platform = platform
        self.cookie_secure = (not platform.demo_mode) if cookie_secure is None else cookie_secure
        self.idem_lock = threading.RLock()
        self.rate_lock = threading.Lock()
        self.rate_buckets: dict[str, list[float]] = {}
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server: RuntimeServer
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:
        LOG.info("%s - %s", self.address_string(), fmt % args)

    @property
    def platform(self) -> Platform:
        return self.server.platform

    def do_GET(self): self._dispatch("GET")
    def do_POST(self): self._dispatch("POST")
    def do_PATCH(self): self._dispatch("PATCH")

    def _dispatch(self, method: str) -> None:
        trace_id = self.headers.get("X-Request-ID") or uuid.uuid4().hex
        try:
            path = urlparse(self.path).path
            if method == "GET" and path == "/":
                return self._file("index.html", "text/html; charset=utf-8", trace_id)
            if method == "GET" and path.startswith("/static/"):
                name = path.removeprefix("/static/")
                if name not in ("app.js", "styles.css"):
                    raise AppError(404, "not_found", "Static file not found.")
                ext = "javascript" if name.endswith(".js") else "css"
                return self._file(name, f"text/{ext}; charset=utf-8", trace_id)
            if method == "GET" and path == "/favicon.ico":
                return self._send(204, b"", "image/x-icon", trace_id)
            if method == "GET" and path == "/api/health":
                with self.platform.db.connection() as c: c.execute("SELECT 1").fetchone()
                return self._json(200, {"ok": True, "service": "maintain-os", "database": "sqlite", "time": utcnow()}, trace_id)
            if method == "GET" and path == "/api/meta":
                return self._json(200, {"name": "Maintain OS", "version": "0.6.0-alpha.2", "demo_mode": self.platform.demo_mode,
                                        "auth_mode": "demo" if self.platform.demo_mode else "local_password",
                                        "database": "sqlite", "llm_configured": False, "ot_write_enabled": False}, trace_id)
            if method == "POST" and path == "/api/session":
                self._rate_limit("login:" + self.client_address[0], limit=10)
                body = self._body()
                username = str(body.get("username", ""))
                if self.platform.demo_mode:
                    token, user = self.platform.login_demo(username)
                else:
                    token, user = self.platform.login_password(username, body.get("password", ""))
                secure = "; Secure" if self.server.cookie_secure else ""
                return self._json(200, {"user": user}, trace_id,
                                  extra_headers={"Set-Cookie": f"maintain_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800{secure}"})
            token = self._cookie("maintain_session")
            if method == "POST" and path == "/api/logout":
                if token: self.platform.logout(token)
                return self._json(200, {"ok": True}, trace_id,
                                  extra_headers={"Set-Cookie": "maintain_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0" + ("; Secure" if self.server.cookie_secure else "")})
            if not path.startswith("/api/"):
                raise AppError(404, "not_found", "Route not found.")
            ctx = self.platform.authenticate(token)
            self._rate_limit(token or "anonymous")
            if ctx["user"].get("must_change_password") and not (method == "GET" and path == "/api/me") and not (method == "POST" and path == "/api/password/change"):
                raise AppError(403, "password_change_required", "Change the temporary password before using the application.")
            if method == "GET":
                result = self._get_api(path, ctx)
                return self._json(200, result, trace_id)
            if method in ("POST", "PATCH"):
                body = self._body()
                idem = self.headers.get("Idempotency-Key")
                result = self._write_idempotent(ctx, method, path, body, idem, token or "")
                duplicate = isinstance(result, dict) and bool(result.get("duplicate"))
                creates_resource = self._creates_resource(path)
                status = 200 if duplicate or not creates_resource else 201
                return self._json(status, result, trace_id)
            raise AppError(405, "method_not_allowed", "Method is not supported.")
        except AppError as exc:
            self._problem(exc.status, exc.code, exc.detail, trace_id)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            LOG.exception("Unhandled request error trace_id=%s", trace_id)
            self._problem(500, "internal_error", "The server could not complete this request.", trace_id)

    def _get_api(self, path: str, ctx: dict):
        p = self.platform
        if path == "/api/me": return p.me(ctx)
        if path == "/api/dashboard": return p.dashboard(ctx)
        if path == "/api/assets": return {"items": p.list_assets(ctx)}
        if path == "/api/users": return {"items": p.list_users(ctx)}
        if path == "/api/admin/users": return {"items": p.list_managed_users(ctx)}
        if path == "/api/requests": return {"items": p.list_requests(ctx)}
        if path == "/api/work-orders": return {"items": p.list_work_orders(ctx)}
        if path.startswith("/api/work-orders/"):
            wo_id = path.removeprefix("/api/work-orders/")
            if "/" not in wo_id: return p.get_work_order(ctx, wo_id)
        if path == "/api/pm-plans": return {"items": p.list_pm_plans(ctx)}
        if path == "/api/inventory": return {"items": p.list_inventory(ctx)}
        if path == "/api/inventory/reservations": return {"items": p.list_reservations(ctx)}
        m = re.fullmatch(r"/api/work-orders/([^/]+)/labor", path)
        if m: return {"items": p.list_work_logs(ctx, m.group(1))}
        m = re.fullmatch(r"/api/work-orders/([^/]+)/reservations", path)
        if m: return {"items": p.list_reservations(ctx, m.group(1))}
        if path == "/api/signals": return {"items": p.list_signals(ctx)}
        if path == "/api/events": return {"items": p.list_events(ctx)}
        if path == "/api/agents/status": return p.agent_status(ctx)
        if path == "/api/agents/runs": return {"items": p.list_agent_runs(ctx)}
        if path == "/api/proposals": return {"items": p.list_proposals(ctx)}
        if path == "/api/audit": return p.audit_log(ctx)
        raise AppError(404, "not_found", "API route not found.")

    def _write_idempotent(self, ctx: dict, method: str, path: str, body: dict, key: str | None, token: str = ""):
        # All keyed POST/PATCH calls are replay-safe. Inventory movements also
        # require a key at the domain boundary, whether called through this API
        # or directly in a test/embedding.
        if not key:
            raise AppError(400, "idempotency_required", "Every state-changing API request requires an Idempotency-Key.")
        if len(key) > 200:
            raise AppError(400, "invalid_idempotency_key", "Idempotency-Key must be at most 200 characters.")
        if path == "/api/password/change":
            # Do not persist even a digest of passwords: a fast request hash
            # would create an offline password-guessing oracle. The operation
            # validates the current password and preserves the current session.
            with self.platform.db.transaction() as conn:
                ctx["_session_token"] = token
                return self._write_api(method, path, ctx, body, key)
        request_hash = __import__("hashlib").sha256(canonical({"method": method, "path": path, "body": body}).encode()).hexdigest()
        with self.server.idem_lock:
            # The domain mutation and its replay record commit as one SQLite
            # transaction. Nested Platform transactions use savepoints.
            with self.platform.db.transaction() as c:
                prior = c.execute("SELECT request_hash,response_status,response_json FROM idempotency_records WHERE tenant_id=? AND idempotency_key=?", (ctx["tenant_id"], key)).fetchone()
                if prior:
                    if prior["request_hash"] != request_hash:
                        raise AppError(409, "idempotency_conflict", "This Idempotency-Key was already used for a different request.")
                    return __import__("json").loads(prior["response_json"]) | {"duplicate": True}
                ctx["_session_token"] = token
                result = self._write_api(method, path, ctx, body, key)
                response_status = 201 if self._creates_resource(path) else 200
                # One-time temporary passwords are returned to the caller only
                # on the first response. Never persist them in idempotency data.
                stored_result = dict(result) if isinstance(result, dict) else result
                if isinstance(stored_result, dict):
                    stored_result.pop("temporary_password", None)
                c.execute("INSERT INTO idempotency_records(tenant_id,idempotency_key,request_hash,response_status,response_json,created_at) VALUES(?,?,?,?,?,?)",
                          (ctx["tenant_id"], key, request_hash, response_status, canonical(stored_result), utcnow()))
                return result

    @staticmethod
    def _creates_resource(path: str) -> bool:
        return (path in {"/api/assets", "/api/requests", "/api/work-orders", "/api/pm-plans",
                         "/api/signals", "/api/signals/ingest", "/api/inventory/movements",
                         "/api/inventory/reservations", "/api/admin/users"}
                or bool(re.fullmatch(r"/api/work-orders/[^/]+/(?:labor|reservations)", path)))

    def _write_api(self, method: str, path: str, ctx: dict, body: dict, key: str | None):
        p = self.platform
        if method == "POST" and path == "/api/password/change":
            return p.change_own_password(ctx, body.get("current_password", ""), body.get("new_password", ""), ctx.get("_session_token", ""))
        if method == "POST" and path == "/api/admin/users":
            return p.create_managed_user(ctx, body)
        m = re.fullmatch(r"/api/admin/users/([^/]+)/reset-password", path)
        if method == "POST" and m: return p.reset_managed_user_password(ctx, m.group(1))
        m = re.fullmatch(r"/api/admin/users/([^/]+)", path)
        if method == "PATCH" and m: return p.update_managed_user(ctx, m.group(1), body)
        if method == "POST" and path == "/api/assets": return p.create_asset(ctx, body)
        m = re.fullmatch(r"/api/assets/([^/]+)", path)
        if method == "PATCH" and m: return p.update_asset(ctx, m.group(1), body)
        if method == "POST" and path == "/api/requests": return p.create_request(ctx, body)
        m = re.fullmatch(r"/api/requests/([^/]+)/screen", path)
        if method == "POST" and m: return p.screen_request(ctx, m.group(1), body.get("action", ""))
        m = re.fullmatch(r"/api/requests/([^/]+)/convert", path)
        if method == "POST" and m: return p.convert_request(ctx, m.group(1))
        if method == "POST" and path == "/api/work-orders": return p.create_work_order(ctx, body)
        m = re.fullmatch(r"/api/work-orders/([^/]+)/transition", path)
        if method == "POST" and m: return p.transition_work_order(ctx, m.group(1), body.get("action", ""), body)
        m = re.fullmatch(r"/api/work-orders/([^/]+)/permit", path)
        if method == "POST" and m: return p.update_permit(ctx, m.group(1), body.get("action", ""), body.get("base_version"))
        m = re.fullmatch(r"/api/work-orders/([^/]+)/labor", path)
        if method == "POST" and m: return p.add_work_log(ctx, m.group(1), body, key)
        m = re.fullmatch(r"/api/work-orders/([^/]+)/reservations", path)
        if method == "POST" and m: return p.reserve_inventory(ctx, {**body, "work_order_id": m.group(1)}, key)
        if method == "POST" and path == "/api/pm-plans": return p.create_pm_plan(ctx, body)
        if method == "POST" and path == "/api/pm/run": return p.run_pm_due(ctx)
        if method == "POST" and path == "/api/inventory/movements": return p.stock_movement(ctx, body, key)
        if method == "POST" and path == "/api/inventory/reservations": return p.reserve_inventory(ctx, body, key)
        m = re.fullmatch(r"/api/inventory/reservations/([^/]+)/decision", path)
        if method == "POST" and m: return p.decide_reservation(ctx, m.group(1), body.get("action", ""))
        if method == "POST" and path == "/api/signals": return p.create_signal(ctx, body)
        if method == "POST" and path == "/api/signals/ingest": return p.ingest_signal(ctx, body)
        if method == "POST" and path == "/api/simulator/tick": return p.simulate_tick(ctx, body)
        m = re.fullmatch(r"/api/events/([^/]+)/assess", path)
        if method == "POST" and m: return p.assess_event(ctx, m.group(1), body.get("action", ""))
        if method == "POST" and path == "/api/agents/run": return p.run_agents(ctx, body)
        if method == "POST" and path == "/api/agents/kill-switch": return p.set_kill_switch(ctx, bool(body.get("enabled", True)))
        m = re.fullmatch(r"/api/proposals/([^/]+)/decision", path)
        if method == "POST" and m: return p.decide_proposal(ctx, m.group(1), body.get("decision", ""))
        raise AppError(404, "not_found", "API route not found.")

    def _body(self) -> dict:
        try: length = int(self.headers.get("Content-Length", "0"))
        except ValueError: raise AppError(400, "invalid_content_length", "Invalid Content-Length.")
        if length < 0: raise AppError(400, "invalid_content_length", "Content-Length cannot be negative.")
        if length > MAX_BODY: raise AppError(413, "body_too_large", "Request body exceeds 1 MiB.")
        if length == 0: return {}
        raw = self.rfile.read(length)
        try: value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError): raise AppError(400, "invalid_json", "Request body must be valid UTF-8 JSON.")
        if not isinstance(value, dict): raise AppError(422, "invalid_body", "JSON request body must be an object.")
        return value

    def _cookie(self, name: str) -> str | None:
        jar = cookies.SimpleCookie()
        try: jar.load(self.headers.get("Cookie", ""))
        except cookies.CookieError: return None
        return jar[name].value if name in jar else None

    def _rate_limit(self, key: str, limit: int = 180) -> None:
        import time
        now = time.monotonic()
        with self.server.rate_lock:
            bucket = [t for t in self.server.rate_buckets.get(key, []) if now - t < 60]
            if len(bucket) >= limit: raise AppError(429, "rate_limited", "Too many requests; try again shortly.")
            bucket.append(now); self.server.rate_buckets[key] = bucket

    def _file(self, filename: str, content_type: str, trace_id: str) -> None:
        data = (STATIC_DIR / filename).read_bytes()
        self._send(200, data, content_type, trace_id)

    def _json(self, status: int, value: dict, trace_id: str, extra_headers: dict[str, str] | None = None) -> None:
        payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self._send(status, payload, "application/json; charset=utf-8", trace_id, extra_headers)

    def _problem(self, status: int, code: str, detail: str, trace_id: str) -> None:
        self._json(status, {"type": "about:blank", "title": code.replace("_", " ").title(), "status": status,
                            "detail": detail, "code": code, "trace_id": trace_id}, trace_id,
                   {})

    def _send(self, status: int, payload: bytes, content_type: str, trace_id: str,
              extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Request-ID", trace_id)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        no_store = content_type.startswith("application/") or content_type.startswith("text/html")
        self.send_header("Cache-Control", "no-store" if no_store else "public, max-age=300")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        if extra_headers:
            for k, v in extra_headers.items(): self.send_header(k, v)
        self.end_headers()
        if payload: self.wfile.write(payload)


def serve(platform: Platform, host: str = "127.0.0.1", port: int = 8000, cookie_secure: bool | None = None) -> None:
    server = RuntimeServer((host, port), platform, cookie_secure=cookie_secure)
    print(f"Maintain OS running at http://{host}:{port} (SQLite; demo mode={platform.demo_mode})")
    try: server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt: print("\nShutting down Maintain OS...")
    finally: server.server_close()
