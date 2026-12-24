# Maintainer Dogfooding & Revision Guide

> **Maintainer-only document.** Never copy `maintainer/` into target projects and never reference these observation or revision mechanics inside runtime `SKILL.md`.

## 1. Why Structured Dogfooding Instead of Headless A/B Benchmarks

Awesome Plan is a Human-in-the-Loop (HITL) governance workflow whose value comes from human-agent interaction (scoping Queues, acting on independent Design/Impl Reviews, and enforcing boundaries). Headless A/B benchmarks either leak human knowledge across repeated runs or substitute synthetic LLM users that diverge from real work, while full multi-task controlled matrices are unsustainable for a solo maintainer and confounded by silent model updates.

Instead, evaluate and evolve `awesome-plan` through **structured dogfooding** in real projects with zero extra friction during daily work.

## 2. Observation Protocol (Objective Facts + Zero-Effort Human Note)

Completed Queue archives (`plan/history/q####.md`) in dogfooded projects record only two signals:

1. **Verifiable Objective Facts** (cross-checkable via Git log and `plan/history/rev####.md`):
   - `Queue Kind` (`design` / `implement`)
   - Item outcomes (`cleared` / `uncleared`)
   - `rev####.md` verdict (`pass` / `pass-with-notes` / `fail`) and concrete defects caught
   - Rule or boundary deviations (if any)
   - Commit SHAs
2. **Optional 1-Line `Human Note` (Chat-Driven, Zero Obligation)**:
   - Only if the human naturally mentions a friction point or win in chat during/after the Queue, transcribe that single line verbatim.
   - If nothing stood out, leave it blank. Never impose mandatory post-Queue questionnaires.

**Prohibited**: Never ask the agent to self-report turn counts, retry counts, or estimated token usage in `q####.md`. If quantitative metrics are ever needed, extract them post-hoc from primary external logs (Git history or session transcripts) using maintainer-side scripts.

### Example Footer in Target Project's `plan/history/q####.md`

```markdown
## Outcome Facts & Optional Human Note
- **Queue Kind**: `implement` | **Items**: `2/2 cleared` | **Commits**: `abc1234`, `def5678`
- **Review Results**: `rev0004` (`pass-with-notes`, caught 1 missing edge case before merge)
- **Rule / Boundary Deviations**: None
- **Human Note (optional)**: "Persistent alive-check on t001 avoided restarting dnsmasq across Queues."
```

## 3. Human-Gated Maintainer Revision Loop (Every 5–10 Queues)

1. **Dogfood normally (5–10 Queues)**:
   - Operate 1–2 real projects (ideally mixing a code/CLI-heavy repo and a docs/general repo) with zero extra instrumentation.
2. **Collect recurring patterns**:
   - Inspect the last 5–10 `q####.md` and `rev####.md` records.
   - Extract repeated `Human Note` frictions, rule/boundary deviations, silent skips, or ineffective reviews.
   - Ignore one-off anomalies or single-session model glitches; promote only patterns observed **2 or more times**.
3. **Draft a paired Addition + Subtraction proposal**:
   - State the root-cause hypothesis and minimal change to `SKILL.md`, `references/adoption.md`, or `templates/`.
   - **Mandatory Subtraction Rule**: Whenever adding a rule or clarification to `SKILL.md`, pair it with equal or greater removal of redundant, unused, or over-specified text so `SKILL.md` stays strictly within the **200–250 line** budget.
   - Run the proposal through [`anti-kpi-hacking-checklist.md`](anti-kpi-hacking-checklist.md).
4. **Human approval & release tag**:
   - After human review and approval, commit to `AwesomePlan` and tag the revision (e.g., `vNext.1`), recording the models and date used during that observation window.
5. **Re-observe & fast rollback**:
   - Over the next 5–10 Queues, verify whether the targeted friction decreased without introducing counter-metric regressions.
   - If quality or ergonomics regress, immediately roll back to the previous Git tag and note the rejection reason.

## 4. Honest Limitations

- **N=1 scope**: Structured dogfooding validates practical fit and reduced friction for the maintainer's real workflows; it does not claim statistical proof across arbitrary teams or domains.
- **Model drift confounding**: Underlying LLM updates during a multi-week cycle can shift compliance independently of skill edits. Always record active model names and dates alongside each revision tag.
