#!/usr/bin/env python3
"""Make loopback Brotli variants and report encoded and source body sizes."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "Generated/Public"
LOCAL = ROOT / "Generated/Local"


def compress(path):
    destination = LOCAL if path.is_relative_to(LOCAL) else PUBLIC
    where = destination / "Brotli" / path.relative_to(ROOT)
    where.parent.mkdir(parents=True, exist_ok=True)
    if not where.exists() or where.stat().st_mtime_ns < path.stat().st_mtime_ns:
        temporary = where.with_suffix(where.suffix + ".tmp")
        subprocess.run(["brotli", "-f", "-q", "9", "-o", temporary, path], check=True)
        temporary.replace(where)
    return {
        "path": "/" + (path.relative_to(ROOT).as_posix() if path.name != "index.html" else ""),
        "raw": path.stat().st_size,
        "brotli": where.stat().st_size,
    }


def main():
    files = [ROOT / "Test_Page/index.html", ROOT / "Third_Party_Notices.md"]
    engine = ROOT / "Engine"
    files.extend(path for path in engine.rglob("*.js")
                 if path.name != "decoder.js" and not path.is_relative_to(engine / "Decoder"))
    files.extend((ROOT / "Test_Page").glob("*.js"))
    for folder in (PUBLIC / "Dsp", PUBLIC / "Ort", PUBLIC / "Decoders", LOCAL / "Models", LOCAL / "Ort"):
        files.extend(path for path in folder.rglob("*") if path.is_file())
    files.extend([PUBLIC / "decoder.js", PUBLIC / "assets.js", PUBLIC / "Third_Party_Licenses.txt"])
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(compress, sorted(files)))
    (ROOT / "Generated/transfer-sizes.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
