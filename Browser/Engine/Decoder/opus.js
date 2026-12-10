import { createOpusDecoder } from "@audio/decode-opus/core";
import { codecBytes } from "./description.js";

function options(config) {
  const channels = config.numberOfChannels;
  const sampleRate = config.sampleRate;
  if (!config.description) return { channels, sampleRate };
  const head = codecBytes(config.description);
  if (head.length < 19 || String.fromCharCode(...head.subarray(0, 8)) !== "OpusHead" || head[9] !== channels) {
    throw new Error("Opus decoder configuration lacks an OpusHead matching the channel count.");
  }
  const gain = new DataView(head.buffer, head.byteOffset, head.byteLength).getInt16(16, true);
  const format = { channels, sampleRate, outputGain: gain };
  // Mediabunny's Ogg and Matroska timestamps already account for pre-skip.
  if (head[18] === 0) return format;
  if (head[18] !== 1 || head.length < 21 + channels) {
    throw new Error(`The Opus packet decoder does not handle channel mapping family ${head[18]}.`);
  }
  return { ...format, streamCount: head[19], coupledStreamCount: head[20], channelMappingTable: head.subarray(21, 21 + channels) };
}

export async function open(config) {
  const format = options(config);
  const decoder = await createOpusDecoder();
  try {
    decoder.configure(format);
  } catch (error) {
    decoder.free();
    throw error;
  }
  return { decode: (packet) => decoder.decodeFrames([packet]), free: () => decoder.free() };
}
