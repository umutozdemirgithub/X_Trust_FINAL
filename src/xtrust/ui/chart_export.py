"""Non-destructive, bounded PNG export for scientific plots."""
import base64
from pathlib import Path


def write_chart_png(path: Path, data_url: str) -> None:
    prefix = "data:image/png;base64,"
    if not data_url.startswith(prefix) or len(data_url) > 32_000_000:
        raise ValueError("Invalid or oversized chart image")
    raw = base64.b64decode(data_url[len(prefix):], validate=True)
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG signature")
    if path.suffix.lower() != ".png":
        raise ValueError("PNG extension required")
    with path.open("xb") as stream:
        stream.write(raw)
