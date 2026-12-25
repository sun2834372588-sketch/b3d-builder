"""模板：rig-mannequin — 可摆姿势的小人台（19 骨骨架 + 27 个部件刚体绑定 + 姿态库关键帧动画）

运行：
    python scripts/run_build.py --template rig-mannequin --name my_rig --out-dir "<工作区>/my_rig"
    python scripts/run_build.py --template rig-mannequin --name my_rig --out-dir "<工作区>/my_rig" --variants wave,cheer,point
说明：B3D_VARIANT 决定预览定格姿态（内置姿态库 rest/wave/cheer/point/bow/run/relaxed 或用户姿态库里的名字）；
      动作序列固定为 rest → <姿态> → cheer → rest（帧 1/14/28/42，24 fps），GLB 自带骨骼蒙皮 + 动画。
      部件名 RM_*，骨骼名见 b3d_rig.humanoid_bones()；要改动作直接改 R.animate(...) 那一行。
"""
import importlib
import json
import os
import sys

_SCRIPTS = os.environ.get("B3D_SCRIPTS_DIR")
if _SCRIPTS and _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
import bpy  # noqa: E402
import b3d_lib as B  # noqa: E402
import b3d_rig as R  # noqa: E402

importlib.reload(B)
importlib.reload(R)

NAME = os.environ.get("B3D_NAME") or "rig_mannequin"
OUT = os.environ.get("B3D_OUT_DIR") or os.path.join(os.path.expanduser("~"), "b3d_out", NAME)
POSE_NAME = os.environ.get("B3D_VARIANT") or "wave"
if POSE_NAME not in R.list_poses():
    print("RIG_WARN unknown pose %r → fallback wave" % POSE_NAME)
    POSE_NAME = "wave"

B.reset()
B.status(stage=1, state="running", label="读图分析 · 定规格", name=NAME, log="template rig-mannequin · pose=%s" % POSE_NAME)
mat_body = B.material("RM_Body", B.srgb("f2f0ea"), rough=0.45)
mat_joint = B.material("RM_Joint", B.srgb("2e8e9e"), rough=0.40, metal=0.2)
mat_dark = B.material("RM_Dark", B.srgb("33373f"), rough=0.50)
mat_eye = B.material("RM_Eye", B.srgb("16181d"), rough=0.25)
mat_accent = B.material("RM_Accent", B.srgb("f08a24"), rough=0.35)
mat_stage = B.material("RM_Stage", B.srgb("2b2f3c"), rough=0.45, metal=0.3)

parts = []


def P(o, bone):
    parts.append((o, bone))
    return o


B.status(stage=2, state="running", label="主体搭建 · 大件", detail="人台 27 个部件", name=NAME, log="搭人台部件")
with B.stage("人台部件", total=27):
    B.cyl("RM_Podium", (0, 0, -0.03), 0.42, 0.06, mat_stage, bevel=0.015, segs=3, vertices=64)
    P(B.sphere("RM_Pelvis", (0, 0, 0.515), (0.125, 0.095, 0.075), mat_joint, 24, 12), "Hips")
    P(B.box("RM_Torso", (0, 0, 0.70), (0.30, 0.17, 0.30), mat_body, bevel=0.055, segs=4), "Spine")
    P(B.sphere("RM_Emblem", (0, -0.088, 0.76), (0.035, 0.012, 0.035), mat_accent, 16, 8), "Spine")
    P(B.cyl("RM_Neck", (0, 0, 0.875), 0.036, 0.07, mat_joint, bevel=0.012, vertices=20), "Neck")
    P(B.sphere("RM_Head", (0, 0, 0.955), (0.108, 0.112, 0.125), mat_body, 32, 16), "Head")
    P(B.sphere("RM_EyeL", (0.042, -0.098, 0.975), (0.017, 0.012, 0.020), mat_eye, 16, 8), "Head")
    P(B.sphere("RM_EyeR", (-0.042, -0.098, 0.975), (0.017, 0.012, 0.020), mat_eye, 16, 8), "Head")
    for s, sx in (("L", 1.0), ("R", -1.0)):
        P(B.sphere("RM_Shoulder." + s, (0.17 * sx, 0, 0.82), (0.052, 0.052, 0.052), mat_joint, 20, 10), "UpperArm." + s)
        P(B.limb("RM_UpperArm." + s, (0.19 * sx, 0, 0.82), (0.385 * sx, 0, 0.82), 0.042, mat_body, bevel=0.012), "UpperArm." + s)
        P(B.sphere("RM_Elbow." + s, (0.40 * sx, 0, 0.82), (0.044, 0.044, 0.044), mat_joint, 20, 10), "ForeArm." + s)
        P(B.limb("RM_ForeArm." + s, (0.415 * sx, 0, 0.82), (0.585 * sx, 0, 0.82), 0.037, mat_body, bevel=0.010), "ForeArm." + s)
        P(B.sphere("RM_Hand." + s, (0.635 * sx, 0, 0.82), (0.052, 0.036, 0.055), mat_joint, 20, 10), "Hand." + s)
        P(B.sphere("RM_Hip." + s, (0.09 * sx, 0, 0.50), (0.060, 0.060, 0.058), mat_joint, 20, 10), "Thigh." + s)
        P(B.limb("RM_Thigh." + s, (0.09 * sx, 0, 0.49), (0.09 * sx, 0, 0.30), 0.052, mat_body, bevel=0.012), "Thigh." + s)
        P(B.sphere("RM_Knee." + s, (0.09 * sx, 0, 0.28), (0.050, 0.050, 0.050), mat_joint, 20, 10), "Shin." + s)
        P(B.limb("RM_Shin." + s, (0.09 * sx, 0, 0.27), (0.09 * sx, 0, 0.085), 0.042, mat_body, bevel=0.010), "Shin." + s)
        P(B.box("RM_Foot." + s, (0.09 * sx, -0.028, 0.038), (0.088, 0.165, 0.060), mat_dark, bevel=0.022, segs=3), "Foot." + s)

B.status(stage=3, state="running", label="绑定 · 骨骼与权重", detail="19 骨骨架 + 刚体 bind_bone", name=NAME, log="建骨架 + 绑定部件")
arm = R.skeleton("RM_Rig", R.humanoid_bones(height=1.0))
for o, bone in parts:
    R.bind_bone(o, arm, bone)
bpy.context.view_layer.update()
print("RIG_BIND " + json.dumps({"parts": len(parts), "bones": len(arm.data.bones)}, ensure_ascii=False))

B.status(stage=4, state="running", label="姿态库 · 关键帧动画", detail="rest → %s → cheer → rest" % POSE_NAME, name=NAME, log="R.animate")
R.animate(arm, [(1, "rest"), (14, POSE_NAME), (28, "cheer"), (42, "rest")], fps=24, frame_end=48)
bpy.context.scene.frame_set(14)
R.probe(arm, ["Hand.L", "Hand.R", "Head"], label="preview_frame14_" + POSE_NAME)

B.studio_lights(center=(0, 0, 0.62), scale=1.9)
B.frame_scene(az_deg=-24, el_deg=10, lens=55, fits=1.10)
B.finish(NAME, OUT, res=(1200, 1200), samples=48)
