"""Tests for the Replay SDK."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable
from typing import TypeVar

import pytest
from caido_sdk_client import Client, ReplaySessionPipeline, ReplayWsTask
from caido_sdk_client.types import (
    ConnectionInfoInput,
    CreateReplaySessionHttpOptions,
    CreateReplaySessionPipelineOptions,
    CreateReplaySessionWsOptions,
    PipelineStrategySequentialOptions,
    ReplayHttpRequestInput,
    ReplaySendOptions,
    ReplaySessionKind,
    ReplayWsMessage,
    ReplayWsMessageDirection,
)

from tests.utils import (
    create_mock_replay_session,
    instance_request,
    instance_source,
    open_echo_ws,
)

T = TypeVar("T")


async def collect(iterable: AsyncIterator[T]) -> list[T]:
    return [item async for item in iterable]


@pytest.fixture
async def echo_ws(
    caido: Client,
) -> AsyncGenerator[Callable[[], Awaitable[ReplayWsTask]], None]:
    """Open WebSockets to an echo server, closed when the test finishes."""
    opened: list[ReplayWsTask] = []

    async def open() -> ReplayWsTask:
        ws = await open_echo_ws(client=caido)
        opened.append(ws)
        return ws

    yield open
    for ws in opened:
        await ws.close()


@pytest.mark.usefixtures("test_project")
async def test_replay_session_send(caido: Client) -> None:
    """Send a request and return its response."""
    session = await create_mock_replay_session(client=caido)

    entry = await session.send(instance_request("/health?source=sdk"))

    assert entry.request is not None
    assert entry.request.path == "/health"
    assert entry.request.query == "source=sdk"
    assert entry.response is not None
    assert entry.response.status_code == 200
    fetched = await caido.replay.entry.get(entry.id, ReplaySessionKind.HTTP)
    assert fetched is not None
    assert fetched.id == entry.id
    assert await caido.replay.entry.get(entry.id, ReplaySessionKind.WS) is None


@pytest.mark.usefixtures("test_project")
async def test_replay_task_wait_survives_a_cancelled_wait(caido: Client) -> None:
    """Cancelling one wait() leaves the task for the next one."""
    session = await create_mock_replay_session(client=caido)
    task = await session.start(instance_request("/health"))

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(task.wait(), timeout=0)

    entry = await task.wait()
    assert entry.response is not None


@pytest.mark.usefixtures("test_project")
async def test_replay_session_create_each_kind(caido: Client) -> None:
    """Create a session of each kind."""
    source = instance_source("/health")
    http = await caido.replay.session.create(
        CreateReplaySessionHttpOptions(request=source)
    )
    ws = await caido.replay.session.create(CreateReplaySessionWsOptions(request=source))
    pipeline = await caido.replay.session.create(
        CreateReplaySessionPipelineOptions(requests=[instance_source("/health")])
    )

    http_session = await caido.replay.session.get(http.id)
    assert http_session is not None
    assert http_session.kind == ReplaySessionKind.HTTP
    ws_session = await caido.replay.session.get(ws.id)
    assert ws_session is not None
    assert ws_session.kind == ReplaySessionKind.WS
    pipeline_session = await caido.replay.session.get(pipeline.id)
    assert isinstance(pipeline_session, ReplaySessionPipeline)
    assert pipeline_session.settings is not None
    assert pipeline_session.settings.strategy == PipelineStrategySequentialOptions(
        abort_on_failure=False
    )


@pytest.mark.usefixtures("test_project")
async def test_replay_pipeline_send_in_order(caido: Client) -> None:
    """Send pipeline requests in order."""
    session = await caido.replay.session.create(
        CreateReplaySessionPipelineOptions(
            requests=[instance_source("/health?source=create")]
        )
    )

    entry = await session.send(
        [
            instance_source("/health?source=first"),
            instance_source("/health?source=second"),
        ]
    )

    assert [
        http.request.query if http.request is not None else None
        for http in entry.http_entries
    ] == ["source=first", "source=second"]
    assert [
        http.response.status_code if http.response is not None else None
        for http in entry.http_entries
    ] == [200, 200]


@pytest.mark.usefixtures("test_project")
async def test_replay_ws_exchange_messages(
    echo_ws: Callable[[], Awaitable[ReplayWsTask]],
) -> None:
    """Exchange messages over a WebSocket."""
    ws = await echo_ws()
    await ws.send_message("hello")
    reply: ReplayWsMessage | None = None
    async for message in ws.messages():
        if message.direction == ReplayWsMessageDirection.TO_CLIENT:
            reply = message
            break
    await ws.close()
    entry = await ws.wait()

    assert reply is not None
    assert reply.raw == b"hello"
    messages = [(message.direction, message.raw) for message in await entry.messages()]
    assert (ReplayWsMessageDirection.TO_SERVER, b"hello") in messages
    assert (ReplayWsMessageDirection.TO_CLIENT, b"hello") in messages


@pytest.mark.usefixtures("test_project")
async def test_replay_ws_messages_end_on_close(
    echo_ws: Callable[[], Awaitable[ReplayWsTask]],
) -> None:
    """End WebSocket messages once the WebSocket closes."""
    ws = await echo_ws()
    collected = asyncio.ensure_future(collect(ws.messages()))

    await ws.send_message("héllo 😀")
    await ws.close()

    messages = [(message.direction, message.raw) for message in await collected]
    assert (ReplayWsMessageDirection.TO_SERVER, "héllo 😀".encode()) in messages


@pytest.mark.usefixtures("test_project")
async def test_replay_ws_messages_of_own_websocket(
    echo_ws: Callable[[], Awaitable[ReplayWsTask]],
) -> None:
    """Only yield the messages of its own WebSocket."""
    first = await echo_ws()
    second = await echo_ws()
    collected = asyncio.ensure_future(collect(first.messages()))

    await first.send_message("first")
    await second.send_message("second")
    await second.close()
    await first.close()

    raws = [message.raw for message in await collected]
    assert b"first" in raws
    assert b"second" not in raws


@pytest.mark.usefixtures("test_project")
async def test_replay_session_send_large_body(caido: Client) -> None:
    """Send a request given as bytes larger than 150 KB."""
    session = await create_mock_replay_session(client=caido)
    connection = instance_request("/health").connection
    body = "a" * 500_000
    raw = "\r\n".join(
        [
            "POST /health HTTP/1.1",
            f"Host: {connection.host}:{connection.port}",
            f"Content-Length: {len(body)}",
            "",
            body,
        ]
    )

    entry = await session.send(
        ReplayHttpRequestInput(raw=raw.encode(), connection=connection)
    )

    assert entry.request is not None
    assert entry.request.path == "/health"


@pytest.mark.usefixtures("test_project")
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
async def test_replay_send_deprecated(caido: Client) -> None:
    """Send with the deprecated replay.send."""
    session = await create_mock_replay_session(client=caido)

    result = await caido.replay.send(  # ty: ignore[deprecated]
        session.id,
        ReplaySendOptions(  # ty: ignore[deprecated]
            raw=b"GET / HTTP/1.1\r\nHost: httpforever.com\r\n\r\n",
            connection=ConnectionInfoInput(
                host="httpforever.com",
                port=80,
                is_tls=False,
            ),
        ),
    )
    assert result.entry.request is not None
    assert result.entry.request.host == "httpforever.com"
    assert result.entry.request.port == 80
    assert result.entry.response is not None
    assert result.entry.response.status_code == 200
    assert result.entry.response.raw is not None
    assert b"A reliably insecure connection" in result.entry.response.raw
