#!/usr/bin/env python3
"""sync_skill.py — mirror the live StyleWork blender-3d-builder package into <repo>/skill.

Usage:
  python tools/sync_skill.py                 # sync (copy) + print ADDED/CHANGED/REMOVED
  python tools/sync_skill.py --check         # report differences only, do not write
  python tools/sync_skill.py --src "<SKILL_DIR>" --repo "<REPO_DIR>"

Set env STYLEWORK_SKILL_DIR or pass --src to the installed StyleWork blender-3d-builder folder.

Excludes __pycache__ and *.pyc. Prints SYNC_OK / SYNC_DIFF / SNAPSHOT_MATCHES_PACKAGE.
Exit codes: 0 in sync (or no differences in --check), 3 if --check finds drift.
"""
import argparse
import hashlib
import os
import shutil
import sys

DEFAULT_SRC = os.environ.get("STYLEWORK_SKILL_DIR", r"<SKILL_DIR>")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root):
    out = {}
    if not os.path.isdir(root):
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for name in filenames:
            if name.endswith((".pyc", ".pyo")):
                continue
            full = os.path.join(dirpath, name)
            out[os.path.relpath(full, root).replace("\\", "/")] = _sha(full)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    snap = os.path.join(args.repo, "skill")
    new = scan(args.src)
    old = scan(snap)
    added = sorted(k for k in new if k not in old)
    removed = sorted(k for k in old if k not in new)
    changed = sorted(k for k in new if k in old and new[k] != old[k])
    for tag, items in (("ADDED", added), ("CHANGED", changed), ("REMOVED", removed)):
        for k in items:
            print("%-8s %s" % (tag, k))
    if not (added or changed or removed):
        print("SNAPSHOT_MATCHES_PACKAGE files=%d" % len(new))
        return 0
    if args.check:
        print("SYNC_DIFF added=%d changed=%d removed=%d (run without --check to sync)" % (len(added), len(changed), len(removed)))
        return 3
    if os.path.isdir(snap):
        shutil.rmtree(snap)
    shutil.copytree(args.src, snap, ignore=IGNORE)
    after = scan(snap)
    ok = after == new
    print("%s files=%d (added=%d changed=%d removed=%d)" % ("SYNC_OK" if ok else "SYNC_FAIL", len(new), len(added), len(changed), len(removed)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
