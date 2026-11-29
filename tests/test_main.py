#!/usr/bin/env python3
"""Tests for the news-image-20261128 entry.

Covers: gate limits (PNG whole, <= 1 MiB, exactly 1024x1024), byte
determinism across two runs, main.py stdlib-only behaviour, fact
consistency (no invented clock times, Kunar toll single version, claim
labelling), region/story/pin arithmetic, and the 14 px legibility floor.
Run: python3 -m unittest discover -s tests -v
"""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import build as build_mod
import main as main_mod

ENTRY = os.path.join(ROOT, "entry.png")


def sha256_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


class TestEntryImage(unittest.TestCase):
    def test_png_valid_and_sized(self):
        with open(ENTRY, "rb") as fh:
            data = fh.read()
        self.assertLessEqual(len(data), 1_048_576, "over 1 MiB cap")
        w, h = main_mod.check_image(data)
        self.assertEqual((w, h), (1024, 1024))

    def test_png_chunks_whole(self):
        with open(ENTRY, "rb") as fh:
            data = fh.read()
        # check_image walks every chunk + CRC + IDAT decompress + IEND
        w, h = main_mod.png_dimensions(data)
        self.assertEqual((w, h), (1024, 1024))

    def test_build_deterministic(self):
        before = sha256_file(ENTRY)
        subprocess.run([sys.executable, "build.py"], cwd=ROOT,
                       check=True, capture_output=True, timeout=120)
        after = sha256_file(ENTRY)
        self.assertEqual(before, after, "rebuild changed entry.png bytes")

    def test_main_two_runs_byte_identical(self):
        with tempfile.TemporaryDirectory() as d1, \
                tempfile.TemporaryDirectory() as d2:
            for out in (d1, d2):
                env = dict(os.environ, MAKEFUN_OUTPUT_DIR=out)
                proc = subprocess.run(
                    [sys.executable, "main.py"], cwd=ROOT, env=env,
                    capture_output=True, text=True, timeout=60)
                self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(sha256_file(os.path.join(d1, "entry.png")),
                             sha256_file(os.path.join(d2, "entry.png")))
            self.assertEqual(sha256_file(os.path.join(d1, "entry.png")),
                             sha256_file(ENTRY))

    def test_main_report(self):
        with tempfile.TemporaryDirectory() as out:
            env = dict(os.environ, MAKEFUN_OUTPUT_DIR=out)
            proc = subprocess.run(
                [sys.executable, "main.py", "--report"], cwd=ROOT, env=env,
                capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(sha256_file(ENTRY), proc.stdout)
            self.assertIn("1024x1024", proc.stdout)

    def test_main_rejects_corrupt_png(self):
        with open(ENTRY, "rb") as fh:
            data = bytearray(fh.read())
        data[40] ^= 0xFF  # corrupt a byte inside IHDR/IDAT area
        with self.assertRaises(ValueError):
            main_mod.png_dimensions(bytes(data))

    def test_main_rejects_duplicate_ihdr(self):
        # Insert a verbatim copy of the IHDR chunk right after IHDR.
        with open(ENTRY, "rb") as fh:
            data = fh.read()
        ihdr_end = 8 + 4 + 4 + 13 + 4  # sig + len + type + data + crc
        doubled = data[:ihdr_end] + data[8:ihdr_end] + data[ihdr_end:]
        with self.assertRaises(ValueError):
            main_mod.png_dimensions(doubled)

    def test_main_rejects_trailing_zlib_bytes(self):
        # Append garbage to the LAST IDAT chunk's payload (fix length +
        # CRC) so the zlib stream has trailing unused bytes.
        import struct
        import zlib
        with open(ENTRY, "rb") as fh:
            data = fh.read()
        # first pass: locate the last IDAT chunk
        pos = 8
        last_idat = None
        while pos + 8 <= len(data):
            (length,) = struct.unpack(">I", data[pos:pos + 4])
            ctype = data[pos + 4:pos + 8]
            if ctype == b"IDAT":
                last_idat = pos
            pos += 8 + length + 4
        self.assertIsNotNone(last_idat, "no IDAT chunk in entry.png")
        pos = 8
        out = bytearray(data[:8])
        while pos + 8 <= len(data):
            (length,) = struct.unpack(">I", data[pos:pos + 4])
            ctype = data[pos + 4:pos + 8]
            chunk = data[pos + 8:pos + 8 + length]
            end = pos + 8 + length + 4
            if pos == last_idat:
                chunk = chunk + b"\x00\x00"
                length += 2
            crc = zlib.crc32(ctype)
            crc = zlib.crc32(chunk, crc)
            out += struct.pack(">I", length) + ctype + chunk
            out += struct.pack(">I", crc)
            pos = end
        with self.assertRaises(ValueError):
            main_mod.png_dimensions(bytes(out))

    def test_main_rejects_wrong_size(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            small = os.path.join(tmp, "entry.png")
            Image.new("RGB", (512, 512), "white").save(small)
            with open(small, "rb") as fh:
                data = fh.read()
            w, h = main_mod.check_image(data)
            self.assertNotEqual((w, h), (1024, 1024))

    def test_main_stdlib_only(self):
        import ast
        with open(os.path.join(ROOT, "main.py")) as fh:
            tree = ast.parse(fh.read())
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.add((node.module or "").split(".")[0])
        allowed = {"hashlib", "os", "struct", "sys", "zlib"}
        self.assertTrue(imports <= allowed, f"non-stdlib import: {imports}")


class TestStoryTable(unittest.TestCase):
    def test_numbers_and_regions(self):
        nums = [s["num"] for s in build_mod.STORIES]
        self.assertEqual(nums, list(range(1, 28)))
        self.assertEqual(len(build_mod.STORIES), 27)
        from collections import Counter
        counts = Counter(s["region"] for s in build_mod.STORIES)
        self.assertEqual(dict(counts), build_mod.REGION_COUNTS)
        self.assertEqual(sum(counts.values()), 27)

    def test_pins_cover_all_stories(self):
        self.assertEqual(sorted(build_mod.PINS), list(range(1, 28)))
        # every pin pill inside the map viewport (16..360, 803..919)
        for n, ((ax, ay), (px, py)) in build_mod.PINS.items():
            pw = 16 if n < 10 else 20
            self.assertGreaterEqual(px - pw // 2, 16)
            self.assertLessEqual(px + pw // 2, 360)
            self.assertGreaterEqual(py - 7, 803)
            self.assertLessEqual(py + 8, 919)

    def test_pin_pills_do_not_overlap(self):
        boxes = []
        for n in range(1, 28):
            (ax, ay), (px, py) = build_mod.PINS[n]
            pw = 16 if n < 10 else 20
            boxes.append((px - pw // 2, py - 7, px + pw // 2, py + 8))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                overlap = not (a[2] <= b[0] or b[2] <= a[0]
                               or a[3] <= b[1] or b[3] <= a[1])
                self.assertFalse(overlap, f"pins {i + 1} and {j + 1} overlap")

    def test_no_story_text_below_14px(self):
        # render once, then inspect every font size actually loaded
        build_mod.render()
        small = [k for k in build_mod._font_cache if k[1] < 14]
        self.assertEqual(small, [], f"fonts below 14px floor: {small}")

    def test_fact_consistency(self):
        build_mod._rendered_text.clear()
        build_mod.render()
        build_mod.fact_checks()  # asserts: no clock times, no 7/99 leak,
        # claim labelled, Sunday noted, date named
        all_text = " ".join(t for t, _ in build_mod._rendered_text)
        self.assertIn("Saturday 28 November 2026", all_text)
        self.assertIn("1,246", all_text)


class TestRepoFiles(unittest.TestCase):
    def test_license_mit(self):
        with open(os.path.join(ROOT, "LICENSE")) as fh:
            text = fh.read()
        self.assertIn("MIT License", text)
        self.assertIn("2026", text)

    def test_readme_badges_and_run(self):
        with open(os.path.join(ROOT, "README.md")) as fh:
            text = fh.read()
        self.assertIn("make.fun/badge/news-image-20261128", text)
        self.assertIn("MAKEFUN_OUTPUT_DIR", text)
        self.assertIn("Saturday,\n28 November 2026", text)

    def test_thumbnail_exists(self):
        thumb = os.path.join(ROOT, "entry-300px.png")
        self.assertTrue(os.path.exists(thumb))
        from PIL import Image
        with Image.open(thumb) as im:
            self.assertEqual(im.size, (300, 300))


if __name__ == "__main__":
    unittest.main()
