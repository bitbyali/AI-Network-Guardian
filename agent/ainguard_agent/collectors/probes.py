import asyncio
import time
from dataclasses import dataclass

import dns.asyncresolver
import dns.exception

from ainguard_agent.config import validate_host_allowlist


@dataclass(frozen=True)
class ProbeSnapshot:
    tcp_latency_ms: float | None
    tcp_jitter_ms: float | None
    packet_loss_pct: float | None


async def _single_tcp_connect_ms(host: str, port: int, timeout_sec: float) -> float | None:
    """
    Perform a single unprivileged TCP connect timing probe.
    Socket writer is unconditionally closed inside try/finally to guarantee zero FD leaks.
    """
    writer: asyncio.StreamWriter | None = None
    start = time.perf_counter()
    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=timeout_sec,
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return max(0.0, elapsed_ms)
    except (asyncio.TimeoutError, TimeoutError, OSError):
        return None
    finally:
        if writer is not None:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), timeout=1.0)
            except Exception:
                pass


async def measure_tcp_quality(
    host: str | None,
    port: int = 443,
    *,
    count: int = 3,
    timeout_sec: float = 2.0,
) -> ProbeSnapshot:
    if not host or count < 1:
        return ProbeSnapshot(None, None, None)

    safe_host = validate_host_allowlist(host, "probe_tcp_host")
    if not (1 <= port <= 65535):
        raise ValueError("probe_tcp_port must be in 1..65535")

    rtts: list[float] = []
    failures = 0
    for _ in range(count):
        sample_ms = await _single_tcp_connect_ms(safe_host, port, timeout_sec)
        if sample_ms is None:
            failures += 1
        else:
            rtts.append(sample_ms)

    loss_pct = round((failures / count) * 100.0, 2)
    if not rtts:
        return ProbeSnapshot(tcp_latency_ms=None, tcp_jitter_ms=None, packet_loss_pct=loss_pct)

    avg_latency = round(sum(rtts) / len(rtts), 2)
    if len(rtts) >= 2:
        diffs = [abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))]
        jitter = round(sum(diffs) / len(diffs), 2)
    else:
        jitter = 0.0

    return ProbeSnapshot(
        tcp_latency_ms=avg_latency,
        tcp_jitter_ms=jitter,
        packet_loss_pct=loss_pct,
    )


async def measure_dns_latency_ms(
    qname: str | None,
    *,
    timeout_sec: float = 2.0,
) -> float | None:
    """
    Measure synthetic DNS resolution latency against a fixed allowlisted health domain.
    Never inspects or collects user DNS traffic.
    """
    if not qname:
        return None

    safe_qname = validate_host_allowlist(qname, "probe_dns_qname")
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = timeout_sec
    resolver.timeout = timeout_sec

    start = time.perf_counter()
    try:
        await resolver.resolve(safe_qname, "A")
        return round(max(0.0, (time.perf_counter() - start) * 1000.0), 2)
    except (dns.exception.DNSException, asyncio.TimeoutError, TimeoutError, OSError):
        return None
