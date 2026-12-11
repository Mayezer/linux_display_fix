# P3: external X11 observer protocol and evidence limits

Date: 2026-12-11, America/Sao_Paulo. Status: **source review and proposed
protocol only**. No game launch, display connection, debugger attachment or
collector calibration was performed for this note. It follows
[FSD](../../FSD.md) and the [manual P1/P2 pair](2026-12-11-selector-p1-pair.md).
The parent implementation/calibration must establish its actual coverage.

Later follow-up: [recovered captures and unattended checks](2026-12-11-p3-unattended.md)
record the implemented collector's calibration and its remaining differences
from this proposal. In particular, strict property typing and individual-query
brackets were not established in those captures. The later
[native-query calibration](2026-12-11-native-query-calibration.md) implements
and calibrates those two parts in a probe-local reader; other differences remain
declared. This note's original proposal is preserved below.

## Subscription and early coverage

Use a separate process and its own `XOpenDisplay` connection. Select
`SubstructureNotifyMask | PropertyChangeMask` on the relevant root before
launch admission completes. The second bit is needed for root-property changes.
For every newly discovered candidate, immediately select
`StructureNotifyMask | PropertyChangeMask | FocusChangeMask`, **before** waiting
for class/PID identification. Keep the union when updating this connection's
mask. `XSelectInput` changes that client's selection; other clients retain
theirs. These are notification masks, not the exclusive redirect masks. Do not
select redirect/input-button masks, grab the server, send WM requests or modify
game properties. [XSelectInput manual](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XSelectInput.3.html).

Flush selections; use a bounded `XSync(display, False)` readiness barrier before
authorizing the launch, retaining queued events. This confirms processing of
this connection's requests, not completion of another client's future actions.
Maintain an external deadline because a blocking Xlib call can prevent an
in-process timer from running. [XSync manual](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XSync.3.html).

Root notifications cover immediate children, not arbitrary descendants.
`CreateNotify` can precede WM_CLASS/PID properties. `ConfigureNotify` can precede
binding. `ReparentNotify` is delivered through the window's StructureNotify
selection or its old/new parent's SubstructureNotify selection; after reparenting,
root-only observation misses subsequent client configuration. Subscribe directly
to the candidate and retain that subscription across reparenting. Root observation
does not guarantee discovery of a client first created inside an existing
container. [X11 protocol, Create/Reparent/ConfigureNotify](https://xorg.freedesktop.org/archive/X11R7.6/doc/xproto/x11protocol.html).

Record discovery source, selection issue/completion bounds, parent changes and
coverage gaps. A transition between creation and processing the candidate's
selection can be missed, particularly after early reparenting; the RAM buffer
retains only delivered events and cannot close this gap. A bounded
reconciliation using `XQueryTree` and `_NET_CLIENT_LIST`
can recover current candidates after missed discovery, but cannot reconstruct
their earlier events. Enumeration itself races creation/destruction. Treat a
late discovery as partial coverage, even if its first snapshot looks correct.
[XQueryTree manual](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XQueryTree.3.html),
[EWMH client lists](https://specifications.freedesktop.org/wm/latest/ar01s03.html).

## Binding and persistence

Keep unbound candidate records in RAM only, with explicit per-window/global
record limits, candidate limit, expiration and drop counters. Retain event
geometry and identification status; do not collect titles or unrelated property
contents. Bound synchronous query work so an event storm does not starve queue
draining. Eviction/overflow invalidates a claim of complete early coverage.

Persist a candidate's retained records only after the **same live XID** has an
exact expected `WM_CLASS` value `dota2`, correctly typed `_NET_WM_PID`, and that
PID's `/proc` comm/start identity matches the newly admitted diagnostic process.
Record both WM_CLASS instance/class fields and the exact acceptance rule.
Require the launch-owned PID/start tuple, not merely a recent-looking PID;
recheck process identity around binding. Missing properties mean pending
identification, not an unrelated window. Reject ambiguity, disappearance and
pre-existing identities. Clear candidate state on destruction to avoid joining
an old XID generation to a later one. These are protocol safeguards, not an
authentication guarantee: WM_CLASS/PID are client-supplied metadata.
[Xlib WM_CLASS](https://xorg.freedesktop.org/archive/X11R7.6/doc/libX11/specs/libX11/libX11.html),
[EWMH PID/host](https://specifications.freedesktop.org/wm/latest/ar01s05.html),
[Linux proc process fields](https://www.kernel.org/doc/html/v6.11/filesystems/proc.html).

After binding, persist target events plus explicitly labeled root/WM and ancestor
snapshots associated with that target. Discard unrelated candidate buffers.
Frame windows remain contextual ancestors, never substitute game identities.

## Time and geometry records

For each dequeued event, immediately stamp `CLOCK_MONOTONIC` nanoseconds and a
local sequence; call this **dequeue/observation time**, not server occurrence or
socket-arrival time. Events may already have waited in server/socket/Xlib queues.
Read only this connection's queue; a separate client's `XNextEvent` does not
consume the game's queue. Preserve event type, delivery `event`/`parent`, subject
`window`, `send_event`, serial and relevant payload. Serial is connection-local
request context, not a global causal ID. [Xlib event structures/queues](https://xorg.freedesktop.org/archive/X11R7.6/doc/libX11/specs/libX11/libX11.html).

`ConfigureNotify` width/height describe the inside size, excluding borders;
ordinary x/y are parent-relative. Preserve `send_event`: a synthetic notification
must not silently become evidence of an actual server-side geometry transition.
Translate client origin to root explicitly and keep that query separate.
[ConfigureNotify structure](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XConfigureEvent.3.html),
[XTranslateCoordinates](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XTranslateCoordinates.3.html).

Create/Configure/Reparent/Focus events have no server timestamp. PropertyNotify
has server time in milliseconds; X timestamps wrap after about 49.7 days and
must remain distinct from monotonic nanoseconds. Its payload reports the changed
atom, not the property's historical value: a subsequent read may see a later
value. Preserve raw server time without inventing a conversion.
[X11 event layouts and timestamp definition](https://xorg.freedesktop.org/archive/X11R7.6/doc/xproto/x11protocol.html),
[PropertyNotify structure](https://xorg.freedesktop.org/archive/X11R6.8.1/doc/XPropertyEvent.3.html).

Bracket **each** synchronous query with monotonic `begin_ns`/`end_ns`, including
errors: client attributes/map state, tree/ancestor geometry, root translation,
selected properties and input focus. A group of these queries is not atomic;
do not infer that all returned fields coexisted. Recheck identity/parent when a
transition occurs and label disagreements rather than combining them into a
single supposedly native instant. No server grab is proposed to close this gap.

Compare with existing Vulkan logs only after confirming the same boot and time
namespace/offset. Linux CLOCK_MONOTONIC is shared within that domain; time
namespaces can change its origin. Preserve original absolute stamps and derive
relative times from one documented reference.
[Linux clock semantics](https://man7.org/linux/man-pages/man3/clock_gettime.3.html),
[time namespaces](https://man7.org/linux/man-pages/man7/time_namespaces.7.html).

In the reviewed [Vulkan layer](../../experiments/sdl_trace/vulkan_layer.c),
`begin_ns` precedes dispatch and `mono_ns` is recorded after dispatch and after
acquiring `log_lock`. Thus `[begin_ns, mono_ns]` is an enlarged call interval;
`mono_ns` is not an exact return timestamp. An X11 query/event near or within
that interval does not establish geometry **at** the Vulkan callback.

## WM, Vulkan and causal interpretation

Observe `_NET_ACTIVE_WINDOW`, client lists, `_NET_SUPPORTING_WM_CHECK`, supported
atoms and workarea as root context. Validate the WM-check window's self-reference
and read its WM name. Active-window changes are WM-maintained state, not a full
user-action history. On the target, read `_NET_WM_STATE` and `_NET_FRAME_EXTENTS`;
the latter describes WM-added left/right/top/bottom borders. Neither property
proves that matching geometry or compositor presentation has already settled.
[EWMH root properties](https://specifications.freedesktop.org/wm/latest/ar01s03.html),
[EWMH application properties](https://specifications.freedesktop.org/wm/latest/ar01s05.html).

Keep `FocusIn/FocusOut` mode/detail and `XGetInputFocus` snapshots separately from
the WM's active-window property. Grabs and ancestor/descendant focus transitions
can generate focus events; these do not identify a specific Alt-Tab or mouse
action. [Focus event semantics](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XFocusChangeEvent.3.html),
[XGetInputFocus](https://xorg.freedesktop.org/releases/X11R6.9.0/doc/html/XGetInputFocus.3.html).

`VkSurfaceCapabilitiesKHR.currentExtent` describes the surface's current extent,
with `(UINT32_MAX, UINT32_MAX)` indicating an extent determined by the swapchain.
Log that value with min/max extents, the requested creation extent and old/new
swapchain identity. Its definition provides no atomic X11 snapshot or assurance
that separately observed WM/frame state matches the query instant.
[Official Vulkan capabilities reference](https://docs.vulkan.org/refpages/latest/refpages/source/VkSurfaceCapabilitiesKHR.html).

The admissible result is a timeline of **observed** native state, WSI call
intervals and outcomes, with explicit missing coverage. An event received before
a WSI call may establish that transition's prior occurrence; receipt after the
call does not establish that the transition happened later. Temporal association
alone does not attribute the retained 1403 extent to WM, SDL, driver or game.
If early coverage is missing or intervals overlap, the first divergence remains
unresolved. A 37-pixel frame is a comparison datum, not a causal finding or a
measured click displacement.

Before another game opening, calibrate delayed class/PID properties, resize
before binding, reparenting, synthetic ConfigureNotify, rapid destruction,
ambiguous/pre-existing identity, buffer overflow and collector deadline in an
owned fixture. This note claims none of those tests passed.
