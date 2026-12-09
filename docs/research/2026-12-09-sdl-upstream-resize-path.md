# SDL3 X11 resize path and the next boundary measurement

Date: 2026-12-09. Scope: official SDL documentation, upstream source, and
maintainer-confirmed upstream reports. This is a documentary investigation;
it does not identify the component responsible for Dota's startup failure.
No game instrumentation or SDL replacement was performed for this note.

## Finding and evidence limits

The useful distinction is **X11 geometry → SDL state → queued events → events
received by Dota → render/input state**. Current observations reach the first
and last stages; they do not measure the intermediate stages. A repeated
fullscreen cycle can refresh several of them, so its success does not locate
the fault.

Local evidence supplied to this research: healthy and defective launches both
showed actual X11 geometry `3440×1440 → 3440×1403 → 3440×1440`. In a defective
launch Dota's `sys_info` retained render height `1403` while display height was
`1440`; healthy output reported `1440`. These are historical observations,
not new captures in this note. The repeated geometry sequence alone does not
distinguish the outcomes or establish whether the final resize reached Dota.

The inspected bundled file is 3,292,736 bytes, SHA-256
`089fc104ca00863107be1f97a26781b8d80ec5c64c63aa0772b569b91d29c2fd`.
An offline call reported version `3005000` (`3.5.0`) and revision
`SDL-3.5.0-HEAD-HASH-NOTFOUND`. Its exact commit and vendor patches remain
unknown. `SDL_GetVersion()` describes the library actually linked to the
calling process, while the revision string is only a debugging identifier.
An offline helper does not prove which file a future Dota process loads.
[SDL_GetVersion](https://wiki.libsdl.org/SDL3/SDL_GetVersion),
[SDL_GetRevision](https://wiki.libsdl.org/SDL3/SDL_GetRevision).

**Source qualification:** the source links below use upstream `main`, a moving
reference inspected on this date. They describe the retrieved upstream code,
not a demonstrated source match for the bundled library. Browser retrievals
can reflect different upstream snapshots; function names, rather than
unverified line-number permalinks, identify the relevant sections.

## Check 1 — ConfigureNotify, cached size, and coalescing

In upstream `SDL_x11events.c`, `ConfigureNotify` reaches
`X11_EmitConfigureNotifyEvents()`, which passes its width/height to
`SDL_SendWindowEvent(... SDL_EVENT_WINDOW_RESIZED ...)` unless internal
size/move suppression is active. During fullscreen/maximized state changes,
SDL can defer the configure event until the corresponding property event;
the code explicitly accommodates differing window-manager ordering. Therefore
recording configure **and** `_NET_WM_STATE` ordering matters.
[SDL X11 event source](https://raw.githubusercontent.com/libsdl-org/SDL/main/src/video/x11/SDL_x11events.c).

`SDL_SendWindowEvent()` updates `window->w/h` before posting a changed-size
event. Equal-size resize requests are deduplicated but still check pixel size;
pixel events are deduplicated against `last_pixel_w/h`. Before posting resize
or pixel-size events, it removes queued events with the same type and window
ID. After posting a resize it invokes `SDL_OnWindowResized()`.
Consequently a watcher can see intermediate sizes that a later queue consumer
does not see. Coalescing retains the newest posted event of each type; it is
not, by itself, evidence of a lost final resize.
[SDL window-event source](https://raw.githubusercontent.com/libsdl-org/SDL/main/src/events/SDL_windowevents.c).

`SDL_OnWindowResized()` calls `SDL_CheckWindowPixelSizeChanged()`, which obtains
the pixel size and sends `SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED`.
`SDL_GetWindowSize()` returns cached `window->w/h`; it does not query X11.
The generic pixel-size getter uses a driver callback when installed, otherwise
the cached window size multiplied by display-mode pixel density. Thus a pixel
getter is not automatically an independent server-geometry or Vulkan-swapchain
measurement.
[SDL video source](https://raw.githubusercontent.com/libsdl-org/SDL/main/src/video/SDL_video.c).

## Check 2 — what the public observation APIs establish

| Observation | Establishes | Limit |
| --- | --- | --- |
| `SDL_GetWindowSize` | SDL's client-area size in window coordinates | May differ from pixel size; main thread only. |
| `SDL_GetWindowSizeInPixels` | SDL's client-area size in pixels | Does not expose Dota's internal render target or viewport; main thread only. |
| `SDL_AddEventWatch` | Events reaching the watch path | Callback may run on another thread; does not prove later delivery. Disabled events, events rejected by the application filter, and direct `SDL_PeepEvents` additions are not all visible here. |
| `SDL_PollEvent` result | The event returned to its caller | With a non-null event pointer it removes that event; it may pump native events. Main thread only. |

[Window-size API](https://wiki.libsdl.org/SDL3/SDL_GetWindowSize),
[pixel-size API](https://wiki.libsdl.org/SDL3/SDL_GetWindowSizeInPixels),
[event-watch API](https://wiki.libsdl.org/SDL3/SDL_AddEventWatch),
[poll API](https://wiki.libsdl.org/SDL3/SDL_PollEvent).

Instrumentation should observe the game's existing consumer, preserving its
arguments, return values, and events. An extra polling loop would consume
events intended for the game. A `PollEvent`-only trace can miss consumers using
`SDL_WaitEvent`, `SDL_PeepEvents(... SDL_GETEVENT ...)`, or callback entry points;
first establish the actual path. A separate helper has its own SDL state and
cannot read the game's `SDL_Window` by loading the same library.
[WaitEvent](https://wiki.libsdl.org/SDL3/SDL_WaitEvent),
[PeepEvents](https://wiki.libsdl.org/SDL3/SDL_PeepEvents),
[AppEvent](https://wiki.libsdl.org/SDL3/SDL_AppEvent).

SDL also exposes an X11 event hook before normal processing. It can suppress
or modify events, and the upstream implementation stores one hook. Installing
one blindly could replace application behavior; it is a possible controlled
instrumentation point, not a read-only external monitor.
[X11 hook API](https://wiki.libsdl.org/SDL3/SDL_SetX11EventHook),
[X11 event source](https://raw.githubusercontent.com/libsdl-org/SDL/main/src/video/x11/SDL_x11events.c).

## Check 3 — fullscreen synchronization

`SDL_SetWindowFullscreen()` requests a transition, which can be asynchronous
or denied. Enter/leave events indicate the state change. `SDL_SyncWindow()`
is a bounded barrier for pending window state, not an application-rendering
barrier. Upstream X11 synchronization pumps X11 events while comparing pending
operations and expected geometry; timeout is possible.
[Fullscreen API](https://wiki.libsdl.org/SDL3/SDL_SetWindowFullscreen),
[SyncWindow API](https://wiki.libsdl.org/SDL3/SDL_SyncWindow),
[X11 window source](https://raw.githubusercontent.com/libsdl-org/SDL/main/src/video/x11/SDL_x11window.c).

`SDL_VIDEO_SYNC_WINDOW_OPERATIONS=1` requests a synchronization after window
operations and changes timing, potentially for seconds. It is a later controlled
experiment, not a neutral observation or an established fix. A changed outcome
would support timing sensitivity without uniquely locating the defect.
[Synchronization hint](https://wiki.libsdl.org/SDL3/SDL_HINT_VIDEO_SYNC_WINDOW_OPERATIONS).

## Check 4 — confirmed upstream precedents

- [SDL #5593](https://github.com/libsdl-org/SDL/issues/5593): an SDL2 X11/KDE
  fullscreen transition stopped emitting required size events after internal
  size updates caused filtering. Maintainers confirmed repairs in May 2022.
  This demonstrates a real failure class, not applicability to SDL3/Dota.
- [SDL #12870](https://github.com/libsdl-org/SDL/issues/12870): SDL3/Xfce
  fullscreen event ordering overwrote remembered windowed size. A maintainer
  explained the ordering, and the report closed through #12883 for the
  3.2.12 milestone. This is a different compositor and transition direction.

No reviewed report establishes this exact `1440 → 1403 → 1440` Dota startup
failure. Neither precedent proves that the vendor build contains the old bug,
that a newer host package fixes it, or that SDL is the responsible component.

## Check 5 — built-in event logging

`SDL_EVENT_LOGGING=1` logs most event types; `2` adds noisy motion events.
Level 1 is not a window-only setting.
[Event-logging hint](https://wiki.libsdl.org/SDL3/SDL_HINT_EVENT_LOGGING).

In retrieved upstream `SDL_events.c`, the normal `SDL_PushEvent()` path runs
filters/watchers before `SDL_AddEvent()`. The latter checks queue capacity and
allocates an entry, calls `SDL_LogEvent()`, then copies/links the event into the
queue. Logging is therefore near enqueue, **after filters/watchers and before
copy/link**, not at application dequeue. Later coalescing or flushing can remove
an already logged event. `SDL_LogEvent()` formats the event then calls
`SDL_Log`; its level-1 exclusions do not exclude key/text events.
[SDL event source](https://raw.githubusercontent.com/libsdl-org/SDL/main/src/events/SDL_events.c).

An application can replace SDL's log-output function, so absence from a captured
terminal stream does not establish absence of SDL events. A hidden helper
using the exact bundled library can calibrate its logger, event descriptions,
watcher, and queue behavior; it cannot validate Dota's log routing or handlers.
[Log-output API](https://wiki.libsdl.org/SDL3/SDL_SetLogOutputFunction).

`SDL_GetEventDescription()` is available since 3.4.0; its human-readable format
is explicitly not stable for parsing. A temporary collector should validate
this build's window-event format, retain only allowlisted window fields, and
discard other lines before persistence. Filtering its stream does not control
any log destinations installed inside Dota. Enabling logging also adds work
and can alter a timing-sensitive reproduction.
[Event-description API](https://wiki.libsdl.org/SDL3/SDL_GetEventDescription).

## Check 6 — bundled and host library implications

SDL's own dynamic-API documentation describes games shipping private libraries
whose fixes do not automatically follow the Steam Runtime, and an optional
`SDL3_DYNAMIC_API` override. Therefore host-package updates alone cannot test
this vendor binary. First record the running process's loaded path/build ID
and relevant override environment; no running Dota mapping was available at
the start of this research. A replacement is a separate controlled experiment
that changes the implementation and may require newer API-table entries.
[SDL Dynamic API](https://wiki.libsdl.org/SDL3/README-dynapi).

## Next discriminating measurement

First calibrate the bundled library's built-in logging in an isolated helper.
Then obtain a healthy and a defective startup with the same build and settings,
recording monotonic receipt times and window identity for:

1. Actual X11 geometry and fullscreen/property transitions.
2. Available SDL enqueue logs for `WINDOW_RESIZED`, `WINDOW_PIXEL_SIZE_CHANGED`,
   `WINDOW_ENTER_FULLSCREEN`, and `WINDOW_LEAVE_FULLSCREEN`.
3. When feasible, the game's existing event-consumer returns and main-thread
   window/pixel-size getter results, including before/after its normal pump.
4. Dota's render/display dimensions and visible/input outcome after startup.

This is a proposed experiment, not an implemented collector. Built-in logging
alone can test whether a final `1440` size event reaches the enqueue boundary.
It cannot prove SDL's final cached size, application receipt, or viewport update.

| Correlated result in a defective run | Next boundary to investigate |
| --- | --- |
| X11 is 1440; SDL's sampled cache remains 1403 | Native-event receipt, pumping, suppression, and cache update. |
| SDL cache is 1440; no observable final-size enqueue | Event enable/filter/deduplication and log routing; absence alone is inconclusive. |
| Final 1440 event is logged but never returned to the game | Coalescing, flushing, filters, queue consumption, or incomplete consumer coverage. |
| SDL sizes are 1440 and final event reaches the game; render stays 1403 | Dota/renderer resize handling, viewport/swapchain allocation, and input mapping. |

A missing measurement remains unknown. Do not derive a root cause from one
layer's height merely matching the 37-pixel symptom.
