# Upgrading Awesome Plan (`local-only vNext`)

> **Maintainer Rule**: Every new entry added to `UPGRADING.md` MUST bump
> `VERSION` (e.g., `vNext.0` → `vNext.1`) and start with `## <VERSION>` so
> heading-based release-note slicing in `scripts/ap-upgrade.py` never hides new
> notes under a reused version label.

For the full upgrade workflow (including the first upgrade from an earlier
un-marked vNext install), follow `skills/awesome-plan/references/adoption.md`
(section **Upgrading an Existing vNext Repository**) in this source repository
and run:

```bash
python3 /path/to/AwesomePlan/scripts/ap-upgrade.py --target /path/to/project
```

---

## vNext.0

- **Skill**: Initial `local-only vNext` skill package (`SKILL.md`,
  `references/{adoption,review,cli-tools,debate}.md`, `scripts/ap-debate.py`).
  Adds `.agents/skills/awesome-plan/UPSTREAM` stamp tracking via
  `scripts/ap-upgrade.py`.
- **Templates**:
  - `templates/AGENTS.md` now wraps the Awesome Plan constitution in
    `<!-- awesome-plan:start -->` / `<!-- awesome-plan:end -->` managed-block
    markers. Existing vNext installs without markers will report
    `MANUAL MERGE NEEDED` on the first upgrade: **replace** the old Awesome
    Plan section with the marked block (do not append duplicate rules).
  - `templates/debate-adapters/`: inspect any locally copied adapters against
    the latest reference templates (`claude-readonly.sh`, `claude-textonly.sh`,
    `agy-plan.sh`).
- **Plan Migration**: `None` (preserve existing `plan/config.md` Adoption
  Provenance and never rewrite `plan/history/`).
