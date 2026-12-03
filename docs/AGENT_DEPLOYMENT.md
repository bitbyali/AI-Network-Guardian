# Monitoring Agent Production Deployment Guide (Linux / PasarGuard / Xray / WireGuard)

The `ainguard-agent` package is a standalone, unprivileged Python agent requiring **zero root privileges**, **zero Linux capabilities (`CAP_NET_RAW` is NOT used)**, and **zero packet-sniffing libraries**.

---

## Quick Option — Interactive One-Click Node Installer (`scripts/install-node.sh`)

You can automate user creation, `/opt/ainguard-agent/venv` installation, `0600` `.env` + `/etc/ainguard/agent.env` provisioning, and `systemd` activation in one command:

```bash
sudo bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install-node.sh)
```

At completion, `scripts/install-node.sh` prints a **Node Connection & Main Panel Summary** block containing your **Node Slug**, **Node Server ID**, **Node IP / Endpoint reference**, **Ingest Endpoint URL** (`/api/v1/ingest/metrics`), **Agent Token (`agk_...`)**, **env file paths**, and **systemd service status**. To update credentials later in `./.env`, edit `./.env` and run:

```bash
sudo ./scripts/install-node.sh --sync-env
```

---

## Manual Deployment Reference

## 1. Provision the Node in Dashboard

1. Sign in to the AI Network Guardian dashboard as an `admin`.
2. Navigate to **Monitored Nodes → Register Node**.
3. Enter the display name, slug (e.g., `de-fra-edge-01`), endpoint FQDN/IP, VPN stack (`pasarguard`, `xray`, `wireguard`, `openvpn`, or `linux`), and allowlisted systemd units (e.g., `xray,nginx`).
4. Copy the **one-time `agk_...` token** from the vault modal immediately (it is never stored in plaintext).

---

## 2. Create Dedicated Unprivileged User & Directories

Run the following commands on the target Linux VPS:

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin ainguard-agent
sudo mkdir -p /opt/ainguard-agent /etc/ainguard
```

---

## 3. Install the Standalone Agent Virtual Environment

Copy the `agent/` directory to `/tmp/ainguard-agent-src` (or clone the repository) and install into `/opt/ainguard-agent/venv`:

```bash
sudo python3 -m venv /opt/ainguard-agent/venv
sudo /opt/ainguard-agent/venv/bin/pip install --upgrade pip
sudo /opt/ainguard-agent/venv/bin/pip install /tmp/ainguard-agent-src
sudo chown -R root:root /opt/ainguard-agent
```

---

## 4. Configure `/etc/ainguard/agent.env` (`chmod 0600`)

**Important:** Never pass `AINGUARD_AGENT_TOKEN` on the command line (`--token` is explicitly blocked by the CLI to prevent `/proc/<pid>/cmdline` secret exposure).

```bash
sudo install -m 0600 -o ainguard-agent -g ainguard-agent /dev/null /etc/ainguard/agent.env
sudo tee /etc/ainguard/agent.env > /dev/null << 'EOF'
AINGUARD_BACKEND_URL=https://guardian.example.com
AINGUARD_SERVER_ID=<UUID-FROM-DASHBOARD>
AINGUARD_AGENT_TOKEN=agk_<ONE-TIME-TOKEN>
AINGUARD_INTERVAL_SEC=10
AINGUARD_ALLOWED_PORTS=443,8443
AINGUARD_ALLOWED_SERVICES=xray,nginx
AINGUARD_PROBE_TCP_HOST=1.1.1.1
AINGUARD_PROBE_TCP_PORT=443
AINGUARD_PROBE_DNS_QNAME=cloudflare.com
EOF
```

Verify file ownership and `0600` mode (the agent refuses group/world-readable secret files on Linux):
```bash
ls -l /etc/ainguard/agent.env
# Expected: -rw------- 1 ainguard-agent ainguard-agent ...
```

---

## 5. Install & Enable the Hardened Systemd Service

```bash
sudo cp /tmp/ainguard-agent-src/systemd/ainguard-agent.service /etc/systemd/system/ainguard-agent.service
sudo systemctl daemon-reload
sudo systemctl enable --now ainguard-agent.service
```

Check service health and sandboxing status:
```bash
sudo systemctl status ainguard-agent.service
sudo journalctl -u ainguard-agent.service -f
systemd-analyze security ainguard-agent.service
```

---

## 6. Secret Rotation & Outage Behavior

- **Bounded Offline Resilience:** If the central monitoring server is unreachable, `ainguard-agent` buffers up to `500` samples (~83 minutes at 10s intervals, `<500 KB` RAM), dropping oldest samples if full, and drains at a paced `25` samples/cycle on recovery using fresh send-time HMAC headers.
- **Zero-Downtime Key Rotation:** Click **Rotate Secret** in the dashboard, update `AINGUARD_AGENT_TOKEN` in `/etc/ainguard/agent.env`, and run `sudo systemctl restart ainguard-agent.service`. If an old token receives `401/403`, the agent automatically enters heavy `60s–300s` backoff with redacted logs.
