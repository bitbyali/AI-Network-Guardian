#!/usr/bin/env bash
# ==============================================================================
# AI Network Guardian — Interactive Installer & Manager (Wrapper -> install.sh)
# ==============================================================================
set -Eeuo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "${SCRIPT_DIR}/install.sh" "$@"
