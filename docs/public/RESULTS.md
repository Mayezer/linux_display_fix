# Quantified local validation

Date: 2026-12-08. Status: evidence for a temporary workaround on one local setup.

## Forty-one real game openings

The comparative phase contained **40 openings**. One additional opening then
verified the integrated Steam launcher, for **41 total**. Every opening is
counted once.

| Phase, in execution order | Cycle | Openings | Healthy image and aligned clicks | Band and misaligned clicks |
| --- | --- | --- | --- | --- |
| Initial startup trial series | Yes | 10 | 10 | 0 |
| User-operated comparison | No | 10 | 4 | 6 |
| Repeated startup trial series | Yes | 10 | 10 | 0 |
| Startup trials without -novid | Yes | 10 | 10 | 0 |
| Direct Steam integration follow-up | Yes | 1 | 1 | 0 |
| Total | Mixed | **41** | **35** | **6** |

Grouped by intervention:

| Condition | Openings | Healthy outcomes | Defective outcomes | Observed defect frequency |
| --- | --- | --- | --- | --- |
| With the cycle | **31** | **31** | **0** | **0/31 (0%)** |
| Without the cycle | **10** | **4** | **6** | **6/10 (60%)** |

The observed difference was 60 percentage points in these sequential series.
This is a descriptive comparison, not a randomized estimate of a general
treatment effect. The 31 healthy cycle outcomes do not mean that all 31 openings
would otherwise have been defective.

## What was checked

- The user checked the black band, mouse click alignment, and the resolution
  selection at home, then closed the game.
- All 31 cycle openings passed external fullscreen transition/recovery checks.
- Ten cycle openings verified -novid absent in the actual Dota process before
  acting. Its absence does not independently prove full intro playback.
- The direct Steam follow-up used the configured launcher alone, without an
  externally armed trial. Its helper performed one cycle and exited.
- The no-cycle series retained the pre-existing read-only diagnostic launcher.
  Its ten outcomes were supplied as consolidated user feedback; no per-opening
  agent window/process telemetry was collected for that series.

All six no-cycle failures were reported with the advanced-settings resolution
option. All four healthy no-cycle openings and all 31 healthy cycle openings
were reported with the current-monitor resolution option. This correlation
does not identify the internal cause.

## Automated tests

The final suite passed **51 unit tests**, with zero failures:

```sh
python3 -m unittest discover -s experiments -p 'test_*.py' -v
```

Coverage includes target identity and PID reuse, snapshots and recovery,
single-attempt behavior on failure, focus timeout, lost launch binding,
argument/PID/exit-status preservation, helper cleanup, diagnostic-only mode,
and refusal of -novid when an explicit no-novid trial requires its absence.
Unit tests use mocks or owned dummy processes; they do not prove game rendering
or input correctness. Their count is separate from the 41 game openings.

Earlier owned-window tests covered five graphical recovery scenarios.
Historical dependency/CLI container checks passed 31 tests each in Fedora,
Ubuntu, and Debian images. Those are recorded in [TESTING.md](TESTING.md);
they are not extra Dota openings or proof of real game compatibility on three
distributions.

## Environment and interpretation

Observed setup: native Linux Dota 2, with an X11/XWayland game window.
The following system inventory was checked on 2026-12-08:

| Component | Observed setup |
| --- | --- |
| Distribution | Fedora Linux 45, identified as Budgie in /etc/os-release |
| Active desktop | GNOME Shell 51.1 / Mutter 51.1 |
| Session | Wayland; active gnome-shell process |
| XWayland package | 24.1.15-1.fc45 |
| Kernel | 7.3.4-300.fc45.x86_64 |
| CPU | Intel Core i7-9700 @ 3.00 GHz |
| GPU | NVIDIA GeForce RTX 5060 |
| NVIDIA driver | 620.73.04 |
| Display resolution observed in trials | 3440 × 1440 |

The Fedora installation label is distinguished from the active GNOME session.
These versions describe the checked system inventory, not an independent
historical capture of every opening. The series is not presented as validation
for other environments.

Root cause remains pending. These observations support a preventive startup
workaround: request fullscreen removal and restoration once, verify external
recovery, and exit. The helper does not classify the defect, home, queue, match,
or reconnect state. FPS and latency were not measured.

[Machine-readable counts](results-2026-12-08.json) contain the same aggregate
data without player identifiers, raw logs, or screenshots. Raw technical reports
and human observations remain local; this publication is an aggregate account,
not independent validation.

## Pending work

Root-cause investigation, validation in other environments, requirements
engineering, and MVP development all remain pending. See [ROADMAP.md](ROADMAP.md).

If you encounter similar symptoms, please test the temporary workaround on your
own distribution, desktop/compositor, GPU, and display setup. Report the versions,
session type, resolution, use of -novid, and how many openings had the black band
or misaligned clicks. Community observations can help establish compatibility;
the current success counts remain limited to the setup documented above.
