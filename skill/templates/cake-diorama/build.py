"""模板：cake-diorama — 圣诞蛋糕雪地小景（分层树 + 礼物盒 + 糖霜滴落）

运行（由 run_build 注入 B3D_SCRIPTS_DIR / B3D_NAME / B3D_OUT_DIR / B3D_VARIANT）：
    python scripts/run_build.py --template cake-diorama --name my_cake --out-dir "<工作区>/my_cake"
    python scripts/run_build.py --template cake-diorama --name my_cake --out-dir "<工作区>/my_cake" --variants classic,ice,gold
主题：B3D_VARIANT = classic（默认）/ ice / gold；改尺寸/配色直接改 THEMES 与下方参数。
"""
import importlib
import math
import os
import sys

_SCRIPTS = os.environ.get("B3D_SCRIPTS_DIR")
if _SCRIPTS and _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
try:
    import b3d_lib as B
    import b3d_parts as K
except ImportError as exc:  # 直接 execute_code 场景：先把技能 scripts 目录写入 B3D_SCRIPTS_DIR
    raise ImportError("请用 run_build.py --template cake-diorama 运行（自动注入 B3D_SCRIPTS_DIR）") from exc
importlib.reload(B)
importlib.reload(K)

NAME = os.environ.get("B3D_NAME") or "cake_diorama"
OUT = os.environ.get("B3D_OUT_DIR") or os.path.join(os.path.expanduser("~"), "b3d_out", NAME)
THEME = os.environ.get("B3D_VARIANT") or "classic"
THEMES = {
    "classic": {"cake": "4e2e14", "icing": "f3f4f6", "accent": "d8262c", "tree": "3ba24a", "ribbon": "d9a441"},
    "ice": {"cake": "1f3a5f", "icing": "eaf4ff", "accent": "2f6fe4", "tree": "2e8a9e", "ribbon": "bfe4ff"},
    "gold": {"cake": "3a2a12", "icing": "fff4d6", "accent": "c9971c", "tree": "6b8e23", "ribbon": "a3321f"},
}
T = THEMES.get(THEME, THEMES["classic"])

B.reset()
B.status(stage=1, state="running", label="读图分析 · 定规格", name=NAME, log="template cake-diorama · theme=%s" % THEME)
mat_cake = B.material("TD_Cake", B.srgb(T["cake"]), rough=0.62, bump=(55, 0.18))
mat_icing = B.material("TD_Icing", B.srgb(T["icing"]), rough=0.55, sheen=0.25)
mat_tree = B.material("TD_Tree", B.srgb(T["tree"]), rough=0.62)
mat_rib = B.material("TD_Ribbon", B.srgb(T["ribbon"]), rough=0.35, metal=0.55)
mat_snow = B.material("TD_Snow", B.srgb("f6f8fb"), rough=0.60, sheen=0.35)
mat_berry = B.material("TD_Berry", B.srgb(T["accent"]), rough=0.35)
bulbs = [B.material("TD_Bulb%d" % i, B.srgb(c), rough=0.4, emission=B.srgb(c), strength=2.2)
         for i, c in enumerate(("fff2a8", "ffb7c5", "a8dcff"))]

B.status(stage=2, state="running", label="主体搭建 · 大件", detail="蛋糕体 + 糖霜 + 滴落", name=NAME, log="开始搭主体")
with B.stage("蛋糕底 + 糖霜滴落", total=4):
    B.cyl("TD_CakeBody", (0, 0, 0.29), 1.18, 0.58, mat_cake, bevel=0.04, segs=4, vertices=96)
    B.cyl("TD_IcingTop", (0, 0, 0.6175), 1.235, 0.085, mat_icing, bevel=0.03, segs=4, vertices=96)
    drops = [(-80, .24, .13), (-40, .14, .10), (0, .22, .12), (40, .12, .09), (80, .20, .11),
             (120, .24, .12), (160, .13, .10), (200, .21, .12), (240, .12, .09), (280, .19, .11), (320, .22, .12)]

    def _drop(th):
        d = 0.0
        for a, L, w in drops:
            da = math.atan2(math.sin(th - math.radians(a)), math.cos(th - math.radians(a)))
            d += L * math.exp(-(da / w) ** 2)
        return min(d, 0.28)

    SEG = 128
    rings = []
    for s in (0.0, 0.14, 0.32, 0.52, 0.72, 0.88, 1.0):
        ring = []
        for i in range(SEG):
            th = 2 * math.pi * i / SEG
            zb = 0.555 - _drop(th)
            z = 0.64 + (zb - 0.64) * s
            r = 1.212 + 0.036 * math.sin(math.pi * s) - 0.027 * (s ** 4)
            ring.append((r * math.cos(th), r * math.sin(th), z))
        rings.append(ring)
    B.loft("TD_IcingDrips", rings, mat_icing, cap_top=True, cap_bottom=True, angle=55)

with B.stage("圣诞树 + 礼物 + 雪堆", total=8):
    K.tree("TD_TreeA", -0.52, 0.16, h=0.80, base_r=0.20, leaf=mat_tree, snow=mat_snow, bulb_mats=bulbs, phase=0.2, z0=0.63)
    K.tree("TD_TreeB", 0.58, -0.20, h=0.62, base_r=0.155, leaf=mat_tree, snow=mat_snow, bulb_mats=bulbs, phase=1.1, z0=0.63)
    K.gift_box("TD_GiftA", 0.10, 0.62, 0.20, 0.18, 0.16, mat_berry, mat_rib, yaw=0.35, z0=0.645)
    K.gift_box("TD_GiftB", 0.42, 0.40, 0.13, 0.13, 0.11, mat_rib, mat_berry, yaw=-0.3, z0=0.645)
    K.gift_box("TD_GiftC", -0.22, -0.50, 0.15, 0.13, 0.12, mat_rib, mat_berry, yaw=0.7, z0=0.645)
    for i, (x, y, r) in enumerate(((-0.95, -0.15, 0.16), (0.15, -0.86, 0.12), (0.86, 0.42, 0.10))):
        B.sphere("TD_SnowMound%d" % i, (x, y, 0.655), (r, r * 0.9, r * 0.32), mat_snow, 24, 12)

B.status(stage=3, state="running", label="细节刻画 · 小件", detail="彩灯球 + 糖球", name=NAME, log="细节")
with B.stage("彩灯 + 糖球", total=6):
    for i, (x, y, z) in enumerate(((-0.92, 0.60, 0.685), (0.86, 0.64, 0.68), (-0.86, -0.62, 0.685),
                                   (0.96, -0.55, 0.68), (0.02, 0.92, 0.68), (-0.05, -0.90, 0.68))):
        B.sphere("TD_Ball%d" % i, (x, y, z), (0.032, 0.032, 0.030), bulbs[i % len(bulbs)], 16, 8)

B.studio_lights(center=(0, 0, 0.45), scale=2.6)
B.frame_scene(az_deg=-26, el_deg=23, lens=55, fits=1.10)
B.finish(NAME, OUT, res=(1200, 1200), samples=48)
