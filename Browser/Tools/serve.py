#!/usr/bin/env python3
"""Serve the test page and browser engine on loopback."""

import argparse
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "Generated/Public"
LOCAL = ROOT / "Generated/Local"


class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        path = PurePosixPath(unquote(urlsplit(self.path).path))
        self.encoded = False
        self.page = path == PurePosixPath("/")
        if self.page:
            asset = ROOT / "Test_Page/index.html"
        elif path == PurePosixPath("/Third_Party_Notices.md"):
            asset = ROOT / "Third_Party_Notices.md"
        else:
            asset = (ROOT / str(path).lstrip("/")).resolve()
            engine_root = ROOT / "Engine"
            engine = (asset.is_relative_to(engine_root) and asset.suffix == ".js"
                      and asset.name != "decoder.js" and not asset.is_relative_to(engine_root / "Decoder"))
            test_script = asset.parent == ROOT / "Test_Page" and asset.suffix == ".js"
            helpers = asset.is_relative_to(PUBLIC / "Dsp/snippets") and asset.suffix == ".js"
            codec = asset.parent == PUBLIC / "Decoders" and asset.suffix == ".js"
            runtime = (asset.parent == PUBLIC / "Ort" and asset.suffix == ".mjs"
                       or asset.parent == PUBLIC / "Dsp" and asset.suffix in (".js", ".wasm"))
            fixture = (asset.parent == LOCAL / "Models" and asset.suffix == ".onnx"
                       or asset.parent == LOCAL / "Ort" and asset.suffix == ".wasm")
            if not (engine or test_script or helpers or codec or runtime or fixture
                    or asset in (PUBLIC / "decoder.js", PUBLIC / "assets.js", PUBLIC / "Third_Party_Licenses.txt")):
                self.send_error(HTTPStatus.NOT_FOUND, "Choose the audio test page or a browser engine asset.")
                return None
        if not asset.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Run Browser/Tools/build.sh to produce the audio engine assets.")
            return None
        accepted = [part.strip().split(";")[0] for part in self.headers.get("Accept-Encoding", "").split(",")]
        variants = LOCAL if asset.is_relative_to(LOCAL) else PUBLIC
        compressed = variants / "Brotli" / asset.relative_to(ROOT)
        self.encoded = "br" in accepted and compressed.is_file() and compressed.stat().st_mtime_ns >= asset.stat().st_mtime_ns
        payload = compressed if self.encoded else asset
        result = payload.open("rb")
        try:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", self.guess_type(str(asset)))
            self.send_header("Content-Length", str(payload.stat().st_size))
            self.end_headers()
        except BaseException:
            result.close()
            raise
        return result

    def guess_type(self, path):
        types = {".onnx": "application/octet-stream", ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm"}
        return types.get(Path(path).suffix) or super().guess_type(path)

    def end_headers(self):
        if self.server.isolated:
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Vary", "Accept-Encoding")
        if getattr(self, "encoded", False):
            self.send_header("Content-Encoding", "br")
        self.send_header("Cache-Control", "no-store" if getattr(self, "page", False) else "public, max-age=3600")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8874)
    parser.add_argument("--isolated", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.isolated = args.isolated
        print(f"Serving audio-enhance at http://127.0.0.1:{args.port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
