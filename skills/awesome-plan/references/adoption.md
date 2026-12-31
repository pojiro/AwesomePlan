# Awesome Plan (local-only vNext) — Project Adoption, Legacy Migration & vNext Upgrades

Read this reference **only** when (a) adopting Awesome Plan for the first time,
(b) migrating a legacy pre-vNext `local-only` setup to vNext, or (c) upgrading
a repository that is **already on `local-only vNext`** to a newer AwesomePlan
revision. First-time adoption establishes planning and Guardrail records only
and never authorizes implementation; upgrading an already-adopted vNext
repository runs inside an explicitly approved maintenance `implement` Queue
(see **Upgrading an Existing vNext Repository** below).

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
   - Record absolute project constraints, standard references, and an optional
     `## Review Focus` section (domain-specific review priorities) in
     `plan/guardrail.md`. Do not perform unrelated style rewrites during
     adoption.
   - If the repository already has repeatable stateful CLI/device scripts, note
     candidate Living `tool` nodes in planning docs only (see
     `references/cli-tools.md`; do not create `plan/tools/t###-*.md` files
     until Preflight and execution are verified inside an approved `implement`
     Queue).

4. **Initialize `plan/` records**:
   - Create `plan/config.md` (15–20 lines: project ID, `local-only` mode,
     standard paths, ID conventions, primary verification commands, temp and
     artifact policy, adoption provenance).
   - Create `plan/guardrail.md`, `plan/master.md`, and an unapproved
     `plan/queue.md` (`status: proposed`, empty or explicitly proposed candidate
     items, `Approval: Pending`) with an honest non-authorizing Outlook.
   - Create justified `plan/ws###-<slug>/ws.md` and near-term
     `phase###-<slug>.md` files (minimal frontmatter `id`/`type`/`status` only;
     body `Depends on:` relative links), plus an empty `plan/history/`
     directory.
   - Include a near-final **Integration & Conformance Phase** in multi-phase
     deliverable WSs.
   - Initial WS/Phase states must be `planning` or `planned` unless real
     repository evidence proves otherwise. Never initialize fictional bugs,
     history, or completion.

5. **Wire `AGENTS.md` (mandatory discovery link)**:
   - A downloaded skill file is not automatic discovery. Add or merge the thin
     constitution (~25–35 lines, see `templates/AGENTS.md` in the AwesomePlan
     source repository) into the repository's `AGENTS.md` (or equivalent entry
     file) while preserving existing project rules AND keeping the
     `<!-- awesome-plan:start -->` / `<!-- awesome-plan:end -->` managed-block
     markers intact so future `ap-upgrade.py` runs can update the AP block
     cleanly.
   - Point `AGENTS.md` to `.agents/skills/awesome-plan/SKILL.md` (repo-bundled)
     or the user's installed global skill (e.g.,
     `~/.agents/skills/awesome-plan/SKILL.md`), require reading
     `plan/config.md`, `plan/guardrail.md`, `plan/master.md`, `plan/queue.md`,
     and the latest single `plan/history/q####.md` at session start, and
     include the `SKILL.md` re-read triggers.

6. **Validate and hand off**:
   - Verify all IDs, `Depends on:` relative links, initial states, unapproved
     `plan/queue.md`, and zero leaked secrets.
   - Report created paths, assumptions, open decisions, and the next step
     (proposing the first `design` or `implement` Queue for human approval).

## Non-Destructive Migration from Legacy `local-only` Awesome Plan

When upgrading an existing `local-only` Awesome Plan repository to vNext:
- **Never renumber existing IDs or rewrite past history** (`ws001`,
  `plan/history/q001.md`, etc. stay intact). Allocate new Queue/Review IDs at
  **existing max + 1** (consistent padding within the repo; extend naturally on
  overflow without breaking existing links).
- Replace the `AGENTS.md` entry with the thin vNext constitution (including
  re-read triggers) and point it to `awesome-plan/SKILL.md`; archive or remove
  legacy `agents/awesome-plan.md`.
- Stop updating `plan/.sync/state.json` (remove once unused), slim
  `plan/config.md` by dropping GitHub `N/A` lines, drop `fg###` IDs from
  `plan/master.md`, and optionally seed `plan/tools/`.
- Apply the migration in a dedicated commit so `git revert` restores the legacy
  workflow cleanly if needed.

## Upgrading an Existing vNext Repository

Use this section ONLY for repositories **already on repo-bundled `local-only
vNext`** (`.agents/skills/awesome-plan/` + `plan/config.md`). On a repository's
very first upgrade (before its installed `adoption.md` had this section),
follow the **source** AwesomePlan copy of `adoption.md`.

Treat `.agents/skills/awesome-plan/` as vendor-owned (put project overrides in
`AGENTS.md` outside the managed markers or in `plan/guardrail.md`).

1. **Preview read-only (`--dry-run` default)**:
   - Run the **source** AwesomePlan repository's upgrader against the target:
     ```bash
     python3 <path-to-AwesomePlan>/scripts/ap-upgrade.py --target <repo-root>
     ```
     (Pass `--entry-file <relpath>` if the repo uses an alternate entry file
     such as `CLAUDE.md`.)
   - Inspect the sliced `UPGRADING.md` release notes (including any `Templates`
     / `debate-adapters/` notices or Layer 3 `Plan Migration` items) and every
     file diff.
   - **First-upgrade caution**: when `.agents/skills/awesome-plan/UPSTREAM` does
     not yet exist, committed local-edit detection is unavailable; inspect the
     `--dry-run` diffs carefully and surface any removed local-looking content
     to the human before requesting approval.
2. **Approve a lightweight 1-item maintenance `implement` Queue**:
   - Propose a single-item `implement` Queue in `plan/queue.md` (no `ws###` or
     `phase###` is required; `Depends on: None`; `ws.md` / `plan/master.md`
     reconciliation is `N/A (repo-wide maintenance)`).
   - Include the exact `SOURCE_SHA` printed by `--dry-run` and the affected
     paths (`.agents/skills/awesome-plan/`, `AGENTS.md` or `--entry-file`, and
     any Layer 3 `plan/` items) in the Queue's **Scope Snapshot**, then wait
     for explicit human approval.
3. **Apply deterministically with `--rev` pin**:
   - Run:
     ```bash
     python3 <path-to-AwesomePlan>/scripts/ap-upgrade.py \
       --target <repo-root> --apply --rev <approved-sha>
     ```
     (plus `--entry-file <relpath>` if used; pass
     `--allow-unverified-baseline` ONLY after confirming an unresolvable or
     non-ancestor existing `UPSTREAM` stamp is not an accidental downgrade).
   - `ap-upgrade.py` mirrors `.agents/skills/awesome-plan/`, updates the
     managed block in `AGENTS.md` (if markers exist), writes
     `.agents/skills/awesome-plan/UPSTREAM` last, and **never runs `git commit`**.
   - **First upgrade / `MANUAL MERGE NEEDED`**: if `AGENTS.md` lacks managed
     markers, **replace** the old Awesome Plan constitution with the marked
     block from `templates/AGENTS.md` (do **not** append duplicate rules),
     preserving all project-specific rules outside the markers.
   - Apply any forward-only Layer 3 `plan/` migration noted in `UPGRADING.md`
     (never rewrite `plan/history/`).
4. **Re-read the newly updated `SKILL.md`**:
   - Because the upgrade replaces the active rulebook mid-Queue, re-read
     `.agents/skills/awesome-plan/SKILL.md` immediately after `--apply`. If the
     new rules materially change the approved scope or completion duties, stop
     and request human re-approval before finalizing.
5. **Close with standard 2-commit local Git (`SKILL.md` §8)**:
   - **Commit 1 (deliverables outside `plan/`)**: explicitly `git add`
     `.agents/skills/awesome-plan/` (including `UPSTREAM`) and `AGENTS.md` (or
     `--entry-file`), then commit locally.
   - **Commit 2 (`plan/` archive)**: write immutable `plan/history/q####.md`
     recording `old_version (old_sha) -> new_version (new_sha)` and Commit 1
     SHA, rotate `plan/queue.md`, and explicitly commit updated `plan/` paths
     (never `git push`).
6. **Recovery & Rollback**:
   - **`uncleared` manual merge**: if manual merges cannot finish cleanly, mark
     the Queue item `uncleared` without committing deliverables and list BOTH
     `git restore` for modified files AND explicit removal of every newly added
     path printed under `ADDED_PATHS:` in the **Resume Condition** (avoid broad
     `git clean`).
   - **Rolling back a completed upgrade**: `git revert <Commit 1>` atomically
     reverts `.agents/skills/awesome-plan/`, `AGENTS.md`, and `UPSTREAM`
     together while preserving immutable `plan/history/q####.md`. If Commit 2
     also included a Layer 3 `plan/` migration, revert that migration forward
     in a separate `plan/` commit without rewriting `q####.md`.
