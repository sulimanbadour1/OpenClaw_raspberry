#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

PASS_COUNT=0
WARN_COUNT=0
FAIL_COUNT=0

pass() {
  PASS_COUNT=$((PASS_COUNT + 1))
  printf "PASS  %s\n" "$1"
}

warn() {
  WARN_COUNT=$((WARN_COUNT + 1))
  printf "WARN  %s\n" "$1"
}

fail() {
  FAIL_COUNT=$((FAIL_COUNT + 1))
  printf "FAIL  %s\n" "$1"
}

scan_for_secret_patterns() {
  local patterns=(
    "sk-[A-Za-z0-9]{20,}"
    "Bearer\\s+[A-Za-z0-9._-]{20,}"
    "-----BEGIN (RSA|OPENSSH|EC|DSA|PGP) PRIVATE KEY-----"
  )

  local pattern
  for pattern in "${patterns[@]}"; do
    if (cd "${ROOT_DIR}" && rg --hidden --glob '!.git/*' -n --pcre2 -- "${pattern}" . >/dev/null); then
      fail "potential secret material found for pattern: ${pattern}"
      (cd "${ROOT_DIR}" && rg --hidden --glob '!.git/*' -n --pcre2 -- "${pattern}" . || true)
    else
      pass "no matches for pattern: ${pattern}"
    fi
  done
}

scan_for_non_placeholder_api_values() {
  local pattern='[A-Z0-9_]+_API_KEY\s*=\s*(?!replace_me|<redacted>|\$\{?[A-Z0-9_]+\}?$)[^#\s]+'
  if (cd "${ROOT_DIR}" && rg --hidden --glob '!.git/*' -n --pcre2 -- "${pattern}" . >/dev/null); then
    fail "non-placeholder *_API_KEY assignments found"
    (cd "${ROOT_DIR}" && rg --hidden --glob '!.git/*' -n --pcre2 -- "${pattern}" . || true)
  else
    pass "no non-placeholder *_API_KEY assignments found"
  fi
}

check_sensitive_files_not_tracked() {
  if ! command -v git >/dev/null 2>&1; then
    warn "git not found; skipping tracked file sensitivity check"
    return
  fi

  local tracked
  tracked="$(git -C "${ROOT_DIR}" ls-files)"

  local sensitive_pattern='(^|/)\.env($|$)|(^|/)\.env\.[^/]+$|auth-profiles\.json$|(^|/)env\.conf$|secrets[^/]*\.json$|credentials[^/]*\.json$'
  local findings
  findings="$(printf '%s\n' "${tracked}" | grep -E "${sensitive_pattern}" | grep -vE '^\.env\.example$' || true)"

  if [[ -n "${findings}" ]]; then
    fail "sensitive files appear to be tracked"
    printf "%s\n" "${findings}"
  else
    pass "no sensitive files tracked"
  fi
}

check_gitignore_basics() {
  local gitignore="${ROOT_DIR}/.gitignore"
  if [[ ! -f "${gitignore}" ]]; then
    fail ".gitignore missing"
    return
  fi

  local required_patterns=(
    ".env"
    "__pycache__/"
    "auth-profiles.json"
    "env.conf"
  )

  local p
  for p in "${required_patterns[@]}"; do
    if grep -Fqx "${p}" "${gitignore}"; then
      pass ".gitignore contains: ${p}"
    else
      fail ".gitignore missing required pattern: ${p}"
    fi
  done
}

check_security_docs_present() {
  local required=(
    "SECURITY.md"
    "CONTRIBUTING.md"
    "docs/TROUBLESHOOTING.md"
  )
  local file
  for file in "${required[@]}"; do
    if [[ -f "${ROOT_DIR}/${file}" ]]; then
      pass "security/support doc present: ${file}"
    else
      fail "missing security/support doc: ${file}"
    fi
  done
}

main() {
  echo "Repository Security Check"
  echo
  scan_for_secret_patterns
  scan_for_non_placeholder_api_values
  check_sensitive_files_not_tracked
  check_gitignore_basics
  check_security_docs_present

  echo
  echo "Summary: ${PASS_COUNT} pass, ${WARN_COUNT} warn, ${FAIL_COUNT} fail"
  if [[ "${FAIL_COUNT}" -gt 0 ]]; then
    exit 2
  fi
}

main "$@"
