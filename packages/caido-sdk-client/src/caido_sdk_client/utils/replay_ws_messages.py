"""Stream the messages of a replay WebSocket."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable, Iterator
from typing import TYPE_CHECKING

from caido_sdk_client.convert.replay_ws import map_to_replay_ws_message
from caido_sdk_client.errors.misc import NotFoundUserError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    CreatedReplayWsMessage,
    ReplayEntryWsStream,
    ReplayEntryWsStreamReplayentryBaseReplayEntryWs,
)
from caido_sdk_client.types.replay_session import ReplaySessionKind, ReplayWsMessage
from caido_sdk_client.types.strings import Id

if TYPE_CHECKING:
    from caido_sdk_client.sdks.replay_entry import ReplayEntrySDK

# Workaround until the two-phase start in Caido 0.62.

# StreamQL has no stream ID field, so the stream is matched after filtering.
_REPLAY_STREAMS_FILTER = {"code": 'stream.source.eq:"replay"'}


def _take_unseen(
    messages: list[ReplayWsMessage], yielded: set[Id]
) -> Iterator[ReplayWsMessage]:
    for message in messages:
        if message.id not in yielded:
            yielded.add(message.id)
            yield message


async def _get_messages(
    entry_sdk: ReplayEntrySDK, replay_entry_id: Id
) -> list[ReplayWsMessage]:
    entry = await entry_sdk.get(replay_entry_id, ReplaySessionKind.WS)
    if entry is None:
        raise NotFoundUserError()
    return await entry.messages()


async def _get_stream_id(graphql: GraphQLClient, replay_entry_id: Id) -> str | None:
    raw = await graphql.query(
        ReplayEntryWsStream.Meta.document, variables={"id": str(replay_entry_id)}
    )
    entry = ReplayEntryWsStream.model_validate(raw).replayEntry
    if not isinstance(entry, ReplayEntryWsStreamReplayentryBaseReplayEntryWs):
        return None
    return entry.stream.id if entry.stream is not None else None


async def _settle(awaitable: Awaitable[object]) -> None:
    try:
        await awaitable
    except Exception:
        pass


async def stream_replay_ws_messages(
    *,
    graphql: GraphQLClient,
    entry_sdk: ReplayEntrySDK,
    replay_entry_id: Id,
    wait: Callable[[], Awaitable[object]],
) -> AsyncIterator[ReplayWsMessage]:
    created = graphql.subscribe(
        CreatedReplayWsMessage.Meta.document,
        variables={"filter": _REPLAY_STREAMS_FILTER},
    )
    # Settles on any outcome so an early `break` leaves no unretrieved exception.
    ended = asyncio.ensure_future(_settle(wait()))
    yielded: set[Id] = set()
    # The subscription only starts listening once its first `anext()` runs.
    next_event = asyncio.ensure_future(anext(created))
    try:
        for message in _take_unseen(
            await _get_messages(entry_sdk, replay_entry_id), yielded
        ):
            yield message

        stream_id: str | None = None
        while True:
            done, _ = await asyncio.wait(
                {next_event, ended}, return_when=asyncio.FIRST_COMPLETED
            )
            if next_event not in done:
                break
            try:
                event = next_event.result()
            except StopAsyncIteration:
                break
            next_event = asyncio.ensure_future(anext(created))

            node = CreatedReplayWsMessage.model_validate(
                event
            ).createdStreamWsMessage.messageEdge.node
            if stream_id is None:
                stream_id = await _get_stream_id(graphql, replay_entry_id)
            message = map_to_replay_ws_message(node)
            if node.stream.id == stream_id and message is not None:
                for unseen in _take_unseen([message], yielded):
                    yield unseen

        await wait()
        # Messages stored while the WebSocket was closing can arrive after it
        # ended.
        for message in _take_unseen(
            await _get_messages(entry_sdk, replay_entry_id), yielded
        ):
            yield message
    finally:
        next_event.cancel()
        await asyncio.gather(next_event, return_exceptions=True)
        if isinstance(created, AsyncGenerator):
            await created.aclose()
