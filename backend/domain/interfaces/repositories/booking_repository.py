from __future__ import annotations

from typing import TYPE_CHECKING, Protocol
from uuid import UUID

if TYPE_CHECKING:
    from infrastructure.database.models import Booking as BookingModel


class BookingRepository(Protocol):
    """Port for booking persistence. Implemented by
    ``infrastructure.database.repository.booking_repository``.
    """

    def save(self, booking: BookingModel) -> BookingModel: ...

    def add_and_flush(self, booking: BookingModel) -> None: ...

    def find_by_id(self, booking_id: UUID) -> BookingModel | None: ...

    def find_by_id_and_user(self, booking_id: UUID, user_id: UUID) -> BookingModel | None: ...

    def find_by_idempotency(self, user_id: UUID, idempotency_key: str) -> BookingModel | None: ...

    def find_by_payment_ref(self, payment_ref: str) -> BookingModel | None: ...

    def list_by_user(
        self, user_id: UUID, page: int, limit: int
    ) -> tuple[list[BookingModel], int]: ...

    def confirm(
        self, booking: BookingModel, payment_ref: str, payment_meta: dict
    ) -> BookingModel: ...

    def cancel(self, booking: BookingModel) -> BookingModel: ...

    def mark_expired(self, booking: BookingModel) -> BookingModel: ...

    def sweep_expired(self) -> int: ...
