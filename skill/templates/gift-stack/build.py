"""模板：gift-stack — 圆台底座 + 礼物盒堆 + 蝴蝶结 + 六角螺栓环

运行：
    python scripts/run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my_gifts"
    python scripts/run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my_gifts" --variants classic,ice,gold,pastel
主题：B3D_VARIANT = classic（默认）/ ice / gold / pastel；盒位表 boxes 可增删改。
"""
import importlib
import os
import sys

_SCRIPTS = os.environ.get("B3D_SCRIPTS_DIR")
if _SCRIPTS and _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
try:
    import b3d_lib as B
    import b3d_parts as K
except ImportError as exc:
    raise ImportError("请用 run_build.py --template gift-stack 运行（自动注入 B3D_SCRIPTS_DIR）") from exc
importlib.reload(B)
importlib.reload(K)

NAME = os.environ.get("B3D_NAME") or "gift_stack"
OUT = os.environ.get("B3D_OUT_DIR") or os.path.join(os.path.expanduser("~"), "b3d_out", NAME)
THEME = os.environ.get("B3D_VARIANT") or "classic"
THEMES = {
    "classic": ["b8232a", "1e7a3c", "d9a441", "f1efe8", "2b4c7e"],
    "ice": ["2f6fe4", "7fd0e8", "eaf4ff", "12395e", "9fb4d8"],
    "gold": ["8a1f1a", "c9971c", "fff1d0", "3a2a12", "d9772b"],
    "pastel": ["f6c6d0", "bfe0c8", "ffe6a7", "c9d8f0", "f2e2ff"],
}
PAL = THEMES.get(THEME, THEMES["classic"])
RIBS = ["f5e6c8", "fff8ee"]

B.reset()
B.status(stage=1, state="running", label="读图分析 · 定规格", name=NAME, log="template gift-stack · theme=%s" % THEME)
mat_stand = B.material("GS_Stand", B.srgb("2c2f3a"), rough=0.42, metal=0.35)
mat_gold = B.material("GS_Gold", B.srgb("eec24d"), rough=0.30, metal=0.9)
box_mats = [B.material("GS_Box%d" % i, B.srgb(c), rough=0.45, metal=0.15 if THEME == "gold" else 0.0)
            for i, c in enumerate(PAL)]
rib_mats = [B.material("GS_Rib%d" % i, B.srgb(c), rough=0.38) for i, c in enumerate(RIBS)]

with B.stage("圆台底座", total=4):
    B.cyl("GS_Base", (0, 0, 0.07), 0.95, 0.14, mat_stand, bevel=0.025, segs=3, vertices=96)
    B.cyl("GS_BaseRim", (0, 0, 0.145), 0.97, 0.03, mat_gold, bevel=0.008, segs=2, vertices=96)
    B.cyl("GS_Top", (0, 0, 0.20), 0.82, 0.12, mat_stand, bevel=0.03, segs=3, vertices=96)
    B.cyl("GS_TopRim", (0, 0, 0.265), 0.84, 0.025, mat_gold, bevel=0.007, segs=2, vertices=96)

# (name, x, y, w, d, h, z0, yaw, box_idx, rib_idx)
boxes = [
    ("GS_BoxA", 0.00, 0.00, 0.56, 0.56, 0.42, 0.27, 0.20, 0, 0),
    ("GS_BoxB", -0.42, 0.22, 0.30, 0.30, 0.24, 0.27, -0.35, 1, 1),
    ("GS_BoxC", 0.44, -0.10, 0.26, 0.30, 0.30, 0.27, 0.50, 2, 0),
    ("GS_BoxD", 0.12, 0.46, 0.24, 0.24, 0.20, 0.27, 0.10, 3, 1),
    ("GS_BoxE", -0.30, -0.36, 0.22, 0.22, 0.26, 0.27, -0.55, 4, 0),
    ("GS_BoxF", 0.05, 0.02, 0.24, 0.24, 0.20, 0.69, -0.25, 1, 0),
]
with B.stage("礼物盒堆 + 丝带蝴蝶结", total=6):
    for nm, x, y, w, d, h, z0, yaw, bi, ri in boxes:
        K.gift_box(nm, x, y, w, d, h, box_mats[bi], rib_mats[ri], yaw=yaw, z0=z0)

with B.stage("六角螺栓环", total=1):
    K.bolt_ring("GS_Bolts", 0, 0, 0.2775, 0.83, n=16, r=0.016, h=0.010, mat=mat_gold)

B.studio_lights(center=(0, 0, 0.50), scale=2.4)
B.frame_scene(az_deg=-28, el_deg=24, lens=55, fits=1.10)
B.finish(NAME, OUT, res=(1200, 1200), samples=48)
