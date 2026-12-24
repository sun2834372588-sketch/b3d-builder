#!/usr/bin/env python3
"""run_build.py — 一步到位跑 build 脚本：自动状态页 + 自动恢复 + 自动质检

用法：
    python run_build.py build_xmas_cake.py --name xmas_cake --out-dir "C:\\...\\xmas-cake-demo"
    python run_build.py build_x.py --timeout 420 --no-check

做的事（按顺序）：
  1) ensure 状态页服务：没开就自动 `status_page.py serve --detach`
  2) 状态页：--new --stage 3 running「正在执行文件」（含 --detail / --name / --out-dir）
  3) execute_code 把 build 脚本送进 Blender
       - 断线/超时 → 自动拉起 Blender 一次或等 2s → 重试一次（错误自恢复）
  4) 回执里抓 `BUILD_SUMMARY` 行 → 打印（同 blender_rpc --summary）
  5) 老脚本没写状态（仍停在 stage 3）→ 自动补 stage 6 done
  6) 找 <out_dir>/<name>_preview.png → check_render.py 质检 → 打印 CHECK_REPORT 行
退出码：0 成功；1 Blender 侧/网络失败。
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_env  # noqa: E402
import blender_rpc  # noqa: E402
import status_page  # noqa: E402


def ensure_page():
    try:
        ok, url, started = status_page.ensure_detached()
        return ok, url, started
    except Exception:  # noqa: BLE001
        return False, "", False


def run(script, name=None, out_dir=None, timeout=420.0, no_status=False, no_check=False,
        owner=None, views="three"):
    with open(script, "r", encoding="utf-8-sig") as fh:
        code = fh.read()
    name = name or os.path.splitext(os.path.basename(script))[0]
    if name.startswith("build_"):
        name = name[len("build_"):]
    owner = owner or os.getenv("B3D_TASK_OWNER") or os.path.basename(os.getcwd())
    # 强制赋值（不是 setdefault）：命令行参数优先于环境里的残留值
    vv = "0" if (not views or str(views).lower() in ("none", "0", "off")) else str(views)
    code = "import os as _os\n_os.environ['B3D_VIEWS'] = %r\n" % vv + code

    page_ok, url, started = ensure_page()
    if not no_status:
        status_page.api_set(new=True, stage=3, state="running", label="正在执行文件", name=name,
                            detail="blender_rpc execute_code --code-file %s" % os.path.basename(script),
                            log="run %s" % os.path.basename(script), outDir=out_dir or "", sub=None, owner=owner)

    reply, err = None, None
    for attempt in (1, 2):
        try:
            reply = blender_rpc.send("execute_code", {"code": code}, timeout=timeout)
            if reply.get("status") == "success":
                err = None
                break
            err = str(reply.get("message"))[:600]
            break  # Blender 端异常 → 重试无意义
        except (OSError, TimeoutError) as exc:
            err = "%s: %s" % (type(exc).__name__, exc)
            if attempt == 1:
                # 错误自恢复：离线 → 拉起 Blender；在线但超时 → 等 2s
                try:
                    if not blender_env.ping_server(timeout=1):
                        exe = blender_env.find_blender()
                        if exe:
                            blender_env._launch(exe, 60)
                    else:
                        time.sleep(2.0)
                except Exception as exc2:  # noqa: BLE001
                    err += " | recover failed: %r" % (exc2,)
                continue

    if err is not None or reply is None or reply.get("status") != "success":
        msg = (err or "unknown error")[-800:]
        print("RUN_FAILED " + json.dumps({"error": msg, "page": page_ok, "url": url}, ensure_ascii=False))
        if not no_status:
            status_page.api_set(state="error", label="执行出错", detail=msg[-160:], log="⚠️ " + msg[:120], sub=None)
        return 1

    res = reply.get("result")
    text = ""
    if isinstance(res, dict):
        text = str(res.get("result") or "")
    elif isinstance(res, str):
        text = res
    summary_line = ""
    for ln in text.splitlines():
        if "BUILD_SUMMARY" in ln:
            summary_line = ln.strip()
    print(summary_line or ("EXEC_OK " + text.strip()[-300:]))
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("COMPARE_RESULT") or s.startswith("DETAIL "):
            print(s[:800])

    # 老脚本没写状态（还停在 stage 3 running）→ 补一次 done
    try:
        cur = status_page.read_task()
        if (not no_status) and cur.get("state") == "running":
            summ = None
            if summary_line:
                try:
                    summ = json.loads(summary_line.split("BUILD_SUMMARY", 1)[1].strip())
                except Exception:  # noqa: BLE001
                    summ = None
            status_page.api_set(stage=6, state="done", label="交付 · 完成", detail="预览图 + 文件清单 + 说明",
                                log="✅ 执行完成", summary=summ, sub=None)
    except Exception:  # noqa: BLE001
        pass

    # 自动质检
    if not no_check:
        cands = []
        for d in (out_dir, status_page.read_task().get("outDir")):
            if d:
                cands.append(os.path.join(d, name + "_preview.png"))
        for c in cands:
            if os.path.isfile(c):
                try:
                    rc = subprocess.run([sys.executable, os.path.join(HERE, "check_render.py"), c],
                                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
                    for ln in (rc.stdout or "").splitlines():
                        if ln.startswith("CHECK_REPORT"):
                            print(ln)
                except Exception as exc:  # noqa: BLE001
                    print("CHECK_REPORT " + json.dumps({"error": repr(exc)}, ensure_ascii=False))
                break
        # GLB 头粗验（magic / version / length / mesh 数）
        g = os.path.join(out_dir, name + ".glb") if out_dir else None
        if g and os.path.isfile(g):
            try:
                rc = subprocess.run([sys.executable, os.path.join(HERE, "glb_check.py"), g],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
                for ln in (rc.stdout or "").splitlines():
                    if ln.startswith("GLB_CHECK"):
                        print(ln)
            except Exception as exc:  # noqa: BLE001
                print("GLB_CHECK " + json.dumps({"ok": False, "error": repr(exc)}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="run a build_*.py in Blender (status page + auto recover + render check)")
    ap.add_argument("script")
    ap.add_argument("--name", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--timeout", type=float, default=420.0)
    ap.add_argument("--no-status", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--owner", default=None, help="会话/任务 owner（默认 env B3D_TASK_OWNER 或当前目录名）")
    ap.add_argument("--views", default="three", help='多视角: three（默认）| none')
    a = ap.parse_args()
    return run(a.script, a.name, a.out_dir, a.timeout, a.no_status, a.no_check, owner=a.owner, views=a.views)


if __name__ == "__main__":
    sys.exit(main())
