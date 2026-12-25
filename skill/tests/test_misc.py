#!/usr/bin/env python3
"""新增工具单测（纯标准库，不依赖 Blender）：contact_sheet / color_compare / glb_check / mailbox / backup / 状态页 review"""
import json
import os
import struct
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
TOOLS = os.path.join(os.path.dirname(HERE), "tools")
for _p in (HERE, SCRIPTS, TOOLS):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import check_render  # noqa: E402
import color_compare  # noqa: E402
import contact_sheet  # noqa: E402
import glb_check  # noqa: E402
import mailbox  # noqa: E402
import review_pair  # noqa: E402
import status_page  # noqa: E402
import backup  # noqa: E402


def _solid(path, w, h, rgb):
    review_pair.write_png_rgb(path, w, h, bytes(rgb) * (w * h))


class ContactSheetTest(unittest.TestCase):
    def test_grid_layout_and_pixels(self):
        with tempfile.TemporaryDirectory() as d:
            p1, p2, p3 = (os.path.join(d, "a.png"), os.path.join(d, "b.png"), os.path.join(d, "c.png"))
            _solid(p1, 40, 60, (220, 30, 30))
            _solid(p2, 40, 60, (30, 180, 60))
            _solid(p3, 40, 60, (40, 60, 220))
            out = os.path.join(d, "sheet.png")
            w, h, n, cols, rows = contact_sheet.build_sheet([p1, p2, p3], out, cols=2, cell_h=60, gap=10)
            self.assertEqual((n, cols, rows), (3, 2, 2))
            self.assertEqual((w, h), (2 * 40 + 3 * 10, 2 * 60 + 3 * 10))
            W, H, rgb = review_pair._rgb(out)
            self.assertEqual((W, H), (w, h))

            def px(x, y):
                return tuple(rgb[(y * W + x) * 3:(y * W + x) * 3 + 3])

            self.assertEqual(px(30, 40), (220, 30, 30))
            self.assertEqual(px(60 + 20, 40), (30, 180, 60))
            self.assertEqual(px(30, 80 + 30), (40, 60, 220))
            self.assertEqual(px(2, 2), (28, 32, 42))  # 背景 gap 色

    def test_cli_and_empty(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "a.png")
            _solid(p1, 20, 20, (10, 200, 200))
            out = os.path.join(d, "one.png")
            self.assertEqual(contact_sheet.main([out, p1, "--cols", "1", "--h", "20"]), 0)
            self.assertTrue(os.path.isfile(out))
            with self.assertRaises(Exception):
                contact_sheet.build_sheet([os.path.join(d, "nope.png")], os.path.join(d, "x.png"))

    def test_badge_drawn_without_changing_layout(self):
        with tempfile.TemporaryDirectory() as d:
            p1, p2 = os.path.join(d, "a.png"), os.path.join(d, "b.png")
            _solid(p1, 40, 60, (220, 30, 30))
            _solid(p2, 40, 60, (30, 180, 60))
            out = os.path.join(d, "badge.png")
            w, h, n, cols, rows = contact_sheet.build_sheet([p1, p2], out, cols=2, cell_h=60, gap=10, badge=True)
            self.assertEqual((w, h, n, cols, rows), (2 * 40 + 3 * 10, 60 + 2 * 10, 2, 2, 1))
            W, H, rgb = review_pair._rgb(out)

            def px(x, y):
                return tuple(rgb[(y * W + x) * 3:(y * W + x) * 3 + 3])

            s = contact_sheet.badge_scale(60)
            p = max(3, s // 2)
            self.assertEqual(px(10 + p, 10 + p), contact_sheet.BADGE_ACCENT)          # 第一格外框左上角
            self.assertEqual(px(60 + p, 10 + p), contact_sheet.BADGE_ACCENT)          # 第二格也有角标
            has_fg = any(px(x, y) == contact_sheet.BADGE_FG for x in range(13, 40) for y in range(13, 45))
            self.assertTrue(has_fg)                                                   # 白色数字像素存在
            self.assertEqual(px(30, 40), (220, 30, 30))                               # 主体中心仍是原图红色
            self.assertEqual(px(60 + 30, 50), (30, 180, 60))                          # 第二格角标之外仍是原图绿色

    def test_draw_badge_digits(self):
        W, H = 90, 48
        canvas = bytearray(bytes((0, 0, 0)) * (W * H))
        bx, by, bw, bh = contact_sheet.draw_badge(canvas, W, H, 4, 4, "12", 3)
        self.assertGreater(bw, bh)          # 两位数 → 横条
        self.assertEqual(bx, 4 + 3)         # p = max(3, s//2) = 3
        fg = sum(1 for i in range(0, len(canvas), 3) if tuple(canvas[i:i + 3]) == contact_sheet.BADGE_FG)
        self.assertGreater(fg, 50)          # "1" 8 格 + "2" 11 格，放大 3×3 → ~171 像素
        acc = sum(1 for i in range(0, len(canvas), 3) if tuple(canvas[i:i + 3]) == contact_sheet.BADGE_ACCENT)
        self.assertGreater(acc, 0)


class ColorCompareTest(unittest.TestCase):
    def _ref(self, path):
        w = h = 48
        rgb = bytearray()
        for y in range(h):
            for x in range(w):
                rgb += bytes((35, 80, 210) if (14 <= x < 34 and 14 <= y < 34) else (205, 40, 40))
        review_pair.write_png_rgb(path, w, h, rgb)

    def test_same_scores_full(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "ref.png")
            self._ref(p)
            res = color_compare.compare(p, p)
            self.assertAlmostEqual(res["score"], 1.0, places=3)
            self.assertTrue(res["pass"])
            self.assertEqual(len(res["ref_colors"]), 2)

    def test_unrelated_scores_low(self):
        with tempfile.TemporaryDirectory() as d:
            p, g = os.path.join(d, "ref.png"), os.path.join(d, "green.png")
            self._ref(p)
            _solid(g, 48, 48, (30, 170, 60))
            res = color_compare.compare(p, g)
            self.assertLess(res["score"], 0.35)
            self.assertFalse(res["pass"])
            self.assertEqual(color_compare.main([p, g]), 0)
            self.assertEqual(color_compare.main([p, os.path.join(d, "missing.png")]), 1)


def _glb(meshes=1, magic=b"glTF", version=2, with_bin=True):
    j = {"asset": {"version": "2.0", "generator": "unit-test"}, "meshes": [{"name": "m%d" % i} for i in range(meshes)],
         "nodes": [], "materials": [], "accessors": []}
    jb = json.dumps(j).encode("utf-8")
    jb += b" " * ((4 - len(jb) % 4) % 4)
    bb = b"\x00" * 8
    body = struct.pack("<I", len(jb)) + b"JSON" + jb
    if with_bin:
        body += struct.pack("<I", len(bb)) + b"BIN\x00" + bb
    total = 12 + len(body)
    return magic + struct.pack("<II", version, total) + body


class GlbCheckTest(unittest.TestCase):
    def test_valid_and_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            good = os.path.join(d, "good.glb")
            with open(good, "wb") as fh:
                fh.write(_glb(meshes=2))
            r = glb_check.check(good)
            self.assertTrue(r["ok"], r)
            self.assertEqual(r["meshes"], 2)
            bad = os.path.join(d, "bad.glb")
            with open(bad, "wb") as fh:
                fh.write(_glb(magic=b"XXXX"))
            self.assertFalse(glb_check.check(bad)["ok"])
            empty = os.path.join(d, "empty.glb")
            with open(empty, "wb") as fh:
                fh.write(_glb(meshes=0))
            self.assertFalse(glb_check.check(empty)["ok"])


class MailboxTest(unittest.TestCase):
    def test_send_inbox_read_ack(self):
        with tempfile.TemporaryDirectory() as d:
            mailbox.init(root=d)
            mailbox.send("agenta", "stylework", "hello unit", root=d)
            box = mailbox.inbox("stylework", root=d)
            self.assertEqual(len(box), 1)
            mid = box[0].get("id") or box[0].get("msg_id")
            got = mailbox.read(mid, root=d)
            self.assertTrue(got)
            ack = mailbox.ack("stylework", mid, note="unit", root=d)
            self.assertTrue(ack)
            self.assertEqual(mailbox.inbox("stylework", root=d), [])
            self.assertTrue(mailbox.history(limit=5, root=d))


class BackupTest(unittest.TestCase):
    def test_backup_creates_zip(self):
        with tempfile.TemporaryDirectory() as d:
            old = backup.DEFAULT_BACKUP_DIR
            backup.DEFAULT_BACKUP_DIR = d
            try:
                backup.backup(note="unit-test")
                zips = [f for f in os.listdir(d) if f.endswith(".zip")]
                self.assertEqual(len(zips), 1)
                with zipfile.ZipFile(os.path.join(d, zips[0])) as zf:
                    names = [n.replace("\\", "/") for n in zf.namelist()]
                self.assertTrue(any(n.endswith("scripts/b3d_lib.py") for n in names), names[:5])
                self.assertTrue(any(n.endswith("SKILL.md") for n in names), names[:5])
                import io
                import contextlib
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    backup.lst()
                self.assertIn(zips[0], buf.getvalue())
            finally:
                backup.DEFAULT_BACKUP_DIR = old


class StatusReviewTest(unittest.TestCase):
    def test_review_field_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            old = (status_page.STATE_DIR, status_page.STATUS_FILE)
            status_page.STATE_DIR, status_page.STATUS_FILE = d, os.path.join(d, "status.json")
            try:
                t = status_page.api_set(new=True, name="rv_test", state="done",
                                        review={"verdict": "可交付", "missing": [], "score": 0.91})
                self.assertEqual(t["review"]["verdict"], "可交付")
                t2 = status_page.api_set(stage=5, label="x")
                self.assertEqual(t2["review"]["score"], 0.91)   # 未传 review → 保持
                t3 = status_page.api_set(review=None)
                self.assertIsNone(t3["review"])                  # 传 None → 清除
                d2 = status_page.read_task()
                self.assertIsNone(d2.get("review"))
                sig = status_page._signature({"task": dict(d2, review={"verdict": "v"})})
                self.assertIn("v", sig)
                self.assertIn("review", json.dumps(status_page._default_task()))
            finally:
                status_page.STATE_DIR, status_page.STATUS_FILE = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
