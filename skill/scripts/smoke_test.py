#!/usr/bin/env python3
"""smoke_test.py — 技能包冒烟测试（改完脚本/库后跑一遍）

用法：python smoke_test.py [--keep]
流程：生成一个 20 行不到的 b3d_lib 小场景 → 送进 Blender 执行 → 检查 BUILD_SUMMARY →
      check_render 质检 → 打印 SMOKE_OK / SMOKE_FAIL（退出码 0 / 1）
注意：不写状态页任务（B.finish(..., status=False)），不会覆盖用户当前任务。
"""
import json
import os
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_rpc  # noqa: E402

BUILD_SRC = r'''
import sys, importlib
sys.path.insert(0, r"__SCRIPTS__")
import b3d_lib as B
importlib.reload(B)   # Blender 进程会缓存旧模块，重载一下确保用磁盘上的最新版
B.set_status_enabled(False)
B.reset()
P = B.preset_materials()
B.progress(1, 3, "box")
B.box("SmokeBase", (0, 0, 0.25), (1.2, 1.2, 0.5), P["red"], bevel=0.05)
B.progress(2, 3, "cone")
B.cone("SmokeRoof", (0, 0, 0.85), 0.45, 0.03, 0.6, P["snow"], bevel=0.02)
B.progress(3, 3, "ball")
B.sphere("SmokeBall", (0.45, -0.3, 0.56), (0.08, 0.08, 0.08), P["snow"])
B.apply_spec({"materials": {"spec_c": {"color": "#22aa66"}},
              "parts": [{"type": "sphere", "name": "SmokeSpec", "center": [-0.45, 0.3, 0.56], "scale": 0.08, "mat": "spec_c"}]})
B.around(4, 0.6)
B.grid(2, 2, 0.3, 0.3)
B.studio_lights((0, 0, 0.5), scale=0.8)
B.frame_scene()
B.finish("smoke", r"__OUT__", res=(480, 480), samples=16, update_status=False, package=False)
'''


def main():
    keep = "--keep" in sys.argv
    out = tempfile.mkdtemp(prefix="b3d_smoke_")
    src = BUILD_SRC.replace("__SCRIPTS__", HERE).replace("__OUT__", out)
    try:
        t0 = time.time()
        reply = blender_rpc.send("execute_code", {"code": src}, timeout=180)
        if reply.get("status") != "success":
            print("SMOKE_FAIL " + json.dumps({"stage": "execute", "error": str(reply.get("message"))[-400:]}, ensure_ascii=False))
            return 1
        res = reply.get("result")
        text = str(res.get("result") if isinstance(res, dict) else res)
        summary = None
        for ln in text.splitlines():
            if "BUILD_SUMMARY" in ln:
                try:
                    summary = json.loads(ln.split("BUILD_SUMMARY", 1)[1].strip())
                except Exception:  # noqa: BLE001
                    pass
        if not summary or not summary.get("glb_ok") or summary.get("objects", 0) < 3:
            print("SMOKE_FAIL " + json.dumps({"stage": "summary", "summary": summary, "tail": text[-300:]}, ensure_ascii=False))
            return 1
        rc = subprocess.run([sys.executable, os.path.join(HERE, "check_render.py"), os.path.join(out, "smoke_preview.png")],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        verdict = None
        for ln in (rc.stdout or "").splitlines():
            if ln.startswith("CHECK_REPORT"):
                try:
                    verdict = json.loads(ln.split("CHECK_REPORT", 1)[1].strip()).get("verdict")
                except Exception:  # noqa: BLE001
                    pass
        if verdict not in ("pass", "warn"):
            print("SMOKE_FAIL " + json.dumps({"stage": "check_render", "verdict": verdict, "out": (rc.stdout or "")[-300:]}, ensure_ascii=False))
            return 1
        ok = all(os.path.isfile(os.path.join(out, f)) for f in ("smoke_scene.blend", "smoke_preview.png", "smoke.glb", "smoke_preview_v1.png"))
        print(("SMOKE_OK " if ok else "SMOKE_FAIL ") + json.dumps({
            "objects": summary.get("objects"), "render_sec": summary.get("render_sec"), "version": summary.get("version"),
            "verdict": verdict, "files_ok": ok, "sec": round(time.time() - t0, 1),
        }, ensure_ascii=False))
        return 0 if ok else 1
    finally:
        if not keep:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
