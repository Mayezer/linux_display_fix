# P3: prepared native-decision and update-caller observation

Date: 2026-12-11, America/Sao_Paulo. Status: **offline preparation and owned-fixture
calibration completed; no new game observation**. This follows the
[strict native-query calibration](2026-12-11-native-query-calibration.md) and
the [classified P3 pair](2026-12-11-p3-native-timing.md). Selected
[results, code guards and evidence hashes](2026-12-11-native-decision-preparation-results.json)
identify the tested revision. P3 and final attribution remain open.

Subsequent [P3-D live execution](2026-12-11-native-decision-live.md) observed the
local retention branch and validated this profile's context for that case.
Other caller paths remain unobserved in the new live profile. This preparation
record and its fixture limitations are preserved below.

## Question and chosen boundary

The next measurement must distinguish an executed native policy return from
an update entered through native, forced-recreation or public routes. A new
`native_decision` profile reuses `internal_trace.gdb.py`; the default handoff
profile and its worker watchpoint remain separate.

The proposed game capture is **after the unmodified startup interval has been
frozen**, on the already admitted diagnostic process. It attaches without a
startup gate and observes one primary-window native invocation through its
shared epilogue entry, or stops at the deadline/event/read budget. This avoids
leaving a per-frame native breakpoint active for the full startup observation.
Attach, breakpoint stops and setup reads can still change timing; their interval
must be recorded separately. This method cannot reconstruct the initial 1403
transition or turn a debugger run into a natural-startup baseline.

## Pinned sites and interpretation

Renderer and engine files were rehashed and their GNU build IDs rechecked.
They match the earlier pinned set. All addresses below are renderer-relative
ELF virtual addresses; disk extraction used PT_LOAD translation.

| Site | Offset | Evidence boundary |
| --- | --- | --- |
| `native_dimensions` | `0x5a06b6` | Routine's size outputs are available at `rbp-0x18/-0x14`; this can also follow its fallback route. It is not a direct X11 geometry snapshot. |
| `native_flag_branch` | `0x5a074c` | After `test al,3`, before the conditional jump. Records AL, actual ZF and requested/effective state. |
| `native_update_call` | `0x5a0713` | Before the call; verifies window/descriptor arguments. This alone does not prove entry into update. |
| `native_epilogue` | `0x5a0718` | Actual arrival at the shared epilogue, before leave/ret; not a completed function return. |
| `update` | `0x59ff40` | Records actual saved return address, input descriptor size and requested/effective window state. |
| `initialize` | `0x59e070` | Records entry and caller; does not prove successful swapchain replacement. |
| `recreate` | `0x5a03d0` | Records forced-recreation entry and its caller separately. |

At update entry, saved return offsets distinguish forced recreation `0x5a0443`,
native update `0x5a0718`, and public update `0x5a07ed`. Initialization callers
distinguish common update `0x5a0165` and initial construction `0x5a092a`.
Unknown/out-of-module callers remain `unmapped`; the list is not exhaustive.
Native sites are linked by TID/frame/window. A same-thread/window update is
associated with that invocation, while its saved return address identifies
the actual immediate route. An attach in mid-invocation produces an unlinked
site rather than an invented entry history.

The profile checks PID/start/comm before attach and again after attach. It
requires diagnostic `-insecure`, a private SDL-log environment binding and no
internal startup gate. Engine context resolves primary handle 1, checks the
renderer getter slot, and matches the engine's native XID to the freshly supplied
admission XID. The profile pins whole engine/renderer hashes, compares 13 selected
16-byte renderer ranges and two engine ranges with mapped code before installing
seven temporary software breakpoints. There are no inferior function calls,
intended game-data writes, hardware watchpoints or vendor-file changes.

## Calibrations

```sh
python3 experiments/sdl_trace/decision_check.py
python3 experiments/sdl_trace/internal_check.py
```

Both normal/deadline cases passed for the new profile, and the existing
two-thread handoff fixture passed again. The decision fixture is an owned C
packet/marker program, **not vendor code or a Dota reproduction**. It checks
linking, caller decoding, lifecycle and unchanged output with these cases:

| Owned case | Flags / chain | Expected and observed route |
| --- | --- | --- |
| Native 1440, requested 1440, effective 1403 | 2 / present | Nonzero low flag bits, epilogue, no update. |
| Native/requested/effective 1440 | 0 / present | Zero flag bits, equal size, epilogue, no update. |
| Native 1440, requested/effective 1403 | 0 / present | Native update call, common update and initialization. |
| Native 1440, requested 1440, effective 1403 | 2 / absent | Update without visiting the flag branch. Flags 2 alone cannot classify the route. |

Separate fixture calls identified forced/public update and initial-construction
callers. Four invocation IDs stayed consistent. Normal capture produced 26 rows;
deadline capture produced 27, with four epilogue markers and 1,000 scalar bytes
read in each. Normal stopped at its planned boundary; deadline stopped before
its deliberately unattainable fifth fixture invocation. Both detached with
breakpoints removed, and the post-detach checksum over seven 16-byte code samples
matched the unobserved fixture. An early checksum design sampled while intentional
breakpoints were present; that first attempt was not a calibration pass and was
corrected to compare after detach.

A source2-mode negative test targeted an owned `sleep` process. It was refused
for wrong comm before any attach: log PID remained zero, the helper stayed
running/non-stopped with TracerPid=0, and only the test's helper was then closed.
The normal handoff fixture exited naturally; its deadline case detached.

Fixture packet decoding does not validate game registers, frame/object fields,
primary-handle association, or the source2 engine guards at runtime. Those paths
still require fresh live admission and validation. No unit/SDL/Vulkan/selector
suite was repeated because their sources were unchanged. No new WM-discovery,
blocked-debugger hard deadline or overhead guarantee is established.

## Next experiment and stopping rule

Use fresh FSD admission and the v2 native/WSI collector for a new diagnostic
startup, preserving its declared discovery/WM gaps. Freeze the startup evidence
and visual classification before debugger work; do not repeat the already
catalogued P3 runs just to recover their verdicts. Keep home outside queue/match,
with no Apply, radio change or fullscreen cycle.

For that same admitted PID/start/XID, build a private decision config as described
in the probe README. Record the external debugger invocation/attach interval,
confirm the monotonic domain before joining logs, then capture one native
invocation with a 10-second deadline (profile maximum 30 seconds), 128-event
loop bound and 64 KiB scalar/code-read budget. Keep an external supervisor for
attachment/debugger stalls; the timer begins only after setup/ready.

A flag-branch condition and same-invocation epilogue can establish the locally
executed return path. A pre-call marker needs the corresponding entered update
and real caller before attributing an update. Update/initialization need Vulkan
replacement/results and post-detach state to establish outcome. Missing sites,
unlinked entry, unmapped caller or a deadline without the boundary is inconclusive.
Remove breakpoints, detach, verify TracerPid and original mapped bytes externally,
then freeze the post-observation state and complete FSD cleanup.

The old `internal_watch.py` still launches the gated handoff experiment and is
not the launcher for this profile. No gate token was created in this preparation.
No flags, acquisition returns, rebuild policy or configuration are to be forced
as part of this observation. Such an intervention would be a separate P4 test.

## Final state and publication

No Dota was launched, attached to or signaled. No Steam/game setting was written.
The final desktop check found no game/GDB/observer/calibration process or arm
token. Complete video content still matches the catalogued P3 snapshots, SHA-256
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
Sources/reports remain local; no commit, push or upstream message was made.
Raw fixture logs, addresses, binary/disassembly artifacts and before-source
copies remain under ignored `.local/`.
