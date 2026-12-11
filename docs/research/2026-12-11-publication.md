# 2026-12-11: verified GitHub publication

The operator requested documentation of all completed work, publication to
GitHub and explicit completion marks in FSD. The
[completed-work record](2026-12-11-progress-summary.md),
[portable checkpoint](2026-12-11-session-checkpoint.md) and
[FSD](../../FSD.md) retain results, limits and the next discriminating task.

## Published package and remote verification

- Repository: [Mayezer/linux_display_fix](https://github.com/Mayezer/linux_display_fix), branch `main`.
- Previous head: `30857293c1b0cc3a31132ee7654de929a15cdf5d`.
- Published package: [`055829b656dcc7d46159b69062b33135237335ce`](https://github.com/Mayezer/linux_display_fix/commit/055829b656dcc7d46159b69062b33135237335ce).
- Package tree: `7cae7a122dec38b68332f5c9f0e1ff3602df9cb7`.
- Reviewed changes: **37 files**, with no deletions.
- GitHub ref and Git commit/tree matched the reviewed clone.
- All **100 repository blobs**, their paths and modes matched the local Git
  tree. Every one of the 37 changed files also matched its prepublication
  reviewed content's Git blob ID.
- Publication used a normal fast-forward SSH push after the connector's Git-data
  write returned HTTP 403, “Resource not accessible by integration.” The root
  workspace's unusable `.git` was preserved; an isolated clone retained the
  existing remote history. No force push was used.

Verification took place after the package reached GitHub. This receipt and the
FSD's completed-publication mark are added in a subsequent documentation commit;
the package ID above is the verified evidence commit, not a claim that it
contains this later receipt. Re-identify current remote head on resumption.

## Validation and publication boundary

The 51 existing unit tests passed during publication preparation
(`python3 -m unittest discover -s experiments -p 'test_*.py'`, 2.304 seconds).
All eight new selected JSON files parsed, changed Python files parsed, local
Markdown targets existed, and staged `git diff --check` passed. Current source
hashes in D/E, decision preparation, native-v2 calibration and selector records
matched their source files. Earlier pre-v2 source hashes remain historical
revisions; they were not relabeled as the current code.

The existing reports retain the actual host/sniper, SDL, Vulkan/GPU, GDB and
native-fixture calibration outcomes and limitations. These hardware/debugger
experiments were not rerun merely to publish documentation. No Dota launch or
settings change was performed in the publication task.

Only reviewed public Markdown, selected normalized JSON and diagnostic sources
were included. The content review found no personal home paths, Steam account
IDs, credentials or sampled runtime addresses in this package. The source
constant `0x7fffffffffff` is a fixture address bound, not an observed pointer.
Raw traces, full video snapshots, newly captured screenshots, compiled probes,
vendor extracts, private helpers, local reply records and `AGENTS.md` remain
excluded. Existing public artifacts were preserved.

P1/P2 are observed in the recorded path-B pair. P3-D/E and the calibration steps
are completed observations, while **P3 remains partial**: the executed natural
recovery caller, native-transition actor and final component attribution remain
open. P4, a permanent fix and the MVP are pending. Historical workaround counts
are unchanged. No upstream Valve message was sent.

## Reviewed changed-file manifest

The blob IDs below were compared with GitHub's recursive tree after publication.
A later completion-record commit changes some overview documents; the IDs here
continue to describe the package commit linked above.

| Reviewed file | Published Git blob ID |
| --- | --- |
| [CHANGELOG.md](../../CHANGELOG.md) | `9bb1316fa1c13102f8bf78840513db9df1894515` |
| [FSD.md](../../FSD.md) | `10d0c936eb60140b9c965e25174672762f1eb5a1` |
| [README.md](../../README.md) | `c2a41c1f48811e80e5b1cd05efd68c2085a46639` |
| [docs/public/ROADMAP.md](../../docs/public/ROADMAP.md) | `f7a33fcbe579a2171ea0df8c3a0037be3db1339f` |
| [docs/research/2026-12-09-vulkan-frame-outcomes.md](../../docs/research/2026-12-09-vulkan-frame-outcomes.md) | `9ec1b76f082af8b2d231701a0d5e6bf4c5ce0efd` |
| [docs/research/2026-12-10-resolution-selector-static.md](../../docs/research/2026-12-10-resolution-selector-static.md) | `617e8f90718a7bb879683bafc77b79a0937870b1` |
| [docs/research/2026-12-10-session-checkpoint.md](../../docs/research/2026-12-10-session-checkpoint.md) | `4690f654d2a4a7ccdc030579683ebcfe5a7325d1` |
| [docs/research/2026-12-11-native-control-pair-results.json](../../docs/research/2026-12-11-native-control-pair-results.json) | `f981a552e39e7c534d7af4fc91087b603c2fb67a` |
| [docs/research/2026-12-11-native-control-pair.md](../../docs/research/2026-12-11-native-control-pair.md) | `09f15a6492e92253b2822067c6c7f5e8da7a12b4` |
| [docs/research/2026-12-11-native-decision-live-results.json](../../docs/research/2026-12-11-native-decision-live-results.json) | `7f5090d892785d162fa93ffa4acdac9fcf3087c8` |
| [docs/research/2026-12-11-native-decision-live.md](../../docs/research/2026-12-11-native-decision-live.md) | `99025b2e26de5082fec33384f3a6accfea2190bb` |
| [docs/research/2026-12-11-native-decision-preparation-results.json](../../docs/research/2026-12-11-native-decision-preparation-results.json) | `f52398cb4b21e60aadf309c4f2ffe15fcda1db32` |
| [docs/research/2026-12-11-native-decision-preparation.md](../../docs/research/2026-12-11-native-decision-preparation.md) | `773ee260dad12468452989779e9278d08fe8b254` |
| [docs/research/2026-12-11-native-query-calibration-results.json](../../docs/research/2026-12-11-native-query-calibration-results.json) | `c0ce85c78b3ae5ca5d202be2da81593f34ad0dff` |
| [docs/research/2026-12-11-native-query-calibration.md](../../docs/research/2026-12-11-native-query-calibration.md) | `4b17b80ff4271aaf203c5daec25512a39a08f172` |
| [docs/research/2026-12-11-p3-native-protocol.md](../../docs/research/2026-12-11-p3-native-protocol.md) | `d8651d59cd1211b327ad40601a1eb27fe4be5ad2` |
| [docs/research/2026-12-11-p3-native-results.json](../../docs/research/2026-12-11-p3-native-results.json) | `f9a31793c2b012a0d0249f3dcb7d124fca0b82d1` |
| [docs/research/2026-12-11-p3-native-timing.md](../../docs/research/2026-12-11-p3-native-timing.md) | `5f8b90639cca19587957569aa47004a87c63fc34` |
| [docs/research/2026-12-11-p3-unattended-results.json](../../docs/research/2026-12-11-p3-unattended-results.json) | `4b767e78590364c75c0662e15e4ec7eb177cf05c` |
| [docs/research/2026-12-11-p3-unattended.md](../../docs/research/2026-12-11-p3-unattended.md) | `0fdfc30f984e3cf7becb730787af4cf25eff7327` |
| [docs/research/2026-12-11-pending-descriptor-offline.md](../../docs/research/2026-12-11-pending-descriptor-offline.md) | `ec4535bb2922865a69c5bdbd6a9343954051a026` |
| [docs/research/2026-12-11-progress-summary.md](../../docs/research/2026-12-11-progress-summary.md) | `9e8849a68ad6b352dcd0b292c67df887fef7028e` |
| [docs/research/2026-12-11-selector-p1-pair-results.json](../../docs/research/2026-12-11-selector-p1-pair-results.json) | `1386d501550b36932a1962f2df5432348ec3ffbf` |
| [docs/research/2026-12-11-selector-p1-pair.md](../../docs/research/2026-12-11-selector-p1-pair.md) | `80b1b709c943d9ad5fb934b8d7c6edd21a9eb9b0` |
| [docs/research/2026-12-11-selector-retry-results.json](../../docs/research/2026-12-11-selector-retry-results.json) | `e9cfc6689b27aba62ded921a90005e912f3e5fb6` |
| [docs/research/2026-12-11-selector-retry.md](../../docs/research/2026-12-11-selector-retry.md) | `855c13520d4958efe468b56a826395ccdef2daae` |
| [docs/research/2026-12-11-session-checkpoint.md](../../docs/research/2026-12-11-session-checkpoint.md) | `7ba2e2d1b8877da60afa603457b48e8d55e430ed` |
| [experiments/README.md](../../experiments/README.md) | `b45fb8f66812c1498a23024d93b905b5c19a90b2` |
| [experiments/sdl_trace/README.md](../../experiments/sdl_trace/README.md) | `509f92ebff4c7ce238d89209f491ab7e75cdb369` |
| [experiments/sdl_trace/decision_check.py](../../experiments/sdl_trace/decision_check.py) | `54f662b15f1c039505b00b83296e3e701ce80506` |
| [experiments/sdl_trace/decision_fixture.c](../../experiments/sdl_trace/decision_fixture.c) | `3639cbb1cbca5816a42a3bc8052acf9a184ddebe` |
| [experiments/sdl_trace/internal_trace.gdb.py](../../experiments/sdl_trace/internal_trace.gdb.py) | `7ce3c2b60f05743c9a5f248680827a5e816c7bde` |
| [experiments/sdl_trace/native_check.py](../../experiments/sdl_trace/native_check.py) | `669c0856f49a98be406fc98b1d9ea03557052295` |
| [experiments/sdl_trace/native_round.py](../../experiments/sdl_trace/native_round.py) | `7f88e13b17a598370c5235552acab27f7e3baec0` |
| [experiments/sdl_trace/native_watch.py](../../experiments/sdl_trace/native_watch.py) | `a0760fcb52540631e152cc582c1446db5bac3bff` |
| [experiments/sdl_trace/selector_trace.gdb.py](../../experiments/sdl_trace/selector_trace.gdb.py) | `6618d991fe1ab00fb4cda0c9abebb7ba3727ec2f` |
| [experiments/sdl_trace/vulkan_frame_check.py](../../experiments/sdl_trace/vulkan_frame_check.py) | `cff0d191d79de52a8aa97509ead7fc717bb745bd` |
