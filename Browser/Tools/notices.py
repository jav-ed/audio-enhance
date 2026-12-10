#!/usr/bin/env python3
"""Collect the redistributable notices for the exact browser build."""

import json
from pathlib import Path
import subprocess
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Generated/Public/Third_Party_Licenses.txt"
EXTERNAL = {
    "ONNX Runtime Web 1.31.1 license": "https://raw.githubusercontent.com/microsoft/onnxruntime/v1.31.1/LICENSE",
    "ONNX Runtime Web 1.31.1 third-party notices": "https://raw.githubusercontent.com/microsoft/onnxruntime/v1.31.1/ThirdPartyNotices.txt",
    "Ceva DPDFNet models (Apache-2.0)": "https://www.apache.org/licenses/LICENSE-2.0.txt",
    "libFLAC (BSD-3-Clause)": "https://raw.githubusercontent.com/xiph/flac/1507800de4b70e21be71f38caa0d9079d0bc6e45/COPYING.Xiph",
    "libvorbis (BSD-3-Clause)": "https://raw.githubusercontent.com/xiph/vorbis/84c023699cdf023a32fa4ded32019f194afcdad0/COPYING",
    "libogg (BSD-3-Clause)": "https://raw.githubusercontent.com/xiph/ogg/3069cc2bb44160982cdb21b2b8f0660c76b17572/COPYING",
    "MIT license text for the packet driver packages": "https://raw.githubusercontent.com/spdx/license-list-data/v3.26.0/text/MIT.txt",
}


def license_files(directory):
    return sorted(path for path in directory.iterdir() if path.is_file()
                  and path.name.upper().startswith(("LICENSE", "COPYING", "NOTICE")))


def section(text, title, source, body):
    text.extend(("\n" + "=" * 70, title, source, body.rstrip(), ""))


def main():
    report = subprocess.check_output(
        ["cargo", "metadata", "--locked", "--format-version", "1",
         "--filter-platform", "wasm32-unknown-unknown", "--manifest-path", str(ROOT / "Dsp/Cargo.toml")],
    )
    text = ["Audio Enhance browser build. Licenses and notices."]
    section(text, "Audio Enhance and Voice DSP", "Source repository LICENSE", (ROOT.parent / "LICENSE").read_text())
    npm = ROOT / "node_modules"
    for directory in [ROOT / "Dsp/src/Hushmic", npm / "mediabunny",
                      npm / "@audio/decode-opus", npm / "simple-yenc"]:
        for path in license_files(directory):
            section(text, directory.name, path.name, path.read_text())
    for name in ("flac", "ogg-vorbis", "common"):
        package = json.loads((npm / "@wasm-audio-decoders" / name / "package.json").read_text())
        author = package["author"]["name"]
        section(text, f"{package['name']} {package['version']} ({package['license']})",
                package["homepage"], f"Author: {author}\nLicense declared in the pinned package metadata: {package['license']}.")
    puff = npm / "@wasm-audio-decoders/common/src/puff/puff.h"
    section(text, "puff (zlib license)", "https://github.com/madler/zlib/tree/master/contrib/puff", puff.read_text())
    for package in sorted(json.loads(report)["packages"], key=lambda item: item["name"]):
        if not package["source"]:
            continue
        name, version = package["name"], package["version"]
        package_title = f"{name} {version} ({package['license']})"
        files = license_files(Path(package["manifest_path"]).parent)
        if not files:
            raise RuntimeError(f"No license file was included in {package_title}. Obtain it from the pinned upstream source.")
        for path in files:
            section(text, package_title, path.name, path.read_text())
    downloads = ROOT / "Generated/Notices"
    downloads.mkdir(exist_ok=True)
    for index, (title, url) in enumerate(EXTERNAL.items(), 1):
        staged = downloads / f"{index}.txt"
        if not staged.exists():
            with urlopen(url, timeout=30) as response:
                staged.write_bytes(response.read())
        section(text, title, url, staged.read_text(encoding="utf-8-sig"))
    OUT.write_text("\n".join(text))


if __name__ == "__main__":
    main()
