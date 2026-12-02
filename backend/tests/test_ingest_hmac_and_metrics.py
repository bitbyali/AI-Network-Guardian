import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timezone

from httpx import AsyncClient

from app.core.config import get_settings
from app.core.hmac_auth import build_hmac_canonical_bytes
from app.core.security import derive_agent_signing_key


def _sign_ingest_headers(
    server_id: str,
    agent_token: str,
    raw_body: bytes,
    *,
    timestamp: int | None = None,
    nonce: str | None = None,
) -> dict[str, str]:
    ts = timestamp if timestamp is not None else int(time.time())
    nc = nonce if nonce is not None else secrets.token_urlsafe(18)
    signing_key = derive_agent_signing_key(agent_token)
    canonical = build_hmac_canonical_bytes(ts, nc, raw_body)
    signature = hmac.new(signing_key, canonical, hashlib.sha256).hexdigest()
    return {
        "Content-Type": "application/json",
        "X-Server-Id": server_id,
        "X-Timestamp": str(ts),
        "X-Nonce": nc,
        "X-Signature": signature,
    }


def _valid_metric_dict() -> dict:
    return {
        "ts": datetime.now(timezone.utc).isoformat(),
        "cpu_pct": 24.5,
        "load_1m": 0.72,
        "ram_pct": 48.2,
        "ram_used_mb": 1974.0,
        "disk_pct": 31.0,
        "uptime_sec": 86420,
        "net_rx_bps": 12_500_000.0,
        "net_tx_bps": 11_800_000.0,
        "net_rx_pps": 14_200.0,
        "net_tx_pps": 13_900.0,
        "net_err_rate": 0.0,
        "net_drop_rate": 0.1,
        "sock_established": 184,
        "sock_syn_recv": 3,
        "sock_time_wait": 27,
        "sock_close_wait": 1,
        "port_socket_counts": {
            "443": {"established": 180, "syn_recv": 3, "time_wait": 25, "close_wait": 1},
            "8443": {"established": 4, "syn_recv": 0, "time_wait": 2, "close_wait": 0},
        },
        "tcp_latency_ms": 18.4,
        "tcp_jitter_ms": 2.1,
        "packet_loss_pct": 0.0,
        "dns_resolve_ms": 9.6,
        "service_states": {
            "xray": "active",
            "nginx": "active",
        },
    }


async def test_hmac_ingest_replay_skew_zerolog_and_hypertable_query(
    client: AsyncClient, test_users: dict[str, tuple[str, str]]
) -> None:
    settings = get_settings()
    admin_user, admin_pw = test_users["admin"]

    # 1. Login as admin & provision a monitored VPN node
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": admin_user, "password": admin_pw},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]

    prov_resp = await client.post(
        "/api/v1/servers",
        headers={settings.CSRF_HEADER_NAME: csrf_token},
        json={
            "slug": f"ams-xray-{secrets.token_hex(3)}",
            "display_name": "Amsterdam Xray 01",
            "endpoint_host": "203.0.113.42",
            "region": "eu",
            "vpn_type": "xray",
            "allowed_services": ["xray", "nginx"],
        },
    )
    assert prov_resp.status_code == 201
    server_id = prov_resp.json()["server"]["id"]
    agent_token = prov_resp.json()["agent_token"]

    # 2. Valid HMAC ingestion succeeds (202 Accepted) WITHOUT X-CSRF-Token even while client holds auth cookies
    payload_bytes = json.dumps(_valid_metric_dict()).encode("utf-8")
    fixed_nonce = secrets.token_urlsafe(18)
    fixed_ts = int(time.time())
    headers = _sign_ingest_headers(
        server_id, agent_token, payload_bytes, timestamp=fixed_ts, nonce=fixed_nonce
    )

    ingest_resp = await client.post(
        "/api/v1/ingest/metrics", content=payload_bytes, headers=headers
    )
    assert ingest_resp.status_code == 202
    assert ingest_resp.json()["status"] == "accepted"

    # 3. Replay attack with identical nonce MUST be rejected (401)
    replay_resp = await client.post(
        "/api/v1/ingest/metrics", content=payload_bytes, headers=headers
    )
    assert replay_resp.status_code == 401
    assert "Replay" in replay_resp.json()["detail"]

    # 4. Stale timestamp (> 60s skew) MUST be rejected (401)
    stale_headers = _sign_ingest_headers(
        server_id,
        agent_token,
        payload_bytes,
        timestamp=int(time.time()) - 120,
    )
    stale_resp = await client.post(
        "/api/v1/ingest/metrics", content=payload_bytes, headers=stale_headers
    )
    assert stale_resp.status_code == 401

    # 5. Tampered payload with valid timestamp/nonce MUST fail HMAC verification (401)
    tampered_dict = _valid_metric_dict()
    tampered_dict["cpu_pct"] = 99.9
    tampered_bytes = json.dumps(tampered_dict).encode("utf-8")
    valid_hdrs_for_orig = _sign_ingest_headers(server_id, agent_token, payload_bytes)
    tamper_resp = await client.post(
        "/api/v1/ingest/metrics", content=tampered_bytes, headers=valid_hdrs_for_orig
    )
    assert tamper_resp.status_code == 401

    # 6. Zero-Log enforcement: unexpected client IP field MUST be rejected with 422
    privacy_violation = _valid_metric_dict()
    privacy_violation["client_ips"] = ["192.0.2.55"]
    pv_bytes = json.dumps(privacy_violation).encode("utf-8")
    pv_resp = await client.post(
        "/api/v1/ingest/metrics",
        content=pv_bytes,
        headers=_sign_ingest_headers(server_id, agent_token, pv_bytes),
    )
    assert pv_resp.status_code == 422

    # 7. JSONB bounds & key validation: invalid port (>65535) or >20 entries or bad systemd unit rejected (422)
    bad_port_payload = _valid_metric_dict()
    bad_port_payload["port_socket_counts"] = {"70000": {"established": 1}}
    bp_bytes = json.dumps(bad_port_payload).encode("utf-8")
    bp_resp = await client.post(
        "/api/v1/ingest/metrics",
        content=bp_bytes,
        headers=_sign_ingest_headers(server_id, agent_token, bp_bytes),
    )
    assert bp_resp.status_code == 422

    oversized_ports_payload = _valid_metric_dict()
    oversized_ports_payload["port_socket_counts"] = {
        str(1000 + i): {"established": 1} for i in range(21)
    }
    op_bytes = json.dumps(oversized_ports_payload).encode("utf-8")
    op_resp = await client.post(
        "/api/v1/ingest/metrics",
        content=op_bytes,
        headers=_sign_ingest_headers(server_id, agent_token, op_bytes),
    )
    assert op_resp.status_code == 422

    bad_unit_payload = _valid_metric_dict()
    bad_unit_payload["service_states"] = {"xray;id": "active"}
    bu_bytes = json.dumps(bad_unit_payload).encode("utf-8")
    bu_resp = await client.post(
        "/api/v1/ingest/metrics",
        content=bu_bytes,
        headers=_sign_ingest_headers(server_id, agent_token, bu_bytes),
    )
    assert bu_resp.status_code == 422

    # 8. Query historical metrics via TimescaleDB time_bucket()
    series_resp = await client.get(
        f"/api/v1/servers/{server_id}/metrics?bucket=1m&lookback_minutes=15"
    )
    assert series_resp.status_code == 200
    series = series_resp.json()
    assert series["server_id"] == server_id
    assert len(series["points"]) >= 1
    assert series["points"][0]["sock_established_max"] == 184
