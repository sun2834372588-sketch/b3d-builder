#!/usr/bin/env python3
"""selfcheck.py — 一键全量自检（改完脚本/库后跑这一条就够）

用法：python selfcheck.py [--fast] [--json]     （--fast 跳过 run_build 小场景；--json 只打一行 SELFCHECK_JSON {...}）
步骤：
  1) compile：scripts/**.py + tests/**.py（不落盘、不写 __pycache__）
  2) blender_env.py check   → RESULT: READY
  3) blender_env.py selftest
  4) token 负向：无 token / 错 token 必须被 b3d_bridge 拒绝（unauthorized）
  5) smoke_test.py → SMOKE_OK
  6) 状态页：ensure_detached（旧版本进程会自动重启）+ /api/ping 版本一致 + /api/status ready
  7) run_build.py 小场景 → BUILD_SUMMARY + CHECK_REPORT
  8) tests/run_tests.py（单测）
  9) 文档 lint：SKILL.md 相对链接存在 / description 长度 / version 一致 / 过期占位词 / evals.json 覆盖 5 类
结束时打印 SELFCHECK_OK {n_ok,n_total,sec} 或 SELFCHECK_FAIL {...}；退出码 0/1
"""
import json
import os
import py_compile
import shutil
import socket
import subprocess
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_env  # noqa: E402
import blender_rpc  # noqa: E402

PY = sys.executable


def _run(args, timeout=600, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    try:
        rc = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=e)
        return rc.returncode, (rc.stdout or "") + (rc.stderr or "")
    except Exception as exc:  # noqa: BLE001
        return -1, repr(exc)


def _raw_ping(payload):
    port = blender_rpc.resolve_port()
    with socket.create_connection(("127.0.0.1", port), timeout=3) as s:
        s.settimeout(15)
        s.sendall(json.dumps(payload).encode("utf-8"))
        buf = b""
        while True:
            try:
                chunk = s.recv(65536)
            except socket.timeout:
                break
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode("utf-8"))
            except Exception:  # noqa: BLE001
                continue
    try:
        return json.loads(buf.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return {"status": "error", "message": "no parse: %r" % buf[:200]}


def _doc_version_info():
    """SKILL.md 顶部 rules_version 与 playbook「配套版本」是否一致；两份文档里不应再有其它版本号的 rules_version 引用"""
    import re
    root = os.path.dirname(HERE)
    try:
        with open(os.path.join(root, "SKILL.md"), "r", encoding="utf-8") as fh:
            s = fh.read()
        with open(os.path.join(root, "references", "playbook.md"), "r", encoding="utf-8") as fh:
            p = fh.read()
    except Exception as exc:  # noqa: BLE001
        return False, "read docs failed: %r" % (exc,)
    m = re.search(r"rules_version:\s*([0-9][0-9.\-]+)", s)
    cur = m.group(1) if m else ""
    if not cur:
        return False, "SKILL.md 缺 rules_version"
    bad = []
    m2 = re.search(r"配套版本：`rules_version:\s*([0-9][0-9.\-]+)`", p)
    if not m2 or m2.group(1) != cur:
        bad.append("playbook 配套版本=%s" % (m2.group(1) if m2 else "缺失"))
    for tag, text in (("SKILL.md", s), ("playbook.md", p)):
        for mm in re.finditer(r"rules_version[ :：]*([0-9]{4}-[0-9]{2}-[0-9]{2}\.[0-9]+)", text):
            if mm.group(1) != cur:
                bad.append("%s 旧版本引用 %s" % (tag, mm.group(1)))
    if bad:
        return False, "cur=%s; %s" % (cur, "; ".join(sorted(set(bad))))
    return True, "rules_version=%s（SKILL.md = playbook 配套版本，无旧引用）" % cur


def _doc_lint():
    """文档 lint：SKILL.md 相对链接存在 / description 长度 / version 一致 / 过期占位词 / evals.json 覆盖 5 类"""
    import re
    root = os.path.dirname(HERE)
    bad = []
    try:
        with open(os.path.join(root, "SKILL.md"), "r", encoding="utf-8") as fh:
            sk = fh.read()
    except Exception as exc:  # noqa: BLE001
        return False, "read SKILL.md failed: %r" % (exc,)

    fm = {}
    if sk.startswith("---\n"):
        end = sk.find("\n---\n", 4)
        if end > 0:
            for line in sk[4:end].splitlines():
                m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
                if m:
                    fm[m.group(1)] = m.group(2).strip().strip("\"'")
    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not name:
        bad.append("frontmatter 缺 name")
    if len(desc) < 40:
        bad.append("description 过短(%d)" % len(desc))
    if len(desc) > 450:
        bad.append("description 过长(%d>450)" % len(desc))

    try:
        with open(os.path.join(root, "manifest.json"), "r", encoding="utf-8") as fh:
            mf = json.load(fh)
        if fm.get("version") and str(mf.get("version", "")) != fm.get("version"):
            bad.append("version 不一致 manifest=%s skill=%s" % (mf.get("version"), fm.get("version")))
        if mf.get("id") and mf.get("id") != name:
            bad.append("manifest.id != name")
    except Exception as exc:  # noqa: BLE001
        bad.append("manifest.json: %r" % (exc,))

    # SKILL.md 正文（代码块外）的相对 markdown 链接必须存在
    fenced = False
    n_links = 0
    prose_lines = []
    for i, line in enumerate(sk.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        prose_lines.append(line)
        for mm in re.finditer(r"\[[^\]\n]+\]\(([^)\n]+)\)", line):
            target = mm.group(1).strip().strip("<>").split("#", 1)[0].split("?", 1)[0].strip()
            if not target or re.match(r"^(?:[a-z][a-z0-9+.-]*://|mailto:|//)", target, re.I):
                continue
            n_links += 1
            if not os.path.exists(os.path.normpath(os.path.join(root, target))):
                bad.append("SKILL.md L%d 链接不存在: %s" % (i, target))

    prose = "\n".join(prose_lines)
    for word in ("TODO", "FIXME", "本次工作区", "待补充"):
        if word in prose:
            bad.append("SKILL.md 正文含占位/过期词: %s" % word)

    ev_path = os.path.join(root, "evals", "evals.json")
    if not os.path.isfile(ev_path):
        bad.append("缺 evals/evals.json")
    else:
        try:
            with open(ev_path, "r", encoding="utf-8") as fh:
                ev = json.load(fh)
            cases = ev.get("evals") or []
            if ev.get("skill_name") != name:
                bad.append("evals.skill_name 不一致")
            need = {"trigger-positive", "trigger-negative", "capability", "boundary", "degraded"}
            got = {c.get("type") for c in cases if isinstance(c, dict)}
            if len(cases) < 6:
                bad.append("evals 少于 6 条(%d)" % len(cases))
            miss = need - got
            if miss:
                bad.append("evals 缺类型: " + ",".join(sorted(miss)))
        except Exception as exc:  # noqa: BLE001
            bad.append("evals.json: %r" % (exc,))

    if bad:
        return False, "; ".join(bad)[:280]
    return True, "links=%d OK · desc=%d · version=%s · evals 覆盖 5 类" % (n_links, len(desc), fm.get("version") or "-")


def main():
    fast = "--fast" in sys.argv
    json_mode = "--json" in sys.argv     # 机器可读：只打一行 SELFCHECK_JSON {...}
    t0 = time.time()
    steps = []

    def rec(name, ok, info=""):
        steps.append({"name": name, "ok": bool(ok), "info": str(info)[:300]})
        if not json_mode:
            print(("[PASS] " if ok else "[FAIL] ") + name + ((" · " + str(info)[:200]) if info else ""), flush=True)

    # 1) compile
    try:
        py_files = []
        for root, dirs, files in os.walk(HERE):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if f.endswith(".py"):
                    py_files.append(os.path.join(root, f))
        skill_root = os.path.dirname(HERE)
        tests_dir = os.path.join(skill_root, "tests")
        if os.path.isdir(tests_dir):
            for f in os.listdir(tests_dir):
                if f.endswith(".py"):
                    py_files.append(os.path.join(tests_dir, f))
        bad = []
        for p in py_files:
            try:
                with open(p, "rb") as _cf:
                    compile(_cf.read(), p, "exec")
            except Exception as exc:  # noqa: BLE001
                bad.append("%s: %r" % (os.path.basename(p), exc))
        dv_ok, dv_info = _doc_version_info()
        msg1 = "; ".join(bad)
        if dv_info:
            msg1 = (msg1 + " | " + dv_info) if msg1 else dv_info
        rec("1/9 compile（%d 个文件）+ 文档版本一致" % len(py_files), (not bad) and dv_ok, msg1)
    except Exception as exc:  # noqa: BLE001
        rec("1/9 compile + 文档版本", False, repr(exc))

    # 2) check
    rc, out = _run([PY, os.path.join(HERE, "blender_env.py"), "check"], timeout=300)
    rec("2/9 blender_env check → READY", rc == 0 and "RESULT: READY" in out, out.strip().splitlines()[-1] if out.strip() else "")

    # 3) selftest
    rc, out = _run([PY, os.path.join(HERE, "blender_env.py"), "selftest"], timeout=120)
    rec("3/9 selftest", rc == 0, out.strip().splitlines()[-1] if out.strip() else "")

    # 4) token negative
    try:
        bad0 = _raw_ping({"type": "ping", "params": {}})
        bad1 = _raw_ping({"type": "ping", "params": {}, "token": "definitely-wrong-token"})
        ok = (bad0.get("status") == "error" and "unauthorized" in str(bad0.get("message", "")).lower()
              and bad1.get("status") == "error" and "unauthorized" in str(bad1.get("message", "")).lower())
        rec("4/9 token 负向（无 token / 错 token 必须被拒）", ok, str(bad0.get("message", ""))[:80])
    except Exception as exc:  # noqa: BLE001
        rec("4/9 token 负向", False, repr(exc))

    # 5) smoke_test
    rc, out = _run([PY, os.path.join(HERE, "smoke_test.py")], timeout=300)
    rec("5/9 smoke_test → SMOKE_OK", rc == 0 and "SMOKE_OK" in out, (out.strip().splitlines() or [""])[-1])

    # 6) status page
    try:
        import urllib.request
        import status_page
        ok, url, started = status_page.ensure_detached()
        info = {}
        try:
            with urllib.request.urlopen(url + "api/ping", timeout=3) as r:
                info = json.loads(r.read().decode("utf-8", errors="replace"))
        except Exception:  # noqa: BLE001
            pass
        with urllib.request.urlopen(url + "api/status", timeout=30) as r:
            st = json.loads(r.read().decode("utf-8", errors="replace"))
        ok2 = info.get("version") == status_page.STATUS_VERSION and st.get("ready") is True
        rec("6/9 状态页（ensure 版本一致 + ready）", ok and ok2,
            "ver=%s ready=%s started=%s" % (info.get("version"), st.get("ready"), started))
    except Exception as exc:  # noqa: BLE001
        rec("6/9 状态页", False, repr(exc))

    # 7) run_build mini
    if fast:
        rec("7/9 run_build 小场景（--fast 跳过）", True, "skipped")
    else:
        tmp = tempfile.mkdtemp(prefix="b3d_selfchk_")
        try:
            script = os.path.join(tmp, "build_selfchk.py")
            out_dir = os.path.join(tmp, "out")
            with open(script, "w", encoding="utf-8") as fh:
                fh.write(
                    "import sys, importlib\n"
                    "sys.path.insert(0, r\"%s\")\n"
                    "import b3d_lib as B\n"
                    "importlib.reload(B)\n"
                    "B.reset()\n"
                    "P = B.preset_materials()\n"
                    "B.progress(1, 2, \"base\")\n"
                    "B.box(\"SelfChkBase\", (0, 0, 0.25), (1.3, 1.3, 0.5), P[\"green\"], bevel=0.05)\n"
                    "B.progress(2, 2, \"top\")\n"
                    "B.apply_spec({\"materials\": {\"c1\": {\"color\": \"#e8b04a\"}}, \"parts\": ["
                    "{\"type\": \"sphere\", \"name\": \"SelfChkTop\", \"center\": [0, 0, 0.72], \"scale\": 0.26, \"mat\": \"c1\"},"
                    "{\"type\": \"loft\", \"name\": \"SelfChkLoft\", \"rings\": [[[0.5,0,0.52],[0,0.5,0.52],[-0.5,0,0.52],[0,-0.5,0.52]],[[0.25,0,0.62],[0,0.25,0.62],[-0.25,0,0.62],[0,-0.25,0.62]]], \"mat\": \"c1\", \"cap_top\": True}]})\n"
                    "B.text(\"SelfChkTxt\", \"Hi中\", (0, -0.66, 0.1), size=0.16, mat=P[\"white\"])\n"
                    "B.studio_lights((0, 0, 0.5), scale=0.9)\n"
                    "B.frame_scene()\n"
                    "B.finish(\"selfchk\", r\"%s\", res=(480, 480), samples=24)\n"
                    "import b3d_detail as D\n"
                    "rr = D.compare_reference(ref=r\"%s\\selfchk_preview.png\", objects=[\"SelfChkBase\", \"SelfChkTop\", \"SelfChkLoft\", \"SelfChkTxt\"], out_dir=r\"%s\", tag=\"selfchk\")\n"
                    "print(\"COMPARE_RESULT\", rr.get(\"pass\"), rr.get(\"iou\"), rr.get(\"aspect_delta\"))\n"
                    % (HERE, out_dir, out_dir, out_dir))
            rc, out = _run([PY, os.path.join(HERE, "run_build.py"), script, "--name", "selfchk",
                            "--out-dir", out_dir, "--timeout", "180", "--owner", "selfcheck"], timeout=360)
            ok = (rc == 0 and "BUILD_SUMMARY" in out and "CHECK_REPORT" in out and "GLB_CHECK" in out
                  and '"reference_compare"' in out and "COMPARE_RESULT" in out)
            # 注：这里只回归「compare_reference 能跑通并回值」；自渲染 EEVEE 预览 vs Workbench 剪影阈值不同，
            #      self 比对 iou 常在 0.6–0.9，不要求 pass=True（真实参考图评审才看 pass）。
            summ = ""
            for ln in out.splitlines():
                if ln.startswith("BUILD_SUMMARY"):
                    try:
                        s = json.loads(ln.split("BUILD_SUMMARY", 1)[1].strip())
                        summ = "objects=%s views=%s ver=%s" % (s.get("objects"), len(s.get("views") or []), s.get("version"))
                    except Exception:  # noqa: BLE001
                        pass
            for ln in out.splitlines():
                if ln.startswith("GLB_CHECK"):
                    try:
                        g = json.loads(ln.split("GLB_CHECK", 1)[1].strip())
                        summ += " glb_ok=%s meshes=%s" % (g.get("ok"), g.get("meshes"))
                    except Exception:  # noqa: BLE001
                        pass
            for ln in out.splitlines():
                if ln.startswith("COMPARE_RESULT"):
                    summ += " " + " ".join(str(x) for x in ln.split()[1:4])
            rec("7/9 run_build 小场景（BUILD_SUMMARY + CHECK_REPORT + GLB_CHECK + compare_reference）", ok, summ or out[-200:])
        except Exception as exc:  # noqa: BLE001
            rec("7/9 run_build 小场景", False, repr(exc))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # 8) unit tests
    runner = os.path.join(os.path.dirname(HERE), "tests", "run_tests.py")
    if os.path.isfile(runner):
        rc, out = _run([PY, runner], timeout=180)
        rec("8/9 tests/run_tests.py", rc == 0, (out.strip().splitlines() or [""])[-1])
    else:
        rec("8/9 tests/run_tests.py", False, "tests/run_tests.py missing")

    # 9) doc lint
    try:
        dl_ok, dl_info = _doc_lint()
        rec("9/9 文档 lint（SKILL 链接 / description / version / evals 覆盖）", dl_ok, dl_info)
    except Exception as exc:  # noqa: BLE001
        rec("9/9 文档 lint", False, repr(exc))

    n_ok = sum(1 for s in steps if s["ok"])
    summary = {"ok": n_ok == len(steps), "passed": n_ok, "total": len(steps), "sec": round(time.time() - t0, 1),
               "failed": [s["name"] for s in steps if not s["ok"]]}
    if json_mode:
        print("SELFCHECK_JSON " + json.dumps({"summary": summary, "steps": steps}, ensure_ascii=False))
    else:
        print(("SELFCHECK_OK " if summary["ok"] else "SELFCHECK_FAIL ") + json.dumps(summary, ensure_ascii=False))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
