// Use the packet driver shipped by audiojs's libvorbis dependency.
import { Decoder } from "../../node_modules/@wasm-audio-decoders/ogg-vorbis/src/OggVorbisDecoder.js";
import { codecBytes } from "./description.js";

// The upstream packet driver copies each header or packet into a 128 KiB buffer.
const PACKET_LIMIT = 128 * 1024;

function headers(description) {
  const bytes = codecBytes(description);
  if (bytes[0] !== 2) throw new Error("Vorbis decoder configuration lacks the three Xiph-laced headers.");
  let offset = 1;
  const sizes = [0, 0];
  for (let i = 0; i < sizes.length; i++) {
    for (;;) {
      if (offset >= bytes.length) throw new Error("Vorbis header lacing is truncated.");
      const size = bytes[offset++];
      sizes[i] += size;
      if (size !== 255) break;
    }
  }
  const result = [bytes.subarray(offset, offset + sizes[0]), bytes.subarray(offset + sizes[0] + sizes[1])];
  for (const [i, header] of result.entries()) {
    if (header[0] !== [1, 5][i] || String.fromCharCode(...header.subarray(1, 7)) !== "vorbis"
      || header.length > PACKET_LIMIT) {
      throw new Error("Vorbis identification or setup header is malformed or oversize.");
    }
  }
  return result;
}

export async function open(config) {
  const setup = headers(config.description);
  const decoder = new Decoder();
  await decoder.ready;
  try {
    // The packet driver supplies an empty comment header, which has no effect on samples.
    for (const header of setup) decoder.sendSetupHeader(header);
    decoder.initDsp();
  } catch (error) {
    decoder.free();
    throw error;
  }
  return {
    decode(packet) {
      if (packet.byteLength > PACKET_LIMIT) throw new Error(`Vorbis packet exceeds ${PACKET_LIMIT} bytes.`);
      return decoder.decodePackets([packet]);
    },
    free: decoder.free,
  };
}
