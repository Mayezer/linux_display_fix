# Local readiness probes: GSI and Steam Rich Presence

Date: 2026-12-07. Follow-up to the [documentary investigation](2026-12-07-dota-home-signal.md).
These observations concern one native Linux installation. Neither channel has
validated an automatic home-screen gate.

## GSI observation

A temporary authenticated localhost receiver collected selected technical
metadata. It never performed a window correction. The user labeled home,
hero-demo, spectator, and return-to-home observations; capture deadlines
interrupted the earlier demo control. Queue and reconnect were not tested.

During the controlled spectator run, 351 game payloads were received. The
observed map states included `DOTA_GAMERULES_STATE_TEAM_SHOWCASE` and
`DOTA_GAMERULES_STATE_GAME_IN_PROGRESS`. No payload arrived during the fresh
home observation before spectating, despite a verified `-gamestateintegration`
flag. After returning from spectating, provider heartbeats continued with the
map absent. No selected root player activity was available.

**Result:** this capture did not provide a positive cold-home signal excluding
queue or reconnect. Missing map data cannot authorize a correction. Two launches
with different intro options do not establish a causal effect of `-novid`.
Only selected metadata was retained; this was not a full-payload archive or a
measurement of performance impact.

The receiver was stopped, its port was confirmed closed, and its dedicated
game configuration was removed. The temporary launch flag was left for the
user to remove in Steam. No GSI configuration or token is distributed here.

## Rich Presence access proof

[`steam_rich_presence.py`](../../experiments/steam_rich_presence.py) runs a
short-lived helper against the installed `libsteam_api.so`. This experiment
initializes a Steamworks application context for App ID 570. Initializing that
context must not be assumed to be invisible to Steam or equivalent to passively
inspecting an existing game process. It does not call publication, relaunch,
game-launch, or window-control functions, enumerate friends, or query another
account. It requests presence only for the ID returned by the current-user
interface, without retaining that ID.

The first real run had Steam open and Dota closed:

| Check | Observation |
| --- | --- |
| SDK initialization | Succeeded; SDK reported App ID 570 and logged-on status. |
| Self presence request | Issued once; no callback completion was recorded. |
| Samples | Three over approximately two seconds; zero keys in each. |
| Outcome | `connected_no_presence`; home eligibility remained `unknown`. |
| Shutdown | SDK shutdown returned; helper exit code was 0. |
| Cleanup | Temporary `steam_appid.txt` removed; no probe process remained. |
| Game | No `dota2` process was present after the proof. |

**Result:** access to the local SDK works. This does not yet demonstrate that
self-query returns Dota's published presence while the game runs, that the
values distinguish home from queue/reconnect, or that they are fresh. The
documented getters describe presence for a specified friend; use with the
current account remains an experimental premise. Empty values are not a home
signal. The helper's reported App ID identifies its own context, not the game
window's PID or execution.

## Probe boundaries and reproduction

From the repository root, with the regular Steam client running:

```sh
python3 experiments/steam_rich_presence.py \
  --library '/absolute/path/to/dota 2 beta/game/bin/linuxsteamrt64/libsteam_api.so'
```

The prototype targets the verified exports `SteamAPI_InitFlat`,
`SteamAPI_SteamFriends_v018`, `SteamAPI_SteamUser_v023`, and
`SteamAPI_SteamUtils_v010` in this installation. It does not bundle Valve's
library or claim compatibility with other SDK versions, operating systems,
Steam Flatpak, or Proton. No game launch-option or persistent configuration
change is required. Do not add it to the startup launcher at this stage.

The worker gets its own temporary working directory and App ID environment;
the caller's environment is unchanged. Its default three samples are separated
by one second, with SDK callback polling between samples. The parent imposes
a ten-second worker deadline; a timeout kills and waits for that worker and
does not claim a graceful SDK shutdown. A failed connection, missing interface,
wrong App ID, missing current account, or unexpected key count cannot grant
home eligibility. Exit 0 means the SDK query completed, including an empty
result; exit 2 means failure or refusal. Neither means a correction occurred.

Reports use a private `/tmp/ldf-steam-presence-*` directory (0700), with JSON
files (0600). Native output is discarded because the SDK can print account
identifiers; core dumps are disabled in the worker. Reports contain key names
and filtered candidates from `steam_display`, `state`, `game_state`,
`gamestatus`, and `status`. Only simple allowlisted state words or token-shaped
values are retained; unrecognized text is redacted. Values of other keys,
including `connect` and party grouping, are never requested. No Steam ID,
profile name, raw SDK output, or SDK binary is included in the report or public
repository. Local evidence copies remain excluded from versioning.

The unit suite covers own-account scope, filtering, empty/invalid data,
initialization refusal, SDK shutdown, child failure, timeout cleanup, and
environment isolation using a fake SDK or an invalid library. These tests do
not connect to Steam. One real closed-game query validates access and cleanup
only; it is not a gameplay or compatibility test.

## Next validation gate

If self-query exposes candidate keys with Dota open, compare manually labeled
home, solo/party queue, cancellation, acceptance, loading, match, spectating,
and reconnect states. Include startup with and without `-novid`, cold and warm
client state, offline/reconnect, and repeated launches. Keep observation separate
from window correction throughout. Check whether initializing the observer's
App ID context itself changes the data being observed.

Reject this candidate as the eligibility gate if prohibited states share the
same observation, if self-query yields no usable data, or if freshness and
association with the launched instance cannot be established. A recent API
return or callback alone does not prove fresh data: requests can be rate-limited
and served from cache. Automatic correction remains disabled pending evidence.

## Primary references

- [Valve: Steamworks initialization, callbacks, and shutdown](https://partner.steamgames.com/doc/api/steam_api).
- [Valve: current-user Steam ID](https://partner.steamgames.com/doc/api/ISteamUser#GetSteamID).
- [Valve: process App ID](https://partner.steamgames.com/doc/api/ISteamUtils#GetAppID).
- [Valve: Rich Presence getters and requests](https://partner.steamgames.com/doc/api/ISteamFriends#RequestFriendRichPresence).

The first investigation contains the GSI references and the broader validation
criteria. Reports here distinguish observed behavior from unvalidated premises.
