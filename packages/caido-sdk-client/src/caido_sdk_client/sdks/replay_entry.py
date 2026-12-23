"""SDK for replay entries."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Protocol, TypeAlias, TypeVar, overload

from caido_sdk_client.convert.blob import decode_blob
from caido_sdk_client.convert.network import map_to_connection_info
from caido_sdk_client.convert.replay_placeholder import map_to_replay_placeholder
from caido_sdk_client.convert.replay_ws import map_to_replay_ws_message
from caido_sdk_client.convert.request import map_to_request, map_to_response
from caido_sdk_client.errors.misc import NotFoundUserError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    ReplayEntry as ReplayEntryOp,
)
from caido_sdk_client.graphql.__generated__.schema import (
    ReplayEntryHttpFull,
    ReplayEntryPipelineFull,
    ReplayEntryWsFull,
    ReplayEntryWsMessages,
    ReplayEntryWsMessagesReplayentryBaseReplayEntryWs,
)
from caido_sdk_client.types.network import ConnectionInfo
from caido_sdk_client.types.replay_session import (
    AnyReplayEntry,
    ReplayPlaceholder,
    ReplaySessionKind,
    ReplayWsMessage,
)
from caido_sdk_client.types.request import Request, Response
from caido_sdk_client.types.strings import Id, IdLike
from caido_sdk_client.types.versioned import TransportVersion, Versioned, versioned


class UnknownFragment(Protocol):
    """A GraphQL object of a type this version of the SDK does not know."""

    @property
    def typename(self) -> str: ...


ReplayEntryFragment: TypeAlias = (
    ReplayEntryHttpFull | ReplayEntryWsFull | ReplayEntryPipelineFull | UnknownFragment
)
ReplayEntryVersionedFragment = Versioned[ReplayEntryFragment]


class ReplayEntrySDK:
    """SDK for replay entries."""

    def __init__(self, graphql: GraphQLClient) -> None:
        self._graphql = graphql

    @overload
    async def get(
        self, id: IdLike, kind: Literal[ReplaySessionKind.HTTP]
    ) -> ReplayEntryHttp | None: ...
    @overload
    async def get(
        self, id: IdLike, kind: Literal[ReplaySessionKind.WS]
    ) -> ReplayEntryWs | None: ...
    @overload
    async def get(
        self, id: IdLike, kind: Literal[ReplaySessionKind.PIPELINE]
    ) -> ReplayEntryPipeline | None: ...
    @overload
    async def get(
        self, id: IdLike, kind: ReplaySessionKind
    ) -> AnyReplayEntry | None: ...
    async def get(self, id: IdLike, kind: ReplaySessionKind) -> AnyReplayEntry | None:
        """Get a replay entry by ID.

        Returns None if it does not exist or is of another kind.
        """
        raw = await self._graphql.query(
            ReplayEntryOp.Meta.document,
            variables={
                "id": str(id),
                "sessionKind": kind.value,
                "includeReplayRaw": True,
                "includeRequestRaw": True,
                "includeResponseRaw": True,
            },
        )
        result = ReplayEntryOp.model_validate(raw)
        if result.replayEntry is None:
            return None
        entry = to_replay_entry(
            self._graphql, versioned(TransportVersion.V0_59_1, result.replayEntry)
        )
        return entry if is_entry_of_kind(entry, kind) else None


def to_replay_entry(
    graphql: GraphQLClient, fragment: ReplayEntryVersionedFragment
) -> AnyReplayEntry:
    """Build the replay entry class that matches the fragment type."""
    match fragment.version:
        case TransportVersion.V0_59_1:
            data = fragment.data
            match data:
                case ReplayEntryHttpFull():
                    return ReplayEntryHttp(versioned(fragment.version, data))
                case ReplayEntryWsFull():
                    return ReplayEntryWs(graphql, versioned(fragment.version, data))
                case ReplayEntryPipelineFull():
                    return ReplayEntryPipeline(versioned(fragment.version, data))
                case _:
                    return ReplayEntryUnknown(data)


def is_entry_of_kind(entry: AnyReplayEntry, kind: ReplaySessionKind) -> bool:
    """Whether the entry belongs to a session of the given kind."""
    return entry.kind == kind


class ReplayEntryBase:
    """Fields shared by every kind of replay entry."""

    id: Id
    session_id: Id
    created_at: datetime
    error: str | None

    def __init__(
        self, data: ReplayEntryHttpFull | ReplayEntryWsFull | ReplayEntryPipelineFull
    ) -> None:
        self.id = Id(data.id)
        self.session_id = Id(data.session.id)
        self.created_at = datetime.fromtimestamp(data.createdAt / 1000.0)
        self.error = data.error


class ReplayEntryHttp(ReplayEntryBase):
    """Replay entry of an HTTP session: the request that was sent and its response."""

    kind: Literal[ReplaySessionKind.HTTP] = ReplaySessionKind.HTTP
    connection: ConnectionInfo
    raw: bytes | None
    """The request as written, before placeholders are replaced."""
    placeholders: list[ReplayPlaceholder]
    request: Request | None
    """The request as sent."""
    response: Response | None

    def __init__(self, fragment: Versioned[ReplayEntryHttpFull]) -> None:
        super().__init__(fragment.data)
        match fragment.version:
            case TransportVersion.V0_59_1:
                data = fragment.data
                self.connection = map_to_connection_info(data.connection)
                self.raw = decode_blob(data.raw)
                self.placeholders = [
                    map_to_replay_placeholder(placeholder)
                    for placeholder in data.settings.placeholders
                ]
                request = data.request
                self.request = map_to_request(request) if request is not None else None
                self.response = (
                    map_to_response(request.response)
                    if request is not None and request.response is not None
                    else None
                )


class ReplayEntryWs(ReplayEntryBase):
    """Replay entry of a WebSocket session."""

    kind: Literal[ReplaySessionKind.WS] = ReplaySessionKind.WS
    http: ReplayEntryHttp
    """The upgrade request that opened the WebSocket."""

    def __init__(
        self, graphql: GraphQLClient, fragment: Versioned[ReplayEntryWsFull]
    ) -> None:
        super().__init__(fragment.data)
        self._graphql = graphql
        match fragment.version:
            case TransportVersion.V0_59_1:
                self.http = ReplayEntryHttp(
                    versioned(fragment.version, fragment.data.http)
                )

    async def messages(self) -> list[ReplayWsMessage]:
        """Text and binary messages of the WebSocket, oldest first."""
        raw = await self._graphql.query(
            ReplayEntryWsMessages.Meta.document, variables={"id": str(self.id)}
        )
        entry = ReplayEntryWsMessages.model_validate(raw).replayEntry
        if not isinstance(entry, ReplayEntryWsMessagesReplayentryBaseReplayEntryWs):
            raise NotFoundUserError()
        return [
            message
            for node in entry.messages
            if (message := map_to_replay_ws_message(node)) is not None
        ]


class ReplayEntryPipeline(ReplayEntryBase):
    """Replay entry of a pipeline session: its HTTP entries in pipeline order."""

    kind: Literal[ReplaySessionKind.PIPELINE] = ReplaySessionKind.PIPELINE
    http_entries: list[ReplayEntryHttp]

    def __init__(self, fragment: Versioned[ReplayEntryPipelineFull]) -> None:
        super().__init__(fragment.data)
        match fragment.version:
            case TransportVersion.V0_59_1:
                self.http_entries = [
                    ReplayEntryHttp(versioned(fragment.version, entry))
                    for entry in fragment.data.httpEntries
                ]


class ReplayEntryUnknown:
    """Replay entry of a kind this version of the SDK does not know."""

    kind: Literal["UNKNOWN"] = "UNKNOWN"
    typename: str
    """Name Caido gives this kind of entry."""

    def __init__(self, data: UnknownFragment) -> None:
        self.typename = data.typename


EntryT = TypeVar("EntryT", ReplayEntryHttp, ReplayEntryWs, ReplayEntryPipeline)
