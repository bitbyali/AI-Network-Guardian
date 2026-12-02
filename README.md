# AI Network Guardian

**Production-Grade, Zero-Log AI-Powered VPN & Linux Infrastructure Monitoring Platform**

AI Network Guardian monitors Linux servers and VPN nodes (PasarGuard, Xray, WireGuard, OpenVPN) using strictly unprivileged operational telemetry, TimescaleDB hypertables, two-stage explainable ML anomaly detection (Cold-Start Rolling MAD → Checksum-Verified Isolation Forest), predictive saturation forecasting, an anonymized bilingual AI Security Analyst, and a Dark-Luxury English/Persian (RTL/LTR) dashboard.

---

## Non-Negotiable Security & Privacy Highlights

- **Strict Zero-Log VPN Privacy:** Never collects, transmits, logs, or stores client source IP addresses, user DNS queries, browsing metadata, credentials, or packet payloads. Active sessions are tracked solely as aggregate socket state counts (`ESTABLISHED`, `SYN_RECV`, `TIME_WAIT`, `CLOSE_WAIT`).
- **Least-Privilege Agent (`NO root`, `NO Scapy`, `NO CAP_NET_RAW`):** Runs as an unprivileged `ainguard-agent` systemd user (`NoNewPrivileges=true`, `ProtectSystem=strict`, empty `CapabilityBoundingSet=`).
- **Anti-Poisoning HMAC-SHA256 Ingestion:** Per-agent SHA-256 derived keys encrypted at rest with AES-256-GCM; every ingestion request requires fresh `X-Timestamp` (±60s skew), `X-Nonce` (Redis replay cache), and `X-Signature`.
- **Hardened Operator Sessions:** Argon2id password hashing, 15m JWT access + rotated 7d refresh cookies (`HttpOnly`, `SameSite=Strict`), Double-Submit `X-CSRF-Token` guard, RBAC (`admin`, `operator`, `viewer`), and PostgreSQL trigger-enforced immutable `audit_logs`.
- **Fail-Closed ML & Anonymized AI:** `skops.io` artifacts verified via TOCTOU-free `SHA-256` + type allowlists before deserialization; real hostnames/IPs scrubbed and replaced with opaque aliases (`node-eu-01`) prior to Gemini API calls, with automatic offline-safe deterministic EN/FA fallback.

---

## System Architecture

```mermaid
flowchart LR
    Agent["Unprivileged Agent\n(psutil + TCP/DNS Probes)"] -->|"HTTPS + HMAC-SHA256\n(±60s + Nonce)"| Nginx["Hardened Nginx (:8080/:443)\n(Zero-Log, CSP, SSE Unbuffered)"]
    Nginx --> API["FastAPI Async Backend"]
    API -->|"Hypertable Write"| TSDB[("PostgreSQL 16 +\nTimescaleDB")]
    API -->|"Queue & Pub/Sub"| Redis[("Redis 7")]
    Redis --> Worker["Async ML Worker\n(Cold-Start MAD / Isolation Forest)"]
    Worker -->|"Verified .skops + Alerts"| TSDB
    Worker -->|"Live Alert Events"| Redis
    Redis -->|"Live SSE Stream"| Nginx
    Nginx --> UI["React 18 Bilingual UI\n(EN LTR / FA RTL + Jalali)"]
```

---

## Quick Start (Full-Stack Docker Compose)

### 1. Configure `.env`
Copy `.env.example` to `.env` and populate strong random secrets:
```powershell
Copy-Item .env.example .env
```

### 2. Launch the Complete Isolated Stack
```powershell
docker compose up -d --build
docker compose ps
```
- **Sole Exposed Host Port:** `http://127.0.0.1:8080` (Nginx reverse proxy; TimescaleDB, Redis, Backend, Worker, and Frontend remain strictly isolated on internal Docker networks).
- Default bootstrap credentials come from `INITIAL_ADMIN_USERNAME` and `INITIAL_ADMIN_PASSWORD` in `.env` (seeded idempotently by the `migrate` init container).

---

## Streaming Synthetic Telemetry (`[DEV/SYNTHETIC]` Simulator)

To populate live charts, SSE streams, and anomaly alerts locally without a remote VPS:

```powershell
# Start local loopback port overrides if running the simulator against local backend:8000,
# or point directly at the Nginx gateway http://127.0.0.1:8080:
agent\.venv\Scripts\python.exe -m ainguard_agent.simulator --backend-url http://127.0.0.1:8080 --scenario mixed_cycle --samples 30 --interval 2
```
Available scenarios: `normal`, `cpu_spike`, `ram_leak`, `network_degradation`, `syn_flood`, `mixed_cycle`. All simulator nodes are tagged `sim-dev-*` (`[DEV / SYNTHETIC]`).

---

## Local Development & Automated Test Suites

When running host-side `pytest` against containerized TimescaleDB & Redis, include `docker-compose.dev.yml` to bind `127.0.0.1:5432` and `127.0.0.1:6379`:

```powershell
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d timescaledb redis

# 1. Backend + ML + Security Integration Tests
$env:PYTHONPATH=".;backend"
backend\.venv\Scripts\pytest.exe backend\tests -v

# 2. Synthetic ML Precision/Recall/F1 Benchmark
backend\.venv\Scripts\python.exe -m ml.evaluation.benchmark

# 3. Standalone Agent Zero-Log & Transport Unit Tests
agent\.venv\Scripts\pytest.exe agent\tests\test_collectors_zerolog.py agent\tests\test_signer_and_buffer.py -v

# 4. Frontend TypeScript, Vitest & Production Build
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run build
```

---

## Documentation Index

- [Architecture & Data Flow](docs/ARCHITECTURE.md)
- [Security-by-Design & Zero-Log Controls](docs/SECURITY.md)
- [Explainable ML & Forecasting Pipeline](docs/ML_PIPELINE.md)
- [Linux / PasarGuard VPS Agent Deployment Guide](docs/AGENT_DEPLOYMENT.md)
