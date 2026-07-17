"""FastAPI application factory and entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from stampit.api.errors import register_error_handlers
from stampit.api.routers import (
    admin,
    auth,
    collections,
    feed,
    friendships,
    stamps,
    users,
    waitlist,
)
from stampit.services.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_error_handlers(app)

    app.include_router(auth.router)
    app.include_router(waitlist.router)
    app.include_router(admin.router)
    app.include_router(users.router)
    app.include_router(friendships.router)
    app.include_router(stamps.router)
    app.include_router(collections.router)
    app.include_router(feed.router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
