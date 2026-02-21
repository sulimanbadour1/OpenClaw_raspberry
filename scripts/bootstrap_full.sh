#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ENV_FILE=".env"
SETUP_ARGS=()

usage() {
  cat <<'EOF'
Usage: bootstrap_full.sh [options]

Options:
  --env-file <path>   Env file to apply (default: ./.env)
  --setup-arg <arg>   Pass-through arg to setup_pi_openclaw.sh (repeatable)
  -h, --help          Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --env-file)
      ENV_FILE="${2:-}"
      shift
      ;;
    --setup-arg)
      SETUP_ARGS+=("${2:-}")
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 2
      ;;
  esac
  shift
done

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "Missing env file: ${ENV_FILE}" >&2
  exit 1
fi

"${SCRIPT_DIR}/setup_pi_openclaw.sh" "${SETUP_ARGS[@]}"
"${SCRIPT_DIR}/configure_env.sh" --env-file "${ENV_FILE}" --restart-gateway
"${SCRIPT_DIR}/stack.sh" restart
"${SCRIPT_DIR}/healthcheck.sh"

cat <<'EOF'

Bootstrap complete.
You can now test:
  openclaw agent --session-id smoke --message "reply with ok"
EOF

