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

**Result of the closed-game proof:** access to the local SDK works. That run
alone did not demonstrate live-game self-query, home/queue distinctions, or
freshness. The subsequent comparison below tested some of those premises.
The documented getters describe presence for a specified friend; the observed
self-query behavior is installation-specific evidence rather than a broader
API guarantee. Empty values are not a home signal. The helper's reported App ID
identifies its own context, not the game window's PID or execution.

## Live Rich Presence comparison

The user then opened Dota and reported no black band. The actual game arguments
included `-novid` and did not include `-gamestateintegration`. Eight separate
queries collected 24 samples while the user moved through the requested states.
Each query took three samples over approximately two seconds. The original
Dota process remained present across the checks; this is an observation about
process survival, not a proven binding between SDK data and that process.

| User-labeled situation | Observed `status` in all three samples per query |
| --- | --- |
| Initial requested home | `#DOTA_RP_INIT` |
| Searching for a match | `#DOTA_RP_FINDING_MATCH` |
| Home after cancelling search | `#DOTA_RP_INIT` |
| Before the explicit loaded-demo confirmation | `#DOTA_RP_INIT` |
| Loaded local hero demo | `#DOTA_RP_PLAYING_AS` |
| Home after leaving the demo | `#DOTA_RP_INIT` |
| Spectating a match | `#DOTA_RP_SPECTATING` |
| Home after leaving spectator mode | `#DOTA_RP_INIT` |

The first demo-related query preceded the user's later confirmation that the
map had finished loading. It is labeled as a transition and excluded from the
loaded-demo result. It does not establish when loading began or ended. In that
query, `steam_display` was initially empty and then returned the same localized
menu text observed at home. Consequently, the observed `INIT` value is not, by
itself, proof of an initialized, ready home screen.

The localized display text at home was `Menu principal`. Unrecognized display
text in other states was redacted. Spectator-related key names remained present
after the return to home, while `status` changed back to `INIT`. Their values
were never requested. Key presence or key count must not be used as an active
session test.

**Result:** self-query returned distinct status tokens for the user-labeled
home, search, loaded hero demo, and spectator observations in this run. The
search/cancellation and session-exit comparisons also observed changes back to
`INIT`. This supports further investigation of the channel, without validating
an automatic home gate.

All eight queries reported SDK shutdown and worker exit code 0. Their temporary
App ID files were removed, and no probe process remained at the completion
checks. No fullscreen correction, game launch, or status publication was
performed by these probes. Raw filtered reports and user labels remain local;
only this technical summary is public.

The comparison did not test active online play, a found-match acceptance screen,
a reconnectable session, party queue, Steam/coordinator offline behavior, or
cold-start timing with and without `-novid`. It did not measure callback
completion, cache age, transition latency, observation overhead, or observer
influence. Discrete samples after chat messages cannot establish those timing
properties. Home eligibility remains `unknown` in every report.

## Continuous startup observations without `-novid`

The user requested two launches without `-novid`: let the entire intro play,
then skip the video manually. The second launch developed a black band and
blocked interaction, so the user force-stopped Dota and requested a repeat of
the manual-skip condition. All three actual game command lines lacked both
`-novid` and `-gamestateintegration`. Manually skipping the video is a separate
condition from passing `-novid`; these runs did not test the latter.

A separate throwaway collector reused the public probe's SDK bindings and
privacy filter. It waited for a new Dota process before initializing Steamworks,
so it did not register an App ID context while waiting for the user to launch
the game. It then sampled approximately twice per second and polled callbacks
between samples. The wait limit was 180 seconds and the capture limit was 150
seconds. A user home report normally ended collection after five additional
seconds; the blocked run was stopped immediately after its failure report was
recorded. The collector did not launch Dota, publish status, or perform window
actions. Its source and filtered traces are archived privately as an experiment;
the public three-sample probe and startup launcher are unchanged.

| Run | User-reported outcome | Samples | First `INIT` after process detection |
| --- | --- | --- | --- |
| Entire video, no manual skip | Home without a black band. | 114 | Approximately 8.1 s. |
| Manual skip | Black band and blocked interaction; user force-stopped the game. | 200 | Approximately 7.6 s. |
| Manual skip, repeated | Home without a black band or apparent bugs. | 113 | Approximately 7.6 s. |

In the full-video run, `INIT` and localized menu text appeared before the user
reported that the intro was playing and remained present through the later
home report. The video-playing message was recorded approximately 21.6 seconds
after process detection and the home message approximately 52.2 seconds after
detection. These are message-receipt times, not exact visual transition times;
they must not be used to infer a precise intro duration or detection latency.

In the blocked run, `INIT` and menu text were also observed. The attached static
image showed a darkened, partially rendered dashboard; inability to interact
was a user report, not something the static image alone proves. The user
reported that input remained blocked after SDK shutdown and returning focus
with Alt+Tab. A read-only X11 inspection found the same managed fullscreen
window. It did not establish UI responsiveness. No recovery cycle was performed
before the user chose to force-stop the game.

**Result:** reject `#DOTA_RP_INIT`, alone or combined with the observed menu
text, as a positive ready-home gate. These candidate values did not distinguish
intro playback, a blocked dashboard, and healthy home observations. Successful
SDK shutdown or the controller's `home_labeled` result is not proof of a ready
or healthy game UI. Rich Presence remains a candidate source of exclusions for
known non-home states, with freshness and instance association still unverified.

All three SDK workers shut down and exited with code 0; temporary App ID files
were removed and no capture process remained at the final check. The collector's
minimal self-check exercised a fake SDK, cleanup, and no worker initialization
before game detection. It did not establish the effect of a Steamworks observer
on Dota itself. The failed and healthy manual-skip runs do not isolate observer
influence, game/driver behavior, or skip causality, and do not establish a failure
rate. Raw captures, process identifiers, and the provided screenshot are not
published. Automatic correction remains disabled.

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
not connect to Steam. The real closed-game and live-state observations above
exercise the installed SDK separately; they do not establish cross-distribution
compatibility or automatic eligibility.

## Next validation gate

The startup observations above rule out promoting the observed Rich Presence
home token into an automatic readiness decision. The next investigation needs
an independent positive signal that distinguishes a ready dashboard from intro
playback, loading, and blocked interaction. A fixed delay or repeated `INIT`
samples do not supply that distinction.

If another readiness source is found, validate it alongside the exclusion
signals with and without `-novid`, cold and warm client state, offline/reconnect,
and repeated launches. Extend the labeled state coverage to acceptance, active
online play, a dashboard with a recoverable session, and party queue. Keep
observation separate from window correction throughout. Isolate whether the
observer's App ID context changes the behavior being observed.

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
