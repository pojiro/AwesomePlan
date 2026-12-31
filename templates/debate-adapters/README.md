# Reference Debate Adapters (Model-Agnostic Examples)

These scripts are **reference templates** for `skills/awesome-plan/scripts/ap-debate.py`.
Awesome Plan defines **no hidden global adapter directory** — copy and inspect
the templates you want, place them at an explicit path you control (or register
them under `plan/tools/` via an approved `implement` Queue), `chmod +x` them,
and pass their paths explicitly via `--agent-a` / `--agent-b`.

## 3-Argument Adapter Contract

```text
<adapter> <prompt-file> <output-file> <repo-root>
```

- `$1` (`<prompt-file>`): UTF-8 Markdown prompt for this turn (file-passed, never shell-interpolated).
- `$2` (`<output-file>`): file path where the adapter writes the agent's UTF-8 Markdown response.
- `$3` (`<repo-root>`): read-only target repository root.
- Optional env vars provided by `ap-debate.py`: `AP_DEBATE_DIR`, `AP_DEBATE_ROUND`, `AP_DEBATE_AGENT`, `AP_DEBATE_MODEL` (from `--model-a`/`--model-b`), `AP_DEBATE_EFFORT` (from `--effort-a`/`--effort-b`), `AP_DEBATE_STATE_FILE`.
- Success requires exit code `0` and a non-empty `<output-file>`.

## Mandatory Security Rules

1. **NEVER add permission-bypass flags** (e.g., `--dangerously-skip-permissions`, `--allow-dangerously-skip-permissions`).
2. **Enforce the strongest read-only / no-write flags** supported by your installed CLI version (always verify with `<cli> --help` first).
3. Prefer **`claude-textonly.sh` (`--tools ""`)** combined with `ap-debate.py --inline <file>` whenever the debate fits in a few key documents — removing all tools makes both inside-repo and outside-repo edits impossible.

## Included Templates

- `claude-readonly.sh` — Claude Code (`claude -p`) restricted to `Read,Grep,Glob` + `plan` mode + `--permission-prompts none` + `--max-budget-usd` (honors `AP_DEBATE_MODEL`/`AP_CLAUDE_MODEL` and `AP_DEBATE_EFFORT`/`AP_CLAUDE_EFFORT`).
- `claude-textonly.sh` — Claude Code (`claude -p`) with `--tools ""` (zero tools; pure text reasoning for `--inline` debates; honors model & effort env vars).
- `agy-plan.sh` — Antigravity CLI (`agy --print=...`) with `--mode plan --sandbox` and session-only `--settings` denying `command`, `write_file`, and `edit_file` (honors `AP_DEBATE_MODEL`/`AP_AGY_MODEL` and `AP_DEBATE_EFFORT`/`AP_AGY_EFFORT`).
