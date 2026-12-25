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

    def test_owner_reset_restores_other_running_task(self):
        status_page.api_set(new=True, stage=2, state="running", label="A", name="tA", owner="sA")
        status_page.api_set(new=True, stage=3, state="running", label="B", name="tB", owner="sB")
        t = status_page.api_set(reset=True, owner="sB")       # sB 收尾 reset：只清 sB，sA 还在跑 → 顶上来
        self.assertEqual((t["name"], t["owner"], t["state"], t["stage"]), ("tA", "sA", "running", 2))
        self.assertEqual(t["others"], [])
        self.assertNotIn("sB", t["tasks"])
        self.assertIn("sA", t["tasks"])
        t2 = status_page.api_set(reset=True, owner="sA")      # sA 也 reset → 无其他会话任务 → 待命（历史保留）
        self.assertEqual((t2["state"], t2["name"]), ("idle", ""))

    def test_owner_reset_does_not_touch_displayed_other_task(self):
        status_page.api_set(new=True, stage=1, state="running", label="A", name="tA", owner="sA")
        status_page.api_set(new=True, stage=1, state="running", label="B", name="tB", owner="sB")
        t = status_page.api_set(reset=True, owner="sA")       # 当前显示的是 sB 的任务 → 显示不动
        self.assertEqual(t["name"], "tB")
        self.assertIn("sB", t["tasks"])
        self.assertNotIn("sA", t["tasks"])
        self.assertEqual(t["others"], [])

    def test_owner_reset_after_done_falls_back_to_recent_task(self):
        status_page.api_set(new=True, stage=1, state="running", label="A", name="tA", owner="sA")
        status_page.api_set(stage=6, state="done", label="交付", name="tA")
        status_page.api_set(new=True, stage=1, state="running", label="B", name="tB", owner="sB")
        status_page.api_set(stage=6, state="done", label="交付", name="tB")
        t = status_page.api_set(reset=True, owner="sB")       # 无 running → 取最近 30 分钟内的任务（sA done）
        self.assertEqual((t["name"], t["owner"], t["state"]), ("tA", "sA", "done"))

    def test_others_derived_from_registry_when_running(self):
        status_page.api_set(new=True, stage=1, state="running", label="A", name="tA", owner="sA")
        status_page.api_set(new=True, stage=1, state="running", label="B", name="tB", owner="sB")
        t = status_page.read_task()
        self.assertEqual([(o["name"], o["owner"], o["stage"]) for o in t["others"]], [("tA", "sA", 1)])
        status_page.api_set(stage=4, state="done", name="tB")  # sB 完成后：sA 仍 running → 还在 others
        t2 = status_page.read_task()
        self.assertEqual([o["owner"] for o in t2["others"]], ["sA"])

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
