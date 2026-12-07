# Dota 2 home signal for an external window correction

Date: 2026-12-07. Target: native Linux Dota 2, launched normally through Steam. This was documentary research. No game was launched, no game or Steam configuration was changed, and no automation was implemented during this investigation.

## Actionable conclusion

**The primary sources reviewed do not establish an external signal that simultaneously proves a ready home screen, no matchmaking queue, and no match or reconnectable session. There is insufficient evidence to remove the current experiment's human confirmation.** This is a conclusion about the available evidence, not a claim that such a signal necessarily does not exist in the client.

The useful next step is an observation-only capture of the current native Linux client, with no window actions, seeking a positive emission that distinguishes every prohibited state. GSI is a candidate telemetry transport; this investigation did not establish it as a sufficient home detector. Rich Presence is an auxiliary research candidate without a documented Dota-specific freshness or queue-exclusion guarantee.

Home eligibility and visual defect detection are separate questions. The requested startup flow can be evaluated as one preventive cycle per launch, including healthy launches, after home eligibility is established. That flow must use its own startup scope rather than falsely supplying the manual pilot's defect declaration. If the product instead retains the earlier act-only-on-confirmed-defect policy, a separate defect detector is necessary. This investigation does not impose that additional detector on the requested always-run startup flow; healthy-launch recovery and regression validation are still required.

## Evidence standard

- **Documented:** behavior explicitly described by the primary source, within that source's scope.
- **Inference/proposal:** a logical consequence or design requirement proposed in this report, not a Valve promise.
- **Unvalidated:** a hypothesis about the current Linux client's actual emissions or behavior that requires local observation.

The search covered Valve material about GSI, dashboard state, matchmaking, Rich Presence, and Game Coordinator. Third-party libraries, user comments, and repositories of extracted files were not used to prove what the game emits. In particular, a parser containing `activity = menu`, an event named `MenuEntered`, or a default `INIT` value establishes that parser's behavior unless the originating game payload and its semantics have also been verified.

## What primary sources establish

| Channel | Documented behavior | Limit for this decision |
| --- | --- | --- |
| Dota GSI | Valve's 2022-03-11 announcement requires `-gamestateintegration` and warns of possible per-frame cost. [Valve announcement](https://steamcommunity.com/games/dota2/announcements/detail/4491783379124370819), [official text feed](https://store.steampowered.com/news/posts/?appids=570&enddate=1656109094) | It does not define the schema, dashboard emissions, queue state, reconnection behavior, or process identity. |
| Rich Presence | The game publishes key/value pairs. An unset key reads as empty. A rate-limited request can invoke a callback without fetching new data. The callback identifies an account and App ID. [ISteamFriends](https://partner.steamgames.com/doc/api/ISteamFriends#RequestFriendRichPresence) | A recent callback does not prove a new sample. The document defines neither Dota's home/queue semantics nor a binding to the observed PID. |
| Rich Presence grouping | Valve describes Dota's grouping as its party rather than the team formed by matchmaking, and provides a Rich Presence testing page. [Enhanced Rich Presence](https://partner.steamgames.com/doc/features/enhancedrichpresence) | Group size or missing grouping cannot establish that matchmaking is inactive. The testing page is an observation aid, not a certified gate. |
| Game Coordinator | The public interface documents message submission, availability, retrieval, and temporary communication failures. [ISteamGameCoordinator](https://partner.steamgames.com/doc/api/ISteamGameCoordinator) | It does not specify an external Dota protocol declaring home without queue, or a passive mirror of the running game's session. |
| Steam Timeline | This interface lets games annotate recordings. Its `Menus` enum includes the main menu **or a pause menu**, and developers may map values to their own game. [ISteamTimeline](https://partner.steamgames.com/doc/api/ISteamTimeline#ETimelineGameMode) | The enum name does not exclude a match. The page does not specify an external getter for Dota's current state. |

Steamworks initialization requires App ID and user context; it is not an arbitrary process inspection API. Its restart function may launch the game through Steam. Therefore, **a small Steamworks helper must not be assumed to be an already validated passive probe**, and an observation experiment should not call relaunch functions. [Steamworks initialization and restart](https://partner.steamgames.com/doc/api/steam_api#SteamAPI_Init).

### GSI-specific gaps

**Documented in this investigation:** Dota has this integration and requires the launch option, as stated in the announcement above.

**Unvalidated:** the installed Linux build's actual schema; emissions before entering a match; the existence and meaning of `player.activity`; values during searching, acceptance, loading, and reconnection; behavior after leaving a demo or replay; heartbeat outside a session; the meaning and progression of `provider.timestamp`; and fields that unambiguously identify this process execution.

The familiar Valve Developer Community GSI page concerns Counter-Strike and could not be retrieved through the research browser in this session. It **was not used as a Dota contract**. Similar option or structure names do not transfer guarantees between games. [Counter-Strike VDC reference](https://developer.valvesoftware.com/wiki/Counter-Strike:_Global_Offensive_Game_State_Integration).

Consequently, this investigation does not establish that Dota GSI always emits `menu` on the dashboard, guarantees a home-screen heartbeat, or lacks a queue field. Each assertion requires evidence from the current client and its actual schema, not only a library's types or documentation.

## Check 1 — home outside queue and match

This table defines the desired decision. It does not describe an already available project capability.

| Observed condition | Decision | Reason |
| --- | --- | --- |
| A positive, current, validated ready-home state with matchmaking explicitly inactive and no active/reconnectable session, bound to the target execution | Candidate eligibility for the requested single startup cycle | The only proposed case meeting the full timing requirement; healthy-launch behavior also needs validation. |
| `activity = menu` without validated queue/reconnection semantics | Do not act | The visible UI may not describe the underlying session. This is a hypothesis to test. |
| Missing, empty, or removed `map` | Do not act | Missing data does not demonstrate dashboard state. |
| `DOTA_GAMERULES_STATE_INIT` | Do not act | No primary evidence reviewed equates this rules-initialization value with home outside queue. |
| A recent heartbeat/payload without the complete positive state | Do not act | Channel activity does not supply the missing semantics. |
| Timeout, no payload, or interrupted telemetry | Do not act | Treat as unknown; silence must never grant permission. |
| Searching, acceptance/ready check, connecting/loading, active session, or reconnect available | Do not act | These remain prohibited even when the dashboard is visible. |
| Hero demo, bots, lobby, spectator, replay, or post-game still associated with a session | Do not act | Outside the intended clean home state; include in negative validation. |
| Old data, mismatched account/build, recreated window, or changed PID/start ticks | Invalidate evidence and do not act | Never reuse permission from another execution or identity. |
| Only a `dota2` process, matching `WM_CLASS`, title, or geometry | Do not act automatically | These identify a target/window, not matchmaking state. |

For this objective, the proposed meaning of home is: initialized dashboard, no search, no pending acceptance, no lobby/session transition, no local or remote match, no spectator/replay/demo, and no session recoverable by reconnecting. Dashboard visibility alone is insufficient.

### Freshness, identity, and startup

The following are **proposed design requirements**, not demonstrated GSI properties:

1. Start every execution in `UNKNOWN`; never restore `SAFE` from disk. Startup may lack Steam/coordinator data or recover an earlier match.
2. Measure receive age using a local monotonic clock. If the producer includes a timestamp, validate its progression under delay and clock changes. It does not replace receive time.
3. Bind observations to the same account, build, and process execution that owns the window identified by PID/start ticks. App ID, Steam ID, or an integration token alone does not establish that process binding. A binding method still needs validation.
4. Preserve raw payloads. Distinguish absent fields, `false`, empty strings, unknown enums, and values synthesized by a parser. Never replace missing data with permissive defaults.
5. Expire `SAFE` on stale data, a restarted producer, contradictory signals, window changes, or unknown state. Timeout may revoke permission; it must never grant it.
6. Require consecutive positive samples and revalidate immediately before acting. Sample counts and maximum ages should follow measurements. Waiting a fixed number of seconds after Steam launches is not proof of home.
7. Record the attempt against PID/start ticks before the first window mutation, and do not automatically repeat the sequence during that execution, including after partial failure. This provides one attempt per execution; it does not prove that the correction works.

There is also a concurrency limit: **an asynchronous observer cannot prevent the user or party leader from entering matchmaking after the last sample and before the window action**. Short heartbeats, stabilization, and revalidation reduce that interval without providing atomic proof. If never acting while queued is an absolute requirement, a signal without coordination with the game is insufficient. This is an inference about the design, independent of telemetry transport.

## Check 2 — healthy launches and defect detection

None of the game-state sources above documents this machine's presentation defect. Being at home does not distinguish a healthy launch from a defective one.

For the requested preventive startup cycle, record healthy and defective launches separately and verify that the healthy case remains healthy. Do not label every startup as defective or reuse `--confirm-defect` automatically. A separate startup mode would be needed before integrating this behavior.

If an act-only-when-defective policy is chosen, its detector must be validated against labeled local captures and return `DEFECT`, `HEALTHY`, or `UNKNOWN`; only `DEFECT` would qualify under that policy. Process identity, title, requested fullscreen state, and geometric dimensions do not by themselves demonstrate that the game content is presented correctly.

Validation needs healthy and defective launches under the same configuration, plus splash screens, transient black frames, lost focus, hidden/minimized windows, and different resolutions. Without a stable defect signature, an act-only-when-needed policy remains unvalidated; that does not by itself rule out the requested preventive startup approach.

## Local validation required before automation

Local inspection reported an installation under `steamapps/common/dota 2 beta` and no GSI configuration found by a filename search under `cfg/`. A targeted static inspection found `cfg/gamestate_integration/` and `cfg/gamestate_integration/gamestate_integration_*.cfg` in `libclient.so`, without a dashboard/queue GSI signal in that search; `libengine2.so` had no matches for those terms. These are received observations, not independently repeated by this researcher. They support configuration-path discovery, not absence of GSI support or proof of any emitted schema/state.

Proposed subsequent observation-only procedure, without window correction:

1. Record build, existing launch options, process/window identity, and initial state while preserving current configuration. Static strings can identify candidates but do not prove when or whether they are emitted.
2. Observe existing sources first. If GSI must be enabled, make its configuration and launch option an explicit experiment step; this research did not install either. Measure frame-time impact because Valve warns about per-frame cost.
3. Collect raw payloads/events with monotonic receive times and synchronized visual captures. Do not treat a library's derived state as ground truth.
4. Manually label the **validation capture**, without requiring confirmation in the intended future flow: normal startup; idle home; party without queue; solo and party-leader searches; cancellation; found-match/acceptance; loading; match; dashboard opened during a match; disconnection with reconnect available; restart with a recoverable match; post-game; demo; bots; spectator/replay; Steam/coordinator offline and reconnecting.
5. Test computer suspend/resume, receiver loss, failed HTTP responses, delayed/repeated data, receiver restarts, and Dota restarts. None may yield a false `SAFE`.
6. Build a field/state/transition table. Promote a candidate only if prohibited states are positively distinguishable. If home and queue produce the same observation, reject it as the gate even if it works for most launches.
7. Validate healthy and defective launches separately. For preventive startup, compare timing-gate decisions with labels in observation mode before enabling the cycle. If choosing act-only-when-defective behavior, validate its detector separately and then combine both criteria.

Useful stopping criterion: if a capture yields only “no match is visible” or “the last information says menu,” the state remains `UNKNOWN`. The current manual experiment retains its explicit confirmations while the startup eligibility gate and observation-to-action behavior remain unvalidated.

## Primary references

- [Valve — Dota 2 Update, 2022-03-11](https://steamcommunity.com/games/dota2/announcements/detail/4491783379124370819); [official feed with accessible text](https://store.steampowered.com/news/posts/?appids=570&enddate=1656109094).
- [Valve Steamworks — ISteamFriends](https://partner.steamgames.com/doc/api/ISteamFriends).
- [Valve Steamworks — Enhanced Rich Presence](https://partner.steamgames.com/doc/features/enhancedrichpresence).
- [Valve Steamworks — ISteamGameCoordinator](https://partner.steamgames.com/doc/api/ISteamGameCoordinator).
- [Valve Steamworks — steam_api.h](https://partner.steamgames.com/doc/api/steam_api).
- [Valve Steamworks — ISteamTimeline](https://partner.steamgames.com/doc/api/ISteamTimeline).

Links were consulted on 2026-12-07. Conclusions about the current native Linux client's specific emissions remain limited by the lack of local runtime capture in this phase.
