import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from application.services.booking_sweeper import BookingSweeper
from application.services.event_cache import EventCache
from infrastructure.config import settings
from infrastructure.database.repository.booking_repository import BookingRepository
from infrastructure.database.repository.ticket_repository import TicketRepository
from infrastructure.database.session import SessionLocal
from interfaces.api.deps import (
    close_event_cache,
    get_event_cache,
    get_seat_event_bus,
)
from interfaces.api.exception_handlers import register_exception_handlers
from interfaces.api.v1.auth import router as auth_router
from interfaces.api.v1.bookings import (
    payments_router,
)
from interfaces.api.v1.bookings import (
    router as bookings_router,
)
from interfaces.api.v1.events import router as events_router
from interfaces.api.v1.me import router as me_router
from interfaces.api.v1.performers import router as performers_router
from interfaces.api.v1.venues import router as venues_router

logger = logging.getLogger(__name__)


async def _run_sweep_loop() -> None:
    sweeper = BookingSweeper(
        SessionLocal, TicketRepository, BookingRepository, bus=get_seat_event_bus()
    )
    interval = settings.sweep_interval_seconds
    while True:
        await asyncio.sleep(interval)
        try:
            await asyncio.to_thread(sweeper.sweep)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("booking sweeper task crashed (will retry)")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    sweep_task = asyncio.create_task(_run_sweep_loop())
    yield
    sweep_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await sweep_task
    close_event_cache()


def create_app() -> FastAPI:
    app = FastAPI(title="Ticketmaster API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(me_router, prefix="/api/v1")
    app.include_router(venues_router, prefix="/api/v1")
    app.include_router(performers_router, prefix="/api/v1")
    app.include_router(events_router, prefix="/api/v1")
    app.include_router(bookings_router, prefix="/api/v1")
    app.include_router(payments_router, prefix="/api/v1")

    @app.get("/health")
    def health(cache: EventCache = Depends(get_event_cache)) -> dict:
        return {
            "status": "ok",
            "cache": {"healthy": cache.healthy(), "stats": cache.stats()},
        }

    return app


app = create_app()
