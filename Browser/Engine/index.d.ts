export type Stage = "decoding" | "analysing" | "model" | "denoising" | "restoring" | "exporting";
export type Backend = "cpu" | "gpu";
export type DownloadState = "not-downloaded" | "downloading" | "cached-and-verified";

export interface RunAssets {
  fast?: boolean;
  backend?: Backend;
}

export interface DownloadOptions extends RunAssets {
  /** Stops the shared transfers and rejects their waiters. Fully verified files remain cached. */
  signal?: AbortSignal;
  /** Counts decoded response bytes across the files missing when the call began. */
  onProgress?: (progress: { receivedBytes: number; totalBytes: number }) => void;
}

export interface Capabilities {
  webgpu: {
    available: boolean;
    reason?: string;
    adapterInfo?: {
      vendor?: string;
      architecture?: string;
      device?: string;
      description?: string;
      isFallbackAdapter?: boolean;
      subgroupMinSize?: number;
      subgroupMaxSize?: number;
    };
  };
}

export interface Progress {
  stage: Stage;
  audioSeconds?: number;
  completedHops?: number;
  totalHops?: number;
  etaSeconds?: number | null;
  threads?: 1 | 4;
  backend?: Backend;
  model?: "DPDFNet-2" | "DPDFNet-8";
  modelSource?: "network" | "cache";
}

export interface EnhanceOptions {
  fast?: boolean;
  threads?: 1 | 4;
  backend?: Backend;
  signal?: AbortSignal;
  onProgress?: (progress: Progress) => void;
}

export interface Enhancement {
  /** OPFS-backed WAV files. Revoke object URLs before calling dispose. */
  wav: File;
  before: File;
  /** Fixed gain relative to the decoded input. */
  beforeGainDb: number;
  downloadName: string;
  duration: number;
  samples: number;
  sourceRate: number;
  inputLufs: number;
  threads: 1 | 4;
  backend: Backend;
  model: "DPDFNet-2" | "DPDFNet-8";
  modelSource: "network" | "cache";
  timings: {
    decodingAndAnalysisMs: number;
    denoiseWithModelMs: number;
    restorationAndExportMs: number;
    renderMs: number;
  };
  resources: { path: string; transferredBytes: number; encodedBytes: number; rawBytes: number }[];
  dispose(): Promise<void>;
}

export interface Enhancer {
  /** Reads the local Data Saver preference without a request. Undefined when unreported. */
  readonly saveData: boolean | undefined;
  /** Probes the local adapter without a network request. */
  capabilities(): Promise<Capabilities>;
  /** May contact asset publishers. Call only after the visitor agrees. */
  download(options?: DownloadOptions): Promise<void>;
  /** Checks verified cache entries and in-flight work without reading file bodies or making requests. */
  downloadState(options?: RunAssets): Promise<DownloadState>;
  /** May contact the selected runtime publisher. Call only after the visitor agrees. */
  prepare(file: File, options?: { backend?: Backend; signal?: AbortSignal }): Promise<void>;
  cancelPreparation(): void;
  /** May contact asset publishers. Call only after the visitor agrees. */
  enhance(file: File, options?: EnhanceOptions): Promise<Enhancement>;
}

export interface EnhancerOptions {
  modelUrls?: { fast?: string | URL; full?: string | URL };
  wasmUrls?: { cpu?: string | URL; gpu?: string | URL };
}

/** Importing this module and creating an enhancer do not contact asset publishers. */
export function createEnhancer(options?: EnhancerOptions): Enhancer;
/** May contact asset publishers. Call only after the visitor agrees. */
export function enhance(file: File, options?: EnhanceOptions): Promise<Enhancement>;
