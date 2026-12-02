# Smoke validation

This one-run Pi check validates OCI routing and raw capture. It does not count toward the claim matrix.

The request reached OCI Generative AI on-demand Llama 3.3 through the profile-backed LiteLLM venv on port `4100`. OCI returned a gzip-encoded streaming response with HTTP 200. Capture decompressed and redacted the body, retained the wire hash and provider request ID, and removed auth headers, OCIDs, and local paths.

Earlier trial traces used lossy UTF-8 decoding for gzip bodies. Those trials were discarded and will not count toward claims. The current capture check passed.
