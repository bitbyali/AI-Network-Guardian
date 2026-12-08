#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — One-Click Linux / VPN Node Installer
# Repository: https://github.com/bitbyali/ai-network-guardian
#
# Security & Zero-Log Guarantees:
#   - NO root agent runtime, NO Scapy, NO CAP_NET_RAW, NO packet sniffing.
#   - Never collects VPN client source IPs, DNS queries, or traffic payloads
#     (socket states are counted in aggregate only on allowlisted ports).
#   - Provisions dedicated unprivileged 'ainguard-agent' system user, installs
#     standalone virtualenv under /opt/ainguard-agent/venv, writes credentials
#     with strict 0600 permissions to both .env and /etc/ainguard/agent.env
#     using safe single-quote escaping, enables/restarts ainguard-agent.service
#     when systemd is present, and prints the Main Panel registration summary.
# ==============================================================================

set -Eeuo pipefail
umask 077

REPO_URL="${AINGUARD_REPO_URL:-https://github.com/bitbyali/ai-network-guardian.git}"
DEFAULT_CLONE_DIR="${AINGUARD_INSTALL_DIR:-ai-network-guardian}"
AGENT_USER="${AINGUARD_SYSTEM_USER:-ainguard-agent}"
AGENT_OPT_DIR="${AINGUARD_INSTALL_OPT_DIR:-/opt/ainguard-agent}"
AGENT_ENV_FILE="${AINGUARD_AGENT_ENV_PATH:-/etc/ainguard/agent.env}"
SYSTEMD_UNIT_PATH="${AINGUARD_SYSTEMD_UNIT_PATH:-/etc/systemd/system/ainguard-agent.service}"

PLACEHOLDER_URL="https://monitor.example.com"
PLACEHOLDER_UUID="00000000-0000-0000-0000-000000000000"
PLACEHOLDER_TOKEN="agk_REPLACE_WITH_ONE_TIME_PROVISIONED_TOKEN"

SYNC_ONLY=0
PROVISION_FROM_ENV=0
UNINSTALL_ONLY=0

if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'
  C_BOLD=$'\033[1m'
  C_CYAN=$'\033[36m'
  C_GREEN=$'\033[32m'
  C_YELLOW=$'\033[33m'
  C_RED=$'\033[31m'
else
  C_RESET=""
  C_BOLD=""
  C_CYAN=""
  C_GREEN=""
  C_YELLOW=""
  C_RED=""
fi

info()  { printf '%s[INFO]%s  %s\n' "$C_CYAN" "$C_RESET" "$*"; }
ok()    { printf '%s[OK]%s    %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s  %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

usage() {
  cat <<EOF
Usage: $(basename "$0") [--sync-env] [--help]

Options:
  --provision-from-env  Install/upgrade unprivileged user, /opt/ainguard-agent/venv,
                        systemd service, and sync AINGUARD_* credentials from local .env
                        without interactive prompts.
  --sync-env            Sync AINGUARD_* credentials from local .env to ${AGENT_ENV_FILE}
                        (mode 0600, owner ${AGENT_USER}), restart ainguard-agent if present,
                        and print the Main Panel connection summary without prompting.
  --uninstall           Completely remove ainguard-agent service, /opt/ainguard-agent,
                        /etc/ainguard/agent.env, and the ainguard-agent system user.
  --help                Show this help message.
EOF
}

parse_args() {
  while (( $# > 0 )); do
    case "$1" in
      --provision-from-env)
        PROVISION_FROM_ENV=1
        shift
        ;;
      --sync-env)
        SYNC_ONLY=1
        shift
        ;;
      --uninstall)
        UNINSTALL_ONLY=1
        shift
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      --token|--token=*|--agent-token|--agent-token=*|--secret|--secret=*|--password|--password=*)
        die "Passing secrets via CLI flags is prohibited (exposes credentials in /proc/<pid>/cmdline). Use interactive prompt or .env."
        ;;
      *)
        die "Unknown argument: $1 (run with --help for usage)"
        ;;
    esac
  done
}

run_priv() {
  if (( EUID == 0 )) || [[ "${AINGUARD_SKIP_PRIVILEGED:-0}" == "1" ]]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1; then
    sudo "$@"
  else
    die "Root privileges (or 'sudo') are required to provision ${AGENT_USER} and ${AGENT_ENV_FILE}."
  fi
}

# ------------------------------------------------------------------------------
# Safe .env Helpers (Literal single-quote escaping; zero sed regex injection)
# ------------------------------------------------------------------------------
format_env_single_quoted() {
  local s="$1"
  local out=""
  local bslash='\'
  local squote="'"
  while [[ "$s" == *"$squote"* ]]; do
    out+="${s%%"$squote"*}${bslash}${squote}"
    s="${s#*"$squote"}"
  done
  out+="$s"
  printf "'%s'" "$out"
}

get_env_unquoted() {
  local key="$1"
  local file="$2"
  [[ -f "$file" ]] || return 0
  KEY="$key" awk '
    /^[[:space:]]*#/ { next }
    {
      line = $0
      sub(/^[[:space:]]*export[[:space:]]+/, "", line)
      eq = index(line, "=")
      if (eq > 0) {
        k = substr(line, 1, eq - 1)
        gsub(/^[[:space:]]+|[[:space:]]+$/, "", k)
        if (k == ENVIRON["KEY"]) {
          v = substr(line, eq + 1)
          gsub(/^[[:space:]]+|[[:space:]]+$/, "", v)
          if (length(v) >= 2 && substr(v, 1, 1) == "\047" && substr(v, length(v), 1) == "\047") {
            v = substr(v, 2, length(v) - 2)
            gsub(/\\\047/, "\047", v)
          } else if (length(v) >= 2 && substr(v, 1, 1) == "\"" && substr(v, length(v), 1) == "\"") {
            v = substr(v, 2, length(v) - 2)
          }
          val = v
          found = 1
        }
      }
    }
    END {
      if (found) print val
    }
  ' "$file"
}

set_env_raw() {
  local key="$1"
  local raw_value="$2"
  local file="$3"
  local tmp_file="${file}.tmp.$$"

  if [[ ! -f "$file" ]]; then
    : > "$file"
    chmod 600 "$file"
  fi

  if KEY="$key" VAL="$raw_value" awk '
    BEGIN { updated = 0 }
    {
      if ($0 !~ /^[[:space:]]*#/) {
        line = $0
        sub(/^[[:space:]]*export[[:space:]]+/, "", line)
        eq = index(line, "=")
        if (eq > 0) {
          k = substr(line, 1, eq - 1)
          gsub(/^[[:space:]]+|[[:space:]]+$/, "", k)
          if (k == ENVIRON["KEY"]) {
            if (!updated) {
              print ENVIRON["KEY"] "=" ENVIRON["VAL"]
              updated = 1
            }
            next
          }
        }
      }
      print $0
    }
    END {
      if (!updated) {
        print ENVIRON["KEY"] "=" ENVIRON["VAL"]
      }
    }
  ' "$file" > "$tmp_file"; then
    chmod 600 "$tmp_file"
    mv -f "$tmp_file" "$file"
    chmod 600 "$file"
  else
    rm -f "$tmp_file"
    return 1
  fi
}

generate_hex_bytes() {
  local nbytes="${1:-24}"
  local hex=""
  if command -v openssl >/dev/null 2>&1; then
    hex="$(openssl rand -hex "$nbytes")"
  elif command -v python3 >/dev/null 2>&1; then
    hex="$(python3 -c "import secrets; print(secrets.token_hex(${nbytes}))")"
  elif [[ -r /dev/urandom ]]; then
    hex="$(od -An -N"${nbytes}" -tx1 /dev/urandom | tr -d ' \n\r\t')"
  fi

  local expected_len=$(( nbytes * 2 ))
  if [[ ${#hex} -ne $expected_len || ! "$hex" =~ ^[0-9a-fA-F]+$ ]]; then
    die "Failed to generate ${nbytes}-byte cryptographic secret (install openssl or python3)."
  fi
  printf '%s' "$hex" | tr 'A-F' 'a-f'
}

generate_uuid_v4() {
  if [[ -r /proc/sys/kernel/random/uuid ]]; then
    tr -d ' \n\r' < /proc/sys/kernel/random/uuid
    return
  fi
  if command -v uuidgen >/dev/null 2>&1; then
    uuidgen | tr 'A-F' 'a-f' | tr -d ' \n\r'
    return
  fi
  local py_uuid=""
  if command -v python3 >/dev/null 2>&1; then
    py_uuid="$(python3 -c 'import uuid; print(uuid.uuid4())' 2>/dev/null || true)"
    if [[ "$py_uuid" =~ ^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$ ]]; then
      printf '%s' "$py_uuid" | tr 'A-F' 'a-f'
      return
    fi
  fi
  local b
  b="$(generate_hex_bytes 16)"
  printf '%s-%s-4%s-a%s-%s' "${b:0:8}" "${b:8:4}" "${b:13:3}" "${b:17:3}" "${b:20:12}"
}

# ------------------------------------------------------------------------------
# Local Interface IP & Slug Detection (Strictly Zero-Log: local interface only)
# ------------------------------------------------------------------------------
detect_local_node_ip() {
  local ip_cand=""
  if command -v ip >/dev/null 2>&1; then
    ip_cand="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i=1; i<=NF; i++) if ($i=="src") {print $(i+1); exit}}' || true)"
  fi
  if [[ -z "$ip_cand" ]] && command -v hostname >/dev/null 2>&1; then
    ip_cand="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
  fi
  printf '%s' "${ip_cand:-127.0.0.1}"
}

detect_default_slug() {
  local raw_host="vpn-node-01"
  if command -v hostname >/dev/null 2>&1; then
    raw_host="$(hostname -s 2>/dev/null || hostname 2>/dev/null || printf 'vpn-node-01')"
  fi
  local slug
  slug="$(printf '%s' "$raw_host" | tr 'A-Z' 'a-z' | tr -cs 'a-z0-9-' '-')"
  slug="${slug#-}"
  slug="${slug%-}"
  if (( ${#slug} < 3 )); then
    slug="node-${slug:-01}"
  fi
  slug="${slug:0:64}"
  slug="${slug%-}"
  printf '%s' "$slug"
}

# ------------------------------------------------------------------------------
# Resolve Repository / Agent Source Directory
# ------------------------------------------------------------------------------
resolve_project_dir() {
  local script_source="${BASH_SOURCE[0]:-}"
  if [[ -n "$script_source" && -f "$script_source" ]]; then
    local candidate
    candidate="$(cd "$(dirname "$script_source")/.." && pwd)"
    if [[ -d "$candidate/agent/ainguard_agent" ]]; then
      PROJECT_DIR="$candidate"
      return
    fi
  fi

  if [[ -d "./agent/ainguard_agent" ]]; then
    PROJECT_DIR="$(pwd)"
    return
  fi

  if [[ -d "./${DEFAULT_CLONE_DIR}/agent/ainguard_agent" ]]; then
    PROJECT_DIR="$(cd "./${DEFAULT_CLONE_DIR}" && pwd)"
    if command -v git >/dev/null 2>&1; then
      git -C "$PROJECT_DIR" fetch origin main >/dev/null 2>&1 && git -C "$PROJECT_DIR" reset --hard origin/main >/dev/null 2>&1 || true
    fi
    return
  fi

  if ! command -v git >/dev/null 2>&1; then
    info "'git' not found; installing git automatically..."
    if command -v apt-get >/dev/null 2>&1; then
      run_priv env DEBIAN_FRONTEND=noninteractive apt-get update -qq
      run_priv env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates curl
    elif command -v dnf >/dev/null 2>&1; then
      run_priv dnf install -y -q git ca-certificates curl
    elif command -v yum >/dev/null 2>&1; then
      run_priv yum install -y -q git ca-certificates curl
    elif command -v pacman >/dev/null 2>&1; then
      run_priv pacman -S --noconfirm git ca-certificates curl
    else
      die "Agent source not found locally and 'git' is not installed to clone ${REPO_URL}."
    fi
  fi

  if [[ -d "$DEFAULT_CLONE_DIR" && ! -d "${DEFAULT_CLONE_DIR}/agent/ainguard_agent" ]]; then
    rm -rf "$DEFAULT_CLONE_DIR"
  fi

  info "Cloning AI Network Guardian repository into ./${DEFAULT_CLONE_DIR} ..."
  git clone "$REPO_URL" "$DEFAULT_CLONE_DIR"
  PROJECT_DIR="$(cd "$DEFAULT_CLONE_DIR" && pwd)"
}

# ------------------------------------------------------------------------------
# Interactive Input & Configuration Prompts
# ------------------------------------------------------------------------------
attach_interactive_input() {
  if [[ -t 0 ]]; then
    return
  fi
  if [[ "${AINGUARD_NONINTERACTIVE_STDIN:-0}" == "1" ]]; then
    return
  fi
  if { exec </dev/tty; } 2>/dev/null; then
    return
  fi
  die "Interactive terminal required to configure node settings (or use --sync-env with an existing .env)."
}

read_existing_setting() {
  local key="$1"
  local local_env="${PROJECT_DIR}/.env"
  local val=""
  val="$(get_env_unquoted "$key" "$local_env")"
  if [[ -z "$val" && -r "$AGENT_ENV_FILE" ]]; then
    val="$(get_env_unquoted "$key" "$AGENT_ENV_FILE")"
  fi
  printf '%s' "$val"
}

prompt_node_configuration() {
  local existing_url existing_slug existing_ip existing_vpn existing_id existing_token existing_ports existing_services existing_interval

  existing_url="$(read_existing_setting "AINGUARD_BACKEND_URL")"
  [[ "$existing_url" == "$PLACEHOLDER_URL" ]] && existing_url=""

  existing_slug="$(read_existing_setting "AINGUARD_NODE_SLUG")"
  [[ -z "$existing_slug" ]] && existing_slug="$(detect_default_slug)"

  existing_ip="$(read_existing_setting "AINGUARD_NODE_IP")"
  [[ -z "$existing_ip" ]] && existing_ip="$(detect_local_node_ip)"

  existing_vpn="$(read_existing_setting "AINGUARD_VPN_TYPE")"
  [[ -z "$existing_vpn" ]] && existing_vpn="pasarguard"

  existing_id="$(read_existing_setting "AINGUARD_SERVER_ID")"
  [[ "$existing_id" == "$PLACEHOLDER_UUID" ]] && existing_id=""

  existing_token="$(read_existing_setting "AINGUARD_AGENT_TOKEN")"
  [[ "$existing_token" == "$PLACEHOLDER_TOKEN" ]] && existing_token=""

  existing_ports="$(read_existing_setting "AINGUARD_ALLOWED_PORTS")"
  [[ -z "$existing_ports" ]] && existing_ports="443,8443"

  existing_services="$(read_existing_setting "AINGUARD_ALLOWED_SERVICES")"
  existing_interval="$(read_existing_setting "AINGUARD_INTERVAL_SEC")"
  [[ -z "$existing_interval" ]] && existing_interval="10"

  printf '\n%s--- Node & Main Panel Connection Setup ---%s\n' "$C_BOLD" "$C_RESET"
  printf 'Zero-Log Mode: Only aggregate OS/socket counters and allowlisted service health are collected.\n\n'

  # 1. Main Panel Base URL
  local input_url=""
  while true; do
    if [[ -n "$existing_url" ]]; then
      read -r -p "Main Panel URL [${existing_url}]: " input_url || die "Input aborted."
      input_url="${input_url:-$existing_url}"
    else
      read -r -p "Main Panel URL (e.g., https://guardian.example.com): " input_url || die "Input aborted."
    fi
    input_url="${input_url#"${input_url%%[![:space:]]*}"}"
    input_url="${input_url%"${input_url##*[![:space:]]}"}"
    input_url="${input_url%/}"
    input_url="${input_url%/api/v1/ingest/metrics}"
    input_url="${input_url%/api/v1}"

    if [[ ! "$input_url" =~ ^https?://[^[:space:]]+$ ]]; then
      warn "Please enter a valid URL starting with https:// (or http:// for local testing)."
      continue
    fi
    break
  done

  # 2. Node Slug (matches ServerCreateRequest SLUG_RE)
  local input_slug=""
  while true; do
    read -r -p "Node slug (lowercase letters, digits, hyphens) [${existing_slug}]: " input_slug || die "Input aborted."
    input_slug="${input_slug:-$existing_slug}"
    input_slug="$(printf '%s' "$input_slug" | tr 'A-Z' 'a-z')"
    input_slug="${input_slug#"${input_slug%%[![:space:]]*}"}"
    input_slug="${input_slug%"${input_slug##*[![:space:]]}"}"

    if [[ ! "$input_slug" =~ ^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$ ]]; then
      warn "Node slug must be 3-64 chars using lowercase letters, digits, and hyphens (e.g., de-fra-vpn-01)."
      continue
    fi
    break
  done

  # 3. Node IP / Endpoint Host reference
  local input_ip=""
  while true; do
    read -r -p "Node IP or FQDN reference for Main Panel [${existing_ip}]: " input_ip || die "Input aborted."
    input_ip="${input_ip:-$existing_ip}"
    input_ip="${input_ip#"${input_ip%%[![:space:]]*}"}"
    input_ip="${input_ip%"${input_ip##*[![:space:]]}"}"
    if [[ -z "$input_ip" || "$input_ip" =~ [[:space:][:cntrl:]] ]]; then
      warn "Node IP / FQDN cannot be empty or contain spaces."
      continue
    fi
    break
  done

  # 4. VPN / Node Stack Type
  local input_vpn=""
  while true; do
    read -r -p "Node stack (pasarguard/xray/wireguard/openvpn/linux) [${existing_vpn}]: " input_vpn || die "Input aborted."
    input_vpn="${input_vpn:-$existing_vpn}"
    input_vpn="$(printf '%s' "$input_vpn" | tr 'A-Z' 'a-z')"
    case "$input_vpn" in
      pasarguard|xray|wireguard|openvpn|linux) break ;;
      *) warn "Choose one of: pasarguard, xray, wireguard, openvpn, linux." ;;
    esac
  done

  if [[ -z "$existing_services" ]]; then
    case "$input_vpn" in
      pasarguard|xray) existing_services="xray,nginx" ;;
      wireguard)       existing_services="wg-quick@wg0" ;;
      openvpn)         existing_services="openvpn" ;;
      linux)           existing_services="ssh" ;;
    esac
  fi

auto_register_on_remote_panel() {
  local api_base="$1"
  local admin_u="$2"
  local admin_p="$3"
  local node_slug="$4"
  local node_ip="$5"
  local vpn_stack="$6"
  local services_csv="$7"

  ensure_python_venv_support >/dev/null 2>&1 || true

  API_BASE="$api_base" \
  ADMIN_U="$admin_u" \
  ADMIN_P="$admin_p" \
  NODE_SLUG="$node_slug" \
  NODE_IP="$node_ip" \
  VPN_STACK="$vpn_stack" \
  SERVICES_CSV="$services_csv" \
  python3 - <<'PY'
import http.cookiejar, json, os, ssl, sys, urllib.error, urllib.request

api_base = os.environ["API_BASE"].rstrip("/")
admin_u = os.environ["ADMIN_U"]
admin_p = os.environ["ADMIN_P"]
slug = os.environ["NODE_SLUG"]
node_ip = os.environ["NODE_IP"]
vpn_stack = os.environ["VPN_STACK"]
services = [s.strip() for s in os.environ.get("SERVICES_CSV", "").split(",") if s.strip()]

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(cj),
    urllib.request.HTTPSHandler(context=ctx),
)

def req_json(method, path, body=None, extra_headers=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json", "Origin": api_base}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    r = urllib.request.Request(f"{api_base}{path}", data=data, headers=headers, method=method)
    with opener.open(r, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else {})

try:
    _, login_data = req_json("POST", "/api/v1/auth/login", {"username": admin_u, "password": admin_p})
    csrf_hdr = {"X-CSRF-Token": login_data["csrf_token"]}
    payload = {
        "slug": slug,
        "display_name": f"Node {slug}",
        "endpoint_host": node_ip,
        "region": "eu",
        "vpn_type": vpn_stack,
        "allowed_services": services,
        "collection_interval_sec": 10,
    }
    try:
        _, created = req_json("POST", "/api/v1/servers", payload, csrf_hdr)
        print(f"{created['server']['id']}|{created['agent_token']}")
        sys.exit(0)
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise
        _, servers = req_json("GET", "/api/v1/servers")
        for srv in servers:
            if srv.get("slug") == slug:
                _, rotated = req_json("POST", f"/api/v1/servers/{srv['id']}/rotate-secret", {}, csrf_hdr)
                print(f"{rotated['server']['id']}|{rotated['agent_token']}")
                sys.exit(0)
        raise RuntimeError(f"Slug {slug} reported 409 but was not found")
except Exception as exc:
    sys.stderr.write(f"Panel API registration error: {exc}\n")
    sys.exit(1)
PY
}

  # 5. Allowed Systemd Services
  local input_services=""
  while true; do
    read -r -p "Allowlisted systemd units (comma-separated) [${existing_services}]: " input_services || die "Input aborted."
    input_services="${input_services:-$existing_services}"
    input_services="${input_services//[[:space:]]/}"
    if [[ -z "$input_services" || "$input_services" =~ ^[a-zA-Z0-9][a-zA-Z0-9_.@-]{0,62}(,[a-zA-Z0-9][a-zA-Z0-9_.@-]{0,62}){0,19}$ ]]; then
      break
    fi
    warn "Enter valid systemd unit names separated by commas (e.g., xray,nginx or ssh)."
  done

  # 6. Server UUID & Agent Token (paste from Panel UI OR press Enter to auto-register with Admin login!)
  local input_id="" input_token=""
  while true; do
    read -r -p "Node Server UUID (paste from Panel, OR press Enter to auto-register): " input_id || die "Input aborted."
    input_id="${input_id//[[:space:]]/}"
    if [[ -z "$input_id" ]]; then
      printf '\n%s--- Main Panel Admin Login (Automatic Node Registration) ---%s\n' "$C_BOLD" "$C_RESET"
      local panel_admin_u="" panel_admin_p="" reg_res=""
      read -r -p "Main Panel Admin Username: " panel_admin_u || die "Input aborted."
      read -r -s -p "Main Panel Admin Password: " panel_admin_p || { printf '\n'; die "Input aborted."; }
      printf '\n'
      info "Registering node '${input_slug}' on ${input_url} ..."
      if reg_res="$(auto_register_on_remote_panel "$input_url" "$panel_admin_u" "$panel_admin_p" "$input_slug" "$input_ip" "$input_vpn" "$input_services")"; then
        input_id="${reg_res%%|*}"
        input_token="${reg_res#*|}"
        ok "Auto-registered node '${input_slug}' on Main Panel (Server ID: ${input_id})."
        break
      else
        warn "Auto-registration failed. Check Panel URL / Admin credentials, or paste UUID from Panel UI."
        continue
      fi
    fi

    input_id="$(printf '%s' "$input_id" | tr 'A-F' 'a-f')"
    if [[ ! "$input_id" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]]; then
      warn "AINGUARD_SERVER_ID must be a valid UUID (xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx), or press Enter to auto-register."
      continue
    fi

    while true; do
      if [[ -n "$existing_token" ]]; then
        read -r -s -p "Agent Token (paste agk_... from Main Panel, or Enter to keep existing): " input_token || { printf '\n'; die "Input aborted."; }
        printf '\n'
        input_token="${input_token:-$existing_token}"
      else
        read -r -s -p "Agent Token (paste agk_... from Main Panel): " input_token || { printf '\n'; die "Input aborted."; }
        printf '\n'
      fi
      input_token="${input_token//[[:space:]]/}"
      if (( ${#input_token} < 16 )); then
        warn "AINGUARD_AGENT_TOKEN must be at least 16 characters."
        continue
      fi
      break
    done
    break
  done

  local input_ports="${existing_ports:-443,8443}"

  CFG_BACKEND_URL="$input_url"
  CFG_NODE_SLUG="$input_slug"
  CFG_NODE_IP="$input_ip"
  CFG_VPN_TYPE="$input_vpn"
  CFG_SERVER_ID="$input_id"
  CFG_AGENT_TOKEN="$input_token"
  CFG_ALLOWED_PORTS="$input_ports"
  CFG_ALLOWED_SERVICES="$input_services"
  CFG_INTERVAL_SEC="$existing_interval"
}

load_configuration_from_local_env() {
  local local_env="${PROJECT_DIR}/.env"
  [[ -f "$local_env" ]] || die "Cannot --sync-env because ${local_env} does not exist."

  CFG_BACKEND_URL="$(get_env_unquoted "AINGUARD_BACKEND_URL" "$local_env")"
  CFG_NODE_SLUG="$(get_env_unquoted "AINGUARD_NODE_SLUG" "$local_env")"
  CFG_NODE_IP="$(get_env_unquoted "AINGUARD_NODE_IP" "$local_env")"
  CFG_VPN_TYPE="$(get_env_unquoted "AINGUARD_VPN_TYPE" "$local_env")"
  CFG_SERVER_ID="$(get_env_unquoted "AINGUARD_SERVER_ID" "$local_env")"
  CFG_AGENT_TOKEN="$(get_env_unquoted "AINGUARD_AGENT_TOKEN" "$local_env")"
  CFG_ALLOWED_PORTS="$(get_env_unquoted "AINGUARD_ALLOWED_PORTS" "$local_env")"
  CFG_ALLOWED_SERVICES="$(get_env_unquoted "AINGUARD_ALLOWED_SERVICES" "$local_env")"
  CFG_INTERVAL_SEC="$(get_env_unquoted "AINGUARD_INTERVAL_SEC" "$local_env")"

  [[ -n "$CFG_BACKEND_URL" ]] || die "AINGUARD_BACKEND_URL is missing in ${local_env}."
  [[ -n "$CFG_SERVER_ID" ]]   || die "AINGUARD_SERVER_ID is missing in ${local_env}."
  [[ -n "$CFG_AGENT_TOKEN" ]] || die "AINGUARD_AGENT_TOKEN is missing in ${local_env}."

  CFG_NODE_SLUG="${CFG_NODE_SLUG:-$(detect_default_slug)}"
  CFG_NODE_IP="${CFG_NODE_IP:-$(detect_local_node_ip)}"
  CFG_VPN_TYPE="${CFG_VPN_TYPE:-pasarguard}"
  CFG_ALLOWED_PORTS="${CFG_ALLOWED_PORTS:-443,8443}"
  CFG_INTERVAL_SEC="${CFG_INTERVAL_SEC:-10}"
}

# ------------------------------------------------------------------------------
# Unprivileged User, Agent Virtualenv, 0600 Env Files & Systemd Management
# ------------------------------------------------------------------------------
ensure_unprivileged_user() {
  if [[ "${AINGUARD_SKIP_SYSTEM_SETUP:-0}" == "1" ]]; then
    return
  fi

  if id -u "$AGENT_USER" >/dev/null 2>&1; then
    ok "Unprivileged user '${AGENT_USER}' already exists."
    return
  fi

  local nologin_shell="/usr/sbin/nologin"
  if [[ ! -x "$nologin_shell" && -x "/sbin/nologin" ]]; then
    nologin_shell="/sbin/nologin"
  elif [[ ! -x "$nologin_shell" ]]; then
    nologin_shell="/bin/false"
  fi

  info "Creating dedicated unprivileged system user '${AGENT_USER}' (shell: ${nologin_shell})..."
  if command -v useradd >/dev/null 2>&1; then
    run_priv useradd --system --no-create-home --shell "$nologin_shell" "$AGENT_USER"
  elif command -v adduser >/dev/null 2>&1; then
    run_priv adduser --system --group --no-create-home --shell "$nologin_shell" "$AGENT_USER"
  else
    die "Neither 'useradd' nor 'adduser' is available to create unprivileged user '${AGENT_USER}'."
  fi
  ok "Created unprivileged user '${AGENT_USER}'."
}

ensure_python_venv_support() {
  if ! command -v python3 >/dev/null 2>&1; then
    info "'python3' not found; installing python3 automatically..."
    if command -v apt-get >/dev/null 2>&1; then
      run_priv env DEBIAN_FRONTEND=noninteractive apt-get update -qq
      run_priv env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 python3-venv
    elif command -v dnf >/dev/null 2>&1; then
      run_priv dnf install -y -q python3
    elif command -v yum >/dev/null 2>&1; then
      run_priv yum install -y -q python3
    elif command -v pacman >/dev/null 2>&1; then
      run_priv pacman -S --noconfirm python
    fi
  fi

  if ! command -v python3 >/dev/null 2>&1; then
    die "'python3' (3.10+) is required to install ainguard-agent."
  fi

  if python3 -c "import venv, ensurepip" >/dev/null 2>&1; then
    return
  fi

  if command -v apt-get >/dev/null 2>&1; then
    local py_minor
    py_minor="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)"
    info "Python venv/ensurepip is missing; installing python3-venv via apt-get ..."
    run_priv env DEBIAN_FRONTEND=noninteractive apt-get update -qq
    if ! run_priv env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3-venv; then
      if [[ -n "$py_minor" ]]; then
        run_priv env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "python${py_minor}-venv"
      fi
    fi
  fi

  if ! python3 -c "import venv, ensurepip" >/dev/null 2>&1; then
    die "Python 'venv'/'ensurepip' support is missing. Install 'python3-venv' via your OS package manager and re-run."
  fi
}

install_agent_virtualenv_and_unit() {
  if [[ "${AINGUARD_SKIP_SYSTEM_SETUP:-0}" == "1" ]]; then
    return
  fi

  ensure_python_venv_support

  info "Installing standalone ainguard-agent package into ${AGENT_OPT_DIR}/venv ..."
  run_priv mkdir -p "$AGENT_OPT_DIR"
  if [[ ! -x "${AGENT_OPT_DIR}/venv/bin/python" || ! -x "${AGENT_OPT_DIR}/venv/bin/pip" ]]; then
    run_priv python3 -m venv --clear "${AGENT_OPT_DIR}/venv"
  fi
  run_priv "${AGENT_OPT_DIR}/venv/bin/pip" install --quiet --upgrade pip
  run_priv "${AGENT_OPT_DIR}/venv/bin/pip" install --quiet --upgrade --force-reinstall --no-deps "${PROJECT_DIR}/agent"
  run_priv "${AGENT_OPT_DIR}/venv/bin/pip" install --quiet "${PROJECT_DIR}/agent"
  run_priv chown -R root:root "$AGENT_OPT_DIR"
  # Script runs under umask 077 for .env safety; ensure unprivileged 'ainguard-agent' can traverse & execute venv
  run_priv chmod -R u+rwX,go+rX,go-w "$AGENT_OPT_DIR"
  ok "Installed ainguard-agent into ${AGENT_OPT_DIR}/venv."

  local unit_src="${PROJECT_DIR}/agent/systemd/ainguard-agent.service"
  local unit_dir
  unit_dir="$(dirname "$SYSTEMD_UNIT_PATH")"
  if [[ -f "$unit_src" && -d "$unit_dir" ]] && command -v systemctl >/dev/null 2>&1; then
    if [[ ! -f "$SYSTEMD_UNIT_PATH" ]] || ! cmp -s "$unit_src" "$SYSTEMD_UNIT_PATH"; then
      run_priv install -m 0644 "$unit_src" "$SYSTEMD_UNIT_PATH"
      ok "Installed hardened systemd unit at ${SYSTEMD_UNIT_PATH}."
    fi
  fi
}

write_dual_env_files() {
  local local_env="${PROJECT_DIR}/.env"

  # 1. Write/update AINGUARD_* keys in local .env (preserving any existing panel keys; chmod 0600)
  set_env_raw "AINGUARD_BACKEND_URL"      "$(format_env_single_quoted "$CFG_BACKEND_URL")" "$local_env"
  set_env_raw "AINGUARD_SERVER_ID"        "$(format_env_single_quoted "$CFG_SERVER_ID")" "$local_env"
  set_env_raw "AINGUARD_AGENT_TOKEN"      "$(format_env_single_quoted "$CFG_AGENT_TOKEN")" "$local_env"
  set_env_raw "AINGUARD_NODE_SLUG"        "$(format_env_single_quoted "$CFG_NODE_SLUG")" "$local_env"
  set_env_raw "AINGUARD_NODE_IP"          "$(format_env_single_quoted "$CFG_NODE_IP")" "$local_env"
  set_env_raw "AINGUARD_VPN_TYPE"         "$(format_env_single_quoted "$CFG_VPN_TYPE")" "$local_env"
  set_env_raw "AINGUARD_INTERVAL_SEC"     "$(format_env_single_quoted "$CFG_INTERVAL_SEC")" "$local_env"
  set_env_raw "AINGUARD_ALLOWED_PORTS"    "$(format_env_single_quoted "$CFG_ALLOWED_PORTS")" "$local_env"
  set_env_raw "AINGUARD_ALLOWED_SERVICES" "$(format_env_single_quoted "$CFG_ALLOWED_SERVICES")" "$local_env"

  local probe_host probe_port probe_dns
  probe_host="$(read_existing_setting "AINGUARD_PROBE_TCP_HOST")"
  probe_port="$(read_existing_setting "AINGUARD_PROBE_TCP_PORT")"
  probe_dns="$(read_existing_setting "AINGUARD_PROBE_DNS_QNAME")"
  set_env_raw "AINGUARD_PROBE_TCP_HOST"   "$(format_env_single_quoted "${probe_host:-1.1.1.1}")" "$local_env"
  set_env_raw "AINGUARD_PROBE_TCP_PORT"   "$(format_env_single_quoted "${probe_port:-443}")" "$local_env"
  set_env_raw "AINGUARD_PROBE_DNS_QNAME"  "$(format_env_single_quoted "${probe_dns:-cloudflare.com}")" "$local_env"
  chmod 600 "$local_env"
  # Preserve ownership of local .env to match PROJECT_DIR owner when invoked via sudo
  if (( EUID == 0 )) && command -v stat >/dev/null 2>&1; then
    local dir_owner
    dir_owner="$(stat -c '%u:%g' "$PROJECT_DIR" 2>/dev/null || true)"
    if [[ -n "$dir_owner" ]]; then
      chown "$dir_owner" "$local_env" 2>/dev/null || true
    fi
  fi
  ok "Saved editable node credentials in ${local_env} (permissions: 0600)."

  # 2. Write /etc/ainguard/agent.env with strict 0600 permissions for ainguard-agent
  local staging_env
  staging_env="$(mktemp "${PROJECT_DIR}/.agent.env.XXXXXX")"
  chmod 600 "$staging_env"

  cat > "$staging_env" <<EOF
# Managed by scripts/install-node.sh — strict chmod 0600 (${AGENT_USER}:${AGENT_USER})
# Zero-Log VPN Monitoring Agent Configuration
AINGUARD_BACKEND_URL=$(format_env_single_quoted "$CFG_BACKEND_URL")
AINGUARD_SERVER_ID=$(format_env_single_quoted "$CFG_SERVER_ID")
AINGUARD_AGENT_TOKEN=$(format_env_single_quoted "$CFG_AGENT_TOKEN")
AINGUARD_NODE_SLUG=$(format_env_single_quoted "$CFG_NODE_SLUG")
AINGUARD_NODE_IP=$(format_env_single_quoted "$CFG_NODE_IP")
AINGUARD_VPN_TYPE=$(format_env_single_quoted "$CFG_VPN_TYPE")
AINGUARD_INTERVAL_SEC=$(format_env_single_quoted "$CFG_INTERVAL_SEC")
AINGUARD_ALLOWED_PORTS=$(format_env_single_quoted "$CFG_ALLOWED_PORTS")
AINGUARD_ALLOWED_SERVICES=$(format_env_single_quoted "$CFG_ALLOWED_SERVICES")
AINGUARD_PROBE_TCP_HOST=$(format_env_single_quoted "${probe_host:-1.1.1.1}")
AINGUARD_PROBE_TCP_PORT=$(format_env_single_quoted "${probe_port:-443}")
AINGUARD_PROBE_DNS_QNAME=$(format_env_single_quoted "${probe_dns:-cloudflare.com}")
EOF

  local etc_dir
  etc_dir="$(dirname "$AGENT_ENV_FILE")"
  run_priv mkdir -p "$etc_dir"
  run_priv chmod 755 "$etc_dir"
  run_priv install -m 0600 "$staging_env" "$AGENT_ENV_FILE"
  rm -f "$staging_env"

  if id -u "$AGENT_USER" >/dev/null 2>&1 && [[ "${AINGUARD_SKIP_CHOWN:-0}" != "1" ]]; then
    local agent_group
    agent_group="$(id -gn "$AGENT_USER" 2>/dev/null || printf '%s' "$AGENT_USER")"
    run_priv chown "${AGENT_USER}:${agent_group}" "$AGENT_ENV_FILE"
  fi
  run_priv chmod 600 "$AGENT_ENV_FILE"
  ok "Provisioned ${AGENT_ENV_FILE} with 0600 permissions for '${AGENT_USER}'."
}

manage_systemd_service() {
  SERVICE_STATUS="not installed (systemd unit not present)"

  if [[ "${AINGUARD_SKIP_SERVICE:-0}" == "1" ]] || ! command -v systemctl >/dev/null 2>&1; then
    return
  fi

  local unit_exists=0
  if [[ -f "$SYSTEMD_UNIT_PATH" || -f "/lib/systemd/system/ainguard-agent.service" || -f "/usr/lib/systemd/system/ainguard-agent.service" ]]; then
    unit_exists=1
  elif systemctl list-unit-files ainguard-agent.service 2>/dev/null | grep -q 'ainguard-agent\.service'; then
    unit_exists=1
  fi

  if (( unit_exists == 1 )); then
    info "Reloading systemd, enabling, and restarting ainguard-agent.service ..."
    run_priv systemctl daemon-reload
    run_priv systemctl enable ainguard-agent.service >/dev/null 2>&1 || true
    if run_priv systemctl restart ainguard-agent.service; then
      sleep 1
      if systemctl is-active --quiet ainguard-agent.service 2>/dev/null; then
        SERVICE_STATUS="active"
        ok "Service ainguard-agent.service is '${SERVICE_STATUS}'."
      else
        SERVICE_STATUS="$(systemctl is-active ainguard-agent.service 2>/dev/null || printf 'failed')"
        warn "ainguard-agent.service failed to stay active (status: '${SERVICE_STATUS}'; check: journalctl -u ainguard-agent)."
      fi
    else
      SERVICE_STATUS="$(systemctl is-active ainguard-agent.service 2>/dev/null || printf 'failed (check journalctl -u ainguard-agent)')"
      warn "ainguard-agent.service reported status '${SERVICE_STATUS}'."
    fi
  fi
}

print_connection_summary() {
  local ingest_url="${CFG_BACKEND_URL%/}/api/v1/ingest/metrics"

  printf '\n%s============================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '%s🛰️  AI Network Guardian — Node Connection & Main Panel Summary%s\n' "$C_BOLD" "$C_RESET"
  printf '%s============================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '  🏷️  Node Slug           : %s\n' "$CFG_NODE_SLUG"
  printf '  🆔 Node Server ID      : %s\n' "$CFG_SERVER_ID"
  printf '  🖧  Node IP / Endpoint  : %s\n' "$CFG_NODE_IP"
  printf '  🛡️  VPN / Node Stack    : %s\n' "$CFG_VPN_TYPE"
  printf '  🔗 Main Panel URL      : %s\n' "$CFG_BACKEND_URL"
  printf '  📡 Ingest Endpoint URL : %s\n' "$ingest_url"
  printf '  🔑 Agent Token         : %s\n' "$CFG_AGENT_TOKEN"
  printf '  📄 Editable Local .env : %s/.env (mode 0600)\n' "$PROJECT_DIR"
  printf '  🔐 Runtime Agent Env   : %s (mode 0600, user: %s)\n' "$AGENT_ENV_FILE" "$AGENT_USER"
  printf '  ⚙️  Service Status      : %s\n' "$SERVICE_STATUS"
  printf '%s----------------------------------------------------------------------------%s\n' "$C_CYAN" "$C_RESET"
  printf '  📋 Connecting this node on the Main Panel (Monitored Nodes → Register Node):\n'
  printf '     • Slug             : %s\n' "$CFG_NODE_SLUG"
  printf '     • Endpoint Host    : %s\n' "$CFG_NODE_IP"
  printf '     • VPN Stack        : %s\n' "$CFG_VPN_TYPE"
  printf '     • Allowed Services : %s\n\n' "${CFG_ALLOWED_SERVICES:-(none)}"
  printf '  💡 Updating credentials later in .env:\n'
  printf '     Edit AINGUARD_SERVER_ID, AINGUARD_AGENT_TOKEN, or AINGUARD_BACKEND_URL\n'
  printf '     directly inside %s/.env (keep single quotes around values) and apply:\n' "$PROJECT_DIR"
  printf '       sudo "%s/scripts/install-node.sh" --sync-env\n' "$PROJECT_DIR"
  printf '%s============================================================================%s\n' "$C_GREEN" "$C_RESET"
}

uninstall_node_agent() {
  info "Stopping and removing ainguard-agent service..."
  if command -v systemctl >/dev/null 2>&1; then
    run_priv systemctl stop ainguard-agent.service 2>/dev/null || true
    run_priv systemctl disable ainguard-agent.service 2>/dev/null || true
    run_priv rm -f "$SYSTEMD_UNIT_PATH" /lib/systemd/system/ainguard-agent.service /usr/lib/systemd/system/ainguard-agent.service
    run_priv systemctl daemon-reload 2>/dev/null || true
    run_priv systemctl reset-failed 2>/dev/null || true
  fi

  info "Removing agent runtime files (${AGENT_OPT_DIR}, ${AGENT_ENV_FILE})..."
  run_priv rm -rf "$AGENT_OPT_DIR"
  run_priv rm -f "$AGENT_ENV_FILE"
  run_priv rmdir /etc/ainguard 2>/dev/null || true

  if id -u "$AGENT_USER" >/dev/null 2>&1; then
    info "Removing unprivileged user '${AGENT_USER}'..."
    if command -v userdel >/dev/null 2>&1; then
      run_priv userdel "$AGENT_USER" 2>/dev/null || true
    elif command -v deluser >/dev/null 2>&1; then
      run_priv deluser --system "$AGENT_USER" 2>/dev/null || true
    fi
  fi

  ok "Monitoring agent (ainguard-agent) completely uninstalled."
}

main() {
  parse_args "$@"
  if (( UNINSTALL_ONLY == 1 )); then
    uninstall_node_agent
    exit 0
  fi

  printf '\n%s🛰️  AI Network Guardian — One-Click Node Installer%s\n\n' "$C_BOLD" "$C_RESET"

  resolve_project_dir
  info "Node project directory: ${PROJECT_DIR}"

  if (( SYNC_ONLY == 1 )); then
    load_configuration_from_local_env
  elif (( PROVISION_FROM_ENV == 1 )); then
    load_configuration_from_local_env
    ensure_unprivileged_user
    install_agent_virtualenv_and_unit
  else
    attach_interactive_input
    prompt_node_configuration
    ensure_unprivileged_user
    install_agent_virtualenv_and_unit
  fi

  write_dual_env_files
  manage_systemd_service
  print_connection_summary
}

main "$@"
