"""Tests for GraphQLClient request headers."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest_asyncio

from caido_sdk_client.auth.manager import AuthManager
from caido_sdk_client.graphql.client import GraphQLClient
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


def _create_graphql_client(url: str) -> GraphQLClient:
    return GraphQLClient(
        url,
        AuthManager(url, silent_logger),
        user_agent=USER_AGENT,
    )


async def test_sends_the_user_agent_on_queries() -> None:
    server = await start_test_server({"data": {"__typename": "QueryRoot"}})

    await _create_graphql_client(server.url).query("query { __typename }")

    assert [request.path for request in server.requests] == ["/graphql"]
    assert server.requests[0].headers["User-Agent"] == USER_AGENT


async def test_sends_the_user_agent_on_the_websocket_handshake() -> None:
    server = await start_test_server({})
    client = _create_graphql_client(server.url)

    async def read_first_payload() -> None:
        async for _ in client.subscribe("subscription { __typename }"):
            return

    task = asyncio.create_task(read_first_payload())

    headers = await server.upgrade
    await asyncio.gather(task, return_exceptions=True)

    assert headers["User-Agent"] == USER_AGENT
