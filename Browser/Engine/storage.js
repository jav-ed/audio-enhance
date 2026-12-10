const WORKSPACE = "audio-enhance-jobs-v1";
const JOB_NAME = /^job-[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/;

function jobLock(id) {
  return `${WORKSPACE}/${id}`;
}

async function workspace() {
  if (typeof navigator.storage?.getDirectory !== "function") {
    throw new Error("Private file storage is unavailable. Open the page over HTTPS or loopback in a browser with OPFS enabled.");
  }
  const root = await navigator.storage.getDirectory().catch((error) => {
    throw new Error(`Private file storage could not open this site's directory: ${error.message}`, { cause: error });
  });
  return root.getDirectoryHandle(WORKSPACE, { create: true });
}

export async function makeJob(id) {
  const parent = await workspace();
  return parent.getDirectoryHandle(id, { create: true });
}

async function deleteJob(id) {
  const parent = await workspace();
  for (let attempt = 0; ; attempt++) {
    try {
      await parent.removeEntry(id, { recursive: true });
      return;
    } catch (error) {
      if (error.name === "NotFoundError") return;
      const locked = ["NoModificationAllowedError", "InvalidStateError", "AbortError"].includes(error.name);
      if (!locked || attempt >= 12) {
        throw new Error(`Could not clear private audio job ${id}: ${error.message}. Close other tabs using the result or clear this site's storage.`);
      }
      await new Promise((resolve) => setTimeout(resolve, 50 * (attempt + 1)));
    }
  }
}

export async function reserveJob() {
  if (typeof navigator.locks?.request !== "function") {
    throw new Error("Web Locks is unavailable for private recording storage. Use a current browser over HTTPS or loopback.");
  }
  const parent = await workspace();
  for await (const [name, entry] of parent.entries()) {
    if (entry.kind === "directory" && JOB_NAME.test(name)) {
      await navigator.locks.request(jobLock(name), { ifAvailable: true }, async (lock) => {
        if (lock) await deleteJob(name);
      });
    }
  }
  const id = `job-${crypto.randomUUID()}`;
  // Hold ownership until playback and download are finished, or the document closes.
  const closed = Promise.withResolvers();
  const ready = Promise.withResolvers();
  const held = navigator.locks.request(jobLock(id), async () => {
    ready.resolve();
    await closed.promise;
  });
  held.catch(ready.reject);
  await ready.promise;
  return {
    id,
    async dispose() {
      try {
        await deleteJob(id);
      } finally {
        closed.resolve();
        await held;
      }
    },
  };
}

export async function checkSpace(samples) {
  const { quota, usage } = await navigator.storage.estimate();
  // Two overlapping f64 stages plus the before preview are the high-water mark.
  const needed = samples * 18 + 1_048_576;
  if (Number.isFinite(quota) && Number.isFinite(usage) && quota - usage < needed) {
    throw new Error(`This take needs about ${Math.ceil(needed / 1048576)} MiB of private disk space. The site has ${Math.floor((quota - usage) / 1048576)} MiB available. Free storage or choose a shorter take.`);
  }
}

export async function openFile(dir, name, create = true) {
  const file = await dir.getFileHandle(name, { create });
  if (typeof file.createSyncAccessHandle !== "function") {
    throw new Error("This browser cannot open block files in a Worker. Use a current Chromium or Firefox desktop on HTTPS or loopback.");
  }
  const handle = await file.createSyncAccessHandle().catch((error) => {
    if (error.name !== "NotSupportedError") throw error;
    throw new Error(`This browser cannot open block files in a Worker: ${error.message}`, { cause: error });
  });
  return { file, handle, name };
}

export function writeAt(disk, offset, bytes) {
  let total = 0;
  try {
    while (total < bytes.byteLength) {
      const written = disk.handle.write(bytes.subarray(total), { at: offset + total });
      if (written === 0) throw new Error("Disk write returned zero bytes.");
      total += written;
    }
  } catch (error) {
    throw new Error(`Could not write ${disk.name} at byte ${offset + total}: ${error.message}. Free private site storage or choose a shorter take.`);
  }
}

export async function openPcm(dir, name, Type, create = true) {
  const disk = await openFile(dir, name, create);
  const bytesPerSample = Type.BYTES_PER_ELEMENT;
  let length = disk.handle.getSize() / bytesPerSample;

  return {
    get length() { return length; },
    append(samples) {
      const bytes = new Uint8Array(samples.buffer, samples.byteOffset, samples.byteLength);
      writeAt(disk, length * bytesPerSample, bytes);
      length += samples.length;
    },
    read(start, count) {
      if (start < 0 || count < 0 || start + count > length) {
        throw new Error(`${name} read requested samples ${start}–${start + count}; file holds ${length} samples.`);
      }
      const result = new Type(count);
      const bytes = new Uint8Array(result.buffer);
      const read = disk.handle.read(bytes, { at: start * bytesPerSample });
      if (read !== bytes.byteLength) {
        throw new Error(`${name} read ${read} of ${bytes.byteLength} bytes at sample ${start}. Check available disk space and try again.`);
      }
      return result;
    },
    close() { disk.handle.close(); },
    async remove() {
      disk.handle.close();
      await dir.removeEntry(name);
    },
  };
}

export async function openWave(dir, name, dsp, float) {
  const disk = await openFile(dir, name);
  try {
    const wave = new dsp.WaveOutput((offset, bytes) => writeAt(disk, offset, bytes), float);
    return {
      push(samples) { wave.push(samples); },
      async finish() {
        try {
          wave.finish();
          disk.handle.flush();
        } finally {
          disk.handle.close();
        }
        return disk.file.getFile();
      },
    };
  } catch (error) {
    disk.handle.close();
    throw new Error(`Could not create ${name}: ${error.message ?? error}.`);
  }
}
