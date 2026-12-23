"""Tests for the Replay SDK."""

from __future__ import annotations

import asyncio

import pytest
from caido_sdk_client import Client
from caido_sdk_client.types import (
    ConnectionInfoInput,
    CreateReplaySessionHttpOptions,
    CreateReplaySessionPipelineOptions,
    CreateReplaySessionWsOptions,
    ReplayRequestSourceRaw,
    ReplaySendOptions,
    ReplaySessionKind,
)

from tests.utils import create_mock_replay_session, instance_request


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
    request = instance_request("/health")
    source = ReplayRequestSourceRaw(raw=request.raw, connection=request.connection)
    http = await caido.replay.session.create(
        CreateReplaySessionHttpOptions(request=source)
    )
    ws = await caido.replay.session.create(CreateReplaySessionWsOptions(request=source))
    pipeline = await caido.replay.session.create(CreateReplaySessionPipelineOptions())

    http_session = await caido.replay.session.get(http.id)
    assert http_session is not None
    assert http_session.kind == ReplaySessionKind.HTTP
    ws_session = await caido.replay.session.get(ws.id)
    assert ws_session is not None
    assert ws_session.kind == ReplaySessionKind.WS
    pipeline_session = await caido.replay.session.get(pipeline.id)
    assert pipeline_session is not None
    assert pipeline_session.kind == ReplaySessionKind.PIPELINE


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
