import argparse
import asyncio

from sqlalchemy import select

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal, engine
from app.models.user import User


async def seed_admin() -> None:
    settings = get_settings()
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(User).where(User.username == settings.INITIAL_ADMIN_USERNAME)
        )
        existing = result.scalar_one_or_none()
        if existing is not None:
            print(
                f"[seed-admin] Admin user '{existing.username}' already exists (id={existing.id})."
            )
            return

        admin = User(
            username=settings.INITIAL_ADMIN_USERNAME,
            email=settings.INITIAL_ADMIN_EMAIL,
            password_hash=hash_password(settings.INITIAL_ADMIN_PASSWORD),
            role="admin",
            preferred_locale="en",
            is_active=True,
        )
        db.add(admin)
        await db.flush()

        await record_audit_log(
            db,
            actor_user_id=admin.id,
            actor_role="admin",
            action="system.seed_admin",
            target_type="user",
            target_id=str(admin.id),
            details={"username": admin.username},
        )
        await db.commit()
        print(f"[seed-admin] Created initial admin user '{admin.username}' (id={admin.id}).")

    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Network Guardian Administrative CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("seed-admin", help="Idempotently seed initial admin account from .env")

    args = parser.parse_args()
    if args.command == "seed-admin":
        asyncio.run(seed_admin())


if __name__ == "__main__":
    main()
