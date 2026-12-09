# Requested size stays 1440 while the effective descriptor remains 1403

Date: 2026-12-09, America/Sao_Paulo. Status: post-update controlled comparison;
initialization chronology and the complete root cause remain unconfirmed.
[Selected machine-readable evidence](2026-12-09-vulkan-request-effective-results.json).

Follow-up: the [direct Vulkan startup trace](2026-12-09-vulkan-swapchain-startup.md)
subsequently measured the actual capabilities returns and swapchain creations.
The chronology limits below describe this earlier, separate comparison.

## Result

The game was updated to Steam build ID `27271965`. The installed SDL,
InputSystem, engine and Vulkan-renderer hashes matched the previously
validated binaries, so the guarded probes could reuse those layouts.
The defective game report identifies build `10996`, revision `11326811`.

Two fresh post-update launches used the same probe, `-novid`, and `-insecure`,
with no startup correction, Apply, or requested video-setting changes:

| Measurement | Band absent: PID 175574 | Band present: PID 176302 |
| --- | --- | --- |
| External client / engine native-event pair | 3440 x 1440 | 3440 x 1440 |
| Current requested renderer descriptor | 3440 x 1440 | 3440 x 1440 |
| Current effective renderer descriptor | 3440 x 1440 | **3440 x 1403** |
| Stored surface extent | 3440 x 1440 | **3440 x 1403** |
| Engine coordinate-mapping selected pair | 3440 x 1440 | **3440 x 1403** |
| Requested / effective flag bytes | 2 / 2 | 2 / 2 |
| Final SDL resize / pixel events delivered | 1440 / 1440 | 1440 / 1440 |
| New `sys_info` render / display size | Not queried | 3440 x 1403 / 3440 x 1440 |

The same current request therefore coexists with different effective sizes.
The failing state is not explained by a **current** requested height of 1403.
The first caller descriptor at creation was not traced, so these snapshots do
not prove that a smaller request never existed earlier.

The user classified the visible outcome. The established band/click rule
applies to the defective launch; no constant or numeric click offset is
inferred. The band-free launch was not independently tested for input accuracy.

## Binding and measurement checks

- Healthy PID `175574`, start ticks `1947306`, private trace
  `.local/trial-71_2heh6/events.jsonl`.
- Defective PID `176302`, start ticks `1952557`, private trace
  `.local/trial-zaivesbo/events.jsonl`.
- Both used probe SHA-256
  `6fe8ab4ee50697d16e3ae09a4b7fba2e8222fa3947e3be9d5276fed2eb193f93`.
- Each trace had successful initialization/observer registration and no size
  query-capacity marker. Each final size event returned to
  `libinputsystem.so+0x432ac` through `SDL_PeepEvents(GETEVENT)`.
- Both scalar samples verified native X11 window `62915175`, render handle 1,
  implementation-code samples, and pinned installed module hashes. Each read
  574 bytes from the target process, with no game calls or memory writes.
- Private `render-state-*.json` and `comparison-evidence.json` snapshots retain
  the selected data and trace cutoff. The public JSON contains their hashes.

The temporary sampler is `/tmp/ldf-read-render-state.py`; it re-identifies the
unique Dota window, checks process start identity and readable mappings, and
refuses changed module hashes. Its offsets refer to this binary set only.
Code samples were matched using ELF PT_LOAD address translation. Installed-file
hashes and sampled mapped code are not a full hash of every loaded code page.

## Startup size-query difference

In the healthy capture, the observed app-facing `SDL_GetWindowSize` queries
returned 1440 at all recorded call sites. In the defective capture:

| Probe sequence | Caller return location | Height returned |
| --- | --- | --- |
| 9 | Vulkan renderer `+0x5a06b6` | 1403 |
| 10 | Engine initializer `+0x3260c0` | 1403 |
| 11 | Engine update `+0x328579` | 1403 |
| 16 | Engine update `+0x328579` | 1440 |
| 22 / 23 | InputSystem event-consumer return `+0x432ac` | 1440 resize / pixel events |
| 25 | Vulkan renderer `+0x5a06b6` | 1440 |

The later descriptor snapshot still had effective height 1403. Thus even a
later native-size query returning 1440 did not coincide with recovery of the
retained effective descriptor. This does not alone identify which branch
returned, whether a rebuild was attempted, or the initial descriptor request.

The collector logs changes per caller/window/API, not every identical query;
internal SDL `_REAL` calls bypass the app-facing wrapper. A recorded query's
return location is not a complete call stack. These are explicit coverage
limits, not evidence that unrecorded operations did not occur.

## Static path consistent with the retained state

The [consumer and size-selection map](2026-12-09-source2-dispatch-static.md)
describes the event-to-internal-record path and engine coordinate mapping.
The [earlier live descriptor sample](2026-12-09-source2-live-dispatch.md)
resolved `RenderDevice003` virtual `+0x20` to renderer `+0x583630`.

The requested descriptor begins at render-window object `+0x18`, with width
and height at `+0x20/+0x24`. The returned/effective descriptor begins at
`+0x21c`, with dimensions `+0x224/+0x228`. Creation `+0x5a0800` copies the caller's
dimension pair into both states; the requested and effective states can then
diverge. The individual flag meanings are not assigned public enum names.

The initialization/rebuild path at `+0x59e28a` calls the function pointer
resolved from `vkGetPhysicalDeviceSurfaceCapabilitiesKHR`. The output structure
places `currentExtent` after two image-count fields. The code at `+0x59e444`
checks its unspecified-width sentinel, stores a specified extent at window
`+0x1b8/+0x1bc`, and at `+0x59e499` limits the effective width and height to the
smaller of their existing values and that extent.
[Vulkan field layout and meaning](https://docs.vulkan.org/refpages/latest/refpages/source/VkSurfaceCapabilitiesKHR.html).

The native-size update routine at `+0x5a0690` can return without updating sizes
when the swapchain/content-scale state and requested flag bits select that
path (`+0x5a074a`). Another path avoids copying native dimensions into the
requested pair when bit 2 is set. Those policies are static observations;
their branch execution was not directly recorded. The current flag bytes were
2 and an existing swapchain member was non-null in both live samples.

Engine selection routines use the returned descriptor dimensions for the
coordinate-mapping pair under the observed nonzero flag mask. This explains
how a 1440 event can coexist with a selected coordinate size of 1403. The code
uses the two size-pair ratios in coordinate calculations; actual cursor
coordinates, viewports, and image allocations were not directly measured.

## Next discriminating test

Trace the **actual return** of the initial surface-capabilities query, the
descriptor before and after the limiting operation, and the swapchain creation
extent. Correlate those points with native-size transitions and subsequent
update-policy decisions. The present stored extent is a cached historical
value, not a fresh Vulkan query of the surface's current size.

This should distinguish a creation-time reduction to a transient 1403 surface
from another earlier descriptor/update sequence. No driver blame, universal
SDL defect, final fix, or performance-neutrality claim follows from this
single-system comparison. The ordinary workaround and its historical counts
remain unchanged. No new game opening is needed to complete this recorded round.
