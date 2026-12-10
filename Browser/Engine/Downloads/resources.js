import { models, runtimes } from "../../Generated/Public/assets.js";
import { isCached } from "./cache.js";
import { acquire, isDownloading } from "./transfers.js";

export function validateBackend(backend) {
  if (backend !== "cpu" && backend !== "gpu") {
    throw new TypeError(`The requested audio backend is '${backend}'. Choose 'cpu' or 'gpu'.`);
  }
}

function withUrl(asset, override) {
  const value = override === undefined ? asset.url : override;
  if (!(value instanceof URL) && (typeof value !== "string" || !value.trim())) {
    throw new TypeError(`Invalid URL for ${asset.name}. Supply a non-empty URL.`);
  }
  const url = new URL(value, document.baseURI);
  if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) {
    throw new Error(`Invalid URL for ${asset.name}. Supply an HTTP or HTTPS asset URL without embedded credentials.`);
  }
  url.hash = "";
  const key = new URL(url);
  key.searchParams.append("__audio_enhance_sha256", asset.sha256);
  return { ...asset, url: url.href, key: key.href };
}

export function createDownloads({ modelUrls = {}, wasmUrls = {} }) {
  const fastModel = withUrl(models["2"], modelUrls.fast);
  const fullModel = withUrl(models["8"], modelUrls.full);
  const wasm = { cpu: withUrl(runtimes.cpu, wasmUrls.cpu), gpu: withUrl(runtimes.gpu, wasmUrls.gpu) };

  function model(fast) {
    if (typeof fast !== "boolean") {
      throw new TypeError(`The model choice has fast=${fast}. Pass true for DPDFNet-2 or false for DPDFNet-8.`);
    }
    return fast ? fastModel : fullModel;
  }

  function selected({ fast = false, backend = "cpu" }) {
    validateBackend(backend);
    return [model(fast), wasm[backend]];
  }

  async function download({ fast = false, backend = "cpu", signal, onProgress } = {}) {
    if (onProgress !== undefined && typeof onProgress !== "function") {
      throw new TypeError("Download onProgress must be a function.");
    }
    signal?.throwIfAborted();
    const assets = selected({ fast, backend });
    const cached = await Promise.all(assets.map((asset) => isCached(asset)));
    signal?.throwIfAborted();
    const totalBytes = assets.reduce((sum, asset, index) => sum + (cached[index] ? 0 : asset.bytes), 0);
    const received = assets.map(() => 0);
    const report = () => onProgress?.({ receivedBytes: received[0] + received[1], totalBytes });
    report();

    const group = new AbortController();
    const transferSignal = signal ? AbortSignal.any([signal, group.signal]) : group.signal;
    const transfers = assets.map(async (asset, index) => {
      function update(bytes) {
        if (cached[index] || received[index] === bytes) return;
        received[index] = bytes;
        report();
      }
      await acquire(asset, { signal: transferSignal, onProgress: update, stopShared: true });
      update(asset.bytes);
    });
    try {
      await Promise.all(transfers);
    } catch (error) {
      group.abort(error);
      await Promise.allSettled(transfers);
      throw error;
    }
  }

  async function downloadState(options = {}) {
    const assets = selected(options);
    if (await isDownloading(assets)) return "downloading";
    // The cache index tracks completed verification. Check the bytes when acquiring a file.
    const cached = await Promise.all(assets.map((asset) => isCached(asset)));
    if (await isDownloading(assets)) return "downloading";
    return cached.every(Boolean) ? "cached-and-verified" : "not-downloaded";
  }

  return {
    download, downloadState,
    getModel(fast, signal) { return acquire(model(fast), { signal }); },
    getWasm(backend, signal) { return acquire(wasm[backend], { signal }); },
  };
}
