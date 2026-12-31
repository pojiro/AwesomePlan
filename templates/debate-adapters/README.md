# Reference Debate Adapters (Model-Agnostic Examples)

These scripts are **reference templates** in the AwesomePlan source repository
for `skills/awesome-plan/scripts/ap-debate.py`. Awesome Plan defines **no
hidden global adapter directory** — copy and inspect the templates you want,
place them at an explicit path you control (or register them under `plan/tools/`
via an approved `implement` Queue), `chmod +x` them, and pass their paths
explicitly via `--agent-a` / `--agent-b`.

## 3-Argument Adapter Contract

```text
<adapter> <prompt-file> <output-file> <repo-root>
```

- `$1` (`<prompt-file>`): UTF-8 Markdown prompt for this turn (always passed via file to avoid shell interpolation).
- `$2` (`<output-file>`): file path where the adapter writes the agent's UTF-8 Markdown response.
- `$3` (`<repo-root>`): read-only target repository root.
- Optional env vars provided by `ap-debate.py`: `AP_DEBATE_DIR`, `AP_DEBATE_ROUND`, `AP_DEBATE_AGENT`, `AP_DEBATE_TIMEOUT` (effective per-turn timeout in whole seconds), `AP_DEBATE_MODEL` (from `--model-a`/`--model-b`), `AP_DEBATE_EFFORT` (from `--effort-a`/`--effort-b`), `AP_DEBATE_STATE_FILE`.
- Success requires exit code `0` and a non-empty `<output-file>`.

## Mandatory Security Rules

1. **NEVER add permission-bypass flags** (e.g., `--dangerously-skip-permissions`, `--allow-dangerously-skip-permissions`).
2. **Disable MCP and write/shell tools where supported**: built-in `--tools` filters alone may still expose user-configured MCP servers unless MCP isolation flags (such as `--strict-mcp-config`) are also set and empirically verified on your installed CLI version.
3. **Avoid passing full prompts in `argv`**: prefer stdin redirection or a short pointer prompt instructing the CLI to read `<prompt-file>` so prompts do not leak into `ps` listings or hit `MAX_ARG_STRLEN`.
4. **Keep plan/read-only modes enabled** unless hard tool/MCP/write isolation has been empirically tested on your installed CLI.

## Included Templates

- `claude-readonly.sh` — Claude Code (`claude -p`) with `--restricted --strict-mcp-config --tools "Read,Grep,Glob" --permission-mode plan --permission-prompts none --max-budget-usd` (confines file reads to `<repo-root>`, blocks external MCP and write/shell tools; honors `AP_DEBATE_MODEL`/`AP_CLAUDE_MODEL` and `AP_DEBATE_EFFORT`/`AP_CLAUDE_EFFORT`).
- `claude-textonly.sh` — Claude Code (`claude -p`) with `--restricted --strict-mcp-config --tools ""` (zero built-in or MCP tools; best paired with `ap-debate.py --inline <file>`; honors model & effort env vars).
- `agy-plan.sh` — Antigravity CLI (`agy`) (**best-effort isolation**): uses a short `--print` pointer to `read_file` `<prompt-file>` (avoiding argv prompt leaks/`MAX_ARG_STRLEN`), `--mode plan --sandbox`, and session-only `--settings` denying `command`, `write_file`, `edit_file`, and `mcp(*)`, plus `AP_DEBATE_TIMEOUT + 30s` print-timeout margin (honors `AP_DEBATE_MODEL`/`AP_AGY_MODEL`, `AP_DEBATE_EFFORT`/`AP_AGY_EFFORT`, and `AP_AGY_PRINT_TIMEOUT`). Note: empirically, current `agy` CLI still exposes `read_file` outside `<repo-root>`, `search_web`, and subagent/workflow tools; use only on trusted local repos without secrets.
