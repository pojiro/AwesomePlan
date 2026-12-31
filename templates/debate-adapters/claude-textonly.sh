#!/usr/bin/env bash
# Reference zero-tool text-only adapter for Claude Code (`claude -p --tools ""`).
# Contract: <adapter> <prompt-file> <output-file> <repo-root>
# Best paired with `ap-debate.py --inline <file>` when all context fits in prompt files.
set -euo pipefail

PROMPT_FILE="$1"
OUTPUT_FILE="$2"
REPO_ROOT="$3"

BUDGET="${AP_CLAUDE_MAX_BUDGET_USD:-2.0}"
MODEL_ARGS=()
if [[ -n "${AP_CLAUDE_MODEL:-}" ]]; then
  MODEL_ARGS+=(--model "$AP_CLAUDE_MODEL")
fi

cd "$REPO_ROOT"
claude -p \
  "${MODEL_ARGS[@]}" \
  --tools "" \
  --permission-mode plan \
  --permission-prompts none \
  --disable-slash-commands \
  --no-session-persistence \
  --max-budget-usd "$BUDGET" \
  --output-format text \
  < "$PROMPT_FILE" > "$OUTPUT_FILE"
