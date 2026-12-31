# Awesome Plan (`local-only vNext`)

A lightweight, **local-only** fork of [AwesomePlan](https://github.com/awemorris/AwesomePlan) designed for solo/local Git-backed projects driven by AI coding agents.

> **Looking for GitHub Issues / Projects v2 team synchronization?**
> Switch to the `main` branch (or upstream [`awemorris/AwesomePlan`](https://github.com/awemorris/AwesomePlan)). This `feat/local-only-vnext` branch intentionally drops all GitHub sync, outbox, and Projects v2 machinery to keep daily runtime context small, crisp, and zero-dependency.

## What Changed in `local-only vNext`

- **Self-contained daily `SKILL.md` + 4 on-demand `references/` + stdlib `scripts/ap-debate.py`**: Removes ~42% GitHub-only boilerplate and splits out strictly triggered procedures (`adoption.md`, `review.md`, `cli-tools.md`, `debate.md`) while keeping daily safety rules and formats in `SKILL.md` (managed with **1 rule per bullet** and a **soft-trigger size baseline** instead of a cramped hard line cap).
- **On-demand model-agnostic multi-agent debate**: `references/debate.md` + `scripts/ap-debate.py` run a bounded, read-only, turn-based 2-agent debate via explicit 3-argument CLI adapters (`<adapter> <prompt-file> <output-file> <repo-root>`, no hidden global config), using `mktemp -d` (`0700`), independent parallel Round 1, sliding-window turns, 5 scientific ground rules, and immutable `plan/history/deb####.md` archival.
- **2-class file model & ultra-minimal metadata**: Strictly separates mutable **Living Nodes** (`master.md`, `ws.md`, `phase` [authoritative for Phase status], `design.md` with trailing Decision/Rejection Notes, `plan/tools/`) from **Immutable Logs** (`plan/history/q####.md`, `rev####.md`, `deb####.md`). Frontmatter uses only `id`, `type`, and `status` (plus `lifecycle` on `tool`); dependencies use body Markdown relative links (`Depends on: ...`). Drops `plan/.sync/state.json` and ever-growing global index tables.
- **Two semantic Queue types + 1-pass linear flow + On-Demand Orthogonal 3-Pillar Review**:
  - `design` Queue (design docs & research reports only; zero code/config/`tool`-command/device edits) and `implement` Queue both finish in a single linear pass and print a factual 1-line status (`Review: Not run` / `Hawk's-Eye: Not run`).
  - Independent reviews (`Design Review`: 2 fresh agents, `Impl Review`: 1 fresh agent where Pillar 3 alone cannot `fail`, `Hawk's-Eye Review`: 1 fresh agent) run **only on explicit human request**, echo the `references/review.md` path on line 1, enforce strict input isolation, save `plan/history/rev####.md`, attach blocking `Open review: rev#### (fail)` markers on `fail`, and never auto-fix.
- **Field CLI stabilization with Living `tool` nodes**: Separates execution-time **Runtime Guards** from post-verification **Tool Ratcheting** into `plan/tools/t###-<slug>.md` (`implement` Queue required for command changes; `ephemeral` dual idempotent cleanup; `persistent` alive-check, cmdline-verified stop, and mandatory stop-command listing in Queue completion reports).
- **2-commit local Git workflow & strict runtime/maintainer separation**: Commits cleared deliverables first and `plan/` archives second (never `git push`). Hotfix + event-driven dogfooding guides, anti-KPI-hacking checks, and 6 smoke scenarios live under `maintainer/` and are never loaded into target projects.

## Repository Layout

```text
AwesomePlan/  (branch: feat/local-only-vnext)
  LICENSE                                # Upstream MIT License preserved
  README.md                              # Overview, setup, and upstream differences
  VERSION                                # Current vNext release label (e.g., vNext.0)
  UPGRADING.md                           # Per-release upgrade notes (Skill / Templates / Plan Migration)
  scripts/
    ap-upgrade.py                        # Repo-bundled vNext skill & managed-block upgrader (stdlib-only)
  skills/
    awesome-plan/                        # agentskills.io-compliant skill package
      SKILL.md                           #   Self-contained daily skill (baseline: 173 lines / 2,199 words / 16,292 bytes)
      references/
        adoption.md                      #   One-time project onboarding / legacy migration
        review.md                        #   On-demand independent review & orthogonal 3 pillars
        cli-tools.md                     #   Living tool node schema & persistent/ephemeral examples
        debate.md                        #   On-demand model-agnostic multi-agent debate protocol
      scripts/
        ap-debate.py                     #   Turn-based stdlib-only debate orchestrator (mktemp 0700)
  templates/
    AGENTS.md                            # Thin always-loaded constitution + re-read triggers
    plan-config.md                       # Slim local-only config card (15–20 lines)
    tool-node-persistent.md              # Optional persistent CLI tool node template
    tool-node-ephemeral.md               # Optional ephemeral CLI tool node template
    debate-adapters/                     # Reference read-only CLI adapter examples (explicit path)
  maintainer/                            # Maintainer-only (never copy to target repos)
    dogfooding-guide.md                  # Structured dogfooding & Hotfix/event-driven revision loop
    anti-kpi-hacking-checklist.md        # 4 anti-KPI-hacking principles & counter-metrics
    sanity-checks.md                     # 6 smoke-check scenarios + 3-pillar wording comparison
```

## Installation & Usage

`skills/awesome-plan/` works unmodified in both deployment modes:

### Option A: Repository-Bundled Skill

1. Copy `skills/awesome-plan/` into `<target-repo>/.agents/skills/awesome-plan/`.
2. Copy or merge `templates/AGENTS.md` into `<target-repo>/AGENTS.md` (keep the `<!-- awesome-plan:start -->` / `<!-- awesome-plan:end -->` markers intact so future upgrades can update the AP block cleanly).
3. Ask your agent:
   ```text
   Read .agents/skills/awesome-plan/SKILL.md and .agents/skills/awesome-plan/references/adoption.md.
   Inspect this repository first, then guide me through local-only vNext adoption without modifying production code.
   ```

### Option B: Shared Global Skill

1. Copy or symlink `skills/awesome-plan/` to `~/.agents/skills/awesome-plan/` (or your agent's global skills directory).
2. Copy or merge `templates/AGENTS.md` into `<target-repo>/AGENTS.md` (referencing your installed `awesome-plan` skill).
3. Ask your agent to run first-time adoption using `references/adoption.md`.

### Optional: Multi-Agent Debate Adapters

`templates/debate-adapters/` is kept outside `skills/awesome-plan/` so adapter scripts require explicit inspection and opt-in. Copy the reference adapter(s) you want (e.g., `claude-readonly.sh`, `claude-textonly.sh`, `agy-plan.sh`) to a path you control, inspect their CLI isolation flags, `chmod +x` them, and pass their paths explicitly via `--agent-a` / `--agent-b` (see `templates/debate-adapters/README.md`).

## Non-Destructive Migration from Legacy `local-only` Awesome Plan

If a repository already uses legacy `agents/awesome-plan.md` in `local-only` mode:

1. **Keep all existing IDs and history untouched** (never renumber past `ws###` or `plan/history/q###.md`; allocate new IDs at existing max + 1).
2. Update `AGENTS.md` to the thin vNext constitution (including `SKILL.md` re-read triggers and managed markers) pointing to `awesome-plan/SKILL.md`, and remove/archive legacy `agents/awesome-plan.md`.
3. Stop updating `plan/.sync/state.json` (delete once unused), slim `plan/config.md` to the 15–20 line card, remove `fg###` IDs from `plan/master.md`, and optionally add `plan/tools/`.
4. Commit the migration cleanly so `git revert` can roll back in one step if needed.

## Upgrading an Existing `local-only vNext` Project

For repositories already using repo-bundled `.agents/skills/awesome-plan/`, run the **source** AwesomePlan upgrader in read-only `--dry-run` mode first and follow `skills/awesome-plan/references/adoption.md` (**Upgrading an Existing vNext Repository**) from this source repository:

```bash
python3 /path/to/AwesomePlan/scripts/ap-upgrade.py --target /path/to/project
```

After human approval of a lightweight 1-item maintenance `implement` Queue (pinning the printed `SOURCE_SHA`), run `--apply --rev <sha>`, re-read the updated `SKILL.md`, and archive the upgrade in `plan/history/q####.md` using the standard 2-commit local workflow. See [UPGRADING.md](UPGRADING.md) for release notes.

## License

MIT License — see [LICENSE](LICENSE). Upstream copyright (`Copyright (c) 2026 Awe Morris`) is preserved in full.
