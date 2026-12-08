import secrets

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal


async def test_health_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok", "redis": "ok"}


async def test_login_sets_httponly_cookies_and_csrf_enforced(
    client: AsyncClient, test_users: dict[str, tuple[str, str]]
) -> None:
    settings = get_settings()
    admin_user, admin_pw = test_users["admin"]

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": admin_user, "password": admin_pw},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["user"]["username"] == admin_user
    assert body["user"]["role"] == "admin"
    csrf_token = body["csrf_token"]

    set_cookie_headers = login_resp.headers.get_list("set-cookie")
    joined_cookies = " | ".join(set_cookie_headers).lower()
    assert "ainguard_access=" in joined_cookies
    assert "httponly" in joined_cookies
    assert "samesite=strict" in joined_cookies
    if not settings.COOKIE_SECURE:
        assert "; secure" not in joined_cookies

    # Profile read works via HttpOnly cookie
    me_resp = await client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == admin_user

    # State-mutating POST without X-CSRF-Token header MUST be blocked with 403
    no_csrf_resp = await client.post(
        "/api/v1/servers",
        json={
            "slug": f"csrf-check-{secrets.token_hex(3)}",
            "display_name": "CSRF Check Node",
            "endpoint_host": "vpn1.example.com",
            "region": "eu",
            "vpn_type": "pasarguard",
            "allowed_services": ["xray"],
        },
    )
    assert no_csrf_resp.status_code == 403
    assert "CSRF" in no_csrf_resp.json()["detail"]

    # With matching X-CSRF-Token header, admin server registration succeeds (201)
    ok_resp = await client.post(
        "/api/v1/servers",
        headers={settings.CSRF_HEADER_NAME: csrf_token},
        json={
            "slug": f"fra-edge-{secrets.token_hex(3)}",
            "display_name": "Frankfurt Edge 01",
            "endpoint_host": "fra01.example.com",
            "region": "eu",
            "vpn_type": "pasarguard",
            "allowed_services": ["xray", "nginx"],
        },
    )
    assert ok_resp.status_code == 201
    created = ok_resp.json()
    assert created["agent_token"].startswith("agk_")
    assert created["server"]["opaque_alias"].startswith("node-eu-")

    # Admin can delete an unwanted node (204 No Content)
    del_resp = await client.delete(
        f"/api/v1/servers/{created['server']['id']}",
        headers={settings.CSRF_HEADER_NAME: csrf_token},
    )
    assert del_resp.status_code == 204
    gone_resp = await client.get(f"/api/v1/servers/{created['server']['id']}")
    assert gone_resp.status_code == 404


async def test_rbac_blocks_viewer_from_creating_server(
    client: AsyncClient, test_users: dict[str, tuple[str, str]]
) -> None:
    settings = get_settings()
    viewer_user, viewer_pw = test_users["viewer"]

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": viewer_user, "password": viewer_pw},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]

    # Viewer can read server list
    list_resp = await client.get("/api/v1/servers")
    assert list_resp.status_code == 200

    # Viewer cannot register a server (403 Forbidden)
    create_resp = await client.post(
        "/api/v1/servers",
        headers={settings.CSRF_HEADER_NAME: csrf_token},
        json={
            "slug": f"unauth-node-{secrets.token_hex(3)}",
            "display_name": "Unauthorized Node",
            "endpoint_host": "198.51.100.10",
            "region": "eu",
            "vpn_type": "wireguard",
        },
    )
    assert create_resp.status_code == 403


async def test_login_rate_limiting_and_audit_log_immutability(client: AsyncClient) -> None:
    settings = get_settings()
    bogus_user = f"bruteforce_{secrets.token_hex(4)}"

    for _ in range(settings.LOGIN_RATE_LIMIT_ATTEMPTS):
        r = await client.post(
            "/api/v1/auth/login",
            json={"username": bogus_user, "password": "WrongPassword123!"},
        )
        assert r.status_code == 401

    throttled = await client.post(
        "/api/v1/auth/login",
        json={"username": bogus_user, "password": "WrongPassword123!"},
    )
    assert throttled.status_code == 429

    # Verify PostgreSQL trigger prevents deleting or mutating audit_logs
    async with AsyncSessionLocal() as db:
        with pytest.raises(DBAPIError):
            await db.execute(text("DELETE FROM audit_logs"))
        await db.rollback()
