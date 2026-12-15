# Browser audio-enhance

`Engine/index.js` runs the CLI voice chain with DPDFNet-8 or DPDFNet-2 in a Worker and returns a mono, 48 kHz float WAV and a PCM16 before preview. The source and derived audio stay on the device.

- [Engine and types](Engine/index.d.ts) describe the page interface and progress events.
- [DSP adapter](Dsp/src/lib.rs) connects Rust and the browser. Shared filters, dynamics, loudness, tone matching and segment bounds live in [voice_dsp](../Rust/voice_dsp/src/lib.rs).
- [Downloads](Engine/Downloads/resources.js) coordinates progress, cancellation and the verified binary cache.
- [Inference sessions](Engine/model.js) select the runtime and bind the model's recurrent state.
- [Test page](Test_Page/index.html) exercises the API without a UI framework.
- [Third-party notices](Third_Party_Notices.md) accompany the generated assets.

The Natural chain cuts rumble after tone matching. Each aligned sample, including the final filter tail, passes through the same 70 Hz filter once. The pause reducer reads overlapping windows from that result. The shared compressor, de-esser and EQ then process the centre of each window in order.

## Local build

Use Bun, Python 3, Brotli, Rust with the `wasm32-unknown-unknown` target, and `wasm-bindgen-cli 0.2.129`. Put the two approved models from [Ceva's pinned release](https://huggingface.co/Ceva-IP/DPDFNet/tree/dd6818d00f50c836fed43a6243ebe49116de5964/onnx) under the CLI's installed model directory, or set `AUDIO_ENHANCE_MODELS` to a directory holding those same files. The build checks both digests. The generated runtime, assets, license texts and byte counts live in `Browser/Generated/`.

```sh
bash Browser/Tools/build.sh
python3 Browser/Tools/serve.py --port 8874
```

Open `http://127.0.0.1:8874/`. The plain test page uses loopback overrides from `Generated/Local/`. Add `--isolated` to the server command to exercise the four-thread option. Stop the server with Ctrl+C.

## Page integration

Create the engine and read `saveData`, `capabilities()` and `downloadState()` before asking for consent. These calls use local information. After consent, the page can call `download` for the chosen model and backend. `prepare` warms the chosen backend on file selection, and `enhance` can acquire the files itself.

```js
const { createEnhancer } = await import("/audio-enhance/Engine/index.js");
const engine = createEnhancer();
const { webgpu } = await engine.capabilities();
showBackendChoices(webgpu);
const backend = selectedBackend(); // "cpu" or "gpu"
const plan = { fast: true, backend };
const state = await engine.downloadState(plan);
if (await askForDownloadConsent({ state, saveData: engine.saveData })) {
  const transfer = new AbortController();
  connectStopButton(() => transfer.abort());
  await engine.download({
    ...plan,
    signal: transfer.signal,
    onProgress: ({ receivedBytes, totalBytes }) => showDownloadedBytes(receivedBytes, totalBytes),
  });
  await engine.prepare(file, { backend });
  const cancel = new AbortController();
  connectCancelButton(() => cancel.abort());
  const result = await engine.enhance(file, {
    ...plan,
    signal: cancel.signal,
    onProgress: updateProgress,
  });
  showResult(result);
}
```

Connect Stop to `transfer.abort()`. The progress total counts the model and runtime files still missing when a download starts. Each file is verified against its byte count and SHA-256 before caching. A retry restarts any interrupted file at byte zero and uses fully verified files from the cache. A cached copy that fails its check is removed, so the next run downloads it again. `downloadState(plan)` reports `"not-downloaded"`, `"downloading"` or `"cached-and-verified"`. Enhance shares active transfers and receives their result, including Stop. Cancelling an enhancement leaves a separately requested download running.

CPU is the default backend. The WebGPU choice uses the hardware device opened by ONNX Runtime and keeps the model's recurrent state on that device from one hop to the next. An unavailable adapter or failed WebGPU session raises an error. Read `result.backend` for the backend used.

Create object URLs from `result.before` and `result.wav`. Use the master WAV URL for after playback and download. Set the download name from `result.downloadName`. `result.beforeGainDb` is the fixed gain applied to the decoded input for the before player. It targets −16 LUFS subject to the −1 dBTP ceiling. Call `cancel.abort()` to cancel. Release any unused prepared Worker with `engine.cancelPreparation()`. Clear the players' sources and revoke the URLs before calling `await result.dispose()`. A later enhancement cleans up private audio files left by a closed page. Per-job Web Locks protect active results in other tabs.

The estimate starts once at least 100 model hops have finished. It covers the entire denoising pass, including the second segment's warm-up when present. The page shows distinct statuses for the analysis, restoration and WAV-writing stages.

## Hosting

- Copy `Engine/` and `Generated/Public/` under the same versioned prefix on the page origin. Serve the scripts, ORT `.mjs` files, generated codec bundles and DSP from that origin. Use `Cache-Control: public, max-age=31536000, immutable` for the versioned prefix. Serve JavaScript as `text/javascript` and DSP WASM as `application/wasm`. `Generated/Local/` is for the loopback test server.
- The generated `assets.js` pins the two jsDelivr ORT WASM URLs and the two Hugging Face model URLs. The engine fetches binaries without credentials or a referrer and passes the verified runtime bytes to ORT as `wasmBinary`. Override the locations with `createEnhancer({ modelUrls: { fast, full }, wasmUrls: { cpu, gpu } })`; the same sizes and digests apply.
- If using a CSP, allow `cdn.jsdelivr.net`, `huggingface.co` and the Hugging Face download redirect origins in `connect-src`. The pinned downloads used `us.aws.cdn.hf.co` in Chromium and Firefox. Allow the same-origin Worker, WebAssembly compilation and `blob:` media. Cross-origin overrides need CORS allowing the page origin. Serve precompressed files with `Content-Encoding: br` and `Vary: Accept-Encoding`.
- One WASM thread is the default. For four, the page must report `crossOriginIsolated`. Use `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp` on the document, and send COEP on the Worker. Test the surrounding page's resources before opting into isolation. [ONNX Runtime Web deployment documentation](https://onnxruntime.ai/docs/tutorials/web/deploy.html)
- Include the notices and the generated license bundle. Provide the corresponding source from the same distribution site under the repository license.

At 48 kHz, in-spec WAV files use the same Hound reader and channel arithmetic as the CLI. Mediabunny reads other containers through bounded Blob slices. The Worker loads an individual libFLAC, libopus or libvorbis WASM bundle only when the track's native decoder is unavailable. WebM and Matroska use the same packet decoders. Unsupported tracks give a codec-specific error with a command-line option. Non-48 kHz input is resampled in blocks with Rubato. Disk staging uses the origin's private quota. Allow up to 18 bytes per decoded mono sample plus headers and the retained model cache, roughly 2.9 GiB for an hour. Availability also depends on the device and browser storage limits.
