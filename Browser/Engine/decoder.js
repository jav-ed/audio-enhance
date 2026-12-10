import { ADTS, FLAC, MATROSKA, MP3, MP4, OGG, QTFF, WEBM, AudioSampleSink, BlobSource, Input } from "mediabunny";
import { registerPacketDecoder } from "./Decoder/packets.js";

const FORMATS = [MP3, MP4, QTFF, ADTS, OGG, FLAC, WEBM, MATROSKA];
const FRAME_BLOCK = 16_384;
const FIX = "Use audio-enhance on the command line, or export the first audio track as mono or stereo PCM WAV.";

export async function decodeAudioTrack(file, mono, start, push) {
  const source = new BlobSource(file, { maxCacheSize: 4 * 1024 * 1024 });
  const input = new Input({ source, formats: FORMATS });
  try {
    // Match ffmpeg's 0:a:0 ordering for recordings with more than one audio stream.
    const [track] = await input.getAudioTracks();
    if (!track) throw new Error("The container has no audio track.");
    const rate = await track.getSampleRate();
    const channels = await track.getNumberOfChannels();
    if (channels !== 1 && channels !== 2) throw new Error(`The first audio track has ${channels} channels.`);
    const codec = await track.getCodec();
    if (!(await track.canDecode()) && !(codec && await registerPacketDecoder(codec))) {
      throw new Error(`This browser cannot decode codec '${codec ?? await track.getInternalCodecId()}' on the first audio track.`);
    }
    await start(rate, await track.getDurationFromMetadata());
    for await (const sample of new AudioSampleSink(track).samples()) {
      try {
        if (sample.numberOfChannels !== channels) {
          throw new Error(`Channel count changed from ${channels} to ${sample.numberOfChannels}.`);
        }
        // Decode from the first presentation sample, discarding negative encoder priming.
        let first = Math.max(0, Math.round(-sample.timestamp * sample.sampleRate));
        while (first < sample.numberOfFrames) {
          const frameCount = Math.min(FRAME_BLOCK, sample.numberOfFrames - first);
          const data = new Float32Array(frameCount * channels);
          sample.copyTo(data, { planeIndex: 0, format: "f32", frameOffset: first, frameCount });
          push(channels === 1 ? data : mono(data, channels, file.name), sample.sampleRate);
          first += frameCount;
        }
      } finally {
        sample.close();
      }
    }
  } catch (error) {
    throw new Error(`Cannot decode '${file.name}': ${error.message ?? error} ${FIX}`);
  } finally {
    input.dispose();
  }
}
