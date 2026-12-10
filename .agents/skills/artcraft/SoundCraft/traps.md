# SoundCraft Traps and Limits

Things that fail silently, or that SoundCraft cannot do yet, when it processes audio headlessly. Each entry says what to do instead. The common workflow is in [SoundCraft](soundcraft.md).

## Scripting traps

- **Toggles take numbers, not JSON booleans.** `"hpf_on": true` inside `mix.insert`'s inline `params` was silently ignored on v0.11 (2026-10-22). Set toggles with `1` or `0` through `mix.insert_params`, which errors on unknown names and non-numeric values. When in doubt, confirm with `session.inspect`.
- **A mono source bounces as dual-mono stereo**, because the main bus defaults to stereo. Fold it back to mono yourself when you need a mono file.

## Open upstream gaps (checked 2026-12-04)

- **The maximizer's ceiling is sample-peak, not true-peak** (issue #1443). A `-1` ceiling can still produce inter-sample peaks above -1 dBTP. Check true peak with 4x oversampling afterwards.
- **`file.bounce_mix` cannot normalize to a LUFS target or choose an output sample rate** (issues #873, #872). Do loudness normalization in a separate step.
- **No denoiser or voice isolation built in** (issues #1411, #1217, open requests). Denoise before SoundCraft, for example with DeepFilterNet.
