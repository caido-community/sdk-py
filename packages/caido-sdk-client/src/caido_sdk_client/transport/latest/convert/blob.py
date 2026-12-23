"""Blob encoding/decoding for raw request/response bodies."""

from __future__ import annotations

import base64


def decode_blob(raw: str | None) -> bytes | None:
    """Decode a base64-encoded raw string to bytes. Returns None if raw is None."""
    if raw is None:
        return None
    return base64.b64decode(raw)


def encode_blob(data: str | bytes) -> str:
    """Encode a string as UTF-8, or bytes as they are, to base64."""
    bytes_ = data.encode() if isinstance(data, str) else data
    return base64.b64encode(bytes_).decode()
