import asyncio
import logging
import signal
from datetime import datetime, timezone

from ainguard_agent.buffer import RingBuffer
from ainguard_agent.collectors.network import NetworkRateCollector
from ainguard_agent.collectors.services import collect_service_states
from ainguard_agent.collectors.system import collect_system_metrics
from ainguard_agent.config import AgentConfig
from ainguard_agent.models import MetricSample
from ainguard_agent.transport import HMACTransport

logger = logging.getLogger("ainguard_agent.loop")


class MonitoringAgent:
    """Main non-blocking collection and HMAC transmission coordinator."""

    def __init__(self, config: AgentConfig, transport: HMACTransport | None = None) -> None:
        self._config = config
        self._buffer = RingBuffer(max_samples=config.buffer_max_samples)
        self._net_rates = NetworkRateCollector()
        self._transport = transport or HMACTransport(
            backend_url=config.backend_url,
            server_id=config.server_id,
            signing_key=config.signing_key,
            buffer=self._buffer,
            ca_bundle_path=config.ca_bundle_path,
            max_drain_per_cycle=config.max_drain_per_cycle,
        )
        self._stop_event = asyncio.Event()

    @property
    def buffer(self) -> RingBuffer:
        return self._buffer

    def request_stop(self) -> None:
        self._stop_event.set()

    async def collect_once(self) -> MetricSample:
        ts = datetime.now(timezone.utc)
        sys_snap, net_snap, svc_states = await asyncio.gather(
            asyncio.to_thread(collect_system_metrics, self._config.disk_mount_path),
            asyncio.to_thread(self._net_rates.sample),
            collect_service_states(
                self._config.allowed_services,
                timeout_sec=self._config.probe_timeout_sec,
            ),
        )

        return MetricSample(
            ts=ts,
            cpu_pct=sys_snap.cpu_pct,
            load_1m=sys_snap.load_1m,
            ram_pct=sys_snap.ram_pct,
            ram_used_mb=sys_snap.ram_used_mb,
            disk_pct=sys_snap.disk_pct,
            uptime_sec=sys_snap.uptime_sec,
            net_rx_bps=net_snap.net_rx_bps,
            net_tx_bps=net_snap.net_tx_bps,
            net_rx_pps=net_snap.net_rx_pps,
            net_tx_pps=net_snap.net_tx_pps,
            service_states=svc_states,
        )

    async def tick(self) -> int:
        sample = await self.collect_once()
        evicted = self._buffer.push(sample.to_json_bytes())
        if evicted:
            logger.warning(
                "RingBuffer full (%d samples); dropped oldest sample (total_dropped=%d)",
                self._buffer.max_samples,
                self._buffer.dropped_count,
            )
        return await self._transport.flush_cycle()

    async def run_forever(self, *, once: bool = False) -> None:
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, self.request_stop)
            except NotImplementedError:
                pass

        # Prime monotonic network counter baseline
        await asyncio.to_thread(self._net_rates.sample)

        try:
            if once:
                await self.tick()
                return

            logger.info("Starting monitoring loop: %r", self._config)
            while not self._stop_event.is_set():
                await self.tick()
                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(),
                        timeout=self._config.collection_interval_sec,
                    )
                except (asyncio.TimeoutError, TimeoutError):
                    continue
        finally:
            await self._transport.flush_cycle()
            await self._transport.aclose()
