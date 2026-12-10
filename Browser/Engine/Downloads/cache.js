const CACHE = "audio-enhance-verified-assets-v1";

function label(asset) {
  return `${asset.name} (${asset.url})`;
}

async function openCache(asset) {
  try {
    return await caches.open(CACHE);
  } catch (error) {
    throw new Error(`Site storage is unavailable for ${label(asset)}.`, { cause: error });
  }
}

async function verifiedBytes(response, asset, source, signal, report) {
  const from = `${label(asset)}${source === "cache" ? " in Cache Storage" : ""}`;
  if (!response.ok) throw new Error(`HTTP ${response.status} for ${from}.`);
  if (!response.body) throw new Error(`${from} returned no response body.`);

  const bytes = new Uint8Array(asset.bytes);
  const reader = response.body.getReader();
  let length = 0;
  try {
    for (;;) {
      signal?.throwIfAborted();
      const { done, value } = await reader.read();
      if (done) break;
      const next = length + value.byteLength;
      if (next > bytes.length) {
        length = next;
        await reader.cancel().catch(() => {});
        break;
      }
      bytes.set(value, length);
      length = next;
      report?.(length);
    }
  } catch (error) {
    await reader.cancel().catch(() => {});
    signal?.throwIfAborted();
    throw new Error(`Could not read ${from}.`, { cause: error });
  } finally {
    reader.releaseLock();
  }
  signal?.throwIfAborted();
  if (length !== bytes.length) {
    throw new Error(`Wrong size for ${from}.`, {
      cause: new Error(`Expected ${bytes.length} bytes. Read ${length} bytes.`),
    });
  }
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const digest = Array.from(hash, (byte) => byte.toString(16).padStart(2, "0")).join("");
  signal?.throwIfAborted();
  if (digest !== asset.sha256) {
    throw new Error(`Wrong SHA-256 for ${from}.`, {
      cause: new Error(`Expected ${asset.sha256}. Received ${digest}.`),
    });
  }
  return bytes;
}

export async function isCached(asset) {
  const keys = await (await openCache(asset)).keys(asset.key);
  return keys.length > 0;
}

function assetResource(url) {
  const entry = performance.getEntriesByName(url, "resource").at(-1);
  return entry && {
    path: new URL(url).pathname,
    transferredBytes: entry.transferSize,
    encodedBytes: entry.encodedBodySize,
    rawBytes: entry.decodedBodySize,
  };
}

export async function loadAsset(asset, signal, report) {
  if (typeof navigator.locks?.request !== "function") {
    throw new Error(`This browser cannot coordinate downloads for ${label(asset)}.`);
  }
  // Serialize transfers of the same URL and digest across tabs.
  return navigator.locks.request(`${CACHE}/${asset.key}`, { signal }, async () => {
    const cache = await openCache(asset);
    const cached = await cache.match(asset.key);
    signal.throwIfAborted();
    if (cached) {
      try {
        const bytes = await verifiedBytes(cached, asset, "cache", signal);
        return { blob: new Blob([bytes]), source: "cache" };
      } catch (error) {
        // A damaged copy must not fail every later run: drop it, so the next one downloads it again.
        if (!signal.aborted) await cache.delete(asset.key);
        throw error;
      }
    }
    let response;
    try {
      response = await fetch(asset.url, {
        signal, cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer",
      });
    } catch (error) {
      signal.throwIfAborted();
      throw new Error(`Could not download ${label(asset)}. Offline or blocked.`, { cause: error });
    }
    const bytes = await verifiedBytes(response, asset, "network", signal, report);
    const blob = new Blob([bytes], { type: "application/octet-stream" });
    signal.throwIfAborted();
    try {
      await cache.put(asset.key, new Response(blob));
      // Discard the newly committed entry if Stop arrived during the write.
      if (signal.aborted) await cache.delete(asset.key);
    } catch (error) {
      throw new Error(`Could not save ${label(asset)} in site storage.`, { cause: error });
    }
    signal.throwIfAborted();
    return { blob, source: "network", resource: assetResource(asset.url) };
  });
}
