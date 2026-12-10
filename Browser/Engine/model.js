import { models, runtimes } from "../Generated/Public/assets.js";
import { gpuSeed, requireGpuAdapter } from "./webgpu.js";

const ORT = new URL("../Generated/Public/Ort/", import.meta.url);
export async function warmRuntime(backend) {
  const { entry, factory: file } = runtimes[backend];
  const adapter = backend === "gpu" ? await requireGpuAdapter() : undefined;
  const factory = new URL(file, ORT);
  try {
    const [ort] = await Promise.all([
      import(new URL(entry, ORT)),
      import(factory),
    ]);
    return { ort, factory, adapter, backend };
  } catch (error) {
    throw new Error(`Could not load the ${backend === "gpu" ? "WebGPU" : "WASM CPU"} runtime: ${error.message}. Build and serve the pinned ONNX Runtime assets.`, { cause: error });
  }
}

export async function openModel(runtime, { fast, threads, wasm, model: payload }) {
  if (threads === 4 && (!self.crossOriginIsolated || typeof SharedArrayBuffer !== "function")) {
    throw new Error("4 WASM threads need cross-origin isolation in the Worker. Set COOP and COEP on the page and Worker, or choose 1 thread.");
  }
  const model = models[fast ? "2" : "8"];
  const { ort, factory, adapter, backend } = runtime;
  const name = fast ? "DPDFNet-2" : "DPDFNet-8";
  ort.env.wasm.simd = "fixed";
  ort.env.wasm.proxy = false;
  ort.env.wasm.numThreads = threads;
  // ORT imports its local factory and instantiates the verified bytes supplied by the page.
  ort.env.wasm.wasmPaths = { mjs: factory };
  ort.env.wasm.wasmBinary = await wasm.arrayBuffer();
  const bytes = new Uint8Array(await payload.blob.arrayBuffer());
  let device;
  let deviceError;
  function checkDevice() {
    if (deviceError) throw new Error(`${deviceError} Check the graphics driver or choose CPU.`);
  }
  let session;
  try {
    if (adapter) ort.env.webgpu.adapter = adapter;
    const options = adapter ? {
      executionProviders: ["webgpu"],
      // Binding state_out keeps it available as a GPU input on the next hop.
      preferredOutputLocation: { spec_e: "cpu", state_out: "gpu-buffer" },
      extra: { session: { disable_cpu_ep_fallback: "1" } },
    } : { executionProviders: ["wasm"] };
    session = await ort.InferenceSession.create(bytes, { ...options, graphOptimizationLevel: "all" });
    if (adapter) {
      // ORT Web 1.31.1 binds GPU tensors to its default device ID.
      device = await ort.env.webgpu.device;
      if (!device || device.adapterInfo?.isFallbackAdapter) {
        throw new Error("The runtime did not open a hardware WebGPU device.");
      }
      device.lost.then((info) => { deviceError = `WebGPU device lost: ${info.message || info.reason}.`; });
      device.addEventListener("uncapturederror", (event) => {
        deviceError = `WebGPU execution error: ${event.error.message}.`;
      });
    }
    const actual = ort.env.wasm.numThreads;
    if (threads !== actual) {
      throw new Error(`Started with ${actual} WASM threads, expected ${threads}. Verify that the Worker can use SharedArrayBuffer or choose 1 thread.`);
    }
    checkDevice();
    const seed = new Float32Array(model.stateSize);
    seed.set(model.seed);
    return {
      session, Tensor: ort.Tensor, backend, name, threads: actual, source: payload.source,
      checkDevice: device ? checkDevice : undefined,
      release() { return session.release(); },
      initialState() {
        if (device) return gpuSeed(ort.Tensor, device, seed);
        const tensor = new ort.Tensor("float32", seed, [seed.length]);
        return { tensor, dispose() { tensor.dispose(); } };
      },
    };
  } catch (error) {
    await session?.release();
    const label = backend === "gpu" ? "WebGPU" : "WASM CPU";
    const help = backend === "gpu" ? "Check hardware acceleration and the GPU driver, or choose CPU."
      : "Use a browser with WASM SIMD and serve the runtime files from the same ONNX Runtime release.";
    throw new Error(`ONNX Runtime could not initialize ${name} with ${label}: ${error.message}. ${help}`, { cause: error });
  }
}
