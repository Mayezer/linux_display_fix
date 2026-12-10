# Resolution-selector live attempt: unusable zero-size display

Date: 2026-12-10, America/Sao_Paulo. Status: **inconclusive**. The observer
attached and validated the target, but no client panel/getter/selection site
executed during its bounded window. This is not a confirmation of the selector's
source and is not a classified black-band reproduction.
[Selected measurements](2026-12-10-resolution-selector-live-results.json).

## Publication before the test

As requested, the completed investigation was first consolidated in the
[new checkpoint](2026-12-10-session-checkpoint.md) and published to `main` in
[commit 4dda97f](https://github.com/Mayezer/linux_display_fix/commit/4dda97f08f0e94d2e26904af9217bd441d1fbe71).
The remote head/tree and all 18 reviewed file blobs matched. GitHub connector
Git-data writes returned HTTP 403; a fresh isolated SSH clone and normal push
published the backup. The source workspace's `.git` was unusable. No private
raw traces, extracted vendor assets or local AGENTS.md were published.

## Observer and calibration

The [observer](../../experiments/sdl_trace/selector_trace.gdb.py) watches both
client implementations identified by the [offline map](2026-12-10-resolution-selector-static.md).
Its 12 software sites cover the staged-getter return, current-getter return,
two desktop-query returns, and native/custom selection calls in each path.
It validates the client interface binding, engine singleton/vtable/slots and
renderer descriptor getter before using their layouts. It records whether the
selected pointer matches the staged or effective descriptor, the dimensions,
desktop outputs and intended SetSelected argument. A stop at a selection call
would be recorded as before the call, not as proof that it returned.

The method temporarily patches mapped code for breakpoints; it makes no
inferior calls, changes no return codes, and writes no game data. Stops can
alter timing. It detaches at its deadline or the first selection call.

The [owned fixture](../../experiments/sdl_trace/selector_fixture.c) and
[calibration](../../experiments/sdl_trace/selector_check.py) passed normal
completion and deadline cleanup. The fixture exercises pending/current event
paths and native/custom outcomes, with unchanged program output. It validates
observer mechanics; it does not validate the vendor's layouts or prove that
the game executed these paths. The sandbox could not start the fixture under
GDB; the successful checks ran outside that sandbox.

## What actually happened

One diagnostic game was launched with the existing Steam collector prefix,
without startup gate, debugger or display intervention during the initial
30-second API capture. The identified process was PID 94840, start ticks
1100805; these are historical identities only. The first/only captured
swapchain was 1 x 1. The frozen sampler found requested and effective sizes
0 x 0, effective flag byte 2. This differs from the investigated 1403/1440
cases and must remain separate.

Read-only window inspection found geometry `[-25, -25, 1, 1, 0]`, no initial
focus and a 37-pixel top frame extent. A single later EWMH activation request
brought the window into focus; it did not produce a usable size. No click,
radio selection, Apply, fullscreen cycle, queue or match was initiated.
A screenshot attempt was refused before capture because Dota was not active.

The session's `XDisplayWidth` and `XDisplayHeight` subsequently reported
0 x 0. This is a measurement of the available X11 screen, not a measurement of
the game's `Plat_GetDesktopResolution` call. The cause of the zero-size screen
was not investigated or attributed to a physical monitor/power event.

The selector observer then attached for 120 seconds. All three installed
module hashes matched the offline report; 256 mapped code bytes matched their
ELF samples. At attachment, the staged-active byte was 0, effective descriptor
0 x 0 with flags 2, and request 0 x 0. Those data were read from the guarded
context; **no UI getter return, desktop output or radio decision was observed**.
The deadline expired with 366 bytes read in total and successful detach.

After this inconclusive capture, a bounded disassembly check found that `r12`
is reused for a UI control before selection. The prepared observer now preserves
the actual getter return by thread/frame/panel invocation rather than reading
late `r12` as a descriptor. Fixture checks passed again. No selection event was
captured with either revision; this is preparation, not new live confirmation.
The JSON distinguishes the captured and prepared source hashes, and the exact
captured revision is archived privately.

## Configuration and cleanup

The video file read during this opening contained saved width/height 0/0,
whereas the earlier verified full-file content in this chat had 3440/1440.
There was no synchronized full-file copy immediately before this launch;
therefore the exact write time and startup causal order cannot be recovered.
The file content and this limitation were preserved privately before cleanup.

After detachment an external read found `TracerPid=0` and all 192 bytes at the
12 breakpoint sites restored to disk originals. SIGTERM did not end the
diagnostic process within the bounded wait; only that PID/start-verified
process was subsequently finalized with SIGKILL. No live debugger, armed
startup token or running diagnostic game was left behind.

After process termination, the zero width/height were restored to 3440/1440,
and the equivalent gamma string was restored from `2.200000` to `2.2`.
The resulting **entire file** matched the earlier verified SHA-256
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
The restoration refused unrelated concurrent changes and preserved both file
versions privately. No rendering setting or Steam launch option was otherwise
changed; no Apply operation occurred. Restoration is after-test cleanup and
cannot be treated as a baseline measurement.

## Next discriminating capture

Before another launch, run the [screen preflight](../../experiments/sdl_trace/selector_preflight.py).
It must report positive X11 dimensions. Its zero-size refusal was exercised
against this session after cleanup. Freeze a private full-file video snapshot
and selected settings immediately before launching; do not substitute an older
hash for that temporal boundary. Revalidate the actual target and modules.

Then use the calibrated observer at a usable home screen, open only settings,
and capture the active path's getter return, selected descriptor and desktop
comparison before Apply. Keep navigation/focus actions separate from startup.
The [user-established association](2026-12-10-resolution-selector-observation.md)
remains valid context and does not need renewed confirmation. The actual UI
source/branch, startup causal order, native surface timing, and final component
attribution remain unresolved. No new workaround success count follows.
