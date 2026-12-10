# Natural startup replacement: OUT_OF_DATE followed by 1403-to-1440 recreation

Date: 2026-12-10, America/Sao_Paulo. Status: one qualifying spontaneous
replacement captured with the lighter API observer; no debugger, startup gate,
Apply or requested fullscreen cycle. [Selected measurements](2026-12-10-vulkan-natural-startup-results.json).

Follow-up: the [offline resolution-selector map](2026-12-10-resolution-selector-static.md)
traces descriptor/desktop comparisons that can produce the user's UI association,
including the staged-descriptor caveat and the distinct rendering-quality key.

## Result

The first opening of this round created a 3440 x 1403 swapchain, then replaced
it with 3440 x 1440 approximately 8.055 seconds later. The replacement explicitly
linked the initial chain through `oldSwapchain` and succeeded. The first
presentation had returned `VK_ERROR_OUT_OF_DATE_KHR`; a later acquisition
returned that error as well. Fresh capability queries then returned 1440,
followed by replacement creation and successful use of the new chain.

The user reported no band after loading and explicitly confirmed that they
only waited: no Apply, alt-tab, fullscreen toggle or configuration change
before that observation. No verdict was obtained during the initial 1403
phase, so this is not relabeled as a visually confirmed defective phase.
Actual click alignment was not independently checked in this opening.

This supplies the missing API-result chronology of a natural startup
replacement. The [preceding intrusive round](2026-12-10-source2-thread-handoff.md)
had directly traced the engine handoff during a controlled external recovery,
but did not reproduce natural replacement in three subsequent startups.
The new observation does not retroactively turn that controlled intervention
into a spontaneous one or prove that its entire internal path was executed here.

## Timeline

PID 40525, start ticks 235117; private trial `trial-7mrrdl6q`.
Times below are relative to completion of the first swapchain creation.

| Observed point | Time | TID |
| --- | --- | --- |
| Legacy capabilities return 3440 x 1403 | -52.148 ms | 40525 |
| 2KHR capabilities return 3440 x 1403 | -51.854 ms | 40525 |
| Initial 3440 x 1403 creation completes | 0 ms | 40525 |
| First acquisition succeeds | 2.114 ms | 40525 |
| Renderer SDL native-size query returns 3440 x 1440 | 444.069 ms | 40525 |
| First presentation returns OUT_OF_DATE | 446.641 ms | 40580 |
| Final 1440 resize/pixel events delivered to InputSystem | 6729.647 / 6729.651 ms | 40525 |
| Acquisition call 3 returns OUT_OF_DATE | 8011.149 ms | 40525 |
| Fresh legacy / 2KHR queries return 3440 x 1440 | 8036.973 / 8037.178 ms | 40525 |
| Replacement creation begins | 8037.291 ms | 40525 |
| Replacement 3440 x 1440 creation completes | 8055.268 ms | 40525 |
| First acquisition on replacement succeeds | 8077.012 ms | 40525 |
| First presentation on replacement succeeds | 8285.307 ms | 40580 |

These are API/SDL observer timestamps, not timestamps of native compositor
state transitions or uninstrumented performance measurements. The surface's
external geometry/state was not queried synchronously at the initial Vulkan
query or first presentation.

The old chain's complete counters were three acquisitions: two SUCCESS and
one OUT_OF_DATE; and one presentation: OUT_OF_DATE. It had **zero SUBOPTIMAL**
results. These counters were already available at replacement, before shutdown.
The 1440 replacement later had transient SUBOPTIMAL presentation, again showing
that this status alone is not a defect detector. Its through-shutdown counters
are preserved separately from the frozen state/API sample.

## Caller binding and retained state

The existing bounded path observer recorded these immediate renderer sites:

| API | Renderer return address |
| --- | --- |
| Acquisition, including the failing call | `0x59d866` |
| Presentation, beneath the Steam overlay | `0x5e4b54` |
| Legacy capability queries | `0x59e28c` |
| 2KHR capability queries | `0x58f3f1` |
| Swapchain creation, beneath the Steam overlay | `0x59f033` |

The failing natural acquisition occurred on the main TID. The controlled
handoff capture had failed acquisition on a worker TID. Do not infer that
this natural failure crossed threads merely because the earlier one did.
The API unwind remains incomplete inside vendor code: the natural success-byte
store/read and the call to recreation `0x55dc24` were not trapped in this run.

At the sample after 60 seconds of observation, external client, engine
native-event pair, requested descriptor, effective descriptor, stored extent
and selected coordinate pair all measured 3440 x 1440. Requested/effective
flag bytes remained 2. This sample does not reconstruct the initial caller
descriptor or quantify cursor displacement.

The sequence is compatible with the [mapped acquisition-failure request
path](2026-12-10-source2-rebuild-path.md), whose executed handoff is established
in the separate controlled case. The new run establishes natural OUT_OF_DATE
and subsequent replacement at the same API call sites, not a complete trace
of every internal caller/branch between them.

## Binding and test boundary

Steam build stayed `27279890`. SDL, InputSystem, engine and renderer installed
hashes matched the prior pinned set. Actual mappings of the SDL probe
`6fe8ab4ee50697d16e3ae09a4b7fba2e8222fa3947e3be9d5276fed2eb193f93`
and Vulkan probe
`ae615544da3eaa19c7c1edffae2306bef47bce14e5755b28b062660185aa8916`
were verified. These are the already calibrated binaries, so no additional
GPU calibration windows or debugger activity were introduced during startup.

The one-opening harness checked PID/start identity, `TracerPid=0`, absence
of an internal arm and absence of the enabled gate environment variable.
There was no `internal_gate` record. SDL initialization/watch registration
succeeded, with no query-capacity marker or Vulkan invalid-coverage marker.
The guarded state sampler read 574 bytes; eight additional mapped-code
samples matched the installed renderer, reading 704 bytes. No memory writes,
breakpoints or game function calls were made. Raw logs and the throwaway
harness remain under ignored `.local/`; the public JSON retains evidence hashes.

The planned upper bound was four openings, stopping on a qualifying natural
replacement. That criterion was reached on the first opening. No further
opening or fullscreen cycle was performed in this round. The diagnostic game
was closed after preserving the evidence; temporary Steam launch options
were preserved. Counts remain separate from earlier diagnostic and workaround
series and do not estimate prevalence or an observer effect.

## Resolution selector observation

During review the user reaffirmed a previously provided association:
band present means **Usar configurações avançadas** selected; band absent
means **Usar resolução atual do meu monitor** selected, specifically under
**Vídeo > Exibição > Resolução**. It is now in `AGENTS.md` and the portable
checkpoint; use the [canonical user-observation record](2026-12-10-resolution-selector-observation.md)
on continuation and do not ask for that association again.

The selector was not instrumented in this capture. The saved video file was
read after shutdown, not before startup. The later [offline selector
map](2026-12-10-resolution-selector-static.md) identifies the inspected
`setting.useadvanced` paths with the separate rendering-quality group. The
resolution radio instead uses a current or staged descriptor and desktop-size
comparison in the mapped flag-byte-2 paths. Neither the saved key nor a
nonsynchronous screenshot establishes which descriptor source/branch executed
in this capture. Retain the user-provided association while measuring whether
the selector precedes or reflects the size divergence.

## What remains and the next discriminating test

Historical defective launches retained SUBOPTIMAL presentation with successful
acquisition; this natural replacement instead had OUT_OF_DATE presentation
and acquisition. That difference is now measured. It does not explain why
the surface/window system reported a different compatibility outcome between
openings, or assign responsibility to SDL, the driver, compositor or Source 2.

The next comparison should preserve the user's resolution-selector observation
and record the saved video configuration **before** each launch, then correlate
the selected resolution control with requested/effective sizes without Apply.
Map the code that selects the resolution radio button before treating a
similarly named configuration key as its source. For the WSI divergence,
capture native geometry and WM state at the capability/first-presentation
boundaries; today's SDL query and later X11 snapshot leave that timing gap.
Natural internal-branch attribution still requires its own calibrated capture.
The product remains a temporary workaround, not a completed root-cause fix.
