from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from interfaces.api.exception_handlers import register_exception_handlers
from interfaces.api.v1.auth import router as auth_router
from interfaces.api.v1.events import router as events_router
from interfaces.api.v1.me import router as me_router
from interfaces.api.v1.performers import router as performers_router
from interfaces.api.v1.venues import router as venues_router


def create_app() -> FastAPI:
    app = FastAPI(title="Ticketmaster API", version="0.1.0")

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

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
