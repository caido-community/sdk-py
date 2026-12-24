"""Unit tests for Client.connect."""

from __future__ import annotations

import pytest

from caido_sdk_client.client import Client, ConnectOptions
from caido_sdk_client.errors import UnsupportedVersionError
from caido_sdk_client.version import Version


async def test_connect_rejects_instances_older_than_0_59_1() -> None:
    client = Client("http://127.0.0.1:8080", version=Version.of("0.59.0"))

    with pytest.raises(UnsupportedVersionError):
        await client.connect(ConnectOptions(ready=False))
