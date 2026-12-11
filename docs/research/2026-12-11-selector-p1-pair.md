# P1: the resolution radio reflects the effective renderer descriptor in both outcomes

Date: 2026-12-11, America/Sao_Paulo. Status: **P1 and its P2 comparison observed
in one matched pair**, using client path B and descriptor flags 2. This is a
panel-source/decision finding, not final startup or component attribution.
[Selected measurements](2026-12-11-selector-p1-pair-results.json).

## Finding

With the user present to navigate, both openings executed the prepared
observer's pending-getter return, current-getter return, desktop-query return
and resolution-selection call site. The pending getter returned null. The
current getter returned the effective renderer descriptor; that exact captured
pointer was retained through the later comparison and selection sites.

| Same observed path B | Band-free opening | Opening with the band |
| --- | --- | --- |
| User baseline at home, outside queue/match | No band | Band; associated click defect under the user's standing rule |
| Pending-active / pending getter return | 0 / null | 0 / null |
| Requested renderer size | 3440 x 1440 | 3440 x 1440 |
| Current getter / chosen descriptor size | 3440 x 1440 | 3440 x 1403 |
| Effective descriptor flag byte | 2 | 2 |
| Actual desktop-query output | 3440 x 1440 | 3440 x 1440 |
| Selection boolean / selected control | 1 / native | 0 / custom |
| Selection argument | 1 | 1 |
| User-confirmed final radio | Usar resolução atual do meu monitor | Usar configurações avançadas |

In the defective opening, effective height 1403 was already present at debugger
attachment, before the requested manual panel navigation. The observed panel
then read that effective descriptor and took the custom-selection path after
the desktop-size mismatch. Thus **this panel invocation reflects an existing
size divergence**. The band-free invocation supplies the matching equal-size
control with native selection.

The source was not a staged descriptor in either invocation. This does not rule
out earlier influences on startup, staged state in another run, another display
mode or client path A. It does not establish what first produced height 1403.
The similarly named `setting.useadvanced` rendering-quality key is not the
source demonstrated by these getter/descriptor traces.

## Admission and comparison binding

Both games were launched for this diagnostic, after confirming no existing
Dota/GDB process, positive real-desktop preflight at 3440 x 1440, no arm token,
and a fresh private **full** video snapshot immediately before each launch.
The full prelaunch content and unchanged Steam launch-option strings matched
across the pair. The video SHA-256 was
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.

The current client, engine and renderer pins, 256 mapped instruction bytes,
interface singleton/vtable/slots and renderer getter binding passed before
each attachment. SDL/InputSystem and both probe hashes also matched across
the startups. Current identities and remapping evidence are in the
[preceding retry](2026-12-11-selector-retry.md); the observer source did not
change between that calibrated preparation and these captures.

Steam build 27304778 was recorded immediately before the second launch. Its
manifest build ID was not separately frozen immediately before the first;
the comparison is bound by the actual pinned module hashes, full video file,
probe identities and launch options. It is not a proof that every game asset
or mapped byte was identical. Historical process identities are:

| Case | PID / start ticks | Private API trial |
| --- | --- | --- |
| Band-free / native | 59171 / 501156 | `trial-c81gn3dh` |
| Band / custom | 61107 / 525014 | `trial-_f9jqmee` |

The user reported each home outcome before the observer was armed, opened only
the requested Video panel after `ready`, then read its final radio without
changing controls. No Apply, radio change or fullscreen cycle was requested
or performed by the agent. No automated pointer/key/focus input was used.
The user's confirmation of the band carries the already established click
association; no numeric displacement was requested. Healthy click alignment
was not independently measured.

The round allowed up to four total openings, stopping at the first band case.
It stopped after two. This outcome-selected diagnostic series remains separate
from the historical 41-opening workaround account and supplies no frequency
or efficacy estimate.

## Executed UI sites and evidence boundary

Both invocations used the current path B and one main TID/panel per case:

| Observed site | Client-relative location | Data at that boundary |
| --- | --- | --- |
| Pending getter returned | `0x81e95e2` | Null, pending-active 0 |
| Current getter returned | `0x81e95f7` | Effective descriptor, flags 2 |
| Desktop query returned, second mapped site | `0x81e9b75` | Desktop 3440 x 1440 and loaded descriptor dimensions |
| Native selection call, band-free case | `0x81e98b5` | Native control, argument 1, selection boolean 1 |
| Custom selection call, defective case | `0x81e99bf` | Custom control, argument 1, selection boolean 0 |

The observer caches the getter pointer by path/thread/frame/panel; successful
later cache lookups bind the chosen pointer to that invocation even though
`r12` is subsequently reused. Raw logs record the panel/TID and pointer equality;
public results normalize the invocation and omit absolute pointers. Neither
capture hit path A. Both finished on their first selection site before the
120-second deadline, with **878 total bytes read** each, including guards.

The selection breakpoint is **before SetSelected**, not a captured function
return. The debugger then removed its probes and detached. The user's separate
final-radio reply establishes the visible appearance after continuation; it
does not turn the pre-call event into a traced return. Debugger stops and
temporary software instruction patches can affect timing. No inferior calls,
return substitutions or intended game-data writes were made.

## Startup observations retained separately

Each initial swapchain was created at 3440 x 1403. In the band-free opening,
presentation returned OUT_OF_DATE at about 861 ms after first creation;
acquisition call 3 returned OUT_OF_DATE at about 11,297 ms on the main TID.
Fresh capabilities returned 1440 and the old-linked 1440 replacement completed
at about **11,327 ms**, before the panel debugger was attached.

The defective opening still had only its 1403 creation at the 30-second
startup cutoff, while acquisition was successful and presentation had changed
from SUCCESS to SUBOPTIMAL. Its requested/native-event dimensions were 1440,
but effective/stored-surface/selected-coordinate dimensions were 1403. Final
1440 resize and pixel-size events had been returned to InputSystem. The later
post-panel sample retained those same divergent fields.

These are measured API/SDL timelines, separately frozen before attachment.
No debugger, startup gate or agent display intervention occurred during those
startup windows. Exact user focus/alt-tab timing around the chat replies was
not independently logged, so this round is not labeled a fully controlled
no-focus-intervention natural-startup experiment. The internal caller of the
first case's rebuild was not captured. Neither the selection trace nor the
API return sites establish the native geometry at the first WSI query.

## Cleanup, storage and next discriminating work

After each capture, TracerPid was 0 and an external read matched all **192
original bytes** at the 12 breakpoint sites. Evidence and a fresh guarded
renderer state were frozen before termination. Both identified diagnostic
games exited after SIGTERM without SIGKILL. Final check found no Dota/GDB
process and no arm token.

The video file remained byte-identical to each immediate prelaunch snapshot
before and after close; no restoration was necessary. Steam options were
preserved, including the temporary `run.py --vulkan` prefix and `-insecure`.
Check normal launch options before ordinary play. No observer/product source
was changed in this manual round; existing calibration was reused with the
same source hash, and no additional automated-test pass is claimed.

Raw traces, full snapshots, process pointers and user-reply records remain
under ignored `.local/`. The selected JSON contains their hashes and technical
projections. No screenshot or raw social/game output was exported. These new
records are local only; no publication or upstream message was performed.

P1's source/branch question and P2's comparison are now answered for this
path-B/flags-2 pair. **P3 is next:** correlate native geometry/WM transitions
with the first capability/creation and result-change boundaries, and identify
the executed recreation caller when needed. The retained 1403 state and the
OUT_OF_DATE-versus-SUBOPTIMAL difference still need an explanation. Calibrate
that observation before another game test. A permanent fix, final component
attribution and MVP acceptance remain open.
