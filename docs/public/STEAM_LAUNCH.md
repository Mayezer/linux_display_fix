# Automatic Steam startup recovery

ldf_launch.py starts one temporary helper alongside each new Dota execution.
The helper identifies the launch's window, waits for stable active fullscreen,
performs one fullscreen cycle, verifies recovery, and exits. This preventive
startup policy was requested after 30 locally successful cycle trials. It may
act during the intro and does not detect home, the defect, or game/session state.

## Configure Steam once

In Steam, open **Dota 2 → Properties → General → Launch Options**. Use the
absolute project path, keeping the project files together:

    python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command%

Preserve existing game arguments after %command%, including -novid if wanted:

    python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command% -novid

Another wrapper or environment assignment needs its original placement.
Arguments are forwarded literally; the launcher does not interpret shell syntax.
Steam's wrapper convention is described by [Steam Support](https://help.steampowered.com/en/faqs/view/145A-FE54-F37B-278A)
and [Valve's runtime guide](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/reporting-steamlinuxruntime-bugs.md#advanced-debugging).

To inspect without changing the window, add --diagnose-only before --:

    python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" --diagnose-only -- %command%

Removing the launcher prefix restores the previous launch configuration.
There is no login service, system-wide installation, or game-file modification.

## Visual setup guide

These annotated illustrations are based on a contributed Steam settings
screenshot. The native UI is in Portuguese; the English equivalents are shown
in the annotations. The command uses a generic example path. Copy the text
command above, replacing the path with your own project location.

### 1. Select General

From Dota 2's **Properties**, select **General** (**Geral**).

![Step 1: Select General or Geral in the Dota 2 Properties sidebar](images/01-select-general.png)

### 2. Locate Launch Options

Find **Launch Options** (**Opções de inicialização**) in the General panel.
The highlighted text input is where Steam accepts the launcher command.

![Step 2: Locate Launch Options or Opções de inicialização and its text field](images/02-find-launch-options.png)

### 3. Paste the launcher command

Insert the command using your own absolute path. Keep the quotes, the separator
`--`, and `%command%` exactly as shown. Preserve your existing game arguments.
The screenshot's example does not include the optional `-novid` argument.

![Step 3: Paste the Python launcher command, substituting your project path and keeping the Steam command placeholder](images/03-paste-command.png)

Start the game normally through **Play** after configuring this once.

## What happens on launch

    Steam starts ldf_launch.py
      → one temporary helper starts
      → launcher replaces itself with Steam's original game command
      → bounded read-only inspections identify this launch's Dota window
      → helper waits for a stable, active, visible fullscreen window
      → helper snapshots, removes fullscreen once, restores and verifies it
      → helper writes a private report and exits
      → Dota continues running

Original arguments, the launcher's PID, and game exit status are preserved.
Helper setup failure still allows the original game command to be attempted.
A reaped bootstrap keeps the helper outside the game's child-reaping
responsibility. The inspection subprocess is timed out and reaped as well.

The initial window wait defaults to 120 seconds; --startup-timeout accepts
0.2–300 seconds. This is a maximum wait, not a sleep before correcting:

    python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" --startup-timeout 180 -- %command%

Once an attempt begins, each transition/recovery wait is three seconds.
These timers do not interrupt a blocking Xlib call. The helper never retries
the fullscreen removal. Recovery may resend fullscreen addition, as in the
validated experiment. A per-user lock prevents simultaneous startup helpers.
An already-running Dota skips the helper while forwarding the original command.

## Identity and results

An accepted target must have a unique Dota window, matching process start ticks,
and ancestry back to the original launcher PID/start ticks. Binding is rechecked
during the fullscreen wait and immediately before the attempt. Lost identity,
ambiguous targets, unsupported state, or timeout cause exit without a new attempt.

The launch event on stderr names a private /tmp/ldf-startup-* report directory.
Directories use mode 0700 and JSON files 0600. Reports contain technical target,
focus, transition, and recovery metadata, without screenshots, raw game logs,
account data, or the original argument list. -novid is recorded as a boolean.

| Reason | Meaning |
| --- | --- |
| startup_cycle_passed | One cycle passed external transition/recovery verification. |
| startup_cycle_failed | The attempt failed; its recovery and errors remain in the report. |
| diagnostic_completed | Explicit --diagnose-only inspection finished without a cycle. |
| startup_timeout | No eligible window was obtained within the initial wait. |
| launch_process_exited | Original launch process ended or changed identity. |
| target_not_bound_to_launch | The target could not be associated with this launch. |
| display_unavailable | X11 or libX11 was unavailable. |
| inspection_refused | Read-only inspection did not identify a unique target. |
| startup_refused | A capability or identity check refused the attempt. |
| startup_cancelled | The helper received a handled termination signal. |
| startup_failed | An unexpected helper error occurred. |

correction_performed records a fullscreen-removal request, not visual efficacy.
validation_passed covers external transition/recovery only. After a request,
game_correction remains pending_human_confirmation. home_eligibility remains
unknown: the helper does not manufacture the manual pilot's declarations.

## With and without -novid

Both use the same launch path and decision rule. The option is forwarded
unchanged. There is no intro-duration timer or separate correction branch.
The tested behavior acts at the first stable active fullscreen window, possibly
during the intro, rather than waiting for a detected menu.

## Validation and scope

See [quantified results](RESULTS.md) for the 40-opening comparison, one follow-up
validating automatic Steam integration, and the separate 51-test unit suite.
The combined observations were 31/31 healthy with the cycle, including ten
with -novid verified absent, versus six defects in ten no-cycle openings.
The no-cycle comparison retained the pre-existing read-only diagnostic wrapper.
These were sequential local trials with human image/click/configuration labels,
not randomized evidence of a universal success rate.

The standalone startup_cycle.py experiment can be retained for isolated trials.
Use a diagnostic-only Steam wrapper when running it; do not arm a second
correction helper alongside the automatic launcher.

This is a temporary workaround and prototype. Root-cause investigation,
validation in other environments, requirements engineering, and MVP development
remain [pending](ROADMAP.md).
