#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-list}"

FAST_MODELS=(
  "qwen2.5:0.5b"
  "qwen2.5:1.5b"
  "qwen2.5:3b"
  "llama3.2:1b"
  "llama3.2:3b"
  "tinyllama:1.1b"
  "smollm2:135m"
  "smollm2:360m"
  "smollm2:1.7b"
  "phi3:mini"
)

BALANCED_MODELS=(
  "qwen2.5:7b"
  "qwen2.5-coder:7b"
  "mistral:7b"
  "gemma2:2b"
  "gemma:2b"
  "gemma:7b"
  "llama3.1:8b"
)

CODER_MODELS=(
  "qwen2.5-coder:1.5b"
  "qwen2.5-coder:3b"
  "qwen2.5-coder:7b"
  "deepseek-coder:1.3b"
  "deepseek-coder:6.7b"
)

usage() {
  cat <<'EOF'
Usage: local_models.sh <list|pull-fast|pull-balanced|pull-coder|pull-all>
EOF
}

pull_models() {
  local label="$1"
  shift
  echo "Pulling ${label} models..."
  for model in "$@"; do
    echo " -> ${model}"
    ollama pull "${model}"
  done
}

print_group() {
  local label="$1"
  shift
  echo "${label}:"
  for model in "$@"; do
    echo " - ${model}"
  done
  echo
}

if ! command -v ollama >/dev/null 2>&1; then
  echo "ollama command not found" >&2
  exit 1
fi

case "${ACTION}" in
  list)
    print_group "Fast/Small" "${FAST_MODELS[@]}"
    print_group "Balanced/Heavier" "${BALANCED_MODELS[@]}"
    print_group "Coder-focused" "${CODER_MODELS[@]}"
    ;;
  pull-fast)
    pull_models "fast" "${FAST_MODELS[@]}"
    ;;
  pull-balanced)
    pull_models "balanced" "${BALANCED_MODELS[@]}"
    ;;
  pull-coder)
    pull_models "coder" "${CODER_MODELS[@]}"
    ;;
  pull-all)
    pull_models "fast" "${FAST_MODELS[@]}"
    pull_models "balanced" "${BALANCED_MODELS[@]}"
    pull_models "coder" "${CODER_MODELS[@]}"
    ;;
  -h|--help)
    usage
    ;;
  *)
    usage
    exit 2
    ;;
esac

