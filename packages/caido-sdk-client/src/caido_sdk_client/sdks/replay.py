"""SDK for replay sessions, their entries and collections."""

from __future__ import annotations

from typing_extensions import deprecated

from caido_sdk_client.errors.misc import OtherUserError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.sdks.replay_collection import ReplayCollectionSDK
from caido_sdk_client.sdks.replay_entry import ReplayEntrySDK
from caido_sdk_client.sdks.replay_session import ReplaySessionSDK
from caido_sdk_client.sdks.task import TaskSDK
from caido_sdk_client.types.replay_session import (
    ReplayHttpRequestInput,
    ReplayHttpSendOptions,
    ReplaySendOptions,
    ReplaySendResult,
)
from caido_sdk_client.types.strings import IdLike


class ReplaySDK:
    """SDK for replay sessions, their entries and collections."""

    session: ReplaySessionSDK
    entry: ReplayEntrySDK
    collection: ReplayCollectionSDK

    def __init__(self, graphql: GraphQLClient, task_sdk: TaskSDK) -> None:
        self.entry = ReplayEntrySDK(graphql)
        self.session = ReplaySessionSDK(graphql, self.entry, task_sdk)
        self.collection = ReplayCollectionSDK(graphql)

    @deprecated(
        "Create a session with `client.replay.session.create()` and call `send()` on it."
    )
    async def send(
        self, session_id: IdLike, options: ReplaySendOptions
    ) -> ReplaySendResult:
        """Send a request from an HTTP replay session and wait for its response.

        Deprecated: create a session with `client.replay.session.create()` and
        call `send()` on it.
        """
        settings = options.settings
        task = await self.session._start_http(
            session_id,
            ReplayHttpRequestInput(
                raw=options.raw,
                connection=options.connection,
                placeholders=settings.placeholders if settings is not None else None,
            ),
            ReplayHttpSendOptions(
                connection_close=settings.connection_close
                if settings is not None
                else None,
                update_content_length=settings.update_content_length
                if settings is not None
                else None,
            ),
        )
        entry = await task.wait()
        if task.status is None:
            raise OtherUserError("INTERNAL", "Replay task ended without status")
        return ReplaySendResult(entry=entry, status=task.status)
