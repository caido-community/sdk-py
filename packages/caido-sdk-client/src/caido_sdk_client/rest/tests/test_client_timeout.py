"""Tests for RestClient timeouts."""

from __future__ import annotations

import asyncio

import pytest

from caido_sdk_client.auth.manager import AuthManager
from caido_sdk_client.rest.client import RestClient
from caido_sdk_client.testing.server import silent_logger, start_test_server


async def test_sub_second_timeout_is_applied() -> None:
    server = await start_test_server({}, delay_ms=3000)
    rest = RestClient(server.url, AuthManager(server.url, silent_logger), silent_logger)

    started = asyncio.get_running_loop().time()
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(rest.get("/health", timeout_ms=500), timeout=2)

    assert asyncio.get_running_loop().time() - started < 1.5
