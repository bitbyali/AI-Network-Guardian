# Architecture & Decoupled Data Pipeline

## 1. End-to-End Telemetry Flow

1. **Collection (`agent/`):** Every `N` seconds (default `10s`), `ainguard-agent` gathers CPU, load, RAM, disk, monotonic interface byte/packet/error/drop deltas, Zero-Log aggregate socket states (`ESTABLISHED`, `SYN_RECV`, `TIME_WAIT`, `CLOSE_WAIT`), unprivileged async TCP handshake RTT/jitter/loss, synthetic DNS latency, and allowlisted `systemctl is-active` states.
2. **Edge Reverse Proxy (`deploy/nginx/`):** Non-root Nginx terminates HTTP/TLS (`client_max_body_size 256k`, `access_log off`), applies CSP/HSTS headers, forwards REST/HMAC calls to `backend:8000`, and streams `/api/v1/stream/events` with `proxy_buffering off` and `gzip off`.
3. **Non-Blocking Ingestion (`backend/app/api/v1/ingest.py`):** Verifies HMAC-SHA256 + ±60s clock skew + Redis nonce (`SET NX EX 120`), validates the Zero-Log Pydantic v2 schema, inserts into the `server_metrics` TimescaleDB hypertable (`ON CONFLICT DO NOTHING`), publishes a live telemetry frame to Redis Pub/Sub, enqueues an async scoring job (`LPUSH ainguard:queue:ml_scoring`), and immediately returns `202 Accepted`.
4. **Async ML Worker (`backend/app/worker/ml_worker.py`):** Consumes `ml_training` and `ml_scoring` queues via `BRPOP`, evaluates Cold-Start MAD or verified per-server Isolation Forest models, persists `anomalies` with per-feature attributions, and invokes the race-safe Alert Deduplication Engine (`SELECT ... FOR UPDATE`).
5. **Bilingual Reactive Dashboard (`frontend/`):** Subscribes to `telemetry` and `alert` SSE events with automatic token refresh and teardown on logout, rendering LTR-locked Recharts series across both English (`en` LTR, Gregorian) and Persian (`fa` RTL, `Vazirmatn`, Solar Hijri Jalali).

---

## 2. Database & TimescaleDB Design

- **Hypertable (`server_metrics`):** Partitioned by 1-day range chunks on `ts`, composite PK `(ts, server_id)`, columnar compression after `7 days` segmented by `server_id`, and raw retention of `30 days`.
- **Relational Tables:** `users`, `refresh_tokens`, `servers` (with `opaque_alias` and AES-GCM encrypted SHA-256 agent key), `anomalies`, `alerts` (with `dedup_fingerprint`, `occurrence_count`, `cooldown_until`), `ml_models` (with `sha256_checksum`), and trigger-protected append-only `audit_logs`.
