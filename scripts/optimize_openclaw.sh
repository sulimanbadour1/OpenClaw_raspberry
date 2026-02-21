#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/common.sh
source "${SCRIPT_DIR}/common.sh"

ACTION="${1:-show}"
RESTART=0
CONTEXT_LENGTH=4096
NUM_PARALLEL=1
MAX_LOADED=1
FLASH_ATTENTION=true
KEEP_ALIVE="-1"

DROPIN_DIR="/etc/systemd/system/ollama.service.d"
DROPIN_FILE="${DROPIN_DIR}/20-openclaw-performance.conf"

usage() {
  cat <<'EOF'
Usage: optimize_openclaw.sh <show|apply|revert> [options]

Options:
  --restart                Restart ollama after apply/revert
  --context-length <int>   OLLAMA_CONTEXT_LENGTH (default: 4096)
  --num-parallel <int>     OLLAMA_NUM_PARALLEL (default: 1)
  --max-loaded <int>       OLLAMA_MAX_LOADED_MODELS (default: 1)
  --flash-attention <bool> OLLAMA_FLASH_ATTENTION true|false (default: true)
  --keep-alive <value>     OLLAMA_KEEP_ALIVE (default: -1)
  -h, --help               Show help
EOF
}

if [[ "${ACTION}" == "-h" || "${ACTION}" == "--help" ]]; then
  usage
  exit 0
fi

shift || true
while [[ $# -gt 0 ]]; do
  case "$1" in
    --restart) RESTART=1 ;;
    --context-length)
      CONTEXT_LENGTH="${2:-}"
      shift
      ;;
    --num-parallel)
      NUM_PARALLEL="${2:-}"
      shift
      ;;
    --max-loaded)
      MAX_LOADED="${2:-}"
      shift
      ;;
    --flash-attention)
      FLASH_ATTENTION="${2:-}"
      shift
      ;;
    --keep-alive)
      KEEP_ALIVE="${2:-}"
      shift
      ;;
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

show_state() {
  log_info "Current Ollama service state"
  systemctl is-active ollama.service || true
  echo
  log_info "Current drop-in (${DROPIN_FILE})"
  if [[ -f "${DROPIN_FILE}" ]]; then
    sudo cat "${DROPIN_FILE}"
  else
    echo "(not present)"
  fi
}

apply_profile() {
  log_info "Applying performance profile to ${DROPIN_FILE}"
  sudo mkdir -p "${DROPIN_DIR}"
  sudo tee "${DROPIN_FILE}" >/dev/null <<EOF
[Service]
Environment="OLLAMA_KEEP_ALIVE=${KEEP_ALIVE}"
Environment="OLLAMA_FLASH_ATTENTION=${FLASH_ATTENTION}"
Environment="OLLAMA_CONTEXT_LENGTH=${CONTEXT_LENGTH}"
Environment="OLLAMA_NUM_PARALLEL=${NUM_PARALLEL}"
Environment="OLLAMA_MAX_LOADED_MODELS=${MAX_LOADED}"
EOF
  sudo systemctl daemon-reload
  if [[ "${RESTART}" -eq 1 ]]; then
    sudo systemctl restart ollama.service
    log_info "ollama.service restarted"
  fi
  show_state
}

revert_profile() {
  if [[ -f "${DROPIN_FILE}" ]]; then
    log_info "Removing ${DROPIN_FILE}"
    sudo rm -f "${DROPIN_FILE}"
  else
    log_info "No performance drop-in to remove"
  fi
  sudo systemctl daemon-reload
  if [[ "${RESTART}" -eq 1 ]]; then
    sudo systemctl restart ollama.service
    log_info "ollama.service restarted"
  fi
  show_state
}

case "${ACTION}" in
  show)
    show_state
    ;;
  apply)
    apply_profile
    ;;
  revert)
    revert_profile
    ;;
  *)
    log_error "Invalid action: ${ACTION}"
    usage
    exit 2
    ;;
esac

