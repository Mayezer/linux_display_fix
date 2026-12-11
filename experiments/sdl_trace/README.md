# Temporary SDL and Vulkan startup probes

## P3 external native observer

`native_watch.py` now uses schema `native_queries_v2`: probe-local strict
property types/counts, exact case-sensitive instance/class pair, process checks
around identity reads, and individual query intervals including errors. Read
the [current calibration and limits](../../docs/research/2026-12-11-native-query-calibration.md),
[classified P3 evidence](../../docs/research/2026-12-11-p3-native-timing.md) and
[proposed protocol](../../docs/research/2026-12-11-p3-native-protocol.md).
Snapshots include `queries`; use each query's result and interval for timing.
The convenience geometry array and whole snapshot remain non-atomic.
`parent_checks_disagree` labels different enclosing parent reads; agreeing
endpoints do not exclude an intermediate change. Query ends include decoding
and XSync error checking, not an exact server timestamp.

The collector explicitly reports `early_coverage_complete=false` and its
remaining discovery/WM gaps. Its expected game class pair is `dota2`/`dota2`;
a different pair must be refused/reviewed rather than matched loosely. The
controller was used in [P3-D](../../docs/research/2026-12-11-native-decision-live.md).
The [matched P3-E control](../../docs/research/2026-12-11-native-control-pair.md)
recovered 1403→1440 before the debugger with the same recorded configuration/probes.
`native_round.py` launches Dota, checks the schema/individual query coverage and leaves its
identified diagnostic process open for a user report. Follow fresh FSD admission
before use; the older P3 captures keep their original validation/timing limits.

`python3 experiments/sdl_trace/native_check.py` exercises only owned, unmapped
X11 windows and refuses an existing game. It includes strict identity refusals,
process races, individual query/error intervals, controlled parent disagreement,
invalid-to-valid binding, and the earlier resize/reparent/synthetic/deadline cases.
It does not reproduce or classify the Dota defect. Run with an external timeout;
an in-process deadline cannot bound a blocked Xlib call.

## Resolution selector observer (2026-12-10)

Before another unattended game launch, run `python3 experiments/sdl_trace/selector_preflight.py`
and require positive X11 screen dimensions, then save a private full video.txt
snapshot immediately before launching. A zero-size display must stop the test.
The [first selector live attempt](../../docs/research/2026-12-10-resolution-selector-live.md)
was inconclusive under that condition; no UI path was confirmed.

`python3 experiments/sdl_trace/selector_check.py` calibrates the bounded observer
against an owned fixture, including deadline detach. `selector_trace.gdb.py`
is loaded by GDB with `LDF_SELECTOR_CONFIG` naming a private JSON file containing
`mode=source2`, the freshly identified `pid`/`start_ticks`, `seconds`, private
`log` path, and absolute `modules` paths keyed by `client`, `engine`, `renderer`.
It validates pinned hashes and mapped code before installing 12 software sites.
Only navigate from home to the video settings; do not Apply or cycle fullscreen
for this baseline. The observer stops after a selection-call site or its deadline.
It changes mapped instruction bytes temporarily, makes no inferior calls/data
writes, and must be followed by external original-byte/TracerPid checks. See the
linked report for limitations, cleanup and the staged/current descriptor chain.

Investigation spike, not the startup workaround. It uses SDL's documented
`SDL3_DYNAMIC_API` mechanism to delegate the complete API table to the game's
already loaded vendor SDL, then wraps selected app-facing event functions.
The installed library is not overwritten. The runner accepts only the SHA-256
calibrated on 2026-12-09 and refuses an existing dynamic-API override.

The probe records selected window events at an added event watch and on return
from `SDL_PollEvent`, `SDL_PeepEvents(GETEVENT)`, `SDL_WaitEvent`, or
`SDL_WaitEventTimeout`. It also records filter installation, event enable
changes, and explicit flush calls. Original calls, arguments, results, and
application filter callbacks are forwarded. Watch callbacks consume no events.
Keyboard, text, mouse-button, and motion payloads are not recorded.

The caller-attribution extension records the immediate return location as a
module basename and relative offset, using a non-inlined wrapper. It also
records successful app-facing `SDL_GetWindowSize` / `SDL_GetWindowSizeInPixels`
queries when their results change for a caller/window/API combination. The
cache is bounded to 32 combinations per thread and emits a capacity marker
if exceeded. Missing query records therefore require checking coverage first.
Return values, output arguments and errno are preserved. This is not a full
stack trace or a trace of internal SDL calls compiled directly to `_REAL`.

## Calibration

```sh
python3 experiments/sdl_trace/check.py
```

Seven owned dummy-backend cases compare baseline and instrumented results:
four consuming APIs, peek without consumption, deliberate flush, and rejecting
application filter. Tests verify final-size delivery versus deliberate loss,
private trace permissions, and exclusion of non-window data. The real resize
from 1403 to 1440 is also exercised. This does not reproduce Dota's defect.
Vendor SDL is loaded with `RTLD_GLOBAL` to cover the game's loader behavior.
Checks additionally verify that caller attribution identifies `libffi` in
the Python fixture and that both size getters expose the 1403 and 1440 states.

The `peep` fixture was additionally run inside the installed Steam Linux
Runtime sniper. The probe's required glibc symbol versions are at most 2.17;
no package installation or SDK download is required.

## One controlled game launch

With Dota closed, replace its Steam launch prefix temporarily with:

```text
python3 "/absolute/path/to/linux_display_fix/experiments/sdl_trace/run.py" -- %command% -novid -insecure
```

Use the real project path. Preserve other existing game arguments. Stay on
home outside matchmaking/matches and report band present or absent before
Apply. The `-insecure` argument is for the diagnostic session. This runner
contains no fullscreen cycle; do not arm a second correction helper.

The runner builds with the installed GCC, prints the private trace path,
sets the override only for the launched process tree, and uses `exec`.
Compiled probes are archived by SHA-256; the runner reports that fingerprint
so later source edits do not erase the binary used by an earlier capture.
Files are under ignored `.local/trial-*/` directories, mode 0700, with mode
0600 event logs. No game stdout/stderr stream or broad console log is archived.
Restore the normal Steam launch options after the controlled session.

## Interpretation limits

An event watch is not proof of queue insertion or application delivery.
Application filters can receive and reject an event before the watch; direct
Peep additions can bypass it. A `dequeue` entry records a successful return to
the application with a non-null output; peek is never classified as delivery.
It does not establish that the game's subsequent handler used those values.
Application event-watch/filter callbacks can be an additional handling path.

These are instrumented runs: an extra observer, wrappers and writes can change
startup timing. A healthy run alone cannot establish that the original fault
is fixed. Compare the same build/settings and retain failed or inconclusive
runs. A log must have both `ready` and successful `watch_installed` records
before claiming coverage; an override failure falls back to vendor SDL and is
not a successful trace. Logs identify PIDs in the game's process namespace.

The snapshot sampler from the earlier investigation and the SDL app-boundary
probe have different observation points. Neither alone measures a Vulkan
swapchain directly. The optional explicit layer below observes creation calls.
No permanent product or SDL patch is supplied by this experiment.

The [2026-12-09 comparison](../../docs/research/2026-12-09-sdl-event-delivery.md)
records two valid defective launches, one valid launch without the band, and
the separately retained first activation failure.

The [caller and render-descriptor follow-up](../../docs/research/2026-12-09-source2-live-dispatch.md)
records subsequent runtime and offline findings. After a game update, verify
binary fingerprints again before reusing private structure offsets. The SDL
runner's vendor hash guard and the separate render-state sampler's guards
have different scopes.

## Optional Vulkan extent layer

Add `--vulkan` before `--` in the launch command to enable an explicit Vulkan
layer for that process tree. It forwards instance/device lifecycle, associates
physical devices from enumeration, and records successful surface-capability
results (`KHR` and `2KHR`) and all swapchain-creation requests/results. Every
logical device keeps its own downstream dispatch. Unknown physical-extension
lookups use downstream GPDPA, not a general GIPA fallback. No additional
surface-capability calls, changed extents, or fullscreen transitions are inserted.

The result-tracing extension also wraps `vkAcquireNextImageKHR`,
`vkAcquireNextImage2KHR`, and `vkQueuePresentKHR`. For each swapchain/API it
records the first completed call and subsequent result changes, while counting
all calls, non-`VK_SUCCESS` results, `VK_SUBOPTIMAL_KHR`, and
`VK_ERROR_OUT_OF_DATE_KHR`. Summaries are emitted when a replacement is created
and when the old swapchain is destroyed. Repeated identical results increment
counters without a per-frame write. A zero-call summary means no coverage for
that API, not proof that all its results were successful.

Presentation records describe the command's **aggregate queue result**. With
multiple swapchains that result does not identify which one caused the error;
`present_count` records that distinction. Per-swapchain `pResults`, image-index
outputs, synchronization objects, and input chains are passed through untouched
and are not logged. Present dispatch uses the recorded device of the first
swapchain: valid present calls have at least one, and all belong to the queue's
device. Missing tracking/dispatch or allocation failures mark invalid coverage.
The instance-ready record identifies this extension as
`frame_results: "changes_and_counts_v1"`.

The 2026-12-10 extension adds optional bounded call paths. The game runner
opts in when `--vulkan` is used, unless `LDF_VULKAN_TRACE_PATHS=0` is already
set. Direct layer users opt in with `LDF_VULKAN_TRACE_PATHS=1`. The readiness
record advertises support with `call_paths: "bounded_unwind_v1"`; actual
`call_path` records establish activation and coverage. Each path uses at most
16 unwind frames, starts at the wrapper's independently obtained return address,
and stores module basenames/relative offsets. It accompanies capability queries,
swapchain creation and the first/change frame results, keyed by command,
`begin_ns`, PID and TID. Multi-swapchain presentation emits one path per call.

`caller_found` means that the immediate caller was found in the unwind, not
that its parents were recovered. In the measured Dota, unwind stopped at or
shortly beyond renderer call sites. `unwind_limit_reached=false` is not proof
of a complete stack. Unknown module resolution remains an empty name/zero
offset. Unwinding and module resolution can allocate or take loader locks and
change timing. This observer does not trace engine branches, function returns,
job completion, or every transition between callers that return the same code.
See the [bound call-site and static rebuild map](../../docs/research/2026-12-10-source2-rebuild-path.md).

The layer needs official [Vulkan-Headers v1.4.303](https://github.com/KhronosGroup/Vulkan-Headers/releases/tag/v1.4.303)
under `.local/headers/Vulkan-Headers-1.4.303/include`. The investigation used
the official tag archive with SHA-256
`fdf0e2e05356b455137ff97f837c9689ba253ec7d20f87ad81575b9bdbe7fdd4`.
Headers and their license stay in the ignored private build directory; no
system package or game file is replaced. `run.py --vulkan --build-only`
builds and fingerprints both probes without launching a command.

From the repository root, reconstruct the local headers with the following
commands. Check that the archive reports `OK` before extraction:

```sh
install -d -m 700 experiments/sdl_trace/.local experiments/sdl_trace/.local/headers
curl --fail --location --max-time 60 \
  https://github.com/KhronosGroup/Vulkan-Headers/archive/refs/tags/v1.4.303.tar.gz \
  -o experiments/sdl_trace/.local/headers/v1.4.303.tar.gz
sha256sum --check <<'SHA256'
fdf0e2e05356b455137ff97f837c9689ba253ec7d20f87ad81575b9bdbe7fdd4  experiments/sdl_trace/.local/headers/v1.4.303.tar.gz
SHA256
tar -xzf experiments/sdl_trace/.local/headers/v1.4.303.tar.gz \
  -C experiments/sdl_trace/.local/headers \
  Vulkan-Headers-1.4.303/include Vulkan-Headers-1.4.303/LICENSE.md
```

The manifest and binary are archived by the layer's SHA-256. The runner
prepends its manifest directory to an existing `VK_LAYER_PATH`, or otherwise
to `VK_ADD_LAYER_PATH`, and prepends its name to `VK_INSTANCE_LAYERS`, preserving
existing entries. The Vulkan JSONL file is private, mode 0600, in the same
trial as the SDL log. It contains monotonic begin/end times, result codes,
extents, and local Vulkan object identities, without broad console output.

Calibration uses two simultaneously live instances/devices and unmapped X11
windows of known sizes. New surfaces avoid depending on whether an unmapped
window's resize has updated the driver's existing surface cache. It checks
both capability entrypoints, four successful swapchain creations, distinct
dispatch records, destruction, unknown-command NULL forwarding, and environment
preservation. Original and instrumented fixture outputs must match:

```sh
python3 experiments/sdl_trace/vulkan_check.py
python3 experiments/sdl_trace/vulkan_check.py --runtime
```

Both passed on 2026-12-09, including the installed sniper runtime. The layer
requires at most glibc 2.17. These are forwarding calibrations, not a Dota
reproduction or a guarantee of unchanged startup timing. Check that the actual
game log has successful instance, device, and swapchain records before claiming
coverage. The layer's log failure reports an incomplete capture; it does not
replace Vulkan results. A successful swapchain creation establishes the
requested allocation extent, not the engine's later viewport or input mapping.

The additional result checks exercise unchanged forwarding, failure outputs,
two devices, multi-swapchain aggregate results, repeated-result suppression,
replacement summaries, and exact counters using a controlled downstream stub:

```sh
python3 experiments/sdl_trace/vulkan_frame_check.py
python3 experiments/sdl_trace/vulkan_frame_check.py --runtime
```

The default check also runs eight real acquire/present frames with `vkcube`
before and after layer activation. This briefly opens a separate test window.
The runtime variant tests controlled returns inside sniper; the existing
`vulkan_check.py --runtime` separately validates real surface/swapchain dispatch.
These checks calibrate observation, not Dota's recreation trigger.

On 2026-12-10 the controlled frame checks passed on the host and inside sniper
with paths enabled: 19 paths identified the owned fixture, with unchanged
forwarding/output checks and exact counters. The real GPU check identified
`vkcube` in capability, creation, acquisition and presentation paths and
completed eight frames. Surface/swapchain forwarding checks also passed on the
host and in sniper with paths disabled. The calibrated layer SHA-256 was
`598b4e77329e6cdeb17a918bf15e703231a479fe38f8e6fe80ecad5ee46c01b9`.
The earlier archived probe remains unchanged for historical captures.

The [protocol note](../../docs/research/2026-12-09-vulkan-layer-protocol.md)
links the Khronos loader and API contracts used by this implementation.

## Optional internal Source 2 handoff observer

This intrusive diagnostic is distinct from the read-only sampler. It targets
only the exact renderer fingerprint and mapped-code guards in
`internal_trace.gdb.py`, on a diagnostic Dota home outside queue/match with
`-insecure`. It uses four temporary software breakpoints and one hardware
access watchpoint on a captured success byte. There are debugger pauses and
temporary mapped instruction-byte changes, with no inferior calls, intended
game-data writes or changes to the vendor files on disk.

Calibrate before game use:

```sh
python3 experiments/sdl_trace/internal_check.py
python3 experiments/sdl_trace/internal_check.py --gate
```

The first command checks a real two-thread transfer, including a same-value
zero store, consumer reads, success without recreation, output preservation,
and deadline detach. The second opens an owned `vkcube` fixture, checks the
startup stop before swapchain creation, then resumes eight frames. Desktop
and ptrace access are required; sandbox failures are not calibration passes.

With Dota closed and the existing `run.py --vulkan` Steam prefix configured:

```sh
python3 experiments/sdl_trace/internal_watch.py --seconds 45
```

This command arms one launch, opens it through Steam, waits for the opt-in
device-creation gate, binds PID/start identity, verifies code, and attaches GDB.
The runner consumes the private arm token; the layer gate is otherwise off.
Do not create an arm file without the watcher: that would stop startup without
an observer to resume it. The watcher resumes its matching gated process if
setup fails. Internal logs and GDB diagnostics are mode 0600 beside the Vulkan
trace. Observation is bounded to 30–300 seconds, 128 records, and 64 KiB of
scalar/code reads. Only one pending handoff is supported.

The observer removes its watchpoint after the consumer read, removes software
breakpoints at shutdown/deadline, and detaches. Verify the final log and target
state before normal use. Do not reuse PIDs or offsets after a binary change.
The [2026-12-10 handoff report](../../docs/research/2026-12-10-source2-thread-handoff.md)
records the executed transfer and the separate negative startup series.

## Short native-decision profile

The [prepared decision profile and limits](../../docs/research/2026-12-11-native-decision-preparation.md)
extend `internal_trace.gdb.py` with `profile=native_decision`. Calibrate it with:

```sh
python3 experiments/sdl_trace/decision_check.py
```

This command uses only owned C packet/marker fixtures. Normal/deadline cases
check branch/caller linking, unchanged output and post-detach code checksum;
the wrong-target case checks refusal before attach. It does not validate game
register layouts or reproduce Dota's defect. `internal_check.py` separately
checks the original handoff profile, which remains the default.

For a fresh admitted **gate-free** diagnostic game, freeze startup evidence and
classification first. Build a private config with freshly measured fields:

```text
{
  "mode": "source2",
  "profile": "native_decision",
  "pid": <fresh admitted diagnostic PID>,
  "start_ticks": <fresh start ticks>,
  "x11_window": <fresh strict native-window admission XID>,
  "module": "/absolute/game/bin/linuxsteamrt64/librendersystemvulkan.so",
  "engine_module": "/absolute/game/bin/linuxsteamrt64/libengine2.so",
  "seconds": 10,
  "log": "/absolute/private/trial/decision.jsonl"
}
```

The directory/config must be private; the log must not exist. Load with
`LDF_INTERNAL_CONFIG` and the same GDB source command as the handoff observer.
Use an external supervisor as well as its internal timer. Record the attach/setup
interval separately, and verify the monotonic domain before joining native/WSI
logs. The timer starts after setup; no new global hard-timeout guarantee is supplied.

The profile requires diagnostic `-insecure` and a private SDL-log binding,
checks PID/start/comm before attach, pins engine/renderer hashes and mapped code,
and associates primary handle 1 with the supplied XID. It observes seven temporary
software sites and stops after one native epilogue entry or its limits. There
are no hardware watchpoints or inferior calls/data writes. Branch records are
before the conditional jump; pre-call records need the entered update/caller
before claiming an update. `native_epilogue` is before leave/ret, and init entry
does not prove successful replacement. Missing/unlinked sites remain inconclusive.

The context and local retention decoder were live-observed once in
[P3-D](../../docs/research/2026-12-11-native-decision-live.md) and
[P3-E](../../docs/research/2026-12-11-native-control-pair.md); other new-profile
caller routes remain fixture-only. Do not use `internal_watch.py` or arm
its startup gate for this profile. Both live cases took the same flags-2 branch,
with different effective sizes; the branch is not a validated defect detector.
Follow FSD admission, original-byte/TracerPid
verification and cleanup; do not Apply, change flags or cycle fullscreen here.

## Pinned read-only renderer sampler

`read_render_state.py` archives the sampler used by the reports, previously
kept in `/tmp`. On an already running diagnostic game session:

```sh
python3 experiments/sdl_trace/read_render_state.py
```

It locates the unique Dota window, verifies process/start identity, installed
module hashes and selected mapped code, checks the native-window association,
and reads 574 bytes of pinned state with no memory writes or game calls. It
requires permission to read the target's `/proc/PID/mem`. It refuses a missing
target or changed guarded layouts. A game update requires recalibration;
these are private offsets for the recorded binary set, not a stable API.

When launched by this collector, a successful sample is stored mode 0600 beside
the trace. The script preserves the original sampler's guards/measurements,
with repository/home paths derived from its new location. Its archival change
was checked offline against the used script; it did not add another game test.
The [session checkpoint](../../docs/research/2026-12-09-session-checkpoint.md)
lists the next investigation target and restoration boundaries.

## Bounded resolution-selector observer

`selector_trace.gdb.py` observes two pinned client population paths: pending
getter return, current getter return, desktop-query returns and intended
native/custom selection calls. Its current client pin and remapped sites are
documented in the [2026-12-11 retry](../../docs/research/2026-12-11-selector-retry.md).
A changed client requires a new map, rather than replacing only its hash.
The later [manual P1/P2 pair](../../docs/research/2026-12-11-selector-p1-pair.md)
captured effective-descriptor sourcing and native/custom selection in path B
with flags 2; the user confirmed final appearance after each detach.

Before any game launch, follow [FSD admission](../../FSD.md#5-admissão-e-encerramento-de-qualquer-teste-ao-vivo):

```sh
python3 experiments/sdl_trace/selector_preflight.py
python3 experiments/sdl_trace/selector_check.py
```

Run preflight in the actual desktop context; require positive screen dimensions.
The second command runs normal/deadline checks against an owned fixture and
never launches Dota. It validates logging/lifecycle and fixture scenarios,
not vendor register layouts or an executed game selection. Freeze the complete
video file immediately before launch and keep the game at home outside queue
and match, without Apply, radio changes or a fullscreen cycle.

For an admitted diagnostic process, create a private configuration file with
these fields. The angle-bracket values below are placeholders requiring fresh
inspection, not historical process identities:

```text
{
  "mode": "source2",
  "pid": <fresh diagnostic PID>,
  "start_ticks": <fresh /proc/PID/stat start ticks>,
  "seconds": 120,
  "log": "/absolute/private/trial/selector.jsonl",
  "modules": {
    "client": "/absolute/dota/game/dota/bin/linuxsteamrt64/libclient.so",
    "engine": "/absolute/dota/game/bin/linuxsteamrt64/libengine2.so",
    "renderer": "/absolute/dota/game/bin/linuxsteamrt64/librendersystemvulkan.so"
  }
}
```

Keep the directory mode 0700 and configuration mode 0600; the log must not
already exist. The observer creates its log mode 0600. Bind the target through
fresh inspection and verify its diagnostic arguments before attachment:

```sh
LDF_SELECTOR_CONFIG="/absolute/private/trial/selector-config.json" \
  gdb -q -nx -batch -ex "source experiments/sdl_trace/selector_trace.gdb.py"
```

Wait for `ready` before opening the Video panel. Software breakpoints temporarily
alter mapped instructions and debugger stops affect timing. The observer makes
no inferior calls or intended game-data writes; it stops at its deadline or
the first selection call, removes breakpoints and detaches. The selection
stop is **before** the call, not proof of its return or final appearance.
Descriptor pointers are retained by thread/frame/panel because `r12` is later
reused for a control. Attach-time context alone does not identify the UI source.

Record navigation/focus separately. XTest accepting a movement request did not
establish actual movement in the latest attempt; verify coordinates and focus
before any button, or use manual panel opening. Zero executed sites means an
inconclusive capture. Before closing only the identified diagnostic process,
freeze evidence, verify TracerPid=0 and original breakpoint-site bytes, and
complete FSD cleanup. The [latest checkpoint](../../docs/research/2026-12-11-session-checkpoint.md)
records the remaining boundary and temporary Steam options.

## External native observer for P3

`native_watch.py` is a separate X11 observer with its own connection. It selects
root notifications before launch, subscribes to newly created candidates, and
retains bounded event metadata in RAM until PID/start/SDL-log/window binding.
Only the bound target and allowlisted root records are persisted. It sends no
game input, WM request or fullscreen cycle. Its source and the controller below
are experimental; the [classified P3 report](../../docs/research/2026-12-11-p3-native-timing.md)
records their actual coverage, calibration and timing limits.

Calibration uses owned, unmapped windows, without launching the game:

```sh
python3 experiments/sdl_trace/native_check.py
```

It covers baseline preservation, delayed identification/prebinding resize,
subscription through reparenting, synthetic ConfigureNotify distinction,
another connection's event queue/mask, and a no-binding deadline. The later
[unattended checks](../../docs/research/2026-12-11-p3-unattended.md) add negative
cases and expose a failing strict `_NET_WM_PID` type check. Passing the basic
fixture does not establish the whole [proposed protocol](../../docs/research/2026-12-11-p3-native-protocol.md).

**Before another live P3 run**, fix/calibrate strict property/identity validation
and individual native-query brackets, and address or explicitly record the
remaining discovery/coverage gaps. The following is the historical controller
invocation used for the classified captures, not admission of its current
unrevised source for another startup:

```sh
timeout 115s python3 experiments/sdl_trace/native_round.py
```

The controller performs positive-screen preflight, refuses an existing game or
arm token, checks pinned modules/probes and requires the existing `run.py --vulkan`
Steam prefix without the correction wrapper. After native readiness it freezes
a full private video snapshot immediately before launching. It captures about
30 seconds after initial swapchain creation with unchanged SDL/Vulkan probes,
then takes a guarded renderer sample and stops the native observer. It changes
no Steam option. Keep the diagnostic game focused on the home screen outside
queue/match until capture finishes; record the user's visual verdict separately.

It **leaves the identified game open**. The caller must freeze evidence, record
the verdict and finish FSD cleanup using a freshly rechecked PID/start tuple.
The external timeout bounds the controller, not the game's lifetime. Error paths
save the admitted identity privately and clean up the observer; they do not
authorize closing any other game.

Snapshot bounds currently cover groups of queries, not individual `XGetGeometry`
calls; fields are not atomic. Event stamps are dequeue observations. Vulkan
intervals include post-dispatch logging delay. The creation/subscription gap and
incomplete strict property validation prevent claims of complete early coverage
or exact native geometry at the first WSI query. P3 classification is complete
for the saved cases; P3's causal exit criterion remains unmet.
