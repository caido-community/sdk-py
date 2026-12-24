"""SDK for replay sessions."""

from __future__ import annotations

import builtins
from typing import Literal, TypeAlias, TypeVar, cast, overload

from caido_sdk_client.convert.blob import encode_blob
from caido_sdk_client.convert.connection import map_to_page_info
from caido_sdk_client.convert.replay_placeholder import to_replay_placeholder_input
from caido_sdk_client.errors.all_errors import AllErrors
from caido_sdk_client.errors.misc import (
    InvalidInputError,
    NotFoundUserError,
    OtherUserError,
)
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    CreateReplaySession,
    DeleteReplaySessions,
    MoveReplaySession,
    RenameReplaySession,
    ReplaySessionEntries,
    ReplaySessionEntriesReplaysessionBaseCatchAll,
    ReplaySessionHttpMeta,
    ReplaySessionHttpMetaSettings,
    ReplaySessionPipelineMeta,
    ReplaySessions,
    ReplaySessionWsMeta,
    SetActiveReplaySessionEntry,
    StartReplayTask,
    UpdateReplayEntryDraft,
    UpdateReplaySessionSettings,
)
from caido_sdk_client.graphql.__generated__.schema import (
    ReplaySession as ReplaySessionOp,
)
from caido_sdk_client.sdks.replay_entry import (
    ReplayEntryHttp,
    ReplayEntryPipeline,
    ReplayEntrySDK,
    ReplayEntryWs,
    UnknownFragment,
    to_replay_entry,
)
from caido_sdk_client.sdks.task import ReplayTask, TaskSDK
from caido_sdk_client.types.connection import ConnectionQueryResult, Edge
from caido_sdk_client.types.network import ConnectionInfoInput
from caido_sdk_client.types.replay_session import (
    AnyReplaySession,
    CreateReplaySessionHttpOptions,
    CreateReplaySessionOptions,
    CreateReplaySessionPipelineOptions,
    CreateReplaySessionWsOptions,
    ReplayHttpRequestInput,
    ReplayHttpSendOptions,
    ReplayRequestSource,
    ReplayRequestSourceId,
    ReplayRequestSourceRaw,
    ReplaySessionHttpSettings,
    ReplaySessionKind,
)
from caido_sdk_client.types.strings import Cursor, Id, IdLike
from caido_sdk_client.types.versioned import TransportVersion, Versioned, versioned
from caido_sdk_client.utils.errors import handle_graphql_error
from caido_sdk_client.utils.list import ListBuilder, ListBuilderVars

ReplaySessionFragment: TypeAlias = (
    ReplaySessionHttpMeta
    | ReplaySessionWsMeta
    | ReplaySessionPipelineMeta
    | UnknownFragment
)
ReplaySessionVersionedFragment = Versioned[ReplaySessionFragment]

EntryT = TypeVar("EntryT", ReplayEntryHttp, ReplayEntryWs, ReplayEntryPipeline)

# Caido sends with these values while a session has never saved its settings.
_DEFAULT_HTTP_SETTINGS = ReplaySessionHttpSettings(
    connection_close=False,
    update_content_length=True,
    strip_http2_connection_headers=True,
)


class ReplaySessionsListBuilder(ListBuilder[AnyReplaySession, None, None]):
    """List builder for replay sessions."""

    def __init__(self, graphql: GraphQLClient, session_sdk: ReplaySessionSDK) -> None:
        super().__init__(graphql)
        self._session_sdk = session_sdk

    async def _query(
        self, vars: ListBuilderVars[None, None]
    ) -> ConnectionQueryResult[AnyReplaySession]:
        raw = await self._graphql.query(
            ReplaySessions.Meta.document,
            variables={
                "first": vars.first,
                "after": vars.after,
                "last": vars.last,
                "before": vars.before,
            },
        )
        result = ReplaySessions.model_validate(raw)
        return ConnectionQueryResult(
            page_info=map_to_page_info(result.replaySessions.pageInfo),
            edges=[
                Edge(
                    cursor=Cursor(edge.cursor),
                    node=_to_replay_session(
                        self._graphql,
                        self._session_sdk,
                        versioned(TransportVersion.V0_59_1, edge.node),
                    ),
                )
                for edge in result.replaySessions.edges
            ],
        )


class ReplaySessionEntriesListBuilder(ListBuilder[EntryT, None, None]):
    """List builder for the entries of one replay session."""

    def __init__(
        self, graphql: GraphQLClient, session_id: IdLike, entry_type: type[EntryT]
    ) -> None:
        super().__init__(graphql)
        self._session_id = session_id
        self._entry_type = entry_type
        self._include_replay_raw = True
        self._include_request_raw = True
        self._include_response_raw = True

    def include_raw(
        self,
        options: bool | dict[str, bool] | None = None,
    ) -> ReplaySessionEntriesListBuilder[EntryT]:
        if isinstance(options, bool):
            self._include_replay_raw = options
            self._include_request_raw = options
            self._include_response_raw = options
        else:
            values = options or {}
            self._include_replay_raw = values.get("replay", True)
            self._include_request_raw = values.get("request", True)
            self._include_response_raw = values.get("response", True)
        return self

    async def _query(
        self, vars: ListBuilderVars[None, None]
    ) -> ConnectionQueryResult[EntryT]:
        raw = await self._graphql.query(
            ReplaySessionEntries.Meta.document,
            variables={
                "id": str(self._session_id),
                "after": vars.after,
                "before": vars.before,
                "first": vars.first,
                "last": vars.last,
                "includeReplayRaw": self._include_replay_raw,
                "includeRequestRaw": self._include_request_raw,
                "includeResponseRaw": self._include_response_raw,
            },
        )
        session = ReplaySessionEntries.model_validate(raw).replaySession
        if session is None:
            raise NotFoundUserError()
        if isinstance(session, ReplaySessionEntriesReplaysessionBaseCatchAll):
            raise OtherUserError(
                "INTERNAL", f"Unsupported replay session type: {session.typename}"
            )

        return ConnectionQueryResult(
            page_info=map_to_page_info(session.entries.pageInfo),
            edges=[
                Edge(cursor=Cursor(edge.cursor), node=entry)
                for edge in session.entries.edges
                if isinstance(
                    entry := to_replay_entry(
                        versioned(TransportVersion.V0_59_1, edge.node)
                    ),
                    self._entry_type,
                )
            ],
        )


class ReplaySessionSDK:
    """SDK for replay sessions."""

    def __init__(
        self,
        graphql: GraphQLClient,
        entry_sdk: ReplayEntrySDK,
        task_sdk: TaskSDK,
    ) -> None:
        self._graphql = graphql
        self._entry_sdk = entry_sdk
        self._task_sdk = task_sdk

    def list(self) -> ReplaySessionsListBuilder:
        """List replay sessions.

        Example:
            sessions = await client.replay.session.list().first(50)
        """
        return ReplaySessionsListBuilder(self._graphql, self)

    async def get(self, id: IdLike) -> AnyReplaySession | None:
        """Get a replay session by ID. Returns None if it does not exist."""
        raw = await self._graphql.query(
            ReplaySessionOp.Meta.document, variables={"id": str(id)}
        )
        result = ReplaySessionOp.model_validate(raw)
        if result.replaySession is None:
            return None
        return _to_replay_session(
            self._graphql,
            self,
            versioned(TransportVersion.V0_59_1, result.replaySession),
        )

    @overload
    async def create(
        self, options: CreateReplaySessionHttpOptions
    ) -> ReplaySessionHttp: ...
    @overload
    async def create(
        self, options: CreateReplaySessionWsOptions
    ) -> ReplaySessionWs: ...
    @overload
    async def create(
        self, options: CreateReplaySessionPipelineOptions
    ) -> ReplaySessionPipeline: ...
    async def create(self, options: CreateReplaySessionOptions) -> AnyReplaySession:
        """Create a replay session.

        Example:
            session = await client.replay.session.create(
                CreateReplaySessionHttpOptions(
                    request=ReplayRequestSourceRaw(
                        raw=raw,
                        connection=ConnectionInfoInput(
                            host="example.com", port=443, is_tls=True
                        ),
                    ),
                )
            )
        """
        input: dict[str, object] = {"kind": options.kind.value}
        if options.collection_id is not None:
            input["collectionId"] = str(options.collection_id)
        if not isinstance(options, CreateReplaySessionPipelineOptions):
            input["requestSource"] = _to_request_source_input(options.request)
        raw = await self._graphql.mutation(
            CreateReplaySession.Meta.document,
            variables={"input": input},
        )
        payload = CreateReplaySession.model_validate(raw).createReplaySession
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        if payload.session is None:
            raise OtherUserError("INTERNAL", "createReplaySession returned no session")
        return _to_replay_session(
            self._graphql,
            self,
            versioned(TransportVersion.V0_59_1, payload.session),
        )

    async def delete(self, ids: builtins.list[IdLike]) -> None:
        """Delete replay sessions by ID."""
        await self._graphql.mutation(
            DeleteReplaySessions.Meta.document,
            variables={"ids": [str(id) for id in ids]},
        )

    async def move(self, id: IdLike, collection_id: IdLike) -> AnyReplaySession:
        """Move a replay session to another collection."""
        raw = await self._graphql.mutation(
            MoveReplaySession.Meta.document,
            variables={"id": str(id), "collectionId": str(collection_id)},
        )
        session = MoveReplaySession.model_validate(raw).moveReplaySession.session
        if session is None:
            raise OtherUserError("INTERNAL", "moveReplaySession returned no session")
        return _to_replay_session(
            self._graphql,
            self,
            versioned(TransportVersion.V0_59_1, session),
        )

    async def rename(self, id: IdLike, name: str) -> AnyReplaySession:
        """Rename a replay session."""
        raw = await self._graphql.mutation(
            RenameReplaySession.Meta.document,
            variables={"id": str(id), "name": name},
        )
        session = RenameReplaySession.model_validate(raw).renameReplaySession.session
        if session is None:
            raise OtherUserError("INTERNAL", "renameReplaySession returned no session")
        return _to_replay_session(
            self._graphql,
            self,
            versioned(TransportVersion.V0_59_1, session),
        )

    async def set_active_entry(self, id: IdLike, entry_id: IdLike) -> None:
        """Set the entry a replay session shows and sends from."""
        await self._graphql.mutation(
            SetActiveReplaySessionEntry.Meta.document,
            variables={"id": str(id), "entryId": str(entry_id)},
        )

    async def _start_http(
        self,
        id: IdLike,
        request: ReplayHttpRequestInput | None = None,
        options: ReplayHttpSendOptions | None = None,
    ) -> ReplayTask:
        """Start sending an HTTP session. Use `ReplaySessionHttp.start()` instead."""
        raw = await self._graphql.query(
            ReplaySessionOp.Meta.document, variables={"id": str(id)}
        )
        session = ReplaySessionOp.model_validate(raw).replaySession
        if session is None:
            raise NotFoundUserError()
        if not isinstance(session, ReplaySessionHttpMeta):
            raise InvalidInputError("The replay session is not an HTTP session")

        entry_id = session.activeEntry.id if session.activeEntry is not None else None
        if entry_id is None and len(session.entries.edges) > 0:
            entry_id = session.entries.edges[-1].node.id
        if entry_id is None:
            raise InvalidInputError("The replay session has no entry to send")

        # startReplayTask only sends the draft, so the request goes through it.
        if request is not None:
            await self._graphql.mutation(
                UpdateReplayEntryDraft.Meta.document,
                variables={
                    "id": entry_id,
                    "input": {
                        "http": {
                            "connection": _to_connection_info_input(request.connection),
                            "raw": encode_blob(request.raw),
                            "editorState": encode_blob(request.raw),
                            "settings": {
                                "placeholders": [
                                    to_replay_placeholder_input(placeholder)
                                    for placeholder in (
                                        request.placeholders
                                        if request.placeholders is not None
                                        else []
                                    )
                                ]
                            },
                        }
                    },
                },
            )
        await self._update_settings(session, options)

        started = await self._graphql.mutation(
            StartReplayTask.Meta.document,
            variables={"sessionId": str(id)},
        )
        payload = StartReplayTask.model_validate(started).startReplayTask
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        if payload.task is None:
            raise OtherUserError("INTERNAL", "startReplayTask returned no task")
        return ReplayTask(self._graphql, payload.task, self._task_sdk, self._entry_sdk)

    async def _update_settings(
        self,
        session: ReplaySessionHttpMeta,
        options: ReplayHttpSendOptions | None,
    ) -> None:
        current = (
            _map_to_http_settings(session.settings)
            if session.settings is not None
            else _DEFAULT_HTTP_SETTINGS
        )
        connection_close = (
            options.connection_close
            if options is not None and options.connection_close is not None
            else current.connection_close
        )
        update_content_length = (
            options.update_content_length
            if options is not None and options.update_content_length is not None
            else current.update_content_length
        )
        if (
            connection_close == current.connection_close
            and update_content_length == current.update_content_length
        ):
            return

        await self._graphql.mutation(
            UpdateReplaySessionSettings.Meta.document,
            variables={
                "id": session.id,
                "input": {
                    "http": {
                        "connectionClose": connection_close,
                        "updateContentLength": update_content_length,
                        "stripHttp2ConnectionHeaders": current.strip_http2_connection_headers,
                    }
                },
            },
        )


class ReplaySessionBase:
    """Fields shared by every kind of replay session."""

    id: Id
    name: str
    collection_id: Id
    active_entry_id: Id | None

    def __init__(
        self,
        graphql: GraphQLClient,
        session_sdk: ReplaySessionSDK,
        data: ReplaySessionHttpMeta | ReplaySessionWsMeta | ReplaySessionPipelineMeta,
    ) -> None:
        self._graphql = graphql
        self._session_sdk = session_sdk
        self.id = Id(data.id)
        self.name = data.name
        self.collection_id = Id(data.collection.id)
        self.active_entry_id = (
            Id(data.activeEntry.id) if data.activeEntry is not None else None
        )


class ReplaySessionHttp(ReplaySessionBase):
    """Replay session that sends HTTP requests."""

    kind: Literal[ReplaySessionKind.HTTP] = ReplaySessionKind.HTTP
    settings: ReplaySessionHttpSettings | None
    """None until the session saves its own settings."""

    def __init__(
        self,
        graphql: GraphQLClient,
        session_sdk: ReplaySessionSDK,
        fragment: Versioned[ReplaySessionHttpMeta],
    ) -> None:
        super().__init__(graphql, session_sdk, fragment.data)
        match fragment.version:
            case TransportVersion.V0_59_1:
                settings = fragment.data.settings
                self.settings = (
                    _map_to_http_settings(settings) if settings is not None else None
                )

    def entries(self) -> ReplaySessionEntriesListBuilder[ReplayEntryHttp]:
        return ReplaySessionEntriesListBuilder(self._graphql, self.id, ReplayEntryHttp)

    async def send(
        self,
        request: ReplayHttpRequestInput | None = None,
        options: ReplayHttpSendOptions | None = None,
    ) -> ReplayEntryHttp:
        """Send a request and wait for its response.

        Without a request, sends what the session holds, like the Send button
        in Caido. The request replaces the session draft, and the options are
        saved to the session settings.
        Wait for one send to return before starting another on the same
        session, because each send replaces the draft.

        Example:
            entry = await session.send(
                ReplayHttpRequestInput(
                    raw=raw,
                    connection=ConnectionInfoInput(
                        host="example.com", port=443, is_tls=True
                    ),
                ),
                ReplayHttpSendOptions(update_content_length=True),
            )
        """
        task = await self.start(request, options)
        return await task.wait()

    async def start(
        self,
        request: ReplayHttpRequestInput | None = None,
        options: ReplayHttpSendOptions | None = None,
    ) -> ReplayTask:
        """Start sending a request and return without waiting for the response."""
        return await self._session_sdk._start_http(self.id, request, options)


class ReplaySessionWs(ReplaySessionBase):
    """Replay session that opens a WebSocket."""

    kind: Literal[ReplaySessionKind.WS] = ReplaySessionKind.WS

    def __init__(
        self,
        graphql: GraphQLClient,
        session_sdk: ReplaySessionSDK,
        fragment: Versioned[ReplaySessionWsMeta],
    ) -> None:
        super().__init__(graphql, session_sdk, fragment.data)

    def entries(self) -> ReplaySessionEntriesListBuilder[ReplayEntryWs]:
        return ReplaySessionEntriesListBuilder(self._graphql, self.id, ReplayEntryWs)


class ReplaySessionPipeline(ReplaySessionBase):
    """Replay session that sends several HTTP requests together."""

    kind: Literal[ReplaySessionKind.PIPELINE] = ReplaySessionKind.PIPELINE

    def __init__(
        self,
        graphql: GraphQLClient,
        session_sdk: ReplaySessionSDK,
        fragment: Versioned[ReplaySessionPipelineMeta],
    ) -> None:
        super().__init__(graphql, session_sdk, fragment.data)

    def entries(self) -> ReplaySessionEntriesListBuilder[ReplayEntryPipeline]:
        return ReplaySessionEntriesListBuilder(
            self._graphql, self.id, ReplayEntryPipeline
        )


class ReplaySessionUnknown:
    """Replay session of a kind this version of the SDK does not know."""

    kind: Literal["UNKNOWN"] = "UNKNOWN"
    typename: str
    """Name Caido gives this kind of session."""

    def __init__(self, data: UnknownFragment) -> None:
        self.typename = data.typename


def _to_replay_session(
    graphql: GraphQLClient,
    session_sdk: ReplaySessionSDK,
    fragment: ReplaySessionVersionedFragment,
) -> AnyReplaySession:
    match fragment.version:
        case TransportVersion.V0_59_1:
            data = fragment.data
            match data:
                case ReplaySessionHttpMeta():
                    return ReplaySessionHttp(
                        graphql, session_sdk, versioned(fragment.version, data)
                    )
                case ReplaySessionWsMeta():
                    return ReplaySessionWs(
                        graphql, session_sdk, versioned(fragment.version, data)
                    )
                case ReplaySessionPipelineMeta():
                    return ReplaySessionPipeline(
                        graphql, session_sdk, versioned(fragment.version, data)
                    )
                case _:
                    return ReplaySessionUnknown(data)


def _map_to_http_settings(
    node: ReplaySessionHttpMetaSettings,
) -> ReplaySessionHttpSettings:
    return ReplaySessionHttpSettings(
        connection_close=node.connectionClose,
        update_content_length=node.updateContentLength,
        strip_http2_connection_headers=node.stripHttp2ConnectionHeaders,
    )


def _to_connection_info_input(connection: ConnectionInfoInput) -> dict[str, object]:
    return {
        "host": connection.host,
        "port": connection.port,
        "isTLS": connection.is_tls,
        "SNI": connection.sni,
    }


def _to_request_source_input(source: ReplayRequestSource) -> dict[str, object]:
    match source:
        case ReplayRequestSourceId():
            return {"id": str(source.request_id)}
        case ReplayRequestSourceRaw():
            return {
                "raw": {
                    "raw": encode_blob(source.raw),
                    "connectionInfo": _to_connection_info_input(source.connection),
                }
            }
