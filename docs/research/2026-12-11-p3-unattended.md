# P3: recovered startup evidence and unattended checks

Later update: the user confirmed P3-C's band on the home screen and maintained
focus. The [completed case classification](2026-12-11-p3-native-timing.md) and
[selected results](2026-12-11-p3-native-results.json) supersede the visual-verdict
and missing-cleanup status below. This earlier report preserves what was known
at recovery; its probe-validation findings and P3's partial status still apply.

Date: 2026-12-11, America/Sao_Paulo. The operator deferred further interactive
P3 testing and requested work independent of their participation. This round
launched **no Dota process**, attached to no game, sent no game signal or WM
request, and changed no Steam/game configuration or existing diagnostic source.
Owned fixture windows and debugger targets were used for calibration only.
No commit, push or upstream message was made.

## Recovered cases

Three completed startup captures were present privately after the previous
session stopped, but were absent from the checkpoint. Their frozen evidence,
prelaunch snapshots and saved user reports were checked directly. The selected,
normalized [measurements and evidence hashes](2026-12-11-p3-unattended-results.json)
preserve the distinction between technical state and visual classification.

| Case, in capture order | Saved classification | Initial WSI / swapchain | Effective size near 30-second cutoff |
| --- | --- | --- | --- |
| P3-A | User was in another tab and requested restart; focus uncontrolled | 3440×1403; replaced with 3440×1440 | 3440×1440 |
| P3-B | User confirmed home without band and keeping focus through capture | 3440×1440; no replacement in frozen window | 3440×1440 |
| P3-C | No saved visual report | 3440×1403; no replacement in frozen window | 3440×1403 |

**P3-C must remain visually unclassified.** Its effective size is evidence of
retention, not a substitute for the user's band report. The saved association
between band and misaligned clicks remains attributed to the user; this round
made no new input measurement. P3-B has no independent healthy-click measurement.

All cases share Steam build 27304778, identical complete prelaunch video content,
identical launch-option strings and recorded engine/renderer/SDL/InputSystem and
probe fingerprints. Each has matching target PID/start/window associations,
contiguous frozen log sequences, successful SDL observer activation, no reported
Vulkan coverage failure, and zero recorded early-buffer drops. Observer and
target time-namespace identities/offsets match. This does not close the documented
creation-to-subscription race. The P3 controller did not freeze a client-module
fingerprint or trace the resolution UI.

## What the timeline establishes

Times below use the first `vkGetPhysicalDeviceSurfaceCapabilitiesKHR` dispatch
begin as zero. Native events carry dequeue-observation time; snapshot bounds
cover a group of queries and are not atomic. Vulkan `mono_ns` is a post-dispatch
log stamp, enlarged by logging/lock delay, rather than an exact return stamp.

- **P3-A:** a native query group ended at −1.429 ms with geometry 3440×1403
  and top frame extent 37. A nonsynthetic ConfigureNotify for 1403 was dequeued
  at −0.964 ms. The first WSI call returned 1403; later native geometry reached
  1440. OUT_OF_DATE presentation/acquisition preceded a replacement approximately
  11.041 seconds after the first swapchain log stamp. FocusOut and the saved
  user report exclude this case from a controlled no-focus-intervention baseline.
- **P3-B:** the first WSI query returned 1440. Native observation subsequently
  included a 1403 phase: a 1403 query group at +7.697…+26.301 ms and a
  nonsynthetic 1403 ConfigureNotify dequeued at +29.153 ms. Geometry returned
  to 1440; the allocation and final effective descriptor stayed 1440. SDL later
  exposed a brief 1403→1440 event sequence while processing startup events.
  The user reported no band. **A transient native 1403 is not by itself a
  validated detector of the visible defect.**
- **P3-C:** SDL's watch exposed 1403 resize/pixel-size events at −1.876 and
  −1.849 ms, before the first WSI query returned 1403. The first native query
  group spans −17.915…+0.482 ms and overlaps that WSI interval; it cannot pin
  native geometry to the callback instant. A nonsynthetic 1440 ConfigureNotify
  was dequeued at +42.003 ms, with a 1440 query group at +42.081…+42.831 ms.
  SDL later delivered final 1440 events, while the effective descriptor remained
  1403 at cutoff. The frozen acquisition trace has no OUT_OF_DATE record;
  presentation changed from SUCCESS to SUBOPTIMAL. No visual verdict was saved.

The observations strengthen a timing comparison around the initial WSI query.
They do not identify which component caused the geometry transition, why WSI
outcomes differ, or the internal startup caller that rebuilds or retains state.
The first native divergence remains incompletely resolved in the usable pair.
The 37-pixel frame is neither a proven cause nor a measured click displacement.

## Checks performed without the operator

| Check | Result and scope |
| --- | --- |
| Launcher/workaround unit suite | 51/51 passed. |
| SDL dummy-backend calibration | All seven existing host cases passed; peep delivery also passed in sniper with unchanged fixture output. |
| Selector GDB fixture | Normal and deadline passed; output preserved, breakpoints removed and detached. |
| Internal two-thread GDB fixture | Normal and deadline passed, including same-value zero store and same-byte cross-thread read. |
| Native X11 fixture | Existing baseline comparison, delayed identification/prebinding resize, reparenting, synthetic-event distinction and deadline passed. |
| Vulkan WSI forwarding | Host and sniper passed; two instances/devices and all four expected extents matched baseline. |
| Vulkan frame results | Controlled results/counters passed on host and sniper; actual GPU fixture completed eight acquire/present frames. |
| Optional startup gate | Only the owned vkcube was stopped before creation and resumed through eight frames; no game arm token was created. |
| Additional native negative fixtures | Preexisting-window nonbinding, ambiguous-window refusal, reused-start refusal, rapid destruction with correct live-target binding, and candidate overflow detection behaved as expected. |

The preexisting-window result establishes nonbinding in this fixture, not a
production process-age test or reconciliation coverage. Candidate overflow
reported two drops and remained unbound; this is not complete early coverage.
Negative fixtures used unmapped owned windows, private logs and external
subprocess timeouts. Their source/results remain in the ignored private
`unattended-p3-2026-12-11` directory, with a source hash in its analysis manifest.

Initial sandbox attempts could not reach X11 and produced no fixture output
from GDB. Those attempts were not calibration passes. The corresponding checks
then passed in the actual desktop/debugger execution context, without the game.

## Unmet protocol requirements

One additional fixture exposed a real validation gap: the shared X11 property
reader/verifier accepts `_NET_WM_PID` typed **WINDOW/32**, where the proposed
protocol requires **CARDINAL/32**. The fixture used its own real PID/token; no
game binding was attempted. This is an unmet protocol requirement, not a passed
strict-typing calibration. No shared workaround/helper behavior was changed.

Source review also found differences from the [proposed native protocol](2026-12-11-p3-native-protocol.md):
case-insensitive class-token acceptance rather than recorded exact class fields;
query-group brackets rather than individual-query brackets; no reconciliation
of clients first created beneath existing containers; no candidate expiration
or per-window retention limit; and no validated WM self-reference/name or
ancestor-geometry history. The standalone collector's in-process deadline does
not bound a blocked Xlib call; retain an external supervisor. Zero drops in
these three captures does not establish all proposed safeguards.

Before another live P3 attempt, close the strict property/identity and timing
coverage gaps, calibrate changes on owned fixtures, then repeat FSD admission.
Preserve an uninterrupted startup interval and obtain the user's classification
separately. A targeted internal rebuild trace remains a different, timing-altering
experiment; this round supplies no new internal caller attribution.

## Cleanup and continuation

Both earlier saved cleanup records were retained. P3-C has no recorded cleanup
method; its full later Vulkan log contains swapchain/device/instance teardown,
but that does not identify the termination signal or establish who closed it.
The current desktop-process check found no Dota, GDB or vkcube and no arm token.
Current `video.txt` matches all three immediate prelaunch copies, SHA-256
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
No configuration restoration was needed or performed.

P3 remains partial and interactive testing is deferred until the operator
returns. Existing probe/product sources and historical workaround counts are
unchanged. Reports are local only; `.git` remains unusable. Raw traces,
snapshots, process/window identities and private fixture artifacts remain ignored.
