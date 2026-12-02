import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient

from app.core.anonymizer import build_anonymized_telemetry_bundle
from app.core.config import get_settings
from app.db.session import AsyncSessionLocal, get_redis_client
from app.models.metric import ServerMetric
from app.models.server import Server
from app.services import assistant_service
from app.services.ml_service import score_server_metric_sample


def _metric_at(
    server_id: uuid.UUID,
    ts: datetime,
    *,
    cpu: float,
    ram: float,
    disk: float = 35.0,
    loss: float = 0.0,
    syn_recv: int = 2,
) -> ServerMetric:
    return ServerMetric(
        ts=ts,
        server_id=server_id,
        cpu_pct=cpu,
        load_1m=round((cpu / 100.0) * 2.0, 3),
        ram_pct=ram,
        ram_used_mb=round((ram / 100.0) * 4096.0, 2),
        disk_pct=disk,
        uptime_sec=200_000,
        net_rx_bps=15_000_000.0,
        net_tx_bps=14_500_000.0,
        net_rx_pps=16_000.0,
        net_tx_pps=15_500.0,
        net_err_rate=0.0,
        net_drop_rate=0.0,
        sock_established=160,
        sock_syn_recv=syn_recv,
        sock_time_wait=20,
        sock_close_wait=1,
        port_socket_counts={"443": {"established": 160, "syn_recv": syn_recv, "time_wait": 20, "close_wait": 1}},
        tcp_latency_ms=19.0,
        tcp_jitter_ms=2.0,
        packet_loss_pct=loss,
        dns_resolve_ms=9.0,
        service_states={"xray": "active"},
    )


def test_anonymizer_strips_ips_hostnames_emails_and_identifiers() -> None:
    fake_server = Server(
        id=uuid.uuid4(),
        slug="secret-fra-vpn-99",
        opaque_alias="node-eu-09",
        display_name="ConfidentialCorp-Edge",
        endpoint_host="203.0.113.77",
        region="eu",
        vpn_type="xray",
        secret_key_hash_enc="enc",
        allowed_services=["xray"],
        collection_interval_sec=10,
        status="online",
    )

    bundle = build_anonymized_telemetry_bundle(
        server=fake_server,
        latest_metrics={"cpu_pct": 42.0},
        anomalies=[],
        open_alerts=[],
        extra_untrusted_context={
            "note": (
                "Leak check: 203.0.113.77, 192.0.2.44, 2001:db8:85a3::8a2e:370:7334, "
                "secops@corp.example.com, gw01.internal.corp.net, "
                "secret-fra-vpn-99, ConfidentialCorp-Edge"
            )
        },
    )
    serialized = json.dumps(bundle)
    assert "node-eu-09" in serialized
    for forbidden in (
        "203.0.113.77",
        "192.0.2.44",
        "2001:db8:85a3",
        "secops@corp.example.com",
        "gw01.internal.corp.net",
        "secret-fra-vpn-99",
        "ConfidentialCorp-Edge",
        str(fake_server.id),
    ):
        assert forbidden not in serialized


async def test_predictions_assistant_bilingual_fallback_ratelimit_and_csv_sanitization(
    client: AsyncClient,
    test_users: dict[str, tuple[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    admin_user, admin_pw = test_users["admin"]

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": admin_user, "password": admin_pw},
    )
    assert login_resp.status_code == 200
    csrf_headers = {settings.CSRF_HEADER_NAME: login_resp.json()["csrf_token"]}

    # Provision server whose display_name starts with '=' to also verify CSV formula neutralization
    prov_resp = await client.post(
        "/api/v1/servers",
        headers=csrf_headers,
        json={
            "slug": f"pred-ai-{secrets.token_hex(3)}",
            "display_name": "=HYPERLINK(\"https://evil.invalid\",\"Node\")",
            "endpoint_host": "198.51.100.201",
            "region": "eu",
            "vpn_type": "pasarguard",
            "allowed_services": ["xray"],
        },
    )
    assert prov_resp.status_code == 201
    server_id = uuid.UUID(prov_resp.json()["server"]["id"])
    opaque_alias = prov_resp.json()["server"]["opaque_alias"]

    # 1. Predictions with <6 buckets MUST return `insufficient_data` cleanly (zero NaN/Inf)
    now_min = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    async with AsyncSessionLocal() as db:
        db.add(_metric_at(server_id, now_min - timedelta(minutes=20), cpu=66.0, ram=44.0))
        db.add(_metric_at(server_id, now_min - timedelta(minutes=19), cpu=64.0, ram=46.0))
        await db.commit()

    short_pred = await client.get(f"/api/v1/servers/{server_id}/predictions?horizon_minutes=60")
    assert short_pred.status_code == 200
    assert short_pred.json()["status"] == "insufficient_data"
    assert short_pred.json()["points"] == []

    # 2. Seed 16 1-minute buckets: rising RAM (48% -> 78%), flat disk (35%), falling CPU (62% -> 32%)
    async with AsyncSessionLocal() as db:
        for i in range(16):
            ts_i = now_min - timedelta(minutes=18 - i)
            db.add(
                _metric_at(
                    server_id,
                    ts_i,
                    cpu=62.0 - i * 2.0,
                    ram=48.0 + i * 2.0,
                    disk=35.0,
                )
            )
        # Add one SYN_RECV surge sample so AI Assistant also has an active incident to diagnose
        surge_ts = now_min - timedelta(minutes=1)
        db.add(
            _metric_at(
                server_id,
                surge_ts,
                cpu=32.0,
                ram=79.0,
                disk=35.0,
                syn_recv=880,
            )
        )
        await db.commit()

        await score_server_metric_sample(
            db, get_redis_client(), server_id=server_id, ts=surge_ts
        )

    ok_pred = await client.get(f"/api/v1/servers/{server_id}/predictions?horizon_minutes=60")
    assert ok_pred.status_code == 200
    pred_body = ok_pred.json()
    assert pred_body["status"] == "ok"
    summary_by_metric = {s["metric"]: s for s in pred_body["summaries"]}

    assert summary_by_metric["ram_pct"]["trend"] == "rising"
    assert summary_by_metric["ram_pct"]["hours_to_threshold"] is not None
    assert summary_by_metric["ram_pct"]["hours_to_threshold"] > 0.0

    # Flat & falling slopes MUST return hours_to_threshold = None (never negative or Inf)
    assert summary_by_metric["disk_pct"]["trend"] == "stable"
    assert summary_by_metric["disk_pct"]["hours_to_threshold"] is None
    assert summary_by_metric["cpu_pct"]["trend"] == "falling"
    assert summary_by_metric["cpu_pct"]["hours_to_threshold"] is None

    # 3. AI Assistant deterministic bilingual fallback (EN & FA) with zero IP leakage
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    en_ai = await client.post(
        "/api/v1/assistant/analyze",
        headers=csrf_headers,
        json={"server_id": str(server_id), "locale": "en", "focus": "root_cause"},
    )
    assert en_ai.status_code == 200
    en_body = en_ai.json()
    assert en_body["provider"] == "deterministic_fallback"
    assert en_body["anonymized_alias"] == opaque_alias
    assert "198.51.100.201" not in json.dumps(en_body)
    assert "SYN_RECV_SURGE" in en_body["reason_codes"]

    fa_ai = await client.post(
        "/api/v1/assistant/analyze",
        headers=csrf_headers,
        json={"server_id": str(server_id), "locale": "fa", "focus": "mitigation"},
    )
    assert fa_ai.status_code == 200
    fa_body = fa_ai.json()
    assert fa_body["provider"] == "deterministic_fallback"
    assert opaque_alias in fa_body["summary"]
    assert "198.51.100.201" not in json.dumps(fa_body, ensure_ascii=False)

    # 4. When GEMINI_API_KEY is set and external SDK errors/times out, seamlessly fall back (200)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "dummy-test-key")

    def _boom(**_kwargs):
        raise TimeoutError("Simulated upstream LLM timeout")

    monkeypatch.setattr(assistant_service, "_invoke_gemini_sync", _boom)
    fallback_on_err = await client.post(
        "/api/v1/assistant/analyze",
        headers=csrf_headers,
        json={"server_id": str(server_id), "locale": "en", "focus": "executive_summary"},
    )
    assert fallback_on_err.status_code == 200
    assert fallback_on_err.json()["provider"] == "deterministic_fallback"

    # 5. Per-user Redis rate limit on /api/v1/assistant/analyze -> 429 when exceeded
    monkeypatch.setattr(settings, "ASSISTANT_RATE_LIMIT_REQUESTS", 3)
    throttled = await client.post(
        "/api/v1/assistant/analyze",
        headers=csrf_headers,
        json={"server_id": str(server_id), "locale": "en", "focus": "capacity"},
    )
    assert throttled.status_code == 429

    # 6. Reports summary & CSV export formula-injection neutralization + Cache-Control: no-store
    rep_sum = await client.get("/api/v1/reports/summary")
    assert rep_sum.status_code == 200
    assert rep_sum.json()["total_servers"] >= 1
    assert len(rep_sum.json()["recent_audit_logs"]) >= 1

    csv_exp = await client.get("/api/v1/reports/export?scope=servers&format=csv&limit=100")
    assert csv_exp.status_code == 200
    assert csv_exp.headers["cache-control"] == "no-store"
    assert 'attachment; filename="ainguard-servers-report.csv"' in csv_exp.headers["content-disposition"]
    assert "'=HYPERLINK(" in csv_exp.text
