"""api_push.py — push local HEAD to GitHub through the REST API when github.com:443 is unreachable.

Builds ONE new commit on top of the current remote main whose tree equals local `HEAD^{tree}`
(blobs are read from the git object store via `git cat-file`, so line-ending normalisation and
deletions are handled exactly like a real git push). Requires `gh` authenticated with repo scope.
It does not modify local history; after a success the remote tree is printed and checked == local tree.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import time

REPO = "sun2834372588-sketch/b3d-builder"
REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sh(args, cwd=None, binary=False):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=not binary, encoding=None if binary else "utf-8", errors=None if binary else "replace")
    if p.returncode != 0:
        raise RuntimeError("FAIL %r\n%s\n%s" % (args, (p.stdout or b"")[-400:], (p.stderr or b"")[-400:]))
    return p.stdout


def gh_json(endpoint, payload=None, method="POST"):
    cmd = ["gh", "api", endpoint, "-X", method]
    tmp = None
    if payload is not None:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
            tmp = fh.name
        cmd += ["--input", tmp]
    try:
        return json.loads(sh(cmd))
    finally:
        if tmp:
            os.unlink(tmp)


def local_tree():
    out = subprocess.run(["git", "ls-tree", "-r", "HEAD"], cwd=REPO_DIR, capture_output=True, text=True, encoding="utf-8").stdout
    d = {}
    for ln in out.splitlines():
        meta, path = ln.split("\t", 1)
        d[path] = meta.split()[2]
    return d


def main():
    head = gh_json("repos/%s/git/ref/heads/main" % REPO, None, "GET")["object"]["sha"]
    base = gh_json("repos/%s/git/commits/%s" % (REPO, head), None, "GET")
    base_tree = base["tree"]["sha"]
    rt = gh_json("repos/%s/git/trees/%s?recursive=1" % (REPO, base_tree), None, "GET")
    remote = {e["path"]: e["sha"] for e in rt["tree"] if e["type"] == "blob"}
    loc = local_tree()
    entries = []
    changed = sorted(p for p in loc if remote.get(p) != loc[p])
    deleted = sorted(p for p in remote if p not in loc)
    print("remote", head, "tree", base_tree, "| changed", len(changed), "deleted", len(deleted))
    for i, p in enumerate(changed):
        data = sh(["git", "cat-file", "blob", "HEAD:" + p], cwd=REPO_DIR, binary=True)
        blob = gh_json("repos/%s/git/blobs" % REPO, {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"})
        entries.append({"path": p, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    for p in deleted:
        entries.append({"path": p, "mode": "100644", "type": "blob", "sha": None})
    if not entries:
        print("ALREADY_IN_SYNC remote tree", base_tree, "local", sh(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_DIR).strip())
        return 0
    tree = gh_json("repos/%s/git/trees" % REPO, {"base_tree": base_tree, "tree": entries})
    local_t = sh(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_DIR).strip()
    print("new tree", tree["sha"], "local", local_t, "MATCH", tree["sha"] == local_t)
    if tree["sha"] != local_t:
        print("TREE_MISMATCH — aborting commit")
        return 2
    now = time.strftime("%Y-%m-%dT%H:%M:%S+08:00")
    msg = sh(["git", "log", "-1", "--format=%s%n%n%b", "HEAD"], cwd=REPO_DIR).strip()
    msg += "\n\n(pushed via GitHub git-data API; github.com:443 unreachable from workstation)"
    commit = gh_json("repos/%s/git/commits" % REPO, {"message": msg, "tree": tree["sha"], "parents": [head],
                     "author": {"name": "b3d-builder", "email": "b3d-builder@local", "date": now},
                     "committer": {"name": "b3d-builder", "email": "b3d-builder@local", "date": now}})
    ref = gh_json("repos/%s/git/refs/heads/main" % REPO, {"sha": commit["sha"]}, "PATCH")
    print("COMMIT", commit["sha"], "REF", ref["object"]["sha"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
