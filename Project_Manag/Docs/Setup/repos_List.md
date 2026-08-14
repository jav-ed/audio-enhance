# Setup: External Reference Repos

External source and documentation checkouts live under the gitignored `/Repos/` folder. This manifest is the tracked source of truth for optional shallow clones used to inspect upstream implementation details.

- **DeepFilterNet**: upstream source reference for denoising behavior, model integration, and release comparison. Production runtime imports the locked `deepfilternet` package from the uv environment and does not import this checkout.
  - URL: https://github.com/Rikorose/DeepFilterNet
  - Clone: `git clone --depth 1 https://github.com/Rikorose/DeepFilterNet.git Repos/DeepFilterNet`
