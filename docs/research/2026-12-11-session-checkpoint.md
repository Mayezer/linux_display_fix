# Dota investigation: checkpoint after matched P3-D/E comparison

Date: 2026-12-11, America/Sao_Paulo. Read [FSD.md](../../FSD.md) first.
This checkpoint includes the later manual test, after the same-day retry whose
automatic navigation was unavailable. The [2026-12-10 checkpoint](2026-12-10-session-checkpoint.md)
retains earlier reconstruction and publication history. The later unattended
round recovered three P3 captures left by the interrupted session. The operator
then returned and confirmed the missing visual/focus verdict. Classification
used those existing captures without a new launch at that point. The later live
step added P3-D, a fourth separately recorded diagnostic opening, then P3-E,
the band-free control with the same current probes.

The [completed-work inventory](2026-12-11-progress-summary.md) links every stage,
its selected measurements and remaining limits. At the operator's request, the
37-file package was published to `main` as
`055829b656dcc7d46159b69062b33135237335ce`, tree
`7cae7a122dec38b68332f5c9f0e1ff3602df9cb7`. GitHub head/tree and all 100
repository blobs matched the reviewed clone, including every changed file.
The [publication receipt](2026-12-11-publication.md) records the checks; this
receipt/FSD marking follows in a documentation commit. Statements about
local-only work in the earlier stage sections describe their state at that time.

## Latest completed task: P3-E control and matched D/E comparison

Read [the control comparison](2026-12-11-native-control-pair.md) and
[selected results](2026-12-11-native-control-pair-results.json). A bounded series
of at most three openings stopped at its first: the user confirmed E at home
without band and with focus maintained during the initial capture. Healthy click
alignment was not independently measured and no radio panel was opened.

Complete prelaunch video, actual options, Steam build 27304778, module/probe
fingerprints, native/internal observer sources, boot and recorded clock offsets
match D. Both started with WSI/swapchain 1403. E's first presentation returned
OUT_OF_DATE on another TID, then acquisition returned OUT_OF_DATE on main at
8483.790551 ms relative to first legacy WSI begin. Fresh 1440 queries and a
linked 1440 creation followed, logging at 8536.575615 ms: 8.483659379 seconds
after the original creation log. This was before the debugger, with no gate or
agent display request and with confirmed initial focus, under the light probes.

E's v2 data has 155 groups/2,793 individual queries, no query errors, drops,
parent disagreements or FocusOut. A nonsynthetic 1403 ConfigureNotify was dequeued
at −0.405419 ms; direct 1403 geometry was read at +0.779157…+1.031998 ms, after
the first legacy interval and overlapping capabilities2. Restored 1440 geometry
was read at +52.259602…+52.297070 ms. Timing/coverage limitations remain explicit.

The same post-freeze native branch executed in D and E: native/requested 1440,
flags/AL=2, ZF=false, shared epilogue without update in one invocation. Effective
was 1403 in D and 1440 in E. Thus neither initial 1403 nor this branch alone is
a defect classifier. The difference observed is the WSI/replacement sequence;
the internal caller of E's recovery was not captured and must not be inferred
from the older controlled worker handoff. The recorded failing acquisition was
on main, while suppressed successful results do not expose every call's thread.

E's debugger ran about 64.590 seconds after cutoff, for 1.143 seconds externally,
read 415 bytes and detached. TracerPid=0 and 240 original code bytes were verified;
effective stayed 1440. Only E's admitted PID/start then closed with SIGTERM.
Video and Steam options match prelaunch; final audit found no game/GDB/observer
or arm token. Series stopped after one opening; historical workaround counts
are unchanged. Raw E evidence is ignored under `.local/native-p3-hofu4_tm/`,
with series admission/helpers/audit under `.local/control-p3-uypzwahw/`.

Next: prepare/calibrate a bounded observation of the executed recovery caller
and acquisition-result path on main, without treating the earlier gated protocol
as the natural recovery observed here. Keep intrusive timing separate from light
controls. The source of different WSI outcomes/native resize is still open;
P3 remains partial and no P4 intervention/fix was done.

## Previous task: P3-D live native/WSI and decision observation

Read [the live report](2026-12-11-native-decision-live.md) and
[selected results](2026-12-11-native-decision-live-results.json). The user
confirmed home with band and maintained focus during the initial capture.
The standing band/input association applies; no displacement or radio was measured.

The v2 observer measured native 1403 at −0.250741…−0.179809 ms relative to the
first legacy WSI dispatch; WSI returned 1403 at 0…0.124453 ms. Restored native
1440 was read at +41.163166…+41.200058 ms. The first/only chain and effective
descriptor stayed 1403 despite request, native geometry and delivered SDL state
reaching 1440. There were 152 groups/2,739 individual queries, no query errors,
buffer drops or parent-check disagreements; discovery/WM gaps remain declared.
This is earlier native evidence, not an atomic callback snapshot or resize-actor
identification.

After startup freeze and user classification, the profile attached to that same
PID/start/XID. One main-thread invocation observed native/requested 1440,
effective 1403, an existing chain, AL=2 and ZF=false at `0x5a074c`, followed by
epilogue `0x5a0718` without an update/init/recreate entry in that invocation.
This is executed local retention, not a trace of all startup calls or a completed
function return. The debugger began about 140.659 seconds after cutoff; focus
actions in that gap were not independently timed. The initial baseline is separate.

Context/code guards passed; the observer read 415 bytes, reached one epilogue
without timeout and detached. External verification found TracerPid=0 and 240
original code bytes. Before/after samples retained effective 1403. Whole-process
teardown counters were 19,124 successful acquisitions and 19,123 presentations
(19,122 SUBOPTIMAL), with no OUT_OF_DATE or second swapchain; these counts are
not limited to the baseline's 30.327 seconds.

Only the admitted diagnostic was then closed with SIGTERM. The current full
video hash and Steam options match prelaunch, no restoration was needed, and
the final audit found no game/GDB/observer or arm token. Raw execution helpers,
traces and identities remain in ignored `.local/native-p3-6yfn1rl2/`.
Public probe/product sources were unchanged; no commit, push or upstream message
was made in this live step.

The later P3-E above supplies the requested band-free comparison with the same
current probes/configuration and post-freeze branch.
Fresh FSD admission applies. P3 remains partial: the producer of the native
transition and final component attribution are still open. No P4 intervention
or permanent fix was performed.

## Previous task: prepared internal decision profile

Read [native-decision preparation](2026-12-11-native-decision-preparation.md) and
[selected results](2026-12-11-native-decision-preparation-results.json). The
`native_decision` profile in `internal_trace.gdb.py` observes one primary-window
native invocation through flag condition/epilogue, plus actual update/init callers.
It uses seven software sites, no worker watchpoint or startup gate, a deadline
of at most 30 seconds, 128-event loop bound and 64 KiB read budget. Common-update
return addresses distinguish native/forced/public routes. An epilogue entry is
not a completed function return, and initialization is not a successful Vulkan
replacement. It is intended after a frozen startup, not as a natural baseline.

The renderer/engine hashes and build IDs were rechecked offline. The profile
guards selected mapped code and resolves primary handle/native XID context;
source2 requires fresh PID/start/XID, `-insecure`, private SDL-log binding and no
internal gate. Four owned fixture cases, actual fixture caller labels, normal
and deadline detach/code checks, and wrong-comm refusal before attach passed.
The old handoff normal/deadline tests passed again; `internal_watch.py` remains
the separate gated handoff launcher. No source2 game attach or launch occurred.

The later P3-D above executed that protocol once, with the short retention branch
observed. Repeat the protocol only for the next discriminating comparison.
Treat discovery gaps explicitly; verify game layouts/association, detach and
original mapped bytes. Do not repeat old openings only for their already known
classification. Final audit found no game/GDB/fixture/observer or arm token;
video hash is unchanged. Sources/results remain local and P3 remains partial.

## Previous task: native identity and query intervals

The [native-query calibration](2026-12-11-native-query-calibration.md) and
[selected results](2026-12-11-native-query-calibration-results.json) supersede
the old collector's identity/timing implementation for future captures only.
`native_watch.py` now uses probe-local strict X property types/counts, an exact
class pair, process checks around identity reads and individual query intervals
including errors. Rejected candidates are not persisted and remain retryable.
Parent checks surround state reads and label disagreement. Schema is
`native_queries_v2`; the controller checks that schema and query coverage.
Shared workaround/SDL/Vulkan/GDB sources are unchanged.

The old WINDOW/32 acceptance regression was observed before the fix. The expanded
owned-window calibration and five additional adversarial/lifecycle cases passed;
the 51-test suite also passed. No game was launched or attached to, no settings
were changed and the controller was not live-tested. Discovery/WM gaps remain
explicit in ready records, with `early_coverage_complete=false`; an external
supervisor remains necessary for blocked Xlib. This does not complete P3.

The later decision-profile preparation above completes that instrumentation step.
Fresh FSD admission and treatment of discovery gaps precede any further startup.
Final check found no game/debugger/fixture/observer or arm token; full video hash
still matches the catalogued P3 snapshots. All changes remain local.

## Earlier P3 classification and unattended work

Read the [P3 classification](2026-12-11-p3-native-timing.md) and
[selected results](2026-12-11-p3-native-results.json) first, then the
[recovery/check report](2026-12-11-p3-unattended.md) and its
[measurements](2026-12-11-p3-unattended-results.json) before another test.
The saved captures are: P3-A, focus uncontrolled with 1403→1440 recovery;
P3-B, user-confirmed no band with initial/effective 1440; and P3-C, retained
1403, now **user-confirmed band on the home screen with focus maintained**.
The user's reply supersedes only the earlier report's unclassified status.
P3-B and P3-C form the focus-confirmed visual pair; both native histories pass
through 1403, so transient native height alone is not a defect detector.
P3 remains partial. The first native 1403 group overlaps the initial WSI in
P3-C (−17.915…+0.482 ms versus 0…+0.259 ms); individual native-query timing
and the executed internal retention/rebuild caller are still missing.

The 51 unit tests, seven host SDL cases, SDL peep in sniper, existing native
fixture, selector/internal normal/deadline fixtures, Vulkan host/sniper WSI
and frame checks, eight GPU frames and owned-vkcube gate all passed. Five
additional native negative/lifecycle cases behaved as expected. A separate
strict-typing fixture exposed `_NET_WM_PID` WINDOW/32 being accepted instead of
required CARDINAL/32. This is a protocol gap to close before another live P3
capture; existing diagnostic/product source was left unchanged.

Current video content matches all three P3 prelaunch snapshots and the full-file
hash below; no restoration or configuration write was needed. The later cleanup
record found P3-C already absent and sent no signal; its exit cause remains
unestablished. P3-A was also already absent at cleanup; P3-B exited after SIGTERM.
The final classification check found no game/debugger/native observer/controller
or arm token. No new commit/push or upstream message was made; reports and
measurements remain local. Raw evidence stays ignored under `.local/`.

## Earlier completed work: manual P1/P2 pair

[The manual P1/P2 pair](2026-12-11-selector-p1-pair.md), with
[selected measurements](2026-12-11-selector-p1-pair-results.json), observed the
actual selector source and decision in two user-classified openings:

| Path B, flags 2 | Band-free case | Defective case |
| --- | --- | --- |
| Pending getter | Null; inactive | Null; inactive |
| Current/effective descriptor | 3440 x 1440 | 3440 x 1403 |
| Requested size / actual desktop output | 3440 x 1440 / 3440 x 1440 | 3440 x 1440 / 3440 x 1440 |
| Intended selection call | Native, argument 1 | Custom, argument 1 |
| User-confirmed final radio | Current monitor | Advanced/custom |

Both cases used the same pinned modules, probe hashes, launch-option strings
and complete prelaunch video content. The observer linked getter, chosen
pointer, desktop and selection by thread/frame/panel. It read 878 bytes per
capture and detached on the first selection site before its 120-second limit.
The breakpoint is before SetSelected; final appearance is separate user evidence.

In the defective case, effective height 1403 was already present at attachment
before the requested panel opening. The panel reflected that existing divergence
in this invocation. **P1 and the P2 comparison are observed for this pair**;
other modes, path A and staged-active cases remain unobserved. The complete
startup causal order and responsible component remain open.

The earlier [client remapping and navigation-limited retry](2026-12-11-selector-retry.md)
remains an inconclusive attempt. Its fixture calibrations passed with the same
observer source used in the manual pair. The preceding 51-test suite was not
rerun in this manual round because no observer/product source changed.

The [offline pending-writer review](2026-12-11-pending-descriptor-offline.md)
identified resolution and VSync setter callers, DWORD normalization at
`descriptor+0x20`, and three direct renderer-update entries. Only constructor
clearing of pending-active is established; complete indirect dispatch and
transitive application remain open.

## Earlier P1/P2 continuation rationale

Classification is finished; do not repeat openings to obtain the verdict
already received. Strict property/identity validation and individual-query
brackets have now passed the probe calibration above; native discovery/coverage
gaps are explicitly marked. The executed-branch observer is now prepared and
fixture-calibrated; perform fresh admission before any game opening, documenting the
debugger's timing intervention. Final component attribution stays open.
The following earlier pair discussion refers to P1/P2, not the recovered P3-B
control. Both P1/P2 cases initially created 1403. The band-free
case replaced it with 1440 after OUT_OF_DATE presentation/acquisition, around
11.327 seconds after initial creation; the other retained 1403 with successful
acquisition and SUBOPTIMAL presentation at its 30-second cutoff.

Their UI traces are later than these startup events. Exact user focus/alt-tab
chronology was not independently timed in this round, so do not promote this
pair into a fully controlled no-focus-intervention natural-startup experiment.
Native geometry at the first capability query and the executed internal rebuild
caller are still missing. The earlier [natural startup capture](2026-12-10-vulkan-natural-startup.md)
and [controlled handoff](2026-12-10-source2-thread-handoff.md) retain their own
scopes and timing limits.

Before each new launch, run preflight in the actual desktop context, preserve
existing games, freeze a new full video snapshot, revalidate identities and
calibrate changed probes. Keep navigation/focus actions separate from startup.
The automatic XTest helper remains unsuitable for blind clicks: its accepted
movement did not establish actual pointer coordinates in the earlier retry.
Manual navigation successfully supplied both new panel invocations.

## Identities and prepared tools

Current client SHA-256:
`703ef35d9aa2b977d8c70d7d561000fe2d1c68c207b698e902665d74a0ef1e16`,
GNU build ID `310d25f82afa8952ca59e8e2d773182337fd8986`.
Engine, renderer, SDL and InputSystem match the preceding pinned set.
Steam build 27304778 was recorded immediately before the second manual launch;
its ID was not separately frozen immediately before the first. The full pair
comparison is supported by matching actual module/configuration/probe evidence.

`selector_trace.gdb.py` pins this client, the remapped sites and client service
manager global `0xb084da8`. Never reuse old absolute addresses/PIDs or apply a
module-wide offset delta. Configuration, calibration and execution are in the
[probe README](../../experiments/sdl_trace/README.md#bounded-resolution-selector-observer).

## User observations to preserve

Per the user's repeated confirmation, a bottom band also means misaligned
clicks; no numerical displacement is established. In **Vídeo > Exibição >
Resolução**, the user reports advanced/custom selected with the band and
current-monitor/native selected without it. This is the resolution group,
separate from rendering quality and `setting.useadvanced`. Do not ask to
establish either association again. [Canonical observation](2026-12-10-resolution-selector-observation.md).
Healthy click alignment was not independently measured in the manual pair.

## P1/P2 cleanup, final state and publication

Both identified diagnostic games exited after SIGTERM. Each detach was followed
by TracerPid=0 and 192 original breakpoint-site bytes matching disk. Final
check found no Dota/GDB process or arm token. The full video file was unchanged
through both launches/panel observations/shutdowns and matched each immediate
prelaunch copy:
`732c25468c113300f467de9206cb5aeb82a49933d562def58cae73dc3bda5b64`.
No game configuration restoration or Steam-option edit was needed.

The existing `run.py --vulkan` Steam prefix with `-novid -insecure` was preserved.
Check ordinary launch options before normal play. Historical workaround counts
remain unchanged. The manual series stopped after its second opening, the
first band case; it does not estimate prevalence or efficacy.

At the close of P1/P2, the reports and sources were local and no publication or
Valve message had been made. The later publication request covers the reviewed
public package, including subsequent P3 work. The root `.git` remains unusable;
publication uses an isolated clone of the existing remote history, following
the older checkpoint's recovery procedure. Root FSD was recovered from
`30857293c1b0cc3a31132ee7654de929a15cdf5d`.

Raw logs, snapshots, pointers and user-reply records remain ignored under
`.local/`. No upstream Valve message was sent. The product remains a temporary
workaround, with root cause, permanent fix and MVP open. Start the next session
from FSD and the latest D/E section above, rather than the earlier P1/P2 plan.
