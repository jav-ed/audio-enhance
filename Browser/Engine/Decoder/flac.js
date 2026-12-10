// Use the packet driver shipped by audiojs's libFLAC dependency. Mediabunny owns framing.
import { Decoder } from "../../node_modules/@wasm-audio-decoders/flac/src/FLACDecoder.js";
import { codecBytes } from "./description.js";

export async function open(config) {
  const description = codecBytes(config.description);
  if (description.length < 42 || String.fromCharCode(...description.subarray(0, 4)) !== "fLaC"
    || (description[4] & 127) !== 0 || description[5] !== 0 || description[6] !== 0 || description[7] !== 34) {
    throw new Error("FLAC decoder configuration lacks a fLaC STREAMINFO block.");
  }
  const bitDepth = (((description[20] & 1) << 4) | (description[21] >> 4)) + 1;
  if (![8, 16, 24, 32].includes(bitDepth)) {
    throw new Error(`The FLAC packet decoder does not handle ${bitDepth}-bit samples.`);
  }
  // libFLAC consumes one unit per call. Present just STREAMINFO as the last metadata block.
  const header = description.slice(0, 42);
  header[4] = 128;
  const decoder = new Decoder();
  await decoder.ready;
  try {
    const { errors } = decoder.decodeFrames([header]);
    if (errors.length) throw new Error(`FLAC STREAMINFO: ${errors[0].message}`);
  } catch (error) {
    decoder.free();
    throw error;
  }
  return { decode: (packet) => decoder.decodeFrames([packet]), free: decoder.free };
}
