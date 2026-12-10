# User-observed association between the black band and resolution selector

Recorded on 2026-12-10, America/Sao_Paulo. Source: the user's repeated explicit
statements in this investigation. The user says this association had already
been provided before this record; this is the recording/reaffirmation date,
not a claim about when the user first noticed it.

## Established user observation

Location: Dota 2 **Vídeo > Exibição > Resolução**.

| Startup outcome reported by the user | Selected resolution option reported by the user |
| --- | --- |
| Bottom black band present | **Usar configurações avançadas** |
| Bottom black band absent | **Usar resolução atual do meu monitor** |

The user described both associations as occurring every time. Carry this
association forward with attribution to the user; its repeated confirmation
is unnecessary. The separate user-established association between the band
and misaligned clicks continues to apply.

The supplied screenshot identifies this exact resolution selector. In that
image, the current-monitor-resolution option is marked and the advanced
resolution controls are inactive. It is a reference to the relevant control;
the screenshot alone does not timestamp an earlier Vulkan event or establish
the state of every historical launch.

## Interpretation boundaries

This is a user-observed correlation, not proof that selecting the advanced
option causes the initial 1403 extent. The selector could precede the size
divergence or reflect a size/state the engine already retained. Determining
which happens first is a new measurement, not a reason to ask the user for
the association again.

It is distinct from fullscreen/windowed mode and from the rendering-quality
selector that has the same Portuguese label. The installed localization
contains separate tokens: `dota_settings_customresolution` for the advanced
resolution option, `dota_settings_usenativeresolution` for the monitor option,
and `dota_settings_advancedvideosettings` for the other advanced label.
The later [offline selector map](2026-12-10-resolution-selector-static.md)
identifies the inspected `setting.useadvanced` key with the separate rendering
quality group. The resolution radio is populated from a current or staged
descriptor and a desktop-size comparison in the mapped flag-byte-2 paths.
Which descriptor source/branch executed in each game still requires a live
measurement. Keep the user's association independently of that interpretation.

The local agent guide contains the mandatory continuation rule. This note is
linked from the portable checkpoint so it can be included in a later backup.
No remote publication is claimed by saving these local files.
