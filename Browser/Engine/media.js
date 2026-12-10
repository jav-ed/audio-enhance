import { checkSpace } from "./storage.js";

export const RATE = 48_000;
// 48 speech frames, 24 BS.1770 steps, 240 inference hops.
export const BLOCK = 115_200;
const MAX_WAV_SAMPLES = Math.floor((0xffffffff - 60) / Float32Array.BYTES_PER_ELEMENT);

export async function isWave(file) {
  const prefix = new Uint8Array(await file.slice(0, 12).arrayBuffer());
  const text = String.fromCharCode(...prefix);
  return /\.(wav|wave)$/i.test(file.name)
    || (["RIFF", "RF64", "RIFX"].includes(text.slice(0, 4)) && text.slice(8, 12) === "WAVE");
}

function* waveBlocks(reader) {
  for (;;) {
    const samples = reader.read(BLOCK);
    if (samples.length === 0) break;
    yield samples;
  }
}

function checkWaveLength(samples) {
  if (samples > MAX_WAV_SAMPLES) {
    throw new Error(`Decoded audio has ${samples} samples. A 32-bit WAV can hold ${MAX_WAV_SAMPLES} mono samples. Split the input into shorter takes.`);
  }
}

class MonoStaging {
  constructor(dsp, raw, rate, fileName) {
    this.dsp = dsp;
    this.raw = raw;
    this.rate = rate;
    this.fileName = fileName;
    this.inputCount = 0;
    this.peak = 0;
    this.pendingCount = 0;
    if (rate !== RATE) {
      this.converter = new dsp.SampleRateConverter(rate);
      this.pending = new Float32Array(dsp.resample_block());
    }
  }

  append(samples) {
    if (samples.length === 0) return;
    checkWaveLength(this.raw.length + samples.length);
    this.peak = Math.max(this.peak, this.dsp.plausible_peak(samples, this.fileName));
    this.raw.append(samples);
  }

  push(samples) {
    this.inputCount += samples.length;
    if (!this.converter) {
      this.append(samples);
      return;
    }
    let offset = 0;
    while (offset < samples.length) {
      const count = Math.min(samples.length - offset, this.pending.length - this.pendingCount);
      this.pending.set(samples.subarray(offset, offset + count), this.pendingCount);
      this.pendingCount += count;
      offset += count;
      if (this.pendingCount === this.pending.length) {
        this.append(this.converter.push(this.pending));
        this.pendingCount = 0;
      }
    }
  }

  finish() {
    if (!this.converter) return;
    try {
      const target = Math.round(this.inputCount * RATE / this.rate);
      this.append(this.converter.push(this.pending.subarray(0, this.pendingCount))
        .subarray(0, target - this.raw.length));
      while (this.raw.length < target) {
        const tail = this.converter.push(new Float32Array(0));
        if (tail.length === 0) throw new Error(`Resampling ${this.rate} Hz stalled at sample ${this.raw.length} of ${target}.`);
        this.append(tail.subarray(0, target - this.raw.length));
      }
    } finally {
      this.converter.free();
    }
  }
}

export async function decodeFile(file, dsp, format, raw, report) {
  let staging;
  let rate;
  let expected;
  if (format.wave) {
    const reader = new FileReaderSync();
    const wave = new dsp.WaveInput(
      (start, count) => new Uint8Array(reader.readAsArrayBuffer(file.slice(start, start + count))), file.name);
    try {
      rate = wave.rate();
      expected = Math.round(wave.frames() * RATE / rate);
      staging = new MonoStaging(dsp, raw, rate, file.name);
      checkWaveLength(expected);
      await checkSpace(expected);
      for (const block of waveBlocks(wave)) staging.push(block);
    } finally {
      wave.free();
    }
  } else {
    await format.decoder.decodeAudioTrack(file, dsp.mono, async (sampleRate, duration) => {
      rate = sampleRate;
      staging = new MonoStaging(dsp, raw, rate, file.name);
      if (duration !== null) {
        expected = Math.round(duration * RATE);
        checkWaveLength(expected);
        await checkSpace(expected);
      }
    }, (block, sampleRate) => {
      if (sampleRate !== rate) {
        throw new Error(`'${file.name}' changed sample rate from ${rate} to ${sampleRate} Hz. Convert it to a fixed-rate WAV.`);
      }
      staging.push(block);
      if (raw.length % (RATE * 5) < block.length) {
        report("decoding", { audioSeconds: raw.length / RATE });
      }
    });
  }
  staging.finish();
  if (raw.length < RATE * 0.4) {
    throw new Error(`'${file.name}' contains ${(raw.length / RATE).toFixed(3)} s of decoded audio. Choose at least 0.400 s of speech.`);
  }
  await checkSpace(raw.length * 14 / 18);
  return { divisor: Math.max(1, staging.peak), sourceRate: rate, samples: raw.length };
}
