# Live defective launch: SDL size and Dota render size diverge

Date: 2026-12-09, America/Sao_Paulo. Status: a measured boundary distinction,
not a root-cause finding. Companion notes: [local inventory](2026-12-09-sdl-local-inventory.md)
and [upstream resize path](2026-12-09-sdl-upstream-resize-path.md).

## Result

In the same defective native Dota process, external X11 geometry and SDL's
stored window dimensions were **3440 x 1440**, while Dota's `sys_info` reported
**render at 3440 x 1403, display at 3440 x 1440**. The user reconfirmed that
the band persisted. Under the user's standing [symptom rule](../../AGENTS.md),
the band also confirms misaligned clicks; displacement was not measured.

| Observation | Result | Evidence type |
| --- | --- | --- |
| External X11 client geometry | 3440 x 1440, border 0 | Read-only X11 inspection |
| SDL cached logical size | 3440 x 1440, three samples | Bounded scalar reads from the game process |
| SDL last pixel-size bookkeeping | 3440 x 1440, three later samples | Calibrated scalar fields in the same process |
| Initialized SDL video backend | `x11` | SDL video-device name in process memory |
| Dota render size | 3440 x 1403, in two reports | User-supplied `sys_info` |
| Dota display size | 3440 x 1440, in both reports | User-supplied `sys_info` |
| Bottom band | Present before and after the first SDL sampling | User confirmation |
| Startup correction | Disabled and not performed | Launcher report bound to this PID |

The three logical-size samples occurred between the two user reports.
The additional pixel-bookkeeping capture followed the second report and
included a fresh external X11 inspection. These observations were sequential,
not an atomic cross-layer snapshot. No Apply or recovery cycle was requested
or performed by the agent.

## Execution binding and software

- Dota PID `43850`, process start ticks `457176`.
- Native X11 window `62915175`; SDL window ID `2`.
- Steam build ID `27245893`; game build `10996`, revision `11322021`.
- Reported render system Vulkan, NVIDIA driver `620.73.4.0`.
- `-novid` present in the actual game arguments.
- `/tmp/ldf-startup-wx03fvxl/report.json` reported `diagnostic_completed`,
  `correction_enabled=false`, `correction_performed=false`, and this game PID.

An earlier automatically corrected process, PID `43243`, exited before its
library inspection. Its launcher reported a completed startup cycle, but no
visual outcome was supplied. Its state was not attributed to PID `43850` and
it is not a new healthy efficacy result. These diagnostic openings remain
separate from the historical 41-opening publication.

## Library identity limits

The process maps list the bundled `game/bin/linuxsteamrt64/libSDL3.so.0`.
Its mapped inode was `2241787`, matching the file accessed through the
process root, but the device values differed (`00:25` in maps versus `0:37`
from file stat). Opening the corresponding `map_files` entry was denied.
Consequently, **a complete byte-for-byte hash of the mapped backing file was
not established**. The installed file separately reports SDL 3.5.0 and the
SHA-256 recorded in the local inventory.

For the memory-layout measurement, the actual game's dynamic-API entries for
the relevant getters pointed inside the mapped SDL at the exact offsets found
in the installed file. Samples of implementation code matched that file.
This validates the sampled implementations and offsets, not the entire loaded
library or an upstream source commit. The selected environment contained
`SDL_VIDEO_DRIVER=x11`; neither `SDL3_DYNAMIC_API`, legacy `SDL_DYNAMIC_API`,
nor `SDL_EVENT_LOGGING` was present when checked. No full environment or command
line was saved.

## How the scalar reads were validated

The installed library has dynamic-API jump stubs. Disassembly of this exact
binary located the implementations and their field loads. An owned dummy
SDL process verified IDs, linked-window traversal, and logical-size fields
against the public API with two windows and a resize. An owned **hidden X11**
window then verified the candidate last-pixel fields through a 320 x 240 to
640 x 480 change, and verified the native X11 window association against the
public SDL window property. Both helpers destroyed their windows and quit.

Selected offsets, specific to the inspected file:

| Location | Relative offset |
| --- | --- |
| Global video-device pointer | SDL module base + `0x315078` |
| Device window-list head | Video device + `0x350` |
| Window ID | SDL window + `0x0` |
| Logical width / height | SDL window + `0x20` / `0x24` |
| Last pixel width / height | SDL window + `0x40` / `0x44` |
| X11 internal data pointer | SDL window + `0x188` |
| Native X11 window ID | X11 internal data + `0x8` |
| Next SDL window | SDL window + `0x1a0` |

The live reads opened `/proc/43850/mem` read-only. Each read was bounded to an
already readable mapping; process name/start ticks were checked before and
after. Dynamic-API targets and 128-byte implementation samples were compared
before interpreting fields. The first probe read 606 bytes total; the second
read 820 bytes total. Only selected values and match verdicts were emitted,
without memory dumps or writes. No debugger attachment, process pause,
injected hook, or function call inside Dota was used.

There was exactly one SDL window in each traversal. The second probe verified
that its X11 native ID equals the externally identified game window, avoiding
association based solely on matching dimensions. Its pixel-size driver
callback slot was null. The last-pixel fields are bookkeeping, not a live
Vulkan swapchain measurement or the return value of a getter called in Dota.

## Interpretation and next boundary

The current SDL logical cache and pixel bookkeeping are **not stuck at 1403**
in this captured failure. A report that merely assigns the failure to stale
SDL window dimensions would contradict these measurements.

This does not clear SDL's event path. Upstream pixel bookkeeping can update
before event-enable/filter/queue checks; knowing its value does not establish
event enqueue, delivery, or Dota's response. The vendor's exact source commit
also remains unknown. See the companion source research for these distinctions.

The next useful startup trace must distinguish:

1. SDL's final size bookkeeping and resize/pixel-size event generation.
2. Filters, queued events, flushing/coalescing, and the game's actual consumer.
3. Dota's render-target/viewport update after receiving the final dimensions.

Those are unmeasured boundaries, not confirmed causes. No startup SDL event
trace was captured in this launch, and no source patch was tested. The two
`sys_info` reports were reduced here to technical fields; personal/social
details and unrelated console output were not copied into the repository.

The temporary helpers have exited. The game was left open and the user-set
`--diagnose-only` launch option remains in effect until removed in Steam.
