#!/usr/bin/env bash
# Reference read-only adapter for Antigravity CLI (`agy --print=...`).
# Contract: <adapter> <prompt-file> <output-file> <repo-root>
# Model/Effort env: AP_DEBATE_MODEL (or AP_AGY_MODEL), AP_DEBATE_EFFORT (or AP_AGY_EFFORT).
# Security:
#   - Uses short pointer prompt so full prompt text is never exposed in argv/ps or hit by MAX_ARG_STRLEN.
#   - Session-only --settings denies command, write_file, and edit_file + --mode plan + --sandbox.
#   - Never uses --dangerously-skip-permissions.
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

cd "$REPO_ROOT"
agy \
  "${EXTRA_ARGS[@]}" \
  --mode plan \
  --sandbox \
  --settings '{"permissions":{"deny":["command","write_file","edit_file"]}}' \
  --print-timeout "$TIMEOUT_ARG" \
  --output-format text \
  --print="Read ${PROMPT_FILE} using read_file and follow its instructions strictly. Do not run shell commands or modify any files." > "$OUTPUT_FILE"
