# P3-D: native 1403 before WSI and an executed retention branch

Date: 2026-12-11, America/Sao_Paulo. **One live diagnostic opening completed.**
The user confirmed home with the band and maintained focus during startup.
This round used the [v2 native observer](2026-12-11-native-query-calibration.md)
and, after freezing startup, the [internal decision profile](2026-12-11-native-decision-preparation.md).
[Selected results, identities and evidence hashes](2026-12-11-native-decision-live-results.json).

Follow-up: [the matched P3-E control](2026-12-11-native-control-pair.md) also
started at 1403, recovered to 1440 before GDB, and took the same later flags-2
return branch. The original D measurements and limits remain unchanged below.

The native routine was directly observed reading 3440×1440 while requested
height was 1440 and effective height remained 1403. With an existing swapchain
and flags 2, its conditional branch reached the shared epilogue without entering
update, initialization or recreation in that invocation. Separately, a native
geometry query returned 1403 **before** the first WSI query. These establish a
temporal precursor and one local retention route; they do not identify the
resize actor or establish final game/SDL/WSI/driver/WM attribution.

## Admission and phases

Preflight reported 3440×1440, with no existing Dota/GDB or arm token. A fresh
complete video snapshot was frozen immediately before launch. Installed
engine/renderer/SDL/InputSystem and calibrated probe/source fingerprints matched;
the client was also fingerprinted. Steam build was 27304778. Actual diagnostic
Steam options and full video content matched the preceding P3 series.

The startup had SDL/Vulkan forwarding probes and an external X11 observer,
but no debugger, gate, Apply, radio change, fullscreen cycle or agent input/WM
request. Instrumentation can affect scheduling; this is not an uninstrumented
baseline or an overhead measurement. Native early coverage remains explicitly
incomplete under the declared discovery/WM gaps.

| Frozen startup state | Value |
| --- | --- |
| Requested / engine-event size | 3440×1440 |
| Effective / stored extent / engine-selected size | 3440×1403 |
| Requested and effective flag bytes | 2 / 2 |
| Successful swapchains | One, 3440×1403 |
| Final external geometry | 3440×1440 |
| User verdict | Home with band; focus maintained for initial capture |

The band also carries misaligned clicks under the user's standing confirmation;
no numerical displacement was measured. The resolution panel was not opened.
This diagnostic case does not alter the historical workaround counts.

## Individual native queries and initial WSI

Zero is the first legacy capabilities dispatch begin. Native intervals include
decoding/XSync error checking; Vulkan ends are post-dispatch log stamps and can
include lock delay. Native events use dequeue time, not server occurrence time.

| Observation | Begin…end, ms | Height |
| --- | --- | --- |
| First recorded `XGetGeometry` | −21.718792…−21.677839 | 1440 |
| Reduced-geometry `XGetGeometry` | −0.250741…−0.179809 | 1403 |
| `vkGetPhysicalDeviceSurfaceCapabilitiesKHR` | 0…0.124453 | 1403 |
| `vkGetPhysicalDeviceSurfaceCapabilities2KHR` | 0.209658…0.470441 | 1403 |
| Initial `vkCreateSwapchainKHR` | 0.573373…51.348122 | 1403 requested |
| First recorded restored-1440 `XGetGeometry` | 41.163166…41.200058 | 1440 |

A nonsynthetic 1403 ConfigureNotify was dequeued at −0.932221 ms. The 1403 query
ended **0.179809 ms before** WSI dispatch. This establishes reduced native
geometry earlier in this case, without an atomic native/WSI snapshot, exclusion
of intervening changes, or complete discovery of earlier transitions. The
restoration query is inside the enlarged creation interval; it does not prove
restoration before the exact Vulkan return or assign responsibility to a frame.

There were 152 snapshot groups and 2,739 individual queries, with no query errors,
buffer drops or parent-check disagreements. Exact class/PID/start/window binding
and matching clock domains were checked. The log has FocusIn and no FocusOut;
the user's confirmation covers that startup interval, not a complete action history.
Cutoff was 30.326933719 seconds after initial creation's log stamp. Acquisition
recorded SUCCESS; presentation changed SUCCESS→SUBOPTIMAL, with no OUT_OF_DATE
or replacement in the frozen window.

## Executed decision after startup freeze

The debugger was invoked 140.659 seconds after cutoff and after classification.
Focus/actions in that gap were not independently timed. The before-attach sample
still had effective 1403. The debugger invocation lasted 1.190909934 seconds;
this is not an exact game-pause measurement. Native/game/debugger clock namespace,
offsets and boot matched.

PID/start/comm, diagnostic arguments/log binding and gate-free checks passed.
Engine context matched primary handle 1, renderer getter and admitted native XID.
File fingerprints and selected mapped code passed before installing seven
temporary software sites. One main-thread invocation produced:

| Executed site | Measurement |
| --- | --- |
| `0x5a06b6`, dimensions ready | Routine output and request 3440×1440, effective 3440×1403, flags 2, existing chain. The output is not a direct X11 query. |
| `0x5a074c`, after `test al,3`, before JNE | AL=2, low bits=2, ZF=false; same invocation/thread/window. |
| `0x5a0718`, shared epilogue | Same state; no native update-call, common update, init or recreate entry in this invocation. |

The observed condition and destination establish this local size-update bypass.
Frame identity was checked internally; raw rows export invocation/TID/window,
not a separate frame pointer. The epilogue stop is before leave/ret, not a completed
function return. Other invocations and callers are not excluded by this trace.

Capture reached its boundary without deadline/event/read exhaustion: eight rows
and 415 scalar/code bytes read by GDB. No hardware watchpoint, inferior function
call, intentional game-data write or forced result/flag was used. After removing
software breakpoints and detaching, TracerPid=0 and 15 external 16-byte comparisons
(240 bytes read, including overlaps) matched original engine/renderer code.
The post-detach sample remained requested/native 1440 and effective/stored/selected
1403. No replacement appeared before the post-observation freeze.

## Lifecycle, environment and cleanup

Later teardown counters cover the **whole process**, including the gap, debugger
and shutdown: 19,124 acquisitions, all SUCCESS; 19,123 presentations, with 19,122
SUBOPTIMAL and one SUCCESS. One swapchain, no OUT_OF_DATE, and swapchain/device/
instance teardown were logged. These are not 30-second baseline counts.

Versions sampled after closing: kernel 7.3.8-300.fc45.x86_64, GNOME Shell/Mutter
51.1-1.fc45, XWayland 24.1.15-1.fc45, GeForce RTX 5060, NVIDIA 620.85.02.
Session was GNOME Wayland with an X11 game window. The prelaunch file contained
3440×1440, fullscreen=0, nowindowborder=1 and monitor_index=0; saved refresh
numerator/denominator were zero. No refresh rate was inferred from those zeros,
nor a semantic mode name from private flags 2.

After evidence freeze, only this admitted PID/start was closed with SIGTERM;
no SIGKILL was needed. Full video content stayed identical to its immediate
prelaunch copy, SHA-256
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
Steam options were preserved and no configuration restoration was performed.
Final check found no game, GDB, observer/controller or arm token.

## Decision and next discriminating test

P3 now has a measured native-1403 phase before initial WSI and an executed
post-startup retention route. The native transition's producer, exact state at
the callback and different startup/recovery outcomes remain open. P3 remains
partial; no causal P4 intervention or permanent fix was performed.

Next compare a band-free control with the same current probes/configuration:
individual native query order versus first WSI, then the same bounded branch
after startup freeze. Keep probe/focus differences explicit. Observing the actor
behind the native resize needs a separate prediction; a 37-pixel frame is neither
WM blame nor a measured click displacement.

Sources/reports remain local; no commit, push or upstream message was made.
Raw traces, snapshots, identities and bounded execution helpers remain private
under ignored `.local/`.
