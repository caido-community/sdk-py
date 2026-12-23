"""Shared dispatcher for the plugin events."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator

from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    CreatedPluginEvent,
    CreatedPluginEventCreatedpluginevent,
)
from caido_sdk_client.utils.json import Json

PluginEvent = CreatedPluginEventCreatedpluginevent


class PluginEventBus:
    """Shared dispatcher for the plugin events.

    Exposes a per-`(plugin_id, event_name)` listener API returning an async
    iterator. A single upstream subscription is lazily opened when the first
    listener is registered and torn down when the last one leaves.
    """

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql
        self._listeners: set[asyncio.Queue[PluginEvent | Exception | None]] = set()
        self._upstream: asyncio.Task[None] | None = None

    def subscribe(
        self, plugin_id: str, event_name: str
    ) -> AsyncGenerator[list[Json], None]:
        """Subscribe to a single `(plugin_id, event_name)` stream.

        Yields the raw JSON args for each event. Events emitted after this call
        are kept until the caller iterates. Raises the error that ended the
        upstream subscription, if any.
        """
        queue: asyncio.Queue[PluginEvent | Exception | None] = asyncio.Queue()
        self._listeners.add(queue)
        self._ensure_upstream()
        return self._listen(queue, plugin_id, event_name)

    async def _listen(
        self,
        queue: asyncio.Queue[PluginEvent | Exception | None],
        plugin_id: str,
        event_name: str,
    ) -> AsyncGenerator[list[Json], None]:
        try:
            while (event := await queue.get()) is not None:
                if isinstance(event, Exception):
                    raise event
                if event.pluginId == plugin_id and event.eventName == event_name:
                    yield [json.loads(arg) for arg in event.eventArgs]
        finally:
            self._listeners.discard(queue)
            if len(self._listeners) == 0:
                self._stop_upstream()

    def _ensure_upstream(self) -> None:
        if self._upstream is not None:
            return
        self._upstream = asyncio.ensure_future(self._run_upstream())

    def _stop_upstream(self) -> None:
        if self._upstream is None:
            return
        self._upstream.cancel()
        self._upstream = None

    async def _run_upstream(self) -> None:
        upstream = asyncio.current_task()
        end: Exception | None = None
        try:
            async for result in self._graphql.subscribe(
                CreatedPluginEvent.Meta.document
            ):
                event = CreatedPluginEvent.model_validate(result).createdPluginEvent
                for listener in self._listeners:
                    listener.put_nowait(event)
        except Exception as error:
            end = error
        finally:
            if self._upstream is upstream:
                self._upstream = None
                for listener in self._listeners:
                    listener.put_nowait(end)
