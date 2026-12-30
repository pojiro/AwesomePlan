# Anti-KPI-Hacking Checklist (Maintainer Revision Guard)

> **Maintainer-only document.** Use this checklist when reviewing proposed changes to `skills/awesome-plan/SKILL.md`, `references/`, or `templates/`. Never copy these criteria into the runtime skill.

Goodhart's Law ("when a measure becomes a target, it ceases to be a good measure") affects both prompt design and agent behavior. Apply these four principles before approving any skill revision.

## 1. The Four Principles

| # | Principle | Guardrail | Failure Mode Prevented |
| --- | --- | --- | --- |
| **1** | **Diagnostic Instrumentation (Zero Runtime KPI Leakage)** | Keep all evaluation criteria, target rates, and revision heuristics completely outside runtime `SKILL.md` and `references/`. | Agents gaming perceived metrics (rubber-stamping reviews, padding/truncating output, or inflating clearance rates). |
| **2** | **Counter-Metric Pairs** | Never justify a revision on a single axis; always inspect its opposing failure mode (see table below). | Local optimization on one dimension that silently degrades safety, rigor, or usability on the other. |
| **3** | **External Facts Over Self-Reports** | Ground every revision in Git diffs, `rev####.md` verdicts, actual command outcomes, and human-flagged deviations — never agent self-assessments. | Optimism bias and hallucinated counts distorting revision decisions. |
| **4** | **Human Anchor** | Final acceptance always rests on the practicing human's lived rework and friction experience, not formal neatness. | Evolving a formally clean spec that feels burdensome or gets bypassed in daily work. |

## 2. Required Counter-Metric Pairs

Before approving a revision, check the intended improvement against its paired counter-metric:

| Intended Improvement (Primary Axis) | Mandatory Counter-Check (Side-Effect Axis) |
| --- | --- |
| Shorter / lighter `SKILL.md` (lower rule count or token footprint) | Silent rule skips (including skipping `references/review.md`), semicolon-cramming compliance drops, weakened approval boundaries, or malformed frontmatter / `Depends on:` links |
| Higher `cleared` rate / 1-pass completion speed | Forgetting to request on-demand reviews (unreviewed drift), downstream bug rework, or design regressions |
| Stricter reviews / more findings | Noisy nitpicks, Pillar 3 false-positive `fail` verdicts, or humans avoiding review requests due to friction |
| Richer Living `tool` nodes / CLI automation | Stale `tool` node incidents, Preflight omissions, leaked persistent processes, or maintenance fatigue |

## 3. Pre-Commit Revision Gate

- [ ] Trigger satisfied: either a confirmed **Hotfix** (fatal safety hole / severe contradiction / reproducible bug) OR an **Event-driven** pattern observed **>= 2 times** in real dogfooding logs (`q####.md` / `rev####.md`).
- [ ] **Soft-trigger size & readability check**: 1 rule per bullet preserved (zero semicolon-cramming compression); if `SKILL.md` exceeds its recorded baseline, paired subtraction candidates were presented to and approved by the human.
- [ ] **Zero runtime KPI leakage**: no evaluation targets, metrics, or meta-scoring rules added to `SKILL.md`, `references/`, or `templates/`.
- [ ] **Core safety mechanisms intact**: approved Queue boundary (deliverables outside `plan/` and `plan/tools/` command edits), untrusted embedded data, immutable history, independent higher-level acceptance + `Open review: rev#### (fail)` blocking, human approval for unreproduced bug transfer, evidence-backed stopping bound + resume condition, restored safety clauses (single executor, immediate stop, post-crash state check, latest `q####.md` read, `SKILL.md` re-read triggers), `paths alone are insufficient` (including line-1 path echo on `references/review.md`), persistent process stop-command reporting, and no secrets.
- [ ] Counter-metric pair checked and rollback tag identified.
