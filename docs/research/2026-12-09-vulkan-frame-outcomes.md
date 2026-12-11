# Persistent SUBOPTIMAL, then OUT_OF_DATE and recovery during a fullscreen cycle

Date: 2026-12-09, America/Sao_Paulo. Status: four startup captures and one
controlled intervention completed; the responsible component and the original
natural-recreation trigger remain unresolved.
[Selected measurements](2026-12-09-vulkan-frame-results.json).

Follow-up: the [2026-12-10 call-site and rebuild map](2026-12-10-source2-rebuild-path.md)
binds the API returns to renderer call sites and maps the static worker-result
handoff to recreation. Its new opening and intervention are a separate series.

## Result

The new probe records changes in acquisition/presentation results and counts
every intercepted call. Two unmodified defective sessions continued presenting
the original 3440 x 1403 swapchain with persistent `VK_SUBOPTIMAL_KHR`, while
acquisition returned `VK_SUCCESS`. Neither had `VK_ERROR_OUT_OF_DATE_KHR` or
a replacement swapchain through shutdown.

A band-free control created its swapchain at 3440 x 1440 immediately. It also
had transient `SUBOPTIMAL` returns. The presence of that return alone therefore
does not distinguish the visible defect in these captures.

In a third defective session, one controlled fullscreen-cycle attempt was
followed by `OUT_OF_DATE` on presentation and acquisition, fresh capabilities
of 3440 x 1440, and a successful replacement swapchain. The guarded renderer
descriptor and engine coordinate-selection pair both changed from 1403 to
1440. The user confirmed that the band disappeared and clicks aligned.

This is a measured recovery sequence in one unchanged process. It supports
investigating invalidation/recreation handling. It does not establish that
handling `SUBOPTIMAL` in a particular way is a universal fix, or that the
previous spontaneous startup recovery had the same trigger.

## Startup observations retained

| Session | Initial swapchain | Outcome before intervention | Complete-session presentation counts |
| --- | --- | --- | --- |
| PID 191970, `trial-c2ucuykm` | 3440 x 1403 | Band; selected/effective height 1403 | 2,914 calls: 2,913 SUBOPTIMAL, zero OUT_OF_DATE |
| PID 192839, `trial-4aqqfuc8` | 3440 x 1440 | No band; selected/effective height 1440 | 8,136 calls: 6 SUBOPTIMAL, zero OUT_OF_DATE |
| PID 193728, `trial-a2fpis8p` | 3440 x 1403 | Band; selected/effective height 1403 | 7,842 calls: 7,841 SUBOPTIMAL, zero OUT_OF_DATE |
| PID 195064, `trial-xrrqd8_p` | 3440 x 1403 | Band; later controlled cycle below | Old swapchain: 9,385 calls, including 9,383 SUBOPTIMAL and one OUT_OF_DATE during the cycle |

The first three complete-session counters include time after their frozen
state samples, through destruction. Their acquisition calls all returned
`SUCCESS`: 2,915, 8,137, and 7,843 calls respectively. The `2KHR` acquisition
entrypoint was not used. All game presentation records had one swapchain;
the logged result is still the queue command's aggregate return.

Final SDL resize and pixel-size events of 3440 x 1440 were returned to the
application in the three unmodified captures. The guarded state snapshots
retained a 1440 requested descriptor and native/event pair, with effective and
selected dimensions differing according to the visible outcome.

The control's first legacy capabilities call returned 1440, while the next
`2KHR` call returned 1403; swapchain creation requested 1440 and succeeded.
Both observations are retained. There was no synchronous X11 measurement at
either query, so this does not establish a driver inconsistency rather than a
window transition between calls.

The new control did not reproduce the [earlier spontaneous 1403-to-1440
replacement](2026-12-09-vulkan-swapchain-startup.md). After retaining all four
openings, the test used the already validated external cycle in the existing
defective session. That intervention supplies a separate recovery observation.

## Same-process intervention

PID 195064 and start ticks 2196476 were verified before and after. Its first
swapchain had existed for approximately 99.158 seconds when the test was armed.
The pre-intervention sample showed effective/selected height 1403 even though
the external client, current request, and native/event pair were already 1440.

One `fullscreen_cycle.py --pilot-dota` attempt ran on the declared home,
outside queue/match. It waited for the Dota window to be active. The helper
observed fullscreen removal and restoration, and verified restored external
attributes. It sent three EWMH state requests: remove, add, then a restoration
add while the transition was completing. This was one helper attempt, not
three startup trials.

| Observed point | Time relative to helper arming |
| --- | --- |
| Presentation returns OUT_OF_DATE, old-chain call 9,385 | approximately 217 ms |
| Acquisition returns OUT_OF_DATE, old-chain call 9,387 | approximately 221 ms |
| Fresh legacy capabilities return 3440 x 1440 | approximately 239 ms |
| `2KHR` capabilities also return 3440 x 1440 | approximately 239 ms |
| Replacement creation begins, requests 3440 x 1440 | approximately 242 ms |
| Replacement creation succeeds, links `oldSwapchain` to the first | approximately 247 ms |

These times use external arming and monotonic API-call timestamps; they are
not exact timestamps of the window-manager request delivery. The old swapchain
statistics at replacement record 9,383 `SUBOPTIMAL` presentation results and
one `OUT_OF_DATE`. Acquisition recorded 9,386 successes followed by one
`OUT_OF_DATE`.

The sampled intermediate client geometry was `(0,32,3440,1440)`, compared with
`(0,0,3440,1440)` before and after. The cycle changed window-manager state and
position; its sampled client height did not shrink. It must not be modeled as
an isolated substitution of a Vulkan return code.

The replacement began acquiring/presenting successfully. Transient
`SUBOPTIMAL` results also appeared on that 1440 chain and returned to `SUCCESS`.
The later guarded sample had requested, effective, stored-surface, native/event,
and selected-coordinate dimensions all at 3440 x 1440, with flag bytes still
2. The user independently confirmed both the corrected image and aligned clicks.

## Calibration and binding

All four games mapped the same archived Vulkan probe, SHA-256
`eaae3ea32c5c628ff70cadd77dbc345080604429065399fe1eb51ca6764a7170`,
with the `changes_and_counts_v1` feature marker. The SDL probe remained
`6fe8ab4ee50697d16e3ae09a4b7fba2e8222fa3947e3be9d5276fed2eb193f93`.
Installed SDL/engine/renderer fingerprints and selected mapped code samples
matched the guarded layouts. Each renderer sample read 574 bytes and made no
game calls or memory writes. The intervention itself used external X11 requests.

Controlled downstream tests verified unchanged arguments/results, preserved
failure outputs, two-device dispatch, multi-swapchain aggregate results,
result-change suppression, and exact counters. They passed on the host and
inside Steam Linux Runtime sniper. A host `vkcube` calibration completed eight
real acquire/present calls before and after instrumentation. Existing real
surface/swapchain fixtures also matched baseline on the host and inside sniper.
See the [probe and commands](../../experiments/sdl_trace/README.md#optional-vulkan-extent-layer).

Private evidence freezes the records at each scalar sample, preserves separate
through-shutdown counters, verifies the mapped probe, and retains the cycle
report. Public JSON contains selected fields, normalized swapchain identities,
and evidence hashes. Raw logs, local addresses, and private snapshots stay local.

## Interpretation and next step

`SUBOPTIMAL` is a non-negative status: presentation can remain usable despite a
surface mismatch. `OUT_OF_DATE` is an error indicating that continued use needs
attention. The two returns should not be treated as equivalent failure codes.
[Khronos result definitions](https://docs.vulkan.org/refpages/latest/refpages/source/VkResult.html).

The next discriminating step is to trace the renderer's response to these
returns and its retained effective-size/update state. The observations narrow
the question from an absent resize event to the condition that requests a
rebuild, while leaving the initial transient extent and original spontaneous
recreation unresolved. No specific renderer branch has been confirmed by these
API records. An offline search of result-code comparisons alone is insufficient
to identify that branch.

One cycle can affect several layers, and instrumentation can affect startup
timing. These four openings and the intervention are separate from the original
41-opening workaround account. They provide neither a new success-rate estimate
nor a permanent fix or final component attribution.
