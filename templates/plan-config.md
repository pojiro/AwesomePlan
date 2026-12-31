---
id: config
type: config
status: active
---

# Project Configuration (local-only vNext)

- **Project ID**: `<project-slug>`
- **Mode**: `local-only`
- **Paths**: `plan/master.md`, `plan/guardrail.md`, `plan/queue.md`, `plan/tools/`, `plan/bugs/`, `plan/history/`
- **ID Convention**: `MG###`, `ws###`, `ws###p###`, `t###`, `bug###` (3-digit); `q####`, `rev####`, `deb####` (4-digit logs); natural extend on overflow, never renumber
- **Primary Verification**: `<e.g., pytest / cargo test / npm test>`
- **Temp & Artifact Policy**: Keep reusable tests/evidence in Git; gitignore scratch/temp files; never commit secrets
- **Adoption Provenance**: Adopted `YYYY-MM-DD` (Awesome Plan local-only vNext)
