# Change log

## 2026-12-09 — Vulkan frame-result and recovery trace

- Extend the temporary layer with selective acquire/present result changes and
  per-swapchain counters; validate controlled returns on host/sniper and eight
  real GPU frames on the host. Surface/lifecycle calibration still passes.
- Retain four openings, including a band-free control that started at 1440.
  Two closed defective sessions kept returning SUBOPTIMAL without replacement.
- Observe one controlled fullscreen cycle in the third defective session:
  OUT_OF_DATE, fresh 1440 queries, successful replacement, corrected renderer
  state, and user-confirmed image/input recovery. Preserve the unresolved
  natural-recreation trigger and component attribution.
- Add a portable session checkpoint, header reconstruction instructions, and
  the pinned read-only renderer-state sampler for resuming from a fresh clone.

## 2026-12-09 — Direct Vulkan startup observation

- Add an optional explicit Vulkan diagnostic layer, calibrated against baseline
  on the host and Steam Linux Runtime using two owned instances/devices.
- Capture actual 1403 surface-capabilities returns and successful initial
  swapchain creation in both defective and band-free launches. Only the latter
  creates a successful 1440 replacement during the recorded interval.
- Preserve the unresolved recreation trigger and instrumentation limits; no
  permanent product change, driver attribution, or workaround count change.

## 2026-12-09 — SDL event-delivery investigation

- Attribute returned events to the InputSystem consumer and trace changed
  app-facing size queries. Compare current requested/effective renderer sizes
  after the game update: the failing request remains 1440 while the effective
  descriptor and stored surface extent remain 1403. Preserve chronology limits.
- Add a temporary, vendor-pinned SDL app-boundary probe with seven owned
  baseline comparisons and Steam Runtime calibration; the existing 51 tests pass.
- Record two defective and one band-free valid game traces. Final 1440 resize
  and pixel-size events reach the app through PeepEvents in all three; the
  measured render height differs between the queried defective/healthy pair.
- Preserve the first failed probe activation separately. Root cause remains
  unresolved; historical workaround counts are unchanged.

## 2026-12-09 — Unattended validation

- Rerun the 51-test suite locally and in disposable Ubuntu, Debian, and Fedora
  containers; dependency loading, CLI checks, and no-display refusal pass.
- Record partial Xvfb/Openbox results: four existing scenarios pass, with the
  WM-specific reframe check failing. Isolate an initial empty-desktop cleanup
  mismatch; four common scenarios also restore desktop/focus with a baseline
  window present. Preserve the failed five-case result.
- Audit all 31 existing startup-cycle reports without adding game openings or
  claiming a root cause. Product source and real-desktop focus remain unchanged.

## 2026-12-08 — Temporary Dota startup workaround

- Add a three-image Steam setup guide with the exact launch-options field and
  a generic command path; include a preview in the main README.
- Record the checked system inventory and invite validation across other
  distributions, desktop sessions, GPUs, and displays.
- Publish the fullscreen startup cycle as a temporary workaround and experimental
  prototype, with root cause and the MVP explicitly pending.
- Run one cycle by default through the Steam launcher, preserving original game
  arguments, process identity, and exit status.
- Preserve read-only inspection through --diagnose-only.
- Reuse target checks, snapshots, transition observation, and recovery validation;
  close helper resources after one attempt.
- Document cloning, one-time Steam setup, normal use, disabling, and reports.
- Catalog 40 comparative openings and one integrated Steam follow-up:
  31/31 healthy with the cycle, and six defects in ten no-cycle openings.
- Record ten cycle trials with -novid verified absent and the 51-test unit suite.
- Keep root-cause investigation, other-environment validation, requirements
  engineering, and MVP development pending, with a future Valve handoff planned.

See [quantified results](docs/public/RESULTS.md),
[Steam usage](docs/public/STEAM_LAUNCH.md), and [roadmap](docs/public/ROADMAP.md).
