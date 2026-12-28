#!/usr/bin/env python3
"""tests/test_doc_lint.py — selfcheck._doc_lint() 的回归测试（纯 Python，不依赖 Blender）"""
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
import selfcheck  # noqa: E402


def _make_skill(tmp, skill_md, manifest=None, evals=None):
    os.makedirs(os.path.join(tmp, "scripts"), exist_ok=True)
    with open(os.path.join(tmp, "SKILL.md"), "w", encoding="utf-8") as fh:
        fh.write(skill_md)
    if manifest is not None:
        with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False)
    if evals is not None:
        os.makedirs(os.path.join(tmp, "evals"), exist_ok=True)
        with open(os.path.join(tmp, "evals", "evals.json"), "w", encoding="utf-8") as fh:
            json.dump(evals, fh, ensure_ascii=False)
    return os.path.join(tmp, "scripts")


def _skill_md(desc="d" * 60, extra="", version="1.0.0"):
    return "---\nname: demo-skill\nversion: %s\ndescription: %s\n---\n\n# Demo\n\n%s\n" % (version, desc, extra)


def _evals(types=("trigger-positive", "trigger-negative", "capability", "boundary", "degraded"), count=6):
    cases = [{"id": "c%d" % i, "type": types[i % len(types)]} for i in range(count)]
    return {"skill_name": "demo-skill", "evals": cases}


class DocLintTest(unittest.TestCase):
    def setUp(self):
        self.old_here = selfcheck.HERE

    def tearDown(self):
        selfcheck.HERE = self.old_here

    def _run(self, skill_md, manifest=None, evals=None):
        tmp = tempfile.mkdtemp(prefix="b3d_doclint_")
        try:
            selfcheck.HERE = _make_skill(tmp, skill_md, manifest, evals)
            return selfcheck._doc_lint()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_current_skill_docs_pass(self):
        ok, info = selfcheck._doc_lint()
        self.assertTrue(ok, info)
        self.assertIn("links=", info)

    def test_ok_minimal(self):
        ok, info = self._run(_skill_md(), {"id": "demo-skill", "version": "1.0.0"}, _evals())
        self.assertTrue(ok, info)

    def test_missing_relative_link_is_reported(self):
        ok, info = self._run(_skill_md(extra="see [missing](references/nope.md)"),
                             {"id": "demo-skill", "version": "1.0.0"}, _evals())
        self.assertFalse(ok)
        self.assertIn("链接不存在", info)

    def test_description_too_long(self):
        ok, info = self._run(_skill_md(desc="x" * 451), {"id": "demo-skill", "version": "1.0.0"}, _evals())
        self.assertFalse(ok)
        self.assertIn("description 过长", info)

    def test_version_mismatch(self):
        ok, info = self._run(_skill_md(version="1.0.0"), {"id": "demo-skill", "version": "1.0.1"}, _evals())
        self.assertFalse(ok)
        self.assertIn("version 不一致", info)

    def test_placeholder_word_and_code_fence_exempt(self):
        ok, info = self._run(_skill_md(extra="TODO: 补样例"), {"id": "demo-skill", "version": "1.0.0"}, _evals())
        self.assertFalse(ok)
        self.assertIn("占位", info)
        ok2, info2 = self._run(_skill_md(extra="```\nTODO\n```"), {"id": "demo-skill", "version": "1.0.0"}, _evals())
        self.assertTrue(ok2, info2)

    def test_evals_missing_or_incomplete(self):
        ok, info = self._run(_skill_md(), {"id": "demo-skill", "version": "1.0.0"}, None)
        self.assertFalse(ok)
        self.assertIn("evals", info)
        ok2, info2 = self._run(_skill_md(), {"id": "demo-skill", "version": "1.0.0"},
                               {"skill_name": "demo-skill", "evals": [{"id": "a", "type": "trigger-positive"}]})
        self.assertFalse(ok2)
        self.assertIn("evals", info2)


if __name__ == "__main__":
    unittest.main()
