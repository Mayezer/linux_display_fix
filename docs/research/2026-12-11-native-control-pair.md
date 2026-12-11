# P3-D/E: band-free control with the same current probes

Date: 2026-12-11, America/Sao_Paulo. **Control obtained on the first new opening;
the bounded series stopped.** The user confirmed home without band and maintained
focus during the initial capture. This adds P3-E to compare with the
[band case P3-D](2026-12-11-native-decision-live.md).
[Selected results and private evidence hashes](2026-12-11-native-control-pair-results.json).

Both cases initially queried/created 3440×1403. P3-E subsequently had OUT_OF_DATE
presentation/acquisition, fresh 1440 queries and a linked 1440 replacement before
the debugger. The same post-startup flags-2 return branch executed in both cases,
with effective 1403 in D and 1440 in E. Therefore neither initial 1403 nor that
branch alone distinguishes the retained band. The difference observed here is
the WSI-result/replacement sequence; its internal recovery caller remains open.

## Admission, matching and classification

The series declared at most three openings and stopping at the first confirmed
band-free control. Only one opening was needed. Admission found a positive
3440×1440 screen, no existing Dota/GDB and no arm token. A fresh full video copy
was frozen immediately before launching. Captured Steam build 27304778, complete
video content, actual launch options, engine/renderer/SDL/InputSystem hashes,
SDL/Vulkan binaries and native/internal observer sources match D. The client
fingerprint also matched at admission. Boot and clock offsets match.

Versions sampled before E: kernel 7.3.8-300.fc45.x86_64, GNOME Shell/Mutter
51.1-1.fc45, XWayland 24.1.15-1.fc45, GeForce RTX 5060, NVIDIA 620.85.02.
These match D's recorded version strings, which were sampled after closing D.
This matches recorded conditions, not all external scheduling state or a
randomized experiment. Instrumentation itself can affect timing.

Both initial captures used the same v2 external X11/SDL/Vulkan observation,
without debugger, startup gate, Apply, radio change, fullscreen cycle or agent
display/input request. User focus confirmation applies to each initial interval.
Healthy click alignment was not independently measured; no resolution panel
was opened. D's band/input association remains attributed to the user.

| Observation | P3-D: band | P3-E: no band |
| --- | --- | --- |
| Initial WSI and swapchain | 3440×1403 | 3440×1403 |
| First presentation result | SUCCESS | OUT_OF_DATE |
| Acquisition in frozen trace | SUCCESS; no failure | SUCCESS, then OUT_OF_DATE on main TID |
| Replacement before cutoff | None | Linked 3440×1440 replacement |
| Final effective / stored / selected height | 1403 | 1440 |
| Post-startup native/requested height | 1440 / 1440 | 1440 / 1440 |
| Observed flags / AL / ZF | 2 / 2 / false | 2 / 2 / false |
| Native epilogue without update in that invocation | Yes | Yes |

## Native timing comparison

Each case uses its own first legacy capabilities dispatch begin as zero.
Bounds include native query decoding/XSync or Vulkan post-dispatch logging delay.
They are not atomic callback or server-resize timestamps.

| Observation, ms | D | E |
| --- | --- | --- |
| Nonsynthetic 1403 ConfigureNotify dequeue | −0.932221 | −0.405419 |
| First recorded individual 1403 geometry query | −0.250741…−0.179809 | +0.779157…+1.031998 |
| First legacy WSI; returned height 1403 | 0…0.124453 | 0…0.519172 |
| First capabilities2; returned height 1403 | +0.209658…+0.470441 | +0.616058…+1.056790 |
| First creation; requested height 1403 | +0.573373…+51.348122 | +1.176893…+52.916236 |
| First recorded restored-1440 geometry query | +41.163166…+41.200058 | +52.259602…+52.297070 |

In E, the direct 1403 query is after the legacy interval and overlaps the second
capabilities interval. Its nonsynthetic 1403 event was already dequeued before
legacy dispatch. Both cases therefore have observed reduced native state and
initial WSI 1403; this pair does not establish a different initial WSI extent as
the discriminator. Restoration queries lie inside each enlarged creation interval;
their times do not rank the exact physical resize or driver subscription order.

E recorded 155 snapshot groups/2,793 individual queries, no query errors, buffer
drops, parent-check disagreements or FocusOut events. Exact class/PID/start/XID
binding and the debugger/native/game time domain were checked. Discovery/WM
coverage gaps remain declared; zero drops is not complete early coverage.

## Recovery before debugger

E's frozen startup lasted 30.238206468 seconds after the first creation log.
With the same reference as above, the measured API sequence was:

| Operation | Begin…post-dispatch log, ms | TID role |
| --- | --- | --- |
| Presentation OUT_OF_DATE | 568.631440…568.800770 | Other |
| Acquisition OUT_OF_DATE | 8483.789436…8483.790551 | Main |
| Fresh legacy capabilities, 1440 | 8510.506190…8510.615339 | Main |
| Fresh capabilities2, 1440 | 8510.714941…8510.804300 | Main |
| Linked 1440 replacement creation | 8510.891293…8536.575615 | Main |

The replacement's old-chain identity matches the original. Its creation log is
8.483659379 seconds after the original creation log. The original chain's
replacement summary has three acquisitions (one OUT_OF_DATE) and one presentation
(OUT_OF_DATE). Subsequent 1440 presentation included SUCCESS and transient
SUBOPTIMAL before returning to SUCCESS. SUBOPTIMAL is not a band detector.

This recovery occurred before GDB, with user-confirmed focus and no agent display
action or gate. It remains an instrumented startup. API timing/results and known
static paths do **not** identify the executed recovery caller in this opening;
do not promote the earlier controlled worker handoff into proof for E's main-TID
failure. Unchanged-result suppression also does not identify every successful
acquisition's thread.

## Same native policy after recovery

After classification and baseline freeze, the same short profile observed one
main-thread invocation: native/requested/effective 3440×1440, existing chain,
flags 2; AL=2 and ZF=false at `0x5a074c`; epilogue `0x5a0718` without update,
initialization or recreation in that invocation. This is the same branch seen
in D, with a different already-effective size. The branch remains a local
retention mechanism; the control rules out using it alone as a defect classifier,
not every possible contribution to retention.

E's debugger began 64.589605478 seconds after cutoff and lasted 1.142590344
seconds externally. Post-cutoff focus/actions were not independently timed.
The profile reached one epilogue without timeout, read 415 bytes and detached;
TracerPid=0 and all 15 external code comparisons (240 bytes including overlaps)
matched disk. The before/after effective size stayed 1440. An epilogue entry is
not a completed function return; these short traces do not cover every caller.

## Cleanup and next discriminating task

After freezing evidence, only E's admitted PID/start was closed with SIGTERM.
No forced kill, configuration restoration, flags/return injection or workaround
was used. Full video content remained at SHA-256
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`;
Steam options were unchanged. Final audit found no game/GDB/observer or arm token.
Whole-process chain counters are retained separately from the startup window in
the selected JSON. Historical workaround counts are unchanged; this is not an
efficacy or prevalence estimate.

The next task is to prepare a bounded observation of the **executed natural
recovery caller and acquisition-result path**, particularly on the main TID,
while separating debugger timing from a light startup capture. Avoid standing
per-frame native sites or a startup gate when the question is the recovery seen
here; calibrate any changed method first. The source of different WSI outcomes
and the producer of the native resize still need their own discriminating evidence.
P3 remains partial; no final component attribution, P4 intervention or permanent
fix follows from this matched pair.

Reports and sources remain local; no commit, push or upstream message was made.
Raw traces, identities and execution helpers remain ignored under `.local/`.
