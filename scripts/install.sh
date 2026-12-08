#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — Interactive Installer & Manager
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install.sh -o install.sh && bash install.sh
# ==============================================================================

set -uo pipefail
umask 022
export LC_ALL=C

REPO_URL="${AINGUARD_REPO_URL:-https://github.com/bitbyali/AI-Network-Guardian.git}"
CLONE_DIR="${AINGUARD_INSTALL_DIR:-ai-network-guardian}"

PLACEHOLDER_PG_PASS="CHANGE_ME_STRONG_DB_PASSWORD"
PLACEHOLDER_REDIS_PASS="CHANGE_ME_STRONG_REDIS_PASSWORD"
PLACEHOLDER_JWT_SECRET="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
PLACEHOLDER_PEPPER="fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210"

if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_CYAN=$'\033[36m'; C_GREEN=$'\033[32m'; C_YELLOW=$'\033[33m'; C_RED=$'\033[31m'
else
  C_RESET=""; C_BOLD=""; C_CYAN=""; C_GREEN=""; C_YELLOW=""; C_RED=""
fi

info()  { printf '%s[INFO]%s  %s\n' "$C_CYAN" "$C_RESET" "$*"; }
ok()    { printf '%s[OK]%s    %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s  %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

run_priv() {
  if (( EUID == 0 )); then
    "$@"
  elif command -v sudo >/dev/null 2>&1; then
    sudo "$@"
  else
    die "Root privileges (or sudo) are required for: $*"
  fi
}

DOCKER_USE_SUDO=0
run_docker() {
  if (( DOCKER_USE_SUDO == 1 )); then
    run_priv docker "$@"
  else
    docker "$@"
  fi
}

run_compose() {
  run_docker compose "$@"
}

generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c "import secrets; print(secrets.token_hex(32))"
  else
    od -An -N32 -tx1 /dev/urandom | tr -d ' \n\r\t'
  fi
}

# ---------------------------------------------------------
# Safe .env read/write helpers (literal single-quote escaping)
# ---------------------------------------------------------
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
    END { if (found) print val }
  ' "$file"
}

set_env_raw() {
  local key="$1"
  local raw_value="$2"
  local file="$3"
  local tmp_file="${file}.tmp.$$"

  (
    umask 077
    if [[ ! -f "$file" ]]; then
      : > "$file"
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
  )
}

# ---------------------------------------------------------
# Detect package manager & ensure dependencies
# ---------------------------------------------------------
detect_pkg() {
  if command -v apt-get >/dev/null 2>&1; then PKG_MGR="apt"
  elif command -v dnf >/dev/null 2>&1; then PKG_MGR="dnf"
  elif command -v yum >/dev/null 2>&1; then PKG_MGR="yum"
  elif command -v pacman >/dev/null 2>&1; then PKG_MGR="pacman"
  else die "No supported package manager found."; fi
}

install_pkg() {
  case "$PKG_MGR" in
    apt)    run_priv env DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 && run_priv env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$@" >/dev/null 2>&1 ;;
    dnf)    run_priv dnf install -y -q "$@" >/dev/null 2>&1 ;;
    yum)    run_priv yum install -y -q "$@" >/dev/null 2>&1 ;;
    pacman) run_priv pacman -S --noconfirm "$@" >/dev/null 2>&1 ;;
  esac
}

detect_pkg

if ! command -v curl >/dev/null 2>&1; then info "Installing curl..."; install_pkg curl ca-certificates || die "curl install failed."; fi
if ! command -v git >/dev/null 2>&1; then info "Installing git..."; install_pkg git || die "git install failed."; ok "git installed."; fi

install_compose_cli_binary() {
  local raw_arch compose_arch
  raw_arch="$(uname -m 2>/dev/null || echo x86_64)"
  case "$raw_arch" in
    x86_64|amd64)   compose_arch="x86_64" ;;
    aarch64|arm64)  compose_arch="aarch64" ;;
    armv7l|armv7)   compose_arch="armv7" ;;
    *)              return 1 ;;
  esac

  info "Downloading official Docker Compose v2 binary (${compose_arch})..."
  run_priv mkdir -p /usr/local/lib/docker/cli-plugins /usr/libexec/docker/cli-plugins
  if run_priv curl -fsSL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-${compose_arch}" \
      -o /usr/local/lib/docker/cli-plugins/docker-compose; then
    run_priv chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
    run_priv ln -sf /usr/local/lib/docker/cli-plugins/docker-compose /usr/libexec/docker/cli-plugins/docker-compose 2>/dev/null || true
    return 0
  fi
  return 1
}

setup_official_docker_apt_repo() {
  local os_id="ubuntu" codename=""
  if [[ -r /etc/os-release ]]; then
    # shellcheck disable=SC1091
    os_id="$(. /etc/os-release && printf '%s' "${ID:-ubuntu}")"
    # shellcheck disable=SC1091
    codename="$(. /etc/os-release && printf '%s' "${VERSION_CODENAME:-}")"
  fi
  case "$os_id" in
    ubuntu|debian) ;;
    *) os_id="ubuntu" ;;
  esac
  if [[ -z "$codename" ]] && command -v lsb_release >/dev/null 2>&1; then
    codename="$(lsb_release -cs 2>/dev/null || true)"
  fi
  [[ -n "$codename" ]] || return 1

  install_pkg ca-certificates curl gnupg >/dev/null 2>&1 || true
  run_priv install -m 0755 -d /etc/apt/keyrings
  curl -fsSL "https://download.docker.com/linux/${os_id}/gpg" | run_priv gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg || return 1
  run_priv chmod a+r /etc/apt/keyrings/docker.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/${os_id} ${codename} stable" | \
    run_priv tee /etc/apt/sources.list.d/docker.list >/dev/null
}

ensure_docker_and_compose() {
  if ! command -v docker >/dev/null 2>&1; then
    info "Installing Docker Engine..."
    case "$PKG_MGR" in
      apt)
        if setup_official_docker_apt_repo && install_pkg docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin; then
          :
        else
          warn "Official Docker apt repo unavailable; falling back to distro docker.io package..."
          run_priv rm -f /etc/apt/sources.list.d/docker.list 2>/dev/null || true
          install_pkg docker.io || die "Docker Engine install failed."
        fi
        ;;
      *)
        install_pkg docker || die "Docker Engine install failed."
        ;;
    esac
    run_priv systemctl enable --now docker 2>/dev/null || true
    ok "Docker installed."
  fi

  if docker info >/dev/null 2>&1; then
    DOCKER_USE_SUDO=0
  elif run_priv docker info >/dev/null 2>&1; then
    DOCKER_USE_SUDO=1
  else
    run_priv systemctl start docker 2>/dev/null || true
    if run_priv docker info >/dev/null 2>&1; then
      DOCKER_USE_SUDO=1
    else
      die "Docker daemon is not running."
    fi
  fi

  if ! run_compose version >/dev/null 2>&1; then
    info "Installing Docker Compose v2 plugin..."
    case "$PKG_MGR" in
      apt)
        install_pkg docker-compose-v2 || \
        install_pkg docker-compose-plugin || \
        { setup_official_docker_apt_repo && install_pkg docker-compose-plugin; } || \
        install_compose_cli_binary || \
        die "Docker Compose v2 installation failed."
        ;;
      *)
        install_pkg docker-compose-plugin || \
        install_compose_cli_binary || \
        die "Docker Compose v2 installation failed."
        ;;
    esac
    run_compose version >/dev/null 2>&1 || install_compose_cli_binary || die "Docker Compose v2 plugin not detected after install."
    ok "Docker Compose v2 installed."
  fi
  ok "Docker and Docker Compose ready."
}

# ---------------------------------------------------------
# Resolve project directory (ABSOLUTE PATH) & normalize permissions
# ---------------------------------------------------------
SCRIPT_SOURCE="${BASH_SOURCE[0]:-}"
if [[ -n "$SCRIPT_SOURCE" && -f "$SCRIPT_SOURCE" ]] && [[ -f "$(dirname "$SCRIPT_SOURCE")/../docker-compose.yml" ]]; then
  PROJECT_DIR="$(cd "$(dirname "$SCRIPT_SOURCE")/.." && pwd)"
elif [[ -f "./docker-compose.yml" && -f "./.env.example" ]]; then
  PROJECT_DIR="$(pwd)"
elif [[ -d "$CLONE_DIR" && -f "$CLONE_DIR/docker-compose.yml" ]]; then
  PROJECT_DIR="$(cd "$CLONE_DIR" && pwd)"
else
  if [[ -d "$CLONE_DIR" ]]; then
    warn "Removing incomplete directory $CLONE_DIR..."
    rm -rf "$CLONE_DIR"
  fi
  info "Cloning repository from $REPO_URL ..."
  git clone "$REPO_URL" "$CLONE_DIR" || die "git clone failed."
  PROJECT_DIR="$(cd "$CLONE_DIR" && pwd)"
fi

cd "$PROJECT_DIR" || die "Cannot enter $PROJECT_DIR"
ENV_FILE="${PROJECT_DIR}/.env"

# If a previous sudo agent-sync changed .env ownership to root, restore it to the project directory owner
if [[ -e "$ENV_FILE" ]] && [[ ! -r "$ENV_FILE" || ! -w "$ENV_FILE" ]]; then
  run_priv chown "$(id -u):$(id -g)" "$ENV_FILE" 2>/dev/null || true
  chmod 600 "$ENV_FILE" 2>/dev/null || true
fi

ensure_repo_permissions() {
  # Ensure non-root container UIDs (e.g. nginx UID 101) can traverse and read bind-mounted configs
  chmod 755 "$PROJECT_DIR" "$PROJECT_DIR/deploy" "$PROJECT_DIR/deploy/nginx" "$PROJECT_DIR/scripts" 2>/dev/null || true
  chmod 644 "$PROJECT_DIR"/deploy/nginx/*.conf "$PROJECT_DIR"/docker-compose*.yml 2>/dev/null || true
}
ensure_repo_permissions

is_prod_ssl_configured() {
  local app_env
  app_env="$(get_env_unquoted "APP_ENV" "$ENV_FILE")"
  [[ "$app_env" == "production" ]] && run_priv test -f /etc/ainguard/certs/fullchain.pem && run_priv test -f /etc/ainguard/certs/privkey.pem
}

# ---------------------------------------------------------
# Clean previous installation (Fresh Install only)
# ---------------------------------------------------------
clean_previous() {
  if [[ -f "$ENV_FILE" ]] || run_docker image inspect ainguard-backend:local >/dev/null 2>&1; then
    warn "Cleaning previous containers and volumes for fresh install..."
    run_compose -f docker-compose.yml -f docker-compose.prod.yml down -v --remove-orphans 2>/dev/null || \
      run_compose down -v --remove-orphans 2>/dev/null || true
    run_docker rm -f ainguard-migrate ainguard-backend ainguard-frontend ainguard-nginx ainguard-timescaledb ainguard-redis 2>/dev/null || true
    rm -f "$ENV_FILE"
    ok "Previous installation cleaned."
  fi
}

# ---------------------------------------------------------
# Interactive Prompts
# ---------------------------------------------------------
prompt_domain_or_ip() {
  DOMAIN=""
  IP=""
  printf '\n%s--- Access Method ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) Domain (e.g. ai.network.allaiaccount.com)\n'
  printf '  2) IP only (e.g. 199.99.99.9)\n'
  while true; do
    read -r -p "Select [1-2]: " net || die "Input aborted."
    case "$net" in
      1)
        read -r -p "Domain: " DOMAIN || die "Input aborted."
        DOMAIN="${DOMAIN#https://}"
        DOMAIN="${DOMAIN#http://}"
        DOMAIN="${DOMAIN%%/*}"
        DOMAIN="${DOMAIN//[[:space:]]/}"
        if [[ -z "$DOMAIN" ]]; then
          warn "Domain cannot be empty."
          continue
        fi
        ACCESS="https://$DOMAIN"
        USE_SSL=true
        break
        ;;
      2)
        local default_ip=""
        default_ip="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="src"){print $(i+1); exit}}' || true)"
        if [[ -n "$default_ip" ]]; then
          read -r -p "IP [$default_ip]: " IP || die "Input aborted."
          IP="${IP:-$default_ip}"
        else
          read -r -p "IP: " IP || die "Input aborted."
        fi
        IP="${IP//[[:space:]]/}"
        if [[ -z "$IP" ]]; then
          warn "IP cannot be empty."
          continue
        fi
        ACCESS="http://$IP:8080"
        USE_SSL=false
        break
        ;;
      *)
        warn "Invalid selection. Enter 1 or 2."
        ;;
    esac
  done
}

prompt_admin() {
  printf '\n%s--- Admin Account ---%s\n' "$C_BOLD" "$C_RESET"
  while true; do
    read -r -p "Username (3-64): " ADMIN_USER || die "Input aborted."
    ADMIN_USER="${ADMIN_USER#"${ADMIN_USER%%[![:space:]]*}"}"
    ADMIN_USER="${ADMIN_USER%"${ADMIN_USER##*[![:space:]]}"}"
    if [[ -z "$ADMIN_USER" || "$ADMIN_USER" =~ [[:space:][:cntrl:]] || ${#ADMIN_USER} -lt 3 || ${#ADMIN_USER} -gt 64 ]]; then
      warn "Username must be 3-64 characters with no spaces."
      continue
    fi
    break
  done

  while true; do
    read -r -s -p "Password (8-128): " ADMIN_PASS || { printf '\n'; die "Input aborted."; }
    printf '\n'
    if [[ ${#ADMIN_PASS} -lt 8 || ${#ADMIN_PASS} -gt 128 ]]; then
      warn "Password must be between 8 and 128 characters."
      continue
    fi
    read -r -s -p "Confirm: " ADMIN_CONF || { printf '\n'; die "Input aborted."; }
    printf '\n'
    if [[ "$ADMIN_PASS" != "$ADMIN_CONF" ]]; then
      warn "Passwords do not match. Try again."
      continue
    fi
    break
  done
}

setup_env() {
  if [[ ! -f "$ENV_FILE" ]]; then
    (umask 077 && cp .env.example "$ENV_FILE" && chmod 600 "$ENV_FILE")
  else
    chmod 600 "$ENV_FILE"
  fi

  set_env_raw "ADMIN_USERNAME" "$(format_env_single_quoted "$ADMIN_USER")" "$ENV_FILE"
  set_env_raw "ADMIN_PASSWORD" "$(format_env_single_quoted "$ADMIN_PASS")" "$ENV_FILE"

  local pg_pass redis_pass jwt_secret pepper
  pg_pass="$(get_env_unquoted "POSTGRES_PASSWORD" "$ENV_FILE")"
  if [[ -z "$pg_pass" || "$pg_pass" == "$PLACEHOLDER_PG_PASS" ]]; then
    pg_pass="$(generate_secret)"
    set_env_raw "POSTGRES_PASSWORD" "$pg_pass" "$ENV_FILE"
    ok "POSTGRES_PASSWORD generated."
  fi
  set_env_raw "DATABASE_URL" "postgresql+asyncpg://ainguard:${pg_pass}@127.0.0.1:5432/ainguard" "$ENV_FILE"

  redis_pass="$(get_env_unquoted "REDIS_PASSWORD" "$ENV_FILE")"
  if [[ -z "$redis_pass" || "$redis_pass" == "$PLACEHOLDER_REDIS_PASS" ]]; then
    redis_pass="$(generate_secret)"
    set_env_raw "REDIS_PASSWORD" "$redis_pass" "$ENV_FILE"
    ok "REDIS_PASSWORD generated."
  fi
  set_env_raw "REDIS_URL" "redis://:${redis_pass}@127.0.0.1:6379/0" "$ENV_FILE"

  jwt_secret="$(get_env_unquoted "JWT_SECRET_KEY" "$ENV_FILE")"
  if [[ -z "$jwt_secret" || "$jwt_secret" == "$PLACEHOLDER_JWT_SECRET" ]]; then
    set_env_raw "JWT_SECRET_KEY" "$(generate_secret)" "$ENV_FILE"
    ok "JWT_SECRET_KEY generated."
  fi

  pepper="$(get_env_unquoted "AGENT_KEY_PEPPER" "$ENV_FILE")"
  if [[ -z "$pepper" || "$pepper" == "$PLACEHOLDER_PEPPER" ]]; then
    set_env_raw "AGENT_KEY_PEPPER" "$(generate_secret)" "$ENV_FILE"
    ok "AGENT_KEY_PEPPER generated."
  fi

  if $USE_SSL; then
    # Start in HTTP loopback mode first until SSL certs are staged; issue_and_enable_ssl switches to production
    set_env_raw "APP_ENV" "development" "$ENV_FILE"
    set_env_raw "COOKIE_SECURE" "false" "$ENV_FILE"
    set_env_raw "NGINX_BIND_ADDR" "127.0.0.1" "$ENV_FILE"
    set_env_raw "CORS_ORIGINS" "[\"https://${DOMAIN}\",\"http://127.0.0.1:8080\"]" "$ENV_FILE"
    set_env_raw "NGINX_CERTS_DIR" "/etc/ainguard/certs" "$ENV_FILE"
    set_env_raw "CERTBOT_WEBROOT_DIR" "/var/www/certbot" "$ENV_FILE"
  else
    set_env_raw "APP_ENV" "development" "$ENV_FILE"
    set_env_raw "COOKIE_SECURE" "false" "$ENV_FILE"
    set_env_raw "NGINX_BIND_ADDR" "0.0.0.0" "$ENV_FILE"
    set_env_raw "CORS_ORIGINS" "[\"http://${IP}:8080\",\"http://127.0.0.1:8080\"]" "$ENV_FILE"
  fi

  ok ".env configured at $ENV_FILE (mode 0600)."
}

do_build() {
  ensure_repo_permissions
  info "Building images..."
  local compose_args=(-f docker-compose.yml)
  if is_prod_ssl_configured; then
    compose_args=(-f docker-compose.yml -f docker-compose.prod.yml)
  fi

  run_compose "${compose_args[@]}" build || die "Docker Compose build failed."
  # Remove any previous one-shot migrate container so new Alembic migrations always execute
  run_docker rm -f ainguard-migrate 2>/dev/null || true

  info "Starting and updating services (preserving database volumes)..."
  run_compose "${compose_args[@]}" up -d || die "Docker Compose startup failed."

  local ms
  ms="$(run_docker inspect -f '{{.State.ExitCode}}' ainguard-migrate 2>/dev/null || echo unknown)"
  if [[ "$ms" == "0" ]]; then
    ok "Database migrations & admin sync succeeded."
  else
    warn "Migration container exited with status: $ms (check: docker compose logs migrate)"
  fi
}

check_panel_health() {
  local url="${1:-http://127.0.0.1:8080/api/v1/health}"
  local tries=0
  while (( tries < 30 )); do
    if curl -fsSk "$url" >/dev/null 2>&1; then
      ok "Panel backend is healthy ($url)."
      return 0
    fi
    tries=$((tries + 1))
    sleep 2
  done
  warn "Panel health check timed out at $url. Check: docker compose logs backend nginx"
  return 1
}

# ---------------------------------------------------------
# SSL / Certbot Provisioning & Staging (UID 101:101 safe)
# ---------------------------------------------------------
stage_certs_and_enable_prod() {
  local cd="$1"
  local force_flag="${2:-}"

  if ! command -v certbot >/dev/null 2>&1; then
    info "Installing Certbot..."
    install_pkg certbot || die "Failed to install certbot."
    install_pkg python3-certbot-nginx 2>/dev/null || true
  fi

  run_priv mkdir -p /etc/ainguard/certs /var/www/certbot
  run_priv chmod 755 /etc/ainguard /etc/ainguard/certs /var/www/certbot

  local cert_ok=0
  if is_prod_ssl_configured && run_docker ps --format '{{.Names}}' | grep -q '^ainguard-nginx$'; then
    if run_priv certbot certonly --webroot -w /var/www/certbot -d "$cd" --non-interactive --agree-tos --email "admin@$cd" ${force_flag:+$force_flag}; then
      cert_ok=1
    fi
  fi

  if (( cert_ok == 0 )); then
    if run_priv certbot certonly --standalone -d "$cd" --non-interactive --agree-tos --keep-until-expiring --email "admin@$cd" ${force_flag:+$force_flag} 2>/dev/null || \
       run_priv certbot certonly --nginx -d "$cd" --non-interactive --agree-tos --keep-until-expiring --email "admin@$cd" ${force_flag:+$force_flag} 2>/dev/null; then
      cert_ok=1
    elif run_priv test -f "/etc/letsencrypt/live/$cd/fullchain.pem" && run_priv test -f "/etc/letsencrypt/live/$cd/privkey.pem"; then
      info "Using existing Let's Encrypt certificate for $cd."
      cert_ok=1
    fi
  fi

  if (( cert_ok == 0 )) || ! run_priv test -f "/etc/letsencrypt/live/$cd/fullchain.pem"; then
    warn "Certbot could not obtain certificate for $cd. Ensure DNS A record points to this server and port 80 is reachable."
    return 1
  fi

  # Stage certificates owned by UID 101:101 (nginxinc/nginx-unprivileged runtime UID)
  run_priv cp -L "/etc/letsencrypt/live/$cd/fullchain.pem" /etc/ainguard/certs/fullchain.pem
  run_priv cp -L "/etc/letsencrypt/live/$cd/privkey.pem" /etc/ainguard/certs/privkey.pem
  run_priv chown 101:101 /etc/ainguard/certs/fullchain.pem /etc/ainguard/certs/privkey.pem
  run_priv chmod 644 /etc/ainguard/certs/fullchain.pem
  run_priv chmod 600 /etc/ainguard/certs/privkey.pem

  set_env_raw "APP_ENV" "production" "$ENV_FILE"
  set_env_raw "COOKIE_SECURE" "true" "$ENV_FILE"
  set_env_raw "NGINX_BIND_ADDR" "127.0.0.1" "$ENV_FILE"
  set_env_raw "CORS_ORIGINS" "[\"https://${cd}\"]" "$ENV_FILE"
  set_env_raw "NGINX_CERTS_DIR" "/etc/ainguard/certs" "$ENV_FILE"
  set_env_raw "CERTBOT_WEBROOT_DIR" "/var/www/certbot" "$ENV_FILE"

  ensure_repo_permissions
  info "Starting production HTTPS stack for $cd ..."
  run_compose -f docker-compose.yml -f docker-compose.prod.yml up -d || return 1
  ACCESS="https://${cd}"
  check_panel_health "https://127.0.0.1/api/v1/health"
  ok "SSL enabled and verified for https://${cd}"
  return 0
}

do_cert_settings() {
  ensure_docker_and_compose
  printf '\n%s--- SSL / Certbot ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) New certificate\n  2) Renew existing certificates\n  3) Reissue / Change domain\n  4) Back\n'
  read -r -p "Select [1-4]: " cc || return
  case "$cc" in
    1)
      read -r -p "Domain: " cd || return
      cd="${cd#https://}"; cd="${cd#http://}"; cd="${cd%%/*}"; cd="${cd//[[:space:]]/}"
      [[ -z "$cd" ]] && return
      stage_certs_and_enable_prod "$cd"
      ;;
    2)
      run_priv certbot renew --quiet || warn "Certbot renew reported warnings."
      for live_dir in $(run_priv find /etc/letsencrypt/live -mindepth 1 -maxdepth 1 -type d 2>/dev/null || true); do
        if run_priv test -f "$live_dir/fullchain.pem" && run_priv test -f "$live_dir/privkey.pem"; then
          run_priv cp -L "$live_dir/fullchain.pem" /etc/ainguard/certs/fullchain.pem
          run_priv cp -L "$live_dir/privkey.pem" /etc/ainguard/certs/privkey.pem
          run_priv chown 101:101 /etc/ainguard/certs/fullchain.pem /etc/ainguard/certs/privkey.pem
          run_priv chmod 644 /etc/ainguard/certs/fullchain.pem
          run_priv chmod 600 /etc/ainguard/certs/privkey.pem
          break
        fi
      done
      run_compose -f docker-compose.yml -f docker-compose.prod.yml restart nginx 2>/dev/null || true
      ok "Certificates renewed and reloaded."
      ;;
    3)
      read -r -p "New domain: " nd || return
      nd="${nd#https://}"; nd="${nd#http://}"; nd="${nd%%/*}"; nd="${nd//[[:space:]]/}"
      [[ -z "$nd" ]] && return
      stage_certs_and_enable_prod "$nd" "--force-renewal"
      ;;
    4) return ;;
    *) warn "Invalid selection." ;;
  esac
}

# ---------------------------------------------------------
# Update Existing Panel (non-destructive: preserves DB volumes)
# ---------------------------------------------------------
do_update_panel() {
  ensure_docker_and_compose
  if [[ ! -f "$ENV_FILE" ]]; then
    warn "No existing .env found in $PROJECT_DIR. Run option 1 (Install Fresh Panel) first."
    return 1
  fi
  if [[ "${AINGUARD_POST_PULL:-0}" != "1" ]]; then
    local prev_head new_head
    prev_head="$(git rev-parse HEAD 2>/dev/null || echo none)"
    info "Pulling latest updates from repository..."
    # Sync tracked files cleanly while leaving gitignored .env completely untouched
    if git fetch origin main >/dev/null 2>&1 && git reset --hard origin/main >/dev/null 2>&1; then
      new_head="$(git rev-parse HEAD 2>/dev/null || echo none)"
      ok "Repository updated to $(git rev-parse --short HEAD 2>/dev/null || echo latest)."
      if [[ "$prev_head" != "$new_head" && -f "${PROJECT_DIR}/scripts/install.sh" ]]; then
        AINGUARD_POST_PULL=1 exec bash "${PROJECT_DIR}/scripts/install.sh" --resume-update
      fi
    else
      warn "git fetch/reset skipped; rebuilding local checkout."
    fi
  fi

  # Sync default 30-day TimescaleDB metric retention in .env if previously set to 10
  local cur_ret
  cur_ret="$(get_env_unquoted "METRICS_RETENTION_DAYS" "$ENV_FILE")"
  if [[ -z "$cur_ret" || "$cur_ret" == "10" ]]; then
    set_env_raw "METRICS_RETENTION_DAYS" "30" "$ENV_FILE"
  fi

  do_build
  if is_prod_ssl_configured; then
    check_panel_health "https://127.0.0.1/api/v1/health"
  else
    check_panel_health "http://127.0.0.1:8080/api/v1/health"
  fi

  # Upgrade local monitoring agent package & systemd resource limits in-place if active on this server
  if command -v systemctl >/dev/null 2>&1 && systemctl is-active --quiet ainguard-agent.service 2>/dev/null; then
    if [[ -x "/opt/ainguard-agent/venv/bin/pip" ]]; then
      info "Updating local ainguard-agent package & systemd unit..."
      if [[ -f "${PROJECT_DIR}/agent/systemd/ainguard-agent.service" ]]; then
        run_priv install -m 0644 "${PROJECT_DIR}/agent/systemd/ainguard-agent.service" /etc/systemd/system/ainguard-agent.service
        run_priv systemctl daemon-reload 2>/dev/null || true
      fi
      run_priv /opt/ainguard-agent/venv/bin/pip install --quiet --upgrade --force-reinstall --no-deps "${PROJECT_DIR}/agent" && \
      run_priv systemctl restart ainguard-agent.service && \
      ok "Local monitoring agent updated and restarted."
    fi
  fi

  ADMIN_USER="$(get_env_unquoted "ADMIN_USERNAME" "$ENV_FILE")"
  local cors
  cors="$(get_env_unquoted "CORS_ORIGINS" "$ENV_FILE")"
  if [[ "$cors" =~ https://([^\"_]+) ]]; then
    ACCESS="https://${BASH_REMATCH[1]}"
  fi
  print_summary
}

# ---------------------------------------------------------
# Auto-register node on local Panel API & install ainguard-agent
# ---------------------------------------------------------
detect_default_slug() {
  local raw_host="vpn-node-01"
  if command -v hostname >/dev/null 2>&1; then
    raw_host="$(hostname -s 2>/dev/null || hostname 2>/dev/null || printf 'vpn-node-01')"
  fi
  local slug
  slug="$(printf '%s' "node-${raw_host}" | tr 'A-Z' 'a-z' | tr -cs 'a-z0-9-' '-')"
  slug="${slug#-}"
  slug="${slug%-}"
  [[ ${#slug} -lt 3 ]] && slug="node-local-01"
  printf '%s' "${slug:0:64}"
}

detect_local_ip() {
  local ip_cand=""
  if command -v ip >/dev/null 2>&1; then
    ip_cand="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="src"){print $(i+1); exit}}' || true)"
  fi
  if [[ -z "$ip_cand" ]] && command -v hostname >/dev/null 2>&1; then
    ip_cand="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
  fi
  printf '%s' "${ip_cand:-127.0.0.1}"
}

auto_register_node_via_panel_api() {
  local api_base="$1"
  local origin_hdr="$2"
  local admin_u="$3"
  local admin_p="$4"
  local node_slug="$5"
  local node_ip="$6"
  local vpn_stack="$7"
  local services_csv="$8"

  API_BASE="$api_base" \
  ORIGIN_HDR="$origin_hdr" \
  ADMIN_U="$admin_u" \
  ADMIN_P="$admin_p" \
  NODE_SLUG="$node_slug" \
  NODE_IP="$node_ip" \
  VPN_STACK="$vpn_stack" \
  SERVICES_CSV="$services_csv" \
  python3 - <<'PY'
import http.cookiejar
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

api_base = os.environ["API_BASE"].rstrip("/")
origin_hdr = os.environ["ORIGIN_HDR"].rstrip("/")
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

def req_json(method: str, path: str, body=None, extra_headers=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json", "Origin": origin_hdr}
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
    csrf = login_data["csrf_token"]
    csrf_hdr = {"X-CSRF-Token": csrf}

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
        raise RuntimeError(f"Slug {slug} reported 409 but was not found in server list")
except Exception as exc:
    sys.stderr.write(f"Auto-registration error: {exc}\n")
    sys.exit(1)
PY
}

do_install_agent() {
  local has_local_panel=0
  if [[ -f "$ENV_FILE" && -n "$(get_env_unquoted "POSTGRES_PASSWORD" "$ENV_FILE")" ]]; then
    has_local_panel=1
  fi

  local default_be="${ACCESS:-$(get_env_unquoted "AINGUARD_BACKEND_URL" "$ENV_FILE")}"
  if [[ -z "$default_be" && "$has_local_panel" == "1" ]]; then
    if is_prod_ssl_configured; then
      local cors_val
      cors_val="$(get_env_unquoted "CORS_ORIGINS" "$ENV_FILE")"
      if [[ "$cors_val" =~ https://([^\"_]+) ]]; then
        default_be="https://${BASH_REMATCH[1]}"
      else
        default_be="https://127.0.0.1"
      fi
    else
      default_be="http://127.0.0.1:8080"
    fi
  fi

  local default_slug default_ip default_vpn="linux" default_services="ssh"
  default_slug="$(detect_default_slug)"
  default_ip="$(detect_local_ip)"
  if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files xray.service 2>/dev/null | grep -q 'xray\.service'; then
    default_vpn="pasarguard"
    default_services="xray,nginx"
  fi

  local BE="" NSLUG="" NIP="" NVPN="" NSVCS="" SID="" TOK=""

  if [[ "${AINGUARD_NONINTERACTIVE_STDIN:-0}" == "1" && -n "${AINGUARD_BACKEND_URL:-}" && -n "${AINGUARD_SERVER_ID:-}" && -n "${AINGUARD_AGENT_TOKEN:-}" ]]; then
    BE="$AINGUARD_BACKEND_URL"
    SID="$AINGUARD_SERVER_ID"
    TOK="$AINGUARD_AGENT_TOKEN"
    NSLUG="${AINGUARD_NODE_SLUG:-$default_slug}"
    NIP="${AINGUARD_NODE_IP:-$default_ip}"
    NVPN="${AINGUARD_VPN_TYPE:-$default_vpn}"
    NSVCS="${AINGUARD_ALLOWED_SERVICES:-$default_services}"
  else
    printf '\n%s--- Monitoring Agent (Node) Setup ---%s\n' "$C_BOLD" "$C_RESET"
    while true; do
      if [[ -n "$default_be" ]]; then
        read -r -p "Main Panel URL [$default_be]: " BE || return
        BE="${BE:-$default_be}"
      else
        read -r -p "Main Panel URL (e.g. https://panel.example.com): " BE || return
      fi
      BE="${BE#"${BE%%[![:space:]]*}"}"
      BE="${BE%"${BE##*[![:space:]]}"}"
      BE="${BE%/}"
      if [[ "$BE" =~ ^https?://[^[:space:]]+$ ]]; then
        break
      fi
      warn "Enter a valid Main Panel URL starting with https:// or http://"
    done

    while true; do
      read -r -p "Node Slug [$default_slug]: " NSLUG || return
      NSLUG="$(printf '%s' "${NSLUG:-$default_slug}" | tr 'A-Z' 'a-z')"
      if [[ "$NSLUG" =~ ^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$ ]]; then
        break
      fi
      warn "Slug must be 3-64 chars (lowercase letters, digits, hyphens)."
    done

    read -r -p "Node IP / FQDN [$default_ip]: " NIP || return
    NIP="${NIP:-$default_ip}"

    while true; do
      read -r -p "Node Stack (pasarguard/xray/wireguard/openvpn/linux) [$default_vpn]: " NVPN || return
      NVPN="$(printf '%s' "${NVPN:-$default_vpn}" | tr 'A-Z' 'a-z')"
      case "$NVPN" in
        pasarguard|xray) default_services="xray,nginx"; break ;;
        wireguard)       default_services="wg-quick@wg0"; break ;;
        openvpn)         default_services="openvpn"; break ;;
        linux)           default_services="ssh"; break ;;
        *) warn "Choose one of: pasarguard, xray, wireguard, openvpn, linux." ;;
      esac
    done

    read -r -p "Allowlisted systemd services [$default_services]: " NSVCS || return
    NSVCS="${NSVCS:-$default_services}"
    NSVCS="${NSVCS//[[:space:]]/}"

    read -r -p "Server UUID (leave blank to auto-register on Panel): " SID || return
    SID="${SID//[[:space:]]/}"
    if [[ -n "$SID" ]]; then
      read -r -s -p "Agent Token (agk_... from Panel): " TOK || { printf '\n'; return; }
      printf '\n'
    fi
  fi

  # Auto-register against Panel API (local or remote) when UUID/Token not manually supplied
  if [[ -z "$SID" || -z "$TOK" ]]; then
    local admin_u="" admin_p="" target_api="" origin_hdr="$BE" reg_out=""
    if (( has_local_panel == 1 )); then
      admin_u="${ADMIN_USER:-$(get_env_unquoted "ADMIN_USERNAME" "$ENV_FILE")}"
      admin_p="${ADMIN_PASS:-$(get_env_unquoted "ADMIN_PASSWORD" "$ENV_FILE")}"
      if is_prod_ssl_configured; then
        target_api="https://127.0.0.1"
      else
        target_api="http://127.0.0.1:8080"
      fi
    else
      target_api="$BE"
    fi

    if [[ -z "$admin_u" || -z "$admin_p" ]]; then
      printf '\n%s--- Main Panel Admin Login (for automatic node registration) ---%s\n' "$C_BOLD" "$C_RESET"
      read -r -p "Main Panel Admin Username: " admin_u || return
      read -r -s -p "Main Panel Admin Password: " admin_p || { printf '\n'; return; }
      printf '\n'
    fi

    if ! command -v python3 >/dev/null 2>&1; then
      info "Installing python3 for Panel API auto-registration..."
      install_pkg python3 || die "python3 is required."
    fi

    info "Auto-registering node '$NSLUG' on Panel API ($BE)..."
    if reg_out="$(auto_register_node_via_panel_api "$target_api" "$origin_hdr" "$admin_u" "$admin_p" "$NSLUG" "$NIP" "$NVPN" "$NSVCS")"; then
      SID="${reg_out%%|*}"
      TOK="${reg_out#*|}"
      ok "Node '$NSLUG' provisioned in Panel (Server ID: $SID)."
    else
      warn "Auto-registration against Panel failed. Register the node in the Panel UI and re-run option 4 with UUID & Token."
      return 1
    fi
  fi

  set_env_raw "AINGUARD_BACKEND_URL"      "$(format_env_single_quoted "$BE")" "$ENV_FILE"
  set_env_raw "AINGUARD_SERVER_ID"        "$(format_env_single_quoted "$SID")" "$ENV_FILE"
  set_env_raw "AINGUARD_AGENT_TOKEN"      "$(format_env_single_quoted "$TOK")" "$ENV_FILE"
  set_env_raw "AINGUARD_NODE_SLUG"        "$(format_env_single_quoted "$NSLUG")" "$ENV_FILE"
  set_env_raw "AINGUARD_NODE_IP"          "$(format_env_single_quoted "$NIP")" "$ENV_FILE"
  set_env_raw "AINGUARD_VPN_TYPE"         "$(format_env_single_quoted "$NVPN")" "$ENV_FILE"
  set_env_raw "AINGUARD_ALLOWED_SERVICES" "$(format_env_single_quoted "$NSVCS")" "$ENV_FILE"
  set_env_raw "AINGUARD_INTERVAL_SEC"     "'10'" "$ENV_FILE"

  info "Provisioning unprivileged ainguard-agent service..."
  if run_priv bash "${PROJECT_DIR}/scripts/install-node.sh" --provision-from-env; then
    ok "Monitoring agent active and streaming to $BE (Server ID: $SID)."
  else
    warn "Agent installation encountered warnings. Check: sudo journalctl -u ainguard-agent -n 30"
  fi
}

# ---------------------------------------------------------
# Fresh install flow
# ---------------------------------------------------------
do_fresh_install() {
  ensure_docker_and_compose
  clean_previous
  prompt_domain_or_ip
  prompt_admin
  setup_env
  do_build
  check_panel_health "http://127.0.0.1:8080/api/v1/health"

  if $USE_SSL; then
    printf '\n%s--- SSL Certificate (Let'\''s Encrypt) ---%s\n' "$C_BOLD" "$C_RESET"
    read -r -p "Install SSL for ${DOMAIN} now? [Y/n]: " ws || ws="y"
    ws="${ws:-y}"
    if [[ "$ws" =~ ^[Yy]$ ]]; then
      stage_certs_and_enable_prod "$DOMAIN" || warn "Continuing on HTTP; you can retry SSL anytime via menu option 3."
    fi
  else
    printf '\n%s--- SSL Certificate ---%s\n' "$C_BOLD" "$C_RESET"
    read -r -p "Install SSL with a domain now? [y/N]: " ws || ws="n"
    if [[ "$ws" =~ ^[Yy]$ ]]; then
      read -r -p "Domain: " cd || cd=""
      cd="${cd#https://}"; cd="${cd#http://}"; cd="${cd%%/*}"; cd="${cd//[[:space:]]/}"
      [[ -n "$cd" ]] && stage_certs_and_enable_prod "$cd"
    fi
  fi

  printf '\n%s--- Monitoring Agent (Node) on this server ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install local agent on this server? [y/N]: " wa || wa="n"
  if [[ "$wa" =~ ^[Yy]$ ]]; then
    do_install_agent
  fi

  print_summary
}

print_summary() {
  printf '\n%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '%s✅ AI Network Guardian is Ready!%s\n' "$C_BOLD" "$C_RESET"
  printf '%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '  🌐 Panel URL : %s\n' "${ACCESS:-http://127.0.0.1:8080}"
  printf '  👤 Admin     : %s\n' "${ADMIN_USER:-$(get_env_unquoted "ADMIN_USERNAME" "$ENV_FILE")}"
  printf '  🔐 Env File  : %s (mode 0600)\n' "$ENV_FILE"
  printf '\n  Logs: cd "%s" && docker compose logs -f\n\n' "$PROJECT_DIR"
}

# ---------------------------------------------------------
# Complete Uninstaller (Panel, Agent, Volumes, Images & Dependencies)
# ---------------------------------------------------------
uninstall_agent_local() {
  if [[ -f "${PROJECT_DIR}/scripts/install-node.sh" ]]; then
    run_priv bash "${PROJECT_DIR}/scripts/install-node.sh" --uninstall
  else
    run_priv systemctl stop ainguard-agent.service 2>/dev/null || true
    run_priv systemctl disable ainguard-agent.service 2>/dev/null || true
    run_priv rm -f /etc/systemd/system/ainguard-agent.service
    run_priv systemctl daemon-reload 2>/dev/null || true
    run_priv rm -rf /opt/ainguard-agent /etc/ainguard/agent.env
    run_priv userdel ainguard-agent 2>/dev/null || true
    ok "Monitoring agent removed."
  fi
}

uninstall_panel_stack() {
  if command -v docker >/dev/null 2>&1; then
    if docker info >/dev/null 2>&1; then DOCKER_USE_SUDO=0
    elif run_priv docker info >/dev/null 2>&1; then DOCKER_USE_SUDO=1
    fi
    info "Stopping and removing AI Network Guardian containers, networks & database volumes..."
    run_compose -f docker-compose.yml -f docker-compose.prod.yml down -v --remove-orphans 2>/dev/null || \
      run_compose down -v --remove-orphans 2>/dev/null || true
    run_docker rm -f ainguard-migrate ainguard-backend ainguard-frontend ainguard-nginx ainguard-timescaledb ainguard-redis 2>/dev/null || true

    info "Removing AI Network Guardian Docker images & build cache..."
    run_docker rmi -f ainguard-backend:local ainguard-frontend:local \
      timescale/timescaledb:latest-pg16 redis:7-alpine nginxinc/nginx-unprivileged:1.27-alpine \
      node:22-alpine python:3.12-slim 2>/dev/null || true
    run_docker builder prune -f >/dev/null 2>&1 || true
  fi

  run_priv rm -rf /etc/ainguard/certs
  run_priv rmdir /etc/ainguard 2>/dev/null || true
  rm -f "$ENV_FILE"
  ok "Panel containers, volumes, images, and staged SSL certs removed."
}

do_complete_uninstall() {
  printf '\n%s%s--- Complete Uninstall & Dependency Cleanup ---%s\n' "$C_BOLD" "$C_RED" "$C_RESET"
  printf '  1) Remove Monitoring Agent (Node) only (service, /opt/ainguard-agent, user & agent.env)\n'
  printf '  2) Remove Main Panel only (containers, DB volumes, Docker images & /etc/ainguard/certs)\n'
  printf '  3) FULL WIPE: Remove EVERYTHING (Panel + Agent + Volumes + Images + Project Directory + optional host packages)\n'
  printf '  4) Back\n\n'
  read -r -p "Select [1-4]: " uc || return

  case "$uc" in
    1)
      read -r -p "Confirm removing Monitoring Agent from this server? [y/N]: " c1 || return
      [[ "$c1" =~ ^[Yy]$ ]] || { info "Cancelled."; return; }
      uninstall_agent_local
      ;;
    2)
      read -r -p "WARNING: This permanently deletes Panel containers and ALL database metrics! Continue? [y/N]: " c2 || return
      [[ "$c2" =~ ^[Yy]$ ]] || { info "Cancelled."; return; }
      uninstall_panel_stack
      ;;
    3)
      printf '%sWARNING: This will permanently remove ALL AI Network Guardian services, database data, agent files, and %s!%s\n' "$C_RED" "$PROJECT_DIR" "$C_RESET"
      read -r -p "Type 'yes' to confirm FULL WIPE: " c3 || return
      if [[ "$c3" != "yes" ]]; then
        info "Full wipe cancelled."
        return
      fi
      uninstall_agent_local
      uninstall_panel_stack
      run_priv rm -rf /etc/ainguard

      read -r -p "Also uninstall host Docker & Certbot packages (ONLY if no other apps use Docker)? [y/N]: " rm_pkgs || rm_pkgs="n"
      if [[ "$rm_pkgs" =~ ^[Yy]$ ]]; then
        info "Removing Certbot and Docker packages..."
        case "$PKG_MGR" in
          apt)
            run_priv env DEBIAN_FRONTEND=noninteractive apt-get purge -y -qq \
              certbot python3-certbot-nginx docker-ce docker-ce-cli containerd.io \
              docker-buildx-plugin docker-compose-plugin docker-compose-v2 docker.io >/dev/null 2>&1 || true
            run_priv env DEBIAN_FRONTEND=noninteractive apt-get autoremove -y -qq >/dev/null 2>&1 || true
            run_priv rm -f /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.gpg /usr/local/lib/docker/cli-plugins/docker-compose
            ;;
          dnf|yum)
            run_priv "$PKG_MGR" remove -y -q certbot python3-certbot-nginx docker docker-ce docker-ce-cli containerd.io docker-compose-plugin >/dev/null 2>&1 || true
            run_priv rm -f /usr/local/lib/docker/cli-plugins/docker-compose
            ;;
        esac
        ok "Host Docker & Certbot packages removed."
      fi

      local target_dir="$PROJECT_DIR"
      cd / || true
      rm -rf "$target_dir"
      ok "Project directory ${target_dir} deleted. AI Network Guardian has been completely removed!"
      exit 0
      ;;
    4) return ;;
    *) warn "Invalid selection." ;;
  esac
}

# ---------------------------------------------------------
# Main Menu
# ---------------------------------------------------------
main_menu() {
  while true; do
    if [[ -t 1 ]]; then clear; fi
    printf '\n%s%s=================================================================%s\n' "$C_BOLD" "$C_CYAN" "$C_RESET"
    printf '%s        AI Network Guardian — Interactive Manager%s\n' "$C_BOLD" "$C_RESET"
    printf '%s=================================================================%s\n\n' "$C_CYAN" "$C_RESET"
    printf '  %s1.%s Install Fresh Panel\n' "$C_BOLD" "$C_RESET"
    printf '  %s2.%s Update Existing Panel\n' "$C_BOLD" "$C_RESET"
    printf '  %s3.%s Certificate Settings (SSL / Certbot)\n' "$C_BOLD" "$C_RESET"
    printf '  %s4.%s Install Monitoring Agent (Node)\n' "$C_BOLD" "$C_RESET"
    printf '  %s5.%s Complete Uninstall (Remove Panel, Agent & Dependencies)\n' "$C_RED" "$C_RESET"
    printf '  %s6.%s Exit\n\n' "$C_BOLD" "$C_RESET"
    read -r -p "Select option [1-6]: " choice || exit 0

    case "$choice" in
      1) do_fresh_install ;;
      2) do_update_panel ;;
      3) do_cert_settings ;;
      4) do_install_agent ;;
      5) do_complete_uninstall ;;
      6) printf '\n%sGoodbye!%s\n' "$C_GREEN" "$C_RESET"; exit 0 ;;
      *) warn "Invalid option."; sleep 1; continue ;;
    esac
    printf '\n%sPress Enter to return to menu...%s\n' "$C_CYAN" "$C_RESET"
    read -r _ || exit 0
  done
}

if [[ "${1:-}" == "--resume-update" ]]; then
  do_update_panel
  printf '\n%sPress Enter to return to menu...%s\n' "$C_CYAN" "$C_RESET"
  read -r _ || exit 0
fi

main_menu
