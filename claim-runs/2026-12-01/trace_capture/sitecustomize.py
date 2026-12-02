"""Capture redacted OCI HTTP request and response bodies for audit runs."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlparse

import httpx

TRACE_FILE = os.environ.get("OCI_TRACE_FILE")
PATH_RE = re.compile(r"/(?:Users|private|opt|tmp)/[^\s'\"<>),;]+")
OCID_RE = re.compile(r"ocid1\.[A-Za-z0-9._-]+")


def redact_text(value: str) -> str:
    value = PATH_RE.sub("<REDACTED_PATH>", value)
    return OCID_RE.sub("<REDACTED_OCID>", value)


def safe_headers(headers, allowed: set[str]) -> dict[str, str]:
    return {key.lower(): value for key, value in headers.items() if key.lower() in allowed}


def append_trace(item: dict) -> None:
    if not TRACE_FILE:
        return
    path = Path(TRACE_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
    path.chmod(0o600)


def request_entry(response, handler: str) -> dict:
    request = response.request
    raw = request.content
    return {
        "handler": handler,
        "method": request.method,
        "url": str(request.url),
        "request_headers": safe_headers(
            request.headers,
            {"content-type", "user-agent", "date", "host", "content-length", "x-content-sha256"},
        ),
        "request_body_redacted": redact_text(raw.decode("utf-8", errors="replace")),
        "request_body_sha256": hashlib.sha256(raw).hexdigest(),
        "request_body_bytes": len(raw),
        "response_status": response.status_code,
        "response_headers": safe_headers(
            response.headers,
            {"content-type", "content-encoding", "date", "content-length", "opc-request-id"},
        ),
    }


def finish(entry: dict, raw: bytes, complete: bool) -> None:
    headers = entry.pop("response_headers")
    encoding = headers.get("content-encoding", "").lower()
    try:
        decoded = gzip.decompress(raw) if encoding == "gzip" else raw
        body = decoded.decode("utf-8")
    except (OSError, EOFError, UnicodeDecodeError):
        decoded = b""
        body = "<UNDECODABLE_RESPONSE_BODY>"
    entry["response"] = {
        "status": entry.pop("response_status"),
        "headers": headers,
        "raw_body_redacted": redact_text(body),
        "wire_body_sha256": hashlib.sha256(raw).hexdigest(),
        "wire_body_bytes": len(raw),
        "decoded_body_bytes": len(decoded),
        "complete": complete,
    }
    append_trace(entry)


class CaptureAsyncStream(httpx.AsyncByteStream):
    def __init__(self, stream, entry: dict):
        self.stream = stream
        self.entry = entry
        self.chunks: list[bytes] = []
        self.complete = False

    async def __aiter__(self):
        try:
            async for chunk in self.stream:
                self.chunks.append(chunk)
                yield chunk
            self.complete = True
        finally:
            finish(self.entry, b"".join(self.chunks), self.complete)

    async def aclose(self) -> None:
        await self.stream.aclose()


class CaptureSyncStream(httpx.SyncByteStream):
    def __init__(self, stream, entry: dict):
        self.stream = stream
        self.entry = entry
        self.chunks: list[bytes] = []
        self.complete = False

    def __iter__(self):
        try:
            for chunk in self.stream:
                self.chunks.append(chunk)
                yield chunk
            self.complete = True
        finally:
            finish(self.entry, b"".join(self.chunks), self.complete)

    def close(self) -> None:
        self.stream.close()


def is_oci_url(url: str) -> bool:
    host = urlparse(str(url)).hostname or ""
    return "inference.generativeai." in host and ".oci." in host


_original_async_send = httpx.AsyncClient.send
_original_sync_send = httpx.Client.send


async def _capturing_async_send(self, request, *args, **kwargs):
    response = await _original_async_send(self, request, *args, **kwargs)
    if is_oci_url(request.url):
        response.stream = CaptureAsyncStream(response.stream, request_entry(response, "async"))
    return response


def _capturing_sync_send(self, request, *args, **kwargs):
    response = _original_sync_send(self, request, *args, **kwargs)
    if is_oci_url(request.url):
        entry = request_entry(response, "sync")
        if kwargs.get("stream", False):
            response.stream = CaptureSyncStream(response.stream, entry)
        else:
            finish(entry, response.content, True)
    return response


httpx.AsyncClient.send = _capturing_async_send
httpx.Client.send = _capturing_sync_send

if TRACE_FILE:
    marker = Path(TRACE_FILE + ".loaded")
    marker.write_text("capture hooks loaded\n", encoding="utf-8")
    marker.chmod(0o600)
