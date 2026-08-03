from unittest.mock import MagicMock

from redis.exceptions import RedisError

from infrastructure.events.redis_seat_bus import (
    NoopSeatEventBus,
    RedisSeatEventBus,
    build_seat_event_bus,
)


class TestRedisSeatEventBus:
    def test_publishes_to_event_channel(self) -> None:
        client = MagicMock()
        bus = RedisSeatEventBus(client)

        bus.publish("evt-1", "tkt-9", "reserved")

        client.publish.assert_called_once_with("seats:evt-1", "tkt-9:reserved")

    def test_swallows_redis_errors(self) -> None:
        client = MagicMock()
        client.publish.side_effect = RedisError("down")
        bus = RedisSeatEventBus(client)

        bus.publish("evt-1", "tkt-9", "reserved")  # must not raise


class TestNoopSeatEventBus:
    def test_publish_is_a_noop(self) -> None:
        NoopSeatEventBus().publish("evt-1", "tkt-9", "reserved")


class TestBuildSeatEventBus:
    def test_without_redis_returns_noop(self) -> None:
        assert isinstance(build_seat_event_bus(""), NoopSeatEventBus)

    def test_with_redis_returns_redis_bus(self) -> None:
        client = MagicMock()
        bus = build_seat_event_bus("redis://localhost:6379/0", client=client)
        assert isinstance(bus, RedisSeatEventBus)
