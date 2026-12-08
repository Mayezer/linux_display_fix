# Existing output audit: native Dota dashboard readiness

Date: 2026-12-07. Bounded documentary audit of output already produced.
No game was launched, logging enabled, console command sent, process attached,
or game/Steam configuration changed. The documentary phase did not read local
user logs. The local audit below read selected files in memory and retained only
technical projections, never raw log copies. The user-discarded earlier attempt
was not used as readiness or causal evidence.

## Finding and evidence limits

**No public positive Dota dashboard-ready log contract was found in the checked
Valve documentation and published runtime source.** This is a bounded search
result, not a claim that every build lacks a useful message. The official
[Dota Linux tracker README][dota] asks for diagnostic output; it does not define
a ready-home event. The [Steamworks debugging guide][debug] describes automatic
and opt-in diagnostic logs, without promising Dota UI-state semantics.

| Existing source | Admissible evidence; readiness limit |
| --- | --- |
| `console-linux.txt` | Where the installed launcher uses `srt-logger`, it can contain stdout/stderr routed to that logger, including child output that retains those streams. The generic logger contract does not guarantee that every game message reaches this file. Emitted engine/runtime diagnostics need separate semantic validation. [Source snapshot][srt]. |
| Steam `console_log.txt` | Existing AppID, command, and process records may support launch correlation. Do not equate this file with Dota's own `console.log`, or interpret a Steam launch-completed/window/process message as a rendered, interactive dashboard. No stable field schema or Dota-ready event was found in the checked [Steam debugging documentation][debug]. |
| `gameprocess_log.txt` | Treat any existing process/launch records as Steam bookkeeping for correlation. Process creation, survival, or removal does not establish the game UI state. The checked [Steam documentation][debug] supplies no public dashboard-ready or live-delivery contract for this file. |
| `compat_log.txt` | Existing tool-selection/setup records may help identify the launch environment. Native games also use Steam Linux Runtime, so a compatibility/runtime entry alone does not imply Proton. These records cannot establish a loaded dashboard. [Valve runtime documentation][runtime]. |
| Existing `SteamLinuxRuntime*/var/slr-app*-*.log` | Runtime diagnostics and any redirected child streams, if capture was already enabled. File existence or successful container setup is not a Dota UI assertion. [Valve instructions][runtime]; [source snapshot][srt]. |

The table gives conservative evidence ceilings, not newly specified parser
interfaces. Unrecognized strings containing `ready`, `dashboard`, `connected`,
`SteamAPI_Init`, or a process/container success message remain hypotheses.

## Documented stream and retention constraints

The inspected [Valve-distributed source snapshot][srt] is
`steam-runtime-tools 0.20261007.0`; relevant members are `bin/logger.md`,
`bin/logger-0.bash`, `steam-runtime-tools/logger.c`, and
`subprojects/container-runtime/common/_v2-entry-point`. It was downloaded to
`/tmp` and read, not installed or executed. These are upstream snapshot facts;
the installed client's version, routing, and behavior were not verified here.

- `srt-logger` reads stdin, or pipes a command's stdout and stderr. Sinks and
  severity filters are configurable. Its shell fragment redirects both streams.
- The logger source opens the file in append mode. Default rotation is 8 MiB:
  a file such as `console-linux.txt` becomes `console-linux.previous.txt` and a
  new file is opened. Rotation can be disabled; locking/errors can prevent it.
  This generic contract must not be assigned to Steam's other log writers.
- The file sink processes complete lines, with EOF/buffer-limit handling for
  partial lines. Logger timestamps represent receipt of the first byte of a
  line, not a certified game UI transition. No producer-flush deadline or
  end-to-end freshness guarantee is supplied by this contract.
- `SRT_LOGGER_READY=1` is explicitly the logger-initialization handshake.
  It cannot be promoted to game readiness.
- `_v2-entry-point` uses stderr by default. `STEAM_LINUX_RUNTIME_LOG=1` enables
  a timestamp-named `slr-app<appid>-*.log`; the main-game path redirects both
  stdout/stderr, while setup/batch paths redirect only stderr. Earlier logs for
  that AppID are removed unless keep-logs behavior is selected. The source
  explicitly warns against relying on the entry point's current form.

Valve's current [runtime guide][runtime] identifies sniper as a runtime used by
native Dota and documents opt-in per-app debug capture. It does not imply such
capture exists in this installation. Enabling it is outside this audit.

## Local observations

Four complete Steam snapshots were examined (5,321,790 bytes): `console-linux.txt`,
`console_log.txt`, `gameprocess_log.txt`, and `compat_log.txt`. The last known
successful Dota PID appeared with App ID 570 in process records. That supports
historical launch correlation, not full process-generation binding or UI state.
No Dota process was live during the probe, so current stdout/stderr routing and
emission latency were not measured; no pipe/socket data was consumed.

The allowlisted Dota UI-state enums and selected named UI markers were absent
from these snapshots. Unbound `ready` occurrences were not attributed to a
ready dashboard. `Panorama` mentions were projected as resource/library or
runtime context, not accepted as UI-state events. No per-app runtime log was
found in the narrow runtime search, no matching log in selected app-570 userdata
paths, and no record in the strict current-boot journal query for the known PID.
These limited searches do not prove every build/configuration lacks useful output.

The projection self-check covered whole-word `ready` versus `already`, AppID/PID
boundaries, and no synthetic private strings in output. Raw lines and account IDs
were not exported. No readiness decision, correction, logging flag, console,
new game launch, or persistent collector was introduced.

## Decision

Use already present output only for bounded launch-instance correlation and
diagnostic context. A candidate positive marker would still need a documented
meaning or independent labeled validation across intro/loading/home/queue/
reconnect states, plus timely delivery and association with the current game
instance. Repeated messages, a quiet log, or the absence of errors do not meet
that requirement. Automatic home eligibility remains `unknown`.

[debug]: https://partner.steamgames.com/doc/sdk/api/debugging
[dota]: https://github.com/ValveSoftware/Dota-2/blob/master/README.md
[runtime]: https://github.com/ValveSoftware/steam-runtime/blob/master/doc/reporting-steamlinuxruntime-bugs.md
[srt]: https://repo.steampowered.com/steamrt/pool/main/s/steam-runtime-tools/steam-runtime-tools_0.20261007.0.tar.xz
