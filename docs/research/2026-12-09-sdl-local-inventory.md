# SDL investigation: local baseline

Date: 2026-12-09, America/Sao_Paulo. Status: initial investigation; root cause
unresolved. Historical published trial counts are unchanged. Subsequent live
observations are recorded separately in the [live divergence capture](2026-12-09-sdl-live-size-divergence.md).

## What was measured

The installed native game includes its own SDL library at
`game/bin/linuxsteamrt64/libSDL3.so.0`. A separate Python process loaded this
exact absolute file with `ctypes.CDLL` and called only `SDL_GetVersion()` and
`SDL_GetRevision()` during inventory, without initializing video.

| Property | Measured value |
| --- | --- |
| Library version return | `3005000`, decoded as **3.5.0** |
| Revision string | `SDL-3.5.0-HEAD-HASH-NOTFOUND` |
| File length | 3,292,736 bytes |
| SHA-256 | `089fc104ca00863107be1f97a26781b8d80ec5c64c63aa0772b569b91d29c2fd` |
| ELF build ID | `3dda44c6fcbf09c6d3824a2238c17d5eba885d27` |
| Installed Fedora SDL3 RPM | `3.4.20-1.fc45`, x86_64 and i686 |
| Current Steam Dota build ID | `27245893` |

`SDL_GetVersion` reports the library linked to its caller and is documented as
safe before initialization. Calling it in this helper establishes the version
of the selected disk file, **not the library currently loaded by another
process**. [Official API documentation][version]. The missing revision hash
does not identify an upstream commit or prove equality with public SDL source.

The library's length and SHA-256 match the installed file recorded with the
historical defective launch in [EV-30](../DISCOVERY.md#ev-30--abertura-defeituosa-monitorada-com-retorno-externo-a-1440).
The current game build differs from EV-30's `27192093`; unchanged SDL bytes do
not imply an unchanged game or identical launch behavior.

## Backend and live-process access

The installed Valve `game/dota.sh` sets `SDL_VIDEO_DRIVER=x11` if that variable
is empty. Its comment describes a reverted attempt to default to Wayland.
This establishes the launcher's default, not an observation of a newly started
game's initialized driver. User settings can override that default.

The initial sandboxed inspection could not connect to X11 or see the desktop
process namespace. Repeating read-only inspection with host access found
`gnome-shell`, `Xwayland`, and Steam, but no `dota2` process. The command

```sh
python3 experiments/fullscreen_cycle.py --inspect-dota
```

returned exit code 2 and `Exactly one verified Dota 2 window is required; found
0`. At that initial inspection, no current game library mapping, game backend,
or defective launch had been measured. Later live observations are documented
in the linked capture. An initialized driver's name can be queried by
`SDL_GetCurrentVideoDriver` **inside its own SDL context**; initializing a
second helper cannot reveal Dota's driver. [Official API documentation][driver].

The host package inventory still reports GNOME Shell/Mutter `51.1-1.fc45` and
XWayland `24.1.15-1.fc45`. These are package versions, not a new per-game trace.

## Measurement calibration

A second, separate helper loaded the same bundled SDL with process-local
`SDL_VIDEO_DRIVER=dummy` and `SDL_EVENT_LOGGING=1`. It created an owned window
at 3440 x 1403, polled events, resized it to 3440 x 1440, and polled again.
Assertions checked initialization, the `dummy` backend, successful API calls,
both logical and pixel dimensions, and a final pixel-size event of 1440.
The window was destroyed and SDL shut down in `finally`.

| Stage | `SDL_GetWindowSize` | `SDL_GetWindowSizeInPixels` |
| --- | --- | --- |
| Created | 3440 x 1403 | 3440 x 1403 |
| Resized | 3440 x 1440 | 3440 x 1440 |

The calibrated logger emitted `SDL EVENT:` lines containing
`SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED` at 1403, followed by
`SDL_EVENT_WINDOW_RESIZED` and `SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED` at 1440.
The helper completed with exit code 0 and `real_dota_reproduction=false`.

This validates that the installed library's APIs and event-description output
are usable for instrumentation. The dummy backend bypasses X11, XWayland,
Mutter, Vulkan presentation, and Dota; this is **not a reproduction or a fix**.
The pixel-size getter describes the window client area, not Dota's render
target. [Official API documentation][pixels].

Built-in event logging is not restricted to window events: level 1 can include
keyboard and text events. A future collector must retain only selected window
metadata. The application can redirect SDL logs, and the exact event description
format is not a stable parsing contract. Therefore a missing log line is not
proof of a missing SDL event. [Logging hint][logging], [log callback][log-output],
[event description][description].

## Next discriminating capture

The existing evidence already shows external 1440 -> 1403 -> 1440 transitions
in both healthy and defective launches. In EV-30 the defective game continued
to report `render at 3440 x 1403` despite external 3440 x 1440 geometry.
The transition alone does not distinguish success from failure.

The next useful observation is one controlled launch with the startup cycle
disabled using the existing `--diagnose-only` option, preserving other launch
arguments. Collect, for the same game process and build:

1. The SDL library mapping and its accessible file identity, with a hash only
   when the same mapped file can be established.
2. External X11 geometry and the SDL resize/pixel-size event sequence, keeping
   their distinct observation points explicit.
3. The user's band/click classification and only the `Vid:` line from
   `sys_info`, before Apply or an external cycle.

An SDL queue-add trace would narrow the boundary but would not establish that
Dota dequeued or applied an event. Compare a healthy and defective launch on
the same game build before assigning a component or testing a source patch.
At the end of the initial inventory Dota was closed. The subsequent live
capture reproduced the reported mismatch and measured SDL's cached dimensions;
startup queue delivery and consumer handling remain unobserved.

No game/Steam settings, installed libraries, or product source were modified.
The installed library was not replaced with the Fedora SDL package.

[version]: https://wiki.libsdl.org/SDL3/SDL_GetVersion
[driver]: https://wiki.libsdl.org/SDL3/SDL_GetCurrentVideoDriver
[pixels]: https://wiki.libsdl.org/SDL3/SDL_GetWindowSizeInPixels
[logging]: https://wiki.libsdl.org/SDL3/SDL_HINT_EVENT_LOGGING
[log-output]: https://wiki.libsdl.org/SDL3/SDL_SetLogOutputFunction
[description]: https://wiki.libsdl.org/SDL3/SDL_GetEventDescription
