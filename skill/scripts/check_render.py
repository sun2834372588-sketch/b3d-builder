#!/usr/bin/env python3
"""check_render.py — 渲染图自动质检（纯标准库，无需 PIL）

用法：
    python check_render.py <preview.png> [--json]

输出（stdout 一行 CHECK_REPORT 前缀的 JSON）：
    {"file":..., "w":.., "h":.., "metrics": {...}, "checks":[{id,ok,level,value,hint}], "verdict":"pass|warn|fail"}

检查项：空白/纯色、过曝、死黑、主体占比、主体是否居中、是否贴边裁切、对比度、色彩饱和度。
只做“客观体检”，最终还要靠看图（multimodal）确认。
"""
import json
import struct
import sys
import zlib


def _read_png_pil(path):
    """可选兜底：调色板 / 隔行 / 其它位深的 PNG → 用 PIL 转 RGB（没装 PIL 会抛错，由 read_png 转抛原异常）"""
    from PIL import Image  # noqa: WPS433
    im = Image.open(path).convert("RGB")
    w, h = im.size
    return w, h, 3, im.tobytes(), 1


def read_png(path):
    """读 PNG → (w, h, channels, bytes, step)。优先纯标准库解码（8/16-bit 灰度/RGB/RGBA 非隔行）；其余尝试 PIL 兜底。"""
    try:
        return _read_png_std(path)
    except Exception as exc:  # noqa: BLE001
        try:
            return _read_png_pil(path)
        except Exception:  # noqa: BLE001
            raise exc


def _read_png_std(path):
    """纯标准库 PNG 解码（8/16-bit；灰度/RGB/RGBA；非隔行）"""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    pos = 8
    w = h = depth = ctype = interlace = None
    idat = []
    while pos + 8 <= len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, depth, ctype, _comp, _filt, interlace = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat.append(chunk)
        elif typ == b"IEND":
            break
    if w is None:
        raise ValueError("missing IHDR")
    if interlace:
        raise ValueError("interlaced PNG not supported")
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if ch is None:
        raise ValueError("unsupported color type %s" % ctype)
    bps = 1 if depth == 8 else (2 if depth == 16 else 1)
    if depth not in (8, 16):
        raise ValueError("unsupported bit depth %s" % depth)
    raw = zlib.decompress(b"".join(idat))
    bpp = ch * bps
    stride = w * bpp
    out = bytearray()
    prev = bytearray(stride)
    i = 0
    for _y in range(h):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out += line
        prev = line
    return w, h, ch, bytes(out), bps


def pixel_gray(buf, idx, ch, bps):
    """取一个像素的 (r,g,b)（16-bit 取高字节）"""
    if bps == 2:
        base = idx * ch * 2
        comps = [buf[base + 2 * k] for k in range(min(3, ch))]
    else:
        base = idx * ch
        comps = [buf[base + k] for k in range(min(3, ch))]
    if len(comps) == 1:
        comps = comps * 3
    return comps[0], comps[1], comps[2]


def analyze(path):
    w, h, ch, buf, bps = read_png(path)
    n = w * h
    step = max(1, int((n / 60000.0) ** 0.5))  # 采样步长（长宽同一比例）
    xs = list(range(0, w, step))
    ys = list(range(0, h, step))
    total = 0
    sum_l = 0.0
    sum_l2 = 0.0
    over = 0
    dark = 0
    sat = 0.0
    # 边框背景色（外圈 2 个采样点宽）
    bx = [0, max(0, w - 1)]
    by = [0, max(0, h - 1)]
    bN = 0
    bR = bG = bB = 0
    for x in xs:
        for y in by:
            r, g, b = pixel_gray(buf, y * w + x, ch, bps)
            bR += r; bG += g; bB += b
            bN += 1
    for y in ys:
        for x in bx:
            r, g, b = pixel_gray(buf, y * w + x, ch, bps)
            bR += r; bG += g; bB += b
            bN += 1
    bg = (bR / bN, bG / bN, bB / bN)

    sum_x = sum_y = 0.0
    subj = 0
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in ys:
        row = y * w
        for x in xs:
            r, g, b = pixel_gray(buf, row + x, ch, bps)
            l = 0.299 * r + 0.587 * g + 0.114 * b
            total += 1
            sum_l += l
            sum_l2 += l * l
            if l >= 250:
                over += 1
            if l <= 12:
                dark += 1
            sat += max(r, g, b) - min(r, g, b)
            # 主体 = 与背景色差 > 28 的像素
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 84:
                subj += 1
                sum_x += x
                sum_y += y
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y

    mean = sum_l / total
    var = max(0.0, sum_l2 / total - mean * mean)
    std = var ** 0.5
    metrics = {
        "mean_lum": round(mean, 1), "std_lum": round(std, 1),
        "over_frac": round(over / total, 4), "dark_frac": round(dark / total, 4),
        "sat_mean": round(sat / total, 1),
        "subject_frac": round(subj / total, 4),
        "bg": [round(c) for c in bg],
    }
    checks = []
    if subj > 0:
        cx = (sum_x / subj) / w
        cy = (sum_y / subj) / h
        metrics["center_x"] = round(cx * 2 - 1, 3)  # -1..1（0 = 居中）
        metrics["center_y"] = round(cy * 2 - 1, 3)
        metrics["bbox"] = [minx, miny, maxx, maxy]
        m = 0.008
        metrics["edge_margin"] = round(min(minx / w, miny / h, 1 - maxx / w, 1 - maxy / h), 3)
        clipped = minx <= w * m or miny <= h * m or maxx >= w * (1 - m) or maxy >= h * (1 - m)
    else:
        cx = cy = None
        clipped = False
        metrics["center_x"] = metrics["center_y"] = None

    def add(cid, ok, level, value, hint):
        checks.append({"id": cid, "ok": bool(ok), "level": level if not ok else "ok", "value": value, "hint": "" if ok else hint})

    add("not_blank", std >= 6.0, "fail", metrics["std_lum"], "画面几乎是纯色/空白：检查相机是否对着主体、灯光是否忘了开")
    add("exposure", 30 <= mean <= 240 and metrics["over_frac"] <= 0.14 and metrics["dark_frac"] <= 0.35, "warn",
        {"mean_lum": metrics["mean_lum"], "over_frac": metrics["over_frac"], "dark_frac": metrics["dark_frac"]},
        "曝光异常：过曝就降主光/曝光或把发光材质 strength 调低；过暗就加灯或把世界光调亮（雪景/白底等高调场景 over_frac 略高属正常，可忽略）")
    add("subject_present", metrics["subject_frac"] >= 0.04, "fail", metrics["subject_frac"],
        "主体像素 < 4%：可能主体太小/相机太远，或颜色与背景太接近")
    if cx is not None:
        add("subject_center", abs(metrics["center_x"]) <= 0.25 and abs(metrics["center_y"]) <= 0.28, "warn",
            {"x": metrics["center_x"], "y": metrics["center_y"]},
            "主体偏心：用 B.frame_scene(az, el) 按包围盒重新取景，或调整相机 target")
    add("not_clipped", not clipped, "warn", {"edge_margin": metrics.get("edge_margin")},
        "主体贴边/被裁：把相机拉远一点（frame_scene fits 调大）")
    add("contrast", std >= 12.0, "warn", metrics["std_lum"], "画面发灰平淡：减少辅光、加大主光/轮廓光比，或加一点材质对比")

    fails = [c for c in checks if not c["ok"] and c["level"] == "fail"]
    warns = [c for c in checks if not c["ok"] and c["level"] == "warn"]
    verdict = "fail" if fails else ("warn" if warns else "pass")
    return {"file": path, "w": w, "h": h, "metrics": metrics, "checks": checks, "verdict": verdict}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    try:
        rep = analyze(args[0])
    except Exception as exc:  # noqa: BLE001
        print("CHECK_REPORT " + json.dumps({"file": args[0], "error": repr(exc), "verdict": "error"}, ensure_ascii=False))
        return 2
    print("CHECK_REPORT " + json.dumps(rep, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
