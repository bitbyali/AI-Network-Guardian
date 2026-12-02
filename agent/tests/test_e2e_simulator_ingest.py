import secrets
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select, text

from ainguard_agent.buffer import RingBuffer
from ainguard_agent.signer import derive_signing_key
from ainguard_agent.simulator import (
    SyntheticTelemetryGenerator,
    provision_dev_synthetic_server,
)
from ainguard_agent.transport import HMACTransport
from app.core.config import get_settings
from app.db.session import AsyncSessionLocal, close_redis_client, engine, get_redis_client
from app.main import app
from app.models.user import User
from app.core.security import hash_password


async def test_e2e_backdated_sample_and_synthetic_fault_stream() -> None:
    """
    End-to-end integration test verifying:
    1. Auto-provisioning a `[DEV/SYNTHETIC]` (`sim-dev-*`) server through real Cookie + CSRF auth.
    2. Sending a buffered sample whose payload `ts` is 5 minutes old while signed with fresh
       send-time HMAC headers -> accepted (`202`) and stored at its exact original 5m-old `ts`.
    3. Streaming synthetic `normal`, `cpu_spike`, and `syn_flood` samples through `HMACTransport`
       and reading aggregated buckets back via TimescaleDB `time_bucket()`.
    """
    settings = get_settings()
    redis = get_redis_client()
    await redis.flushdb()

    # Ensure dev admin exists
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(User).where(User.username == settings.INITIAL_ADMIN_USERNAME)
        )
        if res.scalar_one_or_none() is None:
            db.add(
                User(
                    username=settings.INITIAL_ADMIN_USERNAME,
                    email=settings.INITIAL_ADMIN_EMAIL,
                    password_hash=hash_password(settings.INITIAL_ADMIN_PASSWORD),
                    role="admin",
                    preferred_locale="en",
                    is_active=True,
                )
            )
            await db.commit()

    asgi_transport = httpx.ASGITransport(app=app)
    slug = f"sim-dev-e2e-{secrets.token_hex(3)}"

    try:
        async with httpx.AsyncClient(
            transport=asgi_transport,
            base_url="http://testserver",
            follow_redirects=False,
        ) as admin_client:
            server_id, agent_token = await provision_dev_synthetic_server(
                admin_client,
                admin_username=settings.INITIAL_ADMIN_USERNAME,
                admin_password=settings.INITIAL_ADMIN_PASSWORD,
                slug=slug,
            )

            # Separate cookie-free HTTP client representing the standalone remote monitoring agent
            async with httpx.AsyncClient(
                transport=asgi_transport,
                base_url="http://testserver",
                follow_redirects=False,
            ) as raw_agent_client:
                ring_buf = RingBuffer(max_samples=500)
                hmac_transport = HMACTransport(
                    backend_url="http://testserver",
                    server_id=server_id,
                    signing_key=derive_signing_key(agent_token),
                    buffer=ring_buf,
                    max_drain_per_cycle=25,
                    client=raw_agent_client,
                )
                gen = SyntheticTelemetryGenerator(seed=2026)

                # A) Backdated sample (5 minutes old observation `ts`, fresh send-time HMAC signature)
                now_utc = datetime.now(timezone.utc).replace(microsecond=0)
                backdated_ts = now_utc - timedelta(minutes=5)
                backdated_sample = gen.next_sample("normal", ts=backdated_ts)
                ring_buf.push(backdated_sample.to_json_bytes())

                # B) Live fault samples (`cpu_spike` and `syn_flood`)
                ring_buf.push(
                    gen.next_sample("cpu_spike", ts=now_utc - timedelta(seconds=20)).to_json_bytes()
                )
                ring_buf.push(
                    gen.next_sample("syn_flood", ts=now_utc - timedelta(seconds=10)).to_json_bytes()
                )

                accepted = await hmac_transport.flush_cycle()
                assert accepted == 3
                assert len(ring_buf) == 0

            # Verify exact backdated `ts` was persisted in TimescaleDB hypertable
            async with AsyncSessionLocal() as db:
                row = (
                    await db.execute(
                        text(
                            "SELECT MIN(ts) AS oldest_ts, COUNT(*) AS cnt "
                            "FROM server_metrics WHERE server_id = :sid"
                        ),
                        {"sid": server_id},
                    )
                ).mappings().one()
                assert row["cnt"] == 3
                assert row["oldest_ts"] == backdated_ts

            # Verify historical TimescaleDB time_bucket() API reflects both backdated & fault samples
            series_resp = await admin_client.get(
                f"/api/v1/servers/{server_id}/metrics?bucket=1m&lookback_minutes=15"
            )
            assert series_resp.status_code == 200
            points = series_resp.json()["points"]
            assert len(points) >= 2
            max_syn_across_buckets = max(p["sock_syn_recv_max"] for p in points)
            assert max_syn_across_buckets >= 650
    finally:
        await close_redis_client()
        await engine.dispose()
