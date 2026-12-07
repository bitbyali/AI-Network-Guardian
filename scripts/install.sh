#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — One-Liner Interactive Installer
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
# 1. Resolve project dir (clone if needed)
# ---------------------------------------------------------
if [[ ! -f "./docker-compose.yml" ]]; then
  if ! command -v git >/dev/null 2>&1; then
    die "git is not installed. Install it first (e.g., apt-get install -y git)."
  fi

  if [[ -d "$CLONE_DIR" ]]; then
    warn "Directory $CLONE_DIR already exists. Entering it..."
    cd "$CLONE_DIR" || die "cannot enter $CLONE_DIR"
  else
    info "Cloning repository..."
    if ! git clone "$REPO_URL" "$CLONE_DIR" 2>&1; then
      die "git clone failed. Check network and repository access."
    fi
    cd "$CLONE_DIR" || die "cannot enter $CLONE_DIR"
  fi
fi

# ---------------------------------------------------------
# 2. Check Docker
# ---------------------------------------------------------
command -v docker >/dev/null 2>&1 || die "Docker not installed."
docker compose version >/dev/null 2>&1 || die "Docker Compose v2+ not installed."
docker info >/dev/null 2>&1 || die "Docker daemon not running."
ok "Docker ready."

# ---------------------------------------------------------
# 3. Clean previous installation if exists
# ---------------------------------------------------------
if [[ -f ".env" ]] || docker image inspect ainguard-backend:local >/dev/null 2>&1; then
  warn "Previous installation detected. Cleaning old containers and volumes..."
  docker compose down -v --remove-orphans 2>/dev/null || true
  docker rm -f ainguard-migrate ainguard-backend ainguard-frontend ainguard-nginx ainguard-timescaledb ainguard-redis 2>/dev/null || true
  ok "Previous state cleaned."
fi

# ---------------------------------------------------------
# 4. Network: Domain or IP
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
# 5. Admin credentials
# ---------------------------------------------------------
printf '\n%s--- Admin Account ---%s\n' "$C_BOLD" "$C_RESET"
read -r -p "Username (3-64): " ADMIN_USER
read -r -s -p "Password (8-128): " ADMIN_PASS; printf '\n'
read -r -s -p "Confirm: " ADMIN_CONF; printf '\n'
[[ "$ADMIN_PASS" == "$ADMIN_CONF" ]] || die "Passwords mismatch."
[[ ${#ADMIN_PASS} -ge 8 && ${#ADMIN_PASS} -le 128 ]] || die "Bad password length."

# ---------------------------------------------------------
# 6. Configure .env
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

# Fix DATABASE_URL / REDIS_URL if they contain placeholders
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
# 7. Build & run
# ---------------------------------------------------------
info "Building and starting stack (this may take several minutes on VPS)..."
docker compose up -d --build

# ---------------------------------------------------------
# 8. Optional SSL (if domain)
# ---------------------------------------------------------
if $SSL; then
  printf '\n%s--- SSL Certificate ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Install SSL via Certbot now? [y/N]: " want_ssl
  if [[ "$want_ssl" == "y" || "$want_ssl" == "Y" ]]; then
    if ! command -v certbot >/dev/null 2>&1; then
      apt-get update -qq >/dev/null 2>&1 && apt-get install -y -qq certbot python3-certbot-nginx >/dev/null 2>&1 || \
      yum install -y certbot python3-certbot-nginx >/dev/null 2>&1 || \
      warn "certbot install failed; install manually later."
    fi
    if command -v certbot >/dev/null 2>&1; then
      certbot certonly --nginx -d "$DOMAIN" --non-interactive --agree-tos --email "admin@$DOMAIN" || \
      warn "Certbot failed; check DNS A record."
      mkdir -p /etc/ainguard/certs
      cp "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" /etc/ainguard/certs/fullchain.pem
      cp "/etc/letsencrypt/live/$DOMAIN/privkey.pem" /etc/ainguard/certs/privkey.pem
      chmod 644 /etc/ainguard/certs/fullchain.pem; chmod 600 /etc/ainguard/certs/privkey.pem
      docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
      ok "SSL installed for $DOMAIN."
    fi
  fi
fi

# ---------------------------------------------------------
# 9. Optional local agent
# ---------------------------------------------------------
printf '\n%s--- Monitoring Agent (Node) ---%s\n' "$C_BOLD" "$C_RESET"
read -r -p "Install local agent on this server? [y/N]: " want_agent
if [[ "$want_agent" == "y" || "$want_agent" == "Y" ]]; then
  read -r -p "Backend URL [$ACCESS]: " BACKEND; BACKEND="${BACKEND:-$ACCESS}"
  read -r -p "Server ID [node-local-01]: " SID; SID="${SID:-node-local-01}"
  read -r -s -p "Agent Token (blank=generate): " TOK; printf '\n'
  [[ -z "$TOK" ]] && TOK="agk_$(generate_secret)"
  export AINGUARD_BACKEND_URL="$BACKEND" AINGUARD_SERVER_ID="$SID" AINGUARD_AGENT_TOKEN="$TOK" AINGUARD_NONINTERACTIVE_STDIN=1
  sudo bash scripts/install-node.sh --sync-env || warn "Agent install had issues."
  ok "Agent configured for $BACKEND."
fi

# ---------------------------------------------------------
# 10. Summary
# ---------------------------------------------------------
printf '\n%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
printf '%s✅ AI Network Guardian is ready!%s\n' "$C_BOLD" "$C_RESET"
printf '%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
printf '  🌐 Panel : %s\n' "$ACCESS"
printf '  👤 User  : %s\n' "$ADMIN_USER"
printf '  🔐 Env   : %s/.env (chmod 600)\n' "$(pwd)"
printf '\nLogs:  docker compose logs -f\n\n'