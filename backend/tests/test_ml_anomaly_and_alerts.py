import math
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal, get_redis_client
from app.models.audit_log import AuditLog
from app.models.metric import ServerMetric
from app.services.ml_service import score_server_metric_sample
from app.worker.ml_worker import drain_next_training_job
from ml.pipelines.registry import ModelIntegrityError


def _make_baseline_metric(server_id: uuid.UUID, ts: datetime, step: int) -> ServerMetric:
    wave = math.sin(step / 6.0)
    cpu = round(24.0 + 4.0 * wave, 2)
    return ServerMetric(
        ts=ts,
        server_id=server_id,
        cpu_pct=cpu,
        load_1m=round((cpu / 100.0) * 2.0, 3),
        ram_pct=round(45.0 + 1.0 * wave, 2),
        ram_used_mb=1843.0,
        disk_pct=32.0,
        uptime_sec=100_000 + step * 10,
        net_rx_bps=18_000_000.0 + 1_500_000.0 * wave,
        net_tx_bps=17_500_000.0 + 1_400_000.0 * wave,
        net_rx_pps=19_000.0,
        net_tx_pps=18_500.0,
        net_err_rate=0.0,
        net_drop_rate=0.0,  # Flat zero baseline -> MAD == 0
        sock_established=195 + int(10 * wave),
        sock_syn_recv=2,
        sock_time_wait=25,
        sock_close_wait=1,
        port_socket_counts={"443": {"established": 195, "syn_recv": 2, "time_wait": 25, "close_wait": 1}},
        tcp_latency_ms=18.5,
        tcp_jitter_ms=2.0,
        packet_loss_pct=0.0,  # Flat zero baseline -> MAD == 0
        dns_resolve_ms=9.2,
        service_states={"xray": "active"},
    )


async def test_phase2_coldstart_zeromad_dedup_iforest_lock_and_tamper_rejection(
    client: AsyncClient,
    test_users: dict[str, tuple[str, str]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ML_ARTIFACTS_DIR", str(tmp_path))

    admin_user, admin_pw = test_users["admin"]
    viewer_user, viewer_pw = test_users["viewer"]

    # 1. Login as admin and provision a server
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": admin_user, "password": admin_pw},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]
    csrf_headers = {settings.CSRF_HEADER_NAME: csrf_token}

    prov_resp = await client.post(
        "/api/v1/servers",
        headers=csrf_headers,
        json={
            "slug": f"ml-test-{secrets.token_hex(3)}",
            "display_name": "ML Pipeline Node",
            "endpoint_host": "198.51.100.88",
            "region": "eu",
            "vpn_type": "xray",
            "allowed_services": ["xray"],
        },
    )
    assert prov_resp.status_code == 201
    server_id = uuid.UUID(prov_resp.json()["server"]["id"])

    # 2. Seed 25 baseline rows (cold-start active >=15, IF training requires >=60)
    base_time = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=20)
    async with AsyncSessionLocal() as db:
        for i in range(25):
            db.add(_make_baseline_metric(server_id, base_time + timedelta(seconds=i * 10), i))
        await db.commit()

    # Check model endpoint reports cold-start mode and not yet ready for IF training
    status_resp = await client.get(f"/api/v1/servers/{server_id}/models")
    assert status_resp.status_code == 200
    assert status_resp.json()["detector_mode"] == "zscore_coldstart"
    assert status_resp.json()["ready_for_training"] is False

    redis = get_redis_client()

    # 3. Zero-MAD micro-jitter check: packet_loss_pct = 0.2% on flat 0.0% baseline must NOT false-alarm
    jitter_ts = base_time + timedelta(seconds=260)
    async with AsyncSessionLocal() as db:
        m_jitter = _make_baseline_metric(server_id, jitter_ts, 26)
        m_jitter.packet_loss_pct = 0.2
        m_jitter.net_drop_rate = 0.1
        db.add(m_jitter)
        await db.commit()

        anom_jitter, alert_jitter = await score_server_metric_sample(
            db, redis, server_id=server_id, ts=jitter_ts
        )
        assert anom_jitter is None
        assert alert_jitter is None

    # 4. Cold-Start spike from flat-zero baseline: packet_loss_pct = 19.5% triggers critical anomaly + open alert
    burst_ts_1 = base_time + timedelta(seconds=270)
    async with AsyncSessionLocal() as db:
        m_burst_1 = _make_baseline_metric(server_id, burst_ts_1, 27)
        m_burst_1.packet_loss_pct = 19.5
        m_burst_1.tcp_latency_ms = 235.0
        db.add(m_burst_1)
        await db.commit()

        anom_1, alert_1 = await score_server_metric_sample(
            db, redis, server_id=server_id, ts=burst_ts_1
        )
        assert anom_1 is not None
        assert anom_1.detector_type == "zscore_coldstart"
        assert anom_1.severity == "critical"
        assert "PACKET_LOSS_SPIKE" in anom_1.reason_codes
        weight_sum = sum(v["weight"] for v in anom_1.feature_attributions.values())
        assert abs(weight_sum - 1.0) < 1e-2

        assert alert_1 is not None
        assert alert_1.status == "open"
        assert alert_1.occurrence_count == 1
        assert alert_1.incident_payload["reason_codes"] == anom_1.reason_codes

    # 5. Back-to-back identical fault deduplicates into the SAME open alert (occurrence_count == 2)
    burst_ts_2 = base_time + timedelta(seconds=280)
    async with AsyncSessionLocal() as db:
        m_burst_2 = _make_baseline_metric(server_id, burst_ts_2, 28)
        m_burst_2.packet_loss_pct = 24.0
        m_burst_2.tcp_latency_ms = 250.0
        db.add(m_burst_2)
        await db.commit()

        anom_2, alert_2 = await score_server_metric_sample(
            db, redis, server_id=server_id, ts=burst_ts_2
        )
        assert anom_2 is not None
        assert alert_2 is not None
        assert alert_2.id == alert_1.id
        assert alert_2.occurrence_count == 2

    alerts_resp = await client.get(f"/api/v1/alerts?server_id={server_id}&status=open")
    assert alerts_resp.status_code == 200
    assert len(alerts_resp.json()) == 1
    alert_id = alerts_resp.json()[0]["id"]

    # 6. RBAC on alert lifecycle: viewer cannot acknowledge (403); admin acknowledges & resolves (200)
    viewer_login = await client.post(
        "/api/v1/auth/login",
        json={"username": viewer_user, "password": viewer_pw},
    )
    viewer_csrf = {settings.CSRF_HEADER_NAME: viewer_login.json()["csrf_token"]}
    forbidden_ack = await client.patch(
        f"/api/v1/alerts/{alert_id}/acknowledge", headers=viewer_csrf
    )
    assert forbidden_ack.status_code == 403

    # Switch back to admin session
    admin_relogin = await client.post(
        "/api/v1/auth/login",
        json={"username": admin_user, "password": admin_pw},
    )
    csrf_headers = {settings.CSRF_HEADER_NAME: admin_relogin.json()["csrf_token"]}

    ack_resp = await client.patch(
        f"/api/v1/alerts/{alert_id}/acknowledge", headers=csrf_headers
    )
    assert ack_resp.status_code == 200
    assert ack_resp.json()["status"] == "acknowledged"

    res_resp = await client.patch(f"/api/v1/alerts/{alert_id}/resolve", headers=csrf_headers)
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "resolved"

    # 7. Seed remaining clean baseline samples to reach >=60 total samples & test Redis training lock
    async with AsyncSessionLocal() as db:
        for i in range(30, 75):
            db.add(_make_baseline_metric(server_id, base_time + timedelta(seconds=i * 10), i))
        await db.commit()

    train_1 = await client.post(
        f"/api/v1/servers/{server_id}/models/train", headers=csrf_headers
    )
    assert train_1.status_code == 202

    # Second concurrent request while lock is held MUST return 409 Conflict
    train_2 = await client.post(
        f"/api/v1/servers/{server_id}/models/train", headers=csrf_headers
    )
    assert train_2.status_code == 409

    # Drain training job in async worker -> persists skops artifact + releases Redis lock
    trained_model = await drain_next_training_job(redis)
    assert trained_model is not None
    assert trained_model.is_active is True

    models_after = await client.get(f"/api/v1/servers/{server_id}/models")
    assert models_after.status_code == 200
    assert models_after.json()["detector_mode"] == "isolation_forest"

    # 8. Score a SYN_RECV flood sample -> must now use `isolation_forest` with active model version
    syn_ts = base_time + timedelta(seconds=800)
    async with AsyncSessionLocal() as db:
        m_syn = _make_baseline_metric(server_id, syn_ts, 80)
        m_syn.sock_syn_recv = 920
        m_syn.net_drop_rate = 35.0
        db.add(m_syn)
        await db.commit()

        anom_if, alert_if = await score_server_metric_sample(
            db, redis, server_id=server_id, ts=syn_ts
        )
        assert anom_if is not None
        assert anom_if.detector_type == "isolation_forest"
        assert anom_if.model_version == trained_model.version
        assert "SYN_RECV_SURGE" in anom_if.reason_codes
        assert alert_if is not None

    # Verify /api/v1/anomalies/{id} returns full attributions
    anom_detail = await client.get(f"/api/v1/anomalies/{anom_if.id}")
    assert anom_detail.status_code == 200
    assert anom_detail.json()["detector_type"] == "isolation_forest"

    # 9. Tamper 1 byte of the on-disk `.skops` artifact -> scoring MUST fail closed with ModelIntegrityError
    skops_path = tmp_path / trained_model.artifact_relpath
    raw = bytearray(skops_path.read_bytes())
    raw[-1] ^= 0xFF
    skops_path.write_bytes(bytes(raw))

    tampered_ts = base_time + timedelta(seconds=810)
    async with AsyncSessionLocal() as db:
        db.add(_make_baseline_metric(server_id, tampered_ts, 81))
        await db.commit()

        with pytest.raises(ModelIntegrityError):
            await score_server_metric_sample(
                db, redis, server_id=server_id, ts=tampered_ts
            )

        audit_check = await db.execute(
            select(AuditLog).where(
                AuditLog.action == "ml_model.integrity_violation",
                AuditLog.target_id == str(trained_model.id),
            )
        )
        assert audit_check.scalar_one_or_none() is not None
