import time
from dataclasses import dataclass

import psutil


@dataclass(frozen=True)
class NetworkRateSnapshot:
    net_rx_bps: float
    net_tx_bps: float
    net_rx_pps: float
    net_tx_pps: float
    net_err_rate: float
    net_drop_rate: float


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
