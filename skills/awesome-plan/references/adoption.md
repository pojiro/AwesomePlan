# Awesome Plan (local-only vNext) — First-Time Project Adoption

Read this reference **only** when adopting Awesome Plan in a repository for the
first time (or migrating an existing local-only setup). Adoption establishes
planning and Guardrail records only; it never authorizes implementation.

## Adoption Procedure

1. **Inspect before asking (read-only)**:
   - Review repository instructions (`AGENTS.md`, `README.md`, architecture and
     contributing docs), source layout, languages, build/test commands,
     formatters/linters, CI configs, existing plans/bugs, and Git status.
   - Distinguish verified facts, inferences, conflicts, and open decisions.
     Never ask questions the repository already answers.

2. **Align on the initial project model**:
   - Ask only for material gaps: project purpose, final outcome, scope and
     non-scope, observable Milestone Goals (`MG###`) with acceptance criteria,
     initial Workstreams (`ws###`, each with exactly one Primary MG), current
     focus/WS priority, and project constraints.
   - Present the proposed model, assumptions, and open decisions for human
     agreement before treating them as agreed. Keep unresolved items explicitly
     `planning` and never invent acceptance criteria.

3. **Discover standards, Guardrails, and CLI workflows**:
   - Summarize discovered coding/doc standards, formatters/linters, and
     non-trivial CLI/device workflows; ask for additional rules or exceptions.
   - Record absolute project constraints and standard references in
     `plan/guardrail.md`. Do not perform unrelated style rewrites during
     adoption.
   - If the repository already has repeatable stateful CLI/device scripts, note
     candidate Living `tool` nodes for `plan/tools/` (mark `draft` until
     Preflight and execution are verified).

4. **Initialize `plan/` records**:
   - Create `plan/config.md` (15–20 lines: project ID, `local-only` mode,
     standard paths, ID conventions, primary verification commands, temp and
     artifact policy, adoption provenance).
   - Create `plan/guardrail.md`, `plan/master.md`, and an unapproved
     `plan/queue.md` (`status: proposed`, empty or explicitly proposed candidate
     items, `approval: none`) with an honest non-authorizing Outlook.
   - Create justified `plan/ws###-<slug>/ws.md` and near-term
     `phase###-<slug>.md` files, plus an empty `plan/history/` directory.
     Include a near-final hawk's-eye audit Phase in multi-phase deliverable WSs.
   - Initial WS/Phase states must be `planning` or `planned` unless real
     repository evidence proves otherwise. Never initialize fictional bugs,
     history, or completion.

5. **Wire `AGENTS.md` (mandatory discovery link)**:
   - A downloaded skill file is not automatic discovery. Add or merge the thin
     constitution (~20–30 lines, see `templates/AGENTS.md`) into the repository's
     `AGENTS.md` (or equivalent entry file) while preserving existing rules.
   - Point `AGENTS.md` to `.agents/skills/awesome-plan/SKILL.md` (repo-bundled)
     or the user's installed global skill (e.g.,
     `~/.agents/skills/awesome-plan/SKILL.md`), and require reading
     `plan/config.md`, `plan/guardrail.md`, `plan/master.md`, and
     `plan/queue.md` at session start.

6. **Validate and hand off**:
   - Verify all IDs, `parent`/`depends_on` edges, initial states, unapproved
     `plan/queue.md`, and zero leaked secrets.
   - Report created paths, assumptions, open decisions, and the next step
     (proposing the first `design` or `implement` Queue for human approval).

## Non-Destructive Migration from Legacy `local-only` Awesome Plan

When upgrading an existing `local-only` Awesome Plan repository to vNext:
- **Never renumber existing IDs or rewrite past history** (`ws001`,
  `plan/history/q001.md`, etc. stay intact; new Queue logs may start 4-digit
  numbering like `q0004.md` or extend naturally on overflow).
- Replace the `AGENTS.md` entry with the thin vNext constitution and point it to
  `awesome-plan/SKILL.md`; archive or remove legacy `agents/awesome-plan.md`.
- Stop updating `plan/.sync/state.json` (remove once unused), slim
  `plan/config.md` by dropping GitHub `N/A` lines, drop `fg###` IDs from
  `plan/master.md`, and optionally seed `plan/tools/`.
- Apply the migration in a dedicated commit so `git revert` restores the legacy
  workflow cleanly if needed.
