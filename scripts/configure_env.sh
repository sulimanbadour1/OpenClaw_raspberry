#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/common.sh
source "${SCRIPT_DIR}/common.sh"

ENV_FILE=".env"
WRITE_BASHRC=1
RESTART_GATEWAY=0

usage() {
  cat <<'EOF'
Usage: configure_env.sh [options]

Options:
  --env-file <path>     Source .env file (default: ./.env)
  --no-bashrc           Do not write managed exports into ~/.bashrc
  --restart-gateway     Restart openclaw-gateway.service after writing env
  -h, --help            Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --env-file)
      ENV_FILE="${2:-}"
      shift
      ;;
    --no-bashrc) WRITE_BASHRC=0 ;;
    --restart-gateway) RESTART_GATEWAY=1 ;;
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

if [[ ! -f "${ENV_FILE}" ]]; then
  log_error "Missing env file: ${ENV_FILE}"
  exit 1
fi

declare -A KV
SORTED_KEYS=()

while IFS= read -r raw; do
  line="${raw#"${raw%%[![:space:]]*}"}"
  [[ -z "${line}" || "${line}" == \#* ]] && continue
  [[ "${line}" != *=* ]] && continue
  k="${line%%=*}"
  v="${line#*=}"
  k="$(echo "${k}" | xargs)"
  v="${v%"${v##*[![:space:]]}"}"
  v="${v#\"}"
  v="${v%\"}"
  v="${v#\'}"
  v="${v%\'}"
  if [[ "${k}" =~ ^[A-Z0-9_]+_API_KEY$ ]]; then
    KV["${k}"]="${v}"
  fi
done < "${ENV_FILE}"

FOUND=0
for key in "${!KV[@]}"; do
  if [[ -n "${KV[${key}]}" ]]; then
    FOUND=1
    break
  fi
done

if [[ "${FOUND}" -eq 0 ]]; then
  log_error "No *_API_KEY values found in ${ENV_FILE}"
  exit 1
fi

mapfile -t SORTED_KEYS < <(printf '%s\n' "${!KV[@]}" | sort)

OVERRIDE_DIR="${HOME}/.config/systemd/user/openclaw-gateway.service.d"
OVERRIDE_FILE="${OVERRIDE_DIR}/env.conf"
ensure_dir "${OVERRIDE_DIR}"

{
  echo "[Service]"
  for key in "${SORTED_KEYS[@]}"; do
    val="${KV[${key}]}"
    [[ -z "${val}" ]] && continue
    escaped="${val//\\/\\\\}"
    escaped="${escaped//\"/\\\"}"
    escaped="${escaped//%/%%}"
    printf 'Environment="%s=%s"\n' "${key}" "${escaped}"
  done
} > "${OVERRIDE_FILE}"
chmod 600 "${OVERRIDE_FILE}"
log_info "Wrote ${OVERRIDE_FILE}"

if [[ "${WRITE_BASHRC}" -eq 1 ]]; then
  BASHRC="${HOME}/.bashrc"
  BEGIN_MARKER="# >>> open_claw_raspberry env >>>"
  END_MARKER="# <<< open_claw_raspberry env <<<"
  TMP="$(mktemp)"

  if [[ -f "${BASHRC}" ]]; then
    awk -v b="${BEGIN_MARKER}" -v e="${END_MARKER}" '
      $0 == b { skip=1; next }
      $0 == e { skip=0; next }
      skip != 1 { print $0 }
    ' "${BASHRC}" > "${TMP}"
  fi

  {
    [[ -s "${TMP}" ]] && cat "${TMP}"
    echo "${BEGIN_MARKER}"
    for key in "${SORTED_KEYS[@]}"; do
      val="${KV[${key}]}"
      [[ -z "${val}" ]] && continue
      printf 'export %s=%q\n' "${key}" "${val}"
    done
    echo "${END_MARKER}"
  } > "${BASHRC}"
  rm -f "${TMP}"
  log_info "Updated ${BASHRC} managed block"
fi

if user_systemd_available; then
  systemctl --user daemon-reload
  if [[ "${RESTART_GATEWAY}" -eq 1 ]]; then
    systemctl --user restart openclaw-gateway.service
    log_info "Restarted openclaw-gateway.service"
  fi
else
  log_warn "User systemd session is unavailable; run daemon-reload manually later"
fi

log_info "Environment configuration complete"
