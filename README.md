# Linux Display Fix

A Python experiment investigating an unwanted bottom black band and misaligned
clicks when **native Linux Dota 2** starts.

The script asks the window manager to leave and re-enter fullscreen once. It
saves the previous state, observes the transitions, verifies recovery of the
external window attributes, closes its X11 connection, and exits.

**Status: manual proof of concept.** On the investigated setup, a healthy
control preserved normal image/click behavior, and one defective launch was
successfully corrected according to the user's confirmation. This does not yet
establish a success rate, support for other distributions, or FPS/latency impact.

## Requirements

- Linux, Python 3, and `libX11` accessible to the process.
- X11, or an X11 window accessible through XWayland, with `DISPLAY` and session
  authorization available.
- A window manager advertising the EWMH capabilities required by the script.
- For game modes: exactly one identifiable `dota2` window/process.

There are no `pip` dependencies. The experiment uses the standard library and
loads `libX11` through `ctypes`. See the validation matrix for tested versions.

## Getting started

Clone the repository, then run these commands from its root:

```sh
git clone https://github.com/Mayezer/linux_display_fix.git
cd linux_display_fix
python3 experiments/fullscreen_cycle.py --help
python3 -m unittest discover -s experiments -p 'test_*.py' -v
```

Unit tests do not connect to the desktop. With Dota 2 **closed**, the graphical
self-test creates its own temporary window, exercises recovery, destroys the
window, and checks desktop/focus restoration. It temporarily changes focus and
fullscreen state for that test window:

```sh
python3 experiments/fullscreen_cycle.py --self-test
```

## Start the diagnostic with Dota 2

In Steam, open **Dota 2 → Properties → General → Launch Options** and set:

```text
python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command% -novid
```

Replace the path with your project location. Keep `-novid` only if you already
want it, and preserve your other game arguments. This automatically starts a
bounded **read-only diagnostic**. It does not perform the fullscreen cycle:
home eligibility has not yet been validated. The helper ends after inspecting
the launch's window or reaching its deadline; the game keeps running.

See [Steam startup configuration and reports](docs/public/STEAM_LAUNCH.md).

## Using the Dota 2 experiment

Inspect the target without changing it:

```sh
python3 experiments/fullscreen_cycle.py --inspect-dota
```

For one manual attempt, first confirm that the game is on its **home screen,
outside matchmaking and outside a match**, with the unwanted band present:

```sh
python3 experiments/fullscreen_cycle.py --pilot-dota --confirm-home --confirm-defect
```

Return to Dota manually so it gains focus before the deadline. To validate the
cycle on an already healthy launch, use the separate control mode:

```sh
python3 experiments/fullscreen_cycle.py --validate-dota --confirm-home --confirm-healthy
```

These flags are human declarations. The current script does not detect home,
matchmaking, matches, the black band, or click alignment. Do not put this manual
command directly in Steam launch options: automatic eligibility still needs to
be established. Research into a reliable home signal is documented separately.

After a pilot attempt, check both the image and clicks without pressing Apply
during the attempt. The script does not close the game or retry the correction.

## Reading results

Output is JSON; a waiting event may precede the final result. The `report` field
points to the detailed report under `/tmp/ldf-recovery-poc-*`.

| Result | Meaning |
| --- | --- |
| `validation_passed=true` | Transition and technical recovery passed. |
| `attributes_restored=true` | External attributes met the recovery criteria. |
| `game_correction=pending_human_confirmation` | Image and clicks still require human verification. |
| Exit 0 | Technical validation passed, or inspection/restoration completed. |
| Exit 1 | Technical validation failed. |
| Exit 2 | Refusal or execution error; invalid arguments also use this code. |

`--wait-focus` sets the focus wait (1–60 s, default 30). `--timeout` sets each
transition wait (0.2–10 s, default 3). They are not a global execution deadline.

## Documentation

- [Architecture and limitations](docs/public/ARCHITECTURE.md).
- [Validation, containers, and measurements](docs/public/TESTING.md).
- [Detailed experimental procedure](experiments/README.md).
- [Research into automatic home detection](docs/research/2026-12-07-dota-home-signal.md).
- [Local GSI results and experimental Rich Presence access](docs/research/2026-12-07-local-readiness-probes.md).
- [Independent UI-readiness investigation and visual candidate](docs/research/2026-12-07-ui-readiness-signal.md).
- [Steam startup diagnostic, including `-novid`](docs/public/STEAM_LAUNCH.md).

The observed game setup was Fedora, GNOME/Mutter, Wayland, an X11 Dota window,
NVIDIA, and a 3440 × 1440 display. Native Wayland windows, other compositors,
GPUs, Steam Flatpak, and Proton have not been validated by this project.

## Versioning and distribution

Public content includes the code, tests, this README, `docs/public/`, and
`docs/research/`. Raw investigation records and screenshots/videos are excluded
from that selection. The private Portuguese `docs/PRD.md` is excluded as well.
Public documentation and READMEs are maintained in English.
`.gitignore` does not remove already tracked files: review
the selected files before publishing. The script never uploads to GitHub.

A distribution license has not yet been chosen by the author. This project is
not affiliated with Valve.
