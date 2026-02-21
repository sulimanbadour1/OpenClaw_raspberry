#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/common.sh
source "${SCRIPT_DIR}/common.sh"

SKIP_APT=0
SKIP_OLLAMA=0
SKIP_PY_DEPS=0
TRY_INSTALL_OPENCLAW=0

usage() {
  cat <<'EOF'
Usage: setup_pi_openclaw.sh [options]

Options:
  --skip-apt               Skip apt package installation
  --skip-ollama            Skip Ollama installation/start
  --skip-py-deps           Skip optional Python dependency install
  --try-install-openclaw   Attempt OpenClaw install via pnpm
  -h, --help               Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-apt) SKIP_APT=1 ;;
    --skip-ollama) SKIP_OLLAMA=1 ;;
    --skip-py-deps) SKIP_PY_DEPS=1 ;;
    --try-install-openclaw) TRY_INSTALL_OPENCLAW=1 ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      log_error "Unknown option: $1"
      usage
      exit 2
      ;;
  esac
  shift
done

log_info "Starting OpenClaw Pi bootstrap"
if is_pi_host; then
  log_info "Raspberry Pi host detected"
else
  log_warn "Not running on a detected Raspberry Pi host"
fi

if [[ "${SKIP_APT}" -eq 0 ]]; then
  require_cmd apt-get
  require_cmd sudo
  log_info "Installing OS packages"
  sudo apt-get update
  sudo apt-get install -y \
    curl ca-certificates git jq python3 python3-pip python3-venv python3-tk \
    i2c-tools pigpio

  # Optional Python packages (names differ across releases).
  for pkg in python3-pigpio python3-smbus; do
    if ! sudo apt-get install -y "${pkg}"; then
      log_warn "Optional package not installed: ${pkg}"
    fi
  done
fi

if [[ "${SKIP_OLLAMA}" -eq 0 ]]; then
  if ! command -v ollama >/dev/null 2>&1; then
    log_info "Installing Ollama"
    curl -fsSL https://ollama.com/install.sh | sh
  else
    log_info "Ollama already installed"
  fi

  if command -v systemctl >/dev/null 2>&1; then
    log_info "Ensuring ollama.service is enabled"
    sudo systemctl enable --now ollama || log_warn "Could not enable/start ollama.service"
  fi
fi

if ! command -v openclaw >/dev/null 2>&1; then
  if [[ "${TRY_INSTALL_OPENCLAW}" -eq 1 ]]; then
    if command -v pnpm >/dev/null 2>&1; then
      log_info "Attempting OpenClaw install via pnpm"
      pnpm add -g openclaw || log_warn "Automatic OpenClaw install failed"
    else
      log_warn "pnpm is missing, cannot auto-install OpenClaw"
    fi
  fi
fi

if ! command -v openclaw >/dev/null 2>&1; then
  log_warn "OpenClaw CLI not found. Install it before continuing:"
  log_warn "  pnpm add -g openclaw"
else
  log_info "OpenClaw CLI found"
fi

log_info "Installing workspace templates"
"${SCRIPT_DIR}/install_workspace_templates.sh" --target "${HOME}/.openclaw/workspace"

if [[ "${SKIP_PY_DEPS}" -eq 0 ]]; then
  if command -v pip3 >/dev/null 2>&1; then
    log_info "Installing optional Python dependencies (best effort)"
    pip3 install --user -r "${PROJECT_ROOT}/requirements.txt" || log_warn "Optional pip install failed"
  fi
fi

if command -v systemctl >/dev/null 2>&1; then
  sudo systemctl enable --now pigpiod || log_warn "Could not enable/start pigpiod"
fi

if id -nG | grep -qw gpio; then
  log_info "User is in gpio group"
else
  log_warn "User is not in gpio group"
fi

if id -nG | grep -qw i2c; then
  log_info "User is in i2c group"
else
  log_warn "User is not in i2c group"
fi

cat <<'EOF'

Bootstrap completed.
Next steps:
1) Copy .env.example -> .env and add API keys
2) Run: ./scripts/configure_env.sh --env-file .env
3) Run: ./scripts/stack.sh restart
4) Run: ./scripts/healthcheck.sh
EOF

