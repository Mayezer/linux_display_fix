# SDL event-delivery tests: final dimensions reach the application

Date: 2026-12-09, America/Sao_Paulo. Status: measured boundary finding; root
cause unresolved. [Machine-readable results](2026-12-09-sdl-delivery-results.json).

## Finding

In two user-classified defective launches and one launch without the band,
the bundled SDL returned both `SDL_EVENT_WINDOW_RESIZED` and
`SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED` with **3440 x 1440** to its application
caller through `SDL_PeepEvents(GETEVENT)`.

In the first defective launch, the same process subsequently reported
**render at 3440 x 1403, display at 3440 x 1440**. The launch without the band
reported **render at 3440 x 1440, display at 3440 x 1440**. Both reports identify
game build `10996`, revision `11322021`, Vulkan, and driver `620.73.4.0`.

| Capture | PID / start ticks | User-reported band | Final resize / pixel events returned | `sys_info` render / display height | External height |
| --- | --- | --- | --- | --- | --- |
| D1 | 55536 / 592381 | Present | 1440 / 1440 | 1403 / 1440 | 1440 |
| D2 | 56804 / 607929 | Present | 1440 / 1440 | Not queried | 1440 |
| H1 | 57531 / 614622 | Absent | 1440 / 1440 | 1440 / 1440 | 1440 |

Each associated SDL window had ID `2`; the externally verified native X11
window was `62915175`. Its reused number across launches is not process
identity: PID and start ticks were bound separately each time. All three
valid traces had successful probe initialization and observer registration.

The user confirmed the band before each classification. By the standing
[project rule](../../AGENTS.md), band presence also confirms misaligned clicks;
no numerical click displacement was measured. Band absence was not promoted
to an independent measurement of input correctness.

## Method and calibration

The [temporary probe](../../experiments/sdl_trace/README.md) uses SDL's
documented dynamic-API override entry to delegate the full table to the exact
already-loaded vendor library, then wraps app-facing consumers. It adds an
event watcher after initialization, forwards application filter callbacks
unchanged, and records selected window fields only. The runner checks the
installed SDL SHA-256 before every launch; no installed library was replaced.
[Official mechanism](https://wiki.libsdl.org/SDL3/README-dynapi).

The observer and the successful consumer return are separate stages. A watch
does not prove queue delivery; a `dequeue` record is emitted only after a
successful consuming return with a non-null output. Peep action `GETEVENT`
is required; peek/add actions are not treated as consumption. No extra event
polling is performed by the probe. [PeepEvents API](https://wiki.libsdl.org/SDL3/SDL_PeepEvents),
[event-watch API](https://wiki.libsdl.org/SDL3/SDL_AddEventWatch).

Seven owned-process cases compared baseline with instrumented behavior:
PollEvent, PeepEvents, WaitEvent, WaitEventTimeout, peek without consumption,
explicit flush, and rejecting application filter. All passed with the same
application results. Checks included a real dummy-window resize from 1403 to
1440, correct final delivery versus deliberate loss, private log permissions,
and exclusion of unrelated event payloads. The PeepEvents case also passed
inside the installed Steam Linux Runtime sniper. The existing 51-test project
suite passed unchanged. These are calibration checks, not seven Dota trials.

## Failed probe activation retained separately

An initial game opening, PID `54560`, was reported without the band. Its probe
refused activation at vendor-entry validation and produced no event coverage;
it is excluded from the delivery comparison.

The failure was reproduced by loading vendor SDL with `RTLD_GLOBAL` in the
owned fixture. ELF symbol preemption made a direct same-name function-address
comparison unsuitable for identifying the shim itself. Validation was changed
to compare module ownership against a private local function. The regression
went from refused to successful, and all seven global-loader cases plus the
runtime fixture passed before the next game opening. A separate vendor stub
with a boolean-normalization prefix was also calibrated before game coverage.

The failed opening remains in the machine-readable record. It is neither a
healthy instrumented reference nor proof that tracing fixed the defect.

## Observed startup sequence

All three valid captures observed size 1403 and then size 1440 at the event
watch, with final resize and pixel-size events returned by `SDL_PeepEvents`.
Only the final 1440 events were returned for these size types in the observed
startup trace. That pattern occurred in both outcomes; intermediate-size
coalescing alone does not distinguish the defect.

Selected evidence from D1, in probe sequence order:

| Sequence | Stage | Event | Width x height |
| --- | --- | --- | --- |
| 7 | Watch | Window resized | 3440 x 1403 |
| 8 | Watch | Pixel size changed | 3440 x 1403 |
| 11 | Watch | Window resized | 3440 x 1440 |
| 12 | Watch | Pixel size changed | 3440 x 1440 |
| 17 | Returned by PeepEvents | Window resized | 3440 x 1440 |
| 18 | Returned by PeepEvents | Pixel size changed | 3440 x 1440 |

D2 and H1 both returned their final size events at sequences 20 and 21.
No application-facing flush, filter-installation or selected event-enable
change was recorded through the wrapped functions in these captures. This
does not assert coverage of every internal SDL operation or callback path.

Static inspection found the four consumer API names in `libtier0.so`; the
live probe established actual PeepEvents use. It did not record the caller's
return address, identify the concrete consuming function, or trace subsequent
Source 2 dispatch. Delivery means the app-facing SDL function returned the
event in the Dota process, not that a renderer handler used it.

## Interpretation and limits

For the observed final events, the SDL-to-application return boundary was
crossed successfully even in defective launches. Together with the previous
[SDL state capture](2026-12-09-sdl-live-size-divergence.md), this shifts the next
measurement toward the application consumer and its render-size update.
It does not identify a faulty instruction, confirm the whole root cause,
exonerate every SDL interaction, or independently measure a Vulkan swapchain.

The next discriminating probe is to identify the actual PeepEvents caller and
follow its handling of the returned resize/pixel-size events into the code
that updates render dimensions. Check whether dispatch is deferred, ignored,
or overwritten, and compare that path in both outcomes. Those are future
tests, not causes established by this round.

All valid launches used the same probe, `-novid`, and `-insecure`, with the
startup correction absent. Reported argument lists for D1/H1 also contained
a second `-novid`; that was left unchanged between the pair. No Apply or
external cycle was requested. Instrumentation adds work and can alter timing;
these sequential observations are not an efficacy or frequency estimate.
Historical 41-opening workaround counts remain unchanged.

Private immutable `capture.json` snapshots preserve the technical trace rows
at each capture cutoff; the continuing event file can grow until game exit.
Their hashes and probe fingerprints are in the machine-readable summary.
Raw user console dumps, social/profile fields, keyboard/text payloads, and
game stdout/stderr were not copied into the repository's public notes.

This round requires no more game openings. Exit the instrumented game and
restore normal Steam launch options before normal play. The temporary override
was set only for the launched process tree; it is not a system-wide setting.
