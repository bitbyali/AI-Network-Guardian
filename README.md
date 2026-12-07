<p align="center">
  <a href="https://github.com/bitbyali/ai-network-guardian" target="_blank" rel="noopener noreferrer">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./docs/screenshots/logo-dark.svg">
      <img width="160" height="160" src="./docs/screenshots/logo-light.svg" alt="AI Network Guardian Logo">
    </picture>
  </a>
</p>

<h1 align="center">🛡️ AI Network Guardian</h1>

<p align="center">
    <strong>Zero-Log, AI-Powered Monitoring & Anomaly Detection for PasarGuard, VPN & Linux Infrastructure</strong>
</p>

---

<br/>
<p align="center">
    <a href="https://www.python.org/" target="_blank">
        <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+" />
    </a>
    <a href="https://fastapi.tiangolo.com/" target="_blank">
        <img src="https://img.shields.io/badge/FastAPI-Async-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
    </a>
    <a href="https://www.timescale.com/" target="_blank">
        <img src="https://img.shields.io/badge/TimescaleDB-PG16-FDB515?style=flat-square&logo=postgresql&logoColor=black" alt="TimescaleDB" />
    </a>
    <a href="./docs/SECURITY.md" target="_blank">
        <img src="https://img.shields.io/badge/privacy-strict%20zero--log-10B981?style=flat-square&logo=shield&logoColor=white" alt="Strict Zero-Log" />
    </a>
    <a href="https://github.com/bitbyali/ai-network-guardian/blob/main/LICENSE" target="_blank">
        <img src="https://img.shields.io/github/license/bitbyali/ai-network-guardian?style=flat-square" alt="License" />
    </a>
    <a href="https://github.com/bitbyali/ai-network-guardian" target="_blank">
        <img src="https://img.shields.io/github/stars/bitbyali/ai-network-guardian?style=social" alt="GitHub Stars" />
    </a>
</p>

<p align="center">
  <a href="./README.md">
  🇺🇸 English
  </a>
   /
  <a href="./README-fa.md">
  🇮🇷 فارسی
  </a>
</p>

<p align="center">
  <a href="https://github.com/bitbyali/ai-network-guardian" target="_blank" rel="noopener noreferrer">
    <img src="./docs/screenshots/dashboard-preview.svg" alt="AI Network Guardian Dashboard Preview" width="600" height="auto">
  </a>
</p>

## 📋 Table of Contents

- [📖 Overview](#-overview)
- [🤔 Why AI Network Guardian?](#-why-ai-network-guardian)
  - [✨ Features](#-features)
  - [✅ Completed Milestones](#-completed-milestones)
  - [🚧 Work in Progress / Placeholders](#-work-in-progress--placeholders)
- [🧱 Tech Stack](#-tech-stack)
- [📂 Project Structure](#-project-structure)
- [🔌 API Routes](#-api-routes)
- [🖥️ Frontend Pages](#-frontend-pages)
- [🚀 Installation Guide](#-installation-guide)
- [🔐 Security Notes](#-security-notes)
- [📚 Documentation](#-documentation)

---

# 📖 Overview

> **What is AI Network Guardian?**

AI Network Guardian is a production-grade, security-first observability and anomaly detection platform purpose-built for **PasarGuard**, **Xray**, **WireGuard**, **OpenVPN**, and general **Linux** infrastructure. Built with **FastAPI (Async Python)**, **TimescaleDB**, **Redis**, **Scikit-learn**, and **React 18**, it delivers real-time telemetry streaming, explainable machine learning anomaly detection, capacity saturation forecasting, and an anonymized bilingual AI Security Analyst — while strictly enforcing **Zero-Log VPN privacy**.

---

## 🤔 Why AI Network Guardian?

Standard server monitoring suites often over-collect sensitive connection metadata, run privileged packet-sniffing agents as `root`, or flood operators with opaque threshold alerts. AI Network Guardian monitors fleet health exclusively through unprivileged OS counters and synthetic probes, verifies every agent payload with anti-replay `HMAC-SHA256`, explains which exact features caused an anomaly, and renders seamlessly in both **English (`LTR`)** and **Persian (`RTL` + Solar Hijri Jalali)** from one unified Dark-Luxury dashboard.

### ✨ Features

**🛡️ Strict Zero-Log & Least-Privilege Security**

- **Zero-Log VPN Compliance:** Never collects, logs, or stores client source IP addresses, user DNS queries, browsing metadata, credentials, or packet payloads — only aggregate socket state counts (`ESTABLISHED`, `SYN_RECV`, `TIME_WAIT`, `CLOSE_WAIT`)
- **Unprivileged Agent (`NO root`, `NO Scapy`, `NO CAP_NET_RAW`):** Runs as a locked-down `ainguard-agent` systemd user (`NoNewPrivileges=true`, `ProtectSystem=strict`, empty `CapabilityBoundingSet=`)
- **Anti-Poisoning HMAC Ingestion:** Per-node derived signing keys encrypted at rest with `AES-256-GCM`, validated via `HMAC-SHA256` (`±60s` clock skew + Redis `SET NX` nonce replay cache)
- **Hardened Operator Sessions:** `Argon2id` password hashing, short-lived `HttpOnly` + `SameSite=Strict` JWT/refresh cookies, Double-Submit `X-CSRF-Token` guard, RBAC (`admin`, `operator`, `viewer`), and PostgreSQL trigger-enforced immutable `audit_logs`

**🧠 Explainable ML & Capacity Forecasting**

- **Two-Stage Anomaly Engine:** Deterministic **Cold-Start Rolling MAD** detector (with domain noise floors for flat-zero metrics) transitioning automatically to per-server **Isolation Forest** models
- **Fail-Closed Model Registry:** Artifacts persisted via `skops.io` and verified in memory against `SHA-256` checksums and strict type allowlists before loading
- **Per-Feature Attribution:** Normalized contribution weights and Z-scores mapped to localized reason codes (`CPU_SPIKE`, `SYN_RECV_SURGE`, `PACKET_LOSS_SPIKE`, `MEMORY_PRESSURE`, `LATENCY_DEGRADATION`)
- **Saturation Forecasting:** `EWMA + OLS` linear trend projection estimating hours to 90% CPU, RAM, disk, and bandwidth thresholds

**🤖 Anonymized Bilingual AI Security Analyst**

- **Two-Layer OPSEC Anonymizer:** Replaces real server IPs, FQDNs, and hostnames with opaque aliases (e.g., `node-eu-01`) before any external `google-genai` API call
- **Offline-Safe Deterministic Fallback:** Automatically serves structured English and Persian incident diagnostics even when `GEMINI_API_KEY` is unconfigured

**🌐 Real-Time Bilingual Dashboard & Edge Architecture**

- **Live SSE Streaming:** Redis Pub/Sub over unbuffered Nginx **Server-Sent Events** for instant fleet telemetry and deduplicated incident alerts
- **Native Bilingual UX:** Full **English (`LTR`, Gregorian)** and **Persian (`RTL`, `Vazirmatn`, Solar Hijri Jalali)** localization with RTL-safe Recharts visualizations
- **Isolated Container Topology:** Non-root containers across internal Docker networks (`timescaledb` and `redis` never exposed to `0.0.0.0`), fronted by hardened unprivileged Nginx (`access_log off`, CSP, HSTS)

### ✅ Completed Milestones

- **Milestones 0–2 (Core Foundation & Agent):** Security-by-Design schema, TimescaleDB hypertables + compression/retention policies, Argon2id/Cookie/CSRF RBAC auth, immutable audit logs, HMAC-SHA256 ingestion pipeline, and standalone unprivileged `ainguard-agent` with bounded offline retry buffer
- **Milestone 3 (Bilingual Live Dashboard):** Dark-Luxury React 18 + TypeScript interface, EN/FA (`LTR`/`RTL`) switching, Solar Hijri date formatting, and live SSE telemetry feed
- **Milestone 4 (Explainable ML & Alert Engine):** Cold-Start MAD + per-server Isolation Forest, `SHA-256` verified `skops` registry, per-feature attribution, and cooldown-aware alert deduplication *(Note: initial Precision/Recall/F1 evaluation in `ml/evaluation/benchmark.py` is validated on labeled synthetic fault datasets — live production traffic tuning is scheduled on the roadmap)*
- **Milestones 5–6 (Forecasting, AI Analyst & Edge Hardening):** EWMA capacity forecasting, anonymized Gemini/deterministic AI analyst, formula-safe CSV/JSON audit exports, hardened unprivileged Nginx (`dev` & `prod` TLS 1.3 configs), and full-stack Docker Compose isolation

### 🚧 Work in Progress / Placeholders

- **Phase 2 module** (`frontend/src/pages/Phase2ModulePlaceholder.tsx`) — placeholder page; feature set not yet implemented
- **ML Worker service** — ML scoring pipeline (`backend/app/worker/`) exists locally but is **not yet wired into `docker-compose.yml`**; run `ml/evaluation/benchmark.py` locally for synthetic validation
- **ACME / automated TLS certificate provisioning** — manual certificate staging only (`deploy/nginx/nginx.prod.conf`)
- **Auto-enrollment & OTA agent updates** — planned, not implemented
- **External notification channels** (Telegram Bot, signed Webhooks) — planned, not implemented
- **TimescaleDB backup/restore tooling** — planned, not implemented

---

# 🧱 Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18+, TypeScript, Vite, Tailwind CSS, `i18next` + `react-i18next`, Recharts, Framer Motion, TanStack Query |
| Backend | Python 3.11+, FastAPI (async), Pydantic v2, SQLAlchemy 2.0 (async with `asyncpg`), Alembic (migrations) |
| Database | PostgreSQL 16 + TimescaleDB extension (hypertables, compression, retention policies) |
| Queue / Cache / Realtime | Redis 7 (rate limiting, nonce replay cache, async worker queueing, Pub/Sub for SSE) |
| Machine Learning | Scikit-learn (Isolation Forest), Pandas, NumPy, SciPy, `skops` / checksum-verified `joblib` |
| AI Analysis Assistant | Provider-agnostic LLM adapter supporting **Google Gemini API** (`google-genai`) with deterministic rule-based bilingual fallback |
| Monitoring Agent | Lightweight standalone Python package (`psutil`, `httpx`, `dnspython`) |
| Infrastructure | Docker, Docker Compose, Nginx (TLS termination, security headers, reverse proxy, SSE support) |

---

# 📂 Project Structure

```text
ai-network-guardian/
├── GEMINI.md                   # Engineering constitution / security invariants
├── README.md                   # This file (English)
├── README-fa.md                # Persian documentation
├── .env.example                # Environment configuration template (copy to .env)
├── .gitignore                  # Git ignore rules
├── docker-compose.yml          # Stack: Nginx, Backend, Frontend, TimescaleDB, Redis
├── docker-compose.dev.yml      # Local development override
├── docker-compose.prod.yml     # Production TLS override
├── backend/
│   ├── app/
│   │   ├── api/v1/             # health, auth, servers, ingest, metrics, reporting, sse
│   │   ├── core/               # config, security (Argon2, JWT, HMAC), rate-limit, audit, anonymizer
│   │   ├── db/                 # Async engine, TimescaleDB setup, Alembic migrations
│   │   ├── models/             # SQLAlchemy ORM models (metric, reporting)
│   │   ├── schemas/            # Pydantic v2 schemas (metric, reporting)
│   │   ├── services/           # Business logic services
│   │   ├── worker/             # Async ML scoring worker (exists locally; not in docker-compose yet)
│   │   ├── cli.py              # Seed admin + migrations
│   │   ├── main.py             # FastAPI app factory (CSRF, security headers)
│   │   └── Dockerfile
│   ├── pyproject.toml
│   └── tests/
├── ml/
│   ├── pipelines/              # features, cold_start (MAD), isolation_forest, registry
│   ├── explainability/         # per-feature attribution + reason codes
│   ├── evaluation/             # benchmark.py (synthetic fault detection)
│   ├── artifacts/              # Versioned model artifacts + SHA-256 manifests (gitignored)
│   └── datasets/               # Synthetic / real dataset directories
├── agent/
│   ├── ainguard_agent/         # collectors, transport (HMAC), signer, buffer, agent_loop, simulator
│   ├── systemd/                # Hardened ainguard-agent.service template
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── i18n/               # en.json, fa.json, config, Jalali/Gregorian formatters
│   │   ├── components/         # Reusable Dark Luxury UI primitives + RTL-safe chart wrappers
│   │   ├── pages/              # Login, Overview, Servers, ServerDetails, Reports, Settings, Phase2 placeholder
│   │   ├── hooks/              # SSE stream hook, auth hook, API queries
│   │   └── lib/                # API client, direction/font manager
│   ├── Dockerfile
│   └── package.json
├── deploy/
│   └── nginx/                  # Hardened reverse proxy config (dev + prod TLS 1.3)
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SECURITY.md
│   ├── ML_PIPELINE.md
│   └── AGENT_DEPLOYMENT.md
└── scripts/
    ├── install-panel.sh        # One-click panel installer (interactive)
    └── install-node.sh         # One-click agent node installer (interactive)
```

---

# 🔌 API Routes

All routes are prefixed with `/api/v1`:

| Route | Description | Auth |
|-------|-------------|------|
| `GET /health` | Health check | Public |
| `POST /auth/login` | Operator login (cookie-based) | Public |
| `POST /auth/refresh` | Refresh access token | Cookie |
| `GET /servers` | List monitored servers | RBAC |
| `POST /ingest/metrics` | Agent telemetry ingestion (HMAC signed) | Agent HMAC |
| `GET /metrics` | Historical metric queries | RBAC |
| `GET /reporting` | CSV/JSON audit exports | RBAC |
| `GET /sse` | Server-Sent Events stream | Cookie |

> **CSRF Note:** State-changing requests carrying session cookies require a valid `X-CSRF-Token` double-submit header. The agent ingest endpoint (`/api/v1/ingest/metrics`) is CSRF-exempt and strictly HMAC-authenticated instead.

---

# 🖥️ Frontend Pages

| Page | Path | Status |
|------|------|--------|
| Login | `LoginPage.tsx` | ✅ Implemented |
| Overview / Dashboard | `OverviewPage.tsx` | ✅ Implemented |
| Servers (fleet list) | `ServersPage.tsx` | ✅ Implemented |
| Server Details | `ServerDetailsPage.tsx` | ✅ Implemented |
| Reports | `ReportsPage.tsx` | ✅ Implemented |
| Settings | `SettingsPage.tsx` | ✅ Implemented |
| Phase 2 Module | `Phase2ModulePlaceholder.tsx` | 🚧 Placeholder |

Bilingual support: **English (`LTR`)** and **Persian (`RTL`, Solar Hijri Jalali)** via `i18next`.

---

# 🚀 Installation Guide

## Option A — Interactive One-Click Panel Installer (Linux / macOS — Recommended)

Run directly on a fresh server (clones the repository automatically if not already inside it):

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install.sh -o install.sh && bash install.sh
```

Or run from a local checkout:

```bash
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
bash scripts/install.sh
```

What [`scripts/install-panel.sh`](./scripts/install-panel.sh) automates:

- Verifies `docker` and `docker compose` (v2+) availability before making changes
- Prompts interactively for your initial `ADMIN_USERNAME` and hidden `ADMIN_PASSWORD` (with confirmation)
- Creates `.env` from `.env.example` if absent, enforces restrictive `chmod 600` permissions, safely escapes special characters, and generates 256-bit cryptographic secrets (`POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET_KEY`, `AGENT_KEY_PEPPER`) only when unset or still at template defaults
- Builds and launches the isolated stack via `docker compose up -d --build`
- Stores `ADMIN_USERNAME` and `ADMIN_PASSWORD` directly in `.env` so you can update them there anytime later and run `docker compose up -d` to sync

## Option B — Manual Setup (Linux / macOS / Windows)

**Linux / macOS:**

```bash
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
cp .env.example .env
chmod 600 .env
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/bitbyali/ai-network-guardian.git
cd ai-network-guardian
Copy-Item .env.example .env
```

> **Important:** Edit `.env` before launching and replace placeholder values (`POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `JWT_SECRET_KEY`, `AGENT_KEY_PEPPER`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD`) with strong secrets:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

**Launch the Isolated Full-Stack Services:**

```bash
docker compose up -d --build
docker compose ps
```

### 📋 After installation:

**📋 Watch the logs** (press `Ctrl+C` to stop)

```bash
docker compose logs -f
```

**⚙️ Config & Admin Credentials:** `./.env` (`chmod 600`, created from `./.env.example`)

- `ADMIN_USERNAME` and `ADMIN_PASSWORD` live directly inside `./.env`. To change your admin username or password later, edit them inside `./.env` (keeping single quotes around `ADMIN_PASSWORD`) and run `docker compose up -d`

**🌐 Local Gateway Entrypoint:** `http://127.0.0.1:8080`

- Only the unprivileged `nginx` container binds to host loopback (`127.0.0.1:8080`); `timescaledb`, `redis`, `backend`, and `frontend` remain strictly on internal Docker networks
- Sign in using `ADMIN_USERNAME` and `ADMIN_PASSWORD` from `.env` (seeded and synced idempotently by the `migrate` init container)

**🔒 Production TLS 1.3 Deployment (`docker-compose.prod.yml` + `deploy/nginx/nginx.prod.conf`):**

- Stage your TLS certificate chain (`fullchain.pem` `0644` and `privkey.pem` `0600`, owned by `101:101` for unprivileged Nginx) in `/etc/ainguard/certs`
- Set `APP_ENV=production`, `COOKIE_SECURE=true`, and `CORS_ORIGINS=["https://YOUR_DOMAIN"]` in `.env`
- Launch with the production Compose override:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

**🛠️ Local Host Development Override (`docker-compose.dev.yml`):**

- To run host-side `pytest`, local `uvicorn`, or the synthetic ML benchmark against containerized TimescaleDB and Redis (bound strictly to `127.0.0.1:5432` and `127.0.0.1:6379`):

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d timescaledb redis
```

**🔗 For remote server testing without a domain:** Use SSH port forwarding:

```bash
ssh -L 8080:127.0.0.1:8080 user@serverip
```

Then access: `http://127.0.0.1:8080`

> ⚠️ **Testing only** - For production deployments with remote agents, configure HTTPS via `deploy/nginx/nginx.prod.conf`.

### 🔧 Next Steps (Node / Monitoring Agent Deployment):

Deploy the unprivileged Zero-Log `ainguard-agent` on any Linux, PasarGuard, Xray, WireGuard, or OpenVPN node using the interactive one-click node installer (full manual & production reference in [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md)):

**One-Click Node Installer (Linux / PasarGuard VPN Nodes — Recommended):**

```bash
sudo bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install-node.sh)
```

*(Or from a cloned checkout: `sudo ./scripts/install-node.sh`)*

What [`scripts/install-node.sh`](./scripts/install-node.sh) automates:

- Creates the locked-down unprivileged `ainguard-agent` system user (`NO root` runtime, `NO Scapy`, `NO CAP_NET_RAW`) and installs `/opt/ainguard-agent/venv`
- Writes credentials with strict `0600` permissions and safe single-quote escaping to both editable `./.env` and `/etc/ainguard/agent.env` (owned by `ainguard-agent`)
- Installs, enables, and restarts the hardened `ainguard-agent.service` systemd unit when systemd is present
- Prints a complete **Node Connection & Main Panel Summary** block at the end

---

# 🔐 Security Notes

⚠️ **Read before deploying:**

1. **Never commit `.env`.** It is gitignored, but if you already created one locally, treat it as sensitive and rotate secrets before pushing.
2. **Change default credentials.** `.env.example` ships with predictable placeholder values for `JWT_SECRET_KEY`, `AGENT_KEY_PEPPER`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD`. The installer will replace them with random secrets only if they are still at template defaults — if you manually set weak values, they are preserved.
3. **Agent HMAC keys** are encrypted at rest with `AES-256-GCM` using `AGENT_KEY_PEPPER`. Rotate this pepper if you suspect compromise.
4. **No remote code execution.** The agent never uses `Scapy`, `CAP_NET_RAW`, or `shell=True`. Metrics are collected solely via unprivileged OS interfaces (`psutil`, `/proc/net/dev`, TCP connect latency, `dnspython` timing).
5. **Zero outbound PII.** The AI anonymizer strips real IPs and hostnames before any external LLM call. Set `GEMINI_API_KEY=` to use the built-in deterministic fallback and keep all analysis offline.

---

# 📚 Documentation

| Document | Description |
|----------|-------------|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | System architecture & data pipeline |
| [`docs/SECURITY.md`](./docs/SECURITY.md) | Security-by-design & Zero-Log controls |
| [`docs/ML_PIPELINE.md`](./docs/ML_PIPELINE.md) | Explainable ML & forecasting pipeline |
| [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md) | Linux & PasarGuard agent deployment guide |
| [`GEMINI.md`](./GEMINI.md) | Engineering constitution / security invariants |
| [`README-fa.md`](./README-fa.md) | مستندات فارسی (Persian README) |

> **Contributing:** Issues, security reviews, and pull requests are welcome on [GitHub](https://github.com/bitbyali/ai-network-guardian).

---

<p align="center">
  Made with ❤️ for resilient, privacy-preserving infrastructure
</p>