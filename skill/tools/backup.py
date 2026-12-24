#!/usr/bin/env python3
"""tools/backup.py — 整个技能包 zip 备份 / 还原 / 列表（纯标准库）

用法：
  python tools/backup.py backup [--out <zip路径>] [--note "说明"]
  python tools/backup.py list
  python tools/backup.py restore <zip路径> --force [--no-safety]

默认备份目录：~/.blender-3d-builder/backups/（文件名 blender-3d-builder-<YYYYmmdd-HHMMSS>.zip）
restore：先自动打一份 pre-restore-*.zip 安全备份（除非 --no-safety），再清空技能目录并解压；
         zip 内顶层必须有 SKILL.md，且必须带 --force 才动手。
"""
import argparse
import json
import os
import shutil
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
DEFAULT_BACKUP_DIR = os.path.join(os.path.expanduser("~"), ".blender-3d-builder", "backups")


def _iter_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for f in files:
            if f.endswith(".pyc"):
                continue
            yield os.path.join(d, f)


def backup(out=None, note=""):
    os.makedirs(DEFAULT_BACKUP_DIR, exist_ok=True)
    if not out:
        out = os.path.join(DEFAULT_BACKUP_DIR, "blender-3d-builder-%s.zip" % time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in _iter_files(SKILL_DIR):
            zf.write(p, os.path.relpath(p, SKILL_DIR))
            n += 1
        zf.writestr("BACKUP_INFO.json", json.dumps({
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "files": n, "note": note, "skill_dir": SKILL_DIR,
        }, ensure_ascii=False))
    print(json.dumps({"status": "success", "zip": out, "files": n, "bytes": os.path.getsize(out)}, ensure_ascii=False))
    return 0


def lst():
    items = []
    try:
        for f in sorted(os.listdir(DEFAULT_BACKUP_DIR), reverse=True):
            if f.endswith(".zip"):
                p = os.path.join(DEFAULT_BACKUP_DIR, f)
                items.append({"name": f, "bytes": os.path.getsize(p),
                              "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))})
    except Exception:  # noqa: BLE001
        pass
    print(json.dumps({"dir": DEFAULT_BACKUP_DIR, "backups": items}, ensure_ascii=False))
    return 0


def restore(zip_path, force=False, safety=True):
    if not os.path.isfile(zip_path):
        print(json.dumps({"status": "error", "message": "zip not found: %s" % zip_path}, ensure_ascii=False))
        return 1
    if not force:
        print(json.dumps({"status": "error", "message": "restore overwrites the skill dir; add --force"}, ensure_ascii=False))
        return 1
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        if "SKILL.md" not in names:
            print(json.dumps({"status": "error", "message": "not a skill backup (no top-level SKILL.md)"}, ensure_ascii=False))
            return 1
        safety_zip = None
        if safety:
            safety_zip = os.path.join(DEFAULT_BACKUP_DIR, "pre-restore-%s.zip" % time.strftime("%Y%m%d-%H%M%S"))
            os.makedirs(DEFAULT_BACKUP_DIR, exist_ok=True)
            n0 = 0
            with zipfile.ZipFile(safety_zip, "w", zipfile.ZIP_DEFLATED) as sz:
                for p in _iter_files(SKILL_DIR):
                    sz.write(p, os.path.relpath(p, SKILL_DIR))
                    n0 += 1
            # 清空目录（安全备份已好）
            for name in os.listdir(SKILL_DIR):
                p = os.path.join(SKILL_DIR, name)
                if os.path.isdir(p):
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    try:
                        os.remove(p)
                    except OSError:
                        pass
        zf.extractall(SKILL_DIR)
    print(json.dumps({"status": "success", "restored_from": zip_path, "safety_backup": safety_zip,
                      "files": len(names)}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="backup / restore the blender-3d-builder skill package")
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("backup")
    b.add_argument("--out", default=None)
    b.add_argument("--note", default="")
    sub.add_parser("list")
    r = sub.add_parser("restore")
    r.add_argument("zip")
    r.add_argument("--force", action="store_true")
    r.add_argument("--no-safety", action="store_true")
    a = ap.parse_args()
    if a.cmd == "backup":
        return backup(a.out, a.note)
    if a.cmd == "list":
        return lst()
    if a.cmd == "restore":
        return restore(a.zip, force=a.force, safety=not a.no_safety)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
