#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — Interactive Installer & Manager
# Repository: https://github.com/bitbyali/ai-network-guardian
# ==============================================================================

set -Eeuo pipefail
umask 077

REPO_URL="https://github.com/bitbyali/ai-network-guardian.git"
PROJECT_DIR="${AINGUARD_INSTALL_DIR:-$(pwd)}"
ENV_FILE="${PROJECT_DIR}/.env"
EXAMPLE_FILE="${PROJECT_DIR}/.env.example"

# Colors
if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'
  C_BOLD=$'\033[1m'
  C_CYAN=$'\033[36m'
  C_GREEN=$'\033[32m'
  C_YELLOW=$'\033[33m'
  C_RED=$'\033[31m'
  C_BLUE=$'\033[34m'
else
  C_RESET=""
  C_BOLD=""
  C_CYAN=""
  C_GREEN=""
  C_YELLOW=""
  C_RED=""
  C_BLUE=""
fi

info()  { printf '%s[INFO]%s  %s\n' "$C_CYAN" "$C_RESET" "$*"; }
ok()    { printf '%s[OK]%s    %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn()  { printf '%s[WARN]%s  %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()   { printf '%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

print_header() {
  clear
  printf '\n%s%s=================================================================%s\n' "$C_BOLD" "$C_CYAN" "$C_RESET"
  printf '%s        AI Network Guardian — Interactive Manager%s\n' "$C_BOLD" "$C_RESET"
  printf '%s=================================================================%s\n\n' "$C_CYAN" "$C_RESET"
}

# ---------------------------------------------------------
# 1. Check Docker & Compose
# ---------------------------------------------------------
check_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    die "Docker CLI not found. Install Docker Engine first: https://docs.docker.com/engine/install/"
  fi
  if ! docker compose version >/dev/null 2>&1; then
    die "Docker Compose v2+ plugin not found. Install docker-compose-plugin."
  fi
  if ! docker info >/dev/null 2>&1; then
    die "Docker daemon not reachable. Start Docker (e.g., sudo systemctl start docker)."
  fi
  ok "Docker and Docker Compose verified."
}

# ---------------------------------------------------------
# 2. Prompt for domain or IP
# ---------------------------------------------------------
prompt_domain_or_ip() {
  printf '\n%s--- Network Access Configuration ---%s\n' "$C_BOLD" "$C_RESET"
  printf 'How do you want to access the panel?\n\n'
  printf '  1) Domain name (e.g., ai.network.allaiaccount.com)\n'
  printf '  2) IP address only (e.g., 89.42.196.114)\n\n'
  read -r -p "Select [1-2]: " net_choice || die "Input aborted."

  case "$net_choice" in
    1)
      read -r -p "Enter your domain name: " DOMAIN_NAME || die "Input aborted."
      if [[ -z "$DOMAIN_NAME" ]]; then
        die "Domain name cannot be empty."
      fi
      ACCESS_URL="https://${DOMAIN_NAME}"
      USE_SSL=true
      ;;
    2)
      read -r -p "Enter server IP address: " SERVER_IP || die "Input aborted."
      if [[ -z "$SERVER_IP" ]]; then
        die "IP address cannot be empty."
      fi
      ACCESS_URL="http://${SERVER_IP}:8080"
      USE_SSL=false
      ;;
    *)
      die "Invalid selection."
      ;;
  esac

  ok "Access URL set to: ${ACCESS_URL}"
}

# ---------------------------------------------------------
# 3. Prompt admin credentials
# ---------------------------------------------------------
prompt_admin_credentials() {
  printf '\n%s--- Panel Administrator Credentials ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Admin username (3-64 chars): " ADMIN_USERNAME || die "Input aborted."
  ADMIN_USERNAME="${ADMIN_USERNAME#"${ADMIN_USERNAME%%[![:space:]]*}"}"
  ADMIN_USERNAME="${ADMIN_USERNAME%"${ADMIN_USERNAME##*[![:space:]]}"}"

  if [[ -z "$ADMIN_USERNAME" || "$ADMIN_USERNAME" =~ [[:space:][:cntrl:]] || ${#ADMIN_USERNAME} -lt 3 || ${#ADMIN_USERNAME} -gt 64 ]]; then
    die "Invalid username. Must be 3-64 chars, no spaces/control chars."
  fi

  while true; do
    read -r -s -p "Admin password (8-128 chars): " ADMIN_PASSWORD || { printf '\n'; die "Input aborted."; }
    printf '\n'
    if [[ -z "$ADMIN_PASSWORD" || ${#ADMIN_PASSWORD} -lt 8 || ${#ADMIN_PASSWORD} -gt 128 ]]; then
      warn "Password must be 8-128 chars."
      continue
    fi
    read -r -s -p "Confirm admin password: " ADMIN_PASSWORD_CONFIRM || { printf '\n'; die "Input aborted."; }
    printf '\n'
    if [[ "$ADMIN_PASSWORD" != "$ADMIN_PASSWORD_CONFIRM" ]]; then
      warn "Passwords do not match."
      continue
    fi
    break
  done

  ok "Admin credentials configured."
}

# ---------------------------------------------------------
# 4. Generate secrets helper
# ---------------------------------------------------------
generate_secret() {
  python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32
}

# ---------------------------------------------------------
# 5. Setup .env file
# ---------------------------------------------------------
setup_env_file() {
  local env_file="${PROJECT_DIR}/.env"

  if [[ ! -f "$EXAMPLE_FILE" ]]; then
    die "Missing template: ${EXAMPLE_FILE}"
  fi

  if [[ ! -f "$env_file" ]]; then
    cp "$EXAMPLE_FILE" "$env_file"
    chmod 600 "$env_file"
    ok "Created .env from .env.example."
  else
    chmod 600 "$env_file"
    ok "Existing .env found (permissions enforced to 600)."
  fi

  # Set admin credentials
  sed -i "s/^ADMIN_USERNAME=.*/ADMIN_USERNAME='${ADMIN_USERNAME}'/" "$env_file"
  sed -i "s/^ADMIN_PASSWORD=.*/ADMIN_PASSWORD='${ADMIN_PASSWORD}'/" "$env_file"

  # Generate secrets only if they are placeholders
  if grep -q "CHANGE_ME_STRONG_DB_PASSWORD" "$env_file" 2>/dev/null; then
    local db_pass
    db_pass="$(generate_secret)"
    sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=${db_pass}/" "$env_file"
    sed -i "s#postgresql+asyncpg://ainguard:CHANGE_ME_STRONG_DB_PASSWORD@127.0.0.1:5432/ainguard#postgresql+asyncpg://ainguard:${db_pass}@127.0.0.1:5432/ainguard#" "$env_file"
    ok "Generated POSTGRES_PASSWORD."
  fi

  if grep -q "CHANGE_ME_STRONG_REDIS_PASSWORD" "$env_file" 2>/dev/null; then
    local redis_pass
    redis_pass="$(generate_secret)"
    sed -i "s/^REDIS_PASSWORD=.*/REDIS_PASSWORD=${redis_pass}/" "$env_file"
    sed -i "s#redis://:CHANGE_ME_STRONG_REDIS_PASSWORD@127.0.0.1:6379/0#redis://:${redis_pass}@127.0.0.1:6379/0#" "$env_file"
    ok "Generated REDIS_PASSWORD."
  fi

  if grep -q "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef" "$env_file" 2>/dev/null; then
    local jwt_secret
    jwt_secret="$(generate_secret)"
    sed -i "s/^JWT_SECRET_KEY=.*/JWT_SECRET_KEY=${jwt_secret}/" "$env_file"
    ok "Generated JWT_SECRET_KEY."
  fi

  if grep -q "fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210" "$env_file" 2>/dev/null; then
    local pepper
    pepper="$(generate_secret)"
    sed -i "s/^AGENT_KEY_PEPPER=.*/AGENT_KEY_PEPPER=${pepper}/" "$env_file"
    ok "Generated AGENT_KEY_PEPPER."
  fi

  # Domain / SSL settings
  if $USE_SSL; then
    sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$env_file"
    sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$env_file"
    sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${DOMAIN_NAME}\"]#" "$env_file"
    sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$env_file"
    ok "SSL/Production mode enabled for domain: ${DOMAIN_NAME}"
  else
    sed -i "s/^APP_ENV=.*/APP_ENV=development/" "$env_file"
    sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=false/" "$env_file"
    sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"http://${SERVER_IP}:8080\",\"http://127.0.0.1:8080\"]#" "$env_file"
    ok "HTTP mode enabled for IP: ${SERVER_IP}"
  fi

  ok ".env configured successfully."
}

# ---------------------------------------------------------
# 6. Install Fresh Panel
# ---------------------------------------------------------
do_install() {
  print_header
  check_docker

  if [[ ! -f "docker-compose.yml" ]]; then
    die "docker-compose.yml not found. Clone the repository first."
  fi

  prompt_domain_or_ip
  prompt_admin_credentials
  setup_env_file

  printf '\n%sBuilding and starting containers...%s\n' "$C_BOLD" "$C_RESET"
  docker compose up -d --build

  printf '\n%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '%s✅ Installation Complete!%s\n' "$C_BOLD" "$C_RESET"
  printf '%s=================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '  🌐 Access URL   : %s\n' "$ACCESS_URL"
  printf '  👤 Admin User   : %s\n' "$ADMIN_USERNAME"
  printf '  🔐 Config File  : %s/.env (chmod 600)\n' "$PROJECT_DIR"
  printf '\n%sNext steps:%s\n' "$C_CYAN" "$C_RESET"
  printf '  - View logs:  docker compose logs -f\n'
  if $USE_SSL; then
    printf '  - Setup SSL:  Run this script again → option 3 (Certificate Settings)\n'
  fi
  printf '\n'
  read -r -p "Press Enter to return to menu..." _
}

# ---------------------------------------------------------
# 7. Update Existing Panel
# ---------------------------------------------------------
do_update() {
  print_header
  check_docker

  if [[ ! -f "docker-compose.yml" ]]; then
    die "docker-compose.yml not found. Are you in the project directory?"
  fi

  printf '\n%sUpdating AI Network Guardian...%s\n' "$C_BOLD" "$C_RESET"
  docker compose pull 2>/dev/null || info "Pull skipped (local build)."
  docker compose up -d --build

  ok "Panel updated and restarted."
  read -r -p "Press Enter to return to menu..." _
}

# ---------------------------------------------------------
# 8. Certificate Settings
# ---------------------------------------------------------
do_cert_settings() {
  print_header
  printf '\n%s--- Certificate (SSL) Management ---%s\n' "$C_BOLD" "$C_RESET"
  printf '  1) Request new SSL certificate (Certbot)\n'
  printf '  2) Renew existing certificates\n'
  printf '  3) Change domain / reissue certificate\n'
  printf '  4) Back to main menu\n\n'
  read -r -p "Select [1-4]: " cert_choice || die "Input aborted."

  case "$cert_choice" in
    1)
      read -r -p "Enter domain for SSL (e.g., ai.network.allaiaccount.com): " CERT_DOMAIN || die "Input aborted."
      if [[ -z "$CERT_DOMAIN" ]]; then
        die "Domain cannot be empty."
      fi

      if ! command -v certbot >/dev/null 2>&1; then
        info "Installing certbot..."
        apt-get update -qq && apt-get install -y -qq certbot python3-certbot-nginx 2>/dev/null || \
        yum install -y certbot python3-certbot-nginx 2>/dev/null || \
        die "Failed to install certbot. Install manually: https://certbot.eff.org/"
      fi

      info "Requesting certificate for ${CERT_DOMAIN}..."
      certbot certonly --nginx -d "${CERT_DOMAIN}" --non-interactive --agree-tos --email "admin@${CERT_DOMAIN}" || \
      die "Certbot failed. Check DNS A record points to this server IP."

      mkdir -p /etc/ainguard/certs
      cp "/etc/letsencrypt/live/${CERT_DOMAIN}/fullchain.pem" /etc/ainguard/certs/fullchain.pem
      cp "/etc/letsencrypt/live/${CERT_DOMAIN}/privkey.pem" /etc/ainguard/certs/privkey.pem
      chmod 644 /etc/ainguard/certs/fullchain.pem
      chmod 600 /etc/ainguard/certs/privkey.pem

      # Update .env for production SSL
      if [[ -f "$ENV_FILE" ]]; then
        sed -i "s/^APP_ENV=.*/APP_ENV=production/" "$ENV_FILE"
        sed -i "s/^COOKIE_SECURE=.*/COOKIE_SECURE=true/" "$ENV_FILE"
        sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${CERT_DOMAIN}\"]#" "$ENV_FILE"
        sed -i "s#^NGINX_CERTS_DIR=.*#NGINX_CERTS_DIR=/etc/ainguard/certs#" "$ENV_FILE"
        ok ".env updated for production SSL."
      fi

      docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
      ok "SSL certificate installed and panel restarted with HTTPS."
      ;;
    2)
      info "Renewing all certificates..."
      certbot renew --quiet || warn "Renewal completed with warnings."
      docker compose -f docker-compose.yml -f docker-compose.prod.yml restart nginx 2>/dev/null || true
      ok "Certificates renewed."
      ;;
    3)
      read -r -p "Enter new domain: " NEW_DOMAIN || die "Input aborted."
      if [[ -z "$NEW_DOMAIN" ]]; then
        die "Domain cannot be empty."
      fi
      info "Reissuing certificate for ${NEW_DOMAIN}..."
      certbot certonly --nginx -d "${NEW_DOMAIN}" --non-interactive --agree-tos --force-renewal --email "admin@${NEW_DOMAIN}" || \
      die "Reissue failed."

      cp "/etc/letsencrypt/live/${NEW_DOMAIN}/fullchain.pem" /etc/ainguard/certs/fullchain.pem
      cp "/etc/letsencrypt/live/${NEW_DOMAIN}/privkey.pem" /etc/ainguard/certs/privkey.pem
      chmod 644 /etc/ainguard/certs/fullchain.pem
      chmod 600 /etc/ainguard/certs/privkey.pem

      if [[ -f "$ENV_FILE" ]]; then
        sed -i "s#^CORS_ORIGINS=.*#CORS_ORIGINS=[\"https://${NEW_DOMAIN}\"]#" "$ENV_FILE"
        ok ".env updated for new domain."
      fi

      docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
      ok "Certificate reissued for ${NEW_DOMAIN}."
      ;;
    4)
      return
      ;;
    *)
      die "Invalid selection."
      ;;
  esac

  read -r -p "Press Enter to return to menu..." _
}

# ---------------------------------------------------------
# 9. Install Monitoring Agent (Node)
# ---------------------------------------------------------
do_install_agent() {
  print_header
  check_docker

  printf '\n%s--- Monitoring Agent Installation ---%s\n' "$C_BOLD" "$C_RESET"
  read -r -p "Backend URL (e.g., http://127.0.0.1:8080 or https://ai.network.allaiaccount.com): " BACKEND_URL || die "Input aborted."
  read -r -p "Node Server ID (e.g., node-local-01): " SERVER_ID || die "Input aborted."
  read -r -s -p "Agent Token (leave blank to generate): " AGENT_TOKEN || die "Input aborted."
  printf '\n'
  if [[ -z "$AGENT_TOKEN" ]]; then
    AGENT_TOKEN="agk_$(generate_secret)"
    ok "Generated agent token: ${AGENT_TOKEN}"
  fi

  if [[ ! -f "scripts/install-node.sh" ]]; then
    die "scripts/install-node.sh not found."
  fi

  # Export for the node installer
  export AINGUARD_BACKEND_URL="${BACKEND_URL}"
  export AINGUARD_SERVER_ID="${SERVER_ID}"
  export AINGUARD_AGENT_TOKEN="${AGENT_TOKEN}"
  export AINGUARD_NONINTERACTIVE_STDIN=1

  sudo bash scripts/install-node.sh --sync-env || \
  die "Node installation failed."

  ok "Monitoring agent installed and connected to ${BACKEND_URL}."
  read -r -p "Press Enter to return to menu..." _
}

# ---------------------------------------------------------
# Main Menu
# ---------------------------------------------------------
main_menu() {
  while true; do
    print_header
    printf '  %s1.%s Install Fresh Panel\n' "$C_BOLD" "$C_RESET"
    printf '  %s2.%s Update Existing Panel\n' "$C_BOLD" "$C_RESET"
    printf '  %s3.%s Certificate Settings (SSL / Certbot)\n' "$C_BOLD" "$C_RESET"
    printf '  %s4.%s Install Monitoring Agent (Node)\n' "$C_BOLD" "$C_RESET"
    printf '  %s5.%s Exit\n\n' "$C_BOLD" "$C_RESET"
    read -r -p "Select option [1-5]: " choice || die "Input aborted."

    case "$choice" in
      1) do_install ;;
      2) do_update ;;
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
  done
}

# ---------------------------------------------------------
# Entry Point
# ---------------------------------------------------------
if [[ "${BASH_SOURCE[0]:-}" == "${0}" ]]; then
  main_menu "$@"
fi