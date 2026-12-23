"""Tests for RestClient request headers."""

from __future__ import annotations

from caido_sdk_client.auth.manager import AuthManager
from caido_sdk_client.rest.client import RestClient
from caido_sdk_client.testing.server import (
    silent_logger,
    start_test_server,
)

USER_AGENT = "my-tool/1.2.0"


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
