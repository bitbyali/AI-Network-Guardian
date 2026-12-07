# Security-by-Design & Privacy Architecture

AI Network Guardian monitors Tier-0 VPN and Linux infrastructure. Security and Zero-Log privacy invariants are enforced technically across the monitoring agent, edge proxy, API, database, and browser session layers.

---

## 1. Strict Zero-Log VPN Privacy Guarantee

- **Agent Collection Layer (`agent/ainguard_agent/collectors/`):**
  - Collects only host-level compute/storage utilization (`psutil.cpu_percent`, `virtual_memory`, `disk_usage`), aggregate interface byte/packet counters (`psutil.net_io_counters(pernic=False)`), and allowlisted `systemctl is-active` service checks (`create_subprocess_exec`, never `shell=True`).
  - Never inspects per-client socket tables (`raddr`), DNS queries, user credentials, or packet payloads (`NO Scapy`, `NO CAP_NET_RAW`).
- **Ingestion Schema Layer (`backend/app/schemas/metric.py`):**
  - `ConfigDict(extra="forbid")` rejects any payload containing unexpected or privacy-violating fields (e.g., `client_ips`) immediately with HTTP `422`.
  - `service_states` is capped at 20 entries and validated against both a strict systemd unit regex and the server's configured `allowed_services` allowlist.
- **Nginx Edge Layer (`deploy/nginx/*.conf`):**
  - `access_log off;` ensures operator and node IP addresses are not written to web server access logs.

---

## 2. Agent Authentication & Anti-Poisoning

- **Zero Plaintext Secret Storage (`backend/app/core/security.py`):**
  - Provisioning generates a one-time 256-bit `agk_...` token.
  - Both agent and backend derive `signing_key = SHA-256(agent_token)`.
  - PostgreSQL stores only `AES-256-GCM(AGENT_KEY_PEPPER, signing_key)`.
- **Replay & Clock-Skew Defense (`backend/app/core/hmac_auth.py`):**
  - Every `POST /api/v1/ingest/metrics` request signs `<timestamp>.<nonce>.<raw_body>` with `HMAC-SHA256`.
  - Requests outside `±60s` clock skew are rejected (`401`).
  - Verified nonces are recorded atomically in Redis (`SET NX EX 120`) **after** signature verification to prevent unauthenticated Redis cache pollution.
- **Hardened Agent Transport (`agent/ainguard_agent/transport.py`):**
  - `follow_redirects=False` prevents signed requests from following untrusted redirects.
  - Buffered retries re-sign headers with fresh send-time `X-Timestamp` and `X-Nonce` while preserving the original observation `ts`.

---

## 3. Operator Authentication, CSRF & Immutable Audit Trail

- **Argon2id + Timing Equalization (`backend/app/api/v1/auth.py`):**
  - Passwords hashed with OWASP-profile Argon2id; unknown-username attempts execute a dummy Argon2id verification to equalize response timing.
  - Login attempts are rate-limited in Redis using SHA-256 digests so raw IP addresses are never persisted in Redis keys.
- **Cookie-Only Sessions (`frontend/src/lib/api.ts`):**
  - Short-lived 15-minute JWT access tokens and single-use rotated 7-day refresh tokens live exclusively in `HttpOnly; SameSite=Strict` cookies (`Secure` enforced in production HTTPS). Zero tokens are stored in `localStorage` or `sessionStorage`.
  - Double-Submit Cookie CSRF middleware (`backend/app/main.py`) verifies `X-CSRF-Token` via `hmac.compare_digest` on all cookie-authenticated state-changing requests.
- **Immutable Audit Logs (`0001_phase1_initial_timescaledb.py`):**
  - PostgreSQL trigger `trg_audit_logs_immutable` blocks `UPDATE` and `DELETE` operations on `audit_logs` at the database engine level.

---

## 4. Container & Edge Isolation

- **Network Segmentation (`docker-compose.yml`):** `timescaledb` and `redis` run exclusively on `data_internal` (`internal: true`, zero published host ports). Only unprivileged `nginx` publishes edge ports (`127.0.0.1:8080` in local dev, or `80`/`443` via `docker-compose.prod.yml`).
- **Non-Root Runtime:** All containers run under unprivileged UIDs (`postgres`, `redis`, `ainguard:10001`, `nginx:101`) with `no-new-privileges:true` and `cap_drop: [ALL]` on Python services.
