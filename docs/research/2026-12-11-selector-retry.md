# Selector retry: updated client, usable display, unavailable navigation

Date: 2026-12-11, America/Sao_Paulo. Status of this attempt: **inconclusive**.
One diagnostic opening completed admission and the observer's identity guards,
but no panel/getter/selection site executed in 120 seconds. The settings panel
was not successfully opened. [Selected measurements](2026-12-11-selector-retry-results.json).

Later that day, [manual navigation supplied the P1/P2 pair](2026-12-11-selector-p1-pair.md),
including actual getter/desktop/selection sites and user-confirmed appearance.

## Result and admission

The source workspace lacked root `FSD.md`; its published content was recovered
from [commit 30857293](https://github.com/Mayezer/linux_display_fix/blob/30857293c1b0cc3a31132ee7654de929a15cdf5d/FSD.md)
and checked against the default-branch copy. The ignored `docs/FSD.md` also
retained the same 2026-12-10 text. The source `.git` remains unusable.

The first preflight inside the sandbox could not open X11. Running the same
read-only check in the actual desktop session passed at **3440 x 1440**.
These are different execution contexts; the sandbox refusal is not evidence
that the real screen was unavailable or zero-sized.

No Dota or GDB process was present before launch. Immediately before starting
the existing passive Steam harness, a private full `video.txt` copy, metadata,
selected keys, timestamp and actual app-570 launch options were frozen in the
same parent invocation. The full-file SHA-256 was
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
The existing `run.py --vulkan` prefix, `-novid` and diagnostic `-insecure`
arguments were preserved. No correction helper or startup gate was armed.

## Client update and observer remapping

Steam build is now **27304778**, rather than the earlier 27279890. SDL,
InputSystem, engine and renderer still match their prior hashes/build IDs.
The installed client changed:

| Property | Current client |
| --- | --- |
| SHA-256 | `703ef35d9aa2b977d8c70d7d561000fe2d1c68c207b698e902665d74a0ef1e16` |
| GNU build ID | `310d25f82afa8952ca59e8e2d773182337fd8986` |
| File size | 177,175,616 bytes |

All 16 old client code samples differed at their old addresses. The six engine
samples and one renderer sample in the old selector map still matched.
Changing only the accepted hash would therefore have used invalid sites.

The current strings `UseNativeResolution` and `UseCustomResolution` were
located again, their RIP-relative references disassembled, and their control
members checked. Both population functions and all 12 observer sites were
remapped. Relative relocations independently bind `EngineServiceMgr001` to
current client global `0xb084da8`; see the
[pending-descriptor review](2026-12-11-pending-descriptor-offline.md).

| Site | Path A | Path B |
| --- | --- | --- |
| Population entry | `0x7944670` | `0x81e95b0` |
| Pending getter return | `0x79446a2` | `0x81e95e2` |
| Current getter return | `0x79446b7` | `0x81e95f7` |
| Desktop return 1 / 2 | `0x7944b98` / `0x7944c35` | `0x81e9ad8` / `0x81e9b75` |
| Native selection call | `0x7944975` | `0x81e98b5` |
| Custom selection call | `0x7944a7f` | `0x81e99bf` |
| Native / custom control members | `+0x4e0` / `+0x4e8` | `+0x268` / `+0x270` |

Each population body has 311 matching normalized instructions relative to its
entry, through the inspected `0x61a`-byte range. Normalization masks
RIP-relative targets and direct branch/call addresses; this comparison alone
does not establish transitive semantic equivalence. Actual getter slots,
descriptor loads, stack offsets, desktop-call arguments and selection-control
loads were also inspected. A module-wide offset delta was not assumed.

The [observer](../../experiments/sdl_trace/selector_trace.gdb.py) now pins the
current client and these sites. Its existing normal and deadline fixture checks
passed before and after the update, with unchanged fixture output. The fixture
exercises event/lifecycle behavior and three owned scenarios; it does not
execute vendor UI semantics or validate a real panel selection.

## Startup and later observation are separate windows

Historical process identity: PID 31053, start ticks 68853; private API trial
`trial-ceb5kpgf`. Old PIDs and absolute pointers must never be reused.

The first legacy and 2KHR capability queries both returned **3440 x 1440**.
The first swapchain was successfully created at that size. After 30 seconds
from creation there was still only one successful creation; the requested,
effective, stored-surface, native/event and selected-coordinate dimensions
all measured 3440 x 1440. Acquisition succeeded. Presentation transiently
returned SUBOPTIMAL, then SUCCESS. No OUT_OF_DATE appeared in that frozen
startup interval. This is another reason not to use SUBOPTIMAL as a defect
detector, and is not a new prevalence estimate.

No debugger, gate, Apply, requested fullscreen cycle or agent activation was
used before that startup cutoff. The game was on another workspace and
inactive when subsequently inspected. Later activation, capture, pointer
attempts and debugger activity are logged separately and cannot be described
as an uninterrupted passive startup observation.

A later direct read of the target window's drawable showed home with no
visible investigated band and an idle play control. It is an agent-observed
frame, not a new user verdict or a measurement of click alignment. No queue,
match, radio change or Apply was requested.

## Why the panel was not observed

The old private screenshot helper tried the XWayland root drawable and received
`X get_image failed`. Reading the verified Dota drawable directly succeeded,
using the already established XGetImage/native-mask approach. Both successful
images remain private; profile and friend-list pixels are not published.

An initial XTest attempt intended for the gear at `(104,39)` sent one button
press/release pair after requesting pointer movement. That helper checked focus
before moving but did not verify the resulting pointer position. Capture then
refused on lost focus; a subsequent target frame still showed home. Delivery
of this pair to the intended control is **not established**.

A later guarded check, after the observer deadline, requested the same pointer
position. `XTestFakeMotionEvent` returned success, but immediate XQueryPointer
still reported `(1015,892)`. The position guard therefore sent **no button**.
This establishes an unattended-navigation limitation in this attempt. It does
not establish its compositor cause, a game coordinate offset, or equivalence
to the user's coupled band/click defect. No alternative event-injection method
was tried after that refusal.

The bounded GDB observer validated the current module identities, interface
binding and **256 mapped instruction bytes** before installing 12 breakpoints.
At attachment, pending-active was 0, effective/requested size was 3440 x 1440,
and effective flags were 2. Those are context reads, not executed getter
returns or desktop-query outputs. No UI site executed in 120 seconds; total
reads were 366 bytes, including guards. Deadline detach succeeded.

## Cleanup, validation and next step

Before termination, external checks found TracerPid=0 and all **192 original
bytes** at the 12 breakpoint sites restored. A further guarded renderer sample
still measured 3440 x 1440 across the recorded size fields. The evidence was
frozen before SIGTERM. The identified diagnostic process exited without
SIGKILL; the later final check found no Dota or GDB process and no arm token.
The original workspace was restored.

The complete video file matched its prelaunch bytes before close, after close
and at the final check. No configuration restoration or Steam option edit was
needed. Diagnostic launch options, including `-insecure`, remain temporary and
must be checked before ordinary play. The existing unit suite passed **51/51**;
the two selector fixture checks passed with the updated pin.

The new offline review found that **VSync can also submit a pending descriptor**
and that the setter normalizes descriptor DWORD `+0x20` to 1. Pending-active
alone cannot identify a prior resolution-radio action. Clearing after
initialization and the actual startup caller remain unresolved; see its
[evidence and limits](2026-12-11-pending-descriptor-offline.md).

Next, establish reliable navigation to **Video > Display > Resolution**, or let
the returning user open only that panel while the calibrated observer is ready.
Keep the no-Apply/no-radio-change baseline. Revalidate admission and freeze a
fresh full configuration copy on any new opening. Another launch without
usable panel access would not complete P1. P2 comparison and native/WM timing
remain pending; no root cause, permanent fix, completed MVP or workaround
success count is claimed. These files are saved locally; no publication or
upstream message was performed in this round.
