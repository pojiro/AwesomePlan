---
id: t001
type: tool
lifecycle: persistent
status: draft # draft | verified | stale
updated: YYYY-MM-DD
---

# t001 — <Persistent Tool / Daemon Name>

## 1. Preflight (Required Before Every Use)
- Verify target interface/host/device exists and matches expected config:
  `<read-only check command 1, e.g., ip -4 addr show dev eth-lab>`
- Verify expected ports/resources are not held by an unexpected process:
  `<read-only check command 2, e.g., ss -ulnp | grep -E ':(67|69)\b'>`
- **Mismatch rule**: If Preflight does not match expectations, **do not run this tool** — update `status: stale` and stop for re-investigation.

## 2. Alive-Check & Reuse (Across Queues)
- Check whether the expected instance is already running with the right config:
  `<e.g., pgrep -a dnsmasq | grep dnsmasq-lab.conf>`
- If already running and config matches, reuse it directly without restarting.

## 3. Start Procedure (Only When Not Running)
- `<exact verified start command or checked-in wrapper script path>`

## 4. Explicit Stop & Reset Procedure
- `<exact command to stop daemon cleanly and remove PID/socket files>`
- Verify stopped: `<read-only verification command>`

## 5. Gotchas
- `<known port conflicts, permissions, or environment quirks>`
