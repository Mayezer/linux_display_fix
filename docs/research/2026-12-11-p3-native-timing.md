# P3: classified native/WSI startup comparison

Date: 2026-12-11, America/Sao_Paulo. **Classification completed; P3 remains
partial.** The user has now confirmed the previously unclassified retained-1403
case: band on the home screen and focus maintained through capture. This closes
the visual-classification gap in the [unattended recovery report](2026-12-11-p3-unattended.md),
without another game opening. Its probe-validation findings still apply.
Read [selected measurements and private evidence hashes](2026-12-11-p3-native-results.json)
for the three frozen captures, later user reports and cleanup records.

## Classified cases

All widths below are 3440 pixels. The cutoff is approximately 30 seconds after
the first successful swapchain creation log stamp; later teardown is separate.

| Case, in capture order | User report | First WSI height | Successful swapchain heights | Effective height at cutoff |
| --- | --- | --- | --- | --- |
| P3-A | In another tab; requested restart. Focus uncontrolled, band unclassified. | 1403 | 1403 → 1440 | 1440 |
| P3-B | Home without band; focus maintained. | 1440 | 1440 | 1440 |
| P3-C | Home with band; focus maintained. | 1403 | 1403 | 1403 |

P3-B and P3-C form the focus-confirmed visual pair. Both native X11 histories
include 1440 → 1403 → 1440. A transient 1403 alone therefore does not distinguish
the visible outcomes. P3-C retained effective/stored/selected 1403 despite the
final native geometry, delivered SDL events and requested size reaching 1440.
Its acquisition stayed successful in the frozen trace; presentation changed
from SUCCESS to SUBOPTIMAL, without OUT_OF_DATE or replacement before cutoff.

The band also carries misaligned clicks under the user's standing confirmation;
this is an attributed association, without a new displacement measurement.
Healthy click alignment was not independently measured. The resolution panel
was not opened in P3; its source/branch evidence remains the separate
[manual P1/P2 pair](2026-12-11-selector-p1-pair.md).

P3-A is retained as technical evidence, outside the focus-confirmed pair. It had
FocusOut and later OUT_OF_DATE presentation/acquisition followed by a 1440
replacement about 11.041 seconds after the initial creation stamp. Its recovery
does not establish a no-focus-intervention startup result.

## Native timing: what is established

Zero is dispatch begin of the first legacy
`vkGetPhysicalDeviceSurfaceCapabilitiesKHR`. All table times are milliseconds.
Native bounds cover the **entire non-atomic snapshot query group**. Vulkan
bounds are `[begin_ns, mono_ns]`: dispatch begin through a post-dispatch logging
stamp, including possible lock delay. Neither is an exact callback instant.

| Observation | P3-B: no band | P3-C: band |
| --- | --- | --- |
| First WSI expanded interval; returned height | 0…0.142; 1440 | 0…0.259; 1403 |
| First native query group reporting 1403 | +7.697…+26.301 | −17.915…+0.482 |
| First creation expanded interval; requested height | +0.495…+55.853; 1440 | +1.902…+49.923; 1403 |
| First subsequent native query group reporting restored 1440 | +57.944…+59.743 | +42.081…+42.831 |

In P3-B, the first recorded native 1403 group is wholly after the initial WSI
interval. This does not prove that every earlier native transition was captured.
In P3-C, the first 1403 group overlaps that WSI interval: native geometry at
the exact WSI query is unresolved. That group does finish before creation
begins, establishing native 1403 before that later call. The restoration query
ends before creation's post-dispatch log stamp, inside its expanded interval;
it does **not** establish restoration before the exact creation return.

P3-C also has SDL watch resize/pixel-size observations of 1403 approximately
1.876/1.849 ms before the first WSI begin. These are application-boundary
observations, not an atomic native query or the renderer's executed update
branch. Native Create/Configure records are nonsynthetic in these captures.
Their timestamps are local dequeue times, not server occurrence times. Fields
such as frame extents and geometry were queried separately and need not have
coexisted. A 37-pixel frame is neither causal proof nor a click-offset measurement.

## Acquisition and validation scope

The external observer used its own X11 connection, root notifications before
launch, direct candidate subscriptions and a bounded prebinding RAM buffer.
Only target and allowlisted root records were persisted after binding. PID/start,
SDL-log environment and native-window associations matched the admitted game;
all three reported zero early-buffer drops and matching monotonic time domains.
No debugger, startup gate, fullscreen cycle, Apply, input or WM request was used
by the agent in these P3 startups. Observation itself can perturb scheduling.

Each opening passed positive-screen preflight and froze a fresh complete video
snapshot immediately before launch. Steam build 27304778, recorded
engine/renderer/SDL/InputSystem hashes, unchanged SDL/Vulkan probe hashes,
launch strings and full video contents match across all three. The runner did
not freeze the client-module fingerprint. PIDs are historical evidence, not
reusable targets. The selected JSON records the actual pinned identities.

Owned, unmapped-window calibration passed baseline preservation, delayed binding
and prebinding resize, subscription through reparenting, synthetic-event
distinction, another connection's queue/mask preservation and no-binding deadline.
The 51 unit tests passed. The later [unattended checks](2026-12-11-p3-unattended.md)
add negative/lifecycle, SDL, selector/internal and Vulkan calibration evidence.
Their scope and sandbox failures remain documented there.

**Strict identity validation is incomplete:** an owned fixture showed the shared
X11 reader/verifier accepting `_NET_WM_PID` as WINDOW/32 instead of CARDINAL/32.
The collector also lacks the proposed exact recorded class fields, nested-client
reconciliation, candidate expiration/per-window quota, validated WM identity and
ancestor-geometry history. Zero drops does not close creation-to-subscription
coverage. An external supervisor is needed to bound blocked Xlib calls. These
are differences from the [proposed protocol](2026-12-11-p3-native-protocol.md),
not passed safeguards. Existing shared helper/product behavior was left unchanged.

Subsequent work [fixed/calibrated the observer's identity reads and individual
query intervals](2026-12-11-native-query-calibration.md) without a new game launch.
That probe-local change does not upgrade the coverage of these historical captures;
the shared workaround helper remains unchanged and discovery/WM gaps persist.

## Decision and next discriminating test

P3's exit criterion requires the first divergence and the executed event/caller
that retains or rebuilds state. This round establishes a visually classified
comparison and narrows the timing question, but satisfies neither requirement
completely. Final attribution among game, SDL, WSI/driver and WM remains open.

Before another startup, fix strict property/identity validation, bracket individual
`XGetGeometry` calls, and address or explicitly mark the remaining discovery and
coverage gaps. Calibrate the changed observer on owned fixtures, then repeat
fresh FSD admission. Separately trace the executed native-update/retention branch
with its debugger timing effects recorded. No new startup is needed to finish
this classification, and no intervention/product change follows from it.

## Cleanup and publication

P3-A was already absent at cleanup; no signal was sent and its exit cause is
unestablished. P3-B exited after SIGTERM. P3-C was already absent when the final
cleanup check ran; no signal was sent, and the check does not establish its exit
cause. This supplements the earlier unattended note's missing P3-C cleanup record.
The final check found no game, debugger or native observer/controller and no arm
token. No configuration restoration was required; every before/after full video
hash matches `732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.

Steam's diagnostic `run.py --vulkan` prefix and `-novid -insecure` were preserved.
Reports, selected measurements and diagnostic sources remain local; no publication
or upstream message was made. Raw data stays ignored under `.local/`. Historical
workaround counts remain unchanged; these three exploratory openings do not
estimate prevalence, efficacy or a completed MVP.
