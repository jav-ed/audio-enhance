#!/usr/bin/env python3
"""Record approved binary assets and stage local scripts and loopback fixtures."""

import hashlib
import json
import math
import os
import shutil
from pathlib import Path

BROWSER = Path(__file__).resolve().parents[1]
PUBLIC = BROWSER / "Generated/Public"
LOCAL = BROWSER / "Generated/Local"
APPROVED = {
    "8": ("dpdfnet8_48khz_hr.onnx", "7b3afbb260a08fe9af3d16e3bda992971be1e7e951d1dee7c2d235f5c43f5631"),
    "2": ("dpdfnet2_48khz_hr.onnx", "7f0575a5cec0ba4ffd8f8bd657e06d007e4ccdd955d76faab922b9d3291dc14b"),
}
MODEL_COMMIT = "dd6818d00f50c836fed43a6243ebe49116de5964"
UPSTREAM = f"https://huggingface.co/Ceva-IP/DPDFNet/resolve/{MODEL_COMMIT}/onnx/"
RUNTIME = {
    "cpu": ("ort.wasm.min.mjs", "ort-wasm-simd-threaded"),
    "gpu": ("ort.webgpu.min.mjs", "ort-wasm-simd-threaded.asyncify"),
}


def varint(data, offset):
    value = 0
    for shift in range(0, 70, 7):
        byte = data[offset]
        offset += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, offset
    raise ValueError(f"Invalid ONNX protobuf varint at byte {offset}")


def fields(data):
    # ONNX protobuf uses scalar varints and tagged length-delimited submessages.
    # Skip fixed-width fields while reading the graph and metadata headers.
    offset = 0
    while offset < len(data):
        tag, offset = varint(data, offset)
        wire = tag & 7
        if wire == 0:
            value, offset = varint(data, offset)
        elif wire == 2:
            size, offset = varint(data, offset)
            end = offset + size
            if end > len(data):
                raise ValueError(f"Truncated ONNX protobuf field {tag >> 3}")
            value = data[offset:end]
            offset = end
        elif wire in (1, 5):
            offset += 8 if wire == 1 else 4
            continue
        else:
            raise ValueError(f"Unsupported ONNX protobuf wire type {wire}")
        yield tag >> 3, value


def recurrent_seed(metadata):
    state_size = int(metadata["state_size"])
    normals = []
    for prefix in ("erb", "spec"):
        size = int(metadata[f"{prefix}_norm_state_size"])
        initial = [float(value) for value in metadata[f"{prefix}_norm_init"].split(",")]
        if len(initial) != size or size <= 0 or not all(map(math.isfinite, initial)):
            raise ValueError(f"Unexpected {prefix} normalization seed length or value")
        normals.extend(initial)
    if len(normals) > state_size:
        raise ValueError(f"Seed has {len(normals)} values but state holds {state_size}")
    return state_size, normals


def asset(name, url, data):
    return {"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "url": url}


def remove_legacy(path):
    path.unlink(missing_ok=True)
    (PUBLIC / "Brotli" / path.relative_to(BROWSER)).unlink(missing_ok=True)


def stage_models():
    models = {}
    home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    installed = Path(os.environ.get("AUDIO_ENHANCE_MODELS") or home / "audio-enhance/models")
    dest = LOCAL / "Models"
    dest.mkdir(parents=True, exist_ok=True)
    for model_id, (name, expected) in APPROVED.items():
        path = installed / name
        if not path.is_file():
            raise FileNotFoundError(f"Place the approved model at {path}, from {UPSTREAM}{name}. Expected SHA-256 {expected}.")
        data = path.read_bytes()
        record = asset(name, UPSTREAM + name, data)
        if record["sha256"] != expected:
            raise ValueError(f"{path} has SHA-256 {record['sha256']}, expected {expected}. Use {record['url']}.")
        metadata = {}
        for tag, value in fields(memoryview(data)):
            if tag == 14:
                pair = dict(fields(value))
                metadata[bytes(pair[1]).decode()] = bytes(pair[2]).decode()
        size, seed = recurrent_seed(metadata)
        (dest / name).write_bytes(data)
        models[model_id] = {**record, "stateSize": size, "seed": seed}
        remove_legacy(PUBLIC / "Models" / name)
    return models


def stage_runtime():
    version = json.loads((BROWSER / "package.json").read_text())["dependencies"]["onnxruntime-web"]
    package = BROWSER / "node_modules/onnxruntime-web"
    installed = json.loads((package / "package.json").read_text())["version"]
    if installed != version:
        raise ValueError(f"ONNX Runtime Web is {installed}, expected the exact package.json version {version}.")
    cdn = f"https://cdn.jsdelivr.net/npm/onnxruntime-web@{version}/dist/"
    runtime = PUBLIC / "Ort"
    binaries = LOCAL / "Ort"
    for folder in (runtime, binaries):
        folder.mkdir(parents=True, exist_ok=True)
    records = {}
    for backend, (entry, stem) in RUNTIME.items():
        factory = f"{stem}.mjs"
        name = f"{stem}.wasm"
        for script in (entry, factory):
            shutil.copyfile(package / "dist" / script, runtime / script)
        data = (package / "dist" / name).read_bytes()
        (binaries / name).write_bytes(data)
        records[backend] = {**asset(name, cdn + name, data), "entry": entry, "factory": factory}
        remove_legacy(runtime / name)
    return version, records


def main():
    models = stage_models()
    version, runtimes = stage_runtime()
    remove_legacy(PUBLIC / "models.js")
    bad = [path for path in PUBLIC.rglob("*")
           if path.is_file() and (path.suffix == ".onnx" or path.match("ort*.wasm"))]
    if bad:
        raise ValueError(f"Public browser output contains publisher binaries: {bad}. Remove the stale generated files.")
    data = {"modelCommit": MODEL_COMMIT, "ortVersion": version, "models": models, "runtimes": runtimes}
    (PUBLIC / "assets.js").write_text("".join(
        f"export const {name} = {json.dumps(value, separators=(',', ':'))};\n" for name, value in data.items()
    ))


if __name__ == "__main__":
    main()
