from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable

from redis.asyncio import Redis

from infrastructure.config import settings

HEARTBEAT_INTERVAL_SECONDS = 15.0

_async_client: Redis | None = None
_client_lock: asyncio.Lock | None = None


def _lock() -> asyncio.Lock:
    global _client_lock
    if _client_lock is None:
        _client_lock = asyncio.Lock()
    return _client_lock


async def _get_async_client() -> Redis | None:
    """Lazily build one async Redis client per process (shared by streams)."""
    global _async_client
    if not settings.redis_url:
        return None
    if _async_client is None:
        async with _lock():
            if _async_client is None:
                _async_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _async_client


def format_event(event: str, data: object) -> str:
    """Encode a single SSE event (``event: <name>`` + ``data: <json>``)."""
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


async def stream_channel(
    channel: str,
    formatter: Callable[[str], str] | None = None,
) -> AsyncIterator[str]:
    """Subscribe to a Redis channel and yield SSE-encoded messages.

    A heartbeat comment (``: ping``) is emitted when the channel is idle so
    proxies and clients keep the connection alive. When Redis is unavailable
    the stream degrades to heartbeats only.
    """
    client = await _get_async_client()
    if client is None:
        while True:
            yield ": ping\n\n"
            await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)

    pubsub = client.pubsub()
    await pubsub.subscribe(channel)
    try:
        while True:
            message = await pubsub.get_message(
                ignore_subscribe_messages=True,
                timeout=HEARTBEAT_INTERVAL_SECONDS,
            )
            data = message.get("data") if message is not None else None
            if isinstance(data, str):
                yield formatter(data) if formatter else data
            else:
                yield ": ping\n\n"
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
