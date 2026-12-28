#!/usr/bin/env python3
"""ref_mask.py 回归（纯标准库/子进程）：源码选项齐全 + compile（不落盘）+ 子进程 --help 行为（有/无 cv2 两种环境都通过）"""
import json
import os
import py_compile
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
REF_MASK = os.path.join(SCRIPTS, "ref_mask.py")


class RefMaskTest(unittest.TestCase):
    def test_file_and_documented_options(self):
        self.assertTrue(os.path.isfile(REF_MASK), REF_MASK)
        with open(REF_MASK, "r", encoding="utf-8") as fh:
            src = fh.read()
        for token in ("--symmetrize", "--axis", "--rect", "--iters", "--fill-holes", "--preview",
                      "setRNGSeed(1234)", "REF_MASK", "GrabCut"):
            self.assertIn(token, src, token)

    def test_compiles(self):
        with open(REF_MASK, "rb") as _fh:
            compile(_fh.read(), REF_MASK, "exec")

    def test_subprocess_help_behaviour(self):
        """有 cv2：--help 退 0 且含 --symmetrize；无 cv2（托管 Python 3.11）：退 2 并打印含 opencv 的 JSON 错误。"""
        r = subprocess.run([sys.executable, REF_MASK, "--help"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 2:
            js = None
            for ln in out.splitlines():
                s = ln.strip()
                if s.startswith("{") and s.endswith("}"):
                    try:
                        js = json.loads(s)
                        break
                    except Exception:  # noqa: BLE001
                        pass
            self.assertIsNotNone(js, out[:300])
            self.assertFalse(js.get("ok"))
            self.assertIn("opencv", str(js.get("error", "")).lower())
        else:
            self.assertEqual(r.returncode, 0, out[:400])
            self.assertIn("--symmetrize", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
