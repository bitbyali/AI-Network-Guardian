import logging
import random
import time
import uuid

import httpx

from ainguard_agent.buffer import RingBuffer
from ainguard_agent.signer import build_fresh_hmac_headers

logger = logging.getLogger("ainguard_agent.transport")


class HMACTransport:
    """
    Hardened HTTPS telemetry sender with:
    - Strict TLS verification & `follow_redirects=False` (never redirects signed requests)
    - Fresh send-time HMAC-SHA256 signing (`X-Timestamp`, `X-Nonce`, `X-Signature`) per attempt
    - Paced FIFO drain (`max_drain_per_cycle`) to prevent post-outage thundering herds
    - Exponential backoff + jitter for transient failures and heavy 60s+ backoff on 401/403
    """

    def __init__(
        self,
        *,
        backend_url: str,
        server_id: uuid.UUID,
        signing_key: bytes,
        buffer: RingBuffer,
        ca_bundle_path: str | None = None,
        max_drain_per_cycle: int = 25,
        base_backoff_sec: float = 2.0,
        max_backoff_sec: float = 60.0,
        auth_min_backoff_sec: float = 60.0,
        auth_max_backoff_sec: float = 300.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._backend_url = backend_url.rstrip("/")
        self._server_id = server_id
        self._signing_key = signing_key
        self._buffer = buffer
        self._max_drain_per_cycle = max_drain_per_cycle
        self._base_backoff_sec = base_backoff_sec
        self._max_backoff_sec = max_backoff_sec
        self._auth_min_backoff_sec = auth_min_backoff_sec
        self._auth_max_backoff_sec = auth_max_backoff_sec

        self._owns_client = client is None
        tls_verify: bool | str = ca_bundle_path if ca_bundle_path else True
        self._client = client or httpx.AsyncClient(
            base_url=self._backend_url,
            verify=tls_verify,
            follow_redirects=False,
            timeout=httpx.Timeout(10.0, connect=5.0),
        )

        self._transient_failures = 0
        self._auth_failures = 0
        self._next_retry_at = 0.0

    @property
    def client(self) -> httpx.AsyncClient:
        return self._client

    @property
    def next_retry_at(self) -> float:
        return self._next_retry_at

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    def _schedule_transient_backoff(self, now_monotonic: float) -> float:
        self._transient_failures += 1
        exp_cap = min(
            self._base_backoff_sec * (2 ** min(self._transient_failures - 1, 6)),
            self._max_backoff_sec,
        )
        delay = random.uniform(0.5 * exp_cap, exp_cap)
        self._next_retry_at = now_monotonic + delay
        return delay

    def _schedule_auth_backoff(self, now_monotonic: float) -> float:
        self._auth_failures += 1
        exp_cap = min(
            self._auth_min_backoff_sec * (2 ** min(self._auth_failures - 1, 3)),
            self._auth_max_backoff_sec,
        )
        delay = random.uniform(self._auth_min_backoff_sec, max(self._auth_min_backoff_sec, exp_cap))
        self._next_retry_at = now_monotonic + delay
        return delay

    async def flush_cycle(self, *, now_monotonic: float | None = None) -> int:
        """
        Attempt to transmit up to `max_drain_per_cycle` oldest buffered samples.
        Returns the number of samples accepted by the backend in this cycle.
        """
        mono = now_monotonic if now_monotonic is not None else time.monotonic()
        if mono < self._next_retry_at:
            return 0

        sent_count = 0
        while sent_count < self._max_drain_per_cycle:
            raw_body = self._buffer.peek_oldest()
            if raw_body is None:
                break

            headers = build_fresh_hmac_headers(
                self._server_id,
                self._signing_key,
                raw_body,
            )

            try:
                resp = await self._client.post(
                    "/api/v1/ingest/metrics",
                    content=raw_body,
                    headers=headers,
                )
            except httpx.TransportError as exc:
                delay = self._schedule_transient_backoff(mono)
                logger.warning(
                    "Transport error reaching ingestion API (%s); buffered=%d backoff=%.1fs",
                    exc.__class__.__name__,
                    len(self._buffer),
                    delay,
                )
                break

            if 200 <= resp.status_code < 300:
                self._buffer.pop_oldest()
                sent_count += 1
                self._transient_failures = 0
                self._auth_failures = 0
                self._next_retry_at = 0.0
                continue

            if resp.status_code in (401, 403):
                delay = self._schedule_auth_backoff(mono)
                logger.error(
                    "Authentication rejected (HTTP %d) for server_id=%s [secret=REDACTED]; "
                    "check AGENT_TOKEN rotation or system NTP clock. Backing off %.1fs (buffered=%d)",
                    resp.status_code,
                    self._server_id,
                    delay,
                    len(self._buffer),
                )
                break

            if resp.status_code == 422:
                self._buffer.pop_oldest()
                logger.error(
                    "Dropping malformed sample rejected with HTTP 422 for server_id=%s",
                    self._server_id,
                )
                continue

            # Redirects (3xx with follow_redirects=False), 429 rate-limits, and 5xx errors
            delay = self._schedule_transient_backoff(mono)
            logger.warning(
                "Unexpected HTTP %d from ingestion API for server_id=%s; buffered=%d backoff=%.1fs",
                resp.status_code,
                self._server_id,
                len(self._buffer),
                delay,
            )
            break

        return sent_count
