# Voice Workflow: Microphone Gain Test (2026-12-05)

Which microphone gain setting to record with, measured on four short takes, and two findings the test exposed: the camera limits every take at full scale, and our video reader's downmix adds 3 dB. The listening verdict that chose chain E is in [Results](results.md).

## The takes

Four videos from the camera in `/home/jav/Videos/01_Recordings` (javPc): HEVC video, AAC stereo at 48 kHz, the same microphone signal on both channels. Gain knob at 0, 3 and 7, plus one take at 0 with the microphone turned away. `Scratch/Audio_Comparison/render_Gain_Levels.py` renders the raw take and chain E of each into `Scratch/Audio_Comparison/2026-12-05_Gain_Levels/`, and builds the listening page `Compare/index.html` there.

## Measured (raw takes, channel average)

| Take | LUFS | Samples above 0.9 | Presence | Sibilance | Air | Quietest moment |
|---|---|---|---|---|---|---|
| Gain 0 | -14.7 | 0.22 % | -18.9 | -23.6 | -25.3 | -64.2 dB |
| Gain 3 | -13.9 | 0.41 % | -22.0 | -25.0 | -25.0 | -64.9 dB |
| Gain 7 | -13.4 | 0.43 % | -18.9 | -18.8 | -22.2 | -61.3 dB |
| Gain 0, turned away | -15.5 | 0.11 % | -18.5 | -33.1 | -36.4 | -65.1 dB |

Bands are relative to the 300 to 1200 Hz core of the voice.

- **The knob barely changes the level.** From 0 to 7 the loudness rises by only 1.3 dB, and every take peaks at full scale (1.008 to 1.024). The camera limits the audio at 0 dBFS, and a higher gain only spends more time in that limiter: twice as many samples above 0.9 at gain 7 as at gain 0.
- **The room noise does not change.** The quietest moment is -61 to -65 dB in every take.
- **Turning the microphone away costs about 10 dB of treble** (sibilance and air). E lifts some of it back, but not all.
- **No take has a real pause.** The longest pause is 0.5 to 1.5 s, against the 3 s asked for. The pause-floor criterion then measures word endings, which is why gain 3 (7 % pause time) "fails" it with the same room noise as the others.

## Chain E on each take

E passes every measured criterion on gain 0 and on the turned-away take. On gain 3 and gain 7 it fails only the pause floor, for the reason above. Its level, peak, evenness and band changes are alike on all four takes, because E sets the level before anything else.

## Recommendation

Record at **gain 0**, with the microphone **pointed at the mouth**, and leave the gain alone during a take. A higher gain is not louder after the camera's limiter, it is only limited harder. For the next test take, include two pauses of at least 3 s, so the pause floor measures the room and not word endings.

## Finding: the video downmix adds 3 dB

`src/audio_enhancement/media/video.py` decodes audio with ffmpeg `-ac 1`. For stereo, that sums both channels at -3 dB each, so two equal channels arrive 1.414 times (3 dB) louder than either channel. The WAV path averages the channels instead. The same camera take therefore reaches the pipeline 3 dB hotter as video than as WAV. This is why the 2026-12-04 recording looked like +4.3 dBTP: its real channels peak at full scale too. Chain E is immune because it sets the level first. The default chain's absolute compressor threshold is not, and `audio-enhance analyze` reports true peak 3 dB too high for such a video. Fixed 2026-12-05: `video.py` now decodes the native channels and averages them (`media/audio.py`'s `mix_to_mono`), for processing and for `analyze` alike.
