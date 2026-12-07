import secrets
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal, close_redis_client, engine, get_redis_client
from app.main import app
from app.models.user import User


@pytest.fixture
async def test_users() -> dict[str, tuple[str, str]]:
    """Ensure deterministic admin and viewer test accounts exist."""
    settings = get_settings()
    admin_pw = settings.INITIAL_ADMIN_PASSWORD
    viewer_username = f"viewer_{secrets.token_hex(4)}"
    viewer_pw = "ViewerPass#2026!Safe"

    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(User).where(User.username == settings.INITIAL_ADMIN_USERNAME)
        )
        admin = res.scalar_one_or_none()
        if admin is None:
            admin = User(
                username=settings.INITIAL_ADMIN_USERNAME,
                email=settings.INITIAL_ADMIN_EMAIL,
                password_hash=hash_password(admin_pw),
                role="admin",
                preferred_locale="en",
                is_active=True,
            )
            db.add(admin)

        viewer = User(
            username=viewer_username,
            email=f"{viewer_username}@ainguard.local",
            password_hash=hash_password(viewer_pw),
            role="viewer",
            preferred_locale="fa",
            is_active=True,
        )
        db.add(viewer)
        await db.commit()

    return {
        "admin": (settings.INITIAL_ADMIN_USERNAME, admin_pw),
        "viewer": (viewer_username, viewer_pw),
    }


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture(autouse=True)
async def flush_redis() -> AsyncGenerator[None, None]:
    redis = get_redis_client()
    await redis.flushdb()
    yield
    # Teardown may run after pytest-asyncio has closed the event loop; guard
    # against "Event loop is closed" so teardown never masks a real failure.
    try:
        await redis.aclose()
    except RuntimeError:
        pass

