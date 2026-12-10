# SoundCraft Built-in Plugins

The built-in plugins that matter for voice and audio cleanup, and where their parameters are defined. Checked on v0.21.0. How to insert them is in [SoundCraft](soundcraft.md).

## Finding a plugin's parameters

`soundcraft-cli plugins` lists ids, display names and categories, not parameters. Each plugin's parameter table (id, label, range, default, unit) is a `ParamInfo` array in the managed clone's `crates/dsp/src/plugins/`:

| File | Plugins |
|---|---|
| `dynamics.rs` | `compressor`, `expander_gate`, `de_esser`, `maximizer` |
| `eq.rs` | `eq_1band`, `eq_7band` |
| `strip.rs` | `channel_strip` |
| `harmonic.rs` | `saturator`, `lofi`, `rectifier`, `subharmonic` |
| `utility.rs` | `gain`, `trim`, `dc_offset_removal` |

## For voice work

- `eq_7band`: switchable-slope high-pass and low-pass, low shelf, three parametric mids, high shelf.
- `compressor`: soft knee, real exponential attack and release, optional sidechain high-pass and lookahead, a limiter mode, makeup gain, dry/wet mix.
- `de_esser`: dynamic EQ that dips a high shelf while sibilance triggers it. It acts broadly: in one A/B it lowered 5 to 8 kHz by about 7 dB and 8 to 12 kHz by about 8 dB, which dulls a voice. Raise its frequency or lower its depth if the result sounds dark.
- `expander_gate`: downward expander with hold, for breaths and room tone between phrases.
- `channel_strip`: input trim, gate, compressor, 3-band EQ with high-pass, and output, in one insert. Same DSP as the separate plugins.
- `saturator`: smooth tanh waveshaper; its asymmetry control adds even harmonics. A light setting is a warmth option.
- `maximizer`: lookahead brickwall limiter. Its ceiling is sample-peak only; see [Traps and limits](traps.md).
