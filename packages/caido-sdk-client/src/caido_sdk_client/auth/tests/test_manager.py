"""Tests for AuthManager request headers."""

from __future__ import annotations

import contextlib

from caido_sdk_client.auth.manager import AuthManager
from caido_sdk_client.auth.types import PATAuthOptions
from caido_sdk_client.testing.server import (
    silent_logger,
    start_test_server,
)

USER_AGENT = "my-tool/1.2.0"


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
