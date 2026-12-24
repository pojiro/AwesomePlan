# Awesome Plan (`local-only vNext`)

A lightweight, **local-only** fork of [AwesomePlan](https://github.com/awemorris/AwesomePlan) designed for solo/local Git-backed projects driven by AI coding agents.

> **Looking for GitHub Issues / Projects v2 team synchronization?**
> Switch to the [`main`](../../tree/main) branch (or upstream [`awemorris/AwesomePlan`](https://github.com/awemorris/AwesomePlan)). This `feat/local-only-vnext` branch intentionally drops all GitHub sync, outbox, and Projects v2 machinery to keep daily runtime context small, crisp, and zero-dependency.

## What Changed in `local-only vNext`

- **Single self-contained `SKILL.md` (200–250 lines) + `references/adoption.md`**: Removes ~42% GitHub-only boilerplate and separates one-time onboarding so daily sessions stay compact while avoiding silent rule skips (`paths alone are insufficient`).
- **2-class file model & 2 mandatory edges**: Strictly separates mutable **Living Nodes** (`master.md`, `ws.md`, `phase`, `design.md` with trailing Decision/Rejection Notes, `plan/tools/`) from **Immutable Logs** (`plan/history/q####.md`, `rev####.md`). Drops `plan/.sync/state.json` and ever-growing global index tables; uses only `parent` and `depends_on` frontmatter edges.
- **Two Queue types + Asymmetric Independent Review (1-pass linear flow)**:
  - `design` Queue (code/device read-only) → **2 fresh independent sub-agents** (Spec/Consistency + Critical/Risk) → record `rev####.md` → **stop** for human judgment.
  - `implement` Queue → implement & verify → **1 fresh independent sub-agent** (ordered 2-part checklist) → record `rev####.md` → **stop** (no post-Review auto-fix loop).
- **Field CLI stabilization with Living `tool` nodes**: Separates execution-time **Runtime Guards** from post-verification **Tool Ratcheting** into `plan/tools/t###-<slug>.md` with explicit Preflight checks and `ephemeral` vs `persistent` lifecycles.
- **Strict runtime/maintainer separation**: Structured dogfooding guides, anti-KPI-hacking checks, and manual smoke scenarios live under `maintainer/` and are never loaded into target projects.

## Repository Layout

```text
AwesomePlan/  (branch: feat/local-only-vnext)
  LICENSE                                # Upstream MIT License preserved
  README.md                              # Overview, setup, and upstream differences
  skills/
    awesome-plan/                        # agentskills.io-compliant skill package
      SKILL.md                           #   Self-contained daily skill (200–250 lines)
      references/
        adoption.md                      #   One-time project onboarding guide
  templates/
    AGENTS.md                            # Thin always-loaded constitution (~22 lines)
    plan-config.md                       # Slim local-only config card (15–20 lines)
    tool-node-persistent.md              # Optional persistent CLI tool node template
    tool-node-ephemeral.md               # Optional ephemeral CLI tool node template
  maintainer/                            # Maintainer-only (never copy to target repos)
    dogfooding-guide.md                  # Structured dogfooding & 5–10 Queue revision loop
    anti-kpi-hacking-checklist.md        # 4 anti-KPI-hacking principles & counter-metrics
    sanity-checks.md                     # 5 manual smoke-check scenarios (Stage 2)
```

## Installation & Usage

`skills/awesome-plan/` works unmodified in both deployment modes:

### Option A: Repository-Bundled Skill

1. Copy `skills/awesome-plan/` into `<target-repo>/.agents/skills/awesome-plan/`.
2. Copy or merge `templates/AGENTS.md` into `<target-repo>/AGENTS.md`.
3. Ask your agent:
   ```text
   Read .agents/skills/awesome-plan/SKILL.md and .agents/skills/awesome-plan/references/adoption.md.
   Inspect this repository first, then guide me through local-only vNext adoption without modifying production code.
   ```

### Option B: Shared Global Skill

1. Copy or symlink `skills/awesome-plan/` to `~/.agents/skills/awesome-plan/` (or your agent's global skills directory).
2. Copy or merge `templates/AGENTS.md` into `<target-repo>/AGENTS.md` (referencing your installed `awesome-plan` skill).
3. Ask your agent to run first-time adoption using `references/adoption.md`.

## Non-Destructive Migration from Legacy `local-only` Awesome Plan

If a repository already uses legacy `agents/awesome-plan.md` in `local-only` mode:

1. **Keep all existing IDs and history untouched** (never renumber past `ws###` or `plan/history/q###.md`).
2. Update `AGENTS.md` to the thin vNext constitution pointing to `awesome-plan/SKILL.md`, and remove/archive legacy `agents/awesome-plan.md`.
3. Stop updating `plan/.sync/state.json` (delete once unused), slim `plan/config.md` to the 15–20 line card, remove `fg###` IDs from `plan/master.md`, and optionally add `plan/tools/`.
4. Commit the migration cleanly so `git revert` can roll back in one step if needed.

## License

MIT License — see [LICENSE](LICENSE). Upstream copyright (`Copyright (c) 2026 Awe Morris`) is preserved in full.
