"""Async iterable helpers."""

from __future__ import annotations

from collections.abc import AsyncIterable, AsyncIterator, Callable, Coroutine
from typing import TypeVar

T = TypeVar("T")


async def filter_async_iterable(
    f: Callable[[T], bool | Coroutine[object, object, bool]],
    source: AsyncIterable[T],
) -> AsyncIterator[T]:
    """Filter an async iterable. f(item) may be sync or async."""
    async for item in source:
        pred = f(item)
        if hasattr(pred, "__await__"):
            pred = await pred
        if pred:
            yield item
