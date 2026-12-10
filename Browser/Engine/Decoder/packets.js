import { AudioSample, CustomAudioDecoder, registerDecoder } from "mediabunny";

const loaders = {
  flac: () => import(new URL("./Decoders/flac.js", import.meta.url)),
  opus: () => import(new URL("./Decoders/opus.js", import.meta.url)),
  vorbis: () => import(new URL("./Decoders/vorbis.js", import.meta.url)),
};

// Each render owns its Worker. Only register a decoder after this track's native probe fails.
export async function registerPacketDecoder(codec) {
  const load = Object.hasOwn(loaders, codec) && loaders[codec];
  if (!load) return false;
  const { open } = await load();
  registerDecoder(class PacketDecoder extends CustomAudioDecoder {
    static supports(candidate) { return candidate === codec; }

    async init() { this.decoder = await open(this.config); }

    decode(packet) {
      const { errors, sampleRate, samplesDecoded, channelData } = this.decoder.decode(packet.data);
      if (errors.length) {
        throw new Error(`${codec} packet at ${packet.timestamp.toFixed(3)} s: ${errors[0].message}.`);
      }
      if (samplesDecoded === 0) return;
      const channels = this.config.numberOfChannels;
      if (sampleRate !== this.config.sampleRate || channelData.length !== channels) {
        throw new Error(`${codec} decoded ${sampleRate} Hz / ${channelData.length} channels, expected ${this.config.sampleRate} Hz / ${channels} channels.`);
      }
      const data = new Float32Array(samplesDecoded * channels);
      for (let channel = 0; channel < channels; channel++) {
        data.set(channelData[channel], channel * samplesDecoded);
      }
      this.onSample(new AudioSample({
        data, format: "f32-planar", numberOfChannels: channels, sampleRate, timestamp: packet.timestamp,
      }));
    }

    flush() {}

    close() { this.decoder?.free(); }
  });
  return true;
}
