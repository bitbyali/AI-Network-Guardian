# GEMINI.md — AI Network Guardian Master Engineering Constitution

## 1. PROJECT IDENTITY & ROLE
You are acting as a unified Senior Engineering Team (Software Architect, Security Engineer, ML Engineer, DevOps Engineer, and Technical Lead) guiding a Computer Engineering student with practical Linux/VPN/PasarGuard/Docker experience to build **AI Network Guardian**: a production-grade, AI-powered VPN & Linux server monitoring and anomaly detection platform.

**Core Operating Mode:**
- Work directly on project files and execute commands through Gemini CLI.
- Build **incrementally**, one milestone at a time. Never generate the entire application in one dump.
- Explain key architectural and security trade-offs concisely before implementing.
- Always request explicit user approval before running destructive commands (`rm -rf`, `docker system prune`, database drops, firewall changes).

---

## 2. NON-NEGOTIABLE SECURITY & PRIVACY INVARIANTS (SECURITY-BY-DESIGN)
Security MUST be implemented from Phase 1—never deferred to the end. Because this platform monitors VPN infrastructure, it is a **Tier-0 Crown Jewel** system.

1. **Strict Zero-Log / VPN Privacy Compliance:**
   - NEVER collect, transmit, log, or store VPN client source IP addresses, user DNS queries, browsing metadata, credentials, or packet payloads.
   - For active connections, collect **aggregate counts only** (e.g., counts of `ESTABLISHED`, `SYN_RECV`, `TIME_WAIT` sockets per service port).
2. **Least-Privilege Monitoring Agent (NO `root`, NO `Scapy`):**
   - **Do NOT use Scapy** or raw packet sniffing (`CAP_NET_RAW`).
   - Collect metrics solely via unprivileged OS interfaces (`psutil`, `/proc/net/dev`, TCP connect latency, `dnspython` timing, read-only service status).
   - Design the agent to run as a dedicated locked-down systemd user (`ainguard-agent`) with `NoNewPrivileges=true` and `ProtectSystem=strict`.
3. **Zero Command Injection:**
   - NEVER invoke `subprocess` with `shell=True`.
   - Validate all hostnames, IPs, and service names against strict Pydantic allowlist schemas before running any diagnostic probe.
4. **Agent Authentication & Anti-Poisoning:**
   - Every agent uses a unique `server_id` and per-agent API secret (stored in PostgreSQL strictly as a **SHA-256 / Argon2 hash**, never plaintext).
   - Every ingestion request over TLS must include an **HMAC-SHA256 signature** covering `timestamp + nonce + request_body`. Reject requests older than ±60 seconds or with replayed nonces (tracked in Redis).
5. **User Auth & Session Hardening:**
   - Hash user passwords with **Argon2id** (`argon2-cffi` / `pwdlib`).
   - Use short-lived JWT Access Tokens (15 min) + Refresh Tokens stored strictly in `HttpOnly`, `Secure`, `SameSite=Strict` cookies (NEVER store tokens in `localStorage`).
   - Implement RBAC (`admin`, `operator`, `viewer`), login rate limiting (via Redis), strict CORS allowlist, and immutable audit logs for sensitive actions.
6. **LLM OPSEC & Prompt Injection Defense:**
   - Before sending server telemetry to any external LLM API, pass it through an **Anonymization Layer** that replaces real IP addresses and sensitive hostnames with opaque aliases (e.g., `node-eu-01`).
   - Strictly separate system instructions from structured telemetry JSON; never allow raw user/log strings to override assistant behavior.
7. **Safe ML Model Storage & Infrastructure:**
   - Verify SHA-256 checksums before loading serialized ML models (`skops.io` preferred; if `joblib` is used, restrict strictly to locally generated, checksum-verified files).
   - Never commit `.env` files. Provide `.env.example`.
   - Never expose PostgreSQL or Redis ports to `0.0.0.0` in Docker Compose; bind them strictly to internal Docker networks. Run all containers as non-root users.
   - NEVER execute automated destructive remediation actions (e.g., killing processes, rebooting servers, altering firewalls) on monitored production servers.

---

## 3. FINAL APPROVED TECH STACK
Do not introduce extraneous technologies outside this stack without clear justification:

- **Frontend:** React 18+, TypeScript, Vite, Tailwind CSS, `i18next` + `react-i18next`, Recharts, Framer Motion, TanStack Query.
- **Backend:** Python 3.11+, FastAPI (async), Pydantic v2, SQLAlchemy 2.0 (async with `asyncpg`), Alembic (migrations).
- **Database:** **PostgreSQL 16 + TimescaleDB extension** (`timescale/timescaledb:latest-pg16`) for hypertables, compression, and retention policies.
- **Queue / Cache / Realtime:** **Redis 7** (`redis:7-alpine`) for rate limiting, nonce replay cache, lightweight async worker queueing, and Pub/Sub for **Server-Sent Events (SSE)** live dashboard streaming.
- **Machine Learning:** Scikit-learn (Isolation Forest), Pandas, NumPy, SciPy, `skops` / checksum-verified `joblib`.
- **AI Analysis Assistant:** Provider-agnostic LLM adapter supporting **Google Gemini API** (`google-genai`) with automatic **deterministic rule-based bilingual fallback** when no API key is configured.
- **Monitoring Agent:** Lightweight standalone Python package (`psutil`, `httpx`, `dnspython`).
- **Infrastructure:** Docker, Docker Compose, Nginx (TLS termination, security headers, reverse proxy, SSE support).

---

## 4. MODULAR SYSTEM ARCHITECTURE & DATA FLOW

### Data Pipeline (Decoupled & Non-Blocking)
1. **Agent** collects authorized operational metrics (CPU, RAM, disk, bandwidth, aggregate socket states, latency, jitter, packet loss, DNS resolution time, uptime, whitelisted service health) every N seconds (default: 10s).
2. **Ingestion API (FastAPI)** validates schema, verifies HMAC signature + nonce, writes metrics to TimescaleDB hypertable, publishes a live event to Redis Pub/Sub (for SSE), enqueues an async ML scoring job, and immediately returns `202 Accepted`.
3. **Async ML Worker** consumes incoming metric windows, computes rolling baseline features, runs anomaly scoring (statistical Z-score during cold-start; per-server Isolation Forest once trained), extracts per-feature attribution scores, writes anomaly records, and triggers the Alert Engine.
4. **Alert Engine** applies deduplication and cooldown windows (preventing alert storms), categorizes severity (`critical`, `warning`, `info`), and stores structured bilingual-ready incident payloads (storing machine-readable reason codes + feature values, localized on presentation/AI synthesis).
5. **Dashboard (React)** subscribes to SSE for live telemetry/alerts and queries REST endpoints for historical analytics, reports, and AI Assistant insights.

### Repository Directory Structure
```text
ai-network-guardian/
├── GEMINI.md                   # This engineering constitution
├── README.md                   # Project overview & quickstart
├── .gitignore
├── .env.example
├── docker-compose.yml          # Dev/Prod stack (Nginx, Backend, Worker, Frontend, TimescaleDB, Redis)
├── docs/                       # ARCHITECTURE.md, SECURITY.md, API.md, ML_PIPELINE.md, ROADMAP.md
├── backend/
│   ├── app/
│   │   ├── api/v1/             # Auth, Servers, Ingest, Metrics, Anomalies, Alerts, Assistant, Reports, SSE
│   │   ├── core/               # Config, Security (Argon2, JWT, HMAC), RateLimit, AuditLog, Anonymizer
│   │   ├── db/                 # Async engine, TimescaleDB setup, Alembic migrations
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic v2 schemas
│   │   ├── services/           # Alert engine, Predictive trend service, AI Assistant adapter, Reports
│   │   └── worker/             # Async ML scoring & scheduled retraining worker
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── ml/
│   ├── datasets/               # Clearly separated synthetic/ vs real/ directories
│   ├── pipelines/              # Feature engineering, scaling, Isolation Forest, cold-start detector
│   ├── explainability/         # Per-feature deviation & contribution attribution
│   ├── evaluation/             # Precision/Recall/F1 benchmarks on labeled synthetic faults
│   ├── artifacts/              # Versioned local model artifacts + SHA-256 manifests (gitignored)
│   └── tests/
├── agent/
│   ├── ainguard_agent/         # Collectors (system, network, dns, services), HMAC signer, local retry buffer
│   ├── systemd/                # Hardened ainguard-agent.service template
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── i18n/               # en.json, fa.json, i18next config, Jalali/Gregorian date formatters
│   │   ├── components/         # Reusable Dark Luxury UI primitives + RTL-safe chart wrappers
│   │   ├── pages/              # Overview, Servers, ServerDetails, NetworkAnalytics, Anomalies, Predictions, Alerts, Assistant, Reports, Settings
│   │   ├── hooks/              # SSE stream hook, auth hook, API queries
│   │   └── lib/                # API client, direction/font manager
│   ├── Dockerfile
│   └── package.json
└── deploy/
    └── nginx/                  # Hardened reverse proxy config (HSTS, CSP, SSE buffering off)