# linker_Voice_Workflow

The end-to-end workflow that turns a raw spoken-word recording into a file people want to listen to: the goal with measurable pass lines, a diagnosis of our own recording, the options that differ in kind, and measured results. Started 2026-12-04 and written so it can become a blog post. The earlier, tool-by-tool work (SoundCraft, Pedalboard, the experimental stages) is in the sibling docs of `../linker_Investigation.md`. This folder builds on it and draws the conclusion.

## Docs

- [Goal and success criteria](goal.md): what "optimize a recording" means here (clean, warm, clear and crisp, even, right level, still the same person), each with a measured pass line, the -16 LUFS / -1 dBTP delivery target, and why the owner's ears have the final word.
- [Diagnosis of the new-mic recording](diagnosis.md): measured loudness, peaks, tonal balance, noise and bandwidth of `5_Amplification_Check`. Findings: too hot, boomy, dark, mild hiss, full bandwidth. Covers what each finding means for the chain, plus recording advice (lower the gain).
- [Options and recommendation](options.md): what we have, the gaps against the goal, six options (keep default, experimental all-six, extended SoundCraft chain, diagnosis-driven Python chain, generative restoration, hosted service), the recommended option 4 with its exact chain, and the open questions for the owner.
- [Results](results.md): the scorecard of five rendered candidates, the problems it exposed (a high-pass that was really ~200 Hz, now fixed, level-dependent dynamics, inter-sample clipping after peak-normalize, SoundCraft's dull top end), where the listening page lives, and whether the goal was reached. The owner chose E on 2026-12-05.
- [Microphone gain test](gain_Levels.md): four camera takes at gain 0, 3 and 7 and one with the microphone turned away, measured raw and through E. The camera limits at full scale so the knob barely changes the level, the room noise stays the same, and turning the microphone away costs about 10 dB of treble. Recommendation: gain 0, pointed at the mouth. Also the finding that our video downmix adds 3 dB.
