"""Tests for RestClient request headers."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest_asyncio

from caido_sdk_client.auth.manager import AuthManager
from caido_sdk_client.rest.client import RestClient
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


async def test_sends_the_user_agent_on_requests() -> None:
    server = await start_test_server(
        {"name": "caido", "version": "0.58.0", "ready": True}
    )
    rest = RestClient(
        server.url,
        AuthManager(server.url, silent_logger),
        silent_logger,
        user_agent=USER_AGENT,
    )

    await rest.get("/health")

    assert [request.path for request in server.requests] == ["/health"]
    assert server.requests[0].headers["User-Agent"] == USER_AGENT
