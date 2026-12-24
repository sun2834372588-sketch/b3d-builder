#!/usr/bin/env python3
"""status_page 任务状态机单测（api_set / history / others 多会话隔离 / sub / summary / 解析）"""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import status_page  # noqa: E402


class StatusPageTaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sp_test_")
        self._orig = (status_page.STATE_DIR, status_page.STATUS_FILE, status_page.PID_FILE, status_page.LOG_FILE)
        status_page.STATE_DIR = self.tmp
        status_page.STATUS_FILE = os.path.join(self.tmp, "status.json")
        status_page.PID_FILE = os.path.join(self.tmp, "status_page.pid")
        status_page.LOG_FILE = os.path.join(self.tmp, "status_page.log")

    def tearDown(self):
        status_page.STATE_DIR, status_page.STATUS_FILE, status_page.PID_FILE, status_page.LOG_FILE = self._orig
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_parse_sub(self):
        self.assertEqual(status_page._parse_sub("3/10 贴窗格"), {"done": 3, "total": 10, "text": "贴窗格"})
        self.assertIsNone(status_page._parse_sub(""))
        self.assertEqual(status_page._parse_sub("abc")["text"], "abc")

    def test_new_task_and_done(self):
        status_page.api_set(new=True, stage=1, state="running", label="a", name="t1", owner="sA")
        t = status_page.read_task()
        self.assertEqual((t["state"], t["stage"], t["name"], t["owner"]), ("running", 1, "t1", "sA"))
        self.assertGreater(t["startedAt"], 0)
        status_page.api_set(stage=6, state="done", label="交付", summary={"objects": 3})
        t = status_page.read_task()
        self.assertEqual(t["state"], "done")
        self.assertGreaterEqual(t["elapsed"], 0.0)
        self.assertEqual(t["summary"]["objects"], 3)

    def test_other_owner_running_task_moves_to_others(self):
        status_page.api_set(new=True, stage=1, state="running", label="a", name="t1", owner="sA")
        status_page.api_set(new=True, stage=1, state="running", label="b", name="t2", owner="sB")
        t = status_page.read_task()
        self.assertEqual(t["name"], "t2")
        self.assertTrue(any(o["name"] == "t1" and o["owner"] == "sA" for o in t["others"]), t["others"])
        self.assertTrue(any(h["name"] == "t1" for h in t["history"]), t["history"])

    def test_same_owner_new_does_not_create_others(self):
        status_page.api_set(new=True, stage=1, state="running", label="a", name="t1", owner="sA")
        status_page.api_set(new=True, stage=1, state="running", label="a2", name="t1b", owner="sA")
        t = status_page.read_task()
        self.assertEqual(t["others"], [])

    def test_reset_keeps_history(self):
        status_page.api_set(new=True, stage=1, state="running", label="a", name="t1", owner="sA")
        status_page.api_set(new=True, stage=1, state="running", label="b", name="t2", owner="sB")
        status_page.api_set(reset=True)
        t = status_page.read_task()
        self.assertEqual(t["state"], "idle")
        self.assertEqual(len(t["history"]), 1)   # new 时把旧任务压进 history：t1
        self.assertEqual(len(t["others"]), 1)    # t1 的 owner 是 sA

    def test_sub_and_signature(self):
        status_page.api_set(new=True, stage=1, state="running", label="a", name="t1", owner="sA")
        status_page.api_set(sub={"done": 1, "total": 4, "text": "窗格"})
        t = status_page.read_task()
        self.assertEqual(t["sub"], {"done": 1, "total": 4, "text": "窗格"})
        base = {"ready": True, "done": 5, "checks": [{"key": "python", "ok": True, "value": "3.11"}],
                "task": {"state": "running", "stage": 1, "label": "x", "detail": "", "name": "t1", "log": [],
                         "sub": None, "summary": None, "updated": 1},
                "history": [], "others": []}
        a = status_page._signature(base)
        b2 = copy.deepcopy(base)
        b2["task"]["label"] = "y"
        self.assertNotEqual(a, status_page._signature(b2))
        self.assertEqual(a, status_page._signature(copy.deepcopy(base)))


if __name__ == "__main__":
    unittest.main()
