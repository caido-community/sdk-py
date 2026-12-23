"""Test helpers: create mock requests and findings via the Caido instance."""

from __future__ import annotations

import os
from urllib.parse import urlsplit

import aiohttp
from caido_sdk_client import Client, ReplaySessionHttp
from caido_sdk_client.types import (
    ConnectionInfoInput,
    CreateFindingOptions,
    CreateReplaySessionHttpOptions,
    Finding,
    ReplayHttpRequestInput,
    ReplayRequestSourceRaw,
)


async def create_mock_request() -> None:
    """Send a request through the Caido instance proxy to create a request in the project."""
    instance_url = os.environ.get("CAIDO_INSTANCE_URL", "http://localhost:8080")
    # Disable SSL verification for the proxied request (mirrors JS NODE_TLS_REJECT_UNAUTHORIZED=0)
    connector = aiohttp.TCPConnector(ssl=False)
    async with aiohttp.ClientSession(connector=connector) as session:
        async with session.get("https://perdu.com", proxy=instance_url) as _:
            pass


async def create_mock_finding(
    request_id: str,
    *,
    client: Client,
) -> Finding:
    """Create a finding for the given request ID using the provided client."""
    return await client.findings.create(
        request_id,
        CreateFindingOptions(
            title="Test Finding",
            reporter="Test Reporter",
            description="Test Description",
        ),
    )


def instance_request(path: str) -> ReplayHttpRequestInput:
    """A request to the Caido instance under test, which answers on /health."""
    url = urlsplit(os.environ.get("CAIDO_INSTANCE_URL", "http://localhost:8080"))
    return ReplayHttpRequestInput(
        raw=f"GET {path} HTTP/1.1\r\nHost: {url.netloc}\r\n\r\n",
        connection=ConnectionInfoInput(
            host=url.hostname or "localhost",
            port=url.port or 80,
            is_tls=False,
        ),
    )


async def create_mock_replay_session(*, client: Client) -> ReplaySessionHttp:
    """Create an HTTP replay session that requests the instance under test."""
    request = instance_request("/health")
    return await client.replay.session.create(
        CreateReplaySessionHttpOptions(
            request=ReplayRequestSourceRaw(
                raw=request.raw, connection=request.connection
            ),
        )
    )
