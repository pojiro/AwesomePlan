---
id: t002
type: tool
lifecycle: ephemeral
status: draft # draft | verified | stale
updated: YYYY-MM-DD
---

# t002 — <Ephemeral Tool / One-Shot Session Name>

## 1. Preflight (Required Before Every Use)
- Verify target device/path exists and is not locked by another process:
  `<read-only check command, e.g., ls -l /dev/ttyUSB0 && fuser /dev/ttyUSB0>`
- **Mismatch rule**: If Preflight fails or another process holds the resource, **do not run this tool** — update `status: stale` and stop for re-investigation.

## 2. Execution Procedure
- `<exact verified command or checked-in thin wrapper script path, e.g., scripts/serial-run.sh>`

## 3. Cleanup (Required at Task End)
- Release sessions, locks, temporary configs, or scratch files (write `None` only for stateless read-only commands):
  `<e.g., screen -S lab-serial -X quit || true>`
- Verify release: `<e.g., fuser /dev/ttyUSB0 returns empty>`

## 4. Gotchas
- `<known lock leaks, timeout behaviors, or device reset quirks>`
