import { denoise } from "./denoise.js";
import { BLOCK, RATE, decodeFile } from "./media.js";
import { openModel } from "./model.js";
import { makeJob, openPcm, openWave } from "./storage.js";

function forBlocks(total, blockSize, callback) {
  for (let start = 0; start < total; start += blockSize) {
    callback(start, Math.min(blockSize, total - start));
  }
}

function tile(file, start, count, before, after = before) {
  const from = Math.max(0, start - before);
  const until = Math.min(file.length, start + count + after);
  return { samples: file.read(from, until - from), offset: start - from };
}

async function finishMeter(meter, energies) {
  try {
    meter.start_relative();
    forBlocks(energies.length, BLOCK, (start, count) => meter.replay(energies.read(start, count)));
    return meter.lufs();
  } finally {
    meter.free();
    await energies.remove();
  }
}

async function levelInput(dir, raw, divisor, dsp) {
  const meter = new dsp.Meter(raw.length);
  const energies = await openPcm(dir, "input-energies.pcm", Float64Array);
  const limiter = new dsp.PeakLimiter();
  let peak = 0;
  let inputLufs, beforeGain;
  try {
    const context = limiter.peak_context();
    // Measure peaks in each block's centre with real neighbours across block boundaries.
    forBlocks(raw.length, BLOCK, (start, count) => {
      const { samples, offset } = tile(raw, start, count, context);
      peak = Math.max(peak, limiter.input_peak(samples, offset, count));
      energies.append(meter.measure_input(samples.subarray(offset, offset + count), divisor));
    });
    inputLufs = await finishMeter(meter, energies);
    beforeGain = limiter.preview_gain(inputLufs, divisor, peak);
  } finally {
    limiter.free();
  }
  const working = await openPcm(dir, "working.pcm", Float32Array);
  const preview = await openWave(dir, "before.wav", dsp, false);
  let loudest = -Infinity;
  forBlocks(raw.length, BLOCK, (start, count) => {
    const block = raw.read(start, count);
    const leveled = dsp.apply_working_gain(block, divisor, inputLufs);
    loudest = Math.max(loudest, dsp.max_speech_level(leveled));
    preview.push(Float32Array.from(block, (sample) => sample * beforeGain));
    working.append(leveled);
  });
  await raw.remove();
  return { working, loudest, inputLufs, beforeGainDb: 20 * Math.log10(beforeGain), before: await preview.finish() };
}

async function denoiseAndMeasure(dir, working, loudest, dsp, runtime, options, report) {
  const cleaned = await openPcm(dir, "denoised.pcm", Float32Array);
  const scan = new dsp.ToneScan(loudest);
  report("model", { backend: runtime.backend });
  const model = await openModel(runtime, options);
  try {
    await denoise(dsp, working, model, (output) => {
      scan.push(working.read(cleaned.length, output.length), output);
      cleaned.append(output);
    }, report);
  } finally {
    await model.release();
  }
  if (cleaned.length !== working.length) {
    throw new Error(`DPDFNet wrote ${cleaned.length} samples, expected ${working.length}. Load the approved model and retry.`);
  }
  await working.remove();
  return { cleaned, filter: scan.finish(), model: model.name, threads: model.threads, modelSource: model.source };
}

async function restoreAndCutRumble(dir, cleaned, filter) {
  const toned = await openPcm(dir, "tone.pcm", Float64Array);
  try {
    forBlocks(cleaned.length, filter.block_len(), (start, count) => {
      toned.append(filter.push(cleaned.read(start, count)));
    });
    toned.append(filter.tail());
    if (toned.length !== cleaned.length) {
      throw new Error(`Tone restoration wrote ${toned.length} samples, expected ${cleaned.length}. Check FIR delay compensation.`);
    }
    return toned;
  } finally {
    filter.free();
    await cleaned.remove();
  }
}

async function applyDynamics(dir, toned, dsp) {
  const output = await openPcm(dir, "dynamics.pcm", Float64Array);
  const energies = await openPcm(dir, "delivery-energies.pcm", Float64Array);
  const dynamics = new dsp.Dynamics();
  const meter = new dsp.Meter(toned.length);
  try {
    const [left, right] = dsp.pause_context();
    // The pause reducer cannot work on less than its longest window, which both contexts together cover.
    // A short last block therefore borrows more of what came before it; that changes no output sample.
    const shortest = left + right + 1;
    forBlocks(toned.length, BLOCK, (start, count) => {
      const { samples, offset } = tile(toned, start, count, Math.max(left, shortest - count), right);
      const restored = dsp.reduce_pauses(samples).subarray(offset, offset + count);
      const block = dynamics.process(restored);
      energies.append(meter.measure_delivery(block));
      output.append(block);
    });
  } finally {
    dynamics.free();
    await toned.remove();
  }
  return { output, deliveryLufs: await finishMeter(meter, energies) };
}

async function deliver(dir, input, deliveryLufs, dsp) {
  const limiter = new dsp.PeakLimiter();
  let current = input;
  let applyGain = true;
  try {
    for (let pass = 0; ; pass++) {
      const context = limiter.peak_context();
      let exceeds = false;
      for (let start = 0; start < current.length && !exceeds; start += BLOCK) {
        const count = Math.min(BLOCK, current.length - start);
        const { samples, offset } = tile(current, start, count, context);
        const block = applyGain ? dsp.apply_delivery_gain(samples, deliveryLufs) : samples;
        exceeds = limiter.exceeds_ceiling(block, offset, count);
      }
      if (!exceeds) break;
      if (pass >= limiter.passes()) {
        throw new Error(`True-peak limiting did not reach −1 dBTP after ${pass} passes. Inspect the recording for isolated spikes and retry.`);
      }
      const next = await openPcm(dir, `limiter-${pass}.pcm`, Float64Array);
      forBlocks(current.length, BLOCK, (start, count) => {
        const { samples, offset } = tile(current, start, count, limiter.context());
        const block = applyGain ? dsp.apply_delivery_gain(samples, deliveryLufs) : samples;
        limiter.attenuate(block);
        next.append(block.subarray(offset, offset + count));
      });
      applyGain = false;
      await current.remove();
      current = next;
    }

    const master = await openWave(dir, "enhanced.wav", dsp, true);
    forBlocks(current.length, BLOCK, (start, count) => {
      const samples = current.read(start, count);
      const block = Float32Array.from(applyGain ? dsp.apply_delivery_gain(samples, deliveryLufs) : samples);
      master.push(block);
    });
    return await master.finish();
  } finally {
    limiter.free();
    await current.remove();
  }
}

export async function render(file, id, options, assets, report) {
  const started = performance.now();
  const { dsp, runtime, format } = assets;
  const { backend } = runtime;
  const dir = await makeJob(id);
  const raw = await openPcm(dir, "decoded.pcm", Float32Array);
  report("decoding");
  const { divisor, samples, sourceRate } = await decodeFile(file, dsp, format, raw, report);
  report("analysing");
  const { before, beforeGainDb, working, inputLufs, loudest } = await levelInput(dir, raw, divisor, dsp);
  const ready = performance.now();
  const { cleaned, filter, threads, model, modelSource } =
    await denoiseAndMeasure(dir, working, loudest, dsp, runtime, options, report);
  const denoised = performance.now();
  report("restoring", { threads, model, backend });
  const toned = await restoreAndCutRumble(dir, cleaned, filter);
  const { output, deliveryLufs } = await applyDynamics(dir, toned, dsp);
  report("exporting", { threads, model, backend });
  const wav = await deliver(dir, output, deliveryLufs, dsp);
  const finished = performance.now();
  return {
    wav, before, beforeGainDb, duration: samples / RATE, samples, sourceRate, threads, model, modelSource, inputLufs, backend,
    timings: { decodingAndAnalysisMs: ready - started, denoiseWithModelMs: denoised - ready,
      restorationAndExportMs: finished - denoised, renderMs: finished - started },
  };
}
