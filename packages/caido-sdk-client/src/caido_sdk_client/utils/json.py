"""JSON value type."""

from __future__ import annotations

type Json = str | int | float | bool | list[Json] | dict[str, Json]
"""Any valid JSON value. Null is not supported."""
