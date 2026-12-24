"""reference_compare.py — MIT, own code (DSH).

Compare the current model's silhouette against a reference image (or a supplied mask).

Pipeline (inside the running Blender process):
  1. Render the selected objects (or all renderable meshes) from the active / given camera
     with Workbench FILM_TRANSPARENT to get a binary silhouette.
  2. Extract a reference mask: explicit `mask=` path (white = subject) > image alpha
     (if the image has transparency) > border flood-fill of a near-uniform background
     (`bg_tol`, useful for renders/mockups on a flat backdrop; complex photos should pass a mask).
  3. Crop each mask to its bounding box, resample to a common square and compute IoU.
     Also compare width/height aspect ratio of the bounding boxes.
  4. Write a 4-panel board <out_dir>/<tag>_compare.png: reference | reference mask | model mask | overlay
     (red = reference only, green = model only, yellow = overlap).

verdict = pass when iou >= iou_min and aspect_delta <= aspect_tol.

API:
    run(ref="<REF_IMAGE>", objects=None, camera=None, mask=None, iou_min=0.75,
        aspect_tol=0.08, out_dir=None, size=320, bg_tol=0.06, tag="compare",
        render_size=512)
"""
import os
import struct
import tempfile
import zlib
from collections import deque

import bpy
import numpy as np


# --------------------------------------------------------------------------- PNG writer
def _write_png(path, rgb):
    """rgb: HxWx3 uint8 array (top row first)."""
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# --------------------------------------------------------------------------- image IO helpers
def _load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = img.size
        if w == 0 or h == 0:
            raise ValueError("cannot decode image: %s" % path)
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4).copy()
    finally:
        bpy.data.images.remove(img)
    return arr  # rows are bottom-up (Blender convention)


def _resize(img, H, W):
    """Bilinear resize of a 2-D float array."""
    h, w = img.shape
    ys = (np.arange(H) + 0.5) * h / H - 0.5
    xs = (np.arange(W) + 0.5) * w / W - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    wy = (ys - y0)[:, None]
    wx = (xs - x0)[None, :]
    top = img[y0][:, x0] * (1 - wx) + img[y0][:, x1] * wx
    bot = img[y1][:, x0] * (1 - wx) + img[y1][:, x1] * wx
    return top * (1 - wy) + bot * wy


def _bbox(mask):
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return None
    return int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1


def _normalize(mask, size):
    bb = _bbox(mask)
    if bb is None:
        raise ValueError("empty silhouette (no foreground pixels)")
    x0, y0, x1, y1 = bb
    crop = mask[y0:y1, x0:x1].astype(np.float32)
    norm = _resize(crop, size, size)
    aspect = (x1 - x0) / float(y1 - y0)
    return norm, bb, aspect


# --------------------------------------------------------------------------- masks
def _largest_component(mask):
    """Keep only the largest 4-connected foreground component (removes stray background specks)."""
    h, w = mask.shape
    seen = np.zeros((h, w), dtype=bool)
    best = []
    for sy in range(h):
        for sx in range(w):
            if not mask[sy, sx] or seen[sy, sx]:
                continue
            dq = deque([(sy, sx)])
            seen[sy, sx] = True
            comp = []
            while dq:
                y, x = dq.popleft()
                comp.append((y, x))
                if y > 0 and mask[y - 1, x] and not seen[y - 1, x]:
                    seen[y - 1, x] = True
                    dq.append((y - 1, x))
                if y + 1 < h and mask[y + 1, x] and not seen[y + 1, x]:
                    seen[y + 1, x] = True
                    dq.append((y + 1, x))
                if x > 0 and mask[y, x - 1] and not seen[y, x - 1]:
                    seen[y, x - 1] = True
                    dq.append((y, x - 1))
                if x + 1 < w and mask[y, x + 1] and not seen[y, x + 1]:
                    seen[y, x + 1] = True
                    dq.append((y, x + 1))
            if len(comp) > len(best):
                best = comp
    out = np.zeros((h, w), dtype=bool)
    for y, x in best:
        out[y, x] = True
    return out


def _ref_mask_from_image(rgba, tol):
    rgb = rgba[..., :3]
    alpha = rgba[..., 3]
    if float(alpha.min()) < 0.98:
        return alpha > 0.5, "alpha"
    h, w = rgb.shape[:2]
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]], axis=0)
    bg = np.median(border, axis=0)
    dist = np.sqrt(((rgb - bg) ** 2).sum(axis=-1))
    bg_like = dist < float(tol)
    visited = np.zeros((h, w), dtype=bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bg_like[y, x] and not visited[y, x]:
                visited[y, x] = True
                dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bg_like[y, x] and not visited[y, x]:
                visited[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        if y > 0 and bg_like[y - 1, x] and not visited[y - 1, x]:
            visited[y - 1, x] = True
            dq.append((y - 1, x))
        if y + 1 < h and bg_like[y + 1, x] and not visited[y + 1, x]:
            visited[y + 1, x] = True
            dq.append((y + 1, x))
        if x > 0 and bg_like[y, x - 1] and not visited[y, x - 1]:
            visited[y, x - 1] = True
            dq.append((y, x - 1))
        if x + 1 < w and bg_like[y, x + 1] and not visited[y, x + 1]:
            visited[y, x + 1] = True
            dq.append((y, x + 1))
    subject = _largest_component(~visited)
    return subject, "border-floodfill(tol=%s,bg=%s)" % (tol, [round(float(v), 4) for v in bg])


def _mask_from_file(path):
    rgba = _load_rgba(path)
    rgb = rgba[..., :3]
    alpha = rgba[..., 3]
    if float(alpha.min()) < 0.98:
        return alpha > 0.5
    lum = rgb.max(axis=2)
    return lum > 0.5


# --------------------------------------------------------------------------- model silhouette render
class _StateSaver:
    def __init__(self, sc):
        self.sc = sc
        self.saved = {}

    def save(self):
        sc = self.sc
        r = sc.render
        self.saved["engine"] = r.engine
        self.saved["film_transparent"] = r.film_transparent
        self.saved["resolution_x"] = r.resolution_x
        self.saved["resolution_y"] = r.resolution_y
        self.saved["resolution_percentage"] = r.resolution_percentage
        self.saved["filepath"] = r.filepath
        ims = r.image_settings
        for k in ("file_format", "color_mode", "media_type"):
            try:
                self.saved["img_" + k] = getattr(ims, k)
            except Exception:
                pass
        sh = sc.display.shading
        for k in ("light", "color_type", "single_color", "show_shadows", "show_cavity",
                  "show_object_outline", "background_type", "background_color"):
            try:
                self.saved["sh_" + k] = getattr(sh, k)
            except Exception:
                pass

    def restore(self):
        sc = self.sc
        r = sc.render
        for k in ("engine", "film_transparent", "resolution_x", "resolution_y",
                  "resolution_percentage", "filepath"):
            try:
                setattr(r, k, self.saved[k])
            except Exception:
                pass
        ims = r.image_settings
        for k in ("file_format", "color_mode", "media_type"):
            if ("img_" + k) in self.saved:
                try:
                    setattr(ims, k, self.saved["img_" + k])
                except Exception:
                    pass
        sh = sc.display.shading
        for k in ("light", "color_type", "single_color", "show_shadows", "show_cavity",
                  "show_object_outline", "background_type", "background_color"):
            if ("sh_" + k) in self.saved:
                try:
                    setattr(sh, k, self.saved["sh_" + k])
                except Exception:
                    pass


def _render_model_mask(sc, cam, objects, out_png, size):
    saver = _StateSaver(sc)
    saver.save()
    hidden = []
    prev_cam = sc.camera
    try:
        sc.camera = cam
        r = sc.render
        r.engine = "BLENDER_WORKBENCH"
        r.film_transparent = True
        r.resolution_x = size
        r.resolution_y = size
        r.resolution_percentage = 100
        try:
            r.image_settings.media_type = "IMAGE"
        except Exception:
            pass
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGBA"
        r.filepath = out_png
        sh = sc.display.shading
        try:
            sh.light = "FLAT"
            sh.color_type = "SINGLE"
            sh.single_color = (1.0, 1.0, 1.0)
            sh.show_shadows = False
            sh.show_cavity = False
            sh.show_object_outline = False
        except Exception:
            pass
        if objects:
            wanted = set()
            for n in objects:
                if isinstance(n, str):
                    wanted.add(n)
                else:
                    wanted.add(n.name)
            for ob in sc.objects:
                if ob.type == "MESH" and ob.name not in wanted and not ob.hide_render:
                    ob.hide_render = True
                    hidden.append(ob)
        bpy.ops.render.render(write_still=True)
    finally:
        for ob in hidden:
            try:
                ob.hide_render = False
            except Exception:
                pass
        sc.camera = prev_cam
        saver.restore()
    rgba = _load_rgba(out_png)
    alpha = rgba[..., 3]
    if float(alpha.max() - alpha.min()) > 0.1:
        return alpha > 0.5
    # fallback: luminance on transparent-failed render
    return rgba[..., :3].max(axis=2) > 0.05


# --------------------------------------------------------------------------- main
def run(ref=None, objects=None, camera=None, mask=None, iou_min=0.75, aspect_tol=0.08,
        out_dir=None, size=320, bg_tol=0.06, tag="compare", render_size=512,
        mask_out=None, **_):
    if not ref or not os.path.isfile(str(ref)):
        raise FileNotFoundError("compare_reference: ref image not found: %r" % (ref,))
    ref = os.path.abspath(str(ref))
    sc = bpy.context.scene
    cam = bpy.data.objects.get(camera) if camera else sc.camera
    if cam is None:
        raise RuntimeError("compare_reference: no camera in scene (or camera=%r not found)" % (camera,))
    out_dir = os.path.abspath(out_dir or os.path.join(tempfile.gettempdir(), "b3d_compare"))
    os.makedirs(out_dir, exist_ok=True)
    sil_tmp = os.path.join(out_dir, "_silhouette_tmp.png")

    model_mask = _render_model_mask(sc, cam, objects, sil_tmp, int(render_size))

    ref_rgba = _load_rgba(ref)
    if mask:
        if not os.path.isfile(str(mask)):
            raise FileNotFoundError("compare_reference: mask not found: %r" % (mask,))
        ref_mask = _mask_from_file(str(mask))
        ref_src = "mask-file"
    else:
        ref_mask, ref_src = _ref_mask_from_image(ref_rgba, bg_tol)

    mask_out_path = None
    if mask_out:
        mask_out_path = mask_out if isinstance(mask_out, str) else os.path.join(out_dir, "%s_ref_mask.png" % tag)
        mu8 = np.where(ref_mask[::-1], 255, 0).astype(np.uint8)
        _write_png(mask_out_path, np.repeat(mu8[..., None], 3, axis=2))

    S = int(size)
    ref_norm_f, ref_bb, aspect_ref = _normalize(ref_mask, S)
    model_norm_f, model_bb, aspect_model = _normalize(model_mask, S)
    ref_norm = ref_norm_f >= 0.5
    model_norm = model_norm_f >= 0.5
    inter = int((ref_norm & model_norm).sum())
    union = int((ref_norm | model_norm).sum())
    iou = inter / float(union) if union else 0.0
    aspect_delta = abs(aspect_model - aspect_ref) / max(aspect_ref, 1e-6)
    passed = (iou >= float(iou_min)) and (aspect_delta <= float(aspect_tol))

    # --- board: ref rgb | ref mask | model mask | overlay
    rgb = ref_rgba[..., :3]
    x0, y0, x1, y1 = ref_bb
    rgb_crop = rgb[y0:y1, x0:x1]
    rgb_norm = np.stack([_resize(rgb_crop[..., c], S, S) for c in range(3)], axis=-1)
    rgb_norm = np.clip(rgb_norm, 0.0, 1.0)
    # pixels are linear; apply sRGB-ish gamma for a readable board
    rgb_norm = np.power(rgb_norm, 1.0 / 2.2)
    p1 = rgb_norm
    p2 = np.repeat(ref_norm_f[..., None], 3, axis=2)
    p3 = np.repeat(model_norm_f[..., None], 3, axis=2)
    p4 = np.zeros((S, S, 3), dtype=np.float32)
    p4[..., 0] = ref_norm.astype(np.float32)      # red = reference only (or overlap with green -> yellow)
    p4[..., 1] = model_norm.astype(np.float32)    # green = model only
    # dim overlap to yellow-ish: both 1 -> yellow; ref only -> red; model only -> green
    board = np.concatenate([p1, p2, p3, p4], axis=1)
    board_u8 = np.clip(board * 255.0 + 0.5, 0, 255).astype(np.uint8)[::-1]  # PNG top row first
    board_path = os.path.join(out_dir, "%s_compare.png" % tag)
    _write_png(board_path, board_u8)
    try:
        os.remove(sil_tmp)
    except OSError:
        pass

    hint = ""
    if not passed:
        parts = []
        if iou < iou_min:
            parts.append("iou %.3f < %.3f: silhouette/proportion mismatch vs reference" % (iou, float(iou_min)))
        if aspect_delta > aspect_tol:
            parts.append("aspect %.3f vs ref %.3f (delta %.1f%% > %.1f%%): fix width/height ratio" % (
                aspect_model, aspect_ref, aspect_delta * 100, float(aspect_tol) * 100))
        hint = "; ".join(parts)
    return {
        "ok": True,
        "pass": bool(passed),
        "verdict": "pass" if passed else "fail",
        "iou": round(iou, 4),
        "iou_min": float(iou_min),
        "aspect_ref": round(aspect_ref, 4),
        "aspect_model": round(aspect_model, 4),
        "aspect_delta": round(aspect_delta, 4),
        "aspect_tol": float(aspect_tol),
        "ref_source": ref_src,
        "ref_bbox": list(ref_bb),
        "model_bbox": list(model_bb),
        "camera": cam.name,
        "board": board_path,
        "mask_out": mask_out_path,
        "hint": hint,
    }
