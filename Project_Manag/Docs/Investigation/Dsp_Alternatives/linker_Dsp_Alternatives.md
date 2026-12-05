# linker_Dsp_Alternatives

The two finished comparisons from before the voice workflow (2026-10-22): an outside DSP library against our own chain, and our own missing stages built as toggleable code. Both fed the voice workflow's chain E; neither is an option on its own any more. The SoundCraft backend has its own folder beside this one.

## Docs

- [Pedalboard and pyloudnorm DSP comparison](pedalboard_Dsp_Comparison.md): measured timing and loudness numbers for the hand-rolled chain against Spotify's Pedalboard library plus ITU-R BS.1770 loudness normalization, on real speech from this repo, and why it was rejected after listening. Closed.
- [Experimental Python chain](experimental_Python_Chain.md): the six missing or contested stages (corrective, presence and air EQ, de-esser, gentle compressor, LUFS normalization) as independently toggleable code in `src/audio_enhancement/experimental/`, and the toggle page used to judge them. Its stages now live in `src/audio_enhancement/stages/` and run in the default voice chain.
