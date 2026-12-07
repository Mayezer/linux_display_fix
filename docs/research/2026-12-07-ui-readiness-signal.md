# External UI readiness signal after Dota 2 startup

Date: 2026-12-07. Scope: documentary research for native Linux Dota 2 under
GNOME/Wayland, with an X11/XWayland game window. The documentary phase made no
session or configuration changes. Subsequent local capability checks below were
read-only; the user opened and focused Dota. No screenshots were publicly exported
and no production readiness detector was implemented.

## Finding

**No reviewed primary source documents an externally readable Dota signal that
proves the dashboard has finished intro/loading and is safe for correction.**
The next practical candidate is a current image of the target game window with
several dashboard anchors, following a small accessibility-availability check.
This is a proposed empirical detector, not a supported Valve readiness API.
It cannot yet authorize automatic correction or prove input responsiveness.

The intended product remains a bounded startup helper that exits, without a
confirmation on every launch. Unknown state must cause it to exit without acting.
Rendered home, queue/session exclusion, and presentation health are separate tests.

## Evidence already available locally

Only the two healthy continuous startup captures are used here: full intro
(114 samples) and manual skip (113 samples), both without `-novid`.
In the full-intro capture, `#DOTA_RP_INIT` and localized `Menu principal` were
already present while the intro was reported playing and persisted at home.
The message labels are receipt times, not exact visual transition timestamps.
These observations reject that token/text pair as a positive after-intro gate;
they do not measure when the UI became responsive. See the existing
[local observation note](2026-12-07-local-readiness-probes.md).

Previously observed `FINDING_MATCH`, `PLAYING_AS`, and `SPECTATING` changes remain
research candidates for exclusions. Their cache age, transition latency, and
association with the window's process execution remain unvalidated.
GSI has not supplied a validated positive cold-home signal in this project.
These are local evidence limits, not universal claims about either interface.

## Check 1 — official client console and logs

Valve's Reborn tools page describes a developer console that can live outside
the game and a Panorama UI inspection tool. The page describes development and
debugging capabilities; it does not specify an external ready-home event or a
current native Linux log schema. [Valve: Reborn tools](https://www.dota2.com/reborn/part2?l=english).

**Result:** an existing client-owned log is worth inspecting for a candidate,
but no documented marker was established by this research. A string such as
“initialized,” a resource-loaded line, or a startup banner would need continuous
runtime evidence showing that its emission follows the final intro/loading frame.
Its name alone cannot establish this ordering or input readiness.

Proposed discovery is limited to already-existing output attributable to the
current execution. Check file ownership, modification/append behavior, rotation,
and whether bytes arrive live. An old file or buffered output cannot supply
current permission. Do not enable console logging, remote consoles, inspectors,
debug ports, or new launch flags as part of this read-only experiment.

No current-client guarantee was inferred from Source 1 commands, Counter-Strike
documentation, community command lists, extracted strings, or static UI layouts.
The Valve Developer Community Panorama events page could not be retrieved in
this research session and was not used as evidence of an external channel.

## Check 2 — AT-SPI and Panorama accessibility

AT-SPI provides accessible desktop enumeration and object queries for children,
name, role, state, and associated process ID. These support a read-only discovery
of an application's exposed live UI. [GNOME: desktop](https://gnome.pages.gitlab.gnome.org/at-spi2-core/libatspi/func.get_desktop.html),
[GNOME: Accessible](https://gnome.pages.gitlab.gnome.org/at-spi2-core/libatspi/class.Accessible.html).

The state definitions matter: `VISIBLE` and `SHOWING` mean potentially onscreen;
`ENABLED`, `SENSITIVE`, and `BUSY` describe states reported by the provider.
They do not independently establish unobscured pixels or successful interaction.
[GNOME: StateType](https://gnome.pages.gitlab.gnome.org/at-spi2-core/libatspi/enum.StateType.html).

**Unvalidated:** whether this Dota build exposes any Panorama controls through
AT-SPI, whether its tree distinguishes intro from home, and whether transitions
are timely. No reviewed Valve source promises that provider. The existence of
XML/CSS/JavaScript UI resources does not imply an external accessibility tree.

Smallest availability check: query only already-running accessibility services,
with bounded calls and no automatic activation. D-Bus's `NO_AUTO_START` flag
prohibits launching an owner for a destination; AT-SPI also exposes configurable
method-call timeouts. [D-Bus specification](https://dbus.freedesktop.org/doc/dbus-specification.html#message-protocol-header-flags),
[GNOME: timeouts](https://gnome.pages.gitlab.gnome.org/at-spi2-core/libatspi/func.set_timeout.html).
Do not change GNOME settings or load a bridge. If no Dota provider or only a
generic window exists, record “unavailable” and stop this branch. If real controls
exist, collect only allowlisted IDs/roles/states and bind them to the target PID;
do not invoke actions, focus, text editing, scrolling, or keyboard interfaces.

## Check 3 — pixels and positive visual anchors

Xlib's `XGetImage` reads a rectangle from a drawable. A window must be viewable;
obscured regions can be undefined without backing store, and failures are possible.
This defines a capture mechanism, not a game-state interpretation.
[X.Org: XGetImage](https://xorg.freedesktop.org/archive/current/doc/libX11/libX11/libX11.html#XGetImage).

Composite can expose existing redirected window storage through
`NameWindowPixmap`. A named pixmap may retain content after unmap; map/resize
creates new storage requiring a new name. Composite also permits presentation
updates to lag rendering by an unspecified amount. Old pixmap content must not
be treated as a fresh frame. [X.Org: Composite specification](https://xorg.freedesktop.org/archive/current/doc/compositeproto/compositeproto.txt).

**Recommendation:** after discovery, test a small read of the existing Dota
drawable while it is naturally visible. Do not raise, resize, redirect, unredirect,
or grab the window/server. Verify locally that it contains current Dota pixels
under this Vulkan/XWayland/compositor configuration. Unsupported, black, stale,
occluded, or identity-ambiguous capture means `UNKNOWN`; do not silently substitute
a desktop/root-window capture. A portal fallback is a separate product decision:
its screenshot interface is request-based and may require user interaction,
not a guaranteed silent target-window reader. [XDG: Screenshot](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Screenshot.html).

If capture works, use several spatially related, non-personal dashboard anchors
and an explicitly recognized idle play/session-control state. Choose anchors
from locally labeled live frames; no current template is established here.
Avoid avatars, names, chat, party data, rotating promotions, and animated backgrounds.
Use local transient crops or derived scores; export no screenshots or raw pixels.

A lone “Play Dota” label is inadequate: Valve's historical dashboard description
says that button is available throughout the interface and describes navigating
after starting a search. This is evidence against assuming one generic button
means idle home, not a promise about today's layout. [Valve: Reborn dashboard](https://www.dota2.com/reborn/part1?l=english).
Even a correct dashboard image does not prove that clicks work or that a hidden
match/reconnect state is absent. If two prohibited and allowed states have the
same observed anchors, reject that classifier as the complete gate.

## Check 4 — Source 2, Steam, and X11 synchronization

EWMH defines `_NET_WM_PING` as checking X-event processing and
`_NET_WM_SYNC_REQUEST` as coordinating repaint after configuration changes.
Neither describes application UI initialization. [Freedesktop: window protocols](https://specifications.freedesktop.org/wm/latest/ar01s06.html).
X DAMAGE reports drawing-related changed regions, not dashboard semantics.
An intro can also produce frames; drawing activity cannot identify home.
[X.Org: DAMAGE specification](https://xorg.freedesktop.org/archive/current/doc/damageproto/damageproto.txt).

Steam documents Rich Presence as game-controlled display information, including
the `steam_display` localization token. It supplies no Dota-specific after-intro
ordering guarantee on that page. [Valve: Enhanced Rich Presence](https://partner.steamgames.com/doc/features/enhancedrichpresence).
No new positive startup gate follows from window presence, fullscreen, geometry,
event response, frame activity, Steam “running,” or the observed menu text.

## Local capability checks

With Dota open at a user-reported home containing the black band, a bounded
AT-SPI query found six desktop application providers and no direct PID match
for the one Dota process. Queries returned without errors; application names
and other applications' UI text were not collected. This does not rule out a
provider hosted in another process or establish behavior for other builds.
No existing console log was found in the narrow game-directory filename check;
this is not proof that no other client-owned output exists.

A throwaway Xlib probe then read three 1280 × 100 header rectangles from the
identified Dota window while the user gave it focus. The current setup was
3440 × 1440; PID/start identity, window geometry, and visibility/focus were
checked around each read. The private crops showed legible navigation controls
and excluded profile/friend areas. The probe sent zero window-control messages
and closed its connection. This establishes pixel-read feasibility, not a
readiness classifier, capture freshness guarantee, or input responsiveness.
The initial feasibility check did not itself compare intro/loading frames.

## Bounded visual trial

A follow-up uses three small navigation crops and the initial private header
reference. Its experimental metric is intersection over union of bright-pixel
masks, not a readiness probability. No acceptance threshold or production
classifier was established. It reads only the identified foreground Dota window;
unknown geometry, lost focus, and unsupported reads cannot grant eligibility.

Two startup observations were inconclusive: one lacked foreground coverage;
another ended before capture because the instrument refused a transient size.
The guard was corrected to skip uncalibrated sizes within the deadline, with a
small replay check for transient size, lost focus, then eligible geometry/focus.
Those instrument runs do not count as successful detector validation.

One subsequent full-intro observation collected 51 valid foreground frames.
The three anchors had absent or low reference overlap early in the capture,
then exact mask overlap in the final 13 frames. Earlier per-anchor maxima were
below 0.1; final values of 1.0 mean mask coincidence, not 100% detection accuracy.
The user reported home with the black band after holding the game active for
ten seconds and subsequently confirmed the navigation bar appeared after the
intro. The crops were inspected locally; no profile/friend images were taken.

**Observed candidate:** this sequence supports investigating navigation anchors
as an independent rendered-UI feature, including a defective home. It does not
validate ready-home eligibility. Labels are message-receipt times and a
retrospective user statement, not exact per-frame intro-end timestamps. Queue,
match, reconnect, modals, input responsiveness, alternate layouts/languages,
manual skip, `-novid`, and freshness still need validation. A navigation bar can
also appear in other dashboard contexts; these crops cannot be the complete gate.

All visual collectors exited and sent zero window-control messages. Captures,
source of the throwaway instruments, and metadata remain in private local
records. The discarded earlier startup run was not used in this analysis.
The public startup launcher still performs read-only diagnostics only.

### Follow-up with `-novid`

A subsequent startup query verified `-novid` in the actual Dota process and
collected 24 foreground frames. The user reported no black band and normal
clicks. One uncalibrated geometry frame was skipped without ending collection,
and the collector exited with zero window-control messages.

The header labels were visible but shifted relative to the earlier reference;
one fixed crop clipped a label. Maximum raw mask overlap was approximately
0.11–0.13 per anchor, with no exact three-anchor match. Consequently, successful
acquisition does not validate this fixed-coordinate detector with `-novid`.
The two launches differed in presentation outcome as well as launch options;
these observations do not attribute the layout variation to either factor.

Offline translation and a common scale/offset fit improved overlap on the same
frame used for fitting. This is a geometry diagnostic, not held-out validation
or an accepted threshold. One arcade crop also contained background rather than
the label while other anchor crops in that iteration had text. Separate
`XGetImage` calls do not establish atomic, complete-frame acquisition; the cause
of that observation is not established. Improve acquisition consistency and
registration using the saved crops before requesting further startup trials.
Automatic correction remains disabled, and no new source of session exclusions
has been validated.

## Proposed bounded observation and acceptance criteria

This is an experiment recommendation, not implemented automation:

1. Preserve configuration; identify PID/start time and its existing X11 window.
   Try existing AT-SPI discovery once, then target-window capture feasibility.
   Inspect an existing live log only if it is already produced by this execution.
2. Observe normal full-intro and manual-skip launches continuously through home.
   Label validation states independently of candidate output. No correction or
   synthetic input occurs. Per-launch labeling belongs to validation only.
3. Compare both healthy and naturally occurring defective home. A black band or
   shifted layout must not make the detector accept intro/loading or demand a
   healthy presentation before the preventive correction can be considered.
4. Require negative results for intro, black/transitional loading, queue including
   party-led search, acceptance, connection, match, dashboard during a match,
   reconnect, demo, spectator/replay, modal overlay, minimize, and stale frames.
   Validate offline/coordinator transitions and restart with a recoverable match.
5. Fail closed on unsupported capture, missing objects, new/unknown layouts,
   language/scale/build changes, stale observations, or process/window recreation.
   A deadline ends the helper; elapsed time never creates readiness evidence.
6. Promote only a measured composite observation that positively distinguishes
   rendered after-intro home and all prohibited session states. Revalidate just
   before a future action. Independent asynchronous observation cannot make a
   state change and external action atomic; that remaining race needs explicit
   product treatment before claiming “never during queue/match/reconnect.”

The immediate deliverable should be a capability result and a state/observation
table. If accessibility, current pixels, and existing output cannot separate the
required states, report the missing observable and keep automatic correction
disabled. Do not replace the gap with a startup sleep or repeated user approval.
