#!/usr/bin/env python3
"""color_compare.py — 参考图 vs 渲染图 的主色对比（纯标准库）

用法：python color_compare.py <ref.png> <render.png> [--top 6] [--levels 6] [--min-score 0.5]
输出：COLOR_COMPARE {"score":0.83,"pass":true,"min_score":0.5,"ref_colors":["#rrggbb",...],"render_colors":[...],"matched":[...]}
做法：两图各自量化（每通道 levels 档）统计占比 top 主色（簇内平均真实色）；对每个参考主色在渲染主色里找最近者，
      sim = max(0, 1 - 欧氏距离 / 120)，score = Σ 参考占比 × sim。
"""
import argparse
import json
import os
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from review_pair import _rgb  # noqa: E402


def _dominant(path, top=6, levels=6, sample=256):
    w, h, rgb = _rgb(path)
    if w <= 0 or h <= 0:
        raise ValueError("bad image: " + str(path))
    step = max(1, int(round(max(w, h) / float(sample))))
    bins = {}
    n = 0
    for y in range(0, h, step):
        base = y * w * 3
        for x in range(0, w, step):
            i = base + x * 3
            r, g, b = rgb[i], rgb[i + 1], rgb[i + 2]
            key = (min(levels - 1, r * levels // 256), min(levels - 1, g * levels // 256), min(levels - 1, b * levels // 256))
            v = bins.get(key)
            if v is None:
                bins[key] = [1, r, g, b]
            else:
                v[0] += 1
                v[1] += r
                v[2] += g
                v[3] += b
            n += 1
    if n == 0:
        raise ValueError("empty image: " + str(path))
    ranked = sorted(bins.values(), key=lambda v: -v[0])[:top]
    out = []
    for c, sr, sg, sb in ranked:
        col = (sr // c, sg // c, sb // c)
        out.append({"rgb": col, "hex": "#%02x%02x%02x" % col, "prop": round(c / float(n), 4)})
    return out


def _sim(a, b, tol=120.0):
    d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5
    return max(0.0, 1.0 - d / tol)


def compare(ref, render, top=6, levels=6, min_score=0.5):
    rc = _dominant(ref, top, levels)
    pc = _dominant(render, top, levels)
    matched = []
    score = 0.0
    for c in rc:
        best = max(pc, key=lambda p: _sim(c["rgb"], p["rgb"]))
        s = _sim(c["rgb"], best["rgb"])
        score += c["prop"] * s
        matched.append({"ref": c["hex"], "render": best["hex"], "sim": round(s, 3), "prop": c["prop"]})
    score = round(score, 4)
    return {"score": score, "pass": bool(score >= min_score), "min_score": min_score,
            "ref_colors": [c["hex"] for c in rc], "render_colors": [c["hex"] for c in pc], "matched": matched}


def main(argv=None):
    ap = argparse.ArgumentParser(description="dominant-color comparison between reference and render")
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("--top", type=int, default=6)
    ap.add_argument("--levels", type=int, default=6)
    ap.add_argument("--min-score", type=float, default=0.5)
    a = ap.parse_args(argv)
    try:
        res = compare(a.ref, a.render, a.top, a.levels, a.min_score)
        print("COLOR_COMPARE " + json.dumps(res, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001
        print("COLOR_COMPARE " + json.dumps({"ok": False, "error": repr(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
