# Change log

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
