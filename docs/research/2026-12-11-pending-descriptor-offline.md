# Pending video descriptor: writers and rebuild boundaries

Date: 2026-12-11, America/Sao_Paulo. Status: **offline binary review**.
No game, display session or debugger was opened by this investigation. No
vendor file, Steam option or game configuration was changed. This report
extends the [selector map](2026-12-10-resolution-selector-static.md) and the
[rebuild map](2026-12-10-source2-rebuild-path.md); it does not establish a newly
executed UI branch or a startup causal sequence.

The pending descriptor can be written by the mapped resolution configuration
path **and by a VSync callback**. Therefore a nonzero pending-active byte is
not sufficient to identify an earlier resolution-radio action. The setter
also normalizes one descriptor field rather than preserving every input byte.
The constructor's zeroing of pending-active is confirmed; a later clearing
path was not identified in this pass. That remaining gap must not be converted
into a claim that the byte stays set for the entire process lifetime.

## Binary identities and changed client

Installed files were hashed and their GNU build IDs read before offsets were
used. Engine and Vulkan renderer match the earlier reports. **The installed
client differs from the client mapped on 2026-12-10.** Its relevant callers and
interface registrations below were extracted again from the new file.

| Module | SHA-256 | GNU build ID |
| --- | --- | --- |
| `libengine2.so` | `34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5` | `a445a41ca1e45c4529ae71872fb403ffa8378414` |
| `librendersystemvulkan.so` | `5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11` | `8047008f6f9f6fd5d971bdd758d1b06d9fd75bfe` |
| Current `libclient.so` | `703ef35d9aa2b977d8c70d7d561000fe2d1c68c207b698e902665d74a0ef1e16` | `310d25f82afa8952ca59e8e2d773182337fd8986` |

Engine/renderer are under Steam's `game/bin/linuxsteamrt64`; client is under
`game/dota/bin/linuxsteamrt64`. The older client SHA-256 beginning `f3c578c4`
and its client offsets remain historical evidence. A module-wide offset delta
was not assumed. This review does not validate the entire old observer for
the new client. Its previous whole-client hash guard must reject this file;
client sites and bindings require fresh validation before live reuse.

Sources: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/identities.json`,
the corresponding private `*-readelf.txt` files, and
`experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/client-interface-bindings.json`.
All addresses here are module-relative ELF virtual addresses; `PT_LOAD`
translation, rather than treating them as file offsets, was used to hash code.

## Check 1 — setter, initialization and the unresolved clearing path

The unchanged engine factory `0x323be0` returns singleton `0xa02200`.
Constructor `0x325db0` installs vtable address point `0x9bf018`. Relative
relocations at `0x9bf138` and `0x9bf140` bind virtual slots `+0x120` and
`+0x128` to `0x323dc0` and `0x323e10` respectively. This independently agrees
with the prior [selector map](2026-12-10-resolution-selector-static.md).
Source: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/engine-core-extracts.txt`
and `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/libengine2.so-selected-relocations.json`.

The setter at `0x323dc0` has no calls and does the following:

| Instructions | Effect |
| --- | --- |
| `0x323dc0`–`0x323de4`, then `0x323deb`/`0x323df6` | Copies incoming descriptor bytes `+0x00..+0x26` to singleton `+0x1ec..+0x212`; the final eight-byte transfer starts at input `+0x1f` and overlaps the preceding transfer. |
| `0x323def` | Stores 1 to pending-active byte at singleton `+0x214`. |
| `0x323dfd` | Overwrites the pending descriptor's DWORD `+0x20` (singleton `+0x20c`) with 1. Its semantic field name was not established. |

Thus it is not a byte-for-byte copy of the whole input descriptor. Width and
height remain at descriptor `+8/+0xc`, and the examined display-mode byte at
`+0x25`; those fields are outside the normalized DWORD. The active-byte store
also occurs before the last descriptor store. A measurement at setter entry,
at that individual store, and after setter return represent different
boundaries; none should be labeled a completed atomic update.

The getter at `0x323e10` returns null if byte `+0x214` is zero and otherwise
returns `this+0x1ec`; it does not clear the byte. The constructor initializes
the descriptor and explicitly stores zero at `0x325fdf`. The singleton
construction call is visible at `0x327945`, following the address load at
`0x327934`. These are static instructions, not proof that the pending byte was
zero when any classified game opening displayed the panel.
Source: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/engine-core-extracts.txt`.

A textual scan of the engine's full `objdump -d` output for explicit byte
operands `[register+0x214]` found the setter store, getter comparison and
constructor store above. Inspection of the manager region did not identify
another clear. This search is not a complete alias analysis: an adjusted
pointer, wider store, helper, another module, or indirect dispatch can escape
that pattern. No post-initialization clear or consumption event is claimed.
The scan output is retained in
`experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/engine-active-access-candidates.txt`.

## Check 2 — confirmed setter callers in the current client

Current-client relative relocations pair `EngineServiceMgr001` string
`0x42eda0a` at registration slot `0xa506dc0` with target slot `0xa506dc8`
pointing to global `0xb084da8`. A separate pair identifies
`RenderDeviceMgr001` string `0x43ec0f2`, slots `0xa5069c0/0xa5069c8`, and
global `0xb085010`. The interfaces are identified by those pairs and by
caller data flow, not by a virtual-slot number alone.
Source: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/client-interface-bindings.json`.

Four setter calls were checked in the remapped UI regions:

| Function / setter call | Static caller behavior |
| --- | --- |
| A: `0x7943bb0` / `0x7943f1b` | Reads the native-resolution control at panel `+0x4e0`, chooses dimensions and mode, writes saved video keys, obtains pending/current state, constructs a descriptor and calls engine slot `+0x120`. |
| B: `0x81e89d0` / `0x81e8e1b` | Corresponding resolution-configuration path in the second implementation, using native control at panel `+0x268`. |
| A: `0x790e5d0` / `0x790e696` | Writes `setting.mat_vsync`, gets pending state or current state, compares bit 1 of descriptor byte `+0x26` with its control value, and on a mismatch submits a copied descriptor with that bit changed. |
| B: `0x81b4940` / `0x81b4a06` | Corresponding VSync callback in the second implementation. |

The VSync key literal is at current-client `0x43f31b6`. The VSync callbacks
copy five eight-byte chunks covering the selected descriptor, preserve its
dimensions, and change bit 1 of byte `+0x26` before the setter. The engine
setter subsequently performs its own DWORD normalization described above.
These observations establish a possible pending source other than a
resolution-radio change; they do not establish that a VSync callback ran in
the investigated startup or caused the band.
Source: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/client-core-extracts.txt`
and `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/selected-evidence.json`.

Each checked setter call is followed by a dispatch to `RenderDeviceMgr001`
virtual `+0xd8`. Its implementation and complete effects were not bound in
this pass. It must not be confused with `RenderDevice003`, whose renderer
window-update slot is mapped below. The four callers are a verified subset
from selected UI regions, **not an exhaustive list of indirect callers** of
the engine setter. Mapping the callback bodies also does not identify every
event or registration that can invoke them.

## Check 3 — distinct entries into renderer update and initialization

The unchanged renderer's relative relocations put the `RenderDevice003`
address point at `0x890328`: `+0x08` points to creation `0x5a0800`,
`+0x18` to handle-based update wrapper `0x5a07b0`, and `+0x20` to current
descriptor getter `0x583630`. The latter is the previously measured getter;
the update wrapper resolves handle `h` through device `+0x9f0`, stride 16,
index `h-1`, then passes its descriptor argument to update `0x59ff40` at
`0x5a07e8`. A null/invalid handle can bypass the update while the wrapper
still returns 1, so its return alone is not proof of rebuilding.
Sources: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/librendersystemvulkan.so-selected-relocations.json`
and `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/renderer-core-extracts.txt`.

The direct call instructions found in the renderer disassembly distinguish:

| Caller instruction | Destination | Meaning supported by inspected data flow |
| --- | --- | --- |
| `0x55dc24` | `0x5a03d0` | QueuePresent's false acquisition-success path requests forced recreation; this path has prior [controlled live evidence](2026-12-10-source2-thread-handoff.md), not a new observation here. |
| `0x5a043e` | `0x59ff40` | Forced-recreation routine passes the window's stored requested descriptor at `window+0x18`. |
| `0x5a0713` | `0x59ff40` | Native-size/content-scale update route passes that requested descriptor after its local guards. |
| `0x5a07e8` | `0x59ff40` | Handle-based public update route passes its caller-supplied descriptor. |
| `0x5a0160` | `0x59e070` | Common update requests initialization after copying requested/effective descriptor state and replacing active swapchain state. |
| `0x5a0925` | `0x59e070` | Initial window creation also requests the same initialization routine. |
| `0x5ca427` | `0x5a0690` | A renderer device routine iterates stored window objects and invokes native-size update. |

For the native-size path, an existing chain and matching content-scale state
lead to `0x5a074a`; requested flag byte `+0x3d & 3 != 0` returns at
`0x5a0718`. Thus the previously measured value 2 can bypass the size comparison
on that path. Other branches, including a changed content-scale condition,
can reach update. When bit `+0x3d & 2` is set on the update branch, the code
can pass the stored request without overwriting its dimensions with the native
query outputs. These are guarded capabilities, not newly observed outcomes.
Source: `experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/renderer-core-extracts.txt`,
especially `0x5a06c4`–`0x5a075e`.

The call inventory is three direct calls to `0x59ff40`, two to `0x59e070`,
one to `0x5a03d0` and one to `0x5a0690` in the disassembled renderer. It does
not enumerate callers of their wrappers across modules, prove indirect-call
completeness, or establish which caller ran during the
[natural startup recovery](2026-12-10-vulkan-natural-startup.md). In particular,
one capability/creation API return site cannot distinguish initial creation
from a later update. The inspected pending setter itself has no call into
these rebuild routines; the transitive link from `RenderDeviceMgr001+0xd8`
remains unproven here.

## Evidence hashes and verification

New private artifacts are under ignored
`experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/`. Original
2026-12-10 private artifacts were read but not replaced. The new
`experiments/sdl_trace/.local/pending-descriptor-offline-2026-12-11/artifact-hashes.json`
records every generated extraction's full hash and size; its own SHA-256 is
`a8f4bbd72df6f5838ba26e61d364face31a3d230f5035290de9f3421f4cecffb`.

| New private artifact | SHA-256 |
| --- | --- |
| `engine-core-extracts.txt` | `88c42e24573bce7560ffe14a564328bd0ecbd57bcd9b399742e2d533ca04a4e6` |
| `client-core-extracts.txt` | `0611ccf8ee6880e22a9fab9e4e8b1e26b8647dbac21dab9b1d49665e613aedbf` |
| `renderer-core-extracts.txt` | `d4d28696cbdd46691afd1b162df4251cfce5bcc2f1cae82888014e72f9396ab4` |
| `client-interface-bindings.json` | `c2513579a997c58649e7f2b61d63edf1a140355c7801b99e560f5aeaa7b22ba3` |
| `selected-evidence.json` | `611a0611d0565571f61c573716a57d7d00cd0c1f61c911ad35716a50f77f4f00` |

The selected evidence contains 13 bounded code-range hashes with virtual
addresses, file offsets and lengths, the exact direct-call search results,
interface pairs and the explicit pending-byte access candidates. Whole-module
identities were rechecked while extracting these ranges. Full vendor
disassembly and relocation dumps remain private; this Markdown is the only
public report created by this pass. No publication was performed and no
workaround success count was added.

## Next discriminating measurement

First complete P1 with the **current client's revalidated** population sites:
capture pending/current getter return, descriptor chosen, desktop dimensions
and intended radio selection in one linked invocation, before Apply or any
control change. The previous [zero-screen attempt](2026-12-10-resolution-selector-live.md)
does not supply that execution. The [FSD admission protocol](../../FSD.md)
still applies.

If pending is active, a later separately scoped capture should record setter
entry and completed return with caller/TID/time, input and stored descriptor,
and active-byte transitions. Begin early enough to distinguish activation
before opening the panel from a callback caused during navigation. Include
the VSync caller candidates and investigate an actual observed 1-to-0 write
before assigning a clearing routine. Sampling only the final active byte
cannot establish its origin or lifetime.

For recovery attribution, identify the executed caller of `0x59ff40` and the
window/descriptor it passes, alongside the acquisition result and native/WSI
timeline. A return address corresponding to `0x5a0443`, `0x5a0718` or
`0x5a07ed` distinguishes the three direct update calls mapped here, while
initial creation remains separate. These are proposed measurements, not
permission to modify policies or game data. Native-surface timing, the band
and associated input defect, and final component attribution remain open.
