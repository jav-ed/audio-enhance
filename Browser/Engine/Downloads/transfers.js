import { loadAsset } from "./cache.js";

const active = new Map();

function start(asset) {
  const job = { control: new AbortController(), listeners: new Set(), received: 0, waiters: 0 };
  job.done = loadAsset(asset, job.control.signal, (received) => {
    job.received = received;
    for (const listener of job.listeners) listener(received);
  }).finally(() => active.delete(asset.key));
  active.set(asset.key, job);
  return job;
}

function afterStop(job) {
  return job.done.catch((error) => {
    if (error !== job.control.signal.reason) throw error;
  });
}

function join(job, { signal, onProgress, stopShared }) {
  job.waiters++;
  return new Promise((resolve, reject) => {
    let listening = true;
    function leave() {
      if (!listening) return;
      listening = false;
      job.waiters--;
      signal?.removeEventListener("abort", stop);
      job.listeners.delete(progress);
    }
    function stop() {
      if (stopShared || job.waiters === 1) job.control.abort(signal.reason);
      else {
        leave();
        reject(signal.reason);
      }
    }
    function progress(value) {
      try {
        onProgress(value);
      } catch (error) {
        job.control.abort(error);
      }
    }
    job.done.then((value) => {
      leave();
      resolve(value);
    }, (error) => {
      leave();
      reject(error);
    });
    signal?.addEventListener("abort", stop, { once: true });
    if (onProgress) {
      job.listeners.add(progress);
      if (job.received) progress(job.received);
    }
  });
}

export async function acquire(asset, options = {}) {
  let job = active.get(asset.key);
  // A retry starts only after the stopped fetch and any cache write settle.
  while (job?.control.signal.aborted) {
    await afterStop(job);
    options.signal?.throwIfAborted();
    job = active.get(asset.key);
  }
  options.signal?.throwIfAborted();
  return join(job ?? start(asset), options);
}

export async function isDownloading(assets) {
  for (const asset of assets) {
    const job = active.get(asset.key);
    if (job?.control.signal.aborted) await afterStop(job);
  }
  return assets.some((asset) => active.has(asset.key));
}
