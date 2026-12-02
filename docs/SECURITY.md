# Security-by-Design & Privacy Architecture

AI Network Guardian monitors Tier-0 VPN and Linux infrastructure. Every security and privacy invariant in `GEMINI.md` is enforced technically across the agent, network edge, backend, database, ML runtime, and browser session layers.

---

## 1. Strict Zero-Log VPN Privacy Guarantee

- **Agent Collection Layer (`agent/ainguard_agent/collectors/network.py`):**
  - Iterates OS socket tables reading **only** `conn.status` and `conn.laddr.port`. Remote client peer addresses (`conn.raddr`) are never accessed, bound to variables, or serialized (enforced by a poison-pill `raddr` unit test).
  - Bandwidth rates derive solely from aggregate interface counters (`/proc/net/dev` / `psutil.net_io_counters`).
  - Latency/DNS probes test a single operator-configured synthetic target (`1.1.1.1:443`, `cloudflare.com`), never inspecting user traffic.
- **Ingestion Schema Layer (`backend/app/schemas/metric.py`):**
  - `ConfigDict(extra="forbid")` rejects any payload containing unexpected fields (e.g., `client_ips`) with HTTP `422`.
  - `port_socket_counts` and `service_states` are capped at 20 entries with strict port (`1..65535`) and systemd unit regex validation.
- **Nginx Edge Layer (`deploy/nginx/*.conf`):**
  - `access_log off;` prevents client IP addresses from being written to web server logs.

---

## 2. Agent Authentication & Anti-Poisoning

- **Zero Plaintext Secret Storage (`backend/app/core/security.py`):**
  - Provisioning generates a one-time 256-bit `agk_...` token.
  - Both agent and backend derive `signing_key = SHA-256(agent_token)`.
  - PostgreSQL stores only `AES-256-GCM(AGENT_KEY_PEPPER, signing_key)`. Even a full database dump cannot forge agent signatures without the backend memory/env key.
- **Replay & Skew Defense (`backend/app/core/hmac_auth.py`):**
  - Every `POST /api/v1/ingest/metrics` request signs `<timestamp>.<nonce>.<raw_body>` with `HMAC-SHA256`.
  - Requests outside `±60s` clock skew are rejected (`401`).
  - Verified nonces are cached atomically in Redis (`SET NX EX 120`) **after** cryptographic verification so unauthenticated traffic cannot pollute Redis memory.
- **Agent Transport Hardening (`agent/ainguard_agent/transport.py`):**
  - `follow_redirects=False` prevents signed payloads from following untrusted `3xx` redirects.
  - Buffered retries re-sign headers with fresh send-time `X-Timestamp` and `X-Nonce` while preserving the original observation `ts` inside the JSON body.

---

## 3. Operator Authentication, CSRF & Immutable Audit Trail

- **Argon2id + Timing Equalization (`backend/app/api/v1/auth.py`):**
  - Passwords hashed with OWASP-profile Argon2id; unknown-username logins execute a dummy Argon2id verification to prevent user-enumeration timing leaks.
- **Cookie-Only Sessions (`frontend/src/lib/api.ts`):**
  - Short-lived 15-minute JWT access tokens and single-use rotated 7-day refresh tokens live exclusively in `HttpOnly; SameSite=Strict` cookies (`Secure` controlled by `COOKIE_SECURE`). Zero tokens are stored in `localStorage` or `sessionStorage`.
  - Double-Submit Cookie CSRF middleware (`backend/app/main.py`) validates `X-CSRF-Token` via `hmac.compare_digest` on all cookie-authenticated state mutations while exempting HMAC-authenticated `/api/v1/ingest/metrics`.
- **Immutable Audit Logs (`0001_phase1_initial_timescaledb.py`):**
  - PostgreSQL trigger `trg_audit_logs_immutable` blocks `UPDATE` and `DELETE` statements on `audit_logs` at the database engine level.

---

## 4. Safe ML Deserialization & LLM OPSEC

- **TOCTOU-Free `skops.io` Verification (`ml/pipelines/registry.py`):**
  - Avoids arbitrary `pickle` deserialization.
  - Enforces path containment inside `ml/artifacts/`, reads artifact bytes into memory once, verifies `SHA-256` against `ml_models.sha256_checksum`, checks `skops.io.get_untrusted_types()` against `("sklearn.", "numpy.", "scipy.", "builtins.")`, and fails closed (`ModelIntegrityError`) on mismatch.
- **Two-Layer LLM Anonymizer (`backend/app/core/anonymizer.py`):**
  - Projects server context strictly onto `opaque_alias` (`node-eu-01`) and scrubs IPv4, IPv6, FQDNs, email addresses, and server names/slugs recursively before calling `google-genai`.
  - Separates `system_instruction` from untrusted JSON telemetry and forbids destructive remediation advice.

---

## 5. Container & Edge Hardening

- **Network Segmentation (`docker-compose.yml`):** `timescaledb` and `redis` reside on `data_internal` (`internal: true`, zero exposed host ports). Only `nginx` publishes an edge port.
- **Non-Root Execution:** Every container runs as an unprivileged UID (`postgres`, `redis`, `ainguard:10001`, `nginx:101`) with `no-new-privileges:true` and `cap_drop: [ALL]` on Python workers/APIs.
- **CSV Export Safety (`report_service.py`):** Neutralizes spreadsheet formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`) and sets `Cache-Control: no-store`.
