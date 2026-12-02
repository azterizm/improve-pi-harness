#!/usr/bin/env python3
"""Start a separate LiteLLM debug proxy using an existing OCI proxy launcher."""
import os
from pathlib import Path

source_path = Path(
    os.environ.get("OCI_LITELLM_LAUNCHER")
    or (Path.home() / ".pi/agent/oci-litellm/run-proxy.py")
)
port = os.environ.get("DEBUG_PROXY_PORT", "4100")
source = source_path.read_text(encoding="utf-8")
old = '"--port", "4000"],'
new = f'"--port", "{port}"],'
if source.count(old) != 1:
    raise SystemExit("Expected one port argument in the existing proxy launcher")

exec(compile(source.replace(old, new, 1), str(source_path), "exec"), {
    "__name__": "__main__",
    "__file__": str(source_path),
})
