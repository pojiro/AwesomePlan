# Awesome Plan (local-only vNext) — On-Demand Independent Review

Read this reference **only** when the human explicitly requests an independent
review (`Design Review`, `Impl Review`, or `Hawk's-Eye Review`).

## 1. Mandatory Entry, Permissions & Output Contract

- **Path echo on line 1 (mandatory)**: print the exact path of this `review.md`
  file on **line 1** of the review output (e.g.,
  `Review spec: .agents/skills/awesome-plan/references/review.md`).
- **Authorized scope**: an explicit human review request authorizes launching
  fresh read-only sub-agents and running non-mutating inspection/verification
  commands (e.g., `git diff`, `git status`, read-only test/check commands).
  It NEVER authorizes editing code, configs, or external/device state.
- **No post-review auto-fix loop**: record findings, update any blocking marker,
  and **stop** for human judgment. Remediation happens in a new approved Queue
  (which may edit the marked node itself while downstream dependents remain
  blocked).
- **Immutable record & optional `plan/`-only commit**: always save the review
  output to `plan/history/rev####.md` (next 4-digit ID by `max + 1`). You may
  immediately save `plan/history/rev####.md` and any attached `Open review`
  marker with an explicit `plan/`-only local commit (`git add <plan-paths>`;
  never `git push`) rather than waiting for the next Queue.

## 2. Input Isolation Contract

- Give independent reviewers **only primary artifacts and the target diff
  range**:
  - `plan/queue.md` (or archived `plan/history/q####.md`) approved snapshot
  - Canonical `design.md` (including trailing Decision/Rejection Notes)
  - Target `ws.md` / `phase` files
  - `plan/guardrail.md` (especially `## Review Focus`, if present)
  - Actual file contents, `git diff` range, and raw verification output
- **No parent-agent framing**: NEVER pass the executing/parent agent's own
  interpretations, summaries, excuses, or justifications to reviewers.
- **Chat agreements first**: if material agreements already decided with the
  human exist only in chat, transcribe them into `design.md` Decision Notes
  before launching the review (recording already-agreed human decisions needs
  no new Queue; authoring new unagreed design content requires a `design`
  Queue).

## 3. Domain-Agnostic Orthogonal 3 Pillars

Apply these three orthogonal pillars across any domain (code, specs, research,
operations). Ignore sub-points that do not apply to the target. Defer
language-, framework-, or domain-specific rules to `plan/guardrail.md`
(`## Review Focus`).

1. **Pillar 1 — Alignment (Specification Fit)**:
   - Coverage of stated requirements and acceptance criteria.
   - Fidelity to the approved Queue scope and canonical `design.md`.
   - Compliance with `plan/guardrail.md` and applicable standards.
   - Authenticity of verification evidence (for implementation reviews).
2. **Pillar 2 — Runtime Soundness (Behavior Under Execution)**:
   - **Space**: interfaces, contracts, boundaries, and blast radius of changes.
   - **Time**: state transitions, ordering, concurrency, lifecycle, and cleanup.
   - **Bounds**: edge cases, limits, resource usage, permissions, and failure
     containment.
3. **Pillar 3 — Human Operability & Maintainability**:
   - Clear separation of responsibilities.
   - One-way traceable impact of changes.
   - Clarity for a future human to understand, modify, and operate safely.
   - Absence of over-engineering or unjustified ongoing operational burden.

## 4. Review Topologies & `fail` Boundaries

### 4.1 Design Review (2 Fresh Independent Sub-Agents)

- **Reviewer 1 — Spec Confirmation (Pillar 1)**: verifies requirements
  coverage, internal consistency, interface contracts, and Guardrail alignment.
- **Reviewer 2 — Critical / Adversarial Review (Hidden Assumptions + Pillar 2 +
  Pillar 3)**: probes unstated assumptions, design-stage runtime/operational
  risks, failure modes, over-engineering, and maintainability traps.
- **Combined verdict**: if **either** reviewer returns `fail`, the overall
  verdict is `fail`.
- **Conflict mediation**: when the two reviewers contradict each other, do NOT
  silently merge, soften, or resolve their claims. Present both reviewers'
  findings unmodified, followed by a 2–3 line summary pinpointing the exact
  disagreement for human decision.

### 4.2 Impl Review (1 Fresh Independent Sub-Agent)

- Check in strict priority order:
  1. **Pillar 1** (alignment with approved Queue/design and evidence
     authenticity).
  2. **Pillar 2** (**primary focus**: runtime bugs, edge cases, state/resource
     safety, cleanup).
  3. **Pillar 3** (regression check only — do NOT overturn already-approved
     design choices).
- **Hard `fail` boundary**: **Pillar 3 alone MUST NOT produce a blocking
  `fail`**. Pillar 3 concerns without a Pillar 1 or Pillar 2 defect cap at
  `pass-with-notes`.

### 4.3 Hawk's-Eye Review (1 Fresh Independent Sub-Agent, Fixed)

- Holistic Workstream-level audit across multiple accumulated Phases (Pillars
  1–3), looking for cross-Phase drift, emergent contradictions, boundary
  erosion, and unverified WS acceptance.
- Distinct from the executor's own near-final **Integration & Conformance
  Phase**.

### 4.4 Sub-Agent Unavailable Fallback (`Degraded Review`)

- If the environment cannot spawn fresh independent sub-agents, run a
  structured self-check following the same pillars, but label both
  `plan/history/rev####.md` and the user report explicitly as
  **`Degraded Review (human inspection required)`**. Never claim equivalence to
  independent review, and **never let a `Degraded Review` clear an unresolved
  `Open review: rev#### (fail)` marker** (require human acceptance or a true
  independent re-review).

## 5. Verdicts, Concise Recording & `Open review` Blocking

- **Concise recording (no forced boilerplate)**: do NOT force a rigid 3-pillar
  heading template or empty `N/A` sections in `plan/history/rev####.md`. Record
  metadata (target, review kind, reviewer count / `Degraded Review`, verdict)
  and only the actual defects, risks, or notes worth human attention.
- **Verdicts**:
  - `pass`: no blocking defects found.
  - `pass-with-notes`: no blocking defects; non-blocking observations recorded
    for human triage.
  - `fail`: one or more blocking defects found (respecting the Impl Review
    Pillar 3 boundary).
- **Blocking marker on `fail`**:
  - Do NOT rewrite past `plan/history/q####.md` logs or silently flip archived
    outcomes.
  - Immediately attach `Open review: rev#### (fail)` at the top of the body
    (right below YAML frontmatter) on the reviewed `phase`, `design.md`, or
    `ws.md`.
  - While unresolved, that marker treats the target as an unsatisfied
    `Depends on` prerequisite, blocks `implement` Queues for Phases governed by
    a marked `design.md` (and on the marked `phase` itself), and blocks parent
    WS promotion to `completed` (an approved remediation Queue may still edit
    the marked node itself).
  - Clear the marker ONLY upon explicit human acceptance (recording the reason)
    or a subsequent **independent (non-degraded)** `pass` or `pass-with-notes`
    review confirming resolution of the blocking defects.
