export async function probeWebGpu() {
  if (!navigator.gpu) return { available: false, reason: "This browser does not expose WebGPU." };
  try {
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
    if (!adapter) return { available: false, reason: "The browser could not find a WebGPU adapter." };
    const info = adapter.info;
    let adapterInfo;
    if (info) {
      // GPUAdapterInfo exposes its fields through WebIDL getters.
      const fields = ["vendor", "architecture", "device", "description", "isFallbackAdapter", "subgroupMinSize", "subgroupMaxSize"];
      adapterInfo = Object.fromEntries(fields.filter((key) => key in info).map((key) => [key, info[key]]));
    }
    if (info?.isFallbackAdapter) {
      return { available: false, adapterInfo, reason: "The browser only exposed a fallback WebGPU adapter." };
    }
    return { available: true, adapterInfo, adapter };
  } catch (error) {
    return { available: false, reason: `WebGPU adapter detection failed: ${error.message ?? error}` };
  }
}

export async function requireGpuAdapter() {
  const { available, adapter, reason } = await probeWebGpu();
  if (!available) throw new Error(`GPU enhancement requires a hardware WebGPU adapter. ${reason} Enable hardware acceleration or choose CPU.`);
  return adapter;
}

export function gpuSeed(Tensor, device, seed) {
  const buffer = device.createBuffer({
    label: "DPDFNet initial state",
    size: Math.ceil(seed.byteLength / 16) * 16,
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC,
  });
  try {
    device.queue.writeBuffer(buffer, 0, seed);
    const tensor = Tensor.fromGpuBuffer(buffer, { dataType: "float32", dims: [seed.length] });
    return { tensor, dispose() { buffer.destroy(); } };
  } catch (error) {
    buffer.destroy();
    throw error;
  }
}
