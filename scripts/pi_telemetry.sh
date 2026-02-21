#!/usr/bin/env bash
set -euo pipefail

INTERVAL=2
ONCE=0

usage() {
  cat <<'EOF'
Usage: pi_telemetry.sh [options]

Options:
  --interval <sec>   Refresh interval in seconds (default: 2)
  --once             Print one snapshot and exit
  -h, --help         Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --interval)
      INTERVAL="${2:-2}"
      shift
      ;;
    --once) ONCE=1 ;;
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

read_temp() {
  if command -v vcgencmd >/dev/null 2>&1; then
    vcgencmd measure_temp 2>/dev/null || true
  fi
}

read_throttled() {
  if command -v vcgencmd >/dev/null 2>&1; then
    vcgencmd get_throttled 2>/dev/null || true
  fi
}

read_clock_arm() {
  if command -v vcgencmd >/dev/null 2>&1; then
    vcgencmd measure_clock arm 2>/dev/null || true
  fi
}

read_mem() {
  awk '
    /^MemTotal:/ {t=$2}
    /^MemAvailable:/ {a=$2}
    END {
      if (t > 0) printf "mem_avail=%.0fMB/%.0fMB\n", a/1024, t/1024;
      else print "mem_avail=unknown";
    }' /proc/meminfo 2>/dev/null || echo "mem_avail=unknown"
}

snapshot() {
  local ts temp throttled clock load mem
  ts="$(date +"%Y-%m-%d %H:%M:%S")"
  temp="$(read_temp)"
  [[ -z "${temp}" ]] && temp="temp=unknown"
  throttled="$(read_throttled)"
  [[ -z "${throttled}" ]] && throttled="throttled=unknown"
  clock="$(read_clock_arm)"
  [[ -z "${clock}" ]] && clock="frequency(48)=unknown"
  load="$(uptime | sed -E 's/.*load average: //')"
  mem="$(read_mem)"
  printf "%s | %s | %s | %s | load=%s | %s\n" "${ts}" "${temp}" "${throttled}" "${clock}" "${load}" "${mem}"
}

if [[ "${ONCE}" -eq 1 ]]; then
  snapshot
  exit 0
fi

while true; do
  snapshot
  sleep "${INTERVAL}"
done

