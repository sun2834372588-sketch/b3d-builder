#!/usr/bin/env python3
"""contact_sheet.py — 多图拼成一张网格图（纯标准库；复用 review_pair/check_render 的 PNG 编解码）

用法：python contact_sheet.py <out.png> <img1> <img2> [img3 ...] [--cols 2] [--h 420] [--gap 10] [--badge]
  --badge  每格左上角画序号角标（1、2、3…；顺序=参数顺序，从左到右、从上到下）→ 读图分析时按序号对上原图
输出：CONTACT_SHEET {"out":..,"w":..,"h":..,"n":..,"cols":..,"rows":..,"badge":true|false}

读图约定：平台「读图分析」是排队通道（并发有限、排队超时约 30 s → image-relay-busy 可重试）。
同一轮要看多张图（多视角 / 多处特写 / 前后对比）→ 先拼成一张带 --badge 的拼图，只读这一张；详见 playbook「读图约定」。
"""
import argparse
import json
import os
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from review_pair import _rgb, _resize_nearest, write_png_rgb  # noqa: E402

BG = (28, 32, 42)
BADGE_BG = (16, 18, 26)
BADGE_FG = (250, 250, 252)
BADGE_ACCENT = (255, 138, 42)

# 3×5 数字位图（'1'=亮像素）——够画 0–9，多个字符按顺序横排
_DIGITS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "001", "001"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}


def _fill(canvas, W, H, x, y, w, h, color):
    """在 RGB bytearray 上填实心矩形（自动裁剪到画布内）"""
    col = bytes(color)
    x0, y0 = max(0, int(x)), max(0, int(y))
    x1, y1 = min(W, int(x + w)), min(H, int(y + h))
    if x1 <= x0 or y1 <= y0:
        return
    row = col * (x1 - x0)
    for yy in range(y0, y1):
        s = (yy * W + x0) * 3
        canvas[s:s + len(row)] = row


def badge_scale(cell_h):
    """角标数字的放大倍数：随格子高度走（cell_h=420→12? 见下），2–12 封顶"""
    return max(2, min(12, int(round(int(cell_h) / 22.0))))


def draw_badge(canvas, W, H, x, y, label, s, pad=None, bg=BADGE_BG, fg=BADGE_FG, accent=BADGE_ACCENT):
    """在图片左上角 (x,y) 处画序号角标（accent 外框 + 深底 + 白字 3×5 位图放大 s 倍）。返回外框 (bx,by,bw,bh)。"""
    text = str(label)
    b = max(2, s // 2)                       # 外框边宽
    p = max(3, s // 2) if pad is None else pad
    dw = len(text) * 3 * s + (len(text) - 1) * s
    bw, bh = dw + 2 * p + 2 * b, 5 * s + 2 * p + 2 * b
    bx, by = int(x) + p, int(y) + p
    _fill(canvas, W, H, bx, by, bw, bh, accent)
    _fill(canvas, W, H, bx + b, by + b, bw - 2 * b, bh - 2 * b, bg)
    dx = bx + b + p
    dy = by + b + p
    for ch in text:
        glyph = _DIGITS.get(ch)
        if glyph is None:
            dx += 4 * s
            continue
        for r, row_bits in enumerate(glyph):
            for c, bit in enumerate(row_bits):
                if bit == "1":
                    _fill(canvas, W, H, dx + c * s, dy + r * s, s, s, fg)
        dx += 4 * s
    return bx, by, bw, bh


def build_sheet(images, out, cols=2, cell_h=420, gap=10, bg=BG, badge=False):
    """images: 图片路径列表；每张等比缩到高 cell_h 后按 cols 列网格居中贴到 out。
    badge=True → 每格左上角画序号（1..n）。返回 (w,h,n,cols,rows)。"""
    imgs = []
    for p in images:
        w, h, rgb = _rgb(p)
        if w <= 0 or h <= 0:
            continue
        nw, nh, rgb2 = _resize_nearest(w, h, rgb, int(cell_h))
        imgs.append((nw, nh, rgb2))
    if not imgs:
        raise ValueError("no readable images")
    cols = max(1, int(cols))
    rows = (len(imgs) + cols - 1) // cols
    cell_w = max(w for w, h, rgb in imgs)
    W = cols * cell_w + (cols + 1) * gap
    H = rows * int(cell_h) + (rows + 1) * gap
    canvas = bytearray(bytes(bg) * (W * H))
    for i, (w, h, rgb) in enumerate(imgs):
        r, c = i // cols, i % cols
        x0 = gap + c * (cell_w + gap) + (cell_w - w) // 2
        y0 = gap + r * (int(cell_h) + gap) + (int(cell_h) - h) // 2
        for y in range(h):
            s = y * w * 3
            d = ((y0 + y) * W + x0) * 3
            canvas[d:d + w * 3] = rgb[s:s + w * 3]
        if badge:
            draw_badge(canvas, W, H, x0, y0, i + 1, badge_scale(cell_h))
    d = os.path.dirname(os.path.abspath(out))
    if d:
        os.makedirs(d, exist_ok=True)
    write_png_rgb(out, W, H, canvas)
    return W, H, len(imgs), cols, rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="compose images into a contact sheet")
    ap.add_argument("out")
    ap.add_argument("images", nargs="+")
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--h", type=int, default=420, help="cell height px")
    ap.add_argument("--gap", type=int, default=10)
    ap.add_argument("--badge", action="store_true", help="每格左上角画序号角标 1、2、3…（读图分析对号用）")
    a = ap.parse_args(argv)
    try:
        w, h, n, cols, rows = build_sheet(a.images, a.out, a.cols, a.h, a.gap, badge=a.badge)
        print("CONTACT_SHEET " + json.dumps({"out": a.out, "w": w, "h": h, "n": n, "cols": cols, "rows": rows,
                                             "badge": bool(a.badge)}, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001
        print("CONTACT_SHEET " + json.dumps({"ok": False, "error": repr(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
