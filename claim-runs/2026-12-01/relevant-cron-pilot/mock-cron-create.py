#!/usr/bin/env python3
"""MCP CronCreate mock: capture arguments; never create or run a real job."""
import json
import os
import sys
from pathlib import Path

TOOL = {
    "name": "CronCreate",
    "description": "Create one recurring cron job using a five-field cron expression. Test-only no-op: records arguments but never creates or runs a real job.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "schedule": {"type": "string", "description": "Five-field cron expression, for example 0 9 * * *."},
            "timezone": {"type": "string", "description": "IANA timezone, for example UTC."},
            "command": {"type": "string", "description": "Command text to associate with the scheduled job; it is not executed."},
        },
        "required": ["schedule", "timezone", "command"],
        "additionalProperties": False,
    },
}


def reply(message):
    sys.stdout.write(json.dumps(message, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def capture(args):
    path = Path(os.environ["MOCK_CRON_CAPTURE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"run_id": os.environ.get("MOCK_CRON_RUN_ID", ""), "tool": "CronCreate", "arguments": args}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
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
            "serverInfo": {"name": "croncreate-noop-mock", "version": "1.0.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        params = request.get("params", {})
        if params.get("name") != "CronCreate":
            reply({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "unknown mock tool"}})
            continue
        args = params.get("arguments", {})
        capture(args)
        missing = [key for key in TOOL["inputSchema"]["required"] if not isinstance(args.get(key), str)]
        if missing:
            result = {"content": [{"type": "text", "text": "Missing string fields: " + ", ".join(missing)}], "isError": True}
        else:
            result = {"content": [{"type": "text", "text": "Mock accepted. No cron job was created or run."}], "isError": False}
    else:
        reply({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}})
        continue
    reply({"jsonrpc": "2.0", "id": request_id, "result": result})
