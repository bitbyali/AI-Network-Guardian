#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — Interactive Installer & Manager
# Auto-checks dependencies (git, docker, compose)
# Usage: bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install.sh)
# ==============================================================================

umask 077

REPO_URL="https://github.com/bitbyali/ai-network-guardian.git"
CLONE_DIR="${AINGUARD_INSTALL_DIR:-ai-network-guardian}"
PROJECT_DIR="${PWD}"
ENV_FILE="${PROJECT_DIR}/.env"

C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_CYAN=$'\033[36m'; C_GREEN=$'\033[32m'; C_YELLOW=$'\033[33m'; C_RED=$'\033[31m'
info()  { printf '%s[INFO]%s  %s\n' "$C_CYAN" "$C_RESET" "$*"; }
ok()    { printf '%s[OK]%s    %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s  %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

generate_secret() { python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32; }

# ---------------------------------------------------------
# 0. Detect OS / package manager
# ---------------------------------------------------------
detect_pkg() {
  if command -v apt-get >/dev/null 2>&1; then PKG_MGR="apt"
  elif command -v yum >/dev/null 2>&1; then PKG_MGR="yum"
  elif command -v dnf >/dev/null 2>&1; then PKG_MGR="dnf"
  elif command -v pacman >/dev/null 2>&1; then PKG_MGR="pacman"
  else die "No supported package manager found (apt/yum/dnf/pacman)."; fi
}

install_pkg() {
  local pkg="$1"
  case "$PKG_MGR" in
    apt)  DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1 && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$pkg" >/dev/null 2>&1 ;;
    yum)  yum install -y -q "$pkg" >/dev/null 2>&1 ;;
    dnf)  dnf install -y -q "$pkg" >/dev/null 2>&1 ;;
    pacman) pacman -S --noconfirm "$pkg" >/dev/null 2>&1 ;;
  esac
}

detect_pkg

# ---------------------------------------------------------
# 1. Ensure git
# ---------------------------------------------------------
if ! command -v git >/dev/null 2>&1; then
  info "Installing git..."
  install_pkg git || die "Failed to install git."
  ok "git installed."
fi

# ---------------------------------------------------------
# 2. Ensure docker
# ---------------------------------------------------------
if ! command -v docker >/dev/null 2>&1; then
  info "Installing Docker..."
  case "$PKG_MGR" in
    apt)
      DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ca-certificates curl gnupg lsb-release >/dev/null 2>&1
      install -m 0755 -d /etc/apt/keyrings
      curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
      echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
      DEBIAN_FRONTEND=noninteractive apt-get update -qq >/dev/null 2>&1
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin >/dev/null 2>&1
      ;;
    yum|dnf)
      $PKG_MGR install -y -q docker >/dev/null 2>&1 || die "Failed to install docker via $PKG_MGR"
      ;;
    pacman)
      pacman -S --noconfirm docker >/dev/null 2>&1 || die "Failed to install docker via pacman"
      ;;
  esac
  systemctl enable --now docker 2>/dev/null || true
  ok "Docker installed."
fi

docker info >/dev/null 2>&1 || die "Docker daemon not running. Start it with: systemctl start docker"

# ---------------------------------------------------------
# 3. Ensure docker compose v2
# ---------------------------------------------------------
if ! docker compose version >/dev/null 2>&1; then
  info "Installing Docker Compose plugin..."
  case "$PKG_MGR" in
    apt)
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker-compose-plugin >/dev/null 2>&1 || die "Failed to install docker compose plugin."
      ;;
    yum|dnf)
      $PKG_MGR install -y -q docker-compose-plugin >/dev/null 2>&1 || die "Failed to install docker compose plugin."
      ;;
    pacman)
      pacman -S --noconfirm docker-compose >/dev/null 2>&1 || die "Failed to install docker compose via pacman."
      ;;
  esac
  ok "Docker Compose installed."
fi

ok "Docker and Compose ready."

# ---------------------------------------------------------
# 4. Resolve project dir
# ---------------------------------------------------------
resolve_project_dir() {
  if [[ -f "./docker-compose.yml" ]]; then
    PROJECT_DIR="$(pwd)"
  elif [[ -d "$CLONE_DIR" && -f "$CLONE_DIR/docker-compose.yml" ]]; then
    PROJECT_DIR="$CLONE_DIR"
    cd "$PROJECT_DIR" || die "cannot enter $CLONE_DIR"
  else
    info "Cloning repository..."
    if ! git clone "$REPO_URL" "$CLONE_DIR" 2>&1; then
      die "git clone failed. Check network connectivity."
    fi
    PROJECT_DIR="$CLONE_DIR"
    cd "$PROJECT_DIR" || die "cannot enter $CLONE_DIR"
  fi
  ENV_FILE="${PROJECT_DIR}/.env"
}

resolve_project_dir

# ---------------------------------------------------------
# 5. Clean previous installation if exists
# ---------------------------------------------------------
clean_previous() {
  if [[ -f ".env" ]] || docker image inspect ainguard-backend:local >/dev/null 2>&1; then
    warn "Previous installation detected. Cleaning old containers and volumes..."
    docker compose down -v --remove-orphans 2>/dev/null || true
    docker rm -f ainguard-migrate ainguard-backend ainguard-frontend ainguard-nginx ainguard-timescaledb ainguard-redis 2>/dev/null || true
    ok "Previous state cleaned."
  fi
}

# ---------------------------------------------------------
# 6. Prompt domain or IP
# ---------------------------------------------------------
prompt_domain_or_ip() {
  printf '\n%s--- Access Method ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) Domain (e.g. example.domain.com)\n'
  printf '  2) IP only (e.g. 199.99.99.9)\n'
  read -r -p "Select [1-2]: " net
  case "$net" in
    1) read -r -p "Domain: " DOMAIN; ACCESS="https://$DOMAIN"; USE_SSL=true;;
    2) read -r -p "IP: " IP; ACCESS="http://$IP:8080"; USE_SSL=false;;
    *) die "Invalid selection.";;
  esac
  if [[ -z "${DOMAIN:-}" && -z "${IP:-}" ]]; then die "Empty target."; fi
}

# ---------------------------------------------------------
# 7. Prompt admin credentials
# ---------------------------------------------------------
prompt_admin_credentials() {
  printf '\n%s--- Admin Account ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Username (3-64): " ADMIN_USER
  read -r -s -p "Password (8-128): " ADMIN_PASS; printf '\n'
  read -r -s -p "Confirm: " ADMIN_CONF; printf '\n'
  if [[ "$ADMIN_PASS" != "$ADMIN_CONF" ]]; then die "Passwords mismatch."; fi
  if [[ ${#ADMIN_PASS} -lt 8 || ${#ADMIN_PASS} -gt 128 ]]; then die "Bad password length."; fi
}

# ---------------------------------------------------------
# 8. Configure .env
# ---------------------------------------------------------
setup_env_file() {
  cp .env.example "$ENV_FILE" 2>/dev/null || true
  chmod 600 "$ENV_FILE"

  sed -i "s/^ADMIN_USERNAME=.*/ADMIN_USERNAME='${ADMIN_USER}'/" "$ENV_FILE"
  sed -i "s/^ADMIN_PASSWORD=.*/ADMIN_PASSWORD='${ADMIN_PASS}'/" "$ENV_FILE"

  gen_if_placeholder() {
    local key="$1" placeholder="$2" file="$3"
    if grep -q "$placeholder" "$file" 2>/dev/null; then
      local val; val="$(generate_secret)"
      sed -i "s/^${key}=.*/${key}=${val}/" "$file"
      ok "$key generated."
    fi
  }
  gen_if_placeholder POSTGRES_PASSWORD "CHANGE_ME_STRONG_DB_PASSWORD" "$ENV_FILE"
  gen_if_placeholder REDIS_PASSWORD "CHANGE_ME_STRONG_REDIS_PASSWORD" "$ENV_FILE"
  gen_if_placeholder JWT_SECRET_KEY "0123456789abcdef" "$ENV_FILE"
  gen_if_placeholder AGENT_KEY_PEPPER "fedcba9876543210" "$ENV_FILE"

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
  ok ".env configured."
}

# ---------------------------------------------------------
# 9. Build & run stack
# ---------------------------------------------------------
do_build_and_run() {
  info "Building and starting stack..."
  docker compose up -d --build

  MIGRATE_STATUS=$(docker inspect -f '{{.State.ExitCode}}' ainguard-migrate 2>/dev/null || echo "unknown")
  if [[ "$MIGRATE_STATUS" == "0" ]]; then
    ok "Database migration completed successfully."
  else
    warn "Migration container exited with code $MIGRATE_STATUS."
  fi
}

# ---------------------------------------------------------
# 10. Certificate settings
# ---------------------------------------------------------
do_cert_settings() {
  printf '\n%s--- Certificate (SSL) Management ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) Request new SSL certificate (Certbot)\n'
  printf '  2) Renew existing certificates\n'
  printf '  3) Change domain / reissue certificate\n'
  printf '  4) Back to main menu\n\n'
  read -r -p "Select [1-4]: " cert_choice || return

  case "$cert_choice" in
    1)
      read -r -p "Enter domain for SSL: " CERT_DOMAIN || return
      if [[ -z "$CERT_DOMAIN" ]]; then die "Domain cannot be empty."; fi
      if ! command -v certbot >/dev/null 2>&1; then
        install_pkg certbot || warn "certbot install failed."
        install_pkg python3-certbot-nginx 2>/dev/null || true
      fi
      if command -v certbot >/dev/null 2>&1; then
        if certbot certonly --nginx -d "$CERT_DOMAIN" --non-interactive --agree-tos --email "admin@$CERT_DOMAIN" 2>/dev/null || \
           certbot certonly --standalone -d "$CERT_DOMAIN" --non-interactive --agree-tos --email "admin@$CERT_DOMAIN" 2>/dev/null; then
          mkdir -p /etc/ainguard/certs
          cp "/etc/letsencrypt/live/$CERT_DOMAIN/fullchain.pem" /etc/ainguard/certs/fullchain.pem
          cp "/etc/letsencrypt/live/$CERT_DOMAIN/privkey.pem" /etc/ainguard/certs/privkey.pem
          chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
          sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"
          sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
          sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${CERT_DOMAIN}\"]#" "$ENV_FILE"
          sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
          docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
          ok "SSL installed for $CERT_DOMAIN."
        else
          warn "Certbot failed. Check DNS A record."
        fi
      fi
      ;;
    2)
      certbot renew --quiet 2>/dev/null || warn "Renewal completed with warnings."
      docker compose -f docker-compose.yml -f docker-compose.prod.yml restart nginx 2>/dev/null || true
      ok "Certificates renewed."
      ;;
    3)
      read -r -p "Enter new domain: " NEW_DOMAIN || return
      if [[ -z "$NEW_DOMAIN" ]]; then return; fi
      if command -v certbot >/dev/null 2>&1; then
        certbot certonly --nginx -d "$NEW_DOMAIN" --non-interactive --agree-tos --force-renewal --email "admin@$NEW_DOMAIN" 2>/dev/null || \
        certbot certonly --standalone -d "$NEW_DOMAIN" --non-interactive --agree-tos --force-renewal --email "admin@$NEW_DOMAIN" 2>/dev/null || \
        warn "Reissue failed."
        cp "/etc/letsencrypt/live/$NEW_DOMAIN/fullchain.pem" /etc/ainguard/certs/fullchain.pem
        cp "/etc/letsencrypt/live/$NEW_DOMAIN/privkey.pem" /etc/ainguard/certs/privkey.pem
        chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
        sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${NEW_DOMAIN}\"]#" "$ENV_FILE"
        docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
        ok "Certificate reissued for $NEW_DOMAIN."
      fi
      ;;
    4) return ;;
  esac
}

# ---------------------------------------------------------
# 11. Install monitoring agent
# ---------------------------------------------------------
do_install_agent() {
  printf '\n%s--- Monitoring Agent (Node) ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Backend URL: " BACKEND || return
  read -r -p "Server ID [node-local-01]: " SID; SID="${SID:-node-local-01}"
  read -r -s -p "Agent Token (blank=generate): " TOK; printf '\n'
  if [[ -z "$TOK" ]]; then TOK="agk_$(generate_secret)"; fi

  sed -i "s#^AINGUARD_BACKEND_URL=.*#AINGUARD_BACKEND_URL=${BACKEND}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_BACKEND_URL=${BACKEND}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_SERVER_ID=.*#AINGUARD_SERVER_ID=${SID}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_SERVER_ID=${SID}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_AGENT_TOKEN=.*#AINGUARD_AGENT_TOKEN=${TOK}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_AGENT_TOKEN=${TOK}" >> "$ENV_FILE"

  export AINGUARD_BACKEND_URL="$BACKEND" AINGUARD_SERVER_ID="$SID" AINGUARD_AGENT_TOKEN="$TOK" AINGUARD_NONINTERACTIVE_STDIN=1
  sudo bash scripts/install-node.sh --sync-env || warn "Agent install had issues."
  ok "Agent configured for $BACKEND."
}

# ---------------------------------------------------------
# 12. Fresh install flow
# ---------------------------------------------------------
do_fresh_install() {
  clean_previous
  prompt_domain_or_ip
  prompt_admin_credentials
  setup_env_file
  do_build_and_run

  printf '\n%s--- SSL Certificate ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install SSL via Certbot now? [y/N]: " want_ssl
  if [[ "$want_ssl" == "y" || "$want_ssl" == "Y" ]]; then
    CERT_DOMAIN="${DOMAIN:-}"
    if [[ -z "$CERT_DOMAIN" ]]; then
      read -r -p "Enter domain for SSL: " CERT_DOMAIN
    fi
    if [[ -n "$CERT_DOMAIN" ]] && command -v certbot >/dev/null 2>&1; then
      if certbot certonly --nginx -d "$CERT_DOMAIN" --non-interactive --agree-tos --email "admin@$CERT_DOMAIN" 2>/dev/null || \
         certbot certonly --standalone -d "$CERT_DOMAIN" --non-interactive --agree-tos --email "admin@$CERT_DOMAIN" 2>/dev/null; then
        mkdir -p /etc/ainguard/certs
        cp "/etc/letsencrypt/live/$CERT_DOMAIN/fullchain.pem" /etc/ainguard/certs/fullchain.pem
        cp "/etc/letsencrypt/live/$CERT_DOMAIN/privkey.pem" /etc/ainguard/certs/privkey.pem
        chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
        sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"
        sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
        sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${CERT_DOMAIN}\"]#" "$ENV_FILE"
        sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
        docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
        ok "SSL installed for $CERT_DOMAIN."
      else
        warn "Certbot failed."
      fi
    fi
  fi

  printf '\n%s--- Monitoring Agent (Node) ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install local agent on this server? [y/N]: " want_agent
  if [[ "$want_agent" == "y" || "$want_agent" == "Y" ]]; then
    do_install_agent
  fi

  print_summary
}

# ---------------------------------------------------------
# 13. Print summary
# ---------------------------------------------------------
print_summary() {
  printf '\n%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '%s✅ AI Network Guardian is ready!%s\n' "$C_BOLD" "$C_RESET"
  printf '%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '  🌐 Panel : %s\n' "${ACCESS:-http://127.0.0.1:8080}"
  printf '  👤 User  : %s\n' "${ADMIN_USER:-N/A}"
  printf '  🔐 Env   : %s/.env (chmod 600)\n' "$PROJECT_DIR"
  printf '\nLogs:  docker compose logs -f\n\n'
}

# ---------------------------------------------------------
# 14. Main Menu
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
      2)
        clean_previous
        do_build_and_run
        print_summary
        ;;
      3) do_cert_settings ;;
      4) do_install_agent ;;
      5)
        printf '\n%sGoodbye!%s\n' "$C_GREEN" "$C_RESET"
        exit 0
        ;;
      *)
        warn "Invalid option. Please select 1-5."
        sleep 1
        ;;
    esac
    printf '\n%sPress Enter to return to menu...%s\n' "$C_CYAN" "$C_RESET"
    read -r _
  done
}

# ---------------------------------------------------------
# Entry Point
# ---------------------------------------------------------
main_menu