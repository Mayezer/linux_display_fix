# Source 2 consumer and divergent render descriptor

Date: 2026-12-09, America/Sao_Paulo. This extends the
[SDL delivery comparison](2026-12-09-sdl-event-delivery.md) with caller attribution,
static dispatch analysis, and bounded live scalar reads. Root cause remains
unconfirmed; initialization chronology is still being investigated.

## Observed defective execution

The user reported the band in PID `63115`, start ticks `668408`, with no Apply.
The supplied `sys_info` identified build `10996`, revision `11322021`, Vulkan,
and `render at 3440 x 1403, display at 3440 x 1440`. The user-established
band/click association applies; click displacement was not measured.

The validated caller-attribution probe returned both final 1440 events to
`libinputsystem.so+0x432ac`, after the indirect call at `0x432a5`.
Probe SHA-256: `e294c93e51ce03610e5eea87ec1ea81073f152888d654363c2b8d1968a0e6583`.
Its private trace is `.local/trial-kgymlu_1/events.jsonl` under the probe folder.
The probe identified the expected `libffi` caller in its owned-process tests
and the Steam Runtime calibration before this game launch.

Live reads in this same process subsequently measured:

| Measurement | Value |
| --- | --- |
| External X11 geometry | 3440 x 1440 |
| Engine size pair A (`a021b8/bc`) | 3440 x 1440 |
| Engine selected pair B (`a021c0/c4`) | 3440 x 1403 |
| Render-device returned descriptor size | 3440 x 1403 |
| Descriptor byte at `+0x25` | `2`; mask `0x13` produces `2` |
| Native window present | Yes |
| Render-device window handle | `1` |
| Active extra InputSystem callbacks when sampled | `0` |

Pair B is used in coordinate/scale calculations. It is not independently
identified as the render target. Its height and the descriptor height agree
with the separate game report; that agreement does not measure image buffers.
The individual meanings of the descriptor flag bits are not yet established.

## Measured consumer and static downstream path

The [static binary map](2026-12-09-source2-dispatch-static.md) describes the
input-system poll loop, its optional callbacks, and its fallback. The resize
fallback creates internal record type `0x68` with the final dimensions.
Engine code anchored by `OnClientProcessInput` / `inputservice.cpp` can consume
that record and, when its window-identity check passes, call `0x326150`.
This subsequent execution was not directly traced.

That engine routine stores incoming dimensions in pair A and selects pair B
from the render-device descriptor when the tested flag mask is nonzero.
Other engine writers use the same selection, including a per-update native
window query. Consequently the final A/B snapshot does not identify which
writer last ran. It does establish a persistent alternate-size state in the
captured defective instance.

The live render-device virtual slot `+0x20` resolved to
`librendersystemvulkan.so+0x583630`. Its verified instructions resolve handle
`h` through `device+0x9f0`, stride 16, index `h-1`, and return the window object
plus `0x21c`. The descriptor dimensions are at `+8/+0xc`, and the tested flag
byte is at `+0x25`. Reads of these exact fields produced the table above.

The InputSystem identity was validated through its factory, C++ RTTI
`12CInputSystem`, and virtual poll slot 15 (`0x43650`). An initial guard wrongly
expected internal routine `0x431d0` to be virtual; it refused the sample.
The corrected guard used the actual public poll method before reading the
callback count. The count of zero is a later snapshot, not proof of startup
callback registration or absence throughout the launch.

## Renderer paths requiring a chronology test

Offline inspection of the same renderer binary distinguishes two descriptors:

- Caller/requested descriptor at window-object `+0x18`, dimensions `+0x20/+0x24`,
  flag byte `+0x3d`.
- Returned/effective descriptor at `+0x21c`, dimensions `+0x224/+0x228`,
  flag byte `+0x241`.

Creation `0x5a0800` and update `0x59ff40` copy a caller descriptor into these
states. The initialization path around `0x59e444` can reduce the effective
dimensions using a Vulkan surface extent and stores that extent at
window-object `+0x1b8/+0x1bc`. The function pointer used for the query at
`0x59e28a` is populated from `vkGetPhysicalDeviceSurfaceCapabilitiesKHR`.
The official structure defines `currentExtent` after its two image-count
fields and gives a special unspecified-extent value.
[Vulkan structure definition](https://docs.vulkan.org/refpages/latest/refpages/source/VkSurfaceCapabilitiesKHR.html).

The later update policy at `0x5a0690` queries native size but has early-return
paths controlled by existing swapchain/content-scale state and requested
flag bits. A path at `0x5a074a` returns when requested byte `+0x3d & 3` is
nonzero; a rebuild path also avoids copying native dimensions when bit 2 is
set. These are static capabilities, not traced branches in the captured game.

Two origins of effective 1403 remain distinguishable: the caller already
requested 1403, or a later surface-extent operation reduced a larger request.
The requested dimensions and stored extent were **not obtained in PID 63115**:
the next command was not executed when automatic approval review hit a usage
limit. This was a review-service failure, not an unsafe-action determination.
On resumption the game was closed, so a fresh controlled launch is required.

## Read-only evidence limits

The sampled memory reads were bounded to readable mappings and tied to PID and
start ticks. Implementation code samples matched the installed pinned ELFs
using PT_LOAD virtual-address-to-file translation. The engine-pair/slot probe
read 440 bytes, the descriptor probe 277 bytes, and the corrected InputSystem
metadata probe 896 bytes. No game functions, debugger attachment, memory writes,
or binary changes were used for these samples.

Full mapped-file hash identity remains distinct from the installed-file hashes
and sampled code matches. Raw console/social output was not saved. The new
size-query collector and subsequent requested/effective snapshots will be
recorded separately from this observed execution.

## Resumed size-query calibration and healthy reference

After resumption, the size-query/caller extension passed the seven owned
baseline comparisons and a Steam Runtime calibration. Probe SHA-256:
`6fe8ab4ee50697d16e3ae09a4b7fba2e8222fa3947e3be9d5276fed2eb193f93`.
The runner now retains each compiled probe under its content fingerprint.

The user reported no band in PID `170268`, start ticks `1880747`. Its trace
`.local/trial-5y1amt08/events.jsonl` had successful initialization and observer
registration. The matched read-only sampler recorded:

| State in this band-free launch | Dimensions / value |
| --- | --- |
| External client, engine pair A and pair B | 3440 x 1440 |
| Requested renderer descriptor | 3440 x 1440 |
| Effective renderer descriptor | 3440 x 1440 |
| Stored surface extent | 3440 x 1440 |
| Requested / effective flag bytes | 2 / 2 |
| Swapchain member present | Yes |

The sampler verified native-window association and implementation code against
the pinned installed modules, read 574 bytes, and made zero game calls or
memory writes. The private snapshot is associated with that trace directory;
the selected [baseline data](2026-12-09-render-state-baseline.json) is retained
separately. No new `sys_info` query was made in this reference; descriptor size
is not relabeled as an independently reported render size.

Changed-size query call sites all returned 1440 in this reference:
`librendersystemvulkan.so+0x5a06b6`, `libengine2.so+0x3260c0` and `+0x328579`,
and `libtier0.so+0x241886` and `+0x2418c6`. Final 1440 resize/pixel events were
again returned to `libinputsystem.so+0x432ac`. No query-capacity marker occurred.

The next attempted defective comparison was deferred because the user reported
a game update in progress. Its waiting observer was explicitly stopped; no
post-update game state has been attributed to the pre-update layouts. On
return, verify SDL, engine, input-system and Vulkan-renderer fingerprints;
recalibrate changed layouts before reading them. Then capture requested,
effective, stored extent and size-query chronology in a defective instance.
The question of a smaller original request versus later reduction remains open.
The subsequent [post-update comparison](2026-12-09-vulkan-request-effective-size.md)
obtained the pending current requested/effective fields and records the
remaining initialization-chronology gap separately.
