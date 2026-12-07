# Architecture & Decoupled Data Pipeline

## 1. End-to-End Telemetry Flow

1. **Collection (`agent/`):** Every `N` seconds (default `10s`), unprivileged `ainguard-agent` gathers CPU, 1m load, RAM, disk usage, system uptime, monotonic interface RX/TX byte and packet rates, and allowlisted `systemctl is-active` unit states — strictly without touching per-client sockets or network packets.
2. **Edge Reverse Proxy (`deploy/nginx/`):** Non-root Nginx (`UID 101`) terminates HTTP/TLS 1.3 (`client_max_body_size 256k`, `access_log off`), enforces CSP/HSTS headers, proxies REST/HMAC calls to `backend:8000`, serves the React SPA from `frontend:8080`, and streams `/api/v1/stream/events` with `proxy_buffering off` and `gzip off`.
3. **Non-Blocking Ingestion (`backend/app/api/v1/ingest.py`):** Verifies `HMAC-SHA256` + `±60s` clock skew + Redis nonce (`SET NX EX 120`), validates the strict Zero-Log Pydantic v2 schema (`extra="forbid"`), writes to the `server_metrics` TimescaleDB hypertable (`ON CONFLICT DO NOTHING`), resolves open outage windows, updates per-server resource maxima (`server_resource_max`), publishes a live SSE event to Redis Pub/Sub, and returns `202 Accepted`.
4. **Stale-Node Outage Watchdog (`backend/app/main.py`):** Background lifespan task checks active nodes every `15s`; when a node stops reporting beyond `max(60s, 3 * collection_interval_sec)`, it transitions the node to `offline` and opens a `server_outage_windows` record automatically.
5. **Bilingual Reactive Dashboard (`frontend/`):** Subscribes to live SSE telemetry with automatic token refresh and clean logout teardown, rendering multi-resolution TimescaleDB `time_bucket` charts, per-server throughput cards, and Telegram-ready fleet health reports in English (`LTR`) and Persian (`RTL`, Solar Hijri Jalali).

---

## 2. Database & TimescaleDB Design

- **Hypertable (`server_metrics`):** Partitioned by 1-day range chunks on `ts`, composite PK `(ts, server_id)`, automated columnar compression after `7 days` segmented by `server_id`, and persisted metric retention of `30 days`.
- **Relational Tables:**
  - `users` & `refresh_tokens`: Argon2id operator accounts, RBAC roles (`admin`, `operator`, `viewer`), and SHA-256 hashed single-use refresh tokens.
  - `servers`: Monitored nodes with `opaque_alias` (`node-eu-01`), allowlisted `systemd` units, and `AES-256-GCM` envelope-encrypted `SHA-256` agent signing keys.
  - `server_outage_windows`: Start/resolve timestamps, duration in seconds, and severity (`offline`, `degraded`) for every node outage window.
  - `server_resource_max`: Peak `cpu_pct`, `ram_pct`, `disk_pct`, and `net_throughput_bps` per node alongside threshold-crossing timestamps (`90%` compute/storage and `1.5x` rolling 60m throughput spike).
  - `audit_logs`: Append-only security audit trail protected by PostgreSQL trigger `trg_audit_logs_immutable`.
