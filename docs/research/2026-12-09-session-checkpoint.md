# Session checkpoint: resume the Dota investigation after 2026-12-09

The user ended today's testing and requested both an updated local `AGENTS.md`
and a GitHub backup of the new finding and investigation steps. This checkpoint
preserves the next steps alongside those findings. Resume live testing only
after a later user request. The game's current open/closed state is not assumed.

## Read first

For the full 2026-12-10 progression and the publication-before-test request,
start with the [new session checkpoint](2026-12-10-session-checkpoint.md).

Latest offline step: [resolution-selector data-flow map](2026-12-10-resolution-selector-static.md).
The UI can compute the native/custom radio from a current or staged video
descriptor and desktop-size equality for observed flag byte 2. The no-override
path reaches the effective renderer descriptor. Staged-active state and the
actual UI branch have not yet been sampled live. `setting.useadvanced` maps
to the separate rendering-quality group. No game/settings were changed in
this offline pass; read its next-capture fields before another live test.

Latest test: [natural startup replacement with OUT_OF_DATE](2026-12-10-vulkan-natural-startup.md).
The first lighter-observer opening created 1403 then replaced it at 1440,
without debugger, startup gate or user display intervention. Natural acquisition
failed on the main TID. Its internal handoff was not directly trapped; the
reason for differing OUT_OF_DATE versus SUBOPTIMAL outcomes remains open.

For every continuation, carry the user's [resolution-selector
association](2026-12-10-resolution-selector-observation.md): band present means
the user observes **"Usar configurações avançadas"** selected; band absent
means **"Usar resolução atual do meu monitor"** selected, under
**Vídeo > Exibição > Resolução**. This is established user context and does
not need to be asked again. Causal direction is still being investigated.

Continuation on 2026-12-10: read the [bound call-site and static rebuild
map](2026-12-10-source2-rebuild-path.md) before repeating the next objective
below. It records a calibrated observer, one new defective opening/recovery,
and the remaining gap in direct observation of the worker-result handoff.
The later [direct handoff observation](2026-12-10-source2-thread-handoff.md)
closes that gap for one controlled recovery and records three further startups
without spontaneous replacement. Read its remaining-question section before
new testing; all diagnostic games/debuggers from that round were closed.

1. [Latest frame-result and controlled-recovery report](2026-12-09-vulkan-frame-outcomes.md)
   and [selected measurements](2026-12-09-vulkan-frame-results.json).
2. [Earlier direct swapchain startup comparison](2026-12-09-vulkan-swapchain-startup.md):
   both runs initially created 1403, but only the band-free run replaced it at
   1440. Its natural recreation trigger was not traced at frame-result level.
3. For renderer layouts/call sites, read the
   [requested/effective descriptor comparison](2026-12-09-vulkan-request-effective-size.md)
   and [live dispatch map](2026-12-09-source2-live-dispatch.md).
4. For collector setup, scope, and calibration, use the
   [probe README](../../experiments/sdl_trace/README.md).

The latest report and JSON are the evidence authority; this checkpoint is a
continuation guide. The product remains a temporary workaround and prototype.
Root-cause investigation, requirements engineering, and MVP work are unfinished.

## What the session established

Final SDL resize/pixel events of 3440 x 1440 reached the application even in
defective launches. A current 1440 renderer request can coexist with effective
and coordinate-selection height 1403. The new API probe observed persistent
`SUBOPTIMAL` presentation with successful acquisition in defective sessions.

In PID 195064, one external fullscreen-cycle attempt was followed by
`OUT_OF_DATE` on presentation/acquisition, fresh capabilities of 1440, and a
successful replacement. The same process's effective and coordinate-selection
sizes became 1440, and the user confirmed both image and click recovery.
The four captures, full counters, timing, and intervention boundaries are in
the latest report; they are separate from the original 41-opening account.

Preserve the counterexample: `SUBOPTIMAL` also occurred in a band-free run that
created 1440 immediately and after recovery. Its presence alone is not a defect
detector or proof of an obligatory rebuild. The cycle changed window-manager
state/position, so the sequence does not isolate one internal engine branch,
the initial transient extent's cause, or the earlier spontaneous recovery.

The user explicitly confirmed that every occurrence of the band also has
misaligned clicks. Treat a band report as confirmation of both symptoms and
attribute that association to the user. Ask for further input measurements
only when numerical displacement matters. There is no established 37-pixel
click offset; absence of the band alone does not prove aligned clicks.

## Original 2026-12-09 objective

The following plan is historical. The newer checkpoint and linked 2026-12-10
reports above record what was subsequently measured and the current next test.

Map Source 2's handling of `vkAcquireNextImageKHR` / `vkQueuePresentKHR` results
and its retained effective-size/update state. Identify what actually requests
a rebuild, distinguishing executed behavior from static code possibilities.

Begin with offline analysis of the pinned binaries and the existing maps.
The last exploratory search found result-code comparisons, but did not bind
them to the executed presentation handler. That search is not a confirmed
branch trace. Compare the handling of SUBOPTIMAL and OUT_OF_DATE, the handoff
between render/main threads, and the state consumed by the rebuild path.

Ranked possibilities remain: distinct WSI results trigger recovery; comparable
results encounter different renderer state/update policy; or another engine
condition requests recreation. The natural 1403-to-1440 case needs its own
evidence if it is used to distinguish those possibilities. Calibrate any new
observer before asking for another game opening.

## Reconstruct the tools after a local failure

Clone [the repository](https://github.com/Mayezer/linux_display_fix) and read this
checkpoint. Public research reports, selected measurements, diagnostic sources,
calibration fixtures, and the pinned read-only sampler are versioned. Raw game
traces, compiled libraries, downloaded headers, and process snapshots remain
local and are not recoverable from this repository; the selected measurements
and methods preserve the documented investigation steps.

`AGENTS.md` remains locally ignored. Recreate a short local guide with links to
this checkpoint/latest report, the symptom rule above, the next objective, and
the requirement to re-identify targets/revalidate layouts. The file is a pointer
to these canonical records rather than a second copy of every measurement.

The former `/tmp/ldf-read-render-state.py` is now archived as
[`read_render_state.py`](../../experiments/sdl_trace/read_render_state.py).
Only its project/home path discovery and description were generalized for
publication; its guards and measurement logic are preserved. Temporary `/tmp`
paths and old PIDs in earlier reports describe historical observations.

Set up the pinned official headers using the probe README, then rebuild and
calibrate if needed. The last game probe SHA-256 was
`eaae3ea32c5c628ff70cadd77dbc345080604429065399fe1eb51ca6764a7170`
with marker `changes_and_counts_v1`; immutable archived probes preserve older
captures. A rebuilt fingerprint can differ after a compiler/toolchain change.
The sampler and SDL runner contain their own module guards. A game update
requires fresh fingerprint/layout checks rather than reusing offsets by date.

## Game-test boundary

The last temporary Steam option was:

```text
python3 "/absolute/project/path/experiments/sdl_trace/run.py" --vulkan -- %command% -novid -insecure
```

Use the actual project path and preserve other existing arguments. The line
collects diagnostics and does not perform the startup correction. For baseline
tests, keep the game on home outside queue/match and avoid Apply. The external
cycle in the latest report was a separately identified intervention, after
the defective baseline was frozen. It required an active, verified Dota window.

Collect paired states with the same binary/probe/settings, bind the actual
process/start identity and loaded probe, and retain inconclusive/control cases.
Recheck those identities on every later live sample. The archived read-only
sampler requires permission to read the target's `/proc` data; it opens memory
read-only and refuses changed pinned layouts. It does not launch a game.

The diagnostic `-insecure`/collector options are temporary. Restore the normal
Steam launch options for ordinary play. This session did not edit Steam back
to the normal options or verify the current game/Steam state at wrap-up.

## Publication environment note

Repository: `Mayezer/linux_display_fix`, default branch `main`. The earlier
checkpoint was commit `a232f52934e7008e54648313c3b3316fef8e276a`.
On 2026-12-09 the connector could read the repository but Git-data writes
returned HTTP 403; an isolated clone and the configured SSH agent successfully
published the commit. The working project view had no usable Git metadata.
If that limitation recurs, use a fresh isolated clone, check the current remote
head, copy only the reviewed public files, make a normal commit, and push
without force. Verify the published commit/tree and report content afterward.
These are observations of that environment, not assumptions about future tools.
