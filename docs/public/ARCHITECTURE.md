# Experiment architecture

This document describes `experiments/fullscreen_cycle.py` and its read-only
Steam startup launcher, `ldf_launch.py`.

## Steam startup diagnostic

The launcher starts one detached, bounded helper and replaces itself with the
original Steam game command. Arguments and exit status are preserved. A reaped
bootstrap keeps the helper outside the game's child-reaping responsibility.
A per-user lock prevents duplicate helpers; pre-existing visible Dota processes
skip startup inspection. Game launch still proceeds if diagnostic setup fails.

The helper invokes only `--inspect-dota`, in a subprocess with a timeout so a
blocked read-only X11 request can be terminated without leaving an inspector.
Accepted results require the target's PID/start ticks and ancestry to match the
original launch. Missing/uncertain state produces a private report and exit.
No automatic correction mode or home detector is enabled by this launcher.
See [Steam startup details](STEAM_LAUNCH.md).

## Attempt flow

```text
Human declarations → EWMH capability → unique target → wait for focus
  → private snapshot → remove fullscreen → observe transition
  → add fullscreen → recover and verify attributes → report → exit
```

The script is not a daemon and does not participate in game rendering.
`wait_stable` polls every 25 ms during bounded waits and requires at least
120 ms of stable observations. The correction runs once. Recovery in `finally`
may resend an idempotent fullscreen addition without starting another cycle.

Timeouts apply per stage. They do not interrupt a blocking Xlib/server call;
the current program has no supervisor enforcing a global deadline.

## Identity and capabilities

The target is found through the X11 client list and `WM_CLASS`. Identity includes
the window ID, `_NET_WM_PID`, process name `dota2`, and process start ticks from
`/proc`. Zero or multiple targets are refused. Identity is checked again before
requests, including snapshot restoration.

The window manager must advertise the required capabilities. State requests
follow [EWMH window properties](https://specifications.freedesktop.org/wm-spec/latest/ar01s05.html).
Sending a message does not prove acceptance: the script reads the resulting
state.

## Recovery

Snapshots record root-relative geometry, border, states, frame extents,
workspace, `WM_STATE`, parent, management, and focus. Schema 2 permits a transient
parent to change to the root only if the same window manager still manages the
visible client, without `override_redirect`, on the same root. All other
attributes must satisfy the original comparison.

The numerical parent difference remains in `remaining_differences`; violations
of recovery criteria appear in `unrestored_attributes`. Schema 1 still requires
the original parent. A frame is a window-manager resource; see
[ICCCM reparenting](https://www.x.org/releases/current/doc/xorg-docs/icccm/icccm.html).

To request recovery for the same surviving target:

```sh
python3 experiments/fullscreen_cycle.py --restore /path/to/snapshot.json
```

A closed target's snapshot cannot be applied to a replacement. Handled
interruptions trigger recovery; SIGKILL, display-server loss, and abrupt process
termination do not guarantee recovery will run.

## Records and outcome

Snapshots and reports use a private temporary directory (0700) and files
(0600). They contain target metadata and focus references, with no automatic
export or screenshots. Server timestamps come from an owned invisible window.

Healthy validation uses `dota_healthy_validation` and does not test correction
of the defect. The pilot uses `dota_manual_pilot` and leaves correction pending
human confirmation. External verification does not measure the internal buffer,
rendered pixels, or input alignment.
