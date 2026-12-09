#!/usr/bin/env python3
"""Parse and sanity-check repository OpenAPI, MCP and JSON Schema contracts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    import yaml
except ImportError:
    print("contract-check: PyYAML is required (pip install pyyaml)", file=sys.stderr)
    raise SystemExit(2)

errors: list[str] = []
parsed = 0
for path in sorted((ROOT / "contracts").rglob("*")):
    if not path.is_file() or path.suffix.lower() not in {".yaml", ".yml", ".json"}:
        continue
    try:
        if path.suffix.lower() == ".json":
            json.loads(path.read_text(encoding="utf-8"))
        else:
            value = yaml.safe_load(path.read_text(encoding="utf-8"))
            if value is None:
                raise ValueError("empty YAML document")
        parsed += 1
    except Exception as exc:  # report every malformed contract in one pass
        errors.append(f"{path.relative_to(ROOT)}: {exc}")

openapi_path = ROOT / "contracts/openapi/openapi.yaml"
try:
    openapi = yaml.safe_load(openapi_path.read_text(encoding="utf-8"))
    if not str(openapi.get("openapi", "")).startswith("3.1"):
        errors.append("contracts/openapi/openapi.yaml: expected OpenAPI 3.1.x")
    paths = openapi.get("paths", {})
    for path in ("/assets", "/work-orders", "/signals", "/condition-events", "/proposals", "/users", "/users/{userId}", "/users/{userId}/password-reset", "/me/password"):
        if path not in paths:
            errors.append(f"contracts/openapi/openapi.yaml: missing core path {path}")
    # The maintained product ships one browser client, not a device sync protocol.
    for path in paths:
        if path.startswith("/sync/"):
            errors.append(f"contracts/openapi/openapi.yaml: retired device-sync path remains: {path}")
    schemas = openapi.get("components", {}).get("schemas", {})
    retired_schemas = {"SyncCommand", "SyncPushRequest", "SyncPushResponse"}
    for name in sorted(retired_schemas.intersection(schemas)):
        errors.append(f"contracts/openapi/openapi.yaml: retired device-sync schema remains: {name}")
except Exception as exc:
    errors.append(f"contracts/openapi/openapi.yaml: cannot inspect OpenAPI document: {exc}")

try:
    tools_doc = yaml.safe_load((ROOT / "contracts/mcp/tools.yaml").read_text(encoding="utf-8"))
    seen: set[str] = set()
    for tool in tools_doc.get("tools", []):
        tool_id = tool.get("id")
        if not tool_id or tool_id in seen:
            errors.append(f"contracts/mcp/tools.yaml: missing or duplicate tool id {tool_id!r}")
        seen.add(tool_id)
        if tool.get("risk_class") not in {"R0", "R1", "R2", "R3", "R4"}:
            errors.append(f"contracts/mcp/tools.yaml: invalid risk class for {tool_id}")
except Exception as exc:
    errors.append(f"contracts/mcp/tools.yaml: cannot inspect tool registry: {exc}")

try:
    import jsonschema

    schema = json.loads((ROOT / "contracts/jsonschema/agent-card.schema.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    for card_path in sorted((ROOT / "agents/cards").glob("*.yaml")):
        card = yaml.safe_load(card_path.read_text(encoding="utf-8"))
        for issue in validator.iter_errors(card):
            errors.append(f"{card_path.relative_to(ROOT)}: {issue.message}")
except ImportError:
    print("contract-check: jsonschema not installed; agent-card validation skipped")
except Exception as exc:
    errors.append(f"agent-card schema validation: {exc}")

if errors:
    for error in errors:
        print(f"ERROR {error}")
    print(f"contract-check: {len(errors)} error(s); parsed {parsed} contract files")
    raise SystemExit(1)

print(f"contract-check: OK — parsed {parsed} YAML/JSON contract files; OpenAPI core paths and agent tool IDs checked")
