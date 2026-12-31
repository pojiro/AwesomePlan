#!/usr/bin/env bash
# Reference read-only adapter for Antigravity CLI (`agy --print=...`).
# Contract: <adapter> <prompt-file> <output-file> <repo-root>
# Security: session-only --settings denies shell/write tools + --mode plan + --sandbox (never bypasses permissions).
set -euo pipefail

PROMPT_FILE="$1"
OUTPUT_FILE="$2"
REPO_ROOT="$3"

TIMEOUT_ARG="${AP_AGY_PRINT_TIMEOUT:-240s}"
MODEL_ARGS=()
if [[ -n "${AP_AGY_MODEL:-}" ]]; then
  MODEL_ARGS+=(--model "$AP_AGY_MODEL")
fi
PROMPT_CONTENT="$(cat "$PROMPT_FILE")"

cd "$REPO_ROOT"
agy \
  "${MODEL_ARGS[@]}" \
  --mode plan \
  --sandbox \
  --settings '{"permissions":{"deny":["command","write_file","edit_file"]}}' \
  --print-timeout "$TIMEOUT_ARG" \
  --output-format text \
  --print="$PROMPT_CONTENT" > "$OUTPUT_FILE"
