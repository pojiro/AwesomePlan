# Awesome Plan (local-only vNext) — Living `tool` Nodes & CLI Stabilization

Read this reference **only** when authoring or updating a Living `tool` node
under `plan/tools/t###-<slug>.md`.

## 1. Authority & Safety Boundaries

- **Procedures, not execution permission**: a `plan/tools/t###-<slug>.md` file
  documents a verified recipe; it NEVER authorizes running commands outside an
  approved `implement` Queue.
- **Queue boundary for edits**: adding or modifying executable commands in
  `plan/tools/` requires an approved `implement` Queue. Safe-side status
  updates that do not add or change commands (such as marking `status: stale`
  after a Preflight mismatch) require no implementation Queue.
- **Preflight mismatch rule**: if any Preflight check fails or reveals an
  unexpected host, device, IP, port, or owning process, **do not execute the
  tool** — update `status: stale` and stop for re-investigation.
- **Prune obsolete tools**: remove or archive stale recipes that are no longer
  needed so `plan/tools/` stays crisp.

## 2. Schema & Lifecycles

Keep YAML frontmatter minimal (`id`, `type`, `lifecycle`, `status`; Git tracks
update history):

```yaml
---
id: t001
type: tool
lifecycle: persistent # persistent | ephemeral
status: draft # draft | verified | stale
---
```

- **`ephemeral` (one-shot / task-scoped)**:
  - Must specify idempotent cleanup/unlock commands (`None` only for strictly
    stateless read-only commands).
  - Run cleanup idempotently **BOTH at task end AND during the next Preflight**
    so crashed or interrupted sessions cannot leave locked devices or stray
    files behind.
- **`persistent` (Queue-spanning daemons / sessions)**:
  - Must specify **Alive-Check & Reuse** commands so subsequent Queues reuse a
    healthy instance instead of double-starting.
  - Must specify **Explicit Stop & Reset** commands that verify the target
    command line before sending `kill` (preventing PID-reuse mis-kills).
  - Whenever any `persistent` process remains running at Queue end, the Queue
    completion report and `plan/history/q####.md` footer **MUST list every
    running process alongside its exact stop command**.

## 3. Concrete Examples

### Example A: `persistent` — `plan/tools/t001-dnsmasq-tftp.md`

```markdown
---
id: t001
type: tool
lifecycle: persistent
status: verified
---

# t001 — Lab dnsmasq (TFTP/DHCP) Persistent Service

## 1. Preflight (Required Before Every Use)
- Confirm target NIC and expected subnet exist:
  `ip -4 addr show dev eth-lab`
- Confirm UDP ports 67/69 are free or held only by this repo's `dnsmasq-lab.conf` instance (`grep` exit 1 / empty output means free and healthy):
  `sudo ss -ulnp | grep -E ':(67|69)\b' || true`
- On mismatch (unexpected NIC/subnet or unexpected process owning ports 67/69), do not run — set `status: stale` and stop.

## 2. Alive-Check & Reuse (Across Queues)
- Check whether the expected instance is already running:
  `pgrep -a dnsmasq | grep dnsmasq-lab.conf`
- If running with matching config, reuse it without restarting.

## 3. Start Procedure (Only When Not Running)
- `sudo dnsmasq --conf-file=scripts/dnsmasq-lab.conf --pid-file=/run/dnsmasq-lab.pid`

## 4. Explicit Stop & Reset Procedure
- Verify the command line before killing to avoid PID-reuse accidents:
  `PID="$(cat /run/dnsmasq-lab.pid)" && ps -p "$PID" -o args= | grep -q dnsmasq-lab.conf && sudo kill "$PID" && sudo rm -f /run/dnsmasq-lab.pid`
- Verify stopped:
  `pgrep -a dnsmasq | grep dnsmasq-lab.conf || true`

## 5. Gotchas
- Include `port=0` in `dnsmasq-lab.conf` so it does not collide with host `systemd-resolved` on port 53.
```

### Example B: `ephemeral` — `plan/tools/t002-serial-screen-capture.md`

```markdown
---
id: t002
type: tool
lifecycle: ephemeral
status: verified
---

# t002 — Serial Console Ephemeral Capture (`screen`)

## 1. Preflight & Prior-Run Idempotent Cleanup (Required Before Every Use)
- Clean up any stale session left by an interrupted run (idempotent):
  `screen -S lab-serial -X quit || true`
- Confirm device exists and is unlocked:
  `ls -l /dev/ttyUSB0 && ! fuser /dev/ttyUSB0`
- On mismatch or lock held by another process, do not run — set `status: stale` and stop.

## 2. Execution Procedure
- Run the checked-in thin wrapper: `scripts/serial-run.sh`

## 3. Task-End Cleanup (Required After Every Use)
- Release the session idempotently:
  `screen -S lab-serial -X quit || true`
- Verify release:
  `! fuser /dev/ttyUSB0`

## 4. Gotchas
- Exiting `screen` abnormally leaves `/dev/ttyUSB0` locked until the session is explicitly quit.
```
