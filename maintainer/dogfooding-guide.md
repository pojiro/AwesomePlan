# Maintainer Dogfooding & Revision Guide

> **Maintainer-only document.** Never copy `maintainer/` into target projects and never reference these observation or revision mechanics inside runtime `SKILL.md` or `references/`.

## 1. Why Structured Dogfooding Instead of Headless A/B Benchmarks

Awesome Plan is a Human-in-the-Loop (HITL) governance workflow whose value comes from human-agent interaction (scoping Queues, choosing when to invoke independent reviews, and enforcing boundaries). Headless A/B benchmarks either leak human knowledge across repeated runs or substitute synthetic LLM users that diverge from real work, while full multi-task controlled matrices are unsustainable for a solo maintainer and confounded by silent model updates.

Instead, evaluate and evolve `awesome-plan` through **structured dogfooding** in real projects with zero extra friction during daily work (using [`sanity-checks.md`](sanity-checks.md) only as pre-dogfooding smoke tests).

## 2. Observation Protocol (Objective Facts + Zero-Effort Human Note)

Completed Queue archives (`plan/history/q####.md`) in dogfooded projects record only two signals:

1. **Verifiable Objective Facts** (cross-checkable via Git log and `plan/history/rev####.md`):
   - `Queue Kind` (`design` / `implement`)
   - Item outcomes (`cleared` / `uncleared`)
   - `Review` (`rev#### (verdict)` if explicitly requested, or `Not run`)
   - `Running Persistent Processes` (listed with exact stop commands, or `None`)
   - Commit SHAs
2. **Optional 1-Line `Human Note` & Human-Flagged Deviations (Chat-Driven, Zero Obligation)**:
   - `Rule / Boundary Deviations (human-flagged only)`: record ONLY when the human actually flags a deviation (leave `None` otherwise; never ask the agent to self-grade compliance).
   - `Human Note (optional)`: only if the human naturally mentions a friction point or win in chat during/after the Queue, transcribe that single line verbatim. Leave blank otherwise. Never impose mandatory post-Queue questionnaires.

**Prohibited**: Never ask the agent to self-report turn counts, retry counts, or estimated token usage in `q####.md`. If quantitative metrics are ever needed, extract them post-hoc from primary external logs (Git history or session transcripts) using maintainer-side scripts.

### Example Footer in Target Project's `plan/history/q####.md`

```markdown
## Outcome Facts & Optional Human Note
- Queue Kind: implement | Items: 2/2 cleared | Commits: abc1234, def5678
- Review: rev0004 (pass-with-notes) | Not run
- Running Persistent Processes: None
- Rule / Boundary Deviations (human-flagged only): None
- Human Note (optional): "Persistent alive-check on t001 avoided restarting dnsmasq across Queues."
```

## 3. Human-Gated Maintainer Revision Loop (Hotfix + Event-Driven)

1. **Dogfood normally in real projects (zero extra overhead)**:
   - Operate 1–2 real projects (ideally mixing a code/CLI-heavy repo and a docs/general repo).
2. **Two revision triggers**:
   - **Hotfix path (immediate)**: if a fatal safety-boundary hole, severe contradiction, or reproducible bug is discovered, do NOT wait for repeated occurrences — draft the minimal fix, obtain human approval, commit, and tag immediately.
   - **Event-driven improvement path**: collect normal improvements when the **same kind of `Human Note` friction or human-flagged deviation recurs >= 2 times** across `q####.md` / `rev####.md` logs (replaces rigid fixed-count intervals). Ignore one-off anomalies or single-session model glitches.
3. **Draft proposal with Soft-Trigger Size Guard & 1-Rule-Per-Bullet**:
   - State the root-cause hypothesis and minimal change to `SKILL.md`, `references/`, or `templates/`.
   - **Soft-Trigger Baseline**: `SKILL.md` initial vNext baseline is **173 lines / 2,199 words / 16,292 bytes** (measured on Stage 1 completion). Whenever a proposed edit causes `SKILL.md` to exceed this baseline, you MUST present paired subtraction candidates to the human alongside the addition.
   - **1 Rule Per Bullet (No Compression Cramming)**: never pack multiple unrelated rules into one semicolon-crammed line just to reduce line count; clarity and compliance take priority over artificial line budgets.
   - Run the proposal through [`anti-kpi-hacking-checklist.md`](anti-kpi-hacking-checklist.md).
4. **Human approval & release tag**:
   - After human review and approval, bump `VERSION` and add a matching `## <VERSION>` entry at the top of `UPGRADING.md`, commit to `AwesomePlan`, and tag the revision (e.g., `vNext.1`), recording the models and date used during that observation window. Deploy the new revision to dogfooding repositories via `scripts/ap-upgrade.py`.
5. **Re-observe & fast rollback**:
   - Verify in subsequent real work whether the targeted friction decreased without introducing counter-metric regressions.
   - If quality or ergonomics regress, immediately roll back to the previous Git tag and record the rejection reason.

## 4. Branching, Tagging & Release Operations (`my-main` vs `main`)

- **Two long-lived branches**:
  - `main`: clean mirror of `upstream/main` only (zero personal commits). Sync upstream via `git fetch upstream && git checkout main && git merge --ff-only upstream/main`.
  - `my-main`: personal release trunk for `local-only vNext` (set as the default branch on `origin`).
- **Non-rewriting history on `my-main` (mandatory for `ap-upgrade.py`)**:
  - Never `rebase`, `amend`, or force-push commits on `my-main` once they have been tagged or applied to any target repository; `scripts/ap-upgrade.py` verifies `git merge-base --is-ancestor <old_sha> <new_sha>` against target `agents/awesome-plan/UPSTREAM` stamps.
- **Day-to-day change flow**:
  1. Branch a short-lived `feat/...` or `fix/...` branch from `my-main`.
  2. Verify changes (unit tests, sanity checks, or multi-agent debate) and merge back into `my-main`.
  3. For releases, bump `VERSION` and add a matching `## <VERSION>` entry at the top of `UPGRADING.md`, commit on `my-main`, and create an annotated tag (`git tag -a vNext.X -m "..."`).
  4. Roll out to adopted repositories using `python3 /path/to/AwesomePlan/scripts/ap-upgrade.py --target <repo>` inside an approved maintenance `implement` Queue (see `skills/awesome-plan/references/adoption.md`).
- **Selective upstream intake**: because `my-main` intentionally diverges from upstream's GitHub-sync workflow, bring useful upstream fixes over selectively via `git cherry-pick` or manual porting rather than merging `main` into `my-main`.
- **Publishing to `origin` (explicit human action only)**:
  ```bash
  git push -u origin my-main --follow-tags
  ```

## 5. Honest Limitations

- **N=1 scope**: Structured dogfooding validates practical fit and reduced friction for the maintainer's real workflows; it does not claim statistical proof across arbitrary teams or domains.
- **Model drift confounding**: Underlying LLM updates during a multi-week cycle can shift compliance independently of skill edits. Always record active model names and dates alongside each revision tag.
