#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — Interactive Installer & Manager
# Usage: curl -fsSL ... -o install.sh && bash install.sh
# ==============================================================================

umask 077
export LC_ALL=C

REPO_URL="https://github.com/bitbyali/AI-Network-Guardian.git"
CLONE_DIR="${AINGUARD_INSTALL_DIR:-ai-network-guardian}"

C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_CYAN=$'\033[36m'; C_GREEN=$'\033[32m'; C_YELLOW=$'\033[33m'; C_RED=$'\033[31m'
info()  { printf '%s[INFO]%s  %s\n' "$C_CYAN" "$C_RESET" "$*"; }
ok()    { printf '%s[OK]%s    %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s  %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

generate_secret() { python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32; }

# ---------------------------------------------------------
# Detect package manager
# ---------------------------------------------------------
detect_pkg() {
  if command -v apt-get >/dev/null 2>&1; then PKG_MGR="apt"
  elif command -v yum >/dev/null 2>&1; then PKG_MGR="yum"
  elif command -v dnf >/dev/null 2>&1; then PKG_MGR="dnf"
  elif command -v pacman >/dev/null 2>&1; then PKG_MGR="pacman"
  else die "No supported package manager."; fi
}

install_pkg() {
  case "$PKG_MGR" in
    apt)  DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$1" >/dev/null 2>&1 ;;
    yum)  yum install -y -q "$1" >/dev/null 2>&1 ;;
    dnf)  dnf install -y -q "$1" >/dev/null 2>&1 ;;
    pacman) pacman -S --noconfirm "$1" >/dev/null 2>&1 ;;
  esac
}

detect_pkg

# ---------------------------------------------------------
# Ensure dependencies
# ---------------------------------------------------------
if ! command -v git >/dev/null 2>&1; then info "Installing git..."; install_pkg git || die "git install failed."; ok "git installed."; fi
if ! command -v docker >/dev/null 2>&1; then info "Installing Docker..."; case "$PKG_MGR" in apt) DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ca-certificates curl gnupg lsb-release >/dev/null 2>&1; install -m 0755 -d /etc/apt/keyrings; curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg; echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null; DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin >/dev/null 2>&1;; *) $PKG_MGR install -y -q docker >/dev/null 2>&1 || die "docker install failed.";; esac; systemctl enable --now docker 2>/dev/null || true; ok "Docker installed."; fi
docker info >/dev/null 2>&1 || die "Docker daemon not running."
if ! docker compose version >/dev/null 2>&1; then info "Installing Docker Compose..."; case "$PKG_MGR" in apt) DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker-compose-plugin >/dev/null 2>&1 || die "compose install failed.";; *) $PKG_MGR install -y -q docker-compose-plugin >/dev/null 2>&1 || die "compose install failed.";; esac; ok "Docker Compose installed."; fi
ok "Docker and Compose ready."

# ---------------------------------------------------------
# Resolve project directory (ABSOLUTE PATH)
# ---------------------------------------------------------
if [[ -f "./docker-compose.yml" ]]; then
  PROJECT_DIR="$(pwd)"
elif [[ -d "$CLONE_DIR" && -f "$CLONE_DIR/docker-compose.yml" ]]; then
  PROJECT_DIR="$(cd "$CLONE_DIR" && pwd)"
else
  info "Cloning repository..."
  git clone "$REPO_URL" "$CLONE_DIR" 2>&1 || die "git clone failed."
  PROJECT_DIR="$(cd "$CLONE_DIR" && pwd)"
fi
cd "$PROJECT_DIR" || die "cannot enter $PROJECT_DIR"
ENV_FILE="${PROJECT_DIR}/.env"

# ---------------------------------------------------------
# Main Menu
# ---------------------------------------------------------
main_menu() {
  while true; do
    clear
    printf '\n%s%s=================================================================%s\n' "$C_BOLD" "$C_CYAN" "$C_RESET"
    printf '%s        AI Network Guardian — Interactive Manager%s\n' "$C_BOLD" "$C_RESET"
    printf '%s=================================================================%s\n\n' "$C_CYAN" "$C_RESET"
    printf '  %s1.%s Install Fresh Panel\n' "$C_BOLD" "$C_RESET"
    printf '  %s2.%s Update Existing Panel\n' "$C_BOLD" "$C_RESET"
    printf '  %s3.%s Certificate Settings (SSL / Certbot)\n' "$C_BOLD" "$C_RESET"
    printf '  %s4.%s Install Monitoring Agent (Node)\n' "$C_BOLD" "$C_RESET"
    printf '  %s5.%s Exit\n\n' "$C_BOLD" "$C_RESET"
    read -r -p "Select option [1-5]: " choice || die "Input aborted."

    case "$choice" in
      1) do_fresh_install ;;
      2) clean_previous; do_build_and_run; print_summary ;;
      3) do_cert_settings ;;
      4) do_install_agent ;;
      5) printf '\n%sGoodbye!%s\n' "$C_GREEN" "$C_RESET"; exit 0 ;;
      *) warn "Invalid option."; sleep 1 ;;
    esac
    printf '\n%sPress Enter to return to menu...%s\n' "$C_CYAN" "$C_RESET"
    read -r _
  done
}

# ---------------------------------------------------------
# Clean previous
# ---------------------------------------------------------
clean_previous() {
  if [[ -f ".env" ]] || docker image inspect ainguard-backend:local >/dev/null 2>&1; then
    warn "Cleaning previous installation..."
    docker compose down -v --remove-orphans 2>/dev/null || true
    docker rm -f ainguard-migrate ainguard-backend ainguard-frontend ainguard-nginx ainguard-timescaledb ainguard-redis 2>/dev/null || true
    ok "Cleaned."
  fi
}

# ---------------------------------------------------------
# Prompts
# ---------------------------------------------------------
prompt_domain_or_ip() {
  printf '\n%s--- Access Method ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) Domain (e.g. example.domain.com)\n'
  printf '  2) IP only (e.g. 199.99.99.9)\n'
  read -r -p "Select [1-2]: " net
  case "$net" in
    1) read -r -p "Domain: " DOMAIN; ACCESS="https://$DOMAIN"; USE_SSL=true ;;
    2) read -r -p "IP: " IP; ACCESS="http://$IP:8080"; USE_SSL=false ;;
    *) die "Invalid selection." ;;
  esac
  if [[ -z "${DOMAIN:-}" && -z "${IP:-}" ]]; then die "Empty target."; fi
}

prompt_admin() {
  printf '\n%s--- Admin Account ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Username (3-64): " ADMIN_USER
  read -r -s -p "Password (8-128): " ADMIN_PASS; printf '\n'
  read -r -s -p "Confirm: " ADMIN_CONF; printf '\n'
  [[ "$ADMIN_PASS" != "$ADMIN_CONF" ]] && die "Passwords mismatch."
  [[ ${#ADMIN_PASS} -lt 8 || ${#ADMIN_PASS} -gt 128 ]] && die "Bad password length."
}

setup_env() {
  cp .env.example "$ENV_FILE" 2>/dev/null || true
  chmod 600 "$ENV_FILE"
  sed -i "s/^ADMIN_USERNAME=.*/ADMIN_USERNAME='${ADMIN_USER}'/" "$ENV_FILE"
  sed -i "s/^ADMIN_PASSWORD=.*/ADMIN_PASSWORD='${ADMIN_PASS}'/" "$ENV_FILE"

  gen_placeholder() {
    local k="$1" p="$2" f="$3"
    if grep -q "$p" "$f" 2>/dev/null; then
      local v; v="$(generate_secret)"
      sed -i "s/^${k}=.*/${k}=${v}/" "$f"; ok "$k generated."
    fi
  }
  gen_placeholder POSTGRES_PASSWORD "CHANGE_ME_STRONG_DB_PASSWORD" "$ENV_FILE"
  gen_placeholder REDIS_PASSWORD "CHANGE_ME_STRONG_REDIS_PASSWORD" "$ENV_FILE"
  gen_placeholder JWT_SECRET_KEY "0123456789abcdef" "$ENV_FILE"
  gen_placeholder AGENT_KEY_PEPPER "fedcba9876543210" "$ENV_FILE"

  sed -i "s#postgresql+asyncpg://ainguard:CHANGE_ME_STRONG_DB_PASSWORD@127.0.0.1:5432/ainguard#postgresql+asyncpg://ainguard:$(grep '^POSTGRES_PASSWORD=' "$ENV_FILE" | cut -d= -f2-)@127.0.0.1:5432/ainguard#" "$ENV_FILE" 2>/dev/null || true
  sed -i "s#redis://:CHANGE_ME_STRONG_REDIS_PASSWORD@127.0.0.1:6379/0#redis://:$(grep '^REDIS_PASSWORD=' "$ENV_FILE" | cut -d= -f2-)@127.0.0.1:6379/0#" "$ENV_FILE" 2>/dev/null || true

  if $USE_SSL; then
    sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"
    sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
    sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${DOMAIN}\"]#" "$ENV_FILE"
    sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
  else
    sed -i "s/^APP_ENV=.*/APP_ENV=development/" "$ENV_FILE"
    sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=false/" "$ENV_FILE"
    sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"http://${IP}:8080\",\"http://127.0.0.1:8080\"]#" "$ENV_FILE"
  fi
  ok ".env configured at $ENV_FILE"
}

do_build() {
  info "Building stack..."
  docker compose up -d --build
  local ms; ms=$(docker inspect -f '{{.State.ExitCode}}' ainguard-migrate 2>/dev/null || echo unknown)
  [[ "$ms" == "0" ]] && ok "Migration OK." || warn "Migration exited: $ms"
}

check_panel_health() {
  local tries=0
  while [[ $tries -lt 30 ]]; do
    if curl -sf "http://127.0.0.1:8080/api/v1/health" >/dev/null 2>&1; then
      ok "Panel backend is responding."
      return 0
    fi
    tries=$((tries + 1))
    sleep 2
  done
  warn "Panel backend not responding yet via nginx:8080. Check: docker compose logs backend nginx"
  return 1
}

do_certs() {
  printf '\n%s--- SSL / Certbot ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) New certificate\n  2) Renew\n  3) Reissue / Change domain\n  4) Back\n'
  read -r -p "Select [1-4]: " cc
  case "$cc" in
    1)
      read -r -p "Domain: " cd
      [[ -z "$cd" ]] && return
      if ! command -v certbot >/dev/null 2>&1; then install_pkg certbot || warn "certbot failed."; install_pkg python3-certbot-nginx 2>/dev/null || true; fi
      if command -v certbot >/dev/null 2>&1; then
        if certbot certonly --nginx -d "$cd" --non-interactive --agree-tos --email "admin@$cd" 2>/dev/null || \
           certbot certonly --standalone -d "$cd" --non-interactive --agree-tos --email "admin@$cd" 2>/dev/null; then
          mkdir -p /etc/ainguard/certs
          cp "/etc/letsencrypt/live/$cd/fullchain.pem" /etc/ainguard/certs/fullchain.pem
          cp "/etc/letsencrypt/live/$cd/privkey.pem" /etc/ainguard/certs/privkey.pem
          chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
          sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"; sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
          sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${cd}\"]#" "$ENV_FILE"; sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
          docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
          ok "SSL for $cd."
        else
          # Check if cert already exists (renewal not due)
          if [[ -f "/etc/letsencrypt/live/$cd/fullchain.pem" ]]; then
            ok "Certificate already exists for $cd."
            mkdir -p /etc/ainguard/certs
            cp "/etc/letsencrypt/live/$cd/fullchain.pem" /etc/ainguard/certs/fullchain.pem
            cp "/etc/letsencrypt/live/$cd/privkey.pem" /etc/ainguard/certs/privkey.pem
            chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
            sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"; sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
            sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${cd}\"]#" "$ENV_FILE"; sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
            docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
            ok "SSL configured from existing cert for $cd."
          else
            warn "Certbot failed. Check DNS A record."
          fi
        fi
      fi
      ;;
    2) certbot renew --quiet 2>/dev/null || warn "renew warnings."; docker compose -f docker-compose.yml -f docker-compose.prod.yml restart nginx 2>/dev/null || true; ok "Renewed." ;;
    3)
      read -r -p "New domain: " nd; [[ -z "$nd" ]] && return
      certbot certonly --nginx -d "$nd" --non-interactive --agree-tos --force-renewal --email "admin@$nd" 2>/dev/null || certbot certonly --standalone -d "$nd" --non-interactive --agree-tos --force-renewal --email "admin@$nd" 2>/dev/null || warn "Reissue failed."
      cp "/etc/letsencrypt/live/$nd/fullchain.pem" /etc/ainguard/certs/fullchain.pem; cp "/etc/letsencrypt/live/$nd/privkey.pem" /etc/ainguard/certs/privkey.pem
      chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
      sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${nd}\"]#" "$ENV_FILE"; docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
      ok "Reissued $nd."
      ;;
    4) return ;;
  esac
}

# ---------------------------------------------------------
# Agent installer (supports non-interactive via env vars)
# ---------------------------------------------------------
do_install_agent() {
  if [[ "${AINGUARD_NONINTERACTIVE_STDIN:-0}" == "1" ]]; then
    : "${AINGUARD_BACKEND_URL:?AINGUARD_BACKEND_URL is required for non-interactive agent install}"
    : "${AINGUARD_SERVER_ID:?AINGUARD_SERVER_ID is required for non-interactive agent install}"
    : "${AINGUARD_AGENT_TOKEN:?AINGUARD_AGENT_TOKEN is required for non-interactive agent install}"
    BE="$AINGUARD_BACKEND_URL"
    SID="$AINGUARD_SERVER_ID"
    TOK="$AINGUARD_AGENT_TOKEN"
    info "Non-interactive agent install: $BE / $SID"
  else
    printf '\n%s--- Monitoring Agent ---%s\n' "$C_BOLD" "$C_RESET"
    read -r -p "Backend URL: " BE || return
    read -r -p "Server ID [node-local-01]: " SID; SID="${SID:-node-local-01}"
    read -r -s -p "Agent Token (blank=generate): " TOK; printf '\n'
    [[ -z "$TOK" ]] && TOK="agk_$(generate_secret)"
  fi

  sed -i "s#^AINGUARD_BACKEND_URL=.*#AINGUARD_BACKEND_URL=${BE}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_BACKEND_URL=${BE}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_SERVER_ID=.*#AINGUARD_SERVER_ID=${SID}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_SERVER_ID=${SID}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_AGENT_TOKEN=.*#AINGUARD_AGENT_TOKEN=${TOK}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_AGENT_TOKEN=${TOK}" >> "$ENV_FILE"

  export LC_ALL=C
  # install-node.sh reads .env file, not environment variables, so write vars there
  sed -i "s#^AINGUARD_BACKEND_URL=.*#AINGUARD_BACKEND_URL=${BE}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_BACKEND_URL=${BE}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_SERVER_ID=.*#AINGUARD_SERVER_ID=${SID}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_SERVER_ID=${SID}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_AGENT_TOKEN=.*#AINGUARD_AGENT_TOKEN=${TOK}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_AGENT_TOKEN=${TOK}" >> "$ENV_FILE"
  export AINGUARD_NONINTERACTIVE_STDIN=1
  sudo bash scripts/install-node.sh --sync-env || warn "Agent issues."
  ok "Agent configured for $BE (Server ID: $SID)."
}

# ---------------------------------------------------------
# Fresh install flow
# ---------------------------------------------------------
do_fresh_install() {
  clean_previous
  prompt_domain_or_ip
  prompt_admin
  setup_env
  do_build
  check_panel_health

  printf '\n%s--- SSL ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install SSL now? [y/N]: " ws
  if [[ "$ws" == "y" || "$ws" == "Y" ]]; then
    cd="${DOMAIN:-}"; [[ -z "$cd" ]] && read -r -p "Domain: " cd
    if [[ -n "$cd" ]] && command -v certbot >/dev/null 2>&1; then
      if certbot certonly --nginx -d "$cd" --non-interactive --agree-tos --email "admin@$cd" 2>/dev/null || \
         certbot certonly --standalone -d "$cd" --non-interactive --agree-tos --email "admin@$cd" 2>/dev/null; then
        mkdir -p /etc/ainguard/certs
        cp "/etc/letsencrypt/live/$cd/fullchain.pem" /etc/ainguard/certs/fullchain.pem
        cp "/etc/letsencrypt/live/$cd/privkey.pem" /etc/ainguard/certs/privkey.pem
        chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
        sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"; sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
        sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${cd}\"]#" "$ENV_FILE"; sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
        docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
        ok "SSL for $cd."
      else
        if [[ -f "/etc/letsencrypt/live/$cd/fullchain.pem" ]]; then
          ok "Certificate already exists for $cd."
          mkdir -p /etc/ainguard/certs
          cp "/etc/letsencrypt/live/$cd/fullchain.pem" /etc/ainguard/certs/fullchain.pem
          cp "/etc/letsencrypt/live/$cd/privkey.pem" /etc/ainguard/certs/privkey.pem
          chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
          sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"; sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
          sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${cd}\"]#" "$ENV_FILE"; sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
          docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
          ok "SSL configured from existing cert for $cd."
        else warn "Certbot failed."; fi
      fi
    fi
  fi

  # --- Optional monitoring agent on this server ---
  printf '\n%s--- Monitoring Agent (Node) on this server ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install local agent on this server? [y/N]: " wa
  if [[ "$wa" == "y" || "$wa" == "Y" ]]; then
    DEFAULT_BE="${ACCESS:-http://127.0.0.1:8080}"
    read -r -p "Backend URL [$DEFAULT_BE]: " BE; BE="${BE:-$DEFAULT_BE}"
    read -r -p "Server ID [node-$(hostname -s 2>/dev/null || echo local)]: " SID; SID="${SID:-node-$(hostname -s 2>/dev/null || echo local)}"
    read -r -s -p "Agent Token (blank=generate): " TOK; printf '\n'
    [[ -z "$TOK" ]] && TOK="agk_$(generate_secret)"

    sed -i "s#^AINGUARD_BACKEND_URL=.*#AINGUARD_BACKEND_URL=${BE}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_BACKEND_URL=${BE}" >> "$ENV_FILE"
    sed -i "s#^AINGUARD_SERVER_ID=.*#AINGUARD_SERVER_ID=${SID}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_SERVER_ID=${SID}" >> "$ENV_FILE"
    sed -i "s#^AINGUARD_AGENT_TOKEN=.*#AINGUARD_AGENT_TOKEN=${TOK}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_AGENT_TOKEN=${TOK}" >> "$ENV_FILE"

    export LC_ALL=C
    # install-node.sh reads .env file, not environment variables
    sed -i "s#^AINGUARD_BACKEND_URL=.*#AINGUARD_BACKEND_URL=${BE}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_BACKEND_URL=${BE}" >> "$ENV_FILE"
    sed -i "s#^AINGUARD_SERVER_ID=.*#AINGUARD_SERVER_ID=${SID}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_SERVER_ID=${SID}" >> "$ENV_FILE"
    sed -i "s#^AINGUARD_AGENT_TOKEN=.*#AINGUARD_AGENT_TOKEN=${TOK}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_AGENT_TOKEN=${TOK}" >> "$ENV_FILE"
    export AINGUARD_NONINTERACTIVE_STDIN=1
    info "Installing monitoring agent (Backend: $BE, Server ID: $SID)..."
    sudo bash scripts/install-node.sh --sync-env || warn "Agent install had issues."
    ok "Agent configured for $BE."
  fi

  print_summary
}

print_summary() {
  printf '\n%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '%s✅ Ready!%s\n' "$C_BOLD" "$C_RESET"
  printf '%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '  🌐 Panel : %s\n' "${ACCESS:-http://127.0.0.1:8080}"
  printf '  👤 User  : %s\n' "${ADMIN_USER:-N/A}"
  printf '  🔐 Env   : %s\n' "$ENV_FILE"
  printf '\nLogs: docker compose logs -f\n\n'
}

main_menu