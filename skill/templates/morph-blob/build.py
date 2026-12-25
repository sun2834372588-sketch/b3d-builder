"""模板：morph-blob — 形态键（morph target）+ 权重关键帧动画的软糖小人

运行：
    python scripts/run_build.py --template morph-blob --name my_blob --out-dir "<工作区>/my_blob"
说明：身体+眼睛+嘴 join 成一个网格 MB_Blob → 加两个形态键 Squash（压扁变宽）/ Stretch（拉高变细）
      → animate_shape_keys 打权重关键帧（帧 1 静止 → 8 压扁 → 16 静止 → 24 拉高 → 32 静止，24 fps）
      → GLB 带 morph targets + weights 动画。B3D_VARIANT=squash|stretch 决定预览定格帧（8 或 24）。
"""
import importlib
import os
import sys

_SCRIPTS = os.environ.get("B3D_SCRIPTS_DIR")
if _SCRIPTS and _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
import bpy  # noqa: E402
import b3d_lib as B  # noqa: E402

importlib.reload(B)

NAME = os.environ.get("B3D_NAME") or "morph_blob"
OUT = os.environ.get("B3D_OUT_DIR") or os.path.join(os.path.expanduser("~"), "b3d_out", NAME)
VARIANT = (os.environ.get("B3D_VARIANT") or "squash").lower()
PREVIEW = {"squash": 8, "stretch": 24, "rest": 1}.get(VARIANT, 8)

B.reset()
B.status(stage=1, state="running", label="读图分析 · 定规格", name=NAME, log="template morph-blob · preview=%d" % PREVIEW)
mat_body = B.material("MB_Body", B.srgb("ff7fa8"), rough=0.38, sheen=0.2)
mat_eye = B.material("MB_Eye", B.srgb("1c1a22"), rough=0.2)
mat_mouth = B.material("MB_Mouth", B.srgb("7a2440"), rough=0.4)
mat_stage = B.material("MB_Stage", B.srgb("e8ecf5"), rough=0.5)

B.status(stage=2, state="running", label="主体搭建 · 大件", detail="软糖身体 + 五官 join 成一个网格", name=NAME, log="搭身体并 join")
with B.stage("软糖身体 + 五官", total=6):
    body = B.sphere("MB_Body", (0, 0, 0.42), (0.30, 0.30, 0.36), mat_body, 48, 24)
    eye_l = B.sphere("MB_EyeL", (0.10, -0.275, 0.50), (0.036, 0.022, 0.052), mat_eye, 20, 10)
    eye_r = B.sphere("MB_EyeR", (-0.10, -0.275, 0.50), (0.036, 0.022, 0.052), mat_eye, 20, 10)
    hl_l = B.sphere("MB_HiL", (0.112, -0.292, 0.52), (0.011, 0.008, 0.014), mat_stage, 12, 6)
    hl_r = B.sphere("MB_HiR", (-0.088, -0.292, 0.52), (0.011, 0.008, 0.014), mat_stage, 12, 6)
    mouth = B.sphere("MB_Mouth", (0, -0.292, 0.365), (0.048, 0.018, 0.030), mat_mouth, 20, 10)
    B.cyl("MB_Podium", (0, 0, -0.025), 0.40, 0.05, mat_stage, bevel=0.015, segs=3, vertices=64)

for o in (body, eye_l, eye_r, hl_l, hl_r, mouth):
    o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
blob = bpy.context.view_layer.objects.active
blob.name = "MB_Blob"
print("MORPH_JOIN " + str(len(blob.data.vertices)))

B.status(stage=3, state="running", label="形态键 · 压扁/拉高", detail="add_shape_key × 2", name=NAME, log="Squash + Stretch")
with B.stage("形态键", total=2):
    B.add_shape_key(blob, "Squash", offset=(0, 0, -0.11), scale=(1.14, 1.14, 0.70), center=(0, 0, 0.42), pick=lambda w: w.z > 0.42)
    B.add_shape_key(blob, "Stretch", offset=(0, 0, 0.03), scale=(0.82, 0.82, 1.32), center=(0, 0, 0.42), pick=lambda w: w.z > 0.42)

B.status(stage=4, state="running", label="形态键动画 · 权重关键帧", detail="帧 1/8/16/24/32", name=NAME, log="animate_shape_keys")
B.animate_shape_keys(blob, {
    "Squash": [(1, 0.0), (8, 1.0), (16, 0.0), (24, 0.0), (32, 0.0)],
    "Stretch": [(1, 0.0), (8, 0.0), (16, 0.0), (24, 1.0), (32, 0.0)],
}, fps=24, frame_end=32)
bpy.context.scene.frame_set(PREVIEW)

B.studio_lights(center=(0, 0, 0.42), scale=1.5)
B.frame_scene(az_deg=-18, el_deg=12, lens=55, fits=1.12)
B.finish(NAME, OUT, res=(1200, 1200), samples=48)
