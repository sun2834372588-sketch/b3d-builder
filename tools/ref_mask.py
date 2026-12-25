#!/usr/bin/env python3
"""ref_mask.py — reference-photo foreground mask + proportion metrics (own code, MIT).

Run with the *system* Python (needs numpy + opencv-python; Blender's bundled Python has no cv2).
It turns a photo/render with a non-uniform background (walls, grids, gradients) into a
white-on-black silhouette mask that `b3d_detail.compare_reference(..., mask=<mask>)` accepts,
and prints quick proportion numbers for the spec/QA (bbox, width/height aspect, fill).

Usage:
  python ref_mask.py <REF_IMAGE> [--out <MASK_PNG>] [--rect x0,y0,x1,y1] [--margin 0.06,0.01]
                     [--iters 5] [--fill-holes] [--preview <PNG>] [--json]

  --rect   rectangle around the subject in pixels (x0,y0,x1,y1, exclusive x1/y1).
  --margin default rect = image inset by horizontal/vertical fractions (0.06, 0.01).
Algorithm: OpenCV GrabCut (GC_INIT_WITH_RECT) -> keep largest connected foreground component
-> optional hole fill. Works with unicode paths.

Output: writes mask PNG (white=subject, black=background) and prints one line
`REF_MASK {"ok": true, "mask": "...", "image_size": [w,h], "bbox": [x0,y0,x1,y1],
"aspect": w/h, "fill": fg/bbox, "fg_pct": ..., "seconds": ...}`.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

try:
    import cv2
except Exception as exc:  # pragma: no cover
    print(json.dumps({"ok": False, "error": "opencv (cv2) not available: %r" % (exc,)}))
    sys.exit(2)


def _imread(path):
    data = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def _imwrite(path, arr):
    ok, buf = cv2.imencode(os.path.splitext(path)[1] or ".png", arr)
    if not ok:
        raise RuntimeError("cv2.imencode failed")
    buf.tofile(path)


def _largest(mask):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    if n <= 1:
        return mask.astype(np.uint8)
    areas = stats[1:, cv2.CC_STAT_AREA]
    k = int(np.argmax(areas)) + 1
    return (labels == k).astype(np.uint8)


def _fill_holes(mask):
    h, w = mask.shape
    inv = (1 - mask).astype(np.uint8) * 255
    flood = inv.copy()
    ffmask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(flood, ffmask, (0, 0), 0)
    holes = flood > 0  # background regions not reachable from border
    out = mask.copy()
    out[holes] = 1
    return out


def run(ref, out=None, rect=None, margin=(0.06, 0.01), iters=5, fill_holes=False, preview=None, max_side=None,
        symmetrize=False, axis=None):
    t0 = time.time()
    img = _imread(ref)
    if img is None:
        raise ValueError("cannot read image: %s" % ref)
    h, w = img.shape[:2]
    if max_side and max(w, h) > max_side:
        s = max_side / float(max(w, h))
        img = cv2.resize(img, (int(round(w * s)), int(round(h * s))), interpolation=cv2.INTER_AREA)
        rect_scaled = None
    work = img
    H, W = work.shape[:2]
    if rect:
        x0, y0, x1, y1 = [int(v) for v in rect]
        if max_side and (w, h) != (W, H):
            sc = W / float(w)
            x0, y0, x1, y1 = int(x0 * sc), int(y0 * sc), int(x1 * sc), int(y1 * sc)
        x0 = max(0, min(W - 2, x0)); y0 = max(0, min(H - 2, y0))
        x1 = max(x0 + 2, min(W, x1)); y1 = max(y0 + 2, min(H, y1))
    else:
        mx, my = float(margin[0]), float(margin[1])
        x0 = int(round(W * mx)); y0 = int(round(H * my))
        x1 = int(round(W * (1 - mx))); y1 = int(round(H * (1 - my)))
    rect_wh = (x0, y0, x1 - x0, y1 - y0)
    cv2.setRNGSeed(1234)  # GrabCut k-means init is random; fix the seed for stable masks
    mask = np.zeros((H, W), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(work, mask, rect_wh, bgd, fgd, int(iters), cv2.GC_INIT_WITH_RECT)
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
    fg = _largest(fg)
    if fill_holes:
        fg = _fill_holes(fg)
    if symmetrize:
        # Front-view product photos are usually left/right symmetric; the shadowed side often leaks
        # out of GrabCut. Mirror the mask about the subject's vertical symmetry axis and union.
        ys0, xs0 = np.where(fg > 0)
        if len(xs0) == 0:
            raise RuntimeError("no foreground before symmetrize")
        ax = float(axis) if axis is not None else float(xs0.min() + xs0.max()) / 2.0
        cols = np.arange(W)
        mirrored = np.where(cols <= ax, np.clip(np.round(2 * ax - cols).astype(int), 0, W - 1), cols)
        fg = np.maximum(fg, fg[:, mirrored]).astype(np.uint8)
        fg = _largest(fg)
    ys, xs = np.where(fg > 0)
    if len(xs) == 0:
        raise RuntimeError("GrabCut found no foreground; try another --rect or --margin")
    bx0, by0, bx1, by1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    bw, bh = bx1 - bx0, by1 - by0
    aspect = bw / float(bh)
    fill = float(fg.sum()) / float(bw * bh)
    if (W, H) != (w, h):
        fg_full = cv2.resize(fg * 255, (w, h), interpolation=cv2.INTER_NEAREST)
        sx, sy = w / float(W), h / float(H)
        bx0, by0, bx1, by1 = int(bx0 * sx), int(by0 * sy), int(bx1 * sx) + 1, int(by1 * sy) + 1
        bw, bh = bx1 - bx0, by1 - by0
        fg_out = (fg_full > 127).astype(np.uint8)
    else:
        fg_out = fg
    out = out or (os.path.splitext(os.path.abspath(ref))[0] + "_mask.png")
    _imwrite(out, fg_out * 255)
    if preview:
        vis = _imread(ref).copy()
        fgv = fg_out if vis.shape[:2] == fg_out.shape else cv2.resize(fg_out, (vis.shape[1], vis.shape[0]), interpolation=cv2.INTER_NEAREST)
        dark = (vis * 0.25).astype(np.uint8)
        vis[fgv == 0] = dark[fgv == 0]
        _imwrite(preview, vis)
    res = {
        "ok": True, "mask": os.path.abspath(out), "image_size": [w, h], "rect": [x0, y0, x1, y1],
        "bbox": [bx0, by0, bx1, by1], "aspect": round(aspect, 4), "fill": round(fill, 4),
        "fg_pct": round(float(fg.sum()) / float(H * W) * 100.0, 2), "iters": int(iters),
        "fill_holes": bool(fill_holes), "seconds": round(time.time() - t0, 2),
    }
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="GrabCut reference mask + proportion metrics")
    ap.add_argument("ref")
    ap.add_argument("--out", default=None)
    ap.add_argument("--rect", default=None, help="x0,y0,x1,y1 in pixels")
    ap.add_argument("--margin", default="0.06,0.01", help="horizontal,vertical fraction inset")
    ap.add_argument("--iters", type=int, default=5)
    ap.add_argument("--fill-holes", action="store_true")
    ap.add_argument("--preview", default=None)
    ap.add_argument("--max-side", type=int, default=None)
    ap.add_argument("--symmetrize", action="store_true", help="mirror the mask about the subject's vertical axis and union (front-view symmetric products; recovers shadowed side)")
    ap.add_argument("--axis", type=float, default=None, help="symmetry axis x in pixels (default: bbox centre)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rect = [int(v) for v in a.rect.split(",")] if a.rect else None
    margin = tuple(float(v) for v in a.margin.split(","))
    res = run(a.ref, out=a.out, rect=rect, margin=margin, iters=a.iters, fill_holes=a.fill_holes, preview=a.preview, max_side=a.max_side,
              symmetrize=a.symmetrize, axis=a.axis)
    print("REF_MASK " + json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
