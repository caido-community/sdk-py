"""Focused tests for lazy version resolution and transport tagging."""

from __future__ import annotations

import asyncio
from typing import cast

from caido_sdk_client.rest import RestClient
from caido_sdk_client.types.versioned import TransportVersion, versioned
from caido_sdk_client.version import Version


class FakeRestClient:
    def __init__(self) -> None:
        self.calls = 0

    async def get(self, path: str) -> dict[str, object]:
        assert path == "/health"
        self.calls += 1
        await asyncio.sleep(0)
        return {"name": "caido", "version": "0.57.1", "ready": True}


async def test_lazy_version_resolution_is_shared_and_cached() -> None:
    rest = FakeRestClient()
    version = Version.lazy(cast(RestClient, rest))

    assert await asyncio.gather(version.get(), version.get()) == ["0.57.1", "0.57.1"]
    assert await version.get() == "0.57.1"
    assert rest.calls == 1


async def test_seeded_version_and_semver_gte() -> None:
    version = Version.of("0.60.0-rc.1")

    assert await version.gte("0.59.1")
    assert await version.gte("0.60.0")
    assert not await version.gte("0.60.1")


def test_versioned_preserves_transport_discriminator() -> None:
    value = versioned(TransportVersion.V0_59_1, {"id": "entry"})

    assert value.version is TransportVersion.V0_59_1
    assert value.data == {"id": "entry"}
