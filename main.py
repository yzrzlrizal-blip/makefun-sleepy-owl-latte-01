#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art.

The entry is one committed picture, `latte.jpg`: a tiny yawning owl in a
cafe apron pouring steamed milk into a ceramic mug, revealing a crooked
heart. It is JPEG-encoded at 1024x1024 (the gate accepts PNG or JPEG
bytes at /output/entry.png, at most 1 MiB and 1024x1024).

This program validates the picture with only the standard library --
JPEG framing, dimensions and size -- then byte-copies it into the
grader output directory. No Pillow is needed at grade time, and the
output is byte-identical on every run.
"""

import os
import shutil
import struct
import sys
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_SIDE = 1024
PICTURE = "latte.jpg"
OUTPUT_NAME = "entry.png"

# Start-of-frame markers that carry image dimensions (all but DHT/JPG/DAC).
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
}


class PictureError(ValueError):
    """The committed picture does not meet the gate."""


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from the JPEG start-of-frame."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise PictureError("missing JPEG start-of-image marker")
    if data[-2:] != b"\xff\xd9":
        raise PictureError("missing JPEG end-of-image marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise PictureError(f"expected marker at offset {pos}")
        marker = data[pos + 1]
        if marker in SOF_MARKERS:
            # Segment: length(2) precision(1) height(2) width(2).
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            break
        (length,) = struct.unpack_from(">H", data, pos + 2)
        if length < 2:
            raise PictureError(f"bad segment length at offset {pos}")
        pos += 2 + length
    raise PictureError("no start-of-frame segment found")


def load_picture(path: Path) -> bytes:
    data = path.read_bytes()
    if not data:
        raise PictureError(f"{path.name} is empty")
    if len(data) > MAX_BYTES:
        raise PictureError(f"{path.name} is {len(data)} bytes, over 1 MiB")
    width, height = jpeg_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise PictureError(f"{path.name} is {width}x{height}, over 1024")
    return data


def clear_directory(directory: Path) -> None:
    """Empty the output directory without removing it (it may be a mount)."""
    directory.mkdir(parents=True, exist_ok=True)
    for child in directory.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def main() -> int:
    repo = Path(__file__).resolve().parent
    try:
        data = load_picture(repo / PICTURE)
    except (OSError, PictureError) as exc:
        print(f"entry picture invalid: {exc}", file=sys.stderr)
        return 1
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    clear_directory(out_dir)
    (out_dir / OUTPUT_NAME).write_bytes(data)
    print(f"wrote {OUTPUT_NAME} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
