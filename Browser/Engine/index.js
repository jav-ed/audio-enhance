import { createDownloads, validateBackend } from "./Downloads/resources.js";
import { reserveJob } from "./storage.js";
import { probeWebGpu } from "./webgpu.js";

function abortError() {
  return new DOMException("Audio enhancement cancelled.", "AbortError");
}

function validateFile(file) {
  if (!(file instanceof File) || file.size === 0) {
    throw new TypeError(`'${file?.name ?? "(no file)"}' has no recording bytes. Choose a non-empty local audio or video file.`);
  }
}

function exchange(worker, request, expected, signal, onProgress) {
  return new Promise((resolve, reject) => {
    function finish(callback, value) {
      worker.removeEventListener("message", message);
      worker.removeEventListener("error", failure);
      worker.removeEventListener("messageerror", failure);
      signal.removeEventListener("abort", abort);
      callback(value);
    }
    function abort() { finish(reject, signal.reason ?? abortError()); }
    function failure(event) {
      finish(reject, new Error(`Audio Worker failed: ${event.message ?? event.type}. Verify that the engine modules and WASM are served.`));
    }
    function message({ data }) {
      if (data.type === "error") finish(reject, new Error(data.message));
      if (data.type === expected) finish(resolve, data.result);
      if (data.type === "progress" && onProgress) {
        try {
          onProgress(data.progress);
        } catch (error) {
          finish(reject, error);
        }
      }
    }
    if (signal.aborted) {
      abort();
      return;
    }
    worker.addEventListener("message", message);
    worker.addEventListener("error", failure);
    worker.addEventListener("messageerror", failure);
    signal.addEventListener("abort", abort, { once: true });
    try {
      worker.postMessage(request);
    } catch (error) {
      finish(reject, error);
    }
  });
}

function startWorker(file, backend, getWasm) {
  validateFile(file);
  const worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module", name: "audio-enhance" });
  const control = new AbortController();
  const ready = Promise.all([
    exchange(worker, { type: "prepare", file, backend }, "ready", control.signal),
    getWasm(backend, control.signal),
  ]).then(([, wasm]) => wasm);
  return { worker, control, ready, file, backend };
}

/** One reusable browser engine. Each enhancement owns an isolated Worker and result files. */
export function createEnhancer(options = {}) {
  const { download, downloadState, getModel, getWasm } = createDownloads(options);
  let preload;

  function cancelPreparation() {
    if (!preload) return;
    const { control, worker } = preload;
    preload = undefined;
    control.abort(abortError());
    worker.terminate();
  }

  async function prepare(file, { backend = "cpu", signal } = {}) {
    validateFile(file);
    validateBackend(backend);
    signal?.throwIfAborted();
    if (preload?.file !== file || preload.backend !== backend) {
      cancelPreparation();
      preload = startWorker(file, backend, getWasm);
    }
    const job = preload;
    const cancel = () => {
      if (preload === job) cancelPreparation();
      else job.control.abort(signal.reason);
    };
    signal?.addEventListener("abort", cancel, { once: true });
    try {
      await job.ready;
      signal?.throwIfAborted();
    } catch (error) {
      if (preload === job) cancelPreparation();
      throw error;
    } finally {
      signal?.removeEventListener("abort", cancel);
    }
  }

  async function enhance(file, { fast = false, threads = 1, backend = "cpu", signal, onProgress } = {}) {
    validateFile(file);
    validateBackend(backend);
    signal?.throwIfAborted();
    if (typeof fast !== "boolean" || ![1, 4].includes(threads)) {
      throw new TypeError(`Enhancement options have fast=${fast}, threads=${threads}. Pass a boolean fast and either 1 or 4 threads.`);
    }
    if (threads === 4 && !window.crossOriginIsolated) {
      throw new Error("4 WASM threads need a cross-origin isolated page. Set COOP and COEP or choose 1 thread.");
    }
    if (preload && (preload.file !== file || preload.backend !== backend)) cancelPreparation();
    const job = preload ?? startWorker(file, backend, getWasm);
    preload = undefined;
    const cancel = () => job.control.abort(signal.reason);
    signal?.addEventListener("abort", cancel, { once: true });
    let storage;
    try {
      const [wasm, model] = await Promise.all([
        job.ready,
        getModel(fast, job.control.signal),
      ]);
      job.control.signal.throwIfAborted();
      storage = await reserveJob();
      const request = {
        type: "enhance", id: storage.id,
        options: { fast, threads, wasm: wasm.blob, model: { blob: model.blob, source: model.source } },
      };
      const result = await exchange(job.worker, request, "done", job.control.signal, onProgress);
      for (const asset of [wasm, model]) {
        if (asset.resource) result.resources.push(asset.resource);
      }
      let disposal;
      return {
        ...result,
        downloadName: `${file.name.replace(/\.[^.]+$/, "") || "recording"}-enhanced.wav`,
        dispose() { return disposal ??= storage.dispose(); },
      };
    } catch (error) {
      job.control.abort(error);
      job.worker.terminate();
      if (storage) {
        try {
          await storage.dispose();
        } catch (cleanup) {
          throw new AggregateError([error, cleanup], `${error.message ?? error} ${cleanup.message}`);
        }
      }
      throw error;
    } finally {
      job.worker.terminate();
      signal?.removeEventListener("abort", cancel);
    }
  }

  return {
    get saveData() {
      const value = navigator.connection?.saveData;
      return typeof value === "boolean" ? value : undefined;
    },
    async capabilities() {
      const { available, adapterInfo, reason } = await probeWebGpu();
      return { webgpu: { available, adapterInfo, reason } };
    },
    download, downloadState, prepare, cancelPreparation, enhance,
  };
}

let defaultEngine;
export function enhance(file, options) {
  defaultEngine ??= createEnhancer();
  return defaultEngine.enhance(file, options);
}
