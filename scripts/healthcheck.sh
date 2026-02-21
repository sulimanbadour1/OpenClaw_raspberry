#!/usr/bin/env bash
set -euo pipefail

PASS_COUNT=0
WARN_COUNT=0
FAIL_COUNT=0

print_line() {
  local status="$1"
  local name="$2"
  local detail="$3"
  printf "%-6s %-30s %s\n" "${status}" "${name}" "${detail}"
}

pass() {
  PASS_COUNT=$((PASS_COUNT + 1))
  print_line "PASS" "$1" "$2"
}

warn() {
  WARN_COUNT=$((WARN_COUNT + 1))
  print_line "WARN" "$1" "$2"
}

fail() {
  FAIL_COUNT=$((FAIL_COUNT + 1))
  print_line "FAIL" "$1" "$2"
}

check_cmd() {
  local cmd="$1"
  local name="$2"
  if command -v "${cmd}" >/dev/null 2>&1; then
    pass "${name}" "$(command -v "${cmd}")"
  else
    fail "${name}" "missing command: ${cmd}"
  fi
}

check_service_user() {
  local svc="$1"
  local name="$2"
  if ! command -v systemctl >/dev/null 2>&1; then
    warn "${name}" "systemctl unavailable"
    return
  fi
  if systemctl --user is-active --quiet "${svc}"; then
    pass "${name}" "active"
  else
    warn "${name}" "not active"
  fi
}

check_service_system() {
  local svc="$1"
  local name="$2"
  if ! command -v systemctl >/dev/null 2>&1; then
    warn "${name}" "systemctl unavailable"
    return
  fi
  if systemctl is-active --quiet "${svc}"; then
    pass "${name}" "active"
  else
    warn "${name}" "not active"
  fi
}

check_port() {
  local port="$1"
  local name="$2"
  if ! command -v ss >/dev/null 2>&1; then
    warn "${name}" "ss command unavailable"
    return
  fi
  if ss -lnt 2>/dev/null | grep -qE "[:.]${port}[[:space:]]"; then
    pass "${name}" "listening on ${port}"
  else
    warn "${name}" "not listening on ${port}"
  fi
}

echo "OpenClaw Pi Health Check"
echo

check_cmd openclaw "OpenClaw CLI"
check_cmd ollama "Ollama CLI"
check_cmd systemctl "systemctl"
check_cmd jq "jq"
check_cmd curl "curl"
check_cmd python3 "Python 3"

check_service_user openclaw-gateway.service "Gateway Service"
check_service_system ollama.service "Ollama Service"
check_service_system pigpiod.service "pigpio Service"

check_port 18789 "Gateway Port"
check_port 11434 "Ollama Port"

if [[ -f "${HOME}/.openclaw/workspace/WORKFLOW_AUTO.md" ]]; then
  pass "Workspace Workflow" "WORKFLOW_AUTO.md exists"
else
  warn "Workspace Workflow" "WORKFLOW_AUTO.md missing"
fi

TODAY_FILE="${HOME}/.openclaw/workspace/memory/$(date +%F).md"
if [[ -f "${TODAY_FILE}" ]]; then
  pass "Workspace Memory" "$(basename "${TODAY_FILE}") exists"
else
  warn "Workspace Memory" "$(basename "${TODAY_FILE}") missing"
fi

if openclaw health >/dev/null 2>&1; then
  pass "OpenClaw Health" "openclaw health succeeded"
else
  warn "OpenClaw Health" "openclaw health failed"
fi

if curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
  pass "Ollama API" "http://127.0.0.1:11434/api/tags reachable"
else
  warn "Ollama API" "ollama api not reachable"
fi

KEY_COUNT="$(env | awk -F= '/^[A-Z0-9_]+_API_KEY=/{count++} END{print count+0}')"
if [[ "${KEY_COUNT}" -gt 0 ]]; then
  pass "Env API Keys" "${KEY_COUNT} key(s) loaded in shell"
else
  warn "Env API Keys" "no *_API_KEY variables set in current shell"
fi

echo
echo "Summary: ${PASS_COUNT} pass, ${WARN_COUNT} warn, ${FAIL_COUNT} fail"
if [[ "${FAIL_COUNT}" -gt 0 ]]; then
  exit 2
fi
exit 0
