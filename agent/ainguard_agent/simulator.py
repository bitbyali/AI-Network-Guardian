"""
[DEV / SYNTHETIC TELEMETRY SIMULATOR]
Streams realistic VPN server baseline + injectable fault patterns through the REAL
HMAC-SHA256 ingestion pipeline (`RingBuffer` + `HMACTransport` -> `POST /api/v1/ingest/metrics`).
Strictly tagged with `sim-dev-*` server slugs so synthetic telemetry is never confused with
production server metrics.
"""

import argparse
import asyncio
import logging
import math
import os
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx

from ainguard_agent.buffer import RingBuffer
from ainguard_agent.models import MetricSample, PortSocketCounts
from ainguard_agent.signer import derive_signing_key
from ainguard_agent.transport import HMACTransport

logger = logging.getLogger("ainguard_agent.simulator")

ScenarioLiteral = Literal[
    "normal",
    "cpu_spike",
    "ram_leak",
    "network_degradation",
    "syn_flood",
    "mixed_cycle",
]

SCENARIOS: tuple[ScenarioLiteral, ...] = (
    "normal",
    "cpu_spike",
    "ram_leak",
    "network_degradation",
    "syn_flood",
    "mixed_cycle",
)


class SyntheticTelemetryGenerator:
    """Generates realistic Zero-Log VPN node metrics with deterministic fault injection."""

    def __init__(self, *, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self._step = 0
        self._uptime_sec = 172_800

    def _resolve_active_scenario(self, scenario: ScenarioLiteral) -> ScenarioLiteral:
        if scenario != "mixed_cycle":
            return scenario
        phase = self._step % 24
        if 8 <= phase <= 10:
            return "cpu_spike"
        if 14 <= phase <= 16:
            return "network_degradation"
        if 20 <= phase <= 22:
            return "syn_flood"
        return "normal"

    def next_sample(
        self,
        scenario: ScenarioLiteral = "normal",
        *,
        ts: datetime | None = None,
    ) -> MetricSample:
        active = self._resolve_active_scenario(scenario)
        self._step += 1
        self._uptime_sec += 10
        wave = math.sin(self._step / 6.0)

        cpu_pct = max(2.0, min(99.5, 22.0 + 5.0 * wave + self._rng.gauss(0.0, 2.0)))
        load_1m = max(0.05, round((cpu_pct / 100.0) * 2.2 + self._rng.uniform(-0.05, 0.05), 3))
        ram_pct = max(15.0, min(98.5, 44.0 + 1.5 * wave + self._rng.gauss(0.0, 0.8)))
        disk_pct = 34.5

        rx_bps = max(1e5, 18_000_000.0 + 3_500_000.0 * wave + self._rng.gauss(0.0, 600_000.0))
        tx_bps = max(1e5, 17_200_000.0 + 3_200_000.0 * wave + self._rng.gauss(0.0, 600_000.0))
        rx_pps = round(rx_bps / 950.0, 2)
        tx_pps = round(tx_bps / 950.0, 2)
        err_rate = 0.0
        drop_rate = max(0.0, round(self._rng.uniform(0.0, 0.2), 3))

        established = max(10, int(190 + 25 * wave + self._rng.randint(-8, 8)))
        syn_recv = max(0, self._rng.randint(1, 5))
        time_wait = max(5, int(30 + self._rng.randint(-5, 6)))
        close_wait = self._rng.randint(0, 2)

        latency_ms = max(2.0, round(19.5 + self._rng.gauss(0.0, 1.8), 2))
        jitter_ms = max(0.2, round(2.1 + abs(self._rng.gauss(0.0, 0.6)), 2))
        loss_pct = 0.0
        dns_ms = max(1.0, round(9.5 + self._rng.gauss(0.0, 1.2), 2))

        if active == "cpu_spike":
            cpu_pct = round(self._rng.uniform(93.0, 99.4), 2)
            load_1m = round(self._rng.uniform(6.5, 11.2), 3)
        elif active == "ram_leak":
            ram_pct = min(97.5, round(48.0 + min(self._step * 2.5, 49.0), 2))
        elif active == "network_degradation":
            latency_ms = round(self._rng.uniform(210.0, 340.0), 2)
            jitter_ms = round(self._rng.uniform(45.0, 95.0), 2)
            loss_pct = round(self._rng.uniform(14.0, 28.0), 2)
            dns_ms = round(self._rng.uniform(180.0, 420.0), 2)
            drop_rate = round(self._rng.uniform(25.0, 80.0), 3)
        elif active == "syn_flood":
            syn_recv = self._rng.randint(650, 1200)
            rx_pps = round(rx_pps * 4.5, 2)
            drop_rate = round(self._rng.uniform(12.0, 45.0), 3)

        ram_used_mb = round((ram_pct / 100.0) * 4096.0, 2)
        p443_est = max(0, established - 4)
        p8443_est = established - p443_est

        return MetricSample(
            ts=ts if ts is not None else datetime.now(timezone.utc),
            cpu_pct=round(cpu_pct, 2),
            load_1m=load_1m,
            ram_pct=round(ram_pct, 2),
            ram_used_mb=ram_used_mb,
            disk_pct=disk_pct,
            uptime_sec=self._uptime_sec,
            net_rx_bps=round(rx_bps, 2),
            net_tx_bps=round(tx_bps, 2),
            net_rx_pps=rx_pps,
            net_tx_pps=tx_pps,
            net_err_rate=err_rate,
            net_drop_rate=drop_rate,
            sock_established=established,
            sock_syn_recv=syn_recv,
            sock_time_wait=time_wait,
            sock_close_wait=close_wait,
            port_socket_counts={
                "443": PortSocketCounts(
                    established=p443_est,
                    syn_recv=syn_recv,
                    time_wait=max(0, time_wait - 2),
                    close_wait=close_wait,
                ),
                "8443": PortSocketCounts(
                    established=p8443_est,
                    syn_recv=0,
                    time_wait=min(2, time_wait),
                    close_wait=0,
                ),
            },
            tcp_latency_ms=latency_ms,
            tcp_jitter_ms=jitter_ms,
            packet_loss_pct=loss_pct,
            dns_resolve_ms=dns_ms,
            service_states={"xray": "active", "nginx": "active"},
        )


async def provision_dev_synthetic_server(
    client: httpx.AsyncClient,
    *,
    admin_username: str,
    admin_password: str,
    slug: str = "sim-dev-eu-01",
) -> tuple[uuid.UUID, str]:
    """
    [DEV ONLY] Authenticate as local dev admin and provision (or rotate secret for)
    a clearly labeled synthetic test node (`sim-dev-*`).
    """
    if not slug.startswith("sim-dev-"):
        raise ValueError("Synthetic simulator server slug MUST start with 'sim-dev-'")

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"username": admin_username, "password": admin_password},
    )
    login_resp.raise_for_status()
    csrf_token = login_resp.json()["csrf_token"]
    headers = {"X-CSRF-Token": csrf_token}

    create_resp = await client.post(
        "/api/v1/servers",
        headers=headers,
        json={
            "slug": slug,
            "display_name": f"[DEV/SYNTHETIC] {slug}",
            "endpoint_host": "198.51.100.250",
            "region": "eu",
            "vpn_type": "xray",
            "allowed_services": ["xray", "nginx"],
            "collection_interval_sec": 10,
        },
    )
    if create_resp.status_code == 201:
        data = create_resp.json()
        return uuid.UUID(data["server"]["id"]), data["agent_token"]

    if create_resp.status_code == 409:
        list_resp = await client.get("/api/v1/servers")
        list_resp.raise_for_status()
        for srv in list_resp.json():
            if srv["slug"] == slug:
                rot_resp = await client.post(
                    f"/api/v1/servers/{srv['id']}/rotate-secret",
                    headers=headers,
                )
                rot_resp.raise_for_status()
                rot_data = rot_resp.json()
                return uuid.UUID(rot_data["server"]["id"]), rot_data["agent_token"]

    create_resp.raise_for_status()
    raise RuntimeError("Unreachable provisioning state")


def _load_local_dev_env() -> dict[str, str]:
    repo_env = Path(__file__).resolve().parents[2] / ".env"
    values: dict[str, str] = {}
    if repo_env.is_file():
        for raw in repo_env.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                raw_val = v.strip()
                if len(raw_val) >= 2 and raw_val[0] == "'" and raw_val[-1] == "'":
                    values[k.strip()] = raw_val[1:-1].replace("\\'", "'")
                elif len(raw_val) >= 2 and raw_val[0] == '"' and raw_val[-1] == '"':
                    values[k.strip()] = raw_val[1:-1]
                else:
                    values[k.strip()] = raw_val
    values.update(os.environ)
    return values


async def run_simulator_cli(
    *,
    backend_url: str,
    scenario: ScenarioLiteral,
    samples: int,
    interval_sec: float,
    slug: str,
) -> None:
    env_map = _load_local_dev_env()
    server_id_str = env_map.get("AINGUARD_SERVER_ID", "").strip()
    agent_token = env_map.get("AINGUARD_AGENT_TOKEN", "").strip()

    if not server_id_str or not agent_token:
        admin_user = env_map.get("ADMIN_USERNAME") or env_map.get("INITIAL_ADMIN_USERNAME", "admin")
        admin_pw = env_map.get("ADMIN_PASSWORD") or env_map.get("INITIAL_ADMIN_PASSWORD", "")
        if not admin_pw:
            raise SystemExit(
                "Set AINGUARD_SERVER_ID + AINGUARD_AGENT_TOKEN, or ADMIN_PASSWORD in .env"
            )
        async with httpx.AsyncClient(base_url=backend_url, timeout=10.0) as admin_client:
            server_id, agent_token = await provision_dev_synthetic_server(
                admin_client,
                admin_username=admin_user,
                admin_password=admin_pw,
                slug=slug,
            )
        logger.info("[DEV/SYNTHETIC] Provisioned node %s (server_id=%s)", slug, server_id)
    else:
        server_id = uuid.UUID(server_id_str)

    buf = RingBuffer(max_samples=500)
    transport = HMACTransport(
        backend_url=backend_url,
        server_id=server_id,
        signing_key=derive_signing_key(agent_token),
        buffer=buf,
    )
    gen = SyntheticTelemetryGenerator()

    try:
        for idx in range(1, samples + 1):
            sample = gen.next_sample(scenario=scenario)
            buf.push(sample.to_json_bytes())
            accepted = await transport.flush_cycle()
            logger.info(
                "[DEV/SYNTHETIC %d/%d] scenario=%s cpu=%.1f%% ram=%.1f%% syn_recv=%d accepted=%d",
                idx,
                samples,
                scenario,
                sample.cpu_pct,
                sample.ram_pct,
                sample.sock_syn_recv,
                accepted,
            )
            if idx < samples:
                await asyncio.sleep(interval_sec)
    finally:
        await transport.aclose()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="[DEV/SYNTHETIC] AI Network Guardian Telemetry Stream Simulator"
    )
    parser.add_argument("--backend-url", default="http://127.0.0.1:8000")
    parser.add_argument("--scenario", choices=SCENARIOS, default="mixed_cycle")
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--slug", default="sim-dev-eu-01")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    asyncio.run(
        run_simulator_cli(
            backend_url=args.backend_url,
            scenario=args.scenario,
            samples=args.samples,
            interval_sec=args.interval,
            slug=args.slug,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
