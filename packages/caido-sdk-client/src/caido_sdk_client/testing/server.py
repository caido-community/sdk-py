"""Local HTTP server that records requests, for unit tests."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from aiohttp import web


@dataclass(frozen=True, slots=True)
class RecordedRequest:
    path: str
    headers: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class TestServer:
    __test__ = False

    requests: list[RecordedRequest]
    upgrade: asyncio.Future[Mapping[str, str]]
    url: str


_runners: list[web.AppRunner] = []


class _SilentLogger:
    def debug(self, message: str, *args: Any) -> None: ...
    def info(self, message: str, *args: Any) -> None: ...
    def warn(self, message: str, *args: Any) -> None: ...
    def error(self, message: str, *args: Any) -> None: ...


silent_logger = _SilentLogger()


async def start_test_server(body: object, *, delay_ms: int = 0) -> TestServer:
    requests: list[RecordedRequest] = []
    upgrade: asyncio.Future[Mapping[str, str]] = (
        asyncio.get_running_loop().create_future()
    )

    async def handle(request: web.Request) -> web.StreamResponse:
        if request.headers.get("Upgrade", "").lower() == "websocket":
            if not upgrade.done():
                upgrade.set_result(request.headers)
            return web.Response(status=400)
        requests.append(RecordedRequest(path=request.path, headers=request.headers))
        await asyncio.sleep(delay_ms / 1000)
        return web.json_response(text=json.dumps(body))

    app = web.Application()
    app.router.add_route("*", "/{path:.*}", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    _runners.append(runner)

    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = runner.addresses[0][1]

    return TestServer(
        requests=requests, upgrade=upgrade, url=f"http://127.0.0.1:{port}"
    )


async def stop_test_servers() -> None:
    for runner in _runners:
        await runner.cleanup()
    _runners.clear()
