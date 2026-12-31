# Awesome Plan (local-only vNext) — On-Demand Multi-Agent Debate

Read this reference **only** when the human explicitly requests a multi-agent
debate to explore tradeoffs, stress-test a design, or compare options before
committing to a `design` or `implement` Queue.

## 1. Scope, Boundaries & Path Echo

- **Path echo on line 1 (mandatory)**: print the exact path of this `debate.md`
  file on **line 1** of the debate report (e.g.,
  `Debate spec: .agents/skills/awesome-plan/references/debate.md`).
- **Authorized scope**: an explicit human debate request authorizes running the
  turn-based orchestrator (`scripts/ap-debate.py`) against read-only target
  files and saving the final immutable record to `plan/history/deb####.md`.
- **Read-only on repository**: debates NEVER modify source code, configs,
  `design.md`, or `plan/tools/`. Applying any debate outcome requires human
  triage and a normal approved `design` or `implement` Queue.
- **Keep `<repo-root>` untouched while running**: when running a debate in the
  background, avoid editing `<repo-root>` until it finishes (otherwise the
  orchestrator's tamper check will intentionally halt the debate).
- **Separation from `references/review.md`**:
  - `review.md`: single-pass pass/fail audit of completed work (may attach
    blocking `Open review: rev#### (fail)`).
  - `debate.md`: multi-round collaborative/adversarial exploration before or
    during design (never attaches blocking `Open review` markers).

## 2. Pre-Launch Human Selection, Live Progress & Orchestrator

**Mandatory pre-launch confirmation**: BEFORE running `ap-debate.py`, ask the
human to specify (unless already explicitly specified in the debate request):
1. **Adapters & models** for Agent A and Agent B (e.g., `--agent-a`, `--model-a`, `--agent-b`, `--model-b`).
2. **Reasoning effort level** for each agent (`--effort-a`, `--effort-b`, e.g., `low | medium | high | xhigh | max`, or explicit confirmation to use adapter defaults).
3. **Context scope & caps** (`--inline` key files / `--ref` paths, `--max-rounds`, optional `--total-timeout`).
4. **Vendor egress acknowledgment**: remind the human that inlined files, any local file the selected adapter CLI can read, and active CLI account/connector context may be transmitted to external model providers (never pass secrets).

Use `scripts/ap-debate.py` (Python 3 standard library only) so turn control,
parallel Round 1, timeouts, live progress logging, and safety checks run
deterministically without bloating the parent agent's context:

```bash
python3 .agents/skills/awesome-plan/scripts/ap-debate.py \
  --repo <repo-root> \
  --topic "<debate question>" \
  --agent-a <explicit-path-to-adapter-a> \
  --model-a "<model-a>" \
  --effort-a "<effort-a>" \
  --agent-b <explicit-path-to-adapter-b> \
  --model-b "<model-b>" \
  --effort-b "<effort-b>" \
  --inline <optional-key-file> \
  --ref <optional-read-only-ref-path> \
  --max-rounds 5 \
  --timeout 300 \
  --total-timeout 0
```

- **Live progress visibility**: immediately before Round 1 starts,
  `ap-debate.py` prints `DEBATE_DIR` and `progress.log` to flushed `stderr`,
  appends timestamped `[Round k/N]` start/done lines to `$DEBATE_DIR/progress.log`,
  and atomically updates `$DEBATE_DIR/status.json` (`phase`, `current_round`,
  `active_agents`, `elapsed_total_sec`, `turns_completed`).
  - When launching in the background, immediately show the human
    `tail -f <DEBATE_DIR>/progress.log` so they can monitor live if desired.
  - If the host agent supports lightweight timers, optionally emit a brief
    1-line heartbeat from `status.json` / `progress.log` every ~2 minutes while
    running (and cancel once complete) so the human knows the debate is still
    progressing rather than hung.
- **Workspace isolation**: the orchestrator creates an owner-only (`0700`)
  temporary directory via `mktemp` (`${TMPDIR:-/tmp}/ap-debate-XXXXXXXX`) with
  an `archive/` subdirectory. It preserves the directory after completion and
  prints its path so the human can inspect raw transcripts if desired.
- **Continuation across reboots**: because `/tmp` may be cleared on reboot,
  multi-day follow-up debates pass the durable `plan/history/deb####.md` as
  input (`--inline plan/history/deb0001.md`) to start a new `deb0002.md`.
- **No mid-debate `human-note.md`**: debates run in bounded turns without
  polling wait; the human reviews the report and launches a follow-up debate
  only if needed.

## 3. Model-Agnostic Adapter Contract & Security

- **Explicit paths only (no hidden global default)**: pass adapter paths
  explicitly on invocation (or reference repo-local adapters registered under
  `plan/tools/` via an approved `implement` Queue). Reference examples live in
  `templates/debate-adapters/` in the AwesomePlan source repository.
- **3-argument file contract**:
  `<adapter> <prompt-file> <output-file> <repo-root>`
  - Orchestrator-to-adapter handoff always uses `<prompt-file>` (avoiding
    shell interpolation); adapters themselves should pass prompts via stdin or
    a short file-read pointer rather than raw `argv` to avoid `ps` exposure and
    `MAX_ARG_STRLEN`.
  - Optional env vars: `AP_DEBATE_DIR`, `AP_DEBATE_ROUND`, `AP_DEBATE_AGENT`,
    `AP_DEBATE_TIMEOUT` (effective per-turn timeout in whole seconds; adapters
    with their own internal timeout should add a small margin such as `+30s` so
    the orchestrator expires first), `AP_DEBATE_MODEL`, `AP_DEBATE_EFFORT`,
    `AP_DEBATE_STATE_FILE`.
  - Exit code `0` and non-empty `<output-file>` denote success.
- **Mandatory read-only adapter discipline**:
  - NEVER enable permission-bypass flags (`--dangerously-skip-permissions`,
    etc.) in debate adapters.
  - Enforce empirically verified read-only AND MCP-isolation flags for each
    CLI, and label any CLI whose isolation is incomplete honestly as
    **best-effort**:
    - Claude Code (`claude-readonly.sh` / `claude-textonly.sh`, empirically
      verified): `--restricted --strict-mcp-config` with
      `--tools "Read,Grep,Glob"` or `--tools ""` plus `--permission-mode plan
      --permission-prompts none`.
    - Antigravity CLI (`agy-plan.sh`, **best-effort isolation**): short pointer
      prompt + `--mode plan --sandbox` + session-only `--settings` denying
      `command`, `write_file`, `edit_file`, and `mcp(*)`. Empirically, current
      `agy` CLI still leaves `read_file` (outside `<repo-root>`), `search_web`,
      and subagent/workflow tools available, so use it only on trusted local
      repositories without secrets.
- **Secondary tamper check & honest limitations**: for Git repos
  (`TAMPER_CHECK=enabled`), the orchestrator snapshots `HEAD` SHA,
  `git status --porcelain --untracked-files=all`, `git diff HEAD` digest, and
  size-capped untracked file digests before Round 1 and after every turn,
  halting with `repo_modified_during_debate` on change or `tamper_check_failed`
  if `git` fails at startup or mid-run (fail-closed inside Git worktrees;
  non-Git directories report `TAMPER_CHECK=disabled`). Note: this check covers
  tracked and non-ignored files inside `<repo-root>` only (not gitignored files
  or paths outside `<repo-root>`), so outside-repo protection depends on
  adapter isolation.

## 4. Debate Protocol & 5 Scientific Ground Rules

- **Topology**: 2 agents (`Agent A` and `Agent B`) with mildly asymmetric
  practical evaluation lenses (default: A = Architecture, long-term ops,
  failure modes, safety boundaries; B = Day-to-day execution, compliance,
  ergonomics, simplicity; customizable per topic — no theatrical personas).
- **Round 1 (Independent Parallel)**: both agents run in parallel without
  seeing each other's output (anti-anchoring). `CONVERGED` in Round 1 is
  ignored so both agents must read each other's initial position.
- **Round 2..N (Alternating Sliding Window)**: `A(v_k)` receives only its own
  previous turn + `B(v_{k-1})` embedded in the prompt; `B(v_k)` receives its
  own previous turn + `A(v_k)`. Earlier turns (`v01..v_{k-2}`) are passed by
  `archive/` path only for on-demand lookup when file-reading tools are
  available, preventing context bloat.
- **Machine-parsed `Status` semantics** (first line of every turn):
  - `Status: OPEN` — unresolved points, rebuttals, or questions remain.
  - `Status: CONVERGED` — no further AI-to-AI progress remains (either
    substantive agreement reached OR remaining tradeoffs cleanly isolated for
    human judgment; never force artificial consensus).
  - `Status: STOPPED` — broken premise or missing prerequisite prevents
    meaningful continuation; halts immediately.
- **Hard stop conditions**: (1) 2 consecutive `CONVERGED` turns in Round 2+,
  (2) either agent emits `STOPPED`, (3) `--max-rounds` reached (default `5`),
  (4) per-turn `--timeout`, optional `--total-timeout`, `SIGINT`/`SIGTERM`
  (terminates active child process groups and writes partial summary), non-zero
  exit, empty output, or tamper-check failure/modification.
- **5 Scientific Ground Rules** (injected automatically by `ap-debate.py`, plus
  strict read-only instruction):
  1. Separate verified primary facts (with file paths) from hypotheses/opinions; mark unverified claims explicitly.
  2. Weigh costs, side effects, and failure modes equally alongside benefits (anti-hype).
  3. Never rubber-stamp or sycophantically agree; rebut with evidence and retract disproven claims candidly.
  4. Never override prior human decisions or force compromises on product/risk tradeoffs — separate them into **Human Decisions Needed**.
  5. Keep turns concise (~100 lines max); omit re-explaining settled points.

## 5. Immutable Record (`plan/history/deb####.md`)

After `ap-debate.py` finishes, read its `summary-raw.md` (and final round files
if needed), then save an immutable record to `plan/history/deb####.md` (`max+1`
4-digit ID) with minimal frontmatter (`id`, `type: debate`,
`status: converged | stopped`):

- **Metadata**: topic, adapters, exact models & effort levels, lenses, rounds
  completed, stop reason, `Tamper Check`, `Archive Dir: <$DEBATE_DIR>`.
- **Agreed Points**: concise bullet list of converged findings/proposals.
- **Disagreements / Human Decisions Needed**: present both positions faithfully
  without smoothing over conflicts, with concrete options and tradeoffs.
- **Candidate Next Steps (non-authorizing)**: proposed `design` or `implement`
  Queue options awaiting explicit human selection and approval.
- **Optional `plan/`-only local commit**: after saving `plan/history/deb####.md`,
  you may commit it immediately with an explicit `plan/`-only local commit
  (`git add plan/history/deb####.md`; never `git push`) so debate records are
  preserved without waiting for the next Queue.
