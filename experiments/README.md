# Recovery experiments

## SDL event-delivery investigation

The separate [temporary SDL probe](sdl_trace/README.md) traces selected window
events at an event watch and at the app's event-consumer return. Its calibration
and three valid instrumented game captures are recorded in the
[delivery investigation](../docs/research/2026-12-09-sdl-event-delivery.md).
It performs no fullscreen correction and is not the normal Steam launcher.

## Single startup-cycle trial

`startup_cycle.py` is a throwaway experiment requested on 2026-12-08. With Dota
closed, run it in the desktop session, then launch Dota normally from Steam:

```sh
python3 experiments/startup_cycle.py
```

It waits up to 90 seconds for a newly started Dota process and its first stable,
active fullscreen window, then requests one fullscreen cycle, including during
loading. It uses a separate startup scope and the existing snapshot/recovery
checks, never declares home or a pre-existing defect, and never retries a cycle.
For standalone trials, set the Steam wrapper to `--diagnose-only` to avoid
arming a second correction helper. The normal launcher now performs the same
startup cycle automatically. Inspect the printed private report
and manually verify image and clicks at home without Apply. A healthy outcome
alone cannot establish that the cycle prevented a defect.

For an explicit trial without `-novid`, remove that argument in Steam while
preserving the other options, then arm with `--require-no-novid`. This checks
the actual Dota process arguments and refuses before a cycle if `-novid` is
still present. Its absence does not itself prove that the intro played fully.

The separate [Rich Presence probe](../docs/research/2026-12-07-local-readiness-probes.md)
investigates read access to the current account's Steam state. It performs no
window correction and has not established an automatic home-screen signal.

Discardable prototype with [documented architecture](../docs/public/ARCHITECTURE.md).
A healthy control and the first defective-launch pilot passed: the user
confirmed normal image/clicks without Apply, alongside verified technical
recovery. One positive attempt does not establish an effectiveness rate.
Evidence: EV-32–EV-35 in the private local `docs/DISCOVERY.md` investigation.

## Validate an owned window

With Dota 2 closed, run from the project root:

```sh
python3 experiments/fullscreen_cycle.py --self-test
```

Requires Python 3, libX11, and access to an X11/XWayland session whose WM
advertises the required EWMH capabilities. No dependencies are installed.
A temporary owned fullscreen window tests normal recovery, controlled failure,
SIGINT, a timeout with the request suppressed, and WM reparenting. The last case
changes a decoration hint only on the owned window after returning fullscreen;
it is never injected into Dota. The fixture is destroyed and desktop/focus are
checked at completion.

The owned window must match the prototype's fixed class, process PID/start,
and snapshot token. Self-test refuses if Dota is found in the visible process
namespace. Each transition defaults to three seconds; `--timeout` accepts
0.2–10 seconds. Sending EWMH is not sufficient: effective state must be observed.

## Prepare and validate healthy Dota

This checks external recovery on an already healthy instance. Home and health
are human declarations; the tool cannot detect matchmaking, a match, the band,
or click alignment.

1. Start normally and stay on home outside matchmaking and matches, with normal
   image/clicks. If defective, first establish a healthy reference through the
   known manual Apply operation and record that separately. During the external
   control, do not press Apply or change video options.
2. Inspect the unique target:

   ```sh
   python3 experiments/fullscreen_cycle.py --inspect-dota
   ```

3. After reviewing the target, explicitly request one healthy validation:

   ```sh
   python3 experiments/fullscreen_cycle.py --validate-dota --confirm-home --confirm-healthy
   ```

4. On the waiting-for-focus event, return manually to Dota and keep it focused
   until completion. Default wait is 30 seconds; `--wait-focus` accepts 1–60.
   The script does not activate the game to start the attempt. An inactive,
   hidden, or non-fullscreen target is not eligible.
5. The script saves a snapshot, requests fullscreen removal and return, then
   checks geometry, frame, states, parent/management, workspace, and focus. It
   does not close the game. Server timestamps use an owned invisible window,
   without adding properties to Dota.
6. Check the image and open/close settings with the mouse to verify clicks.
   Record human results separately. Read-only video-file comparisons may also
   record changes persisted by the game without rewriting those files.

Both confirmation flags are required before opening the control connection.
Target discovery checks the X11 client list, class, PID, process start, and
`dota2` name. Zero or multiple targets are refused. Identity is checked before
requests. There is no arbitrary-window selector, automatic health detector,
or automatic retry.

Healthy reports retain `game_correction=not_tested` and `pilot_admitted=false`;
human confirmation is pending even when attributes recover. Admission requires
review under PRD 6.5. A remaining violation or failure stops validation, with no
automatic fallback.

## First manual defective-launch pilot

EV-33 satisfied candidate entry criteria under the EV-32 recovery definition.
This permits local efficacy investigation, without proving general stability,
performance, or latency. Each explicit invocation requests one attempt.

1. Start normally. If the band appears, remain on home outside matchmaking and
   matches without Apply or video changes. Inspect identity/state and read the
   video configuration reference.
2. For internal comparison, record the original console preference and enable
   the console temporarily if needed. Run `sys_info` and record **only `Vid:`**.
   Close the console and confirm that the band remains. This query does not
   correct the game or authorize the cycle.
3. With home and defect confirmed, request one attempt:

   ```sh
   python3 experiments/fullscreen_cycle.py --pilot-dota --confirm-home --confirm-defect
   ```

4. Return manually to Dota and keep focus. The same bounded cycle, initial
   snapshot, and recovery checks are used. The script neither repeats nor uses
   Apply.
5. Without Apply, verify image/clicks and record `Vid:` again. Confirm both band
   disappearance and alignment with visible buttons. Internal dimensions or
   technical validation alone do not establish correction. Preserve failures
   and inconclusive outcomes; another attempt needs another invocation.
6. Restore the original console preference and exit normally after collecting
   evidence. Read-only checks can verify game-persisted effects. If recovery
   fails, keep the game open to review the report before further changes.

`--confirm-defect` and `--confirm-healthy` are mutually exclusive. Missing pilot
confirmations are refused before X11. Pilot identity, snapshots, and reports use
`dota_manual_pilot`; `game_correction=pending_human_confirmation` remains until
a separate human record is made. `validation_passed` covers only technical
transition/recovery. Pilot execution errors are inconclusive. Fault injection
is never enabled for Dota.

## Results and recovery

Output is JSON and separates technical validation, attribute recovery, and
correction outcome. Self-test also reports fixture cleanup and desktop/focus.
Exit 0 indicates technical success or completed inspection/restoration; 1 means
validation failed; 2 means refusal or execution error. See `--help`.

New snapshots use schema 2. Root-relative geometry, border, frame extents,
states, workspace, `WM_STATE`, and focus must meet their original values. Parent
identity remains recorded. A change to the root is accepted only while the
same WM manages the same visible client, without `override_redirect`, on the
same root and `_NET_SUPPORTING_WM_CHECK`. Any other parent or violation fails
validation. The script does not recreate a destroyed WM frame.

`remaining_differences` retains raw changes, including parent;
`unrestored_attributes` contains recovery violations; `parent_id_preserved`
reports numerical equality. On failed recovery, a final reading is retained
where possible and cannot turn a timeout into success. Schema 1 snapshots keep
the strict original-parent rule. Original failed reports are not reclassified.

Snapshots and reports are under the printed `/tmp/ldf-recovery-poc-*` directory:
0700 directories and 0600 files, only target/focus metadata, no screenshots or
raw game logs, and no automatic export.

To request restoration of the same surviving target:

```sh
python3 experiments/fullscreen_cycle.py --restore /path/to/snapshot.json
```

Identity and original scope are validated. Closed, replaced, or incompatible
targets are refused. Destroyed fixtures cannot be restored into another window.
Healthy validation does not destroy Dota. Refused/incomplete recovery remains
a failure, without alternative correction methods.

The current positive defective-launch result lacks an internal `Vid:` comparison
in that run. It does not establish efficacy rates or absence of performance,
latency, or stability regressions.
