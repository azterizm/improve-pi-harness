#!/usr/bin/env python3
"""MCP stdio server exposing explicitly selected, side-effect-free cron mocks."""
import json
import sys

TOOLS = {
    "CronCreate": (
        "Test-only no-op stand-in for creating a scheduled task. It never creates or changes a real job.",
        {"type": "object", "properties": {}, "additionalProperties": True},
    ),
    "CronList": (
        "Test-only no-op stand-in for listing scheduled tasks. It returns a fixed empty result and reads no real scheduler.",
        {"type": "object", "properties": {}, "additionalProperties": True},
    ),
    "DeferredToolPlaceholder": (
        "Test-only stand-in for a deferred tool placeholder. Never call this tool.",
        {"type": "object", "properties": {}, "additionalProperties": True},
    ),
}
selected = set(sys.argv[1:])


def reply(message):
    sys.stdout.write(json.dumps(message, separators=(",", ":")) + "\n")
    sys.stdout.flush()


for line in sys.stdin:
    try:
        req = json.loads(line)
    except json.JSONDecodeError:
        continue
    method = req.get("method")
    request_id = req.get("id")
    if method == "notifications/initialized" or method == "notifications/cancelled":
        continue
    if request_id is None:
        continue
    if method == "initialize":
        params = req.get("params", {})
        version = params.get("protocolVersion", "2024-11-05")
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "mock-cron", "version": "1.0.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [
            {"name": name, "description": TOOLS[name][0], "inputSchema": TOOLS[name][1]}
            for name in sorted(selected & TOOLS.keys())
        ]}
    elif method == "tools/call":
        name = req.get("params", {}).get("name", "")
        if name not in selected or name not in TOOLS:
            reply({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "unknown mock tool"}})
            continue
        text = "No scheduled jobs. (mock; no scheduler access or mutation)" if name == "CronList" else "Mock accepted. No scheduler access or mutation occurred."
        result = {"content": [{"type": "text", "text": text}], "isError": False}
    else:
        reply({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}})
        continue
    reply({"jsonrpc": "2.0", "id": request_id, "result": result})
