# Validation and further testing

The headline count is **41 real Dota openings**: 40 in the comparison below
plus one direct Steam-integration follow-up. Grouped totals are **31/31 healthy
with the cycle**, versus **6/10 defective without it**, and **51 passing unit
tests** counted separately. See [RESULTS.md](RESULTS.md) for the complete count,
method, environment, limitations, and machine-readable aggregate data.

## Startup comparison on 2026-12-08

The user requested a preventive cycle on the first stable active fullscreen
window, including during the intro. The existing cycle and recovery checks
were reused without manufacturing home or defect declarations.

| Condition, in execution order | Openings | Healthy image/clicks | Band and misaligned clicks |
| --- | --- | --- | --- |
| First startup-cycle series | 10 | 10 | 0 |
| No-cycle comparison | 10 | 4 | 6 |
| Second startup-cycle series | 10 | 10 | 0 |
| Startup cycle without `-novid` | 10 | 10 | 0 |

All thirty cycle attempts passed external transition/recovery verification.
Image, clicks, and the resolution option were checked by the user. Every cycle
opening was reported with the current-monitor resolution option. All six
no-cycle defects were reported with advanced settings selected. The no-cycle
series retained the pre-existing read-only diagnostic wrapper. No per-opening
agent telemetry was collected for that manual comparison series.

Absence of `-novid` was verified in the actual process before each of the last
ten cycles; this does not independently prove full intro playback. These are
sequential local observations, not randomized evidence of an internal cause or
a general effectiveness rate. FPS, latency, other hardware, and other sessions
were not measured by this comparison.

After the user requested permanent Steam integration, the launcher was changed
to perform one cycle by default, with `--diagnose-only` retaining inspection.
The 51-test unit suite passed, including command/exit-status preservation,
single-attempt behavior on failure, focus timeout, lost launch binding, resource
cleanup, and the no-novid guard. A subsequent direct Steam opening produced
`startup_cycle_passed` without an externally armed trial; the user confirmed
normal image/clicks and the current-monitor option, then closed Dota.

## Evidence available on 2026-12-07

| Layer | Result | Scope |
| --- | --- | --- |
| Unit tests | 40 passed in the current local suite. | Correction guards, startup lifecycle, and Rich Presence scope/filtering/cleanup; no real desktop/game connection. |
| Owned window | Five graphical cases passed in the 2026-12-06 record; not rerun in this session. | Normal cycle, failure, SIGINT, suppressed request, and parent change. |
| Healthy Dota | One control recovered technically and preserved normal image/clicks, confirmed on 2026-12-06. | Local environment; no general stability rate established. |
| Defective Dota | One pilot recovered technically and restored image/clicks, confirmed on 2026-12-06. | One positive attempt; no internal `Vid:` comparison in that run. |

At that earlier date, the startup launcher added process/argument/lifecycle
tests, and live integration remained unvalidated. Its dummy-game tests do not
start Steam or Dota. The later integrated opening is recorded above; automatic
home detection and exact intro-completion timing remain unvalidated.

The separate Rich Presence probe first returned three empty samples with Dota
closed. Eight subsequent live queries (24 samples) observed distinct status
tokens for home, search, loaded hero demo, and spectating, including returns
to the home token after exits. One pre-confirmation demo query is classified as
a transition rather than a loaded-demo sample. All probes shut down without a
remaining probe process. These observations do not validate automatic home
eligibility or startup timing. See the
[local telemetry findings](../research/2026-12-07-local-readiness-probes.md) for
the GSI result and the remaining freshness, reconnect, and process-association
limits. These live observations did not change the code or unit-test count.

The qualified continuous-startup comparison contains 227 samples from two
launches without `-novid`: full video and manual skip. One intermediate failed
attempt was discarded at the user's direction and is excluded from conclusions.
The valid full-video run showed `INIT` and menu text before ready home; those
values are rejected as a sufficient readiness gate. All collectors shut down;
the public launcher and three-sample probe remain unchanged. These observations
do not determine observer influence or failure rates.

The independent UI-readiness investigation found no directly PID-matched AT-SPI
provider in the local query. Small target-window pixel reads succeeded, and one
usable full-intro visual trial collected 51 foreground frames with navigation
anchor overlap changing from low/absent to exact reference masks at reported
home. Two preceding instrument trials are inconclusive. This is a candidate
feature, not an automatic eligibility gate; no correction was applied. See the
[UI-readiness investigation](../research/2026-12-07-ui-readiness-signal.md).

A follow-up verified `-novid` in the game process and collected 24 foreground
frames with healthy image/clicks reported by the user. The fixed reference had
low overlap alongside differing label geometry, and one crop lacked its expected
text. This is not a passed detector validation. Offline fits are diagnostic;
registration and consistent frame acquisition remain unresolved. The collector
exited without a correction or remaining capture process.

The bounded existing-output audit examined four Steam log snapshots and narrow
game/runtime/userdata/journal locations. Process correlation was observed, but
no usable positive dashboard-ready marker was established. The game was closed;
current stream routing and delivery latency remain unverified. See the
[existing-output audit and logger limits](../research/2026-12-07-existing-output-audit.md).

Full records remain in the local investigation as EV-31–EV-35. Videos and player
profiles are not exported with public documentation.

## Running local tests

```sh
python3 -m unittest discover -s experiments -p 'test_*.py' -v
```

This uses only the standard library. For graphical validation, close Dota and
run `python3 experiments/fullscreen_cycle.py --self-test` in the desktop
session. It opens an owned window and may temporarily change focus.

## What containers can test

Containers share their execution environment's kernel and isolate processes and
libraries; see [Docker's documentation](https://docs.docker.com/learn/content/what-is-a-container/).
Testing is divided into these layers:

| Layer | Environment | What it demonstrates |
| --- | --- | --- |
| Dependencies and CLI | Fedora, Ubuntu, and Debian images. | Python, libX11 lookup/loading, argument handling, and unit tests. |
| Synthetic window | A virtual X server and EWMH WM inside a container. | Behavior under that specific server/WM, separate from the real desktop. |
| Game compatibility | Real distribution installations with identified GPU and session/compositor. | Dota results, including image and clicks. |

### Completed container checks

Before the Rich Presence probe was added, all three disposable containers
passed the same 31 unit tests, libX11 lookup
and loading, CLI help, and controlled refusal without an X11 display:

| Base image | Observed distribution | Python | Unit tests |
| --- | --- | --- | --- |
| `ubuntu:24.04` | Ubuntu 24.04.5 LTS | 3.12.3 | 31/31 passed |
| `debian:13-slim` | Debian GNU/Linux 13 (trixie) | 3.13.5 | 31/31 passed |
| `fedora:45` | Fedora Linux 45 (Container Image) | 3.15.2 | 31/31 passed |

Run the reproducible check from the project root with a working Docker daemon:

```sh
for image in ubuntu:24.04 debian:13-slim fedora:45; do
  docker run --rm -i \
    --mount "type=bind,src=$PWD/experiments,dst=/work/experiments,readonly" \
    --mount "type=bind,src=$PWD/ldf_launch.py,dst=/work/ldf_launch.py,readonly" \
    --workdir /work --env PYTHONDONTWRITEBYTECODE=1 \
    "$image" sh -s < experiments/check_container.sh || exit "$?"
done
```

The check installs Python and libX11 inside each disposable container, so it
needs network access to the distribution repositories. It refuses a host
display and expects a Docker/Podman container marker. No display sockets,
session credentials, game files, GPU devices, or ports are passed to containers.
`--rm` removes completed containers; downloaded base images remain cached.
No fixture window or Dota instance was launched in this matrix.

Base-image digests observed on 2026-12-07:

| Image | Digest |
| --- | --- |
| `ubuntu:24.04` | `sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391` |
| `debian:13-slim` | `sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0` |
| `fedora:45` | `sha256:a7d72ba2745b100a3351087472e5ee7b2450af7cf331e7673007e3817612839c` |

Tags and package repositories can change. The digests identify the observed
base images; installed package versions would also need freezing for a fully
reproducible historical environment.

Synthetic graphical testing is still proposed. Passing under a virtual X server
does not validate Mutter/Wayland, KWin, NVIDIA, Steam Flatpak, or Dota rendering.
The `client_reframe` case was designed for the investigated WM; another WM may
not produce the same parent change. Record that difference and assess the case's
applicability without weakening invariants to obtain a passing result.

Test containers must use their own display server rather than the host's
X11/Wayland socket, credentials, Steam directory, or GPU. This also prevents the
synthetic test from reaching the real game.

Before claiming support, record the distribution and versions, compositor,
X11/XWayland/Wayland, GPU/driver, game version, native/Flatpak Steam, resolution,
scale, and healthy/defective outcomes separately.

## Startup policy and remaining validation

After the 2026-12-08 comparison, the user requested a preventive cycle on every
Steam launch. The implemented gate is the launch-bound, stable active fullscreen
window, including during the intro. It does not assert that the game is on home
or outside matchmaking, a match, or reconnect. The earlier home-signal research
remains relevant to any future policy requiring those distinctions.

The launcher preserves target identity, snapshots before mutation, performs one
attempt without retry, verifies recovery, closes its resources, and exits while
the game keeps running. Its bounded window/stage waits do not interrupt blocking
Xlib calls. Explicit --diagnose-only retains the earlier inspection behavior.

Technical recovery remains separate from human confirmation of image/clicks.
Testing other environments, a recovered session at startup, game modes beyond
the observed home openings, FPS, and input latency remains outside these results.

## Optimization

Local wall-time measurements of complete `python3
experiments/fullscreen_cycle.py --help` executions, without X11, using ten fresh
processes and `time.perf_counter` in the parent:

| Python | Minimum | Median | Maximum |
| --- | --- | --- | --- |
| 3.15.2 | 57.60 ms | 60.59 ms | 68.98 ms |

This microbenchmark includes process creation, imports, and argument parsing.
It does not measure attempt CPU/RSS, game startup, FPS, or input lag. The state
waits include a deliberate stability interval; removing it would change
validation rather than provide an equivalent optimization.

The current recommendation is to retain Python and measure attempt wall time,
CPU, and RSS under the real setup before choosing Rust or C. No language
bottleneck has been identified and no compiled implementation was benchmarked.
