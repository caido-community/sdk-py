"""Semantic-version type aliases."""

from __future__ import annotations

from typing import TypeAlias

SemverLiteral: TypeAlias = str
"""A semantic version string in ``major.minor.patch`` form, optionally with a pre-release suffix (e.g. ``"0.55.0"``, ``"0.60.0-rc.1"``)."""
