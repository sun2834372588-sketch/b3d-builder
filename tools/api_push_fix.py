import base64, json, os, subprocess, tempfile, time, sys
REPO = "sun2834372588-sketch/b3d-builder"
REPO_DIR = r"D:\UserFiles\Downloads\项目\b3d-builder-repo"


def sh(args, cwd=None):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError("FAIL %r\n%s\n%s" % (args, p.stdout[-500:], p.stderr[-500:]))
    return p.stdout.strip()


def gh_json(endpoint, payload, method="POST"):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False)
        tmp = fh.name
    try:
        return json.loads(sh(["gh", "api", endpoint, "-X", method, "--input", tmp]))
    finally:
        os.unlink(tmp)


head = json.loads(sh(["gh", "api", "repos/%s/git/ref/heads/main" % REPO]))["object"]["sha"]
base = json.loads(sh(["gh", "api", "repos/%s/git/commits/%s" % (REPO, head)]))
base_tree = base["tree"]["sha"]
print("remote head", head, "tree", base_tree)

# README.md from the git object (LF-normalized), not the CRLF working copy
data = subprocess.run(["git", "cat-file", "-p", "HEAD:README.md"], cwd=REPO_DIR, capture_output=True).stdout
blob = gh_json("repos/%s/git/blobs" % REPO, {"content": base64.b64encode(data).decode("ascii"), "encoding": "base64"})
print("README blob", blob["sha"])
entries = [
    {"path": "README.md", "mode": "100644", "type": "blob", "sha": blob["sha"]},
    {"path": "tools/__pycache__/sync_skill.cpython-313.pyc", "mode": "100644", "type": "blob", "sha": None},
]
tree = gh_json("repos/%s/git/trees" % REPO, {"base_tree": base_tree, "tree": entries})
local_tree = sh(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_DIR)
print("new tree", tree["sha"], "local", local_tree, "MATCH", tree["sha"] == local_tree)
if tree["sha"] != local_tree:
    sys.exit(2)
now = time.strftime("%Y-%m-%dT%H:%M:%S+08:00")
msg = "fix tree: README.md LF-normalized git blob; drop tracked tools/__pycache__/*.pyc"
commit = gh_json("repos/%s/git/commits" % REPO, {"message": msg, "tree": tree["sha"], "parents": [head],
                 "author": {"name": "b3d-builder", "email": "b3d-builder@local", "date": now},
                 "committer": {"name": "b3d-builder", "email": "b3d-builder@local", "date": now}})
print("commit", commit["sha"])
ref = json.loads(sh(["gh", "api", "repos/%s/git/refs/heads/main" % REPO, "-X", "PATCH", "-f", "sha=" + commit["sha"]]))
print("ref ->", ref["object"]["sha"])
