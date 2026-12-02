import json
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from ainguard_agent.buffer import RingBuffer
from ainguard_agent.cli import parse_cli_args
from ainguard_agent.config import AgentConfig
from ainguard_agent.signer import derive_signing_key
from ainguard_agent.simulator import SyntheticTelemetryGenerator
from ainguard_agent.transport import HMACTransport


def test_cli_prohibits_secret_flags_and_config_redacts_repr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for forbidden in (
        ["--token", "agk_secret"],
        ["--token=agk_secret"],
        ["--agent-token", "agk_secret"],
        ["--secret=xyz"],
        ["--api-key", "123"],
    ):
        with pytest.raises(SystemExit) as exc_info:
            parse_cli_args(forbidden)
        assert "prohibited" in str(exc_info.value)

    raw_secret = "agk_super_sensitive_secret_token_value_12345"
    monkeypatch.setenv("AINGUARD_BACKEND_URL", "https://vpn-monitor.example.com")
    monkeypatch.setenv("AINGUARD_SERVER_ID", str(uuid.uuid4()))
    monkeypatch.setenv("AINGUARD_AGENT_TOKEN", raw_secret)

    cfg = AgentConfig.from_env()
    rendered = repr(cfg)
    assert raw_secret not in rendered
    assert "<REDACTED>" in rendered


def test_ring_buffer_drops_oldest_when_full() -> None:
    buf = RingBuffer(max_samples=5)
    for i in range(8):
        buf.push(f"sample-{i}".encode("utf-8"))

    assert len(buf) == 5
    assert buf.dropped_count == 3
    drained = [buf.pop_oldest() for _ in range(5)]
    assert drained == [
        b"sample-3",
        b"sample-4",
        b"sample-5",
        b"sample-6",
        b"sample-7",
    ]


async def test_transport_no_redirects_paced_drain_auth_backoff_and_fresh_resign(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    server_id = uuid.uuid4()
    raw_token = "agk_unit_test_secret_token_987654321"
    signing_key = derive_signing_key(raw_token)
    gen = SyntheticTelemetryGenerator(seed=42)

    # 1. Verify default client sets follow_redirects=False
    default_transport = HMACTransport(
        backend_url="https://example.com",
        server_id=server_id,
        signing_key=signing_key,
        buffer=RingBuffer(max_samples=10),
    )
    assert default_transport.client.follow_redirects is False
    await default_transport.aclose()

    # 2. Verify fresh send-time HMAC headers on delayed retry while preserving original payload `ts`
    recorded_attempts: list[tuple[dict[str, str], dict]] = []
    should_fail = True

    def _retry_handler(request: httpx.Request) -> httpx.Response:
        recorded_attempts.append((dict(request.headers), json.loads(request.content)))
        if should_fail:
            return httpx.Response(503, json={"detail": "maintenance"})
        return httpx.Response(202, json={"status": "accepted"})

    buf = RingBuffer(max_samples=50)
    fixed_sample_ts = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    sample = gen.next_sample("normal", ts=fixed_sample_ts)
    buf.push(sample.to_json_bytes())

    mock_client = httpx.AsyncClient(
        base_url="https://monitor.example.com",
        transport=httpx.MockTransport(_retry_handler),
        follow_redirects=False,
    )
    transport = HMACTransport(
        backend_url="https://monitor.example.com",
        server_id=server_id,
        signing_key=signing_key,
        buffer=buf,
        max_drain_per_cycle=25,
        client=mock_client,
    )

    # Attempt 1 at wall-clock 1_700_000_000 -> fails with 503, stays queued
    monkeypatch.setattr("ainguard_agent.signer.time.time", lambda: 1_700_000_000)
    sent_1 = await transport.flush_cycle(now_monotonic=100.0)
    assert sent_1 == 0
    assert len(buf) == 1

    # Attempt 2 ten minutes later (wall-clock 1_700_000_600) -> fresh HMAC headers, original payload `ts` intact!
    should_fail = False
    monkeypatch.setattr("ainguard_agent.signer.time.time", lambda: 1_700_000_600)
    sent_2 = await transport.flush_cycle(now_monotonic=800.0)
    assert sent_2 == 1
    assert len(buf) == 0

    hdr_1, body_1 = recorded_attempts[0]
    hdr_2, body_2 = recorded_attempts[1]
    assert body_1["ts"] == body_2["ts"]
    assert hdr_1["x-timestamp"] == "1700000000"
    assert hdr_2["x-timestamp"] == "1700000600"
    assert hdr_1["x-nonce"] != hdr_2["x-nonce"]
    assert hdr_1["x-signature"] != hdr_2["x-signature"]

    # 3. Verify paced queue drain caps at max_drain_per_cycle=25
    for i in range(40):
        s = gen.next_sample("normal", ts=fixed_sample_ts + timedelta(seconds=10 * (i + 1)))
        buf.push(s.to_json_bytes())

    drained_first_tick = await transport.flush_cycle(now_monotonic=900.0)
    assert drained_first_tick == 25
    assert len(buf) == 15

    drained_second_tick = await transport.flush_cycle(now_monotonic=910.0)
    assert drained_second_tick == 15
    assert len(buf) == 0
    await mock_client.aclose()

    # 4. Verify 401 response triggers heavy >=60s backoff and redacted logging
    auth_client = httpx.AsyncClient(
        base_url="https://monitor.example.com",
        transport=httpx.MockTransport(
            lambda _req: httpx.Response(401, json={"detail": "Invalid signature"})
        ),
        follow_redirects=False,
    )
    auth_buf = RingBuffer(max_samples=10)
    auth_buf.push(gen.next_sample("normal").to_json_bytes())
    auth_transport = HMACTransport(
        backend_url="https://monitor.example.com",
        server_id=server_id,
        signing_key=signing_key,
        buffer=auth_buf,
        client=auth_client,
    )
    sent_auth = await auth_transport.flush_cycle(now_monotonic=1000.0)
    assert sent_auth == 0
    assert len(auth_buf) == 1
    assert auth_transport.next_retry_at >= 1060.0
    assert "REDACTED" in caplog.text
    assert raw_token not in caplog.text
    await auth_client.aclose()
