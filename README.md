# Linux Display Fix

For investigation continuity and the next concrete tests, read the
[functional specification and investigation plan](FSD.md) (2026-12-11).

A **temporary workaround** for a bottom black band and misaligned mouse clicks
when native Linux Dota 2 starts. This is an experimental prototype; root-cause
investigation is in progress and the MVP is still pending.

The launcher asks the window manager to leave and re-enter fullscreen once,
checks recovery, and exits while Dota keeps running. Configure Steam once to run
it on each opening, with or without `-novid`.

## Measured results

**41 real Dota openings on one local setup**, including a 40-opening comparison
and one follow-up verifying the automatic Steam integration:

| Condition | Openings | Healthy image and aligned clicks | Band and misaligned clicks |
| --- | --- | --- | --- |
| With the fullscreen cycle | 31 | 31 | 0 |
| Without the cycle | 10 | 4 | 6 |

The observed defect frequency was **0/31 with the cycle versus 6/10 (60%) without
it**. The current automated suite also passes **51 unit tests**. Ten cycle
openings verified that `-novid` was absent from the actual game process.

Image and click outcomes were checked by the user. These were sequential
observations on Fedora, GNOME/Mutter, Wayland with an X11/XWayland Dota window,
NVIDIA, and a 3440 × 1440 display. They support this local workaround; they do
not establish the root cause, a universal success rate, or FPS/latency impact.
The comparison without the cycle retained a read-only diagnostic launcher.
See the [complete counts and method](docs/public/RESULTS.md).

## Investigation progress — 2026-12-11

The [completed-work record](docs/research/2026-12-11-progress-summary.md) and
[current checkpoint](docs/research/2026-12-11-session-checkpoint.md) consolidate
the selector investigation, native observer improvements and live comparisons.
The [publication receipt](docs/research/2026-12-11-publication.md) records the
reviewed package and GitHub verification.

- The manual selector pair used the effective descriptor in path B: 1440/1440
  selected native; 1403/1440 selected custom, with final appearance confirmed.
- The [matched D/E comparison](docs/research/2026-12-11-native-control-pair.md)
  started at 1403 in both outcomes. Only the band-free case had OUT_OF_DATE
  presentation/acquisition followed by a linked 1440 replacement before GDB.
- Both later executed the same flags-2 branch to the shared epilogue, retaining their
  already-effective 1403 or 1440. That branch alone is not a defect detector.

The executed natural-recovery caller and final component attribution remain
open. These diagnostic openings do not change the historical workaround counts,
establish a permanent fix, or complete the MVP. Input alignment in the band-free
control was not independently measured.

## Earlier investigation progress — 2026-12-09

A controlled pair of launches, using temporary SDL and Vulkan instrumentation
without the fullscreen correction, captured the following difference:

| Vulkan observation | Band and misaligned clicks | No band reported |
| --- | --- | --- |
| Initial surface extent and successful swapchain creation | 3440 × 1403 | 3440 × 1403 |
| Later successful replacement at 3440 × 1440 | None within 33.9 seconds | Yes, about 9.1 seconds later |

Final SDL resize and pixel-size events of 3440 × 1440 reached the application
in both launches. The investigation now focuses on what triggers the Vulkan
swapchain replacement and why it differs between the two outcomes. The trigger
and responsible component remain unresolved. Input accuracy in the band-free
launch was not independently measured.

See the [timeline, method, and limits](docs/research/2026-12-09-vulkan-swapchain-startup.md)
and [selected measurements](docs/research/2026-12-09-vulkan-swapchain-results.json).
These instrumented openings are separate from the historical workaround counts
above and do not establish a reproduction rate or a permanent fix.

A [follow-up result trace](docs/research/2026-12-09-vulkan-frame-outcomes.md)
observed persistent `SUBOPTIMAL` presentation results in defective sessions.
One controlled fullscreen cycle was followed by `OUT_OF_DATE`, a successful
1440 swapchain replacement, and user-confirmed image/input recovery in the same
process. The engine's recreation condition remains under investigation.

## Requirements

- Native Linux Dota 2 and Steam, running as the same desktop user.
- Python 3, libX11, and Git to clone this repository.
- An accessible X11/XWayland session and an EWMH-capable window manager.
- Dota using fullscreen: the helper waits for a stable, active, visible
  fullscreen window before acting.

There are no pip dependencies. Steam Flatpak, Proton, native Wayland game
windows, other GPUs/compositors, and other resolutions have not been validated.

## Install and configure once

1. Close Dota, then download the project:

   ```sh
   git clone https://github.com/Mayezer/linux_display_fix.git
   cd linux_display_fix
   python3 ldf_launch.py --help
   realpath ldf_launch.py
   ```

   Keep the whole project folder: the launcher imports code from experiments/.
   The last command prints the absolute path to use in Steam.

2. In **Steam → Dota 2 → Properties → General → Launch Options**, add:

   ```text
   python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command%
   ```

   Replace the quoted path with the path printed above. Keep `%command%`
   literally. Preserve your existing game arguments after it. For example,
   if you already want to skip the intro:

   ```text
   python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" -- %command% -novid
   ```

   Existing environment assignments or other wrappers need their original
   placement; see the [launch guide](docs/public/STEAM_LAUNCH.md).

   **Where to paste the command:** use the highlighted **Launch Options** field
   below. In the Portuguese Steam UI it is labeled **Opções de inicialização**.
   See the [three-step visual guide](docs/public/STEAM_LAUNCH.md#visual-setup-guide).

   ![Steam Dota 2 General settings with the Launch Options field highlighted and a generic example command](docs/public/images/03-paste-command.png)

3. Launch Dota normally using **Play**. Keep it in the foreground through startup.
   A brief transition out of fullscreen and back is expected. It may occur during
   the intro. The helper makes one attempt and exits; it does not stay in the
   rendering path or open the game again.

4. At home, check both the image and mouse clicks. Technical recovery and visual
   success are recorded separately. Unsupported or uncertain target state causes
   the helper to exit; diagnostic setup failures still allow the game to launch.

## Disable or troubleshoot

To disable the workaround, remove only the
`python3 "/.../ldf_launch.py" --` prefix from Steam's launch options, keeping
your original game arguments.

To keep inspection but disable the fullscreen cycle:

```text
python3 "/absolute/path/to/linux_display_fix/ldf_launch.py" --diagnose-only -- %command%
```

Each helper writes a private `report.json` under `/tmp/ldf-startup-*/`.
The launch event includes its path. Inspect a report with:

```sh
python3 -m json.tool "/tmp/ldf-startup-XXXXX/report.json"
```

Replace the example directory with the reported one. `startup_cycle_passed`
means external transition/recovery passed, not an automated image/click verdict.
The default window wait is 120 seconds, not a fixed delay. The helper does not
detect home, a match, or the visual defect. See
[report meanings and limitations](docs/public/STEAM_LAUNCH.md).

## Project status and next work

| Workstream | Status |
| --- | --- |
| Root-cause investigation | In progress |
| Validation in other environments | Pending |
| Requirements engineering | Pending |
| MVP development | Pending |

This script is the temporary workaround, not the completed MVP. After those
steps, the plan is to send Valve the cause, reproduction evidence, workaround,
and prototype. See the [roadmap and planned Valve submission](docs/public/ROADMAP.md).

## Developer documentation

- [Architecture and recovery criteria](docs/public/ARCHITECTURE.md).
- [Detailed tests and historical measurements](docs/public/TESTING.md).
- [Experimental tools and manual validation](experiments/README.md).
- [Earlier readiness-signal research](docs/research/).
- [SDL and Vulkan: frame results and same-process recovery](docs/research/2026-12-09-vulkan-frame-outcomes.md).
- [Session checkpoint: resume the investigation after a fresh clone](docs/research/2026-12-09-session-checkpoint.md).
- [Change log](CHANGELOG.md).

Run automated tests from the project root:

```sh
python3 -m unittest discover -s experiments -p 'test_*.py' -v
```

These tests do not connect to the real desktop. The optional graphical self-test
is documented in experiments/README.md and requires Dota to be closed.

## Publication and licensing

Public files include code, tests, READMEs, docs/public/, and docs/research/.
Raw local reports, player screenshots/videos, and the exploratory private PRD
are excluded. Public user documentation is maintained in English.

A distribution license has not yet been chosen by the author. This project is
not affiliated with Valve.
