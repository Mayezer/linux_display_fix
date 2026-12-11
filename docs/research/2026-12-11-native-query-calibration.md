# P3 follow-up: strict identity and individual native queries

Date: 2026-12-11, America/Sao_Paulo. This completes the next instrumentation
task after [P3 classification](2026-12-11-p3-native-timing.md). No game was
launched, attached to, signaled or reconfigured. **P3 itself remains partial**:
this change improves a future observation and does not establish the cause.
Selected [calibration results and evidence hashes](2026-12-11-native-query-calibration-results.json)
identify the tested source revision.

Follow-up: [P3-D live execution](2026-12-11-native-decision-live.md) used this
observer in the game and measured native 1403 before first WSI. That new case
does not upgrade the timing/coverage of the earlier P3 traces.

## Change and boundaries

The external observer now uses a probe-local `NativeX11` reader. The shared
workaround's `fullscreen_cycle.X11` implementation is unchanged. The previously
observed permissive behavior of that shared helper is therefore not described
as globally fixed; the diagnostic observer no longer uses it for property and
identity validation.

For the observer, `_NET_WM_PID` must be CARDINAL/32 with exactly one bound PID.
Allowlisted properties also have expected types, formats and selected lengths.
`WM_CLASS` must be STRING/8 with an exact case-sensitive pair and two NUL
terminators: `dota2`/`dota2` for game admission, or the owned fixture pair during
calibration. Both accepted fields and the rule are recorded after verification.
The game pair is a conservative admission policy, **not a newly observed game
class sample**; a different pair must produce refusal and review.

Process start identity is checked before and after X11 identity reads; the game
comm is likewise checked around those reads. Binding JSON rejects Boolean IDs,
malformed fixture tokens, stale identity and process changes during admission.
Production binding refuses preexisting and same-tick start identities. Fixture
mode deliberately permits its existing test harness PID with an ownership token.
Ambiguity refusal no longer relies on an optimizable Python assert.

Each native query now has its own monotonic begin/end, operation, result or
error: geometry, root translation, parent, attributes/map state, allowlisted
properties and input focus. Uncached atom lookups are also timed. Each end
includes result decoding and an `XSync` error check; it is an enlarged query
interval, not a server occurrence timestamp. Property identity bytes are not
dumped from rejected candidates. Candidate records remain private in RAM until
the complete identity matches; a second verification precedes target binding.

Snapshots retain the individual query records even when the state is unchanged.
Parent checks surround geometry and the other state reads. Different endpoints
set `parent_checks_disagree`; equal endpoints do not exclude an intermediate
change. The legacy convenience geometry array still combines separate position
and dimension queries and is explicitly non-atomic. Timing analysis must use
the individual results and intervals instead.

The observer declares schema `native_queries_v2`, boot/time-domain metadata and
remaining coverage gaps. `native_round.py` checks that schema, the verified class
pair and the presence/bounds of individual queries before accepting evidence.
The controller was inspected and parsed; it was **not run against the game**.
SDL/Vulkan probes, debugger observers, vendor files and Steam options are unchanged.

## Calibration

The regression was first run against the old reader:

```text
python3 experiments/sdl_trace/native_check.py
AssertionError: Strict identity accepted _NET_WM_PID WINDOW/32
```

The same calibration passed after the change, using owned unmapped X11 windows.
The expanded public command exercises:

- Refusal of wrong PID type/format/count and wrong class type, case, pairing or
  termination; refusal when process identity changes during property reads.
- Valid binding and binding-input/process-race refusals.
- A successful snapshot with 29 individually bounded queries, plus an actual
  destroyed-window geometry error with a recorded interval.
- A controlled reparent between the two parent queries, labeled as disagreement.
- Wrong PID type producing no persisted candidate data, followed by successful
  binding when the owner corrects that property.
- Existing baseline/output preservation, delayed identification and prebinding
  resize, subscription through reparenting, synthetic-event distinction,
  separate-client queue/mask preservation and no-binding deadline.

Five additional adversarial/lifecycle cases also passed with the changed
observer: preexisting-window nonbinding, ambiguous-target refusal, reused-start
refusal, rapid destruction followed by correct live-target binding, and overflow
reporting. The overflow case reported two dropped candidates and stayed unbound;
it does not establish complete early coverage. The separate 51-test
launcher/workaround suite passed with no failures or errors.

Private calibration logs, the before-source copies, diffs and adversarial fixture
remain under ignored `.local/`. Public results contain selected intervals and
hashes, without target process/window identities. Existing WSI/SDL/GDB checks
were not repeated because those sources and binaries did not change.

## Remaining coverage and next task

The ready record explicitly sets `early_coverage_complete=false`. The collector
still has the creation-to-subscription race, no nested-client reconciliation,
no candidate expiration/per-window quota, no validated WM identity and no ancestor
geometry history. These are declared limits, not newly passed safeguards. The
existing per-candidate count, global RAM/event bounds and per-read property size
limit remain; a query batch also has a finite query budget.

Keep an external supervisor: neither an in-process timer nor a query end field
bounds a blocked Xlib call. No stuck-Xlib hard-deadline or performance/overhead
guarantee was established here. Owned fixture output equality does not establish
unchanged game scheduling, and the older P3 traces retain their original coarse
query bounds and identity-validation limits.

The next discriminating task is to prepare a pinned observation of the executed
native-update/retention or recreation path, distinguishing it from the previously
observed worker handoff. Record debugger timing effects separately. Any further
startup needs fresh FSD admission and explicit treatment of the declared discovery
gaps; no new opening is needed to reclassify the already catalogued P3 pair.

## Final state

The final desktop check found no Dota, GDB, vkcube, native observer/controller or
calibration process and no arm token. The complete current video hash still
matches the catalogued P3 prelaunch snapshots:
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
No configuration restoration was performed. Reports and diagnostic changes are
local only; `.git` remains unusable and no commit, push or upstream message was made.
