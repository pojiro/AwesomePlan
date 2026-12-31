#!/usr/bin/env bash
# Reference read-only adapter for Antigravity CLI (`agy --print=...`).
# Contract: <adapter> <prompt-file> <output-file> <repo-root>
# Model/Effort env: AP_DEBATE_MODEL (or AP_AGY_MODEL), AP_DEBATE_EFFORT (or AP_AGY_EFFORT).
# Security: session-only --settings denies shell/write tools + --mode plan + --sandbox (never bypasses permissions).
set -euo pipefail

PROMPT_FILE="$1"
OUTPUT_FILE="$2"
REPO_ROOT="$3"

TIMEOUT_ARG="${AP_AGY_PRINT_TIMEOUT:-240s}"
MODEL="${AP_DEBATE_MODEL:-${AP_AGY_MODEL:-}}"
EFFORT="${AP_DEBATE_EFFORT:-${AP_AGY_EFFORT:-}}"

EXTRA_ARGS=()
if [[ -n "$MODEL" ]]; then
  EXTRA_ARGS+=(--model "$MODEL")
fi
if [[ -n "$EFFORT" ]]; then
  EXTRA_ARGS+=(--effort "$EFFORT")
fi
PROMPT_CONTENT="$(cat "$PROMPT_FILE")"

cd "$REPO_ROOT"
agy \
  "${EXTRA_ARGS[@]}" \
  --mode plan \
  --sandbox \
  --settings '{"permissions":{"deny":["command","write_file","edit_file"]}}' \
  --print-timeout "$TIMEOUT_ARG" \
  --output-format text \
  --print="$PROMPT_CONTENT" > "$OUTPUT_FILE"
