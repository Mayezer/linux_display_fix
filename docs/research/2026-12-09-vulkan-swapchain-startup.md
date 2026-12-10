# Both launches start at 1403; only the band-free launch replaces the swapchain

Date: 2026-12-09, America/Sao_Paulo. Status: controlled pair completed;
the differing recreation behavior is observed, but its trigger is unresolved.
[Selected machine-readable evidence](2026-12-09-vulkan-swapchain-results.json).

Follow-up: [selective frame results and one controlled recovery](2026-12-09-vulkan-frame-outcomes.md)
record acquisition/presentation returns in four later openings. That later
round did not recapture this pair's natural recreation with frame-result tracing.

## Result

An explicit Vulkan layer recorded the actual downstream surface-capabilities
returns and swapchain-creation requests/results. Both launches initially
reported `currentExtent`, `minImageExtent`, and `maxImageExtent` of **3440 x 1403**
through both `vkGetPhysicalDeviceSurfaceCapabilitiesKHR` and its `2KHR` variant.
Both successfully created an initial swapchain of that size.

The band-free launch subsequently queried 3440 x 1440 and successfully created
a second swapchain on the same surface. Its `oldSwapchain` identifies the first
swapchain. The replacement call began 9.130 seconds after the first creation
completed. The defective launch had no second capabilities query or creation
through its guarded state sample, 33.856 seconds after the first creation.

| Measurement | Band present: PID 183512 | Band absent: PID 184349 |
| --- | --- | --- |
| Initial capabilities, both APIs | 3440 x 1403 | 3440 x 1403 |
| First successful swapchain extent | 3440 x 1403 | 3440 x 1403 |
| Later capabilities / replacement | None by cutoff | 3440 x 1440 / success |
| Swapchains created by cutoff | 1 | 2 |
| Observed time after first creation | 33.856 s | 22.436 s |
| App-facing SDL size queries | All recorded heights 1440 | All recorded heights 1440 |
| Final resize / pixel events returned to InputSystem | 1440 / 1440 | 1440 / 1440 |
| Later external client / engine native-event pair | 3440 x 1440 | 3440 x 1440 |
| Later requested renderer descriptor | 3440 x 1440 | 3440 x 1440 |
| Later effective descriptor / engine selected pair | 3440 x 1403 | 3440 x 1440 |
| Later stored surface extent | 3440 x 1403 | 3440 x 1440 |

Thus an initial 1403 query/allocation alone does not distinguish the two
outcomes. The distinguishing observation in this pair is subsequent replacement
at 1440. It is consistent with the static renderer clamp described in the
[previous descriptor comparison](2026-12-09-vulkan-request-effective-size.md),
but that internal clamp execution and the initial caller descriptor were not
directly traced. No root-cause component is assigned by this result.

The user reported the visible outcomes before Apply. Their established rule
associates the defective launch's band with misaligned clicks; no numeric
displacement is inferred. Input accuracy in the band-free launch was not
independently measured. No additional `sys_info` was requested for this pair:
the sizes above come from actual Vulkan calls and guarded read-only state.

## SDL and timing

Both traces observed the final 1440 resize and pixel-size events returned from
`SDL_PeepEvents(GETEVENT)` to `libinputsystem.so+0x432ac`. The watch also observed
transient 1403 events and later 1440 events in each launch. These watch records
do not establish when the underlying X server changed geometry; they were
recorded later than the initial capabilities queries in both runs.

All recorded app-facing size queries in this pair returned 1440, including
the renderer's `+0x5a06b6` call site. This differs from the earlier defective
capture, which also recorded temporary 1403 getter results. SDL cache/event
observations and the Vulkan surface query therefore need distinct timelines.
No synchronous X11 geometry query accompanied the first Vulkan measurement.

## Capture binding

The temporary command was the existing SDL runner with `--vulkan`, preserving
game arguments, including `-novid -insecure`. No correction helper, Apply, or
video-setting change was requested. The consecutive launches used identical
instrumentation:

- Vulkan layer SHA-256:
  `c0a32f6e61cff8b55be5b8c9846447ef610d73afca8dda40b2f044ffb28dda81`.
- SDL shim SHA-256:
  `6fe8ab4ee50697d16e3ae09a4b7fba2e8222fa3947e3be9d5276fed2eb193f93`.
- Defective private trial `trial-2rvepia1`, PID 183512, start ticks 2049147.
- Band-free private trial `trial-5sgdq4il`, PID 184349, start ticks 2058120.

Both logs have successful instance/device creation, successful SDL observer
registration, and no size-query capacity marker. All captured capabilities and
swapchain calls returned `VK_SUCCESS`. Private evidence files preserve the
records through each state sample's monotonic cutoff, rather than relying on
later-growing logs. The public JSON includes the snapshot/evidence hashes.

Each state sample re-identified the unique Dota window and process start,
verified pinned installed SDL/engine/renderer hashes and selected mapped code,
and read 574 bytes with zero memory writes or game calls. The module hashes
match the earlier post-update binaries; no new full game-version report is
claimed. Probes and raw traces remain in ignored private directories.

## Instrumentation validation

The [temporary layer and calibration](../../experiments/sdl_trace/README.md#optional-vulkan-extent-layer)
use the official Khronos loader protocol and pinned headers. Two simultaneous
instances/devices, both capabilities APIs, four successful swapchain creations,
cleanup, unknown-command NULL forwarding, and launch-environment preservation
were checked. Baseline and instrumented fixture outputs matched on the host
and inside the installed Steam Linux Runtime sniper. The seven existing SDL
calibration cases also passed after the runner extension.

The fixture uses unmapped owned X11 windows and fresh surfaces of known sizes.
An earlier fixture attempt resized an existing unmapped window; its existing
surface query retained the previous extent, so that attempt failed the fixture
assertion before layer activation. The replacement fixture avoids treating that
driver behavior as a forwarding failure. Neither fixture reproduces Dota's bug.

The layer issues no extra Vulkan queries, consumes no SDL events, and forwards
the original arguments/results. Logging and observers can still change timing.
This one pair is not a reproduction-frequency estimate, a permanent fix, or
additional validation of the existing fullscreen workaround's historical counts.

## Next discriminating measurement

Trace the recreation trigger, particularly acquisition/presentation results
and the renderer path requesting the second swapchain. Ranked predictions:

1. A WSI invalidation/suboptimal result occurs in the band-free run before
   replacement but is absent from the defective run. Selective result logging
   should reveal that difference without logging every successful frame.
2. Both runs receive a comparable WSI result, but renderer state/update policy
   acts differently. The same return codes with different recreation behavior
   would move the investigation to that branch.
3. A different engine condition requests replacement without either result.
   Recreation caller/state attribution would identify the other trigger.

Relevant Vulkan result and extent contracts:
[surface capabilities](https://docs.vulkan.org/refpages/latest/refpages/source/VkSurfaceCapabilitiesKHR.html),
[swapchain creation](https://docs.vulkan.org/refpages/latest/refpages/source/vkCreateSwapchainKHR.html),
[image acquisition](https://docs.vulkan.org/refpages/latest/refpages/source/vkAcquireNextImageKHR.html),
[presentation](https://docs.vulkan.org/refpages/latest/refpages/source/vkQueuePresentKHR.html).
