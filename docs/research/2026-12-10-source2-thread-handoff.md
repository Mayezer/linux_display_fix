# Executed Source 2 acquisition-result handoff and startup observations

Date: 2026-12-10, America/Sao_Paulo. Follow-up to the
[static rebuild map and live API call sites](2026-12-10-source2-rebuild-path.md).
Status: the controlled-recovery handoff was directly observed; the natural
startup question is reported separately below. Root cause remains unconfirmed.
[Selected measurements](2026-12-10-source2-thread-handoff-results.json).

Follow-up: a [natural 1403-to-1440 replacement](2026-12-10-vulkan-natural-startup.md)
was subsequently captured with the lighter observer, without the debugger or
startup gate. Its OUT_OF_DATE sequence is separate from this round's results.

## Directly observed result transfer

In PID 25553, start ticks 145438, a single controlled fullscreen cycle was
followed by all of these **executed** points in the pinned renderer:

| Order | TID | Point | Measurement |
| --- | --- | --- | --- |
| 1 | 25558 | Acquisition nonzero handler `0x59d9f0` | Result `OUT_OF_DATE`; return to job `0x549253` |
| 2 | 25558 | After store `0x549259` | Hardware access watchpoint: same success byte written as `0`, with `al=0` |
| 3 | 25553 | After load `0x55dc09` | Same watched address read as `0`; `al=0`; address equals this frame's `rbp-0x1c9` |
| 4 | 25553 | Recreate entry `0x5a03d0` | Actual return address `0x55dc29`, identifying the call at `0x55dc24` |
| 5 | 25553 | Update entry `0x59ff40` | Actual return address `0x5a0443`; requested 1440, effective 1403 |
| 6 | 25553 | Initialize entry `0x59e070` | Actual return address `0x5a0165`; requested and effective 1440; active-chain member cleared |

The worker's job vtable matched the relocation-backed acquisition lambda.
Its captured window pointer resolved to the same render-window object used
by recreation/update/initialization. Its captured success pointer matched
the byte subsequently read by the main thread. The byte was already zero
when armed: using an **access** watchpoint was necessary to observe a zero
store that did not change its value.

This closes the prior gap between an API result and the executed local
handoff/recreation path **for this controlled intervention**. It is not merely
an interpretation of a result-code comparison, nor a stack-unwind inference.
It does not establish that every recreation uses this path.

## Startup versus intervention

The first initialization in that process was separately captured at
`0x59e070`, returning to constructor `0x5a092a`. At entry, both requested and
effective dimensions were 3440 x 1440. The subsequent surface query returned
3440 x 1403 and the initial swapchain was created at 3440 x 1403. These are
measured states before the first query and the following API allocation;
the internal extent-clamp store itself was not individually trapped.

The user confirmed the band and home outside queue/match. The established
user-provided band/input association applies. The frozen baseline retained
effective/selected height 1403 despite a current request/native height of
1440. No spontaneous replacement preceded the intervention.

The external helper made one attempt, awaiting the verified Dota window in
focus, with fullscreen remove/add/restoration requests. It changed window
manager state and temporary position; this was not an isolated Vulkan-result
substitution. Presentation and acquisition returned OUT_OF_DATE, fresh queries
returned 1440, and a replacement linking the old chain succeeded. Old-chain
counters were 1,668 acquisitions (one OUT_OF_DATE) and 1,666 presentations
(1,664 SUBOPTIMAL, one OUT_OF_DATE). The post-cycle read-only sample had
effective/stored/selected height 1440. The user explicitly confirmed both
image and click recovery.

These observations are a new diagnostic series. They do not extend the
historical workaround success counts or supply a success-rate estimate.

## Observer, calibration and cleanup

The method uses four software breakpoints, a single temporary hardware access
watchpoint, and bounded scalar reads through GDB. The four standing sites are
the acquisition nonzero handler plus recreation/update/initialization entries.
There is no standing breakpoint on the successful per-frame acquisition path.
When an error is returned to the known job, the observer identifies its
captured success address and arms the watchpoint. It removes the watchpoint
after the consumer load. Breakpoint creation/deletion happens in the observer's
event loop, outside `Breakpoint.stop` callbacks, following the
[GDB Python API contract](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Breakpoints-In-Python.html).
Access watchpoints observe reads and writes even when a store preserves the
value; GDB supports them as hardware watchpoints, as documented in
[Setting Watchpoints](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Set-Watchpoints.html).

Unlike the earlier sampler-only work, this method **temporarily changes
mapped instruction bytes** for software breakpoints. It makes no inferior
function calls or intentional writes to game data and does not modify vendor
files on disk. All-stop debugger pauses and the startup gate change timing;
recorded stop-to-stop intervals must not be reported as ordinary game latency.

An opt-in one-launch arm file enables a SIGSTOP gate immediately after device
creation, before initial swapchain creation. The external watcher binds the
actual game PID/start ticks, attaches, validates installed SHA-256 and six
16-byte mapped-code regions, installs its sites, and resumes. The arm token
is consumed by that launch. A bounded deadline removes probes and detaches;
the watcher also resumes the matching gated target if debugger setup fails.
Default Vulkan launches do not use this gate without an armed watcher.

The renderer fingerprint remains
`5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11`,
GNU build ID `8047008f6f9f6fd5d971bdd758d1b06d9fd75bfe`.
Steam build remains `27279890`; SDL, InputSystem and engine fingerprints match
the earlier report. New layer SHA-256:
`ae615544da3eaa19c7c1edffae2306bef47bce14e5755b28b062660185aa8916`.
The earlier probes remain archived by hash.

Calibration commands:

```sh
python3 experiments/sdl_trace/internal_check.py
python3 experiments/sdl_trace/internal_check.py --gate
python3 experiments/sdl_trace/vulkan_frame_check.py
python3 experiments/sdl_trace/vulkan_frame_check.py --runtime
```

The owned two-thread fixture verified a zero-over-zero store, same-byte
cross-thread loads, a successful `1` transfer without recreation, unchanged
program output, normal exit, and deadline detach with breakpoints removed.
The gate fixture verified stopping before swapchain creation and resuming
eight real frames. Vulkan forwarding/output/counter checks passed on the
host and in sniper, with eight baseline/observed host GPU frames.

The controlled capture read 279 bytes through GDB, including the 96-byte
code guard. The separate before/after scalar samplers each read 574 bytes.
Cleanup recorded breakpoint deletion and successful detach. The game was
then closed by the user before the no-intervention startup series. Later
captures additionally verified `TracerPid=0` and original instruction bytes
from an external read after detachment.

Raw addresses, logs, debugger diagnostics, calibration binaries, helper
reports and frozen snapshots remain private under ignored
`experiments/sdl_trace/.local/`. Selected measurements normalize the shared
byte/job/window/swapchain identities while preserving the pointer-equality
and TID evidence. The observed job-wait call's complete implementation and
the memory-ordering guarantees of the whole thread pool are not inferred
from one successful transfer.

## Natural startup series

Three further launches used the same observer, binary fingerprints and startup
gate, with a 45-second internal observation window each. No fullscreen cycle
or Apply was used. Each had exactly one initialization entry, from constructor
return site `0x5a092a`, and no acquisition nonzero-handler, recreate or update
entry during the bounded internal capture.

| Private trial | PID / start ticks | Initial swapchain | Replacement by frozen sample | User observation |
| --- | --- | --- | --- | --- |
| `trial-2zqkksqi` | 27700 / 162255 | 3440 x 1403 | None | Band present |
| `trial-wj9guipo` | 32910 / 176108 | 3440 x 1440 | None | Band absent |
| `trial-8d3883xl` | 36823 / 189029 | 3440 x 1403 | None | Band present |

All three first-initialization entries had requested/effective dimensions
3440 x 1440 and requested flag byte 2 before surface querying. Subsequent
guarded samples retained effective/stored/selected height 1403 in both defective
launches and 1440 in the band-free launch. The latter's click accuracy was not
independently measured. Acquisition remained successful through these frozen
samples; SUBOPTIMAL presentation occurred in both kinds of launch.

The direct-1440 control is distinct from the earlier spontaneous replacement
case. None of these three launches reproduced a 1403-to-1440 replacement.
Vulkan observation continued after the internal debugger's 45-second window;
absence of an internal event after detachment is not additional coverage.
The frozen data separates those time windows. Full shutdown counters, if
present in later raw logs, are not substituted for frozen sample counters.

After each internal capture, detach succeeded. External checks found
`TracerPid=0` and matched 64 original instruction bytes at the four software
breakpoint sites against the pinned disk ELF. These are targeted restoration
checks, not a full hash of every mapped byte. All three no-intervention test
processes were then closed normally with SIGTERM after their snapshots.
No armed token, debugger or diagnostic game was left running.

## Remaining question and next discriminating test

The acquisition failure to worker-store to main-read to recreation sequence is
now measured in a controlled recovery. The cause of the earlier **spontaneous**
startup replacement is still unobserved. The current series does not establish
that it used the same route or that no other route exists. It also cannot
estimate prevalence: the observer stops the process, and the startup gate can
alter the race being investigated.

The next capture should prioritize reproducing natural replacement with the
lighter API-result observer, keeping no-Apply/no-cycle boundaries and retaining
all outcomes. A natural nonzero acquisition would distinguish that case from
the current all-success acquisitions. A natural replacement while acquisition
remains successful would instead require tracing descriptor/native-update
callers. Use the fully calibrated internal observer when that reproduction is
available; compare with the lighter capture because its debugger/gate can
perturb startup. Do not inject a return code or use an external cycle and call
the result spontaneous.

The temporary Steam launch prefix and its `-insecure` argument were preserved;
no new persistent launch option was added. Restore ordinary launch options
before normal play. No publication/commit was performed in this round.
