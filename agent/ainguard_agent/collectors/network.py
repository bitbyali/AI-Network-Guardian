import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import psutil

from ainguard_agent.models import PortSocketCounts

# Linux kernel /proc/net/tcp state hex codes (include/net/tcp_states.h)
_PROC_TCP_STATE_MAP: dict[str, str] = {
    "01": "ESTABLISHED",
    "03": "SYN_RECV",
    "06": "TIME_WAIT",
    "08": "CLOSE_WAIT",
}

_TRACKED_STATUS_ATTR: dict[str, str] = {
    "ESTABLISHED": "established",
    "SYN_RECV": "syn_recv",
    "TIME_WAIT": "time_wait",
    "CLOSE_WAIT": "close_wait",
}


@dataclass(frozen=True)
class NetworkRateSnapshot:
    net_rx_bps: float
    net_tx_bps: float
    net_rx_pps: float
    net_tx_pps: float
    net_err_rate: float
    net_drop_rate: float


@dataclass(frozen=True)
class SocketAggregateSnapshot:
    sock_established: int
    sock_syn_recv: int
    sock_time_wait: int
    sock_close_wait: int
    port_socket_counts: dict[str, PortSocketCounts]


class NetworkRateCollector:
    """Computes monotonic interface byte/packet/error/drop rates from unprivileged OS counters."""

    def __init__(self) -> None:
        self._prev_ts: float | None = None
        self._prev_counters: psutil._common.snetio | None = None

    def sample(self) -> NetworkRateSnapshot:
        now = time.monotonic()
        counters = psutil.net_io_counters(pernic=False)

        if counters is None:
            return NetworkRateSnapshot(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        if self._prev_ts is None or self._prev_counters is None:
            self._prev_ts = now
            self._prev_counters = counters
            return NetworkRateSnapshot(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        dt = now - self._prev_ts
        prev = self._prev_counters
        self._prev_ts = now
        self._prev_counters = counters

        if dt <= 0.0:
            return NetworkRateSnapshot(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        rx_bytes_d = max(0, counters.bytes_recv - prev.bytes_recv)
        tx_bytes_d = max(0, counters.bytes_sent - prev.bytes_sent)
        rx_pkts_d = max(0, counters.packets_recv - prev.packets_recv)
        tx_pkts_d = max(0, counters.packets_sent - prev.packets_sent)
        err_d = max(0, (counters.errin - prev.errin) + (counters.errout - prev.errout))
        drop_d = max(0, (counters.dropin - prev.dropin) + (counters.dropout - prev.dropout))

        return NetworkRateSnapshot(
            net_rx_bps=round(rx_bytes_d / dt, 2),
            net_tx_bps=round(tx_bytes_d / dt, 2),
            net_rx_pps=round(rx_pkts_d / dt, 2),
            net_tx_pps=round(tx_pkts_d / dt, 2),
            net_err_rate=round(err_d / dt, 3),
            net_drop_rate=round(drop_d / dt, 3),
        )


def _read_proc_net_tcp_fallback(
    allowed_port_set: set[int],
) -> list[tuple[str, int | None]]:
    """
    Unprivileged Linux fallback reading /proc/net/tcp and /proc/net/tcp6.
    Strictly parses column 1 (local port) and column 3 (state); column 2 (remote peer IP:port)
    is NEVER decoded, stored, or logged.
    """
    entries: list[tuple[str, int | None]] = []
    for proc_file in (Path("/proc/net/tcp"), Path("/proc/net/tcp6")):
        if not proc_file.is_file():
            continue
        try:
            lines = proc_file.read_text(encoding="ascii", errors="ignore").splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            parts = line.split()
            if len(parts) < 4:
                continue
            state_name = _PROC_TCP_STATE_MAP.get(parts[3].upper())
            if state_name is None:
                continue
            local_field = parts[1]
            local_port: int | None = None
            if ":" in local_field:
                try:
                    port_candidate = int(local_field.rsplit(":", 1)[1], 16)
                    if port_candidate in allowed_port_set:
                        local_port = port_candidate
                except ValueError:
                    local_port = None
            entries.append((state_name, local_port))
    return entries


def collect_socket_aggregates(allowed_ports: Sequence[int] = ()) -> SocketAggregateSnapshot:
    """
    Strict Zero-Log socket state aggregator.
    Remote peer addresses (`raddr` / client source IPs) are NEVER accessed, bound, or persisted.
    Only aggregate TCP state counters and allowlisted local service port counts are computed.
    """
    allowed_set = {int(p) for p in allowed_ports if 1 <= int(p) <= 65535}
    totals = {"established": 0, "syn_recv": 0, "time_wait": 0, "close_wait": 0}
    per_port: dict[str, dict[str, int]] = {
        str(p): {"established": 0, "syn_recv": 0, "time_wait": 0, "close_wait": 0}
        for p in sorted(allowed_set)[:20]
    }

    try:
        connections = psutil.net_connections(kind="inet")
        for conn in connections:
            # SECURITY INVARIANT: Read ONLY conn.status and conn.laddr.port; NEVER touch conn.raddr
            attr_key = _TRACKED_STATUS_ATTR.get(conn.status)
            if attr_key is None:
                continue
            totals[attr_key] += 1

            laddr = conn.laddr
            if laddr:
                local_port = getattr(laddr, "port", None)
                if local_port is None and isinstance(laddr, tuple) and len(laddr) >= 2:
                    local_port = laddr[1]
                if local_port is not None and str(local_port) in per_port:
                    per_port[str(local_port)][attr_key] += 1
    except psutil.AccessDenied:
        for state_name, local_port in _read_proc_net_tcp_fallback(allowed_set):
            attr_key = _TRACKED_STATUS_ATTR[state_name]
            totals[attr_key] += 1
            if local_port is not None and str(local_port) in per_port:
                per_port[str(local_port)][attr_key] += 1

    typed_ports = {
        port_key: PortSocketCounts(**counts) for port_key, counts in per_port.items()
    }

    return SocketAggregateSnapshot(
        sock_established=totals["established"],
        sock_syn_recv=totals["syn_recv"],
        sock_time_wait=totals["time_wait"],
        sock_close_wait=totals["close_wait"],
        port_socket_counts=typed_ports,
    )
