"""Conversion helpers for replay WebSocket message GraphQL fragments."""

from __future__ import annotations

from datetime import datetime

from caido_sdk_client.graphql.__generated__.schema import (
    ReplayWsMessageFull,
    StreamWsMessageFormat,
)
from caido_sdk_client.transport.latest.convert.blob import decode_blob
from caido_sdk_client.types.replay_session import (
    ReplayWsMessage,
    ReplayWsMessageDirection,
    ReplayWsMessageFormat,
)
from caido_sdk_client.types.strings import Id


def map_to_replay_ws_message(node: ReplayWsMessageFull) -> ReplayWsMessage | None:
    """Convert a ReplayWsMessageFull fragment to a public ReplayWsMessage.

    Returns None for control frames and formats this SDK does not know.
    """
    format = _map_to_replay_ws_message_format(node.head.format)
    if format is None:
        return None
    return ReplayWsMessage(
        id=Id(node.id),
        direction=ReplayWsMessageDirection(node.head.direction.value),
        format=format,
        raw=decode_blob(node.head.raw),
        created_at=datetime.fromtimestamp(node.head.createdAt / 1000.0),
    )


def _map_to_replay_ws_message_format(
    format: StreamWsMessageFormat,
) -> ReplayWsMessageFormat | None:
    match format:
        case StreamWsMessageFormat.TEXT:
            return ReplayWsMessageFormat.TEXT
        case StreamWsMessageFormat.BINARY:
            return ReplayWsMessageFormat.BINARY
        case (
            StreamWsMessageFormat.CLOSE
            | StreamWsMessageFormat.PING
            | StreamWsMessageFormat.PONG
        ):
            return None
        case _:
            return None
