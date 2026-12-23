"""Tests for streaming the messages of a replay WebSocket."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from datetime import datetime
from typing import cast

from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.sdks.replay_entry import ReplayEntrySDK
from caido_sdk_client.types.replay_session import (
    ReplayWsMessage,
    ReplayWsMessageDirection,
    ReplayWsMessageFormat,
)
from caido_sdk_client.types.strings import Id
from caido_sdk_client.utils.replay_ws_messages import stream_replay_ws_messages


def _node(id: str, stream_id: str) -> dict[str, object]:
    return {
        "createdStreamWsMessage": {
            "messageEdge": {
                "node": {
                    "id": id,
                    "head": {
                        "createdAt": 0,
                        "direction": "CLIENT",
                        "format": "TEXT",
                        "raw": "aGk=",
                    },
                    "stream": {"id": stream_id},
                }
            }
        }
    }


def _message(id: str) -> ReplayWsMessage:
    return ReplayWsMessage(
        id=Id(id),
        direction=ReplayWsMessageDirection.TO_CLIENT,
        format=ReplayWsMessageFormat.TEXT,
        raw=b"hi",
        created_at=datetime.fromtimestamp(0),
    )


class _FakeGraphQL:
    def __init__(self, ended: asyncio.Event) -> None:
        self._ended = ended

    async def subscribe(
        self, document: str, variables: Mapping[str, object] | None = None
    ) -> AsyncIterator[dict[str, object]]:
        yield _node("own", "stream-1")
        yield _node("other", "stream-2")
        yield _node("seen", "stream-1")
        self._ended.set()
        await asyncio.Event().wait()

    async def query(
        self, document: str, variables: Mapping[str, object] | None = None
    ) -> dict[str, object]:
        return {
            "replayEntry": {"__typename": "ReplayEntryWs", "stream": {"id": "stream-1"}}
        }


class _FakeEntry:
    def __init__(self, ids: list[str]) -> None:
        self._ids = ids

    async def messages(self) -> list[ReplayWsMessage]:
        return [_message(id) for id in self._ids]


class _FakeEntrySDK:
    def __init__(self) -> None:
        self.calls = 0

    async def get(self, id: str, kind: object) -> _FakeEntry:
        self.calls += 1
        return _FakeEntry(["seen"] if self.calls == 1 else ["seen", "late"])


async def test_stream_yields_own_messages_once_and_ends_with_the_websocket() -> None:
    ended = asyncio.Event()

    async def wait() -> None:
        await ended.wait()

    messages = [
        message
        async for message in stream_replay_ws_messages(
            graphql=cast(GraphQLClient, _FakeGraphQL(ended)),
            entry_sdk=cast(ReplayEntrySDK, _FakeEntrySDK()),
            replay_entry_id=Id("entry-1"),
            wait=wait,
        )
    ]

    assert [message.id for message in messages] == ["seen", "own", "late"]
