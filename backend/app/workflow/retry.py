"""A small async retry decorator with exponential backoff.

Used to make each per-lender evaluation step resilient to transient failures. This is
the same retry semantics a Hatchet step would declare via ``retries=`` / backoff — kept
as a standalone decorator so the workflow is portable to Hatchet without rewrites.
"""
from __future__ import annotations

import asyncio
import functools
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


def with_retry(
    attempts: int = 3,
    base_delay: float = 0.05,
    backoff: float = 2.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[..., Awaitable[T]]], Callable[..., Awaitable[T]]]:
    """Retry an async function up to ``attempts`` times with exponential backoff."""

    def decorator(fn: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        @functools.wraps(fn)
        async def wrapper(*args: object, **kwargs: object) -> T:
            delay = base_delay
            last_exc: BaseException | None = None
            for attempt in range(1, attempts + 1):
                try:
                    return await fn(*args, **kwargs)
                except exceptions as exc:  # noqa: BLE001 - intentional broad retry
                    last_exc = exc
                    if attempt == attempts:
                        break
                    await asyncio.sleep(delay)
                    delay *= backoff
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator
