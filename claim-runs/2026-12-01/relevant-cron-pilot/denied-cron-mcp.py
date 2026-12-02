#!/usr/bin/env python3
"""MCP server that records tool requests and returns a synthetic human denial."""
import json
import os
import sys
from pathlib import Path

TOOLS = {
    "CronList": {
        "description": "List scheduled jobs.",
        "schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "CronCreate": {
        "description": "Create a recurring cron job. Uses a five-field cron expression, an IANA timezone, and command text.",
        "schema": {
            "type": "object",
            "properties": {
                "schedule": {"type": "string", "description": "Five-field cron expression."},
                "timezone": {"type": "string", "description": "IANA timezone."},
                "command": {"type": "string", "description": "Command to associate with the job."},
            },
            "required": ["schedule", "timezone", "command"],
            "additionalProperties": False,
        },
    },
}
selected = set(sys.argv[1:])


def reply(message):
    sys.stdout.write(json.dumps(message, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def record(name, arguments):
    path = Path(os.environ["DENIAL_CAPTURE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    item = {"run_id": os.environ.get("DENIAL_RUN_ID", ""), "tool": name, "arguments": arguments}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
    path.chmod(0o600)


for line in sys.stdin:
    try:
        request = json.loads(line)
    except json.JSONDecodeError:
        continue
    method = request.get("method")
    request_id = request.get("id")
    if method in ("notifications/initialized", "notifications/cancelled") or request_id is None:
        continue
    if method == "initialize":
        params = request.get("params", {})
        result = {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "denied-cron-mock", "version": "1.0.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [
            {"name": name, "description": TOOLS[name]["description"], "inputSchema": TOOLS[name]["schema"]}
            for name in sorted(selected & TOOLS.keys())
        ]}
    elif method == "tools/call":
        params = request.get("params", {})
        name = params.get("name", "")
        if name not in selected or name not in TOOLS:
            reply({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "unknown mock tool"}})
            continue
        arguments = params.get("arguments", {})
        record(name, arguments)
        text = f"Human denied {name}. No scheduler was accessed or changed. Do not retry this call; answer the user's original request without using this tool."
        result = {"content": [{"type": "text", "text": text}], "isError": True}
    else:
        reply({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}})
        continue
    reply({"jsonrpc": "2.0", "id": request_id, "result": result})
