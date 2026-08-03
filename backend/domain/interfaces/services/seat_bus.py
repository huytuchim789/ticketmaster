from typing import Protocol


class SeatEventBus(Protocol):
    """Fan-out of seat status changes to live viewers.

    Publishers (booking create/cancel/payment, the sweeper) call ``publish``
    after the DB transaction has committed. Subscribers (SSE endpoints) receive
    the messages over Redis pub/sub, so every app process can notify the
    clients connected to it.
    """

    def publish(self, event_id: str, ticket_id: str, status: str) -> None: ...
