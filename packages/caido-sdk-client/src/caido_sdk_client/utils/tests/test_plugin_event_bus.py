"""Tests for the shared plugin event dispatcher."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from typing import cast

from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.utils.plugin_event_bus import PluginEventBus


def _event(plugin_id: str, event_name: str, *args: str) -> dict[str, object]:
    return {
        "createdPluginEvent": {
            "pluginId": plugin_id,
            "eventName": event_name,
            "eventArgs": list(args),
        }
    }


class _FakeGraphQL:
    def __init__(self) -> None:
        self.subscriptions = 0
        self.events: asyncio.Queue[dict[str, object]] = asyncio.Queue()

    async def subscribe(
        self, document: str, variables: Mapping[str, object] | None = None
    ) -> AsyncIterator[dict[str, object]]:
        self.subscriptions += 1
        while True:
            yield await self.events.get()


async def test_listeners_share_one_upstream_and_get_their_own_events() -> None:
    graphql = _FakeGraphQL()
    bus = PluginEventBus(cast(GraphQLClient, graphql))
    first = bus.subscribe("plugin-1", "ping")
    second = bus.subscribe("plugin-1", "pong")
    first_next = asyncio.ensure_future(anext(first))
    second_next = asyncio.ensure_future(anext(second))
    await asyncio.sleep(0)

    graphql.events.put_nowait(_event("plugin-2", "ping", "0"))
    graphql.events.put_nowait(_event("plugin-1", "ping", '{"a": 1}', "2"))
    graphql.events.put_nowait(_event("plugin-1", "pong", '"b"'))

    assert await first_next == [{"a": 1}, 2]
    assert await second_next == ["b"]
    assert graphql.subscriptions == 1

    await first.aclose()
    await second.aclose()
    assert bus._upstream is None
