#!/usr/bin/env bash
# Reference read-only adapter for Claude Code (`claude -p`).
# Contract: <adapter> <prompt-file> <output-file> <repo-root>
# Model/Effort env: AP_DEBATE_MODEL (or AP_CLAUDE_MODEL), AP_DEBATE_EFFORT (or AP_CLAUDE_EFFORT).
# Security:
#   - --restricted confines file tools to <repo-root> and disables command/code/WebFetch tools & local settings.
#   - --strict-mcp-config disables external/user MCP servers.
#   - --tools "Read,Grep,Glob" + --permission-mode plan + --permission-prompts none.
set -euo pipefail

PROMPT_FILE="$1"
OUTPUT_FILE="$2"
REPO_ROOT="$3"

BUDGET="${AP_CLAUDE_MAX_BUDGET_USD:-2.0}"
MODEL="${AP_DEBATE_MODEL:-${AP_CLAUDE_MODEL:-}}"
EFFORT="${AP_DEBATE_EFFORT:-${AP_CLAUDE_EFFORT:-}}"

EXTRA_ARGS=()
if [[ -n "$MODEL" ]]; then
  EXTRA_ARGS+=(--model "$MODEL")
fi
if [[ -n "$EFFORT" ]]; then
  EXTRA_ARGS+=(--effort "$EFFORT")
fi

cd "$REPO_ROOT"
claude -p \
  ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"} \
  --restricted \
  --strict-mcp-config \
  --tools "Read,Grep,Glob" \
  --permission-mode plan \
  --permission-prompts none \
  --disable-slash-commands \
  --no-session-persistence \
  --max-budget-usd "$BUDGET" \
  --output-format text \
  < "$PROMPT_FILE" > "$OUTPUT_FILE"
