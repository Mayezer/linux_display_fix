# Resolution radio selection from the current or staged video descriptor

Date: 2026-12-10, America/Sao_Paulo. Status: offline vendor-binary data-flow
map completed; the UI branches were not observed executing in a game.
[Selected addresses, guards and predictions](2026-12-10-resolution-selector-static-results.json).

Later live evidence: the [2026-12-11 manual pair](2026-12-11-selector-p1-pair.md)
observed current-descriptor sourcing and native/custom selection in path B,
with a remapped client. The older offsets and static scope below are retained.

## Finding

Two matching client implementations populate the resolution controls from a
video descriptor. They first ask `EngineServiceMgr001` for a staged descriptor;
if none is active, they use its current-renderer-descriptor getter. In the
mapped paths for the descriptor flag byte **2** observed in prior game samples,
selection of the native-resolution radio follows equality of the descriptor's
width/height with the desktop-resolution query. A mismatch selects the custom
resolution radio.

The current-descriptor getter routes to the already mapped effective renderer
descriptor. Thus effective height 1403 versus desktop height 1440 is sufficient
to select the advanced/custom resolution control **in that static path, when
no staged override supplies a different descriptor**. This is a concrete code
path capable of producing the [user-reported association](2026-12-10-resolution-selector-observation.md).
It does not prove which path or descriptor source was used in every launch.

The saved `setting.useadvanced` key is used by a different mapped group: the
BasicVideo/AdvancedVideo rendering-quality controls. It should not be used as
the saved state of the resolution selector merely because the labels match.

```mermaid
flowchart TD
    A[Populate video panel] --> B{Staged descriptor active?}
    B -->|yes| C[Staged descriptor]
    B -->|no| D[Effective renderer descriptor]
    C --> E[Compare width and height with desktop<br/>mapped flag-byte-2 paths]
    D --> E
    E -->|equal| F[UseNativeResolution]
    E -->|different| G[UseCustomResolution]
```

## Scope and identities

The operator was leaving and requested work that could proceed alone. The
Dota process was closed at the beginning and end of this pass. No game was
launched, no debugger or runtime sampler was used, no game functions were
called, and no saved game settings or vendor files were changed.

| Module | SHA-256 | GNU build ID |
| --- | --- | --- |
| Client | `f3c578c4937b53dabd5c150303fabbdbdc68fa6f80cb32b3e1de45e3e8e035cc` | `4335e48fbd602564f775f3042e4610dc61c88f70` |
| Engine | `34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5` | `a445a41ca1e45c4529ae71872fb403ffa8378414` |
| Vulkan renderer | `5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11` | `8047008f6f9f6fd5d971bdd758d1b06d9fd75bfe` |

Addresses are ELF virtual addresses relative to module load bias. Client
executable bytes have a different virtual/file offset, so `PT_LOAD` translation
is required. String references found by byte scanning were checked in actual
`objdump` disassembly. Vtables, factories and interface tables were resolved
through ELF relocations; nearest exported-symbol labels were not treated as
function names. The public JSON includes 23 bounded code-sample hashes. Full
disassembly, extracted vendor assets and raw instruction bytes remain private
under ignored `experiments/sdl_trace/.local/resolution-selector-map-2026-12-10/`.

Final offline verification rechecked all three module hashes/build IDs, all
23 code-sample hashes and their `PT_LOAD` file offsets, and 24 local links in
the updated continuation documents. No Dota or GDB process was present. The
video file's content hash matched the earlier read in this pass; its timestamp
is not used to infer when a setting was selected. These checks validate the
saved static evidence, not live execution of the UI branches.

## Resolution controls versus rendering controls

The client resolves the literal IDs `UseNativeResolution` and
`UseCustomResolution`, storing their control pointers as follows:

| Client path | Native control | Custom control | Population function |
| --- | --- | --- | --- |
| A | object `+0x4e0` | object `+0x4e8` | `0x7942770` |
| B | object `+0x268` | object `+0x270` | `0x81e72f0` |

The native/custom lookups are at `0x79438d0` / `0x79438ee` and
`0x81af4de` / `0x81af4f5`. The user screenshot and installed localization
identify these concepts as **Usar resolução atual do meu monitor** and
**Usar configurações avançadas**, under **Vídeo > Exibição > Resolução**.
The active runtime implementation was not identified in this offline pass;
both mapped implementations have the relevant same decision structure.

Separate IDs `BasicVideo`, `AdvancedVideo`, `UseBasicVideoButton` and
`UseAdvancedVideoButton` are used by the quality-setting paths. The reads and
writes of `setting.useadvanced` at `0x79177c0` / `0x7917910` and their second
implementation `0x81c92d0` / `0x81c9440` operate on that rendering group.
This resolves the earlier naming ambiguity without equating the similarly
worded controls.

The control cast helper uses Panorama class metadata. The primary
`panorama::CRadioButton` vtable has address point `0xa573230`, zero
offset-to-top and RTTI `0xa5729a8`. Its virtual `+0x248` resolves to
`0x8f17360`, which sets/removes selection state and performs radio-group
processing. The population functions call this slot with argument 1 on the
native or custom control according to their computed selection boolean.

## Descriptor source: staged configuration first, current renderer otherwise

The client's interface-registration table pairs `EngineServiceMgr001` with
global `0xb082008`, and `RenderDeviceMgr001` with `0xb082270`. This prevents
guessing an interface name from a virtual offset alone.

In the engine, the `EngineServiceMgr001` factory at `0x323be0` returns singleton
`0xa02200`. Its constructor `0x325db0` installs vtable `0x9bf018`. Relocations
establish the methods consumed by both client paths:

| Virtual slot | Engine function | Static behavior |
| --- | --- | --- |
| `+0x128` | `0x323e10` | Returns null if object byte `+0x214` is zero; otherwise returns object `+0x1ec` |
| `+0xa8` | `0x323c30` | Passes the engine render-window handle to `RenderDevice003` virtual `+0x20` |
| `+0x120` | `0x323dc0` | Copies an incoming descriptor into object `+0x1ec` and sets byte `+0x214` to 1 |

The constructor explicitly clears the staged-active byte at `0x325fdf`.
This is its initialization value, not a measurement of that byte when a
particular game opened the video panel. The previous live samplers did not
read it. Its subsequent writes/uses must be observed rather than assuming
that the initial zero remains forever.

The current getter uses the same engine device global `0xc92188` and handle
`0xa021a8` as the prior guarded sampler. The renderer implementation bound
earlier to virtual `+0x20`, `0x583630`, resolves the render-window object and
returns object `+0x21c`: the effective descriptor, with size at `+8/+0xc`
and flag byte at `+0x25` relative to that descriptor.

Population A calls staged/current getters at `0x794279c` / `0x79427b1`;
population B does so at `0x81e731c` / `0x81e7331`. Both read width, height
and flags from the resulting descriptor, not directly from the saved
`setting.useadvanced` key.

## The size comparisons and radio selection

The imported `Plat_GetDesktopResolution` resolves through client PLT
`0x4706e10`, GOT `0xa594670`. The relevant client calls pass output locations
for desktop width/height, then compare those outputs with the previously
loaded descriptor width/height.

| Decision point | Path A | Path B |
| --- | --- | --- |
| Width comparison after desktop query | `0x7942c98` or `0x7942d35` | `0x81e7818` or `0x81e78b5` |
| Height comparison / boolean assignment | `0x7942cab` / `0x7942cb1` | `0x81e782b` / `0x81e7831` |
| Native-control selection call | `0x7942a75` | `0x81e75f5` |
| Custom-control selection call | `0x7942b7f` | `0x81e76ff` |

There are additional branches for descriptor mode bits and platform/capability
bytes. The size-equality conclusion here is limited to the flag byte 2
measured in the investigation; it is not a generalized model of every
fullscreen/windowed mode.

The resulting **static predictions**, not newly executed game tests, are:

| Source chosen by the panel | Descriptor | Desktop | Predicted resolution radio |
| --- | --- | --- | --- |
| Current renderer, no staged override | 3440 x 1403 | 3440 x 1440 | Custom / advanced |
| Current renderer, no staged override | 3440 x 1440 | 3440 x 1440 | Native / current monitor |
| Staged descriptor active | 3440 x 1440, even if renderer is still 1403 | 3440 x 1440 | Native / current monitor |

The last row is hypothetical and shows why the staged-active byte is a
necessary new measurement. The first two match the user's established
association under the stated conditions. They provide a mechanism by which
the UI can reflect a retained wrong size; they do not prove the direction of
causality in every observed launch.

## User selection and Apply are a separate direction

The client also has a path at `0x7941cb0` that reads the native radio state,
chooses dimensions, writes video settings such as default width/height and
fullscreen/border flags, and can submit a descriptor through engine virtual
`+0x120`. Thus the UI can both display existing state and participate in a
requested change. A successful Apply operation alone would not identify which
direction originally produced the startup association.

The offline work did not activate either radio button or Apply. It also did
not audit the complete transitive side effects of every UI callback, so this
is not a claim that every panel refresh is globally side-effect-free.

## Next discriminating capture

Keep the [user-observation rule](2026-12-10-resolution-selector-observation.md)
without asking for it again. Before the next game opening, save a private hash
and selected resolution settings from the video file. At a classified startup,
before Apply, sample the following with freshly revalidated module guards:

1. Current effective descriptor and external/native dimensions, as before.
2. Engine service-manager vtable, staged-active byte at singleton `+0x214`,
   and staged descriptor at `+0x1ec` when active: size at singleton `+0x1f4`
   and flag byte at `+0x211`.
3. The desktop-query result for the actual selected monitor and the active
   client population path/selection branch.

If a defective startup has no staged override, effective height 1403 and
desktop height 1440, and takes the mapped mismatch branch, the advanced radio
is directly shown to reflect that divergence in that case. If a staged/manual
descriptor is already active before the divergence, its origin/timing becomes
the next target. No new observer was installed or game test run in this pass;
these offsets form a capture plan backed by pinned binary identities and still
requiring live validation. UI execution has not been measured in this pass.

The initial transient surface extent and the reason for OUT_OF_DATE versus
SUBOPTIMAL between openings remain separate unresolved questions. No final
component attribution, permanent fix or new workaround success count follows.
