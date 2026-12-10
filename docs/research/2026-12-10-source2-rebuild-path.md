# Source 2 rebuild request: acquisition result, worker handoff and live call sites

Date: 2026-12-10, America/Sao_Paulo. Status: offline control/data-flow map,
observer calibration, one defective opening and one controlled recovery.
[Selected measurements](2026-12-10-source2-rebuild-results.json).

Follow-up: the [executed cross-thread handoff](2026-12-10-source2-thread-handoff.md)
was subsequently captured with a calibrated access watchpoint and internal
breakpoints. That report preserves the spontaneous-startup question separately.

## Result and evidence boundary

The pinned renderer contains a concrete recreation request in
`CRenderContextVulkan::QueuePresent`: after its queued acquisition work
completes, a false acquisition-success byte and a non-null render-window
object lead to `SwapBuffersRecreateSwapchain`, then descriptor update and
swapchain initialization. In the ordinary acquisition routine, `VK_SUCCESS`
produces true; `SUBOPTIMAL` and `OUT_OF_DATE` take the nonzero-result route
and produce false. `VK_TIMEOUT` has an additional retry path.

The presentation handler treats `SUBOPTIMAL` and `OUT_OF_DATE` through the
same local continuation. That continuation stores command state at queue
object `+0x530` and does not itself call the mapped recreation functions.
The zero-result presentation path also writes that member. Its write is not
evidence of an error-specific rebuild request.

The new live capture binds the acquisition and presentation API calls to
these renderer routines, including the failing acquisition on a worker TID.
It also observes fresh queries and replacement creation on the main TID.
This goes beyond finding result constants in unrelated code. However, the
worker's boolean store, the later boolean read and the recreation invocation
were **not directly traced**. The complete cross-thread causal path is a
static interpretation supported by the observed sequence, not a recorded
execution of every intervening branch.

The natural startup recreation trigger and final component attribution remain
open. The product is still a temporary fullscreen-cycle workaround.

## Identity and method

Steam app build ID is now `27279890`. All four installed module hashes still
match the prior layouts:

| Module | SHA-256 |
| --- | --- |
| SDL | `089fc104ca00863107be1f97a26781b8d80ec5c64c63aa0772b569b91d29c2fd` |
| InputSystem | `15a8c0e8e86d14cfd0a6647a13f4d9f4dab94a3929583074d88fd17a3c99f2fb` |
| Engine | `34273e23887c71d8dad19e943000817845092c88cd5a05fdd3d59de42afc93e5` |
| Vulkan renderer | `5e37b3a3a76d8412360e0e55454bcfe1f5a56bc599e0f802e2c466ac069b1f11` |

Renderer GNU build ID: `8047008f6f9f6fd5d971bdd758d1b06d9fd75bfe`.
All addresses below are module-relative ELF virtual addresses, not file offsets.
ELF `PT_LOAD` translation was used for disk/memory comparison. Installed-file
identity is distinct from a full hash of every mapped code page.

Offline analysis used `objdump -d -C -M intel`, `readelf -rW`, embedded
strings, relocation-backed vtables/RTTI, and caller/output data flow. Nearest
exported-symbol labels from disassembly were not accepted as function names.
No vendor binaries were modified, no game functions were injected/called,
and no debugger was attached to the game.

## API resolution and anchored acquisition routine

The loader code resolves names and stores each returned pointer; inspection
must associate a store with the preceding lookup rather than the following
name load:

| API | Global pointer slot | Observed call return location |
| --- | --- | --- |
| `vkAcquireNextImageKHR` | `0x8c3670` | `0x59d866` |
| `vkQueuePresentKHR` | `0x8c3650` | `0x5e4b54`, beneath Steam overlay |
| `vkCreateSwapchainKHR` | `0x8c3668` | `0x59f033`, beneath Steam overlay |
| `vkGetPhysicalDeviceSurfaceCapabilitiesKHR` | `0x8c3690` | `0x59e28c` |

Both pointer-loader paths (`0x6230e0` onward and `0x6274db` onward) agree.
There are three acquisition call sites through the resolved slot in the
disassembled renderer: the ordinary call at `0x59d864`, a timeout retry at
`0x59db58`, and acquisition following forced recreation at `0x5a051f`.
The measured acquisition records all bind to the first of these sites.

The routine at `0x59d6a0` is anchored by the diagnostic string
`CSwapChainVulkan::SwapBuffers vkAcquireNextImageKHR`. It initializes its output
semaphore to null, checks swapchain/device state, chooses the semaphore and
calls acquisition. The critical instructions are:

```text
59d864  call [resolved vkAcquireNextImageKHR]
59d86a  test eax,eax
59d86c  mov r12d,eax
59d86f  jne 59d9f0
...
59d8c7  store selected semaphore through output pointer
59d8ce  mov eax,1
```

The nonzero route calls the result diagnostic helper at `0x61feb0`. Its
`SUBOPTIMAL` and `OUT_OF_DATE` cases resolve/log their names and return.
The acquisition routine then compares the result with `2` (`VK_TIMEOUT`).
Timeout uses queue-idle/retry logic with another acquisition call. The other
two investigated results reach the false-return epilogue at `0x59d8ec`.
This description does not generalize every fatal Vulkan error into a safe
recreation attempt.

## Worker result to recreation request

The RTTI attached to the job vtable at `0x88f658` names a lambda inside
`CRenderContextVulkan::QueuePresent`. Its invoke slot at `0x88f690` resolves
to `0x549230`. `QueuePresent` begins at `0x55d770` and constructs this job
with pointers to three stack locals: render-window object, success byte,
and acquisition-output semaphore.

The job invokes acquisition at `0x54924e`, then writes `al` through its
captured success pointer at `0x549257`. A second job/vtable at `0x88f6b0`
is labeled `OnQueuePresent`. Job handles are collected; the call at
`0x55dbff` receives that handle array/count and `ecx=1` before the success
byte is consumed. This is consistent with waiting for job completion. Its
full thread-pool implementation was not independently mapped here.

The requesting code is unambiguous at the local data-flow level:

```text
55dc02  load acquisition-success byte
55dc09  test al,al
55dc0b  jne 55dc30              ; success bypasses recreation
55dc0d  load render-window object
55dc14  test object,object
55dc17  je 55e080              ; no object bypasses recreation
55dc24  call 5a03d0            ; SwapBuffersRecreateSwapchain
```

`0x5a03d0` is anchored by `SwapBuffersRecreateSwapchain` and the message
`Vulkan swapchain recreated succesfully. Attempting to acquire next image...`.
Its own guards require an existing swapchain and the checked device byte
`+0x4d6f` to be zero. At `0x5a043e` it calls update `0x59ff40` with the
stored requested descriptor (`window+0x18`). That routine recopies requested
state into effective state, drains relevant work, moves the old chain out of
the active member, and calls initialization `0x59e070` at `0x5a0160`.

Initialization queries fresh surface capabilities at `0x59e28a`, stores the
specified extent at window `+0x1b8`, limits the refreshed effective descriptor
to that extent, and creates a swapchain at `0x59f031`. Thus a request of 1440
can become effective 1440 after recreation against a current 1440 surface.
The initial constructor calls the same initialization routine; this API call
site alone does not identify which caller requested initialization.

The native-size update routine at `0x5a0690` remains another possible route.
When a chain exists and the scale/flag comparison agrees, its `+0x3d & 3`
test returns early for observed requested flags `2`. A changed native size
therefore need not cause recreation under that static policy. These native
update branches were not directly observed in this capture.

## Presentation handling

At `0x5e4b52`, the presentation routine calls the resolved Vulkan pointer.
The measured Steam overlay contributes an intervening frame but returns to
`0x5e4b54`. A nonzero result enters the diagnostic helper, then compares:

```text
5e55fc  result == OUT_OF_DATE  -> 5e56b8
5e5607  result == SURFACE_LOST -> 5e56b8
5e5612  result == SUBOPTIMAL   -> 5e56b8
```

That shared target copies command `+0x48` to queue `+0x530` and rejoins the
normal post-presentation continuation. The `VK_SUCCESS` path also makes
this copy at `0x5e4b8f`. Later submission code consumes/moves this queue state.
No distinct SUBOPTIMAL-versus-OUT_OF_DATE rebuild request was found in this
local handler. This does not rule out effects elsewhere in the engine.

## Live binding and controlled recovery

One opening used the unchanged SDL probe and the new optional path observer.
PID `16424`, start ticks `51656`, was bound to private trial `trial-nu9i4kkk`.
The user reported the band, then confirmed home outside queue/match. By the
user's established association this also confirms misaligned clicks; no
numeric displacement was measured. No Apply or video-setting change was used.

| State | Before external cycle | After external cycle |
| --- | --- | --- |
| External client/native-event pair | 3440 x 1440 | 3440 x 1440 |
| Requested descriptor | 3440 x 1440 | 3440 x 1440 |
| Effective descriptor | 3440 x 1403 | 3440 x 1440 |
| Stored surface extent | 3440 x 1403 | 3440 x 1440 |
| Engine selected coordinate pair | 3440 x 1403 | 3440 x 1440 |
| Requested/effective flag bytes | 2 / 2 | 2 / 2 |
| User observation | Band, with associated input defect | Image and clicks corrected |

The baseline was frozen before intervention. Each state sampler verified
process/start identity, native-window association, installed hashes and its
mapped-code samples, then read 574 bytes without game calls or writes. An
additional eight mapped-code samples covering the acquisition, requesting,
recreation and presentation paths matched disk: 704 bytes read, no writes.
The actual mapped layer hash was also verified.

The first chain recorded 6,270 SUBOPTIMAL presentations and one successful
presentation before its final OUT_OF_DATE result. Its 6,273 successful
acquisitions were followed by one OUT_OF_DATE acquisition. There was no
replacement before the external intervention.

| Observed return / operation | Relative to first OUT_OF_DATE presentation | TID | Renderer return site |
| --- | --- | --- | --- |
| Presentation OUT_OF_DATE | 0 ms | 16488 | `0x5e4b54` beneath overlay |
| Acquisition OUT_OF_DATE | 4.563 ms | 16431 | `0x59d866` |
| Fresh capabilities 3440 x 1440 | 18.773 ms | 16424 | `0x59e28c` |
| Replacement creation begins | 19.002 ms | 16424 | `0x59f033` beneath overlay |
| Replacement creation completes | 24.716 ms | 16424 | same site |

Times use monotonic API completion/begin timestamps, not exact delivery of
the window-manager request. The initial successful acquisition was on the
main TID; the failing acquisition was on worker TID 16431. Presentation was
on TID 16488. This is measured thread attribution, not direct observation of
the success-byte transfer between those threads.

The helper performed one attempt and sent three EWMH requests: remove, add,
and a restoration add. The client temporarily moved to `(0,32)` while its
sampled dimensions stayed 3440 x 1440. External controlled attributes were
restored; the parent changed to root while the same WM continued managing
the viewable window. Therefore this was not a return-code-only intervention.

The replacement acquired/presented successfully. It also presented transient
SUBOPTIMAL results at 1440 before returning to SUCCESS. The user confirmed
both corrected image and aligned clicks in the same process. This opening
and this attempt remain separate from all earlier diagnostic/workaround counts.

## Observer calibration and limits

The new layer SHA-256 is
`598b4e77329e6cdeb17a918bf15e703231a479fe38f8e6fe80ecad5ee46c01b9`;
feature marker `bounded_unwind_v1`. The existing frame counters are preserved.
Paths are optional and record capability/creation calls plus the first frame
result and later result changes. Each path is bounded to 16 unwind frames,
uses an independently obtained immediate return address as its anchor, and
stores module basenames/relative offsets in private JSONL. Calls with unchanged
results still increment counters but do not produce new paths.

`vulkan_frame_check.py` passed controlled forwarding/output/counter checks on
the host and in sniper, including 19 paths identifying the owned fixture.
Its host GPU check completed eight baseline and eight observed frames and
identified `vkcube` in capability, creation, acquisition and presentation paths.
`vulkan_check.py` passed surface/creation forwarding comparisons on the host
and in sniper with paths disabled. Required glibc versions remain at most 2.17.

Initial sandboxed calibration attempts were retained as failures: the baseline
unobserved `vkcube` exited with SIGSEGV, and sniper could not write its `.ref`
file. Repeating with desktop/runtime access passed. These initial failures
were not attributed to the observer or counted as game tests.

In the game, unwind ended at or shortly beyond the renderer call site, despite
not reaching the array limit. `caller_found=true` establishes the immediate
caller anchor; `unwind_limit_reached=false` does not establish a complete stack.
The full recreation call chain was not recovered dynamically. Unwind/loader
work can change timing. No unattended visual/input defect detector was added;
visual/input verdicts still depend on the user, paired with bounded state reads.

Raw traces, helper reports, code extracts and calibration artifacts remain
under ignored `experiments/sdl_trace/.local/`. The selected JSON preserves
evidence hashes and normalized swapchain identities. No publication was
performed in this round; this project view still has no usable Git metadata.

## Next discriminating test

Prioritize the ordinary acquisition-result path over a presentation-only
SUBOPTIMAL/OUT_OF_DATE comparison. A fresh natural startup recovery, using the
same observer/settings as a retained defective startup, can distinguish:

1. Acquisition returns nonzero at `0x59d866`, followed by recreation: compatible
   with the mapped worker-success route. Log the actual result, including
   SUBOPTIMAL or timeout; do not infer it from presentation.
2. Acquisition remains successful but native/descriptor update requests
   initialization: points toward another update condition. Missing paths are
   insufficient to exclude this, since unchanged results are suppressed.
3. Another caller requests recreation: requires deeper calibrated observation
   of `0x55dc24`, the success-byte write/read, and `0x59ff40` callers.

To prove that exact executed handoff, first calibrate an observer able to
record those points without relying on the incomplete vendor unwind. Do not
claim that API stacks alone close that gap. A replacement after an external
cycle does not establish the spontaneous startup trigger, the origin of the
transient 1403 surface, a permanent fix, or blame for SDL/the driver/Source 2.

The Dota process was left open after recovery with diagnostic `-insecure`
arguments. Its existing temporary Steam launch prefix was preserved. Restore
ordinary launch options before normal play; no automatic correction was added.
