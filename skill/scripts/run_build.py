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
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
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
        owner=None, views="three", from_blend=None, variant=None, ref=None):
    with open(script, "r", encoding="utf-8-sig") as fh:
        code = fh.read()
    name = name or os.path.splitext(os.path.basename(script))[0]
    if name.startswith("build_"):
        name = name[len("build_"):]
    owner = owner or os.getenv("B3D_TASK_OWNER") or os.path.basename(os.getcwd())
    # 强制赋值（不是 setdefault）：命令行参数优先于环境里的残留值
    vv = "0" if (not views or str(views).lower() in ("none", "0", "off")) else str(views)
    pre = ["import os as _os", "_os.environ['B3D_VIEWS'] = %r" % vv,
           "_os.environ['B3D_SCRIPTS_DIR'] = %r" % HERE,
           "import sys as _sys", "if %r not in _sys.path: _sys.path.insert(0, %r)" % (HERE, HERE)]
    if out_dir:
        pre.append("_os.environ['B3D_OUT_DIR'] = %r" % os.path.abspath(out_dir))
    pre.append("_os.environ['B3D_NAME'] = %r" % name)
    if variant:
        pre.append("_os.environ['B3D_VARIANT'] = %r" % variant)
    if from_blend:
        # 增量修改：先把已有 .blend 载入当前场景（脚本里不要再 B.reset()）
        pre += ["import importlib as _il", "import b3d_lib as _B", "_il.reload(_B)",
                "_B.open_blend(%r)" % os.path.abspath(from_blend)]
    code = "\n".join(pre) + "\n" + code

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

    # 参考图对照：并排拼图 + 主色比对（--ref）
    if ref and out_dir:
        prev = os.path.join(out_dir, name + "_preview.png")
        if os.path.isfile(prev) and os.path.isfile(ref):
            pair_out = os.path.join(out_dir, name + "_review_pair.png")
            try:
                rc = subprocess.run([sys.executable, os.path.join(HERE, "review_pair.py"), ref, prev, pair_out],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
                if os.path.isfile(pair_out):
                    print("REVIEW_PAIR " + json.dumps({"out": pair_out, "bytes": os.path.getsize(pair_out)}, ensure_ascii=False))
            except Exception as exc:  # noqa: BLE001
                print("REVIEW_PAIR " + json.dumps({"error": repr(exc)}, ensure_ascii=False))
            try:
                rc = subprocess.run([sys.executable, os.path.join(HERE, "color_compare.py"), ref, prev],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
                for ln in (rc.stdout or "").splitlines():
                    if ln.startswith("COLOR_COMPARE"):
                        print(ln[:1200])
            except Exception as exc:  # noqa: BLE001
                print("COLOR_COMPARE " + json.dumps({"ok": False, "error": repr(exc)}, ensure_ascii=False))
    return 0


def _resolve(a, ap):
    """返回 (script_path, default_name)：--template 时用技能内置 templates/<name>/build.py"""
    if a.template:
        script = os.path.join(os.path.dirname(HERE), "templates", a.template, "build.py")
        if not os.path.isfile(script):
            print("RUN_FAILED " + json.dumps({"error": "template not found: %s" % a.template}, ensure_ascii=False))
            return None, None
        return script, (a.name or a.template)
    if not a.script:
        ap.error("需要给出 build 脚本路径，或 --template <模板名>")
    return a.script, a.name


def main():
    ap = argparse.ArgumentParser(description="run a build_*.py in Blender (status page + auto recover + render check)")
    ap.add_argument("script", nargs="?", default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--timeout", type=float, default=420.0)
    ap.add_argument("--no-status", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--owner", default=None, help="会话/任务 owner（默认 env B3D_TASK_OWNER 或当前目录名）")
    ap.add_argument("--views", default="three", help='多视角: three（默认）| none')
    ap.add_argument("--template", default=None, help="内置模板名：cake-diorama / gift-stack（用 templates/<名>/build.py）")
    ap.add_argument("--from-blend", default=None, help="增量修改：先载入该 .blend 再执行脚本（脚本里不要 B.reset()）")
    ap.add_argument("--variants", default=None, help="批量变体：逗号分隔的取值（注入 B3D_VARIANT，逐个输出到 <out_dir>/<v>/ 并拼 contact sheet）")
    ap.add_argument("--ref", default=None, help="参考图：生成并排拼图 + 主色比对")
    a = ap.parse_args()
    script, name = _resolve(a, ap)
    if script is None:
        return 1

    if a.variants:
        vals = [v.strip() for v in a.variants.split(",") if v.strip()]
        base = name
        if base.startswith("build_"):
            base = base[len("build_"):]
        out_dir = a.out_dir or os.path.join(os.getcwd(), base)
        rcs, prevs = [], []
        for v in vals:
            sub = os.path.join(out_dir, v)
            rcs.append(run(script, "%s_%s" % (base, v), sub, a.timeout, a.no_status, a.no_check,
                           owner=a.owner, views=a.views, from_blend=a.from_blend, variant=v, ref=a.ref))
            p = os.path.join(sub, "%s_%s_preview.png" % (base, v))
            if os.path.isfile(p):
                prevs.append(p)
        sheet = os.path.join(out_dir, base + "_sheet.png")
        if prevs:
            try:
                import contact_sheet
                w, h, n, cols, rows = contact_sheet.build_sheet(prevs, sheet, cols=(2 if len(prevs) <= 4 else 3), cell_h=520, badge=True)
                print("CONTACT_SHEET " + json.dumps({"out": sheet, "w": w, "h": h, "n": n, "cols": cols, "rows": rows,
                                                     "badge": True, "order": vals}, ensure_ascii=False))
            except Exception as exc:  # noqa: BLE001
                print("CONTACT_SHEET " + json.dumps({"ok": False, "error": repr(exc)}, ensure_ascii=False))
        ok = sum(1 for r in rcs if r == 0)
        print("VARIANTS_DONE " + json.dumps({"base": base, "variants": vals, "ok": ok, "total": len(vals),
                                             "sheet": sheet if os.path.isfile(sheet) else None}, ensure_ascii=False))
        return 0 if ok == len(vals) else 1

    return run(script, name, a.out_dir, a.timeout, a.no_status, a.no_check, owner=a.owner, views=a.views,
               from_blend=a.from_blend, ref=a.ref)


if __name__ == "__main__":
    sys.exit(main())
