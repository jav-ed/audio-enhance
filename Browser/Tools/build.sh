#!/usr/bin/env bash
set -euo pipefail

browser="$(cd "$(dirname "$0")/.." && pwd)"
cd "$browser"
mkdir -p Generated/Public/Dsp
bun install --frozen-lockfile --cache-dir ./Generated/Bun_Cache
CARGO_HOME="$browser/Generated/Cargo" CARGO_TARGET_DIR="$browser/Generated/Target" \
  RUSTFLAGS='-C target-feature=+simd128' cargo build --locked --release --target wasm32-unknown-unknown --manifest-path Dsp/Cargo.toml
wasm-bindgen --target web --out-dir Generated/Public/Dsp --out-name dsp --no-typescript \
  Generated/Target/wasm32-unknown-unknown/release/audio_enhance_browser_dsp.wasm
bun build Engine/decoder.js --target=browser --minify --outfile=Generated/Public/decoder.js
mkdir -p Generated/Public/Decoders
for codec in flac opus vorbis; do
  # Independent entry points keep each codec's embedded WASM out of the demuxer.
  bun build "Engine/Decoder/$codec.js" --target=browser --minify \
    --outfile="Generated/Public/Decoders/$codec.js" --metafile="Generated/decoder-$codec.json"
done
python3 Tools/prepare_assets.py
CARGO_HOME="$browser/Generated/Cargo" python3 Tools/notices.py
python3 Tools/compress.py
