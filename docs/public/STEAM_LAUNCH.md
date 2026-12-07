# Steam startup diagnostic

Status: a startup launcher is implemented in `ldf_launch.py`. It starts the
existing script's **read-only inspection**, automatically, alongside the game.
**It does not perform an automatic fullscreen correction.** Home eligibility
outside queue/match/reconnect remains unvalidated; the correction modes still
require their explicit manual declarations.

## Configure Steam once

In Steam, open **Dota 2 → Properties → General → Launch Options**. Use the
absolute path to the project, keeping the project files together:

```text
python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command%
```

If you use `-novid`, preserve it after the game command:

```text
python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command% -novid
```

Preserve your other game arguments too. If your existing launch options include
another wrapper or environment assignments, adapt their placement rather than
blindly replacing them. The launcher receives an executable and its arguments;
it does not interpret shell syntax or environment-assignment strings as commands.

Steam documents a wrapper before `%command%` for Linux games, and Valve's
runtime guide gives another example. [Steam Support](https://help.steampowered.com/en/faqs/view/145A-FE54-F37B-278A),
[Valve runtime guide](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/reporting-steamlinuxruntime-bugs.md#advanced-debugging).

Removing this launcher prefix restores your previous launch configuration.
There is no login service, system-wide installation, or game-file modification.

## What happens on launch

```text
Steam starts ldf_launch.py
  → one temporary startup diagnostic is started
  → launcher replaces itself with Steam's original game command
  → diagnostic looks for the launch's Dota window
  → existing --inspect-dota records external attributes without changing them
  → diagnostic writes a private report and exits
  → Dota continues running
```

The game receives its original argument vector unchanged. Paths with spaces and
literal shell metacharacters remain arguments. Game exit status and the
launcher's PID are preserved by process replacement. Diagnostic setup failures
do not prevent the original game command from being attempted.

An intermediate bootstrap is reaped before the game command starts; the bounded
helper is reparented outside the game, avoiding a child zombie waiting for the
game to reap it. The inspection subprocess has a timeout and is reaped as well.

The helper exits after the first verified inspection, game-launch process exit,
refused/ambiguous target, missing display/library, cancellation, or the startup
deadline. The default deadline is **120 seconds**; it is a maximum wait, not a
fixed delay before inspecting or correcting:

```text
python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" --startup-timeout 180 -- %command% -novid
```

The accepted range is 0.2–300 seconds. A per-user lock prevents simultaneous
startup helpers. A Dota process already visible at launch skips the diagnostic
rather than attaching to an existing game. The original Steam command is still
forwarded. Process visibility remains a limitation under isolation.

## Identity and results

Window inspection uses the existing unique-target checks. Before accepting the
result, the helper checks PID/start ticks and ancestry back to the original
launcher PID/start ticks. If wrappers detach/reparent the game before that
association can be established, the diagnostic refuses or expires. It does not
attach based only on the appearance of a `dota2` process.

The launch event on stderr includes the report path. Reports use a private
`/tmp/ldf-startup-*` directory (0700) and `report.json` (0600). No game argument
list, screenshots, raw game logs, or account data are collected. A report can
include the existing inspection's technical window/focus metadata.

| Reason | Meaning |
| --- | --- |
| `home_signal_unavailable` | A launch-associated window was inspected; automatic correction remains disabled. |
| `startup_timeout` | No acceptable target was inspected before the deadline. |
| `launch_process_exited` | Original launch process ended or its identity changed. |
| `target_not_bound_to_launch` | Observed target could not be associated with this launch. |
| `display_unavailable` | X11 connection or libX11 unavailable. |
| `inspection_refused` | Inspection did not provide a single eligible target. |
| `startup_cancelled` | Helper received a handled termination signal. |
| `diagnostic_failed` | Unexpected diagnostic error; no correction performed. |

Every report has `correction_performed=false`, `game_correction=not_tested`, and
`home_eligibility=unknown`. A window snapshot does not prove that the intro has
finished, the game is on home, or image/clicks are correct.

## With and without `-novid`

Both variants use the same launch path. The option is forwarded unchanged and
recorded only as a boolean. There is no video-duration timer or alternate
correction branch. Manually skipping an intro or slower loading does not change
the decision rule. In this implementation the first verified window inspection
ends the helper; it does not claim home readiness.

## Tests and next step

The suite exercises argument preservation with/without `-novid`, literal shell
metacharacters, PID/exit status, duplicate-helper prevention, private reports,
identity changes, timeout, failed game execution, and helper completion while an
owned dummy game remains running. These are automated fixture tests, not a live
Steam/Dota acceptance run.

The next stage is an observation-only validation of a positive home signal,
including queue, active match, and reconnect exclusions. See the
[home-signal research](../research/2026-12-07-dota-home-signal.md). Only then can a
separate automatic correction scope be integrated. Do not automatically supply
`--confirm-home` or `--confirm-defect` to the current manual pilot.

## Project description

The repository name `linux_display_fix` and display name **Linux Display Fix**
remain appropriate if compatibility is stated explicitly. The utility changes
window state; it does not redirect rendered output into Steam. A suitable
repository description is:

> Experimental Linux utility for recovering Dota 2 display issues, with Steam startup diagnostics and manual fullscreen recovery.
