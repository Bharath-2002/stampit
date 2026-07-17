"""Test harness: isolated Postgres, ASGI client, and a fake Google verifier.

Uses a per-test async engine (bound to that test's event loop) plus a clean
schema, so tests never bleed state or cross event loops.
"""

import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://bharaths@localhost:5432/stampit_test"
)
os.environ.setdefault("JWT_SECRET", "test-secret-key-that-is-long-enough-32b+")
os.environ.setdefault("ADMIN_EMAILS", "admin@example.com")
os.environ.setdefault("EMAIL_BACKEND", "log")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from stampit.api import deps  # noqa: E402
from stampit.api.main import create_app  # noqa: E402
from stampit.entities import Base  # noqa: E402
from stampit.services.config import get_settings  # noqa: E402
from stampit.services.google_oauth import GoogleClaims  # noqa: E402

_TABLES = (
    "reactions, stamp_views, collection_stamps, collections, "
    "stamps, friendships, users"
)


class FakeGoogle:
    """Stand-in for GoogleOAuthService. Tests set `.next` before /auth/google."""

    def __init__(self) -> None:
        self.next: GoogleClaims | None = None

    def verify(self, token: str) -> GoogleClaims:
        assert self.next is not None, "set google.next before logging in"
        return self.next


class FakeStorage:
    """Stand-in for StorageService — records uploads, returns a fake URL."""

    def __init__(self) -> None:
        self.uploads: list[tuple[str, str, int]] = []

    async def store_image(self, bucket: str, path: str, raw: bytes, **opts) -> str:
        self.uploads.append((bucket, path, len(raw)))
        return f"https://cdn.test/{bucket}/{path}"


@pytest_asyncio.fixture
async def engine():
    settings = get_settings()
    eng = create_async_engine(
        settings.database_url,
        poolclass=NullPool,
        connect_args={"statement_cache_size": 0},
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text(f"TRUNCATE {_TABLES} RESTART IDENTITY CASCADE"))
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def app(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    application = create_app()
    fake = FakeGoogle()

    async def _session_override():
        async with maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    storage = FakeStorage()
    application.dependency_overrides[deps.get_session] = _session_override
    application.dependency_overrides[deps.get_google_oauth] = lambda: fake
    application.dependency_overrides[deps.get_storage] = lambda: storage
    application.state.fake_google = fake
    application.state.fake_storage = storage
    yield application


@pytest_asyncio.fixture
async def google(app):
    return app.state.fake_google


@pytest_asyncio.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
