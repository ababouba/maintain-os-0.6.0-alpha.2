from __future__ import annotations

import argparse
import getpass
import logging
import os
from pathlib import Path

from .core import Platform
from .db import Database
from .http import serve


def _is_loopback(host: str) -> bool:
    return host.lower() in ("127.0.0.1", "::1", "localhost")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Maintain OS local SQLite runtime")
    parser.add_argument("--db", default=os.getenv("MAINTAIN_DB", "./data/maintain-os.sqlite3"), help="SQLite database file path")
    parser.add_argument("--host", default=os.getenv("MAINTAIN_HOST", "127.0.0.1"), help="Bind address (default: loopback only)")
    parser.add_argument("--port", type=int, default=int(os.getenv("MAINTAIN_PORT", "8000")), help="HTTP port")
    parser.add_argument("--no-demo", action="store_true", help="Disable passwordless local demo login and use provisioned local passwords")
    parser.add_argument("--set-password", metavar="USERNAME", help="Set/reset a local user's password interactively, then exit")
    parser.add_argument("--check", action="store_true", help="Initialize/check the database and exit")
    parser.add_argument("--backup", help="Create a consistent, integrity-checked SQLite backup at the given path and exit")
    args = parser.parse_args()
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s %(message)s")

    db = Database(Path(args.db))
    demo_mode = not args.no_demo and os.getenv("MAINTAIN_DEMO_MODE", "true").lower() == "true"
    platform = Platform(db, demo_mode=demo_mode)

    if args.set_password:
        password = getpass.getpass(f"New password for {args.set_password}: ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            raise SystemExit("Passwords do not match; no change was made.")
        try:
            result = platform.set_local_password(args.set_password, password)
        except Exception as exc:
            raise SystemExit(str(exc)) from exc
        print(f"Password updated for {result['username']}; active sessions revoked.")
        return

    if demo_mode and not _is_loopback(args.host) and os.getenv("MAINTAIN_ALLOW_INSECURE_DEMO_BIND", "false").lower() != "true":
        parser.error("Passwordless demo mode must bind to loopback. Set MAINTAIN_ALLOW_INSECURE_DEMO_BIND=true only for an isolated, trusted test network.")

    cookie_secure_env = os.getenv("MAINTAIN_COOKIE_SECURE")
    cookie_secure = (not demo_mode) if not cookie_secure_env or not cookie_secure_env.strip() else cookie_secure_env.lower() == "true"
    if not cookie_secure and not _is_loopback(args.host):
        parser.error("Insecure session cookies are allowed only on loopback. Use HTTPS with MAINTAIN_COOKIE_SECURE=true for remote access.")

    if args.check:
        with db.connection() as conn:
            tenant_count = conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0]
            foreign_keys = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            schema_version = conn.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0]
            integrity_result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity_result != "ok":
            raise SystemExit(f"SQLite integrity check failed: {integrity_result}")
        print(f"OK: SQLite ready; schema={schema_version}; integrity={integrity_result}; tenants={tenant_count}; foreign_keys={foreign_keys}; demo_mode={platform.demo_mode}")
        return
    if args.backup:
        import json
        print(json.dumps(db.backup_to(args.backup), ensure_ascii=False, indent=2))
        return
    serve(platform, args.host, args.port, cookie_secure=cookie_secure)


if __name__ == "__main__":
    main()
