---
id: t001
type: tool
lifecycle: persistent
status: draft # draft | verified | stale
---

# t001 — <Persistent Tool / Daemon Name>

## 1. Preflight (Required Before Every Use)
- Verify target interface/host/device exists and matches expected config:
  `<read-only check command 1, e.g., ip -4 addr show dev eth-lab>`
- Verify expected ports/resources are free or held only by the expected instance (`grep` exit 1 / empty output means free; use `sudo` when inspecting root-owned processes):
  `<read-only check command 2, e.g., sudo ss -ulnp | grep -E ':(67|69)\b' || true>`
- **Mismatch rule**: If Preflight does not match expectations, **do not run this tool** — update `status: stale` and stop for re-investigation.

## 2. Alive-Check & Reuse (Across Queues)
- Check whether the expected instance is already running with the right config:
  `<e.g., pgrep -a dnsmasq | grep dnsmasq-lab.conf>`
- If already running and config matches, reuse it directly without restarting.

## 3. Start Procedure (Only When Not Running)
- `<exact verified start command or checked-in wrapper script path>`

## 4. Explicit Stop & Reset Procedure
- Verify the target command line before killing to avoid PID-reuse accidents:
  `<e.g., PID="$(cat /run/dnsmasq-lab.pid)" && ps -p "$PID" -o args= | grep -q dnsmasq-lab.conf && sudo kill "$PID" && sudo rm -f /run/dnsmasq-lab.pid>`
- Verify stopped: `<read-only verification command>`
- **Reporting requirement**: If this process remains running when a Queue finishes, list it alongside its exact stop command in the Queue completion report and `plan/history/q####.md`.

## 5. Gotchas
- `<known port conflicts, permissions, or environment quirks>`
