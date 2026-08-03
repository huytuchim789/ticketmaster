from __future__ import annotations

import logging

import redis
from redis.exceptions import RedisError

from domain.interfaces.services.seat_bus import SeatEventBus

logger = logging.getLogger(__name__)


class RedisSeatEventBus:
    """Publish seat changes to a ``seats:{event_id}`` channel (best-effort).

    Publishing happens after the DB commit, so a Redis failure never rolls back
    the booking — the update is simply lost and clients fall back to polling.
    """

    def __init__(self, client: redis.Redis) -> None:
        self._client = client

    def publish(self, event_id: str, ticket_id: str, status: str) -> None:
        channel = f"seats:{event_id}"
        try:
            self._client.publish(channel, f"{ticket_id}:{status}")
        except (RedisError, OSError):
            logger.warning("seat bus: failed to publish to %s (Redis unavailable)", channel)


class NoopSeatEventBus:
    """Degraded bus used when Redis is not configured (tests, dev without Redis)."""

    def publish(self, event_id: str, ticket_id: str, status: str) -> None:
        pass


def build_seat_event_bus(url: str, *, client: redis.Redis | None = None) -> SeatEventBus:
    """Create the seat bus adapter. Without Redis, degrade to a no-op."""
    if not url:
        return NoopSeatEventBus()
    if client is None:
        client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_timeout=1,
            socket_connect_timeout=1,
        )
    return RedisSeatEventBus(client)
