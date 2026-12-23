"""Types for replay sessions and send options."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Literal, TypeAlias, Union

from typing_extensions import deprecated

from caido_sdk_client.graphql.__generated__.schema import TaskStatus
from caido_sdk_client.types.network import ConnectionInfoInput
from caido_sdk_client.types.strings import Id, IdLike

if TYPE_CHECKING:
    from caido_sdk_client.sdks.replay_entry import (
        ReplayEntryHttp,
        ReplayEntryPipeline,
        ReplayEntryUnknown,
        ReplayEntryWs,
    )
    from caido_sdk_client.sdks.replay_session import (
        ReplaySessionHttp,
        ReplaySessionPipeline,
        ReplaySessionUnknown,
        ReplaySessionWs,
    )


class ReplaySessionKind(StrEnum):
    """Kind of replay session."""

    HTTP = "HTTP"
    WS = "WS"
    PIPELINE = "HTTP_PIPELINE"


AnyReplaySession: TypeAlias = Union[
    "ReplaySessionHttp",
    "ReplaySessionWs",
    "ReplaySessionPipeline",
    "ReplaySessionUnknown",
]
"""Replay session of any kind. Narrow it with `kind`."""

AnyReplayEntry: TypeAlias = Union[
    "ReplayEntryHttp",
    "ReplayEntryWs",
    "ReplayEntryPipeline",
    "ReplayEntryUnknown",
]
"""Replay entry of any kind. Narrow it with `kind`."""


@dataclass(frozen=True, slots=True)
class ReplayRange:
    """Byte range in a raw request, end excluded."""

    start: int
    end: int


@dataclass(frozen=True, slots=True)
class ReplayPrefixPreprocessor:
    """Add a prefix to the placeholder value."""

    value: str
    kind: Literal["prefix"] = "prefix"


@dataclass(frozen=True, slots=True)
class ReplaySuffixPreprocessor:
    """Add a suffix to the placeholder value."""

    value: str
    kind: Literal["suffix"] = "suffix"


@dataclass(frozen=True, slots=True)
class ReplayUrlEncodePreprocessor:
    """URL-encode the placeholder value."""

    non_ascii: bool
    charset: str | None = None
    kind: Literal["urlEncode"] = "urlEncode"


@dataclass(frozen=True, slots=True)
class ReplayWorkflowPreprocessor:
    """Run the placeholder value through a workflow."""

    workflow_id: IdLike
    kind: Literal["workflow"] = "workflow"


@dataclass(frozen=True, slots=True)
class ReplayEnvironmentPreprocessor:
    """Replace the placeholder value with an environment variable."""

    variable_name: str
    kind: Literal["environment"] = "environment"


ReplayPreprocessor: TypeAlias = (
    ReplayPrefixPreprocessor
    | ReplaySuffixPreprocessor
    | ReplayUrlEncodePreprocessor
    | ReplayWorkflowPreprocessor
    | ReplayEnvironmentPreprocessor
)
"""Transformation applied to a placeholder value before it is sent."""


@dataclass(frozen=True, slots=True)
class ReplayPlaceholder:
    """Part of a raw request replaced when it is sent."""

    input_range: ReplayRange
    output_range: ReplayRange
    preprocessors: list[ReplayPreprocessor] | None = None


@dataclass(frozen=True, slots=True)
class ReplayHttpRequestInput:
    """Raw request to send and where to send it."""

    raw: str | bytes
    connection: ConnectionInfoInput
    placeholders: list[ReplayPlaceholder] | None = None


@dataclass(frozen=True, slots=True)
class ReplayRequestSourceRaw:
    """Session request given as raw bytes and a connection."""

    raw: str | bytes
    connection: ConnectionInfoInput


@dataclass(frozen=True, slots=True)
class ReplayRequestSourceId:
    """Session request taken from the HTTP history."""

    request_id: IdLike


ReplayRequestSource: TypeAlias = ReplayRequestSourceRaw | ReplayRequestSourceId
"""Request a session starts from: a raw request, or a request from the HTTP history."""


@dataclass(frozen=True, slots=True)
class ReplaySessionHttpSettings:
    """Settings an HTTP session sends its requests with."""

    connection_close: bool
    update_content_length: bool
    strip_http2_connection_headers: bool


@dataclass(frozen=True, slots=True)
class ReplayHttpSendOptions:
    """Settings used for one send. Fields left out keep the session value."""

    connection_close: bool | None = None
    update_content_length: bool | None = None


@dataclass(frozen=True, slots=True)
class CreateReplaySessionHttpOptions:
    """Options for creating an HTTP replay session."""

    request: ReplayRequestSource
    collection_id: IdLike | None = None
    kind: Literal[ReplaySessionKind.HTTP] = ReplaySessionKind.HTTP


@dataclass(frozen=True, slots=True)
class CreateReplaySessionWsOptions:
    """Options for creating a WebSocket replay session."""

    request: ReplayRequestSource
    """The upgrade request that opens the WebSocket."""
    collection_id: IdLike | None = None
    kind: Literal[ReplaySessionKind.WS] = ReplaySessionKind.WS


class PipelineStrategy(StrEnum):
    """How a pipeline sends its requests."""

    SEQUENTIAL = "SEQUENTIAL"
    LAST_BYTE_SYNCHRONIZATION = "LAST_BYTE_SYNCHRONIZATION"
    SINGLE_PACKET_ATTACK = "SINGLE_PACKET_ATTACK"


class PipelineFailureBehavior(StrEnum):
    """What a synchronized pipeline does when some requests could not be prepared."""

    ABORT_ON_PARTIAL = "ABORT_ON_PARTIAL"
    FIRE_ON_PARTIAL = "FIRE_ON_PARTIAL"


@dataclass(frozen=True, slots=True)
class PipelineStrategySequentialOptions:
    """Send the requests one after another."""

    abort_on_failure: bool
    kind: Literal[PipelineStrategy.SEQUENTIAL] = PipelineStrategy.SEQUENTIAL


@dataclass(frozen=True, slots=True)
class PipelineStrategyLastByteSynchronizationOptions:
    """Send every request but its last byte, then the last bytes together."""

    failure_behavior: PipelineFailureBehavior
    kind: Literal[PipelineStrategy.LAST_BYTE_SYNCHRONIZATION] = (
        PipelineStrategy.LAST_BYTE_SYNCHRONIZATION
    )


@dataclass(frozen=True, slots=True)
class PipelineStrategySinglePacketAttackOptions:
    """Send the requests together in a single packet."""

    convert_to_http2: bool
    failure_behavior: PipelineFailureBehavior
    kind: Literal[PipelineStrategy.SINGLE_PACKET_ATTACK] = (
        PipelineStrategy.SINGLE_PACKET_ATTACK
    )


PipelineStrategyOptions: TypeAlias = (
    PipelineStrategySequentialOptions
    | PipelineStrategyLastByteSynchronizationOptions
    | PipelineStrategySinglePacketAttackOptions
)
"""Pipeline strategy and its options."""


@dataclass(frozen=True, slots=True)
class ReplaySessionPipelineSettings:
    """Settings a pipeline session sends its requests with."""

    strategy: PipelineStrategyOptions | None
    """None when Caido uses a strategy this version of the SDK does not know."""
    update_content_length: bool
    strip_http2_connection_headers: bool


@dataclass(frozen=True, slots=True)
class CreateReplaySessionPipelineOptions:
    """Options for creating a pipeline replay session."""

    requests: list[ReplayRequestSource]
    """Requests in the order they are sent."""
    strategy: PipelineStrategyOptions | None = None
    """Defaults to sequential, without aborting on failure."""
    collection_id: IdLike | None = None
    kind: Literal[ReplaySessionKind.PIPELINE] = ReplaySessionKind.PIPELINE


CreateReplaySessionOptions: TypeAlias = (
    CreateReplaySessionHttpOptions
    | CreateReplaySessionWsOptions
    | CreateReplaySessionPipelineOptions
)
"""Options for creating a replay session."""


class ReplayWsMessageDirection(StrEnum):
    """Where a WebSocket message went."""

    TO_SERVER = "SERVER"
    """Sent by the replay session to the server."""
    TO_CLIENT = "CLIENT"
    """Sent by the server to the replay session."""


class ReplayWsMessageFormat(StrEnum):
    """Kind of WebSocket message data."""

    TEXT = "TEXT"
    BINARY = "BINARY"


@dataclass(frozen=True, slots=True)
class ReplayWsMessage:
    """WebSocket message of a replay session."""

    id: Id
    direction: ReplayWsMessageDirection
    format: ReplayWsMessageFormat
    raw: bytes | None
    created_at: datetime


@deprecated(
    "Use `ReplayHttpRequestInput` and `ReplayHttpSendOptions` with `ReplaySessionHttp.send()`."
)
@dataclass(frozen=True, slots=True)
class ReplaySendSettings:
    """Settings for replay send."""

    connection_close: bool | None = None
    update_content_length: bool | None = None
    placeholders: list[ReplayPlaceholder] | None = None


@deprecated("Use `ReplayHttpRequestInput` with `ReplaySessionHttp.send()`.")
@dataclass(frozen=True, slots=True)
class ReplaySendOptions:
    """Options for replay.send(): raw request bytes and connection; optional settings."""

    raw: str | bytes
    connection: ConnectionInfoInput
    settings: ReplaySendSettings | None = None


@deprecated("Use the entry returned by `ReplaySessionHttp.send()`.")
@dataclass(frozen=True, slots=True)
class ReplaySendResult:
    """Result of replay.send() after task finishes."""

    entry: ReplayEntryHttp
    status: TaskStatus
    error: dict[str, str] | None = None
