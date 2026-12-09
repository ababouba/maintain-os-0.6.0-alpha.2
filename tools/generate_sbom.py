#!/usr/bin/env python3
"""Generate a small CycloneDX SBOM for the stdlib-only local runtime profile.

This intentionally does not claim to inventory the optional legacy apps/web
Node dependency tree. Generate that separately from its lockfile before a
release that distributes the legacy web application.
"""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.6.0-alpha.2"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="sbom/maintain-os-runtime.cdx.json")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "component": {
                "type": "application",
                "name": "agentic-cmms-maintain-os-local-runtime",
                "version": VERSION,
                "licenses": [{"license": {"id": "Apache-2.0"}}],
                "purl": f"pkg:generic/agentic-cmms-maintain-os-local-runtime@{VERSION}",
                "description": "Python standard-library HTTP runtime using the SQLite library bundled with Python.",
            },
            "properties": [
                {"name": "maintain-os:profile", "value": "local-sqlite"},
                {"name": "maintain-os:third-party-python-dependencies", "value": "none"},
                {"name": "maintain-os:legacy-web-dependencies-included", "value": "false"},
            ],
        },
        "components": [],
    }
    output.write_text(json.dumps(bom, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SBOM written: {output.relative_to(ROOT)} (local runtime profile only)")


if __name__ == "__main__":
    main()
