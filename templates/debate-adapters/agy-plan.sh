#!/usr/bin/env bash
# Reference read-only adapter for Antigravity CLI (`agy --print=...`).
# Contract: <adapter> <prompt-file> <output-file> <repo-root>
# Model/Effort env: AP_DEBATE_MODEL (or AP_AGY_MODEL), AP_DEBATE_EFFORT (or AP_AGY_EFFORT).
# Timeout env: AP_AGY_PRINT_TIMEOUT (explicit override) or AP_DEBATE_TIMEOUT (+30s margin).
# Security (BEST-EFFORT ISOLATION — see templates/debate-adapters/README.md):
#   - Uses short pointer prompt so full prompt text is never exposed in argv/ps or hit by MAX_ARG_STRLEN.
#   - Session-only --settings denies command, write_file, edit_file, and mcp(*) + --mode plan + --sandbox.
#   - Limitation (empirically observed): current agy CLI still leaves read_file (outside <repo-root>),
#     search_web, and subagent/workflow tools available; use only on trusted local repos without secrets.
#   - Never uses --dangerously-skip-permissions.
set -euo pipefail

PROMPT_FILE="$1"
OUTPUT_FILE="$2"
REPO_ROOT="$3"

if [[ -n "${AP_AGY_PRINT_TIMEOUT:-}" ]]; then
  TIMEOUT_ARG="$AP_AGY_PRINT_TIMEOUT"
elif [[ -n "${AP_DEBATE_TIMEOUT:-}" && "${AP_DEBATE_TIMEOUT}" =~ ^[0-9]+$ ]]; then
  TIMEOUT_ARG="$((AP_DEBATE_TIMEOUT + 30))s"
else
  TIMEOUT_ARG="330s"
fi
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
  ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"} \
  --mode plan \
  --sandbox \
  --settings '{"permissions":{"deny":["command","write_file","edit_file","mcp(*)"]}}' \
  --print-timeout "$TIMEOUT_ARG" \
  --output-format text \
  --print="Read ${PROMPT_FILE} using read_file and follow its instructions strictly. Do not run shell commands, search the web, launch subagents, or modify any files." > "$OUTPUT_FILE"
