export function setupDownload(engine, fast, backend) {
  const banner = document.getElementById("model-download");
  const status = document.getElementById("model-status");
  const stop = document.getElementById("model-stop");
  const download = document.getElementById("model-start");
  const mb = (bytes) => (bytes / 1_000_000).toFixed(1);
  let active;
  let revision = 0;
  const choice = () => ({ fast: fast.checked, backend: backend.value });

  function show(text, action) {
    banner.hidden = !text;
    if (status.textContent !== text) status.textContent = text;
    stop.hidden = action !== "stop";
    download.hidden = action !== "download";
  }

  async function inspect() {
    const current = ++revision;
    show("Checking required files…");
    try {
      const state = await engine.downloadState(choice());
      if (current !== revision) return;
      if (state === "cached-and-verified") show("");
      else show(engine.saveData ? "Data Saver is on. Download the files when ready." : "Files are needed for this run.", "download");
    } catch (error) {
      if (current === revision) show(error.message ?? String(error), "download");
    }
  }

  async function start(showCheck = true) {
    if (active) return;
    const controller = active = new AbortController();
    ++revision;
    if (showCheck) show("Checking required files…", "stop");
    try {
      await engine.download({
        ...choice(),
        signal: controller.signal,
        onProgress: ({ receivedBytes, totalBytes }) => {
          if (active === controller && totalBytes) show(`Downloading required files, ${mb(receivedBytes)} of ${mb(totalBytes)} MB`, "stop");
        },
      });
      if (active === controller) show("");
    } catch (error) {
      if (active !== controller) return;
      show(error.name === "AbortError" ? "Download stopped." : error.message ?? String(error), "download");
    } finally {
      if (active === controller) active = undefined;
    }
  }

  stop.addEventListener("click", () => {
    show("Stopping download…");
    active?.abort();
  });
  download.addEventListener("click", () => void start());
  function changeChoice() {
    active?.abort();
    active = undefined;
    void inspect();
  }
  fast.addEventListener("change", changeChoice);
  backend.addEventListener("change", changeChoice);
  if (engine.saveData) void inspect();
  else void start();

  return {
    startIfNeeded() {
      void start(false);
    },
  };
}
