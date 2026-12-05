"""Fill the page template with the comparison data."""

from __future__ import annotations

import html
from importlib import resources
import json


_DATA_MARKER = "/*__COMPARISON_DATA__*/null"
_TITLE_MARKER = "__COMPARISON_TITLE__"


def render_page(data: dict[str, object], title: str) -> str:
    template = resources.files("audio_enhancement.compare").joinpath("page.html").read_text("utf-8")
    for marker in (_DATA_MARKER, _TITLE_MARKER):
        if marker not in template:
            raise RuntimeError(f"page.html lost its placeholder {marker!r}; the template and page.py disagree.")
    # The data sits inside a <script>; "</" would let a file name close the tag early.
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return template.replace(_TITLE_MARKER, html.escape(title)).replace(_DATA_MARKER, payload)
