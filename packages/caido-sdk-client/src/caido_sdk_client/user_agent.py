"""Build the User-Agent header sent to the Caido instance."""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.metadata import version as package_version
from typing import Protocol

from caido_sdk_client.options import AppInfo

SDK_NAME = "caido-sdk-client"
MAX_TOKEN_LENGTH = 64


class RuntimeImplementation(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def version(self) -> tuple[object, ...]: ...


@dataclass(frozen=True, slots=True)
class Product:
    name: str
    version: str | None = None


@dataclass(frozen=True, slots=True)
class _AgentSignal:
    name: str
    variables: tuple[str, ...]
    requires_non_interactive: bool


_AGENT_SIGNALS: tuple[_AgentSignal, ...] = (
    _AgentSignal(
        name="claude-code",
        variables=("CLAUDE_CODE_CHILD_SESSION",),
        requires_non_interactive=False,
    ),
    _AgentSignal(
        name="claude-code",
        variables=("CLAUDECODE",),
        requires_non_interactive=True,
    ),
    _AgentSignal(
        name="codex",
        variables=("CODEX_THREAD_ID", "CODEX_CI", "CODEX_SANDBOX"),
        requires_non_interactive=False,
    ),
    _AgentSignal(
        name="gemini-cli",
        variables=("GEMINI_CLI",),
        requires_non_interactive=False,
    ),
    _AgentSignal(
        name="cursor",
        variables=("CURSOR_AGENT",),
        requires_non_interactive=False,
    ),
    _AgentSignal(
        name="cursor",
        variables=("CURSOR_TRACE_ID",),
        requires_non_interactive=True,
    ),
    _AgentSignal(
        name="opencode",
        variables=("OPENCODE", "OPENCODE_CLIENT"),
        requires_non_interactive=False,
    ),
    _AgentSignal(
        name="augment",
        variables=("AUGMENT_AGENT",),
        requires_non_interactive=False,
    ),
    _AgentSignal(
        name="antigravity",
        variables=("ANTIGRAVITY_AGENT",),
        requires_non_interactive=False,
    ),
)

_UNNAMED_AGENT_VALUES = frozenset({"1", "true"})
_DISABLED_AGENT_VALUES = frozenset({"0", "false"})

_DISALLOWED_TOKEN_CHARACTERS = re.compile(r"[^A-Za-z0-9._-]+")


def _sanitize_token(value: str) -> str | None:
    token = _DISALLOWED_TOKEN_CHARACTERS.sub("-", value.strip()).strip("-")
    token = token[:MAX_TOKEN_LENGTH]
    return token if len(token) > 0 else None


def _is_set(value: str | None) -> bool:
    return (
        value is not None
        and len(value.strip()) > 0
        and value.strip().lower() not in _DISABLED_AGENT_VALUES
    )


def _read_named_agent(value: str | None) -> str | None:
    if value is None or not _is_set(value):
        return None
    if value.strip().lower() in _UNNAMED_AGENT_VALUES:
        return "unknown"
    return _sanitize_token(value)


def _matches_signal(
    signal: _AgentSignal,
    env: Mapping[str, str],
    is_interactive: bool,
) -> bool:
    if signal.requires_non_interactive and is_interactive:
        return False
    return any(_is_set(env.get(variable)) for variable in signal.variables)


def detect_agent(env: Mapping[str, str], is_interactive: bool) -> str | None:
    explicit_agent = _read_named_agent(env.get("AI_AGENT"))
    if explicit_agent is not None:
        return explicit_agent

    signal = next(
        (
            candidate
            for candidate in _AGENT_SIGNALS
            if _matches_signal(candidate, env, is_interactive)
        ),
        None,
    )
    if signal is not None:
        return signal.name

    return _read_named_agent(env.get("AGENT"))


def detect_runtime(implementation: RuntimeImplementation | None) -> Product | None:
    if implementation is None:
        return None
    return Product(
        name=implementation.name,
        version=".".join(str(part) for part in implementation.version[:3]),
    )


def _format_product(product: Product) -> str | None:
    name = _sanitize_token(product.name)
    if name is None:
        return None
    version = _sanitize_token(product.version) if product.version is not None else None
    return f"{name}/{version}" if version is not None else name


def format_user_agent(
    *,
    runtime: Product,
    app: AppInfo | None = None,
    agent: str | None = None,
) -> str:
    products: list[Product] = [
        *([Product(name=app.name, version=app.version)] if app is not None else []),
        Product(name=SDK_NAME, version=package_version(SDK_NAME)),
        runtime,
        *([Product(name="agent", version=agent)] if agent is not None else []),
    ]
    formatted = (_format_product(product) for product in products)
    return " ".join(product for product in formatted if product is not None)


def build_user_agent(app: AppInfo | None = None) -> str | None:
    runtime = detect_runtime(sys.implementation)
    if runtime is None:
        return None

    is_interactive = sys.stdout is not None and sys.stdout.isatty()
    agent = detect_agent(os.environ, is_interactive)

    return format_user_agent(app=app, runtime=runtime, agent=agent)
