#!/usr/bin/env python3
"""Entrypoint for the make.fun news-image-20261128 entry.

Your program writes one image that sums up the world's news of Saturday
28 November 2026 to `/output/entry.png`.

The entry image is the bundled `entry.png` beside this file: a 1024x1024
PNG front page ("THE WORLD — Saturday 28 November 2026", 27
stories, drawn editorial illustrations, no photographs), rendered at build
time by `build.py` (Python PIL) from the design blueprint for this entry.
The bundled image is 285,098 bytes, sha256
7c8176e8ed391dd39c1ae593a363b6c71da3b8e526e24e544037f41317551479.
This program copies it byte for byte to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output) after verifying the competition gates: a whole PNG,
at most 1,048,576 bytes and exactly 1024x1024 pixels. Two runs write
byte-identical output (same SHA-256).

Usage:
    python3 main.py [--report]

Outside the grader: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import hashlib
import os
import struct
import sys
import zlib

MAX_BYTES = 1_048_576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SOI = b"\xff\xd8"
JPEG_EOI = b"\xff\xd9"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read width/height from a PNG byte string and prove it is whole.

    Walks every chunk, verifies each chunk's CRC, records dimensions from
    IHDR, requires at least one IDAT chunk carrying image data, decompresses
    the IDAT payload to prove it is valid zlib data, and requires the IEND
    chunk at the end. Raises ValueError on any structural problem.
    """
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG byte string (bad signature)")
    pos = 8
    width = height = None
    seen_idat = False
    idat_closed = False
    ihdr_count = 0
    first_chunk = True
    idat_payload = bytearray()
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            raise ValueError(f"chunk {ctype!r} overruns the file")
        chunk = data[pos + 8:end - 4]
        (crc_stored,) = struct.unpack(">I", data[end - 4:end])
        crc_actual = zlib.crc32(ctype)
        crc_actual = zlib.crc32(chunk, crc_actual)
        if crc_actual != crc_stored:
            raise ValueError(f"chunk {ctype!r} has a bad CRC")
        if first_chunk and ctype != b"IHDR":
            raise ValueError("first chunk is not IHDR")
        first_chunk = False
        if ctype == b"IHDR":
            ihdr_count += 1
            if ihdr_count > 1:
                raise ValueError("duplicate IHDR chunk")
            if length != 13:
                raise ValueError("IHDR has the wrong length")
            width, height = struct.unpack(">II", chunk[:8])
        elif ctype == b"IDAT":
            if idat_closed:
                raise ValueError("IDAT chunk after the IDAT run ended")
            seen_idat = True
            idat_payload += chunk
        elif ctype == b"IEND":
            if pos + 8 + 4 != len(data) or length != 0:
                raise ValueError("trailing bytes after IEND")
            if width is None or height is None:
                raise ValueError("no IHDR before IEND")
            if not seen_idat:
                raise ValueError("no IDAT chunk")
            # prove the IDAT payload is exactly one complete zlib stream
            decomp = zlib.decompressobj()
            try:
                decomp.decompress(bytes(idat_payload))
            except zlib.error as exc:
                raise ValueError(f"IDAT payload does not decompress: {exc}")
            if not decomp.eof or decomp.unused_data:
                raise ValueError("IDAT payload is not one complete stream")
            return width, height
        else:
            if seen_idat:
                idat_closed = True
        pos = end
    raise ValueError("no IEND chunk")


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Read width/height from a JPEG byte string and prove it ends cleanly."""
    if len(data) < 3 or data[:2] != JPEG_SOI:
        raise ValueError("not a JPEG byte string (bad SOI marker)")
    if data[-2:] != JPEG_EOI:
        raise ValueError("no JPEG end marker")
    pos = 2
    while pos + 9 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("bad JPEG segment marker")
        marker = data[pos + 1]
        if marker == 0xD9:
            raise ValueError("no JPEG frame header before EOI")
        if marker == 0xDA:
            return (-1, -1)  # scan data follows; size already proven by EOI
        (length,) = struct.unpack(">H", data[pos + 2:pos + 4])
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("no JPEG frame header")


def check_image(data: bytes) -> tuple[int, int]:
    """Return (width, height) or raise ValueError; also enforces the cap."""
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"entry image is {len(data):,} bytes (max {MAX_BYTES:,})")
    if data[:8] == PNG_SIGNATURE:
        return png_dimensions(data)
    if data[:2] == JPEG_SOI:
        return jpeg_dimensions(data)
    raise ValueError("entry image is neither PNG nor JPEG (by first bytes)")


def main(argv: list[str]) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    with open(src, "rb") as fh:
        data = fh.read()
    width, height = check_image(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        print(f"entry image is {width}x{height} "
              f"(expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT})",
              file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(dst, "wb") as fh:
        fh.write(data)
    if "--report" in argv:
        print(f"entry.png: {len(data):,} bytes, "
              f"{width}x{height}, sha256 {sha256_bytes(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
