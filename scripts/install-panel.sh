#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — Interactive One-Click Panel Installer
# Repository: https://github.com/bitbyali/ai-network-guardian
#
# Responsibilities:
#   1. Verify Docker Engine and Docker Compose v2+ availability.
#   2. Resolve repository directory (or clone if invoked standalone via curl).
#   3. Prompt interactively for initial ADMIN_USERNAME and hidden ADMIN_PASSWORD
#      (with confirmation).
#   4. Create .env from .env.example if absent, enforce chmod 600, safely escape
#      ADMIN_USERNAME / ADMIN_PASSWORD for both Docker Compose and python-dotenv,
#      and generate cryptographic secrets ONLY when unset or still at template
#      placeholder defaults.
#   5. Launch the isolated stack via: docker compose up -d --build
# ==============================================================================

set -Eeuo pipefail
umask 077

REPO_URL="${AINGUARD_REPO_URL:-https://github.com/bitbyali/ai-network-guardian.git}"
DEFAULT_CLONE_DIR="${AINGUARD_INSTALL_DIR:-ai-network-guardian}"

# Template placeholders from .env.example (replaced on first run; real values are never overwritten)
PLACEHOLDER_PG_PASS="CHANGE_ME_STRONG_DB_PASSWORD"
PLACEHOLDER_REDIS_PASS="CHANGE_ME_STRONG_REDIS_PASSWORD"
PLACEHOLDER_JWT_SECRET="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
PLACEHOLDER_PEPPER="fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210"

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

# ------------------------------------------------------------------------------
# 1. Verify Docker & Docker Compose v2+
# ------------------------------------------------------------------------------
check_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    die "'docker' CLI was not found. Install Docker Engine first: https://docs.docker.com/engine/install/"
  fi

  if ! docker compose version >/dev/null 2>&1; then
    die "'docker compose' (Compose v2+ plugin) is not available. Install docker-compose-plugin: https://docs.docker.com/compose/install/"
  fi

  local raw_ver major_ver
  raw_ver="$(docker compose version --short 2>/dev/null || docker compose version)"
  raw_ver="${raw_ver##*version }"
  raw_ver="${raw_ver#v}"
  major_ver="${raw_ver%%.*}"

  if [[ ! "$major_ver" =~ ^[0-9]+$ ]] || (( major_ver < 2 )); then
    die "Docker Compose v2+ is required (detected: '${raw_ver}'). Please upgrade Docker Compose."
  fi

  if ! docker info >/dev/null 2>&1; then
    die "Docker daemon is not reachable or current user lacks permission. Ensure Docker is running (e.g., 'sudo systemctl start docker') or run with appropriate privileges."
  fi

  ok "Docker and Docker Compose (v${raw_ver}) verified."
}

# ------------------------------------------------------------------------------
# 2. Resolve Project Directory (local checkout or standalone clone)
# ------------------------------------------------------------------------------
resolve_project_dir() {
  local script_source="${BASH_SOURCE[0]:-}"
  if [[ -n "$script_source" && -f "$script_source" ]]; then
    local candidate
    candidate="$(cd "$(dirname "$script_source")/.." && pwd)"
    if [[ -f "$candidate/docker-compose.yml" && -f "$candidate/.env.example" ]]; then
      PROJECT_DIR="$candidate"
      return
    fi
  fi

  if [[ -f "./docker-compose.yml" && -f "./.env.example" ]]; then
    PROJECT_DIR="$(pwd)"
    return
  fi

  if [[ -f "./${DEFAULT_CLONE_DIR}/docker-compose.yml" && -f "./${DEFAULT_CLONE_DIR}/.env.example" ]]; then
    PROJECT_DIR="$(cd "./${DEFAULT_CLONE_DIR}" && pwd)"
    return
  fi

  if ! command -v git >/dev/null 2>&1; then
    die "Repository files not found in current directory and 'git' is not installed to clone ${REPO_URL}."
  fi

  info "Cloning AI Network Guardian into ./${DEFAULT_CLONE_DIR} ..."
  git clone "$REPO_URL" "$DEFAULT_CLONE_DIR"
  PROJECT_DIR="$(cd "$DEFAULT_CLONE_DIR" && pwd)"
}

# ------------------------------------------------------------------------------
# 3. Interactive TTY Setup & Admin Credential Prompts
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
  die "Interactive terminal required to prompt for ADMIN_USERNAME and ADMIN_PASSWORD."
}

prompt_admin_credentials() {
  local username="" password="" password_confirm=""

  printf '\n%s--- Panel Administrator Credentials ---%s\n' "$C_BOLD" "$C_RESET"
  printf 'Configure the initial administrator account (stored in .env with chmod 600).\n\n'

  while true; do
    read -r -p "Admin username (3-64 chars, no spaces): " username || die "Input aborted."
    # Trim leading/trailing whitespace
    username="${username#"${username%%[![:space:]]*}"}"
    username="${username%"${username##*[![:space:]]}"}"

    if [[ -z "$username" ]]; then
      warn "ADMIN_USERNAME cannot be empty."
      continue
    fi
    if [[ "$username" =~ [[:space:][:cntrl:]] ]]; then
      warn "ADMIN_USERNAME cannot contain spaces or control characters."
      continue
    fi
    if (( ${#username} < 3 || ${#username} > 64 )); then
      warn "ADMIN_USERNAME must be between 3 and 64 characters."
      continue
    fi
    break
  done

  while true; do
    read -r -s -p "Admin password (8-128 chars): " password || { printf '\n'; die "Input aborted."; }
    printf '\n'

    if [[ -z "$password" ]]; then
      warn "ADMIN_PASSWORD cannot be empty."
      continue
    fi
    if [[ "$password" == *$'\n'* || "$password" == *$'\r'* ]]; then
      warn "ADMIN_PASSWORD cannot contain newline characters."
      continue
    fi
    if (( ${#password} < 8 || ${#password} > 128 )); then
      warn "ADMIN_PASSWORD must be between 8 and 128 characters."
      continue
    fi

    read -r -s -p "Confirm admin password: " password_confirm || { printf '\n'; die "Input aborted."; }
    printf '\n'

    if [[ "$password" != "$password_confirm" ]]; then
      warn "Passwords do not match. Please try again."
      continue
    fi
    break
  done

  PROMPTED_ADMIN_USERNAME="$username"
  PROMPTED_ADMIN_PASSWORD="$password"
}

# ------------------------------------------------------------------------------
# 4. Safe .env Helpers (No sed regex injection; literal single-quote escaping)
# ------------------------------------------------------------------------------
# Single-quoted .env format ('...') preserves $, #, !, &, ", \, spaces, and =
# identically in both Docker Compose (compose-go) and python-dotenv, with ' -> \'.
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

  KEY="$key" VAL="$raw_value" awk '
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
  ' "$file" > "$tmp_file"

  chmod 600 "$tmp_file"
  mv -f "$tmp_file" "$file"
  chmod 600 "$file"
}

remove_env_key() {
  local key="$1"
  local file="$2"
  local tmp_file="${file}.tmp.$$"

  KEY="$key" awk '
    {
      if ($0 !~ /^[[:space:]]*#/) {
        line = $0
        sub(/^[[:space:]]*export[[:space:]]+/, "", line)
        eq = index(line, "=")
        if (eq > 0) {
          k = substr(line, 1, eq - 1)
          gsub(/^[[:space:]]+|[[:space:]]+$/, "", k)
          if (k == ENVIRON["KEY"]) {
            next
          }
        }
      }
      print $0
    }
  ' "$file" > "$tmp_file"

  chmod 600 "$tmp_file"
  mv -f "$tmp_file" "$file"
  chmod 600 "$file"
}

generate_hex_32() {
  local hex=""
  if command -v openssl >/dev/null 2>&1; then
    hex="$(openssl rand -hex 32)"
  elif command -v python3 >/dev/null 2>&1; then
    hex="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  elif [[ -r /dev/urandom ]]; then
    hex="$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n\r\t')"
  fi

  if [[ ! "$hex" =~ ^[0-9a-fA-F]{64}$ ]]; then
    die "Failed to generate a 32-byte cryptographic hex secret (install openssl or python3)."
  fi
  printf '%s' "$hex" | tr 'A-F' 'a-f'
}

configure_env_file() {
  local env_file="${PROJECT_DIR}/.env"
  local example_file="${PROJECT_DIR}/.env.example"

  if [[ ! -f "$example_file" ]]; then
    die "Missing template file: ${example_file}"
  fi

  if [[ ! -f "$env_file" ]]; then
    cp "$example_file" "$env_file"
    chmod 600 "$env_file"
    ok "Created .env from .env.example with permissions 600."
  else
    chmod 600 "$env_file"
    ok "Found existing .env (enforced chmod 600)."
  fi

  # Remove legacy duplicate keys if upgrading an older .env so ADMIN_* is unambiguous
  remove_env_key "INITIAL_ADMIN_USERNAME" "$env_file"
  remove_env_key "INITIAL_ADMIN_PASSWORD" "$env_file"

  # Write interactive ADMIN_USERNAME and ADMIN_PASSWORD safely
  set_env_raw "ADMIN_USERNAME" "$(format_env_single_quoted "$PROMPTED_ADMIN_USERNAME")" "$env_file"
  set_env_raw "ADMIN_PASSWORD" "$(format_env_single_quoted "$PROMPTED_ADMIN_PASSWORD")" "$env_file"
  ok "Saved ADMIN_USERNAME and ADMIN_PASSWORD in .env."

  # Generate secrets ONLY when unset/empty or still equal to .env.example placeholders
  local pg_pass pg_user pg_host pg_port pg_db db_url
  pg_pass="$(get_env_unquoted "POSTGRES_PASSWORD" "$env_file")"
  if [[ -z "$pg_pass" || "$pg_pass" == "$PLACEHOLDER_PG_PASS" ]]; then
    pg_pass="$(generate_hex_32)"
    set_env_raw "POSTGRES_PASSWORD" "$pg_pass" "$env_file"
    ok "Generated random POSTGRES_PASSWORD."
  else
    info "Preserving existing POSTGRES_PASSWORD in .env."
  fi

  db_url="$(get_env_unquoted "DATABASE_URL" "$env_file")"
  if [[ -z "$db_url" || "$db_url" == *"$PLACEHOLDER_PG_PASS"* ]]; then
    pg_user="$(get_env_unquoted "POSTGRES_USER" "$env_file")"
    pg_host="$(get_env_unquoted "POSTGRES_HOST" "$env_file")"
    pg_port="$(get_env_unquoted "POSTGRES_PORT" "$env_file")"
    pg_db="$(get_env_unquoted "POSTGRES_DB" "$env_file")"
    set_env_raw "DATABASE_URL" "postgresql+asyncpg://${pg_user:-ainguard}:${pg_pass}@${pg_host:-127.0.0.1}:${pg_port:-5432}/${pg_db:-ainguard}" "$env_file"
  fi

  local redis_pass redis_host redis_port redis_url
  redis_pass="$(get_env_unquoted "REDIS_PASSWORD" "$env_file")"
  if [[ -z "$redis_pass" || "$redis_pass" == "$PLACEHOLDER_REDIS_PASS" ]]; then
    redis_pass="$(generate_hex_32)"
    set_env_raw "REDIS_PASSWORD" "$redis_pass" "$env_file"
    ok "Generated random REDIS_PASSWORD."
  else
    info "Preserving existing REDIS_PASSWORD in .env."
  fi

  redis_url="$(get_env_unquoted "REDIS_URL" "$env_file")"
  if [[ -z "$redis_url" || "$redis_url" == *"$PLACEHOLDER_REDIS_PASS"* ]]; then
    redis_host="$(get_env_unquoted "REDIS_HOST" "$env_file")"
    redis_port="$(get_env_unquoted "REDIS_PORT" "$env_file")"
    set_env_raw "REDIS_URL" "redis://:${redis_pass}@${redis_host:-127.0.0.1}:${redis_port:-6379}/0" "$env_file"
  fi

  local jwt_secret
  jwt_secret="$(get_env_unquoted "JWT_SECRET_KEY" "$env_file")"
  if [[ -z "$jwt_secret" || "$jwt_secret" == "$PLACEHOLDER_JWT_SECRET" ]]; then
    set_env_raw "JWT_SECRET_KEY" "$(generate_hex_32)" "$env_file"
    ok "Generated random JWT_SECRET_KEY."
  else
    info "Preserving existing JWT_SECRET_KEY in .env."
  fi

  local agent_pepper
  agent_pepper="$(get_env_unquoted "AGENT_KEY_PEPPER" "$env_file")"
  if [[ -z "$agent_pepper" || "$agent_pepper" == "$PLACEHOLDER_PEPPER" ]]; then
    set_env_raw "AGENT_KEY_PEPPER" "$(generate_hex_32)" "$env_file"
    ok "Generated random AGENT_KEY_PEPPER (32-byte hex)."
  else
    info "Preserving existing AGENT_KEY_PEPPER in .env."
  fi
}

# ------------------------------------------------------------------------------
# 5. Launch Stack & Print Summary
# ------------------------------------------------------------------------------
main() {
  printf '\n%s🛡️  AI Network Guardian — One-Click Panel Installer%s\n\n' "$C_BOLD" "$C_RESET"

  if [[ "${AINGUARD_SKIP_DOCKER_CHECK:-0}" != "1" ]]; then
    check_docker
  fi
  resolve_project_dir
  info "Project directory: ${PROJECT_DIR}"

  attach_interactive_input
  prompt_admin_credentials
  configure_env_file

  local http_port
  http_port="$(get_env_unquoted "NGINX_HTTP_PORT" "${PROJECT_DIR}/.env")"
  http_port="${http_port:-8080}"

  if [[ "${AINGUARD_SKIP_COMPOSE_UP:-0}" != "1" ]]; then
    printf '\n'
    info "Building and starting AI Network Guardian containers..."
    (
      cd "$PROJECT_DIR"
      docker compose up -d --build
    )
  fi

  printf '\n%s======================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '%s✅ AI Network Guardian Panel is deployed!%s\n' "$C_BOLD" "$C_RESET"
  printf '%s======================================================================%s\n' "$C_GREEN" "$C_RESET"
  printf '  🌐 Local Gateway URL : http://127.0.0.1:%s\n' "$http_port"
  printf '  👤 Admin Username    : %s\n' "$PROMPTED_ADMIN_USERNAME"
  printf '  🔐 Configuration     : %s/.env (permissions: 600)\n\n' "$PROJECT_DIR"
  printf '  💡 Updating credentials later:\n'
  printf '     ADMIN_USERNAME and ADMIN_PASSWORD are stored in %s/.env.\n' "$PROJECT_DIR"
  printf '     You can edit them directly inside .env at any time (keep single quotes\n'
  printf '     around ADMIN_PASSWORD) and apply changes by running:\n'
  printf '       cd "%s" && docker compose up -d\n' "$PROJECT_DIR"
  printf '%s======================================================================%s\n' "$C_GREEN" "$C_RESET"
}

main "$@"
