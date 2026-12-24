"""Tests for the shared plugin event dispatcher."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from typing import cast

import pytest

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


async def test_keeps_events_sent_before_the_loop_starts() -> None:
    graphql = _FakeGraphQL()
    bus = PluginEventBus(cast(GraphQLClient, graphql))
    other = bus.subscribe("plugin-1", "pong")
    other_next = asyncio.ensure_future(anext(other))
    await asyncio.sleep(0)
    events = bus.subscribe("plugin-1", "ping")

    graphql.events.put_nowait(_event("plugin-1", "ping", "1"))
    await asyncio.sleep(0.01)

    assert await asyncio.wait_for(anext(events), timeout=1) == [1]
    other_next.cancel()
    await asyncio.gather(other_next, return_exceptions=True)
    await events.aclose()
    await other.aclose()


class _FailingGraphQL:
    async def subscribe(
        self, document: str, variables: Mapping[str, object] | None = None
    ) -> AsyncIterator[dict[str, object]]:
        raise ConnectionError("connection lost")
        yield {}


async def test_raises_the_upstream_error_to_listeners() -> None:
    bus = PluginEventBus(cast(GraphQLClient, _FailingGraphQL()))
    events = bus.subscribe("plugin-1", "ping")

    with pytest.raises(ConnectionError):
        await asyncio.wait_for(anext(events), timeout=1)
