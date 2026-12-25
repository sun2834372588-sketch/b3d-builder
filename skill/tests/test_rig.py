#!/usr/bin/env python3
"""b3d_rig 数据函数单测（纯 Python，不依赖 Blender）：骨架定义 / 内置姿态库 / 用户姿态库合并"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import b3d_rig  # noqa: E402


class HumanoidBonesTest(unittest.TestCase):
    def test_structure(self):
        bones = b3d_rig.humanoid_bones(1.0)
        names = [b["name"] for b in bones]
        self.assertEqual(len(bones), 19)
        self.assertEqual(len(set(names)), 19)
        seen = set()
        for b in bones:
            self.assertEqual(len(b["head"]), 3)
            self.assertEqual(len(b["tail"]), 3)
            par = b.get("parent")
            if par:
                self.assertIn(par, seen)      # 父骨必须排在子骨之前
            seen.add(b["name"])
            self.assertNotEqual(tuple(b["head"]), tuple(b["tail"]))

    def test_height_scale_and_symmetry(self):
        b1 = {b["name"]: b for b in b3d_rig.humanoid_bones(1.0)}
        b2 = {b["name"]: b for b in b3d_rig.humanoid_bones(1.5)}
        self.assertAlmostEqual(b2["Head"]["tail"][2], b1["Head"]["tail"][2] * 1.5, places=6)
        self.assertAlmostEqual(b2["Hand.L"]["tail"][0], b1["Hand.L"]["tail"][0] * 1.5, places=6)
        self.assertAlmostEqual(b1["Hand.L"]["tail"][0], -b1["Hand.R"]["tail"][0], places=6)
        self.assertEqual(b1["Hand.L"]["tail"][2], b1["Hand.R"]["tail"][2])
        # 腿骨朝下、脊柱朝上
        self.assertLess(b1["Thigh.L"]["tail"][2], b1["Thigh.L"]["head"][2])
        self.assertGreater(b1["Spine"]["tail"][2], b1["Spine"]["head"][2])


class PoseLibraryTest(unittest.TestCase):
    def test_builtin_poses_use_valid_bones(self):
        names = {b["name"] for b in b3d_rig.humanoid_bones(1.0)}
        self.assertEqual(b3d_rig.POSES["rest"], {})
        for pname, p in b3d_rig.POSES.items():
            self.assertIsInstance(p, dict)
            for bone, rot in p.items():
                self.assertIn(bone, names, "%s → 未知骨 %s" % (pname, bone))
                self.assertEqual(len(rot), 3)
                self.assertTrue(all(isinstance(v, (int, float)) for v in rot))
        for need in ("rest", "relaxed", "wave", "cheer", "point", "bow", "run"):
            self.assertIn(need, b3d_rig.POSES)

    def test_pose_direction_sanity(self):
        # 实测校准的符号约定（防回归）：抬臂 rx>0；左臂前摆 rz<0；右臂前摆 rz>0；腿前摆 rx<0；脊柱前倾 rx>0
        self.assertGreater(b3d_rig.POSES["wave"]["UpperArm.L"][0], 40)
        self.assertGreater(b3d_rig.POSES["cheer"]["UpperArm.R"][0], 60)
        self.assertLess(b3d_rig.POSES["run"]["UpperArm.L"][2], 0)
        self.assertLess(b3d_rig.POSES["run"]["UpperArm.R"][2], 0)     # 右臂后摆 = rz 负
        self.assertLess(b3d_rig.POSES["point"]["UpperArm.L"][0], 0)   # 另一侧手臂放下
        self.assertGreater(b3d_rig.POSES["point"]["UpperArm.R"][2], 40)
        self.assertLess(b3d_rig.POSES["run"]["Thigh.L"][0], 0)
        self.assertGreater(b3d_rig.POSES["bow"]["Spine"][0], 10)

    def test_user_pose_file_merge(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "poses.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"wave": {"Head": [1, 2, 3]}, "my_custom": {"Spine": [5, 0, 0]}}, fh)
            merged = b3d_rig.load_poses(p)
            self.assertEqual(merged["wave"], {"Head": [1, 2, 3]})   # 同名覆盖内置
            self.assertIn("my_custom", merged)
            self.assertIn("cheer", merged)                           # 其余内置保留
            names = b3d_rig.list_poses(p)
            self.assertIn("my_custom", names)
            self.assertEqual(names, sorted(names))

    def test_missing_or_bad_file_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("wave", b3d_rig.load_poses(os.path.join(d, "nope.json")))
            bad = os.path.join(d, "bad.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("{not json")
            self.assertIn("wave", b3d_rig.load_poses(bad))


if __name__ == "__main__":
    unittest.main(verbosity=2)
