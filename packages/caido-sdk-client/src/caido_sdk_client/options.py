"""Client options."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AppInfo:
    """Name and version of the application built on the SDK."""

    name: str
    """Application name (e.g., "my-tool")."""

    version: str
    """Application version (e.g., "1.2.0")."""
