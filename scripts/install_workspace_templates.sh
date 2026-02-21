#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/common.sh
source "${SCRIPT_DIR}/common.sh"

TARGET="${HOME}/.openclaw/workspace"
FORCE=0

usage() {
  cat <<'EOF'
Usage: install_workspace_templates.sh [options]

Options:
  --target <path>   Workspace target directory (default: ~/.openclaw/workspace)
  --force           Overwrite existing files
  -h, --help        Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:-}"
      shift
      ;;
    --force) FORCE=1 ;;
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

TEMPLATES_DIR="${PROJECT_ROOT}/templates/workspace"
ensure_dir "${TARGET}"
ensure_dir "${TARGET}/memory"

copy_file() {
  local src="$1"
  local dst="$2"
  if [[ -f "${dst}" && "${FORCE}" -eq 0 ]]; then
    log_info "Keeping existing ${dst}"
    return
  fi
  cp "${src}" "${dst}"
  log_info "Installed ${dst}"
}

copy_file "${TEMPLATES_DIR}/AGENTS.md" "${TARGET}/AGENTS.md"
copy_file "${TEMPLATES_DIR}/SOUL.md" "${TARGET}/SOUL.md"
copy_file "${TEMPLATES_DIR}/USER.md" "${TARGET}/USER.md"
copy_file "${TEMPLATES_DIR}/WORKFLOW_AUTO.md" "${TARGET}/WORKFLOW_AUTO.md"
copy_file "${TEMPLATES_DIR}/MEMORY.md" "${TARGET}/MEMORY.md"

TODAY_FILE="${TARGET}/memory/$(date +%F).md"
if [[ ! -f "${TODAY_FILE}" || "${FORCE}" -eq 1 ]]; then
  cp "${TEMPLATES_DIR}/memory_daily.md" "${TODAY_FILE}"
  log_info "Installed ${TODAY_FILE}"
fi

