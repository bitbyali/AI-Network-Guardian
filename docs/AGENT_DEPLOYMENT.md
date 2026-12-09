# Monitoring Agent Production Deployment Guide (Linux / PasarGuard / Xray / WireGuard)

The `ainguard-agent` package is a standalone, unprivileged Python agent requiring **zero root privileges**, **zero Linux capabilities (`CAP_NET_RAW` is NOT used)**, and **zero packet-sniffing libraries**.

---

## Option 1 — Local Agent Auto-Provisioning (Same Server as Panel)

When installing the panel via `scripts/install.sh` (or selecting option **4. Install Monitoring Agent (Node)** from its menu on the panel host), leave **Server UUID** blank to automatically register the node via the local Panel API, install `/opt/ainguard-agent/venv`, write `/etc/ainguard/agent.env` (`chmod 0600`), and activate `ainguard-agent.service`.

---

## Option 2 — Interactive One-Click Remote Node Installer (`scripts/install-node.sh`)

On any remote Linux / PasarGuard / Xray / WireGuard / OpenVPN server (no Docker required on monitored nodes):

```bash
curl -fsSL https://raw.githubusercontent.com/bitbyali/AI-Network-Guardian/main/scripts/install-node.sh -o install-node.sh && sudo bash install-node.sh
```

You can pair the node in **two ways**:
1. **Automatic Remote Registration (Fastest):** Enter your Main Panel URL (`https://your-panel-domain.com`) and Node Slug, then press **`Enter`** on **Server UUID**. The script prompts for your Main Panel Admin username and password, provisions the node over HTTPS automatically, writes `/etc/ainguard/agent.env` (`chmod 0600`), and starts `ainguard-agent.service`.
2. **Manual Token Paste:** In the Main Panel, open **Monitored Nodes → Register Node**, copy the **Server UUID** and one-time **`agk_...` Agent Token**, and paste them when prompted.

To update credentials later inside `.env` and apply them to `/etc/ainguard/agent.env`:

```bash
sudo ./scripts/install-node.sh --sync-env
```

To completely remove the agent service, `/opt/ainguard-agent`, `/etc/ainguard/agent.env`, and the `ainguard-agent` system user from a node:

```bash
sudo bash install-node.sh --uninstall
```

---

## Manual Deployment Reference

### 1. Create Unprivileged System User & Virtualenv

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin ainguard-agent
sudo mkdir -p /opt/ainguard-agent /etc/ainguard
sudo python3 -m venv /opt/ainguard-agent/venv
sudo /opt/ainguard-agent/venv/bin/pip install --upgrade pip ./agent
sudo chown -R root:root /opt/ainguard-agent
sudo chmod -R u+rwX,go+rX,go-w /opt/ainguard-agent
```

### 2. Configure `/etc/ainguard/agent.env` (`chmod 0600`)

Never pass `AINGUARD_AGENT_TOKEN` via CLI flags (`--token` is blocked by design to prevent `/proc/<pid>/cmdline` secret exposure).

```bash
sudo install -m 0600 -o ainguard-agent -g ainguard-agent /dev/null /etc/ainguard/agent.env
sudo tee /etc/ainguard/agent.env > /dev/null << 'EOF'
AINGUARD_BACKEND_URL='https://guardian.example.com'
AINGUARD_SERVER_ID='00000000-0000-0000-0000-000000000000'
AINGUARD_AGENT_TOKEN='agk_REPLACE_WITH_PROVISIONED_TOKEN'
AINGUARD_INTERVAL_SEC='10'
AINGUARD_ALLOWED_SERVICES='xray,nginx'
EOF
```

### 3. Enable Hardened Systemd Unit

```bash
sudo install -m 0644 ./agent/systemd/ainguard-agent.service /etc/systemd/system/ainguard-agent.service
sudo systemctl daemon-reload
sudo systemctl enable --now ainguard-agent.service
sudo systemctl status ainguard-agent.service
```

---

## Offline Buffering & Key Rotation

- **Bounded Offline Ring Buffer:** Buffers up to `500` samples in memory during network outages and drains at `25` samples/cycle on recovery using fresh send-time HMAC headers while preserving original observation timestamps.
- **Zero-Downtime Key Rotation:** Click **Rotate Secret** in the dashboard, update `AINGUARD_AGENT_TOKEN` in `/etc/ainguard/agent.env`, and run `sudo systemctl restart ainguard-agent.service`.
