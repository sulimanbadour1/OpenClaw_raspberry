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

check_required_files() {
  local required=(
    "README.md"
    "SECURITY.md"
    "CONTRIBUTING.md"
    "Makefile"
    ".env.example"
    ".gitignore"
    ".github/workflows/validate.yml"
    "openclaw_model_monitor.py"
    "check_openclaw_pi5.py"
    "scripts/setup_pi_openclaw.sh"
    "scripts/configure_env.sh"
    "scripts/stack.sh"
    "scripts/healthcheck.sh"
    "scripts/repo_health_check.sh"
    "scripts/security_check.sh"
    "docs/START_HERE.md"
    "docs/README.md"
    "docs/INSTALL_PI.md"
    "docs/OPERATIONS.md"
    "docs/TROUBLESHOOTING.md"
    "docs/FAQ.md"
  )

  for file in "${required[@]}"; do
    if [[ -f "${ROOT_DIR}/${file}" ]]; then
      pass "required file exists: ${file}"
    else
      fail "missing required file: ${file}"
    fi
  done
}

check_shell_scripts() {
  shopt -s nullglob
  local scripts=("${ROOT_DIR}"/scripts/*.sh)
  shopt -u nullglob

  if [[ ${#scripts[@]} -eq 0 ]]; then
    fail "no shell scripts found in scripts/"
    return
  fi

  local script
  for script in "${scripts[@]}"; do
    if [[ -x "${script}" ]]; then
      pass "script executable: ${script##*/}"
    else
      fail "script not executable: ${script##*/}"
    fi
  done

  if bash -n "${scripts[@]}"; then
    pass "bash syntax check passed"
  else
    fail "bash syntax check failed"
  fi
}

check_python_compile() {
  if ! command -v python3 >/dev/null 2>&1; then
    fail "python3 not found"
    return
  fi
  if (
    cd "${ROOT_DIR}"
    python3 -m py_compile openclaw_model_monitor.py check_openclaw_pi5.py scripts/benchmark_openclaw.py
  ); then
    pass "python compile check passed"
  else
    fail "python compile check failed"
  fi
}

check_for_absolute_local_paths() {
  if rg -n "/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/" "${ROOT_DIR}/README.md" "${ROOT_DIR}/docs" >/dev/null; then
    fail "found absolute local paths in README/docs"
  else
    pass "no absolute local paths in README/docs"
  fi
}

check_for_tracked_build_artifacts() {
  if ! command -v git >/dev/null 2>&1; then
    warn "git not found; skipping tracked artifact check"
    return
  fi
  if git -C "${ROOT_DIR}" ls-files | grep -Eq '(^|/)__pycache__/|\.pyc$'; then
    fail "tracked Python build artifacts found (__pycache__/ or .pyc)"
  else
    pass "no tracked Python build artifacts"
  fi
}

check_markdown_links() {
  local markdown_files=(
    "${ROOT_DIR}/README.md"
    "${ROOT_DIR}/CONTRIBUTING.md"
    "${ROOT_DIR}/SECURITY.md"
    "${ROOT_DIR}/docs/"*.md
  )

  local file
  for file in "${markdown_files[@]}"; do
    [[ -f "${file}" ]] || continue
    local base_dir
    base_dir="$(cd "$(dirname "${file}")" && pwd)"
    local bad_links=0

    while IFS= read -r link; do
      local target
      target="${link%%#*}"
      target="${target%%\?*}"
      [[ -z "${target}" ]] && continue
      [[ "${target}" == \#* ]] && continue
      [[ "${target}" =~ ^https?:// ]] && continue
      [[ "${target}" =~ ^mailto: ]] && continue
      [[ "${target}" =~ ^data: ]] && continue

      if [[ "${target}" == /* ]]; then
        printf "  broken/invalid link (%s): %s\n" "${file##*/}" "${link}"
        bad_links=$((bad_links + 1))
        continue
      fi

      if ! (cd "${base_dir}" && [[ -e "${target}" ]]); then
        printf "  missing link target (%s): %s\n" "${file##*/}" "${link}"
        bad_links=$((bad_links + 1))
      fi
    done < <(grep -oE '\[[^]]+\]\(([^)]+)\)' "${file}" | sed -E 's/.*\(([^)]+)\)/\1/')

    if [[ "${bad_links}" -eq 0 ]]; then
      pass "markdown links valid: ${file##${ROOT_DIR}/}"
    else
      fail "markdown links invalid: ${file##${ROOT_DIR}/} (${bad_links} issues)"
    fi
  done
}

main() {
  echo "Repository Health Check"
  echo
  check_required_files
  check_shell_scripts
  check_python_compile
  check_for_absolute_local_paths
  check_for_tracked_build_artifacts
  check_markdown_links

  echo
  echo "Summary: ${PASS_COUNT} pass, ${WARN_COUNT} warn, ${FAIL_COUNT} fail"
  if [[ "${FAIL_COUNT}" -gt 0 ]]; then
    exit 2
  fi
}

main "$@"

