# audio-enhance

An offline command-line tool that cleans up a spoken voice: in WAV recordings, and in videos, where it replaces the audio and leaves the picture untouched. One Rust binary, no cloud, no account. It also measures a result against a goal (`analyze`) and builds a listening page to compare versions blind (`compare`).

- **Documentation:** [audio-enhance.javedab.com](https://audio-enhance.javedab.com/docs)

It is made for speech. It is **not** for singing or Quran recitation: its noise model fades a held note while it is still held ([why](Project_Manag/Docs/Investigation/Noise_Model/recitation_Test.md)).

## Listen

Hear it on the docs site: [two takes with street traffic, an air conditioner, rain and mains hum mixed in, before and after `--denoise`](https://audio-enhance.javedab.com/docs/guides/listen), switching at the same moment and the same loudness. The full docs are at [audio-enhance.javedab.com](https://audio-enhance.javedab.com).

One take of 31 seconds, recorded at home with a USB microphone, measured with `audio-enhance analyze` in version 0.2.1.

| Version | Command | Loudness | Noise in the pauses |
| --- | --- | --- | --- |
| as recorded | | -14.7 LUFS, peaks over 0 dB | -41.2 dB |
| denoised | `audio-enhance take.wav --denoise` | -16.2 LUFS, -1.02 dBTP | -55.9 dB |
| denoised, fast model | `audio-enhance take.wav --denoise --fast` | -16.2 LUFS, -1.02 dBTP | -54.5 dB |
| voice chain only | `audio-enhance take.wav --no-denoise` | -16.1 LUFS, -1.02 dBTP | -37.9 dB |

The pause figure compares quiet 400 ms windows with the median level of the take. Lower numbers mean quieter pauses.

## What it does

With `--denoise`, in this order:

1. Levels the take to -23 LUFS, the level the noise model works at.
2. Removes noise with DPDFNet-8 (or the smaller DPDFNet-2 with `--fast`, 2 to 3 times faster), at most 18 dB.
3. Gives the voice its own tone back: the model dulls it above about 600 Hz, so the take's spectrum before the model is matched again.
4. Cuts low rumble at 70 Hz so it does not interfere with pause detection.
5. Lowers pauses by up to 10 dB.
6. Applies gentle compression and de-essing, adds presence and air, then aims for -16 LUFS with a -1 dBTP true-peak ceiling (`--target-lufs -14` for louder).

`--no-denoise` runs steps 1, 4 and 6. Every value and the reason for it are in the [docs](Project_Manag/Docs/doc_Start.md), including what was tried and rejected.

## Install

Linux, x86_64. Needs a Rust toolchain, `git`, `curl`, `sha256sum`, and for videos `ffmpeg`, `ffprobe` and `mediainfo`.

```bash
git clone https://github.com/jav-ed/audio-enhance.git
cd audio-enhance
Rust/audio_enhance/install.sh
```

The script builds the binary, installs it to `~/.local/bin/audio-enhance` (keeping the last three versions), downloads the two models once from Hugging Face and checks their SHA-256, and installs the man pages and zsh completion. To update, `git pull` and run it again; the new version should inshallah be in place in a few minutes. Details: [Setup](Project_Manag/Docs/Setup/local_Setup.md).

## Use

```bash
audio-enhance voice.wav --denoise
audio-enhance video.mp4 --denoise --fast
audio-enhance video ./Videos --denoise
audio-enhance analyze 1_Edit/voice.wav --reference voice.wav
cp 1_Edit/voice.wav voice-clean.wav
audio-enhance compare voice-clean.wav --reference voice.wav --out Compare
```

Output goes to `1_Edit/` beside the input; nothing is ever overwritten, and the source stays unless `--delete-source` is given. Denoising needs 48 kHz; videos are decoded at 48 kHz automatically. `audio-enhance --help` and `man audio-enhance` have the rest.

About 3 minutes per 10 minutes of audio on a laptop CPU, 90 seconds with `--fast`.

## Credits

- [DPDFNet](https://huggingface.co/Ceva-IP/DPDFNet) by Ceva, the noise model (Apache-2.0). It is not in this repository; the install script downloads it.
- [HushMic](https://github.com/Fovty/HushMic)'s `hushmic-denoiser` crate, which runs DPDFNet (MIT or Apache-2.0).
- [ONNX Runtime](https://onnxruntime.ai) through [ort](https://github.com/pykeio/ort), and [FFmpeg](https://ffmpeg.org) for video.

## Licence

The whole repository, both Rust packages included, is under the Islamic Software License, Copyleft (ISL-C), version 1.2: [LICENSE](LICENSE). Changed versions that are passed on stay under ISL-C with their source, and its ethical restrictions bind every copy. Shared as it is: it works for us and will inshallah work for you, but no support is promised.
