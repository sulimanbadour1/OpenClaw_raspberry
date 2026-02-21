#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

timestamp() {
  date +"%Y-%m-%d %H:%M:%S"
}

log_info() {
  printf "[INFO] %s %s\n" "$(timestamp)" "$*"
}

log_warn() {
  printf "[WARN] %s %s\n" "$(timestamp)" "$*" >&2
}

log_error() {
  printf "[ERROR] %s %s\n" "$(timestamp)" "$*" >&2
}

require_cmd() {
  local cmd="$1"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    log_error "Required command not found: ${cmd}"
    return 1
  fi
}

is_pi_host() {
  local model
  model="$(tr -d '\0' </proc/device-tree/model 2>/dev/null || true)"
  [[ "${model}" == *"Raspberry Pi"* ]]
}

ensure_dir() {
  local dir="$1"
  mkdir -p "${dir}"
}

user_systemd_available() {
  systemctl --user show-environment >/dev/null 2>&1
}

