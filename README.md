# Awesome Plan (Personal Local-Only Fork)

A personal, **local-only** customization of [Awesome Plan](https://github.com/awemorris/awesome-orchestration) by **Awe Morris**.

This `my-main` branch is my custom trunk for solo, local Git-backed projects (dropping GitHub sync). For the unmodified upstream project, switch to the `main` branch or visit [`awemorris/awesome-orchestration`](https://github.com/awemorris/awesome-orchestration).

## Usage

### 1. Adopt in a New Repository

1. Copy `skills/awesome-plan/` into `<target-repo>/agents/awesome-plan/`.
2. Copy or merge `templates/AGENTS.md` into `<target-repo>/AGENTS.md` (keep the `<!-- awesome-plan:start -->` / `<!-- awesome-plan:end -->` markers intact so future upgrades can update the Awesome Plan block cleanly).
3. Ask your agent:
   ```text
   Read agents/awesome-plan/SKILL.md and agents/awesome-plan/references/adoption.md.
   Inspect this repository first, then guide me through local-only adoption without modifying production code.
   ```

### 2. Upgrade an Already-Adopted Repository

`scripts/ap-upgrade.py` lives in this `AwesomePlan` repo and can be run from **any directory** (it resolves the source from its own path and updates the repo passed to `--target`).

1. **Preview changes (read-only `--dry-run`, modifies nothing):**
   ```bash
   python3 /path/to/AwesomePlan/scripts/ap-upgrade.py --target /path/to/project
   ```
   *(Use `--target .` when running inside the target repo, and pass `--entry-file <relpath>` if it uses a file other than `AGENTS.md` such as `CLAUDE.md`.)*
2. **Approve a lightweight 1-item maintenance `implement` Queue** in the target repo's `plan/queue.md` pinning the `SOURCE_SHA` printed in step 1.
3. **Apply changes (no `git commit` inside the script):**
   ```bash
   python3 /path/to/AwesomePlan/scripts/ap-upgrade.py \
     --target /path/to/project --apply --rev <SOURCE_SHA>
   ```
4. **Re-read and commit:** re-read the updated `agents/awesome-plan/SKILL.md`, then commit `agents/awesome-plan/` + `AGENTS.md` (Commit 1) and `plan/history/q####.md` + `plan/queue.md` (Commit 2).

See [adoption.md](skills/awesome-plan/references/adoption.md) for detailed upgrade/rollback steps and [UPGRADING.md](UPGRADING.md) for per-release notes.

### 3. Migrate a Legacy Local-Only Setup

If a repository still uses a single-file `agents/awesome-plan.md`:
1. Copy `skills/awesome-plan/` to `<target-repo>/agents/awesome-plan/` and archive/remove `agents/awesome-plan.md`.
2. Replace or merge `AGENTS.md` from `templates/AGENTS.md` (keeping the managed markers).
3. Follow the **Non-Destructive Migration** section in `agents/awesome-plan/references/adoption.md` (preserving all existing IDs and `plan/history/` untouched).

### 4. Optional: Multi-Agent Debate Adapters

`templates/debate-adapters/` is kept outside `skills/awesome-plan/` so adapter scripts require explicit inspection and opt-in. Copy the adapter(s) you want (`claude-readonly.sh`, `claude-textonly.sh`, `agy-plan.sh`) to a path you control, inspect their CLI isolation flags, `chmod +x` them, and pass their paths explicitly via `--agent-a` / `--agent-b` (see [templates/debate-adapters/README.md](templates/debate-adapters/README.md)).

## Repository Layout

```text
AwesomePlan/  (personal trunk: my-main | upstream mirror: main)
  LICENSE                                # Upstream MIT License preserved
  README.md                              # Usage guide and layout
  VERSION                                # Current release label
  UPGRADING.md                           # Per-release upgrade notes
  scripts/
    ap-upgrade.py                        # Repo-bundled skill & managed-block upgrader (stdlib-only)
  skills/
    awesome-plan/                        # Copy to <target-repo>/agents/awesome-plan/
      SKILL.md                           #   Self-contained daily skill
      references/
        adoption.md                      #   Adoption, legacy migration, and upgrades
        review.md                        #   On-demand independent review (3 orthogonal pillars)
        cli-tools.md                     #   Living tool node schema & examples
        debate.md                        #   On-demand multi-agent debate protocol
      scripts/
        ap-debate.py                     #   Turn-based stdlib-only debate orchestrator
  templates/
    AGENTS.md                            # Thin always-loaded constitution (with managed markers)
    plan-config.md                       # Local-only config card
    tool-node-persistent.md              # Optional persistent CLI tool template
    tool-node-ephemeral.md               # Optional ephemeral CLI tool template
    debate-adapters/                     # Reference read-only CLI adapters (explicit path)
  maintainer/                            # Maintainer-only (never copy to target repos)
    dogfooding-guide.md                  # Dogfooding, revision loop, and branch/release ops
    anti-kpi-hacking-checklist.md        # Anti-KPI-hacking principles
    sanity-checks.md                     # Smoke-check scenarios
```

## License

MIT License — see [LICENSE](LICENSE). Upstream copyright (`Copyright (c) 2026 Awe Morris`) is preserved in full.
