import argparse
import asyncio
from datetime import datetime, timezone

from sqlalchemy import select, update

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.db.session import AsyncSessionLocal, engine
from app.models.user import RefreshToken, User


async def seed_admin() -> None:
    settings = get_settings()
    target_username = settings.ADMIN_USERNAME.strip()
    target_password = settings.ADMIN_PASSWORD

    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(User).where(User.username == target_username))
            existing = result.scalar_one_or_none()

            if existing is not None:
                password_matches = verify_password(target_password, existing.password_hash)
                if password_matches and existing.role == "admin" and existing.is_active:
                    print(
                        f"[seed-admin] Admin user '{existing.username}' already up to date (id={existing.id})."
                    )
                    return

                existing.password_hash = hash_password(target_password)
                existing.role = "admin"
                existing.is_active = True
                now = datetime.now(timezone.utc)
                await db.execute(
                    update(RefreshToken)
                    .where(RefreshToken.user_id == existing.id, RefreshToken.revoked_at.is_(None))
                    .values(revoked_at=now)
                )
                await record_audit_log(
                    db,
                    actor_user_id=existing.id,
                    actor_role="admin",
                    action="system.sync_admin",
                    target_type="user",
                    target_id=str(existing.id),
                    details={"username": existing.username, "updated": ["password"]},
                )
                await db.commit()
                print(
                    f"[seed-admin] Synced updated .env credentials for admin user '{existing.username}' (id={existing.id})."
                )
                return

            # Check if an initial admin exists under a previous ADMIN_USERNAME so .env renames sync cleanly
            admin_res = await db.execute(
                select(User).where(User.role == "admin").order_by(User.created_at.asc()).limit(1)
            )
            primary_admin = admin_res.scalar_one_or_none()
            if primary_admin is not None:
                previous_username = primary_admin.username
                updated_fields = ["username"]
                primary_admin.username = target_username
                primary_admin.is_active = True
                if not verify_password(target_password, primary_admin.password_hash):
                    primary_admin.password_hash = hash_password(target_password)
                    updated_fields.append("password")

                now = datetime.now(timezone.utc)
                await db.execute(
                    update(RefreshToken)
                    .where(RefreshToken.user_id == primary_admin.id, RefreshToken.revoked_at.is_(None))
                    .values(revoked_at=now)
                )
                await record_audit_log(
                    db,
                    actor_user_id=primary_admin.id,
                    actor_role="admin",
                    action="system.sync_admin",
                    target_type="user",
                    target_id=str(primary_admin.id),
                    details={
                        "previous_username": previous_username,
                        "username": target_username,
                        "updated": updated_fields,
                    },
                )
                await db.commit()
                print(
                    f"[seed-admin] Synced admin user '{previous_username}' -> '{target_username}' from .env (id={primary_admin.id})."
                )
                return

            admin = User(
                username=target_username,
                email=settings.INITIAL_ADMIN_EMAIL,
                password_hash=hash_password(target_password),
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
    finally:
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
