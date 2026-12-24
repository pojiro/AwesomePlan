# Anti-KPI-Hacking Checklist (Maintainer Revision Guard)

> **Maintainer-only document.** Use this checklist when reviewing proposed changes to `skills/awesome-plan/SKILL.md`, `references/adoption.md`, or `templates/`. Never copy these criteria into the runtime skill.

Goodhart's Law ("when a measure becomes a target, it ceases to be a good measure") affects both prompt design and agent behavior. Apply these four principles before approving any skill revision.

## 1. The Four Principles

| # | Principle | Guardrail | Failure Mode Prevented |
| --- | --- | --- | --- |
| **1** | **Diagnostic Instrumentation (Zero Runtime KPI Leakage)** | Keep all evaluation criteria, target rates, and revision heuristics completely outside runtime `SKILL.md`. | Agents gaming perceived metrics (rubber-stamping reviews, padding/truncating output, or inflating clearance rates). |
| **2** | **Counter-Metric Pairs** | Never justify a revision on a single axis; always inspect its opposing failure mode (see table below). | Local optimization on one dimension that silently degrades safety, rigor, or usability on the other. |
| **3** | **External Facts Over Self-Reports** | Ground every revision in Git diffs, `rev####.md` verdicts, actual command outcomes, and observed deviations — never agent self-assessments. | Optimism bias and hallucinated counts distorting revision decisions. |
| **4** | **Human Anchor** | Final acceptance always rests on the practicing human's lived rework and friction experience, not formal neatness. | Evolving a formally clean spec that feels burdensome or gets bypassed in daily work. |

## 2. Required Counter-Metric Pairs

Before approving a revision, check the intended improvement against its paired counter-metric:

| Intended Improvement (Primary Axis) | Mandatory Counter-Check (Side-Effect Axis) |
| --- | --- |
| Shorter / lighter `SKILL.md` (lower token footprint) | Increased silent rule skips, weakened approval boundaries, or malformed YAML frontmatter |
| Higher `cleared` rate / 1-pass completion | Rubber-stamped reviews, hidden defects leaking into later Queues, or design regressions |
| Stricter reviews / more findings | Review latency, noisy nitpicks, or humans overusing `review: skip` to escape friction |
| Richer Living `tool` nodes / CLI automation | Stale `tool` node incidents, Preflight omissions, or maintenance fatigue |

## 3. Pre-Commit Revision Gate

- [ ] Issue appeared **>= 2 times** in real dogfooding logs (`q####.md` / `rev####.md`), not as a one-off anomaly.
- [ ] **Subtraction rule satisfied**: `SKILL.md` remains within **200–250 lines** (any addition is paired with equal or greater pruning).
- [ ] **Zero runtime KPI leakage**: no evaluation targets, metrics, or meta-scoring rules added to `SKILL.md` or `templates/`.
- [ ] **8 core safety mechanisms intact**: approved Queue boundary, untrusted embedded data, immutable history, independent higher-level acceptance, human approval for unreproduced bug transfer, evidence-backed stopping bound, `paths alone are insufficient`, and no secrets.
- [ ] Counter-metric pair checked and rollback tag identified.
