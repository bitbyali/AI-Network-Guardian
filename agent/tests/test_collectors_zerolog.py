import asyncio
from collections import namedtuple
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from ainguard_agent.collectors import network as net_mod
from ainguard_agent.collectors.probes import measure_tcp_quality
from ainguard_agent.collectors.services import collect_service_states
from ainguard_agent.models import MetricSample

Counter = namedtuple(
    "Counter",
    ["bytes_recv", "bytes_sent", "packets_recv", "packets_sent", "errin", "errout", "dropin", "dropout"],
)


def test_network_collector_uses_aggregate_counters_only_and_forbids_extra_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _forbidden_net_connections(*_args, **_kwargs):  # pragma: no cover
        raise AssertionError("ZERO-LOG VIOLATION: collector attempted to inspect per-socket connections!")

    monkeypatch.setattr(net_mod.psutil, "net_connections", _forbidden_net_connections)

    seq = iter(
        [
            (100.0, Counter(1_000, 2_000, 10, 20, 0, 0, 0, 0)),
            (110.0, Counter(11_000, 22_000, 110, 220, 0, 0, 0, 0)),
        ]
    )
    current = {"ts": 100.0, "cnt": Counter(1_000, 2_000, 10, 20, 0, 0, 0, 0)}

    def _step_monotonic() -> float:
        ts, cnt = next(seq)
        current["ts"] = ts
        current["cnt"] = cnt
        return ts

    monkeypatch.setattr(net_mod.time, "monotonic", _step_monotonic)
    monkeypatch.setattr(net_mod.psutil, "net_io_counters", lambda pernic=False: current["cnt"])

    collector = net_mod.NetworkRateCollector()
    first = collector.sample()
    assert first.net_rx_bps == 0.0
    second = collector.sample()
    assert second.net_rx_bps == 1000.0
    assert second.net_tx_bps == 2000.0
    assert second.net_rx_pps == 10.0
    assert second.net_tx_pps == 20.0

    sample = MetricSample(
        ts=datetime.now(timezone.utc),
        cpu_pct=12.0,
        load_1m=0.3,
        ram_pct=35.0,
        ram_used_mb=712.0,
        disk_pct=20.0,
        uptime_sec=3600,
        net_rx_bps=second.net_rx_bps,
        net_tx_bps=second.net_tx_bps,
        net_rx_pps=second.net_rx_pps,
        net_tx_pps=second.net_tx_pps,
    )
    raw_json = sample.model_dump_json()
    assert "0.0.0.0" not in raw_json
    assert "raddr" not in raw_json

    with pytest.raises(ValidationError):
        MetricSample(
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
            client_ips=["192.0.2.1"],  # type: ignore[call-arg]
        )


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
