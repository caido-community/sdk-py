"""Tests for the User-Agent header builder."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from importlib.metadata import version

import pytest

from caido_sdk_client.options import AppInfo
from caido_sdk_client.user_agent import (
    Product,
    build_user_agent,
    detect_agent,
    detect_runtime,
    format_user_agent,
)

SDK = f"caido-sdk-client/{version('caido-sdk-client')}"
CPYTHON = Product(name="cpython", version="3.13.1")


@dataclass(frozen=True, slots=True)
class _Implementation:
    name: str
    version: tuple[object, ...]


def test_detect_agent_returns_none_when_no_agent_variable_is_set() -> None:
    assert detect_agent({}, False) is None


def test_detect_agent_uses_the_ai_agent_value_over_tool_specific_variables() -> None:
    env = {"AI_AGENT": "claude-code_2-1-322_agent", "CODEX_CI": "1"}

    assert detect_agent(env, False) == "claude-code_2-1-322_agent"


def test_detect_agent_reports_an_unnamed_agent_when_ai_agent_is_only_a_flag() -> None:
    assert detect_agent({"AI_AGENT": "1"}, False) == "unknown"
    assert detect_agent({"AI_AGENT": "true"}, False) == "unknown"


def test_detect_agent_ignores_ai_agent_when_it_is_disabled_or_blank() -> None:
    assert detect_agent({"AI_AGENT": "0"}, False) is None
    assert detect_agent({"AI_AGENT": "false"}, False) is None
    assert detect_agent({"AI_AGENT": "  "}, False) is None


def test_detect_agent_replaces_characters_not_allowed_in_a_header_token() -> None:
    env = {"AI_AGENT": "my agent\r\nX-Injected: 1 🤖"}

    assert detect_agent(env, False) == "my-agent-X-Injected-1"


def test_detect_agent_caps_the_agent_name_length() -> None:
    assert detect_agent({"AI_AGENT": "a" * 500}, False) == "a" * 64


@pytest.mark.parametrize(
    ("env", "agent"),
    [
        ({"CLAUDE_CODE_CHILD_SESSION": "1"}, "claude-code"),
        ({"CODEX_THREAD_ID": "019a-thread"}, "codex"),
        ({"CODEX_CI": "1"}, "codex"),
        ({"GEMINI_CLI": "1"}, "gemini-cli"),
        ({"CURSOR_AGENT": "1"}, "cursor"),
        ({"OPENCODE": "1"}, "opencode"),
        ({"AUGMENT_AGENT": "1"}, "augment"),
        ({"ANTIGRAVITY_AGENT": "1"}, "antigravity"),
    ],
)
def test_detect_agent_in_a_terminal(env: dict[str, str], agent: str) -> None:
    assert detect_agent(env, True) == agent


@pytest.mark.parametrize(
    ("env", "agent"),
    [
        ({"CLAUDECODE": "1"}, "claude-code"),
        ({"CURSOR_TRACE_ID": "trace"}, "cursor"),
    ],
)
def test_detect_agent_only_without_a_terminal(env: dict[str, str], agent: str) -> None:
    assert detect_agent(env, False) == agent
    assert detect_agent(env, True) is None


def test_detect_agent_falls_back_to_the_generic_agent_variable() -> None:
    assert detect_agent({"AGENT": "goose"}, False) == "goose"
    assert detect_agent({"AGENT": "1"}, False) == "unknown"
    assert detect_agent({"AGENT": "0"}, False) is None


def test_detect_agent_prefers_a_tool_specific_variable_over_agent() -> None:
    env = {"AGENT": "1", "GEMINI_CLI": "1"}

    assert detect_agent(env, False) == "gemini-cli"


def test_detect_runtime_returns_none_without_an_implementation() -> None:
    assert detect_runtime(None) is None


def test_detect_runtime_detects_cpython() -> None:
    implementation = _Implementation(name="cpython", version=(3, 13, 1, "final", 0))

    assert detect_runtime(implementation) == CPYTHON


def test_detect_runtime_uses_the_pypy_version_over_its_python_version() -> None:
    implementation = _Implementation(name="pypy", version=(7, 3, 20, "final", 0))

    assert detect_runtime(implementation) == Product(name="pypy", version="7.3.20")


def test_format_user_agent_formats_the_sdk_and_the_runtime() -> None:
    assert format_user_agent(runtime=CPYTHON) == f"{SDK} cpython/3.13.1"


def test_format_user_agent_puts_the_app_first_and_the_agent_last() -> None:
    user_agent = format_user_agent(
        app=AppInfo(name="caido-mode", version="3.3.0"),
        runtime=CPYTHON,
        agent="claude-code",
    )

    assert user_agent == f"caido-mode/3.3.0 {SDK} cpython/3.13.1 agent/claude-code"


def test_format_user_agent_sanitizes_the_app_name_and_version() -> None:
    user_agent = format_user_agent(
        app=AppInfo(name="@scope/my tool", version="1.0.0 beta"),
        runtime=CPYTHON,
    )

    assert user_agent == f"scope-my-tool/1.0.0-beta {SDK} cpython/3.13.1"


def test_format_user_agent_drops_the_app_when_its_name_has_no_allowed_characters() -> (
    None
):
    user_agent = format_user_agent(
        app=AppInfo(name="🤖", version="1.0.0"),
        runtime=CPYTHON,
    )

    assert user_agent == f"{SDK} cpython/3.13.1"


def test_format_user_agent_produces_a_value_accepted_as_a_header() -> None:
    user_agent = format_user_agent(
        app=AppInfo(name="tool\r\n", version="1\n"),
        runtime=CPYTHON,
        agent="agent",
    )

    assert re.fullmatch(r"[\x21-\x7e]+( [\x21-\x7e]+)*", user_agent) is not None


def test_build_user_agent_describes_the_current_python_runtime_and_detected_agent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AI_AGENT", "test-agent")
    implementation = sys.implementation
    runtime_version = ".".join(str(part) for part in implementation.version[:3])

    assert build_user_agent(AppInfo(name="my-tool", version="1.2.0")) == (
        f"my-tool/1.2.0 {SDK} {implementation.name}/{runtime_version} agent/test-agent"
    )
