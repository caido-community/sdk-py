"""SDK for replay sessions."""

from __future__ import annotations

import builtins
from typing import cast

from caido_sdk_client.convert.blob import encode_blob
from caido_sdk_client.convert.connection import map_to_page_info
from caido_sdk_client.errors.all_errors import AllErrors
from caido_sdk_client.errors.misc import OtherUserError
from caido_sdk_client.errors.sdk import MissingExpectedValueError
from caido_sdk_client.graphql import GraphQLClient
from caido_sdk_client.graphql.__generated__.schema import (
    CreateReplaySession,
    DeleteReplaySessions,
    MoveReplaySession,
    RenameReplaySession,
    ReplayEntryFullReplayEntryHttpPipeline,
    ReplayEntryHttpFull,
    ReplayEntryWsFull,
    ReplaySessionEntries,
    ReplaySessionEntriesReplaysessionBaseReplaySessionHttp,
    ReplaySessionEntriesReplaysessionBaseReplaySessionHttpPipeline,
    ReplaySessionEntriesReplaysessionBaseReplaySessionWs,
    ReplaySessionHttpMeta,
    ReplaySessionPipelineMeta,
    ReplaySessions,
    ReplaySessionWsMeta,
    SetActiveReplaySessionEntry,
)
from caido_sdk_client.graphql.__generated__.schema import (
    ReplaySession as ReplaySessionOp,
)
from caido_sdk_client.sdks.replay_entry import (
    ReplayEntry,
    ReplayEntryFragment,
    ReplayEntrySDK,
)
from caido_sdk_client.types.connection import (
    ConnectionQueryResult,
    Edge,
    PageInfo,
)
from caido_sdk_client.types.replay_session import (
    CreateReplaySessionFromId,
    CreateReplaySessionFromRaw,
    CreateReplaySessionOptions,
)
from caido_sdk_client.types.strings import Cursor, Id, IdLike
from caido_sdk_client.types.versioned import TransportVersion, Versioned, versioned
from caido_sdk_client.utils.errors import handle_graphql_error
from caido_sdk_client.utils.list import ListBuilder, ListBuilderVars

ReplaySessionFragment = (
    ReplaySessionHttpMeta | ReplaySessionWsMeta | ReplaySessionPipelineMeta
)
ReplaySessionVersionedFragment = Versioned[ReplaySessionFragment]


def _session(data: object) -> ReplaySessionFragment:
    if isinstance(
        data, (ReplaySessionHttpMeta, ReplaySessionWsMeta, ReplaySessionPipelineMeta)
    ):
        return data
    typename = getattr(data, "typename", type(data).__name__)
    raise ValueError(f"Unsupported replay session type: {typename}")


def _entry(data: object) -> ReplayEntryFragment:
    if isinstance(
        data,
        (
            ReplayEntryHttpFull,
            ReplayEntryWsFull,
            ReplayEntryFullReplayEntryHttpPipeline,
        ),
    ):
        return data
    typename = getattr(data, "typename", type(data).__name__)
    raise ValueError(f"Unsupported replay entry type: {typename}")


def _map_request_source(
    request_source: CreateReplaySessionFromId | CreateReplaySessionFromRaw | None,
) -> dict[str, object] | None:
    if request_source is None:
        return None
    if isinstance(request_source, CreateReplaySessionFromId):
        return {"id": str(request_source.id)}
    return {
        "raw": {
            "connectionInfo": {
                "host": request_source.connection.host,
                "port": request_source.connection.port,
                "isTLS": request_source.connection.is_tls,
                "SNI": request_source.connection.sni,
            },
            "raw": encode_blob(request_source.raw),
        }
    }


def _empty_connection() -> ConnectionQueryResult[ReplayEntry]:
    return ConnectionQueryResult(
        page_info=PageInfo(
            has_next_page=False,
            has_previous_page=False,
            start_cursor=None,
            end_cursor=None,
        ),
        edges=[],
    )


class ReplaySessionsListBuilder(ListBuilder["ReplaySession", None, None]):
    """List builder for replay sessions."""

    async def _query(
        self, vars: ListBuilderVars[None, None]
    ) -> ConnectionQueryResult[ReplaySession]:
        variables = {
            "first": vars.first,
            "after": vars.after,
            "last": vars.last,
            "before": vars.before,
        }

        raw = await self._graphql.query(
            ReplaySessions.Meta.document, variables=variables
        )
        model = ReplaySessions.model_validate(raw)
        return ConnectionQueryResult(
            page_info=map_to_page_info(model.replaySessions.pageInfo),
            edges=[
                Edge(
                    cursor=Cursor(edge.cursor),
                    node=ReplaySession(
                        self._graphql,
                        versioned(TransportVersion.V0_59_1, _session(edge.node)),
                    ),
                )
                for edge in model.replaySessions.edges
            ],
        )


class ReplaySessionEntriesListBuilder(ListBuilder[ReplayEntry, None, None]):
    """List builder for replay session entries."""

    def __init__(self, graphql: GraphQLClient, session_id: IdLike) -> None:
        super().__init__(graphql)
        self._session_id = str(session_id)
        self._include_replay_raw = True
        self._include_request_raw = True
        self._include_response_raw = True

    def include_raw(
        self, options: bool | dict[str, bool] | None = None
    ) -> ReplaySessionEntriesListBuilder:
        if options is None:
            return self
        if isinstance(options, bool):
            self._include_replay_raw = options
            self._include_request_raw = options
            self._include_response_raw = options
        else:
            self._include_replay_raw = options.get("replay", True)
            self._include_request_raw = options.get("request", True)
            self._include_response_raw = options.get("response", True)
        return self

    async def _query(
        self, vars: ListBuilderVars[None, None]
    ) -> ConnectionQueryResult[ReplayEntry]:
        variables = {
            "id": self._session_id,
            "first": vars.first,
            "after": vars.after,
            "last": vars.last,
            "before": vars.before,
            "includeReplayRaw": self._include_replay_raw,
            "includeRequestRaw": self._include_request_raw,
            "includeResponseRaw": self._include_response_raw,
        }
        raw = await self._graphql.query(
            ReplaySessionEntries.Meta.document, variables=variables
        )
        session = ReplaySessionEntries.model_validate(raw).replaySession
        if isinstance(
            session, ReplaySessionEntriesReplaysessionBaseReplaySessionHttpPipeline
        ):
            raise OtherUserError(
                "INTERNAL",
                "Pipeline replay sessions are not supported yet",
            )
        if not isinstance(
            session,
            (
                ReplaySessionEntriesReplaysessionBaseReplaySessionHttp,
                ReplaySessionEntriesReplaysessionBaseReplaySessionWs,
            ),
        ):
            return _empty_connection()
        connection = session.entries
        return ConnectionQueryResult(
            page_info=map_to_page_info(connection.pageInfo),
            edges=[
                Edge(
                    cursor=Cursor(edge.cursor),
                    node=ReplayEntry(
                        self._graphql,
                        versioned(TransportVersion.V0_59_1, _entry(edge.node)),
                    ),
                )
                for edge in connection.edges
            ],
        )


class ReplaySession:
    """Replay session."""

    def __init__(
        self,
        graphql: GraphQLClient,
        fragment: ReplaySessionVersionedFragment,
        entry_sdk: ReplayEntrySDK | None = None,
    ) -> None:
        self._graphql = graphql
        self._entry_sdk = entry_sdk or ReplayEntrySDK(graphql)
        match fragment.version:
            case TransportVersion.V0_59_1:
                data = fragment.data
                self.id = Id(data.id)
                self.name = data.name
                self.collection_id = Id(data.collection.id)
                self.active_entry_id = (
                    Id(data.activeEntry.id) if data.activeEntry is not None else None
                )

    def entries(self) -> ReplaySessionEntriesListBuilder:
        return ReplaySessionEntriesListBuilder(self._graphql, self.id)

    async def set_active_entry(self, entry_id: IdLike) -> ReplaySession:
        raw = await self._graphql.mutation(
            SetActiveReplaySessionEntry.Meta.document,
            variables={"id": str(self.id), "entryId": str(entry_id)},
        )
        session = SetActiveReplaySessionEntry.model_validate(
            raw
        ).setActiveReplaySessionEntry.session
        if session is None:
            return self
        return ReplaySession(
            self._graphql,
            versioned(TransportVersion.V0_59_1, _session(session)),
            self._entry_sdk,
        )


class ReplaySessionSDK:
    """SDK for replay sessions."""

    def __init__(
        self,
        graphql: GraphQLClient,
        entries: ReplayEntrySDK | None = None,
    ) -> None:
        self._graphql = graphql
        self._entries = entries or ReplayEntrySDK(graphql)

    def list(self) -> ReplaySessionsListBuilder:
        return ReplaySessionsListBuilder(self._graphql)

    async def get(self, id: IdLike) -> ReplaySession | None:
        raw = await self._graphql.query(
            ReplaySessionOp.Meta.document, variables={"id": str(id)}
        )
        session = ReplaySessionOp.model_validate(raw).replaySession
        if session is None:
            return None
        return ReplaySession(
            self._graphql,
            versioned(TransportVersion.V0_59_1, _session(session)),
            self._entries,
        )

    async def create(
        self, options: CreateReplaySessionOptions | None = None
    ) -> ReplaySession:
        opts = options or CreateReplaySessionOptions()
        input_data: dict[str, object] = {"kind": "HTTP"}
        if opts.collection_id is not None:
            input_data["collectionId"] = str(opts.collection_id)
        request_source = _map_request_source(opts.request_source)
        if request_source is not None:
            input_data["requestSource"] = request_source

        raw = await self._graphql.mutation(
            CreateReplaySession.Meta.document,
            variables={"input": input_data},
        )
        payload = CreateReplaySession.model_validate(raw).createReplaySession
        if payload.error is not None:
            handle_graphql_error(cast(AllErrors, payload.error))
        if payload.session is None:
            raise MissingExpectedValueError("createReplaySession.session")
        return ReplaySession(
            self._graphql,
            versioned(TransportVersion.V0_59_1, _session(payload.session)),
            self._entries,
        )

    async def delete(self, ids: builtins.list[IdLike]) -> None:
        await self._graphql.mutation(
            DeleteReplaySessions.Meta.document,
            variables={"ids": [str(id) for id in ids]},
        )

    async def move(self, id: IdLike, collection_id: IdLike) -> ReplaySession:
        raw = await self._graphql.mutation(
            MoveReplaySession.Meta.document,
            variables={"id": str(id), "collectionId": str(collection_id)},
        )
        session = MoveReplaySession.model_validate(raw).moveReplaySession.session
        if session is None:
            raise MissingExpectedValueError("moveReplaySession.session")
        return ReplaySession(
            self._graphql,
            versioned(TransportVersion.V0_59_1, _session(session)),
            self._entries,
        )

    async def rename(self, id: IdLike, name: str) -> ReplaySession:
        raw = await self._graphql.mutation(
            RenameReplaySession.Meta.document,
            variables={"id": str(id), "name": name},
        )
        session = RenameReplaySession.model_validate(raw).renameReplaySession.session
        if session is None:
            raise MissingExpectedValueError("renameReplaySession.session")
        return ReplaySession(
            self._graphql,
            versioned(TransportVersion.V0_59_1, _session(session)),
            self._entries,
        )

    async def set_active_entry(self, session_id: IdLike, entry_id: IdLike) -> None:
        await self._graphql.mutation(
            SetActiveReplaySessionEntry.Meta.document,
            variables={"id": str(session_id), "entryId": str(entry_id)},
        )
