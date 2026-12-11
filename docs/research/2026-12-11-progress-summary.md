# 2026-12-11: completed investigation work and continuation record

This consolidates the work since the published FSD at
`30857293c1b0cc3a31132ee7654de929a15cdf5d`. Read [FSD.md](../../FSD.md) for current
priorities and admission, then the [latest checkpoint](2026-12-11-session-checkpoint.md).
Reports/selected measurements below are the measurement authority. The product
remains a temporary workaround; P3, component attribution and the MVP are open.

## Completed work

| Step | Completed result | Evidence and limit |
| --- | --- | --- |
| Updated client and selector retry | Rehashed/remapped the client and 12 probe sites; normal/deadline fixture passed. The first retry admitted positive screen dimensions but captured no UI site in 120 seconds. | [Retry](2026-12-11-selector-retry.md), [selected data](2026-12-11-selector-retry-results.json). Automatic navigation was inconclusive; accepted XTest movement did not establish actual pointer movement. |
| Pending descriptor and update map | Reviewed setter normalization, resolution/VSync callers and three direct renderer-update routes offline. | [Pending/writers review](2026-12-11-pending-descriptor-offline.md). No executed origin/clearing path or complete indirect-call inventory was established. |
| P1 source and P2 comparison | Manual path-B invocations used the current effective descriptor, pending inactive, flags 2. Effective 1440 versus desktop 1440 selected native; effective 1403 versus desktop 1440 selected custom. User confirmed final appearance. | [Manual pair](2026-12-11-selector-p1-pair.md), [data](2026-12-11-selector-p1-pair-results.json). Selection stop precedes SetSelected; final appearance is separate user evidence. Other modes/paths remain open. |
| P3-A/B/C capture recovery and classification | Recovered three earlier native/WSI captures and their cleanup. A stays outside the focus-confirmed pair; B is band-free, C is user-confirmed band. Both comparable native histories pass through 1403. | [Classified timing](2026-12-11-p3-native-timing.md), [data](2026-12-11-p3-native-results.json). C's native query group overlaps initial WSI; no atomic callback geometry was established. |
| Unattended calibration | Existing 51 tests, seven host SDL cases, SDL peep in sniper, Vulkan host/sniper forwarding/frame checks, eight GPU frames, GDB normal/deadline and native fixtures passed in their recorded scopes. Five additional native adverse/lifecycle cases behaved as expected. | [Unattended work](2026-12-11-p3-unattended.md), [data](2026-12-11-p3-unattended-results.json). Sandbox failures are retained as failures. An extra fixture exposed wrong PID property-type acceptance. |
| Native observer v2 | Added probe-local strict property types/counts, exact class pair, identity rechecks and individual query/error intervals; marked disagreeing parent checks. New owned-window cases passed. | [Calibration](2026-12-11-native-query-calibration.md), [data](2026-12-11-native-query-calibration-results.json), [protocol](2026-12-11-p3-native-protocol.md). Shared workaround X11 behavior was not globally changed. Discovery/WM and hard-deadline gaps remain explicit. |
| Internal decision profile | Added seven temporary sites for a bounded native invocation, flag condition/epilogue and update/init callers. Four fixture scenarios, normal/deadline, post-detach code checks and wrong-target refusal before attach passed; old handoff fixtures passed again. | [Preparation](2026-12-11-native-decision-preparation.md), [data](2026-12-11-native-decision-preparation-results.json). Fixture decoding does not validate every game branch/layout. |
| P3-D live retention | User-confirmed band/focus. An individual native-1403 query ended 0.179809 ms before first WSI. Later native/requested 1440 with effective 1403 took AL=2/ZF=false to the epilogue without update in one observed invocation. | [Live D](2026-12-11-native-decision-live.md), [data](2026-12-11-native-decision-live-results.json). Post-startup debugger phase was separated; no global policy or resize actor was inferred. |
| P3-E matched control | First new opening was user-confirmed band-free with maintained initial focus, so the at-most-three-opening series stopped. It too started at 1403, then OUT_OF_DATE presentation/acquisition preceded a linked 1440 replacement about 8.484 seconds after initial creation, before GDB. The same later flags-2 branch executed with effective 1440. | [D/E comparison](2026-12-11-native-control-pair.md), [data](2026-12-11-native-control-pair-results.json). Initial 1403 and the branch alone do not classify the band. Recovery caller remains unobserved during startup. |

The radio association concerns **Video > Display > Resolution**, not rendering
quality or `setting.useadvanced`. The user's standing confirmation associates a
band with misaligned clicks; no numerical displacement was established. Healthy
click alignment was not independently measured in the new controls. No new panel
observation is claimed for D/E.

## Sources and reproducibility

The [probe README](../../experiments/sdl_trace/README.md) describes the temporary
tools, configuration, calibration commands and limitations. This publication
includes the remapped selector, native v2 observer/controller/calibration,
internal decision profile/fixture/check and relevant existing calibration updates.
It does not change the normal workaround launcher or its acceptance claims.

Per-report hashes pin source revisions, module identities and selected private
evidence. Calibrations are distinct from Dota reproductions. Old absolute
addresses/PIDs are historical evidence; every new game run requires fresh FSD
admission, full prelaunch video capture, identities/layouts and cleanup.

## Cleanup and unchanged boundaries

The recorded selector detaches restored their mapped sites. D/E each detached
with TracerPid=0 and 240 bytes of external original-code comparisons. Only their
freshly identified diagnostic processes were closed, using SIGTERM, with no
forced kill. A/C were already absent when their historical cleanup ran; exit
causes were not invented. Complete prelaunch/after-close video hashes match the
known content, and Steam options were preserved. Final audits found no game,
debugger, observer or arm token in the recorded checks.

No new Apply, radio/flag/result injection, fullscreen correction or P4 causal
intervention was performed in D/E. Probe code temporarily used software breakpoints;
it made no inferior function calls or intentional game-data writes. Debugger
timing was separated from the frozen startup. Whole-process Vulkan counters
were not mislabeled as 30-second baseline counters.

Historical workaround results remain 41 openings, including 31 with the cycle;
new diagnostic openings are separate and do not estimate prevalence or efficacy.
No upstream Valve message was sent.

## Outstanding work

- Prepare/calibrate a bounded observation of the executed recovery caller and
  acquisition-result path on main, separating intrusive timing from light controls.
- Distinguish the source of OUT_OF_DATE versus retained SUBOPTIMAL outcomes and
  the actor producing the native geometry transition; preserve discovery gaps.
- Keep P4 causal intervention, final component attribution, other-environment
  validation, agreed requirements, MVP and upstream submission pending.

## Publication boundary

The reviewed package consists of public Markdown, selected normalized JSON and
diagnostic source/fixtures. Raw logs, complete video snapshots, compiled probes,
screenshots, vendor extracts, local execution helpers, credentials and AGENTS.md
remain excluded under local/ignored paths. The
[publication receipt](2026-12-11-publication.md) records the actual verified
37-file package at `055829b656dcc7d46159b69062b33135237335ce`: GitHub head,
tree and all 100 repository blobs matched the reviewed copy. The receipt and
completion marking are added in a subsequent documentation commit.
