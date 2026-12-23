"""Pytest fixtures shared by every test."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest_asyncio
from caido_sdk_client.testing.server import stop_test_servers


@pytest_asyncio.fixture(autouse=True, loop_scope="function")
async def _stop_test_servers() -> AsyncIterator[None]:
    yield
    await stop_test_servers()
