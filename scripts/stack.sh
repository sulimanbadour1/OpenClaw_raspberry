#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/common.sh
source "${SCRIPT_DIR}/common.sh"

ACTION="status"
COMPONENT="all"
FOLLOW=0

usage() {
  cat <<'EOF'
Usage: stack.sh <start|stop|restart|status|logs> [all|gateway|ollama] [--follow]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    start|stop|restart|status|logs)
      ACTION="$1"
      ;;
    all|gateway|ollama)
      COMPONENT="$1"
      ;;
    --follow)
      FOLLOW=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      log_error "Unknown argument: $1"
      usage
      exit 2
      ;;
  esac
  shift
done

is_valid_component() {
  [[ "$1" == "all" || "$1" == "gateway" || "$1" == "ollama" ]]
}

if ! is_valid_component "${COMPONENT}"; then
  log_error "Invalid component: ${COMPONENT}"
  usage
  exit 2
fi

if [[ "${ACTION}" != "logs" && "${FOLLOW}" -eq 1 ]]; then
  log_warn "--follow is only used with logs; ignoring"
  FOLLOW=0
fi

if [[ "${ACTION}" == "logs" && "${COMPONENT}" == "all" && "${FOLLOW}" -eq 1 ]]; then
  log_error "Use logs with --follow on a single component (gateway or ollama)"
  exit 2
fi

svc_gateway() {
  local op="$1"
  systemctl --user "${op}" openclaw-gateway.service
}

svc_ollama() {
  local op="$1"
  sudo systemctl "${op}" ollama.service
}

status_gateway() {
  systemctl --user is-active openclaw-gateway.service || true
}

status_ollama() {
  systemctl is-active ollama.service || true
}

logs_gateway() {
  if [[ "${FOLLOW}" -eq 1 ]]; then
    journalctl --user -u openclaw-gateway.service -f
  else
    journalctl --user -u openclaw-gateway.service -n 120 --no-pager
  fi
}

logs_ollama() {
  if [[ "${FOLLOW}" -eq 1 ]]; then
    sudo journalctl -u ollama.service -f
  else
    sudo journalctl -u ollama.service -n 120 --no-pager
  fi
}

case "${ACTION}" in
  start|stop|restart)
    if [[ "${COMPONENT}" == "all" || "${COMPONENT}" == "ollama" ]]; then
      svc_ollama "${ACTION}"
      log_info "ollama.service ${ACTION} completed"
    fi
    if [[ "${COMPONENT}" == "all" || "${COMPONENT}" == "gateway" ]]; then
      svc_gateway "${ACTION}"
      log_info "openclaw-gateway.service ${ACTION} completed"
    fi
    ;;
  status)
    if [[ "${COMPONENT}" == "all" || "${COMPONENT}" == "gateway" ]]; then
      printf "gateway: %s\n" "$(status_gateway)"
    fi
    if [[ "${COMPONENT}" == "all" || "${COMPONENT}" == "ollama" ]]; then
      printf "ollama : %s\n" "$(status_ollama)"
    fi
    ;;
  logs)
    if [[ "${COMPONENT}" == "all" || "${COMPONENT}" == "gateway" ]]; then
      logs_gateway
    fi
    if [[ "${COMPONENT}" == "all" || "${COMPONENT}" == "ollama" ]]; then
      logs_ollama
    fi
    ;;
  *)
    log_error "Invalid action: ${ACTION}"
    usage
    exit 2
    ;;
esac
