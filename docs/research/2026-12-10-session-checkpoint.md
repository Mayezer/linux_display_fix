# Dota investigation: checkpoint before the resolution-selector live test

Current continuation plan: [FSD.md](../../FSD.md), with prioritized steps,
discriminating outcomes, test admission and candidate product requirements.

Latest continuation: [2026-12-11 checkpoint](2026-12-11-session-checkpoint.md).
It records the updated client and the later manual P1/P2 pair after the
positive-screen retry's navigation limit. The next measurement is P3.

Date: 2026-12-10, America/Sao_Paulo. This checkpoint supersedes the original
next-objective section of the [2026-12-09 checkpoint](2026-12-09-session-checkpoint.md).
That older checkpoint retains tool reconstruction, historical publication and
game-test boundaries. No root-cause fix or completed MVP is claimed.

Later live attempt: [selector observer with a zero-size X11 screen](2026-12-10-resolution-selector-live.md).
It was inconclusive: 1 x 1 swapchain, 0 x 0 requested/effective dimensions,
pending-active byte 0, no executed UI site in 120 seconds. Probes were removed,
the diagnostic process ended, and the saved video file was restored to its
earlier verified full-file hash. Require a positive-screen preflight and an
immediate private prelaunch config snapshot before repeating the test.

## Established context to retain

The user repeatedly confirmed these associations; do not ask to establish
them again:

- A bottom black band also means misaligned clicks, per the user. No numerical
  click offset has been established.
- In **Vídeo > Exibição > Resolução**, a defective opening selects **Usar
  configurações avançadas**; a band-free opening selects **Usar resolução atual
  do meu monitor**. See the [canonical observation](2026-12-10-resolution-selector-observation.md).

The second association concerns the resolution radio, not the rendering-quality
control with a similar Portuguese label. The screenshot identifies the control;
it is not synchronized evidence for an earlier API event.

## Completed investigation steps, in order

1. The [2026-12-09 results](2026-12-09-vulkan-frame-outcomes.md) established
   retained 1403 effective/coordinate state despite 1440 events/requests,
   persistent SUBOPTIMAL presentation with successful acquisition, and recovery
   after a separately identified fullscreen intervention. SUBOPTIMAL also
   occurred without the defect; preserve this counterexample.
2. The [Source 2 rebuild map](2026-12-10-source2-rebuild-path.md) bound actual
   Vulkan call sites and mapped acquisition-result propagation to the boolean
   that can request recreation. Result-code comparisons alone were not treated
   as executed handler evidence.
3. The [direct handoff capture](2026-12-10-source2-thread-handoff.md) observed
   OUT_OF_DATE, a worker's zero store, the main thread's same-byte zero read,
   and recreation/update/initialization during one controlled recovery. Three
   later debugger/gate startups retained 1403, created 1440 directly, and
   retained 1403 respectively; none recreated spontaneously in the bounded
   internal capture. The observer was calibrated and detached/removed.
4. The [lighter natural-startup capture](2026-12-10-vulkan-natural-startup.md)
   created 1403 and naturally replaced it with 1440 after OUT_OF_DATE
   presentation/acquisition, without debugger, gate, Apply, alt-tab or fullscreen
   intervention. The user said they only waited for loading. Natural acquisition
   failed on the main TID; do not assign the controlled worker route to this
   case without its own internal capture. The series stopped on the first
   qualifying opening; it does not estimate prevalence.
5. The user's [resolution-selector association](2026-12-10-resolution-selector-observation.md)
   was saved in local AGENTS.md and the portable records after the user pointed
   out it had already been reported.
6. The [offline selector map](2026-12-10-resolution-selector-static.md) found two
   client population implementations. Each requests a staged descriptor first;
   if inactive, it uses the current effective renderer descriptor. For observed
   flag byte 2, descriptor/desktop width-height equality selects the native
   radio, and a mismatch selects the custom/advanced radio. The inspected
   `setting.useadvanced` paths belong to rendering quality. Module identities,
   23 code samples, offsets and continuation links were checked. No game was
   launched or setting changed in that offline pass.

Each linked report has selected measurements, limitations and the next
discriminating measurement. Their JSON companions preserve identities,
counts, guards and evidence hashes. Raw traces, extracted vendor resources,
compiled probes, screenshots and process pointers remain private under ignored
`experiments/sdl_trace/.local/`. Historical workaround counts remain separate.

## Next authorized live test

The user returned briefly and explicitly requested publication first, then a
Dota test to confirm where the resolution selector receives its values while
they are away. Publish the completed evidence above before launching the game.

Prepare and calibrate a bounded observer before the launch. Re-identify the
actual process/start time and validate installed and mapped module fingerprints.
Observe the active client population path, whether the engine's staged-active
byte is set, the actual descriptor selected, its dimensions/flags, desktop
query outputs, and the radio selection branch. Capture effective renderer and
native sizes alongside it. Do not infer an executed UI path from addresses
alone. Do not infer a defect from Vulkan SUBOPTIMAL alone.

Keep the game at home, outside queue/match. Opening settings for observation is
allowed; do not select another radio, use Apply, or cycle fullscreen during
this baseline. Record any focus/navigation action separately from startup.
Do not require the absent user to repeat the known symptom association. If
autonomous UI navigation or live observation fails, retain the inconclusive
capture and precise boundary rather than claiming confirmation.

Software breakpoints temporarily alter mapped code and debugger stops affect
timing; make no inferior function calls, return-code substitutions or game-data
writes. Use a deadline, remove probes, detach, verify restored bytes and leave
no armed startup token. Close only the identified diagnostic process after
capture. Preserve existing Steam options and record their temporary nature.

## Remaining questions

- Which descriptor source and population branch execute in an actual panel?
- Does the radio reflect the size divergence in that case, or is a staged
  descriptor already active before it? A refresh after divergence cannot
  establish the entire startup causal order.
- Why do otherwise comparable startups receive OUT_OF_DATE versus SUBOPTIMAL,
  and what native surface/window-manager timing creates the initial 1403?
- Final component attribution, a permanent fix and MVP requirements remain open.

## Publication and recovery

The pre-test backup includes all changed public reports, selected measurements
and diagnostic sources since commit `db06fe247e132a86b9f80d57b089eaec9bc510c3`.
The new commit identity is recorded locally after remote verification rather
than embedding a self-referential commit SHA here. No raw/private directory is
part of the backup. An empty/unusable local `.git` requires either the GitHub
connector's Git-data API or a fresh isolated clone and a normal non-force push.

After cloning, begin with this checkpoint and the latest linked report, then
recreate the concise local AGENTS.md pointer and both user-observation rules.
All old PIDs/addresses are historical evidence; revalidate the live target and
binary identities before reusing layouts. A pending test is not a completed
result. Read any later selector live-test report before repeating this plan.
