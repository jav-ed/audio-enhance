import { isWave } from "./media.js";
import { warmRuntime } from "./model.js";
import { render } from "./pipeline.js";

let prepared;

function report(stage, details = {}) {
  self.postMessage({ type: "progress", progress: { stage, ...details } });
}

async function prepare(file, backend) {
  if (!self.isSecureContext) {
    throw new Error("Secure local storage is unavailable. Use HTTPS or loopback.");
  }
  if (!navigator.storage?.getDirectory || typeof FileReaderSync !== "function") {
    throw new Error("Private block storage is unavailable. Open the page in a current desktop Chromium or Firefox.");
  }
  const wave = await isWave(file);
  const [dsp, runtime, decoder] = await Promise.all([
    import("../Generated/Public/Dsp/dsp.js"),
    warmRuntime(backend),
    wave ? null : import("../Generated/Public/decoder.js"),
  ]);
  await dsp.default();
  return { file, dsp, runtime, format: { wave, decoder } };
}

self.onmessage = async ({ data }) => {
  try {
    if (data.type === "prepare") {
      prepared = await prepare(data.file, data.backend);
      self.postMessage({ type: "ready" });
    } else if (data.type === "enhance" && prepared) {
      const result = await render(prepared.file, data.id, data.options, prepared, report);
      result.resources = performance.getEntriesByType("resource").map((entry) => ({
        path: new URL(entry.name).pathname,
        transferredBytes: entry.transferSize,
        encodedBytes: entry.encodedBodySize,
        rawBytes: entry.decodedBodySize,
      }));
      self.postMessage({ type: "done", result });
    } else {
      throw new Error(`The audio Worker received '${data.type}' without a prepared recording. Choose a file again.`);
    }
  } catch (error) {
    self.postMessage({ type: "error", message: error.message ?? String(error) });
  }
};
