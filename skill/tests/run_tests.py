#!/usr/bin/env python3
"""tests/run_tests.py — 纯 Python 单测入口（不依赖 Blender）：python tests/run_tests.py"""
import os
import sys
import unittest

sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改）

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
for p in (HERE, SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover(HERE, pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print("TESTS_OK" if result.wasSuccessful() else "TESTS_FAIL",
          "run=%d failures=%d errors=%d" % (result.testsRun, len(result.failures), len(result.errors)))
    sys.exit(0 if result.wasSuccessful() else 1)
