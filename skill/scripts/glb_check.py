#!/usr/bin/env python3
"""glb_check.py — GLB 头粗验（纯标准库，不加载模型）

用法：python glb_check.py <file.glb>
输出一行：GLB_CHECK {"ok": true, "magic": "glTF", "version": 2, "bytes": .., "declared_length": ..,
                     "meshes": N, "materials": M, "nodes": N, "has_bin": true, "generator": "..."}
退出码：0 通过；1 不通过（bad magic / 版本不对 / 长度不符 / 无 mesh / 缺 BIN chunk）。
"""
import json
import os
import struct
import sys


def check(path):
    out = {"file": path, "ok": False}
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(12)
            if len(head) < 12:
                out["error"] = "file too small (%d bytes)" % size
                return out
            magic, version, length = struct.unpack("<4sII", head)
            out.update({"magic": magic.decode("latin1", errors="replace"), "version": version,
                        "bytes": size, "declared_length": length})
            if magic != b"glTF":
                out["error"] = "bad magic (not a GLB file)"
                return out
            if version != 2:
                out["error"] = "unsupported glTF container version %s" % version
                return out
            ch = fh.read(8)
            if len(ch) < 8:
                out["error"] = "missing JSON chunk"
                return out
            clen, ctype = struct.unpack("<I4s", ch)
            jbytes = fh.read(clen)
            if ctype != b"JSON":
                out["error"] = "first chunk is not JSON"
                return out
            j = json.loads(jbytes.decode("utf-8"))
            out["generator"] = (j.get("asset") or {}).get("generator", "")
            out["meshes"] = len(j.get("meshes") or [])
            out["materials"] = len(j.get("materials") or [])
            out["nodes"] = len(j.get("nodes") or [])
            out["accessors"] = len(j.get("accessors") or [])
            out["has_bin"] = False
            ch2 = fh.read(8)
            if len(ch2) == 8:
                l2, t2 = struct.unpack("<I4s", ch2)
                out["has_bin"] = (t2 == b"BIN\x00") and l2 > 0
                out["bin_bytes"] = l2
            errs = []
            if length != size:
                errs.append("declared length %d != file size %d" % (length, size))
            if out["meshes"] < 1:
                errs.append("no meshes in glTF")
            if not out["has_bin"]:
                errs.append("missing BIN chunk")
            out["ok"] = not errs
            if errs:
                out["error"] = "; ".join(errs)
    except Exception as exc:  # noqa: BLE001
        out["error"] = repr(exc)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    r = check(args[0])
    print("GLB_CHECK " + json.dumps(r, ensure_ascii=False))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
