import asyncio
import json

from infrastructure.events.sse import format_event, stream_channel


class TestFormatEvent:
    def test_encodes_event_and_json_data(self) -> None:
        raw = format_event("seat_changed", {"ticketId": "tkt-1", "status": "reserved"})

        lines = raw.strip().split("\n")
        assert lines[0] == "event: seat_changed"
        assert json.loads(lines[1].split("data: ", 1)[1]) == {
            "ticketId": "tkt-1",
            "status": "reserved",
        }
        assert raw.endswith("\n\n")


class TestStreamChannel:
    def test_degrades_to_heartbeat_without_redis(self, monkeypatch) -> None:
        monkeypatch.setattr("infrastructure.events.sse.settings.redis_url", "")

        async def first_item() -> str:
            return await anext(stream_channel("seats:evt-1"))

        assert asyncio.run(first_item()) == ": ping\n\n"
