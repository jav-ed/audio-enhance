import { BLOCK } from "./media.js";

export async function denoise(dsp, working, model, stage, report) {
  const hop = dsp.hop_size();
  const delay = dsp.latency_samples();
  const bounds = dsp.denoise_bounds(working.length);
  const segments = [];
  let total = 0;
  for (let i = 0; i < bounds.length; i += 4) {
    const [inputStart, coreStart, coreEnd, inputEnd] = bounds.subarray(i, i + 4);
    const hops = Math.ceil((inputEnd - inputStart + delay) / hop);
    segments.push({ inputStart, coreStart, coreEnd, inputEnd, hops });
    total += hops;
  }

  const buffer = new Float32Array(BLOCK);
  let fill = 0;
  let completed = 0;
  const started = performance.now();

  function progress() {
    const remaining = completed >= 100
      ? (performance.now() - started) / 1000 / completed * (total - completed)
      : null;
    report("denoising", { completedHops: completed, totalHops: total, etaSeconds: remaining,
      threads: model.threads, model: model.name, modelSource: model.source, backend: model.backend });
  }
  progress();

  for (const { inputStart, coreStart, coreEnd, inputEnd, hops } of segments) {
    const frames = new dsp.Frames();
    const inputHop = new Float32Array(hop);
    const keepStart = (coreStart - inputStart) + delay;
    const keepEnd = keepStart + coreEnd - coreStart;
    let inputBlock = new Float32Array(0);
    let initial;
    let state;
    try {
      initial = model.initialState();
      for (let index = 0; index < hops; index++) {
        const offset = index * hop;
        if (offset % BLOCK === 0 && inputStart + offset < inputEnd) {
          inputBlock = working.read(inputStart + offset, Math.min(BLOCK, inputEnd - inputStart - offset));
        }
        const available = Math.max(0, Math.min(hop, inputEnd - inputStart - offset));
        if (available < hop) inputHop.fill(0);
        const blockOffset = offset % BLOCK;
        inputHop.set(inputBlock.subarray(blockOffset, blockOffset + available));

        const spec = new model.Tensor("float32", frames.analyze(inputHop), [1, 1, 481, 2]);
        try {
          model.checkDevice?.();
          const result = await model.session.run({ spec, state_in: state ?? initial.tensor });
          state?.dispose();
          state = result.state_out;
          try {
            model.checkDevice?.();
            if (model.backend === "gpu" && state.location !== "gpu-buffer") {
              throw new Error(`ONNX Runtime returned recurrent state on ${state.location}; WebGPU requires a GPU buffer.`);
            }
            const output = frames.synthesize(result.spec_e.data);
            let start = Math.max(0, keepStart - offset);
            const end = Math.min(hop, keepEnd - offset);
            while (start < end) {
              const count = Math.min(end - start, buffer.length - fill);
              buffer.set(output.subarray(start, start + count), fill);
              start += count;
              fill += count;
              if (fill === buffer.length) {
                stage(buffer);
                fill = 0;
              }
            }
          } finally {
            result.spec_e.dispose();
          }
        } catch (error) {
          throw new Error(`DPDFNet ${model.backend.toUpperCase()} inference failed at hop ${completed + 1} of ${total}: ${error.message ?? error}.`, { cause: error });
        } finally {
          spec.dispose();
        }
        completed++;
        if (completed % 50 === 0) progress();
      }
    } finally {
      state?.dispose();
      initial?.dispose();
      frames.free();
    }
  }
  if (fill) stage(buffer.subarray(0, fill));
  progress();
}
