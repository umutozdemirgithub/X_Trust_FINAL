"""Non-destructive, bounded PNG export for scientific plots."""
import base64
import json
import struct
import zlib
from pathlib import Path


def embed_provenance(raw: bytes, metadata: dict) -> bytes:
    """Insert one ASCII JSON tEXt chunk immediately before IEND.

    Parse chunk boundaries and reject truncated or trailing data. The original
    image chunks are preserved byte-for-byte.
    """
    payload = b"XTrust-Provenance\0" + json.dumps(metadata, ensure_ascii=True, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode("ascii")
    if len(payload) > 1_000_000:
        raise ValueError("Oversized provenance")
    offset = 8
    while offset + 12 <= len(raw):
        size = struct.unpack_from(">I", raw, offset)[0]
        kind = raw[offset+4:offset+8]
        end = offset + 12 + size
        if end > len(raw):
            break
        if kind == b"tEXt" and raw[offset+8:end-4].startswith(b"XTrust-Provenance\0"):
            raise ValueError("Duplicate provenance")
        if kind == b"IEND":
            if size != 0 or end != len(raw):
                break
            chunk = b"tEXt" + payload
            new = struct.pack(">I", len(payload)) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xffffffff)
            return raw[:offset] + new + raw[offset:]
        offset = end
    raise ValueError("Invalid PNG chunk structure")


def write_chart_png(path: Path, data_url: str, metadata: dict | None = None) -> None:
    prefix = "data:image/png;base64,"
    if not data_url.startswith(prefix) or len(data_url) > 32_000_000:
        raise ValueError("Invalid or oversized chart image")
    raw = base64.b64decode(data_url[len(prefix):], validate=True)
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG signature")
    if path.suffix.lower() != ".png":
        raise ValueError("PNG extension required")
    if metadata is not None:
        raw = embed_provenance(raw, metadata)
    with path.open("xb") as stream:
        stream.write(raw)
