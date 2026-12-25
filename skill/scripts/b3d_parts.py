"""b3d_parts.py — 可复用组合件库（基于 b3d_lib；Blender 内运行，import 时先加 scripts 目录到 sys.path）

约定：每个函数返回新建对象 list；材质对象由调用方传入（不传则用 None / 由调用方兜底）。
函数：tree（分层圣诞树）、gift_box（礼物盒+丝带蝴蝶结）、rivet_ring（半球铆钉环）、bolt_ring（六角螺栓环）。
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import b3d_lib as B  # noqa: E402


def tree(name, cx, cy, h=0.7, base_r=0.18, leaf=None, snow=None, bulb_mats=None,
         phase=0.0, waves=9, amp=0.085, z0=0.0):
    """分层波浪裙边圣诞树：树干 + 4 层放样树冠 + 雪帽 + 顶球 +（可选）彩灯（z0=底部高度）。返回 objs。"""
    k = h / 0.70
    objs = [B.cyl(name + "_Trunk", (cx, cy, 0.045 * k), 0.036 * k, 0.10 * k, leaf, bevel=0.008, segs=2, vertices=16)]
    bases = (0.05, 0.19, 0.33, 0.47)
    heights = (0.34, 0.30, 0.27, 0.24)
    radii = (base_r, base_r * 0.80, base_r * 0.60, base_r * 0.40)
    tiers = []
    for i in range(4):
        zb, hh, R, ph = bases[i] * h, heights[i] * h, radii[i], phase + i * 0.4
        rings = []
        for s in (0.0, 0.2, 0.42, 0.64, 0.82, 0.94, 1.0):
            ring = []
            for j in range(48):
                th = 2 * math.pi * j / 48
                c = math.cos(waves * th + ph)
                rr = R * (0.08 + 0.92 * (s ** 0.92)) * (1 + amp * s * c)
                z = zb + hh * (1 - s) - 0.018 * s * c * (hh / 0.26)
                ring.append((cx + rr * math.cos(th), cy + rr * math.sin(th), z))
            rings.append(ring)
        objs.append(B.loft("%s_Tier%d" % (name, i), rings, leaf, cap_top=True, cap_bottom=True, angle=55))
        tiers.append((zb, hh, R, ph))
    apex = 0.71 * h
    zb, hh, R, ph = tiers[3]
    rings = []
    for s in (0.0, 0.3, 0.6, 0.85, 1.0):
        ring = []
        for j in range(32):
            th = 2 * math.pi * j / 32
            c = math.cos(8 * th + ph + 0.15)
            rr = R * 0.60 * (0.08 + 0.92 * (s ** 0.92)) * (1 + 0.12 * s * c)
            z = (apex - 0.40 * hh) + (0.44 * hh + 0.02 * h) * (1 - s) - 0.016 * s * c
            ring.append((cx + rr * math.cos(th), cy + rr * math.sin(th), z))
        rings.append(ring)
    objs.append(B.loft(name + "_SnowCap", rings, snow, cap_top=True, cap_bottom=True, angle=55))
    objs.append(B.sphere(name + "_Tip", (cx, cy, apex - 0.01 * h), (0.024 * k, 0.024 * k, 0.03 * k), snow, 16, 8))
    if bulb_mats:
        cnt = 0
        for i, (zb, hh, R, ph) in enumerate(tiers):
            for j in range(9):
                if (j * 2 + i) % 4 == 0:
                    continue
                s = (0.50, 0.76, 0.96)[(j + i) % 3]
                th = (2 * math.pi * j - ph) / 9.0
                rr = R * (0.08 + 0.92 * (s ** 0.92)) * (1 + 0.085 * s) + 0.006 * k
                zz = zb + hh * (1 - s) - 0.018 * s * (hh / 0.26) + 0.002
                objs.append(B.sphere("%s_Bulb%d_%d" % (name, i, j),
                                     (cx + rr * math.cos(th), cy + rr * math.sin(th), zz),
                                     (0.015 * k,) * 3, bulb_mats[cnt % len(bulb_mats)], 12, 6))
                cnt += 1
    if z0:
        for o in objs:
            o.location.z += z0
    return objs


def gift_box(name, cx, cy, w=0.12, d=0.12, h=0.11, box_mat=None, rib_mat=None, yaw=0.0, z0=0.0):
    """礼物盒：倒角盒 + 十字丝带 + 蝴蝶结（2 环 + 结）。yaw 绕 Z 旋转。返回 objs。"""
    objs = [B.box(name + "_Box", (cx, cy, z0 + h / 2), (w, d, h), box_mat, bevel=min(w, d, h) * 0.11, segs=3, rot=(0, 0, yaw))]
    rw = min(w, d) * 0.24
    objs.append(B.box(name + "_Rx", (cx, cy, z0 + h / 2), (w + 0.012, rw, h + 0.012), rib_mat, bevel=0.004, segs=2, rot=(0, 0, yaw)))
    objs.append(B.box(name + "_Ry", (cx, cy, z0 + h / 2), (rw, d + 0.012, h + 0.012), rib_mat, bevel=0.004, segs=2, rot=(0, 0, yaw)))
    top = z0 + h + 0.012
    cs, sn = math.cos(yaw), math.sin(yaw)
    for s in (-1, 1):
        lo = B.sphere(name + "_Loop" + ("A" if s < 0 else "B"),
                      (cx - sn * (s * rw * 0.95), cy + cs * (s * rw * 0.95), top + rw * 0.35),
                      (rw * 0.85, rw * 0.5, rw * 0.5), rib_mat, 12, 6)
        lo.rotation_euler = (0, 0, yaw)
        objs.append(lo)
    objs.append(B.sphere(name + "_Knot", (cx, cy, top + rw * 0.32), (rw * 0.42, rw * 0.42, rw * 0.40), rib_mat, 12, 6))
    return objs


def rivet_ring(name, cx, cy, z, ring_r, n=8, r=0.012, mat=None, dome=True):
    """硬表面紧固件：绕 (cx,cy) 半径 ring_r 均布的半球/圆柱铆钉 n 个。返回 objs。"""
    objs = []
    for i, (x, y, a) in enumerate(B.around(n, ring_r, cx=cx, cy=cy)):
        if dome:
            objs.append(B.sphere("%s_%d" % (name, i), (x, y, z), (r, r, r * 0.8), mat, 12, 6))
        else:
            objs.append(B.cyl("%s_%d" % (name, i), (x, y, z + r * 0.5), r, r, mat, bevel=r * 0.25, vertices=12))
    return objs


def bolt_ring(name, cx, cy, z, ring_r, n=6, r=0.018, h=0.014, mat=None):
    """六角螺栓环：每个位置 = 圆垫圈 + 六棱柱螺栓头（朝 +Z）。返回 objs。"""
    objs = []
    for i, (x, y, a) in enumerate(B.around(n, ring_r, cx=cx, cy=cy)):
        objs.append(B.cyl("%s_W%d" % (name, i), (x, y, z + 0.002), r * 1.35, 0.004, mat, vertices=16))
        objs.append(B.cyl("%s_H%d" % (name, i), (x, y, z + h / 2 + 0.004), r, h, mat, vertices=6, bevel=r * 0.12))
    return objs
