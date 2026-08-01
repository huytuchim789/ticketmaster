from fastapi import FastAPI

from interfaces.api.exception_handlers import register_exception_handlers
from interfaces.api.v1.auth import router as auth_router
from interfaces.api.v1.me import router as me_router


def create_app() -> FastAPI:
    app = FastAPI(title="Ticketmaster API", version="0.1.0")

    register_exception_handlers(app)

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(me_router, prefix="/api/v1")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
