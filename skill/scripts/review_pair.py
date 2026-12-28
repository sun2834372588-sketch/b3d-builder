#!/usr/bin/env python3
"""review_pair.py — 「参考图 vs 渲染图」并排拼图（纯标准库）→ 交给会看图的工具按固定问卷评审

用法：
    python review_pair.py <ref.png> <render.png> <out.png> [--h 640] [--gap 16] [--bg 32,36,48]

输出一行：REVIEW_IMAGE {"out": "...", "w": .., "h": .., "ref": "...", "render": "..."}
然后把 out.png 交给多模态/看图工具，按 references/playbook.md §7 的 4 问固定问卷逐项打勾：
  ① 主体类别与姿态 ② 部件清单逐项 ✓/✗（缺了哪个）③ 主色/点缀色 ④ 比例/构图 → 结论
"""
import json
import os
import struct
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from check_render import read_png  # noqa: E402


def _rgb(path):
    w, h, ch, buf, bps = read_png(path)
    out = bytearray(w * h * 3)
    step = 2 if bps == 2 else 1
    stride = ch * step
    for i in range(w * h):
        b = i * stride
        if ch >= 3:
            r, g, bl = buf[b], buf[b + step], buf[b + 2 * step]
        else:
            r = g = bl = buf[b]
        out[3 * i] = r
        out[3 * i + 1] = g
        out[3 * i + 2] = bl
    return w, h, out


def _resize_nearest(w, h, rgb, new_h):
    if h == new_h:
        return w, h, rgb
    nw = max(1, int(round(w * new_h / float(h))))
    out = bytearray(nw * new_h * 3)
    for y in range(new_h):
        sy = min(h - 1, int(y * h / float(new_h)))
        srow = sy * w * 3
        drow = y * nw * 3
        for x in range(nw):
            sx = min(w - 1, int(x * w / float(nw)))
            out[drow + 3 * x:drow + 3 * x + 3] = rgb[srow + 3 * sx:srow + 3 * sx + 3]
    return nw, new_h, out


def write_png_rgb(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def compose(ref, render, out, height=640, gap=16, bg=(32, 36, 48)):
    w1, h1, p1 = _rgb(ref)
    w2, h2, p2 = _rgb(render)
    w1, h1, p1 = _resize_nearest(w1, h1, p1, height)
    w2, h2, p2 = _resize_nearest(w2, h2, p2, height)
    W = w1 + gap + w2
    H = height
    canvas = bytearray(W * H * 3)
    for i in range(W * H):
        canvas[3 * i:3 * i + 3] = bytes(bg)
    for y in range(H):
        canvas[(y * W) * 3:(y * W + w1) * 3] = p1[y * w1 * 3:(y + 1) * w1 * 3]
        canvas[(y * W + w1 + gap) * 3:(y * W + w1 + gap + w2) * 3] = p2[y * w2 * 3:(y + 1) * w2 * 3]
    write_png_rgb(out, W, H, canvas)
    return W, H


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    height, gap, bg = 640, 16, (32, 36, 48)
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--h" and i + 1 < len(argv):
            height = int(argv[i + 1])
        if a == "--gap" and i + 1 < len(argv):
            gap = int(argv[i + 1])
        if a == "--bg" and i + 1 < len(argv):
            bg = tuple(int(v) for v in argv[i + 1].split(","))
    # strip option values from positional args
    pos, skip = [], False
    for i, a in enumerate(argv):
        if skip:
            skip = False
            continue
        if a in ("--h", "--gap", "--bg"):
            skip = True
            continue
        if a.startswith("--"):
            continue
        pos.append(a)
    if len(pos) < 3:
        print(__doc__)
        return 2
    ref, render, out = pos[0], pos[1], pos[2]
    try:
        W, H = compose(ref, render, out, height=height, gap=gap, bg=bg)
    except Exception as exc:  # noqa: BLE001
        print("REVIEW_IMAGE " + json.dumps({"error": repr(exc)}, ensure_ascii=False))
        return 2
    print("REVIEW_IMAGE " + json.dumps({"out": out, "w": W, "h": H, "ref": ref, "render": render}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
