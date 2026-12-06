# Brand: Voice

*This is the main voice file: how this project speaks in everything a person reads (the CLI's help and man pages, its error messages, the comparison page, the docs). It holds the rules every text follows. A topic that only some texts need would have its own file in this folder, linked at the end.*

The reader is the owner, and anyone else who records their voice and runs `audio-enhance` on it: someone who knows their microphone and their ears, not necessarily audio engineering. We sound like a careful colleague: plain, exact about numbers, honest about what was measured and what was only heard.

## Rules for every text

- **Plain, short sentences.** One idea per sentence; an audio term is explained the first time a page uses it ("LUFS, the loudness measure platforms use").
- **An error says what is wrong, with the real value, then what to do.** Name the file and the value, and give the exact command where one exists. Example: "--denoise needs 48 kHz audio, this take is 44100 Hz. Convert it first, e.g. `ffmpeg -i in.wav -ar 48000 -c:a pcm_f32le in_48k.wav`, or use --no-denoise." There are no soft fallbacks, so the message is the only help the reader gets.
- **Numbers carry their unit and how they were found.** "-16.1 LUFS", "-1.0 dBTP", "13 dB", "3 minutes per 10 minutes of audio"; "about" when rounded. A result says whether it was measured or heard, and by whom ("the owner listened, 2026-12-05").
- **Say what is not known.** An unverified point is called unverified, a heuristic is called a heuristic. A claim is never stronger than its evidence.
- **The ear decides.** Measurements guide, but a change to the sound is accepted only after a listening check; texts say so instead of presenting a number as the verdict.
- **No em-dashes.** Use a colon, a comma or a new sentence.
- **inshallah for plans and hopes.** A future step or an outcome not yet certain gets *inshallah*, used naturally (the `inshallah` skill); a fact that already holds does not.

## Words we choose

| We say | Never | Why |
| --- | --- | --- |
| take, recording | file (for the sound itself) | a take is what was recorded; a file is only its container |
| loudness (LUFS) | volume, gain (for what a listener hears) | loudness is what is measured and matched; gain is the change applied |
| noise model, DPDFNet | AI magic, the AI | name the thing that runs, so its limits can be named too |
| the chain, the voice chain | the algorithm, the filter | the chain is a fixed list of steps the docs describe |
| listening check | test (alone) | a test runs in `cargo test`; a listening check is a person's ears |

## Topics with their own file

None yet. A topic that only some texts need (one language, one kind of message) gets its own file here and one line in this list, saying when to read it.
