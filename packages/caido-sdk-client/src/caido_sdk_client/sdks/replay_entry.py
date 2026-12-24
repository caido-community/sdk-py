"""SDK for replay entries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from caido_sdk_client.convert.blob import decode_blob
from caido_sdk_client.convert.network import map_to_connection_info
from caido_sdk_client.convert.request import map_to_request, map_to_response
from caido_sdk_client.errors.misc import OtherUserError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    ReplayEntry as ReplayEntryOp,
)
from caido_sdk_client.graphql.__generated__.schema import (
    ReplayEntryFullReplayEntryHttpPipeline,
    ReplayEntryHttpFull,
    ReplayEntryWsFull,
)
from caido_sdk_client.types.network import ConnectionInfo
from caido_sdk_client.types.request import Request, Response
from caido_sdk_client.types.strings import Id, IdLike
from caido_sdk_client.types.versioned import TransportVersion, Versioned, versioned

ReplayEntryFragment = (
    ReplayEntryHttpFull | ReplayEntryWsFull | ReplayEntryFullReplayEntryHttpPipeline
)
ReplayEntryVersionedFragment = Versioned[ReplayEntryFragment]


class ReplayEntrySDK:
    """SDK for replay entries."""

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql

    async def get(self, id: IdLike) -> ReplayEntry | None:
        """Get a replay entry by ID. Returns None if it does not exist."""
        raw = await self._graphql.query(
            ReplayEntryOp.Meta.document,
            variables={
                "id": str(id),
                "sessionKind": "HTTP",
                "includeReplayRaw": True,
                "includeRequestRaw": True,
                "includeResponseRaw": True,
            },
        )
        entry = ReplayEntryOp.model_validate(raw).replayEntry
        if entry is None:
            return None
        if not isinstance(
            entry,
            (
                ReplayEntryHttpFull,
                ReplayEntryWsFull,
                ReplayEntryFullReplayEntryHttpPipeline,
            ),
        ):
            raise ValueError(f"Unsupported replay entry type: {entry.typename}")
        return ReplayEntry(
            self._graphql,
            versioned(TransportVersion.V0_59_1, entry),
        )


class ReplayEntry:
    """A replay entry (result of a replayed request)."""

    id: Id
    created_at: datetime
    error: str | None
    raw: bytes | None
    connection: ConnectionInfo
    request: Request | None
    response: Response | None
    session_id: Id
    settings: Any

    def __init__(
        self, graphql: GraphQLClient, fragment: ReplayEntryVersionedFragment
    ) -> None:
        self._graphql = graphql

        match fragment.version:
            case TransportVersion.V0_59_1:
                data = fragment.data
                if isinstance(data, ReplayEntryFullReplayEntryHttpPipeline):
                    raise OtherUserError(
                        "INTERNAL",
                        "Pipeline replay entries are not supported yet",
                    )
                http = data.http if isinstance(data, ReplayEntryWsFull) else data
                self.id = Id(http.id)
                self.created_at = datetime.fromtimestamp(
                    http.createdAt / 1000, tz=timezone.utc
                )
                self.error = http.error
                self.raw = decode_blob(http.raw)
                self.connection = map_to_connection_info(http.connection)
                request = http.request
                self.request = map_to_request(request) if request is not None else None
                self.response = (
                    map_to_response(request.response)
                    if request is not None and request.response is not None
                    else None
                )
                self.session_id = Id(data.session.id)
                self.settings = http.settings
