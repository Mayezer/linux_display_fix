# Source 2 resize-event dispatch: static vendor-binary findings

Date: 2026-12-09. This note records offline inspection of the installed vendor
ELFs with `objdump`, `readelf`, and direct file reads. No game calls, breakpoints,
live-memory reads, or changes to the binaries were performed for this note.
Offsets below are ELF virtual addresses relative to each module's load bias,
not file offsets. Function names are inferred unless explicitly anchored by
an embedded string or imported symbol.

## Evidence identity and limits

Primary artifacts are under
`$HOME/.local/share/Steam/steamapps/common/dota 2 beta/game/bin/linuxsteamrt64`:

| Module | SHA-256 | GNU build ID |
| --- | --- | --- |
| `libinputsystem.so` | `15a8c0e8e86d14cfd0a6647a13f4d9f4dab94a3929583074d88fd17a3c99f2fb` | `e550e1ac9e531a85da7e16e2c2b2e7b909d92bd6` |
| `libengine2.so` | `34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5` | `a445a41ca1e45c4529ae71872fb403ffa8378414` |

The parent investigation reports a defective live launch with final SDL resize
delivery to `libinputsystem.so+0x432ac`, internal logical/pixel sizes of 1440,
and game-reported render height 1403. That runtime evidence is external to this
offline inspection. A branch identified here is **capable of executing**; its
presence does not establish that the defective launch took it.

Stripped binaries cause `objdump` to label many unrelated functions as offsets
from the nearest exported symbol. Those labels are not accepted as function
names. Address arithmetic and instructions, relocations, imported-symbol
resolution, and embedded strings are the evidence used here.

## Check 1 — input-system getters and the exposed event buffer

The primary input-system vtable address point is `0x79240`. Relative relocations
establish these entries; instruction bodies establish their behavior:

| Slot / byte offset | Function | Behavior |
| --- | --- | --- |
| 15 / `0x78` | `0x43650` | Poll routine; calls `0x431d0`. |
| 27 / `0xd8` | `0x3b6a0` | Returns signed 32-bit value at `this+0x24c0`; event-count getter candidate. |
| 28 / `0xe0` | `0x3b6b0` | Returns pointer at `this+0x24c8`; event-data getter candidate. |
| 29 / `0xe8` | `0x3b6c0` | Returns `this+0x24c0`; event-vector accessor candidate. |

The writer path at `0x41f60` looks up the SDL window from the event window ID,
appends a `0x38`-byte record, and sets its type to `0x68` at record offset `0x08`
(`0x41fdc`/`0x41fdf`). The parent independently traced its width and height
payloads at `+0x20` and `+0x28` and the native SDL window at `+0x00`.

The append vector is `this+0x1280` / pointer `this+0x1288`, with a `0x1240`
displacement selected when byte `this+0x4a` is nonzero. The exposed getter buffer
is therefore the displaced vector. The poll routine's false-argument path sets
that byte to one before polling and clears it afterward (`0x43672`, `0x43752`).
The true-argument path at `0x43768` calls the event pump without setting it.
Capture the selector and distinguish the two vectors; one buffer snapshot
cannot represent both paths.

The SDL wrapper returns before input-system processing resumes at `0x432ac`.
Conversion/appending of that particular event happens later. A snapshot taken
inside the same SDL call can observe preceding records, not prove conversion
of the event that is just returning. Correlate a later boundary and identity.

## Check 2 — engine consumption and a window-identity gate

Engine function `0x3b64e0` has embedded profiler/source anchors
`OnClientProcessInput` (`0x228d1b`) and `inputservice.cpp` (`0x223cd4`). It loads
the input-system interface from `0xc92250`, calls virtual `+0xd8` at `0x3b65db`
and `+0xe0` at `0x3b65f6`, then walks records with stride `0x38`.

At `0x3b66d0` it tests record type `0x68`. At `0x3b66d9`–`0x3b66e3` it compares
record `+0x00` to the qword at `second_argument+0x00` captured at `0x3b65ff`.
A mismatch skips this handler. A match loads height from record `+0x28` and
width from `+0x20`, and calls engine function `0x326150` at `0x3b66ed`.

This establishes a concrete downstream path and a possible identity rejection.
It does not establish the compared values during the failing startup. The
same function obtains the buffer again near `0x3b6b7c`/`0x3b6b9a`; this is not
evidence that any particular record was handled twice.

## Check 3 — size pairs and descriptor-based selection

These labels describe observed data flow, not public Source 2 field names:

| Engine global | Observed purpose |
| --- | --- |
| `0xc92188` | `RenderDevice003` interface pointer. |
| `0xc92250` | `InputSystemVersion001` interface pointer. |
| `0xa021a0` | Native window passed to platform window queries. |
| `0xa021a8` | Handle passed as the window argument to render-device methods. |
| `0xa021b0` | Third argument saved by initializer; meaning unestablished. |
| `0xa021b8`, `0xa021bc` | Size pair A: native/event dimensions, sometimes content-scaled. |
| `0xa021c0`, `0xa021c4` | Size pair B: selected from A or a render-device descriptor. |

The interface identities come from `.rela.dyn` registration pairs: string
`0x225b5f` (`RenderDevice003`) → storage `0xc92188`, and string `0x236c63`
(`InputSystemVersion001`) → storage `0xc92250`.

Function `0x326150` first stores its incoming width/height into pair A at
`0x32616e`. It calls virtual `+0x20` of the render-device interface with handle
`[0xa021a8]`, obtaining descriptor pointer `p`. It selects pair B as follows:

```text
if ((byte[p+0x25] & 0x13) != 0 || [0xa021a0] == NULL):
    B = (int[p+0x08], int[p+0x0c])
else:
    B = A
```

Thus a handled final-size event need not make both size pairs equal. This is a
static alternate-source choice, not evidence that descriptor dimensions were
1403 or that the branch was wrong. The flags' individual meanings remain
unknown. Function `0x3261d0` divides B's width/height by A's width/height and
uses the ratios in coordinate/scale calculations. That supports investigating
input mapping; it does **not** identify either pair as the Vulkan render target.

## Check 4 — initialization and other writers

Direct RIP-relative references and calls in the full engine `.text` reveal
these additional writers. This catalogue is not exhaustive of writes through
aliases, external modules, or dynamically resolved calls.

| Function / instructions | Write or source |
| --- | --- |
| `0x326090`; packed store `0x3260b0` | Saves incoming `rdi` as native window `a021a0`, `rsi` as render handle `a021a8`, and `rdx` as `a021b0`. |
| `0x3260bb` | Calls imported `Plat_GetWindowClientSize(native, &A.w, &A.h)`. Then updates B with the same descriptor predicate as above. |
| `0x326120` | Clears `a021a0..a021c7`, including both size pairs. |
| `0x3284d0`, call `0x328574` | Calls imported `Plat_GetWindowClientBounds(native, &x, &y, &A.w, &A.h)`. |
| `0x3285b0` | Rewrites A after multiplying by positive `Plat_GetWindowContentsScale(native)`; conversion truncates to integers. |
| `0x3285dc`, `0x3285ee`, alternative `0x328f74`/`0x328f80` | Recomputes B with the same descriptor-versus-native predicate. |
| `0x328b10`, `0x328b19` | Native-window-null branch: obtains A from the two ints returned by virtual `+0xc8` of interface `[0xc922f0]`; its identity remains unestablished. |
| `0x329050` | Zeros A if that alternative source is null. |

The PLT/GOT mappings establish exact imported names: `0x281080` is
`Plat_GetWindowContentsScale`, `0x281890` is `Plat_GetWindowClientSize`, and
`0x281b70` is `Plat_GetWindowClientBounds`.

The initializer's one direct caller found at `0x31d238` passes render handle
`[bootstrap_object+0x498]`. Its native-window argument comes from `0x41a520`,
which calls `RenderDevice003` virtual `+0x30` with that render handle and
returns the result. This separates native window and render handle by data
flow, without assuming their numeric values or layout.

`0x326150` has one direct caller found (`0x3b66ed`); `0x3261d0` has one found
(`0x3285fa`). Neither small routine has a local embedded function-name string.
No connection between these globals and the `sys_info` render-size printout
has yet been established. The examined resize handler does not itself show a
Vulkan swapchain recreation call.

## Next discriminating observation

Correlate the converted final `1440` event record, its window identity, A/B,
the native/render handle pair, and the render-device `+0x20` implementation.
Resolve descriptor access offline from that actual implementation before any
further scalar read. A stable final A/B pair alone cannot prove which writer
ran or which dimensions the renderer allocated. Startup chronology and the
actual predicate remain necessary to distinguish rejection, selection of a
different size source, a later overwrite, and independent renderer handling.
