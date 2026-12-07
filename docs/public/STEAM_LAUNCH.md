# Steam startup integration proposal

Status: proposed behavior. No launcher has been implemented or installed, and
Steam launch options have not been changed. The existing correction experiment
still requires explicit manual declarations.

## Project name and description

Keep the repository name `linux_display_fix` and display name **Linux Display
Fix**. The name accommodates the current Dota 2 use case and possible future
Linux game integrations, provided documentation keeps compatibility explicit.

Suggested repository description:

> Experimental Linux utility for recovering Dota 2 display issues, with planned automatic Steam launch integration.

The utility changes window state; it does not redirect rendered output into
Steam. The description must not claim completed automatic startup integration.

## Run on each launch

The proposed entry point is a launcher configured once in Dota 2's Steam
properties: **General → Launch Options**. Steam documents the use of a command
before `%command%` for Linux games, and Valve's runtime guide gives another
wrapper example. [Steam Support](https://help.steampowered.com/en/faqs/view/145A-FE54-F37B-278A),
[Valve runtime guide](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/reporting-steamlinuxruntime-bugs.md#advanced-debugging).

Illustrative future configuration; `ldf-launch` does not exist yet:

```text
"/absolute/path/to/ldf-launch" %command%
```

With the user's optional game argument:

```text
"/absolute/path/to/ldf-launch" %command% -novid
```

The intended flow is:

```text
Steam starts launcher
  → launcher starts one bounded startup helper
  → launcher replaces itself with the original Steam game command
  → helper identifies the new Dota process and window
  → helper waits for validated home eligibility and window readiness
  → one fullscreen cycle, recovery, final technical verification
  → helper closes its resources and exits; game keeps running
```

The launcher must preserve command arguments as an argument vector, including
quoting and paths containing spaces, rather than rebuilding an executable shell
string. Using process replacement avoids keeping a launcher waiting for the
whole match. Steam's normal game command/runtime must remain intact.

The helper must end after success, failure, early game exit, or the startup
deadline. Unknown eligibility ends without correction. It must reject an
already-running Dota instance rather than attaching a new startup correction to
an existing match. One launch must not create duplicate attempts.

## With and without `-novid`

The launcher should forward `-novid` unchanged if supplied and leave it absent
otherwise. It does not need a separate correction algorithm for the two cases.
Logging the option can help label tests, but the option is not a readiness signal.

| Launch case | Proposed behavior |
| --- | --- |
| `-novid` supplied | Forward it and wait for the same validated home/readiness conditions. |
| `-novid` absent | Preserve the normal startup sequence and wait for the same conditions. |
| User skips the introduction manually | React to the observed state rather than a predicted video duration. |
| Slow loading or unavailable eligibility signal | Keep waiting only within the startup deadline, then exit without correcting. |
| Queue, acceptance, loading a match, reconnect, or active session | Do not run the startup cycle. |

Do not implement different fixed sleeps for video and no-video launches.
Window creation, fullscreen, and focus can occur before home is ready. The
current manual experiment's stable-window check does not establish that the
introduction has finished or that matchmaking is inactive.

## Remaining validation

A reliable signal for home outside queue/match/reconnect has **not** been
established. See the [home-signal research](../research/2026-12-07-dota-home-signal.md).
The launch hook is understood; the automatic eligibility detector is the open
dependency. GSI remains a research candidate rather than a verified solution.

The requested one-cycle-per-launch behavior includes healthy launches. It must
use a separate startup scope, not automatically assert the manual pilot's
`--confirm-defect`. Verify healthy and defective outcomes separately.

Before enabling the launcher, test both argument variants, manual intro skip,
slow startup, game exit before readiness, repeated launch requests, uncertain
telemetry, queue/match/reconnect exclusion, and final helper termination.
Technical recovery does not by itself prove visual correction or click alignment.

These are proposed acceptance criteria, not claims that the current code has
already passed them.
