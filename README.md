<p align="center">
  <a href="https://github.com/bitbyali/AI-Network-Guardian" target="_blank" rel="noopener noreferrer">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./docs/screenshots/logo-dark.svg">
      <img width="160" height="160" src="./docs/screenshots/logo-light.svg" alt="AI Network Guardian Logo">
    </picture>
  </a>
</p>

<h1 align="center">🛡️ AI Network Guardian</h1>

<p align="center">
    <strong>Zero-Log Real-Time Telemetry, Outage Intelligence & Fleet Monitoring for PasarGuard, VPN & Linux Infrastructure</strong>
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
    <a href="https://github.com/bitbyali/AI-Network-Guardian/blob/main/LICENSE" target="_blank">
        <img src="https://img.shields.io/github/license/bitbyali/AI-Network-Guardian?style=flat-square" alt="License" />
    </a>
    <a href="https://github.com/bitbyali/AI-Network-Guardian" target="_blank">
        <img src="https://img.shields.io/github/stars/bitbyali/AI-Network-Guardian?style=social" alt="GitHub Stars" />
    </a>
</p>

<p align="center">
  <a href="./README.md">🇺🇸 English</a>
   /
  <a href="./README-fa.md">🇮🇷 فارسی</a>
</p>

<p align="center">
  <a href="https://github.com/bitbyali/AI-Network-Guardian" target="_blank" rel="noopener noreferrer">
    <img src="./docs/screenshots/dashboard-preview.svg" alt="AI Network Guardian Dashboard Preview" width="600" height="auto">
  </a>
</p>

## 📋 Table of Contents

- [📖 Overview](#-overview)
- [✨ Core Capabilities](#-core-capabilities)
- [🧱 Tech Stack](#-tech-stack)
- [📂 Project Structure](#-project-structure)
- [🔌 API Routes](#-api-routes)
- [🖥️ Frontend Pages](#-frontend-pages)
- [🚀 Installation Guide](#-installation-guide)
- [🔐 Security Notes](#-security-notes)
- [📚 Documentation](#-documentation)

---

# 📖 Overview

**AI Network Guardian** is a security-first, real-time infrastructure monitoring and outage reporting platform purpose-built for **PasarGuard**, **Xray**, **WireGuard**, **OpenVPN**, and **Linux** servers. Built with **FastAPI (Async Python)**, **PostgreSQL 16 + TimescaleDB**, **Redis 7**, and **React 18**, it delivers live SSE telemetry streaming, multi-resolution time-series analytics, automated outage window tracking, peak resource fingerprinting, and Telegram-ready fleet health JSON exports — while strictly enforcing **Zero-Log VPN privacy**.

---

# ✨ Core Capabilities

**🛡️ Strict Zero-Log & Least-Privilege Architecture**
- **Zero-Log VPN Compliance:** Never collects, logs, or stores client source IP addresses, user DNS queries, socket tables, browsing metadata, credentials, or packet payloads (`extra="forbid"` schema enforcement + Nginx `access_log off`).
- **Unprivileged Monitoring Agent (`NO root`, `NO Scapy`, `NO CAP_NET_RAW`):** Runs under a dedicated locked-down `ainguard-agent` systemd user (`NoNewPrivileges=true`, `ProtectSystem=strict`, empty `CapabilityBoundingSet=`), collecting compute (`CPU`, `Load`, `RAM`, `Disk`, `Uptime`), aggregate interface throughput (`RX/TX Bps & PPS`), and allowlisted `systemd` unit states.
- **Anti-Poisoning HMAC-SHA256 Ingestion:** Per-node signing keys derived via `SHA-256` and encrypted at rest with `AES-256-GCM` (`AGENT_KEY_PEPPER`), verified on every request with `±60s` clock-skew bounds, Redis `SET NX` nonce replay protection, and a bounded `500`-sample offline ring buffer.
- **Hardened Operator Sessions:** `Argon2id` password hashing with timing equalization, short-lived `HttpOnly` + `SameSite=Strict` JWT/refresh cookies, Double-Submit `X-CSRF-Token` protection, RBAC (`admin`, `operator`, `viewer`), and PostgreSQL trigger-enforced append-only `audit_logs`.

**📊 Real-Time Fleet Telemetry & Outage Reporting**
- **Live SSE Streaming:** Instant metric updates streamed via Redis Pub/Sub and unbuffered Nginx Server-Sent Events (`/api/v1/stream/events`).
- **TimescaleDB Hypertable Analytics:** Multi-resolution `time_bucket` aggregation (`10s`, `1m`, `5m`, `1h`, `6h`, `1d`), hourly/daily/30-day node throughput summaries, automated `7-day` columnar compression, and **`30-day` full metric retention** on the main server.
- **Automated Outage Windows & Resource Maxima:** Background heartbeat watchdog automatically records node downtime intervals (`server_outage_windows`) and tracks per-server peak utilization (`server_resource_max`) with `90%` compute/storage thresholds and `1.5x` rolling 60-minute network spike detection.
- **Analytical SLA Reports & Multi-Format Exports:** Windowed (`1h`, `24h`, `7d`, `30d`) and per-server analytical reporting (`/api/v1/reports/summary`) featuring plain-language executive insights, SLA uptime `%`, exact downloaded/uploaded/total traffic volume (`GB`/`TB`), interactive Recharts comparison & trend charts, 4-sheet **Excel (`.xlsx`)** workbooks (`write-excel-file`), **UTF-8 BOM CSV**, print-ready **PDF**, and dual **Human-Readable + Bot JSON Telegram** outputs.
- **Ultra-Low Resource Footprint:** Tuned SQLAlchemy pooling, TimescaleDB/Redis memory profiles, OWASP Argon2id + `malloc_trim`, and lightweight 60s healthchecks keep the entire 5-container stack at **~`123 MiB` RAM** and `< 1.5%` CPU on a 2 GB VPS.

**🌐 Native Bilingual UX & One-Click Deployment**
- **Bilingual Dark-Luxury UI:** Seamless **English (`LTR`, Gregorian)** and **Persian (`RTL`, `Vazirmatn`, Solar Hijri Jalali)** interface with RTL-safe Recharts visualizations and responsive desktop/mobile navigation.
- **Interactive Manager (`scripts/install.sh`):** Menu-driven installer handling Docker setup, Domain + Let's Encrypt TLS 1.3 (Certbot) or IP HTTP mode, non-destructive panel updates, and automatic local/remote monitoring agent provisioning.

---

# 🧱 Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, `i18next` + `react-i18next`, Recharts, Framer Motion, TanStack Query |
| Backend | Python 3.11+, FastAPI (async), Pydantic v2, SQLAlchemy 2.0 (`asyncpg`), Alembic |
| Database | PostgreSQL 16 + TimescaleDB (hypertables, `time_bucket`, 7d compression, 30d retention) |
| Cache / Realtime | Redis 7 (login rate limiting, HMAC nonce replay cache, SSE Pub/Sub) |
| Monitoring Agent | Standalone Python package (`psutil`, `httpx`, `pydantic`) + hardened `systemd` unit |
| Edge / Infra | Docker, Docker Compose, unprivileged Nginx (`UID 101`, TLS 1.3, HSTS, CSP, unbuffered SSE) |

---

# 📂 Project Structure

```text
ai-network-guardian/
├── GEMINI.md                   # Engineering constitution & security invariants
├── README.md                   # English documentation
├── README-fa.md                # Persian documentation (مستندات فارسی)
├── .env.example                # Environment configuration template
├── docker-compose.yml          # Isolated stack: Nginx, Backend, Migrate, Frontend, TimescaleDB, Redis
├── docker-compose.dev.yml      # Local host development override (loopback DB/Redis)
├── docker-compose.prod.yml     # Production HTTPS (TLS 1.3, ports 80/443) override
├── backend/
│   ├── app/
│   │   ├── api/v1/             # health, auth, servers, ingest, metrics, reporting, sse
│   │   ├── core/               # config, security (Argon2id, JWT, AES-GCM), hmac_auth, rate_limit, audit, anonymizer
│   │   ├── db/                 # Async SQLAlchemy engine, Redis session, Alembic migrations (0001..0009)
│   │   ├── models/             # ORM models: user, server, metric, reporting, audit_log
│   │   ├── schemas/            # Pydantic v2 schemas: auth, server, metric, reporting
│   │   ├── cli.py              # Idempotent admin seeding & credential sync
│   │   └── main.py             # FastAPI app factory, CSRF middleware & stale-node outage watchdog
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── tests/                  # Auth/RBAC/CSRF & HMAC ingestion/reporting test suites
├── agent/
│   ├── ainguard_agent/         # System/network/service collectors, HMAC signer, ring buffer, transport, simulator
│   ├── systemd/                # Hardened unprivileged ainguard-agent.service unit
│   ├── pyproject.toml
│   └── tests/                  # Zero-Log collector, signer/buffer & E2E ingestion tests
├── frontend/
│   ├── src/
│   │   ├── components/         # AppShell, MobileDrawer, TopBar, LuxuryCard, SecretVaultModal, RTL-safe charts
│   │   ├── hooks/              # Cookie auth hook, live SSE telemetry hook, TanStack server/report queries
│   │   ├── i18n/               # en.json, fa.json, Jalali/Gregorian date & bandwidth formatters
│   │   ├── lib/                # Cookie+CSRF API client, Excel/CSV/Telegram exporters, RTL/LTR manager, TS types
│   │   └── pages/              # LoginPage, OverviewPage, ServersPage, ServerDetailsPage, ReportsPage, SettingsPage
│   ├── Dockerfile
│   └── package.json
├── ml/                         # Standalone offline synthetic anomaly evaluation pipelines & benchmarks
├── deploy/
│   └── nginx/                  # Hardened non-root Nginx configs (nginx.dev.conf, nginx.prod.conf, frontend-spa.conf)
├── docs/                       # ARCHITECTURE.md, SECURITY.md, AGENT_DEPLOYMENT.md, ML_PIPELINE.md
└── scripts/
    ├── install.sh              # Interactive all-in-one manager (Panel, Update, SSL/Certbot, Node Agent)
    ├── install-panel.sh        # Standalone panel installer
    └── install-node.sh         # Standalone Linux/VPN node agent installer
```

---

# 🔌 API Routes

All endpoints are served under `/api/v1`:

| Method & Route | Description | Authentication |
|----------------|-------------|----------------|
| `GET /api/v1/health` | Database & Redis readiness probe | Public |
| `POST /api/v1/auth/login` | Operator login (sets `HttpOnly` + CSRF cookies) | Public (Rate-limited) |
| `POST /api/v1/auth/refresh` | Single-use refresh token rotation | Refresh Cookie + CSRF |
| `POST /api/v1/auth/logout` | Revoke refresh token & clear session cookies | Access Cookie + CSRF |
| `GET /api/v1/auth/me` | Current operator profile & RBAC role | Access Cookie |
| `GET /api/v1/servers` | List monitored nodes | RBAC (`admin`, `operator`, `viewer`) |
| `POST /api/v1/servers` | Provision new node & return one-time `agk_` token | RBAC (`admin`) + CSRF |
| `GET /api/v1/servers/{server_id}` | Inspect single node metadata | RBAC (`admin`, `operator`, `viewer`) |
| `POST /api/v1/servers/{server_id}/rotate-secret` | Rotate node HMAC token atomically | RBAC (`admin`) + CSRF |
| `DELETE /api/v1/servers/{server_id}` | Permanently remove node & its stored telemetry | RBAC (`admin`) + CSRF |
| `GET /api/v1/servers/fleet/metrics` | Fleet-wide aggregated historical series (up to 30 days) | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/servers/{server_id}/metrics` | Per-server `time_bucket` series (`10s`..`1d`, up to 30 days) | RBAC (`admin`, `operator`, `viewer`) |
| `POST /api/v1/ingest/metrics` | Zero-Log agent telemetry ingestion (`202 Accepted`) | Agent `HMAC-SHA256` |
| `GET /api/v1/reports/summary` | Windowed analytical SLA, traffic volume, CPU/RAM load & outage summary (up to 30d) | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/reports/outages` | Recorded node outage windows (`ongoing` / `resolved`) | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/reports/resource-maxima` | Per-node peak CPU, RAM, Disk & Network records | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/reports/telegram/fleet-health` | Complete fleet summary JSON for Telegram bots | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/reports/telegram/outages` | Structured outage report for Telegram bots | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/reports/telegram/resource-maxima` | Structured peak resource report for Telegram bots | RBAC (`admin`, `operator`, `viewer`) |
| `GET /api/v1/stream/events` | Real-time unbuffered SSE telemetry stream | Access Cookie |

---

# 🖥️ Frontend Pages

| Page | Component | Key Features |
|------|-----------|--------------|
| Login | `LoginPage.tsx` | Argon2id operator sign-in, instant `EN`/`FA` language switch, Zero-Log notice |
| Command Overview | `OverviewPage.tsx` | Fleet counters, live aggregate throughput, real-time SSE chart & event feed, node matrix |
| Monitored Nodes | `ServersPage.tsx` | Per-server CPU/RAM/Disk bars, live/hourly/daily/30d throughput, node provisioning, key rotation & node deletion |
| Server Details | `ServerDetailsPage.tsx` | Multi-resolution (`15m`..`30d`) CPU/RAM/Disk & RX/TX charts, traffic volume, allowlisted systemd units |
| Reports | `ReportsPage.tsx` | Time/server filters, plain-language insight, SLA %, traffic volume, comparison charts, Excel (`.xlsx`), CSV, PDF & Telegram exports |
| Security Settings | `SettingsPage.tsx` | Operator RBAC profile, active Jalali/Gregorian timestamp preview, security invariants |

---

# 🚀 Installation Guide

## Option A — Interactive One-Line Installer & Manager (Recommended)

Run directly on Ubuntu / Debian / Linux VPS:

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/AI-Network-Guardian/main/scripts/install.sh -o install.sh && bash install.sh
```

The interactive manager provides:
1. **Install Fresh Panel:** Installs Docker & Compose if missing, asks for **Domain (HTTPS)** or **IP (HTTP)** access, configures admin credentials and 256-bit cryptographic secrets in `.env` (`chmod 600`), runs database migrations, optionally provisions Let's Encrypt SSL via Certbot (staged for unprivileged Nginx `UID 101`), and optionally auto-registers & installs the local monitoring agent.
2. **Update Existing Panel:** Pulls latest repository changes and rebuilds containers **without** deleting database volumes.
3. **Certificate Settings (SSL / Certbot):** Issue, renew, or switch domains with zero-downtime webroot/standalone support.
4. **Install Monitoring Agent (Node):** Runs lightweight agent setup **without** requiring Docker on VPN nodes; supports automatic node registration via Panel Admin login or manual UUID + `agk_` token entry.
5. **Complete Uninstall:** Cleanly removes the Monitoring Agent, Main Panel containers/volumes/images, SSL certs, project directory, and optionally host Docker/Certbot packages.

## Option B — Standalone Node Agent Deployment (Remote VPN / PasarGuard Servers)

On any remote Linux / PasarGuard / Xray / WireGuard / OpenVPN server:

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/AI-Network-Guardian/main/scripts/install-node.sh -o install-node.sh && sudo bash install-node.sh
```

1. Enter the Main Panel URL (`https://your-panel-domain.com`) and node slug when prompted.
2. **Automatic Registration (Fastest):** Press `Enter` on **Server UUID** and sign in with your Main Panel Admin credentials — `install-node.sh` registers the node over HTTPS automatically and activates `ainguard-agent.service`. *(Alternatively, provision the node in **Monitored Nodes → Register Node** and paste the UUID + `agk_...` token.)*
3. Verify live telemetry in the dashboard (`sudo systemctl status ainguard-agent`), or remove the agent anytime via `sudo bash install-node.sh --uninstall`.

## Option C — Manual Docker Compose Setup

```bash
git clone https://github.com/bitbyali/AI-Network-Guardian.git
cd AI-Network-Guardian
cp .env.example .env
chmod 600 .env
# Edit .env with strong POSTGRES_PASSWORD, REDIS_PASSWORD, JWT_SECRET_KEY, AGENT_KEY_PEPPER, ADMIN_USERNAME, ADMIN_PASSWORD
docker compose up -d --build
```

For production HTTPS (ports `80` and `443` with certs in `/etc/ainguard/certs` owned by `101:101`):

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

---

# 🔐 Security Notes

1. **Never commit `.env`** — keep permissions at `0600` (`chmod 600 .env`).
2. **Production HTTPS (`COOKIE_SECURE=true`)** — always enable SSL via option `1` or `3` in `install.sh` when accessing the panel over the internet or connecting remote monitoring agents.
3. **Zero-Log Enforcement** — `MetricIngestPayload` rejects any unexpected payload field with `HTTP 422`, Nginx runs with `access_log off`, and `ainguard-agent` never inspects per-client sockets or packets.
4. **Updating Admin Credentials** — edit `ADMIN_USERNAME` / `ADMIN_PASSWORD` (single-quoted) inside `.env` anytime and run `docker compose up -d` to sync idempotently.

---

# 📚 Documentation

| Document | Description |
|----------|-------------|
| [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) | System architecture, TimescaleDB schema & outage pipeline |
| [`docs/SECURITY.md`](./docs/SECURITY.md) | Security-by-design controls & Zero-Log guarantees |
| [`docs/AGENT_DEPLOYMENT.md`](./docs/AGENT_DEPLOYMENT.md) | Linux & PasarGuard monitoring agent deployment reference |
| [`docs/AI-Network-Guardian-Guide-FA.pdf`](./docs/AI-Network-Guardian-Guide-FA.pdf) | Comprehensive Persian system architecture & operational guide (PDF) |
| [`GEMINI.md`](./GEMINI.md) | Master engineering constitution |
| [`README-fa.md`](./README-fa.md) | مستندات کامل فارسی (Persian README) |

---

<p align="center">
  Made with ❤️ for resilient, privacy-preserving infrastructure
</p>
