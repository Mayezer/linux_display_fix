# Temporary workaround status and roadmap

Updated: 2026-12-11.

The current deliverable is a Python startup workaround and an experimental
prototype. Automatic Steam integration has been exercised locally. It is not
the completed MVP and does not establish the cause of the display defect.

The [2026-12-11 completed-work record](../research/2026-12-11-progress-summary.md)
and [FSD](../../FSD.md) preserve the latest progress: manual selector source/branch,
strict native timing observation, and a matched D/E comparison. Both current
cases initially created 1403; only the band-free case replaced it with 1440
after OUT_OF_DATE before debugger work. The same later native policy branch ran
in both. The executed recovery caller and final component attribution remain
open; these diagnostic cases do not change the historical workaround counts.

## Pending workstreams

| Workstream | Status | Expected outcome |
| --- | --- | --- |
| Root-cause investigation | **In progress** | Reproducible explanation of the presentation/input mismatch and evidence isolating the responsible behavior/component. |
| Validation in other environments | **Pending** | Real game trials on documented combinations of distribution, compositor/session, GPU/driver, Steam packaging, and display settings. |
| Requirements engineering | **Pending** | Agreed scope, functional/nonfunctional requirements, failure/recovery behavior, acceptance criteria, and traceability to evidence and tests. |
| MVP development | **Pending** | A product implementation based on those requirements and validated behavior, with its supported scope and acceptance evidence. |

Exploratory notes, this script, and the current test suite are inputs to those
workstreams; they do not mark them complete. Container dependency tests do not
complete validation in other desktop/game environments.

The [SDL event-delivery tests](../research/2026-12-09-sdl-event-delivery.md)
observed final 1440 resize and pixel-size events returned to the application in
both defective and healthy launches. A [later comparison](../research/2026-12-09-vulkan-request-effective-size.md)
measured a current 1440 request alongside an effective 1403 renderer descriptor
in the defective case. A [direct Vulkan trace](../research/2026-12-09-vulkan-swapchain-startup.md)
then observed an initial 1403 swapchain in both outcomes, with a successful
1440 replacement only in the band-free run. The trigger for that replacement
remains unresolved; root cause is not confirmed. A [frame-result follow-up](../research/2026-12-09-vulkan-frame-outcomes.md)
observed persistent SUBOPTIMAL presentation in defective sessions and, during
one controlled fullscreen cycle, OUT_OF_DATE followed by 1440 replacement and
confirmed recovery. The renderer's recreation condition is the next target.

## What is available now

- A temporary single-cycle workaround at Dota startup.
- A one-time Steam launch configuration and an explicit diagnostic-only mode.
- A [41-opening local validation account](RESULTS.md) and 51 passing unit tests.
- [Architecture](ARCHITECTURE.md), [usage instructions](../../README.md), and
  the [detailed validation record](TESTING.md).

## Planned submission to Valve

After the pending investigation and development work, assemble an upstream
package containing:

1. A reproducible problem description and identified cause, separating evidence
   from any remaining hypotheses.
2. Exact environment/build details and startup options relevant to reproduction.
3. Comparative results, methodology, unsuccessful/inconclusive cases, and limits.
4. The temporary workaround mechanism and the prototype source.
5. The requirements/acceptance evidence and what an upstream fix should resolve.

The intended handoff is **cause + solution/workaround + prototype**. The specific
Valve reporting channel and final wording will be selected when that package is
ready. No report to Valve is claimed by this release of the workaround.
