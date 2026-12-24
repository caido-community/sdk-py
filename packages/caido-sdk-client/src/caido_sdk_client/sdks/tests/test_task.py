"""Tests for replay tasks."""

from __future__ import annotations

import asyncio

import pytest

from caido_sdk_client.sdks.replay_entry import ReplayEntryHttp
from caido_sdk_client.sdks.task import ReplayTask


class _Finished(Exception):
    """Raised by the fake task once its slow wait is over."""


class _SlowReplayTask(ReplayTask):
    def __init__(self) -> None:
        self._result = None

    async def _wait_for_entry(self) -> ReplayEntryHttp:
        await asyncio.sleep(0.2)
        raise _Finished


async def test_wait_survives_a_cancelled_wait() -> None:
    task = _SlowReplayTask()

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(task.wait(), timeout=0.05)

    with pytest.raises(_Finished):
        await task.wait()
