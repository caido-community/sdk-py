"""Tests for AuthManager request headers."""

from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator

import pytest_asyncio

from caido_sdk_client.auth.manager import AuthManager
from caido_sdk_client.auth.types import PATAuthOptions
from caido_sdk_client.testing.server import (
    silent_logger,
    start_test_server,
    stop_test_servers,
)

USER_AGENT = "my-tool/1.2.0"


@pytest_asyncio.fixture(autouse=True, loop_scope="function")
async def _stop_test_servers() -> AsyncIterator[None]:
    yield
    await stop_test_servers()


async def test_sends_the_user_agent_on_instance_login_requests() -> None:
    server = await start_test_server({"data": None})
    auth = AuthManager(
        server.url,
        silent_logger,
        PATAuthOptions(pat="caido_test"),
        user_agent=USER_AGENT,
    )

    with contextlib.suppress(Exception):
        await auth.authenticate()

    assert server.requests[0].path == "/graphql"
    assert server.requests[0].headers["User-Agent"] == USER_AGENT
