import asyncio
from collections import namedtuple
from datetime import datetime, timezone

import pytest

from ainguard_agent.collectors import network as net_mod
from ainguard_agent.collectors.probes import measure_tcp_quality
from ainguard_agent.collectors.services import collect_service_states
from ainguard_agent.models import MetricSample

Addr = namedtuple("Addr", ["ip", "port"])


class _PoisonedRaddrConn:
    """Fake socket connection that fails the test immediately if `.raddr` is ever read."""

    def __init__(self, status: str, local_port: int) -> None:
        self.status = status
        self.laddr = Addr("0.0.0.0", local_port)

    @property
    def raddr(self):  # pragma: no cover
        raise AssertionError("ZERO-LOG VIOLATION: collector attempted to access conn.raddr!")


def test_socket_collector_never_touches_raddr_and_aggregates_allowlisted_ports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_conns = [
        _PoisonedRaddrConn("ESTABLISHED", 443),
        _PoisonedRaddrConn("ESTABLISHED", 443),
        _PoisonedRaddrConn("SYN_RECV", 443),
        _PoisonedRaddrConn("TIME_WAIT", 8443),
        _PoisonedRaddrConn("CLOSE_WAIT", 22),  # Port 22 not in allowlist: counted in global total only
        _PoisonedRaddrConn("LISTEN", 443),  # Ignored non-session state
    ]
    monkeypatch.setattr(net_mod.psutil, "net_connections", lambda kind="inet": fake_conns)

    snap = net_mod.collect_socket_aggregates(allowed_ports=(443, 8443))
    assert snap.sock_established == 2
    assert snap.sock_syn_recv == 1
    assert snap.sock_time_wait == 1
    assert snap.sock_close_wait == 1

    assert set(snap.port_socket_counts.keys()) == {"443", "8443"}
    assert snap.port_socket_counts["443"].established == 2
    assert snap.port_socket_counts["443"].syn_recv == 1
    assert snap.port_socket_counts["8443"].time_wait == 1
    assert "22" not in snap.port_socket_counts

    sample = MetricSample(
        ts=datetime.now(timezone.utc),
        cpu_pct=12.0,
        load_1m=0.3,
        ram_pct=35.0,
        ram_used_mb=712.0,
        disk_pct=20.0,
        uptime_sec=3600,
        net_rx_bps=1000.0,
        net_tx_bps=1000.0,
        net_rx_pps=10.0,
        net_tx_pps=10.0,
        sock_established=snap.sock_established,
        sock_syn_recv=snap.sock_syn_recv,
        sock_time_wait=snap.sock_time_wait,
        sock_close_wait=snap.sock_close_wait,
        port_socket_counts=snap.port_socket_counts,
    )
    raw_json = sample.model_dump_json()
    assert "0.0.0.0" not in raw_json
    assert "raddr" not in raw_json


async def test_tcp_probe_measures_rtt_and_closes_sockets_cleanly() -> None:
    accepted_clients: list[asyncio.StreamWriter] = []

    async def _handle_client(
        _reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        accepted_clients.append(writer)
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_server(_handle_client, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]

    try:
        snap = await measure_tcp_quality("127.0.0.1", port, count=3, timeout_sec=1.5)
        assert snap.packet_loss_pct == 0.0
        assert snap.tcp_latency_ms is not None and snap.tcp_latency_ms >= 0.0
        assert snap.tcp_jitter_ms is not None and snap.tcp_jitter_ms >= 0.0
        await asyncio.sleep(0.05)
        assert len(accepted_clients) == 3
    finally:
        server.close()
        await server.wait_closed()


async def test_service_collector_rejects_injection_and_runs_exec_with_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError):
        await collect_service_states(["xray; whoami"], systemctl_path="/usr/bin/systemctl")

    recorded_exec_calls: list[tuple[str, ...]] = []

    class _FakeProc:
        def __init__(self, unit: str) -> None:
            self._unit = unit
            self.killed = False

        async def communicate(self) -> tuple[bytes, bytes]:
            if self._unit == "hung.service":
                await asyncio.sleep(5.0)
            return (b"active\n", b"")

        def kill(self) -> None:
            self.killed = True

        async def wait(self) -> int:
            return -9

    async def _fake_exec(*args, **_kwargs):
        recorded_exec_calls.append(tuple(str(a) for a in args))
        return _FakeProc(str(args[2]))

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)

    states = await collect_service_states(
        ["xray", "hung.service"],
        timeout_sec=0.05,
        systemctl_path="/usr/bin/systemctl",
    )
    assert states == {"xray": "active", "hung.service": "unknown"}
    assert recorded_exec_calls == [
        ("/usr/bin/systemctl", "is-active", "xray"),
        ("/usr/bin/systemctl", "is-active", "hung.service"),
    ]
