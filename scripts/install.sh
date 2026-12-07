#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — One-Liner Interactive Installer
# Auto-installs required dependencies (git, docker, compose)
# Usage: bash <(curl -fsSL https://raw.githubusercontent.com/bitbyali/ai-network-guardian/main/scripts/install.sh)
# ==============================================================================

set -Eeuo pipefail
umask 077

REPO_URL="https://github.com/bitbyali/ai-network-guardian.git"
CLONE_DIR="${AINGUARD_INSTALL_DIR:-ai-network-guardian}"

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
# 4. Resolve project dir (clone if needed)
# ---------------------------------------------------------
if [[ ! -f "./docker-compose.yml" ]]; then
  if [[ -d "$CLONE_DIR" ]]; then
    warn "Directory $CLONE_DIR already exists but appears incomplete."
    read -r -p "Remove $CLONE_DIR and re-clone? [y/N]: " redo_clone
    if [[ "$redo_clone" == "y" || "$redo_clone" == "Y" ]]; then
      rm -rf "$CLONE_DIR"
      ok "Removed $CLONE_DIR."
    else
      cd "$CLONE_DIR" || die "cannot enter $CLONE_DIR"
      if [[ ! -f "./docker-compose.yml" ]]; then
        die "docker-compose.yml not found in $CLONE_DIR. Please check the directory manually."
      fi
      SKIP_CLONE=1
    fi
  fi

  if [[ "${SKIP_CLONE:-0}" != "1" ]]; then
    info "Cloning repository..."
    if ! git clone --verbose "$REPO_URL" "$CLONE_DIR" 2>&1; then
      die "git clone failed. Check network connectivity, DNS, and repository access."
    fi
    cd "$CLONE_DIR" || die "cannot enter $CLONE_DIR"
  fi
fi

# ---------------------------------------------------------
# 5. Clean previous installation if exists
# ---------------------------------------------------------
if [[ -f ".env" ]] || docker image inspect ainguard-backend:local >/dev/null 2>&1; then
  warn "Previous installation detected. Cleaning old containers and volumes..."
  docker compose down -v --remove-orphans 2>/dev/null || true
  docker rm -f ainguard-migrate ainguard-backend ainguard-frontend ainguard-nginx ainguard-timescaledb ainguard-redis 2>/dev/null || true
  ok "Previous state cleaned."
fi

# ---------------------------------------------------------
# 6. Network: Domain or IP
# ---------------------------------------------------------
printf '\n%s--- Access Method ---%s\n' "$C_BOLD" "$C_RESET"
printf '  1) Domain (e.g. example.domain.com)\n'
printf '  2) IP only (e.g. 199.99.99.9)\n'
read -r -p "Select [1-2]: " net
case "$net" in
  1) read -r -p "Domain: " DOMAIN; ACCESS="https://$DOMAIN"; SSL=true;;
  2) read -r -p "IP: " IP; ACCESS="http://$IP:8080"; SSL=false;;
  *) die "Invalid selection.";;
esac
[[ -z "${DOMAIN:-}" && -z "${IP:-}" ]] && die "Empty target."

# ---------------------------------------------------------
# 7. Admin credentials
# ---------------------------------------------------------
printf '\n%s--- Admin Account ---%s\n' "$C_BOLD" "$C_RESET"
read -r -p "Username (3-64): " ADMIN_USER
read -r -s -p "Password (8-128): " ADMIN_PASS; printf '\n'
read -r -s -p "Confirm: " ADMIN_CONF; printf '\n'
[[ "$ADMIN_PASS" == "$ADMIN_CONF" ]] || die "Passwords mismatch."
[[ ${#ADMIN_PASS} -ge 8 && ${#ADMIN_PASS} -le 128 ]] || die "Bad password length."

# ---------------------------------------------------------
# 8. Configure .env
# ---------------------------------------------------------
ENV_FILE=".env"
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

if $SSL; then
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

# ---------------------------------------------------------
# 9. Build & run
# ---------------------------------------------------------
info "Building and starting stack (this may take several minutes on VPS)..."
docker compose up -d --build

# Check migrate exit status
MIGRATE_STATUS=$(docker inspect -f '{{.State.ExitCode}}' ainguard-migrate 2>/dev/null || echo "unknown")
if [[ "$MIGRATE_STATUS" == "0" ]]; then
  ok "Database migration completed successfully."
else
  warn "Migration container exited with code $MIGRATE_STATUS. Check logs: docker logs ainguard-migrate"
fi

# ---------------------------------------------------------
# 10. Optional SSL (if domain)
# ---------------------------------------------------------
SSL_SUCCESS=false
if $SSL; then
  printf '\n%s--- SSL Certificate ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install SSL via Certbot now? [y/N]: " want_ssl
  if [[ "$want_ssl" == "y" || "$want_ssl" == "Y" ]]; then
    if ! command -v certbot >/dev/null 2>&1; then
      install_pkg certbot || warn "certbot install failed; install manually later."
      install_pkg python3-certbot-nginx 2>/dev/null || true
    fi
    if command -v certbot >/dev/null 2>&1; then
      # Try nginx plugin first, fallback to standalone
      if certbot certonly --nginx -d "$DOMAIN" --non-interactive --agree-tos --email "admin@$DOMAIN" 2>/dev/null; then
        SSL_SUCCESS=true
      elif certbot certonly --standalone -d "$DOMAIN" --non-interactive --agree-tos --email "admin@$DOMAIN" 2>/dev/null; then
        SSL_SUCCESS=true
      else
        warn "Certbot failed. Check DNS A record points to this server IP."
      fi

      if $SSL_SUCCESS; then
        mkdir -p /etc/ainguard/certs
        cp "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" /etc/ainguard/certs/fullchain.pem
        cp "/etc/letsencrypt/live/$DOMAIN/privkey.pem" /etc/ainguard/certs/privkey.pem
        chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
        docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
        ok "SSL installed for $DOMAIN."
      fi
    fi
  fi
fi

# ---------------------------------------------------------
# 11. Optional local agent
# ---------------------------------------------------------
printf '\n%s--- Monitoring Agent (Node) ---%s\n' "$C_BOLD" "$C_RESET"
read -r -p "Install local agent on this server? [y/N]: " want_agent
if [[ "$want_agent" == "y" || "$want_agent" == "Y" ]]; then
  read -r -p "Backend URL [$ACCESS]: " BACKEND; BACKEND="${BACKEND:-$ACCESS}"
  read -r -p "Server ID [node-local-01]: " SID; SID="${SID:-node-local-01}"
  read -r -s -p "Agent Token (blank=generate): " TOK; printf '\n'
  [[ -z "$TOK" ]] && TOK="agk_$(generate_secret)"

  # Write agent env vars to .env file so install-node.sh can read them
  sed -i "s#^AINGUARD_BACKEND_URL=.*#AINGUARD_BACKEND_URL=${BACKEND}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_BACKEND_URL=${BACKEND}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_SERVER_ID=.*#AINGUARD_SERVER_ID=${SID}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_SERVER_ID=${SID}" >> "$ENV_FILE"
  sed -i "s#^AINGUARD_AGENT_TOKEN=.*#AINGUARD_AGENT_TOKEN=${TOK}#" "$ENV_FILE" 2>/dev/null || echo "AINGUARD_AGENT_TOKEN=${TOK}" >> "$ENV_FILE"

  if [[ -f "scripts/install-node.sh" ]]; then
    export AINGUARD_BACKEND_URL="$BACKEND" AINGUARD_SERVER_ID="$SID" AINGUARD_AGENT_TOKEN="$TOK" AINGUARD_NONINTERACTIVE_STDIN=1
    sudo bash scripts/install-node.sh --sync-env || warn "Agent install had issues. Check /root/ai-network-guardian/scripts/install-node.sh"
    ok "Agent configured for $BACKEND."
  else
    warn "scripts/install-node.sh not found."
  fi
fi

# ---------------------------------------------------------
# 12. Summary
# ---------------------------------------------------------
printf '\n%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
printf '%s✅ AI Network Guardian is ready!%s\n' "$C_BOLD" "$C_RESET"
printf '%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
printf '  🌐 Panel : %s\n' "$ACCESS"
printf '  👤 User  : %s\n' "$ADMIN_USER"
printf '  🔐 Env   : %s/.env (chmod 600)\n' "$(pwd)"
if $SSL && ! $SSL_SUCCESS; then
  printf '  ⚠️  SSL   : Not installed (certbot nginx plugin missing)\n'
fi
printf '\nLogs:  docker compose logs -f\n\n'