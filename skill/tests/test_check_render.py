#!/usr/bin/env python3
"""check_render 的 PNG 解码 + 判定单测（纯标准库）"""
import os
import struct
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import check_render  # noqa: E402
import review_pair  # noqa: E402


def write_png(path, w, h, pixel_fn, channels=3):
    """pixel_fn(x, y) -> (r,g,b[,a])"""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            px = pixel_fn(x, y)
            raw += bytes(px[:channels])
    ctype = {1: 0, 3: 2, 4: 6}[channels]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                 + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


class CheckRenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cr_test_")

    def _mk(self, name, w, h, fn, channels=3):
        p = os.path.join(self.tmp, name)
        write_png(p, w, h, fn, channels)
        return p

    def test_uniform_blank_is_fail(self):
        p = self._mk("blank.png", 48, 48, lambda x, y: (40, 60, 90))
        rep = check_render.analyze(p)
        self.assertEqual(rep["verdict"], "fail")
        fails = [c["id"] for c in rep["checks"] if not c["ok"] and c["level"] == "fail"]
        self.assertIn("not_blank", fails)
        self.assertIn("subject_present", fails)

    def test_centered_subject_ok(self):
        def fn(x, y):
            return (235, 200, 60) if 14 <= x < 34 and 14 <= y < 34 else (24, 30, 58)
        p = self._mk("scene.png", 48, 48, fn)
        rep = check_render.analyze(p)
        self.assertNotEqual(rep["verdict"], "fail")
        by = {c["id"]: c for c in rep["checks"]}
        self.assertTrue(by["not_blank"]["ok"])
        self.assertTrue(by["subject_present"]["ok"])
        self.assertTrue(by["subject_center"]["ok"])
        self.assertTrue(by["not_clipped"]["ok"])
        self.assertGreater(rep["metrics"]["subject_frac"], 0.1)

    def test_off_center_subject_warns(self):
        def fn(x, y):
            return (235, 200, 60) if 2 <= x < 12 and 2 <= y < 12 else (24, 30, 58)
        p = self._mk("corner.png", 48, 48, fn)
        rep = check_render.analyze(p)
        by = {c["id"]: c for c in rep["checks"]}
        self.assertFalse(by["subject_center"]["ok"])

    def test_clipped_subject_warns(self):
        def fn(x, y):
            return (235, 200, 60) if x < 12 and 14 <= y < 34 else (24, 30, 58)
        p = self._mk("clipped.png", 48, 48, fn)
        rep = check_render.analyze(p)
        by = {c["id"]: c for c in rep["checks"]}
        self.assertFalse(by["not_clipped"]["ok"])

    def test_rgba_png_decodes(self):
        def fn(x, y):
            return (235, 200, 60, 255) if 14 <= x < 34 and 14 <= y < 34 else (24, 30, 58, 255)
        p = self._mk("scene_rgba.png", 48, 48, fn, channels=4)
        rep = check_render.analyze(p)
        self.assertGreater(rep["metrics"]["subject_frac"], 0.1)

    def test_all_white_overexposed_warns_exposure(self):
        p = self._mk("white.png", 48, 48, lambda x, y: (255, 255, 255))
        rep = check_render.analyze(p)
        by = {c["id"]: c for c in rep["checks"]}
        self.assertFalse(by["exposure"]["ok"])
        self.assertEqual(rep["verdict"], "fail")  # 因为 not_blank 也挂

    def test_review_pair_compose(self):
        a = self._mk("a.png", 32, 24, lambda x, y: (200, 40, 40))
        b = self._mk("b.png", 40, 60, lambda x, y: (40, 200, 40))
        out = os.path.join(self.tmp, "pair.png")
        W, H = review_pair.compose(a, b, out, height=40, gap=8)
        self.assertTrue(os.path.isfile(out))
        w, h, ch, buf, bps = check_render.read_png(out)
        self.assertEqual((w, h), (W, H))
        self.assertEqual(H, 40)
        # 左右两边主色对得上
        i = (20 * w + 10) * 3
        self.assertGreater(buf[i], 150)
        self.assertLess(buf[i + 1], 100)
        j = (20 * w + W - 10) * 3
        self.assertGreater(buf[j + 1], 150)


if __name__ == "__main__":
    unittest.main()
