"""Preflight, guided first-time setup, launcher and connectivity test for blender-3d-builder.

Commands
--------
python blender_env.py setup [--yes]
    首次部署向导（按顺序）:
      1) Python 版本
      2) 找到 Blender（缺失时：Windows 可 winget 自动装，或给出官网下载指引）
      3) 自研 b3d_bridge 插件（默认本地安装 scripts/b3d_bridge.py 并启用、禁用旧 blender_mcp，不联网；
          旧 blender_mcp 只作兼容回退：缺失时才提示联网下载官方 addon.py）
      4) 启动 Blender GUI 并等本地服务就绪
      5) 连通性测试（ping + 一次 execute_code 往返）
    交互式逐步确认；带 --yes 则无人值守走默认选项。

python blender_env.py check [--json]
    日常自检：Python -> Blender -> b3d_bridge 插件（旧 blender_mcp 回退）-> 本地服务在线。全 PASS 返回 0。

python blender_env.py selftest
    连通性测试：ping + 一次 execute_code 往返（打印 Blender 版本/场景/对象数）。

python blender_env.py launch [--wait 90] [--exe PATH]
    只启动 Blender GUI 并等本地服务就绪。

环境变量：BLENDER_EXE / BLENDER_HOST / BLENDER_PORT / BLENDER_MCP_ADDON_URL
只依赖 Python 3.8+ 标准库与 Blender 本体，不需要 pip 安装任何第三方包。
"""
import argparse
import glob
import json
import os
import platform
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_rpc  # noqa: E402  (same folder)

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
ADDON_URL = os.getenv(
    "BLENDER_MCP_ADDON_URL",
    "https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/addon.py",
)
BRIDGE_ADDON = "b3d_bridge"
LEGACY_ADDON = "blender_mcp"
BRIDGE_LOCAL = os.path.join(HERE, "b3d_bridge.py")


# --------------------------------------------------------------------------- discovery
def find_blender():
    """Return the Blender executable path or None. Order: env -> PATH -> common install dirs."""
    env_exe = os.getenv("BLENDER_EXE", "").strip('"')
    if env_exe and os.path.isfile(env_exe):
        return env_exe
    found = shutil.which("blender")
    if found:
        return found
    candidates = []
    if IS_WIN:
        for base in (r"C:\Program Files\Blender Foundation", r"C:\Program Files (x86)\Blender Foundation"):
            candidates += glob.glob(os.path.join(base, "Blender *", "blender.exe"))
        local = os.getenv("LOCALAPPDATA", "")
        if local:
            candidates += glob.glob(os.path.join(local, "Programs", "Blender Foundation", "Blender *", "blender.exe"))
    elif IS_MAC:
        candidates += ["/Applications/Blender.app/Contents/MacOS/Blender"]
    else:
        candidates += glob.glob("/opt/blender*/blender") + ["/usr/bin/blender", "/snap/bin/blender"]
    candidates = [c for c in candidates if os.path.isfile(c)]
    if not candidates:
        return None

    def version_key(path):
        digits = [int(p) for p in os.path.dirname(path).replace("Blender", " ").replace(".", " ").split() if p.isdigit()]
        return digits or [0]

    candidates.sort(key=version_key, reverse=True)
    return candidates[0]


def blender_version(exe):
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        first = (out.stdout or out.stderr or "").strip().splitlines()
        return first[0].strip() if first else ""
    except Exception as exc:  # noqa: BLE001
        return "error: %r" % (exc,)


def addon_probe(exe):
    """Headless 一次探测（仅一次 blender -b）：b3d_bridge 优先、旧 blender_mcp 回退 + 已装 b3d_bridge 的路径。
    返回 {"state": ok|missing|error, "detail": str, "path": str, "loaded": bool}"""
    code = (
        "import addon_utils, importlib.util, json\n"
        "spec = importlib.util.find_spec('b3d_bridge')\n"
        "print('B3D_ADDON_CHECK ' + json.dumps({"
        "'b3d_bridge': list(addon_utils.check('b3d_bridge')), "
        "'blender_mcp': list(addon_utils.check('blender_mcp')), "
        "'path': (getattr(spec, 'origin', '') or '') if spec else ''}))\n"
    )
    try:
        out = subprocess.run([exe, "-b", "--python-expr", code], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except Exception as exc:  # noqa: BLE001
        return {"state": "error", "detail": repr(exc), "path": "", "loaded": False}
    for line in (out.stdout or "").splitlines():
        if "B3D_ADDON_CHECK" in line:
            try:
                data = json.loads(line.split("B3D_ADDON_CHECK", 1)[1].strip())
            except ValueError:
                data = {}
            path = data.get("path") or ""
            for name in ("b3d_bridge", "blender_mcp"):
                values = data.get(name) or []
                if values and all(values):
                    detail = "b3d_bridge installed & enabled" if name == "b3d_bridge" \
                        else "legacy blender_mcp installed & enabled (fallback)"
                    return {"state": "ok", "detail": detail, "path": path if name == "b3d_bridge" else "",
                            "loaded": name == "b3d_bridge"}
            for name in ("b3d_bridge", "blender_mcp"):
                values = data.get(name) or []
                if values and any(values):
                    return {"state": "missing", "detail": "%s installed but not enabled" % name, "path": path, "loaded": False}
            return {"state": "missing", "detail": "not installed in this Blender (b3d_bridge / blender_mcp both absent)",
                    "path": path, "loaded": False}
    return {"state": "error", "detail": (out.stdout or out.stderr or "no output")[-300:], "path": "", "loaded": False}


def addon_status(exe):
    """Headless check: b3d_bridge preferred, legacy blender_mcp as fallback. Returns (state, detail)."""
    p = addon_probe(exe)
    return p["state"], p["detail"]

def ping_server(timeout=3):
    try:
        reply = blender_rpc.send("ping", timeout=timeout, connect_timeout=2)
        return bool(reply.get("status") == "success" and reply.get("result", {}).get("pong"))
    except OSError:
        return False


# --------------------------------------------------------------------------- first-run state
STATE_DIR = os.path.join(os.path.expanduser("~"), ".blender-3d-builder")
STATE_FILE = os.path.join(STATE_DIR, "state.json")


def read_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def write_state(info):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as fh:
            json.dump(info, fh, ensure_ascii=False, indent=2)
        return True
    except Exception as exc:  # noqa: BLE001
        print("  (state write skipped: %r)" % (exc,))
        return False


def cmd_state(reset=False):
    """Tell whether this skill has ever completed its first-run deployment on this machine."""
    if reset:
        try:
            os.remove(STATE_FILE)
        except OSError:
            pass
        print("STATE_RESET ok -> FIRST_RUN: yes")
        return 0
    st = read_state()
    if st.get("deployed"):
        print("FIRST_RUN: no  (首次部署已完成于 %s · Blender %s) -> 直接进入正常建模，不再重复首次部署"
              % (st.get("deployed_at", "?"), st.get("blender", "?")))
    else:
        print("FIRST_RUN: yes (本机尚无首次部署记录) -> 先跑首次部署 + 连通性测试")
    return 0


# --------------------------------------------------------------------------- check
def cmd_check(as_json=False):
    report = {"python": {}, "blender": {}, "addon": {}, "server": {}, "ok": False}
    hints = []

    py_ok = sys.version_info >= (3, 8)
    report["python"] = {"version": platform.python_version(), "ok": py_ok}

    exe = find_blender()
    if exe:
        ver = blender_version(exe)
        report["blender"] = {"exe": exe, "version": ver, "ok": ver.startswith("Blender")}
    else:
        report["blender"] = {"exe": None, "version": "", "ok": False}
        hints.append("未找到 Blender：运行 `python scripts/blender_env.py setup` 按向导安装（或到 blender.org 下载安装后设 BLENDER_EXE）。")

    if report["blender"]["ok"]:
        state, detail = addon_status(exe)
        report["addon"] = {"state": state, "detail": detail, "ok": state == "ok"}
        if state != "ok":
            hints.append("b3d_bridge 插件未就绪：运行 `python scripts/blender_env.py setup` 本地安装 scripts/b3d_bridge.py 并启用（旧 blender_mcp 作为兼容回退）。"
                         "装好后重启 Blender。")
    else:
        report["addon"] = {"state": "skipped", "detail": "no blender", "ok": False}

    online = ping_server()
    report["server"] = {"host": blender_rpc.HOST, "port": blender_rpc.PORT, "online": online}
    if not online:
        hints.append("本地服务未响应：运行 `python scripts/blender_env.py launch --wait 90` 启动 Blender GUI 并等待服务就绪"
                     "（插件只在 GUI 模式开服务；若手动点过 Stop，请在 3D 视图侧栏 B3D Bridge 面板点 Start）。")

    report["ok"] = all([report["python"]["ok"], report["blender"]["ok"], report["addon"]["ok"], online])
    report["hints"] = hints

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        mark = lambda ok: "PASS" if ok else "TODO"
        print("[%s] Python %s (>=3.8)" % (mark(py_ok), report["python"]["version"]))
        print("[%s] Blender: %s %s" % (mark(report["blender"]["ok"]), report["blender"]["version"] or "(未找到)", exe or ""))
        print("[%s] Blender addon (b3d_bridge): %s" % (mark(report["addon"]["ok"]), report["addon"]["detail"]))
        print("[%s] socket service %s:%s online=%s" % (mark(online), blender_rpc.HOST, blender_rpc.PORT, online))
        for h in hints:
            print("  -> " + h)
        print("RESULT: " + ("READY" if report["ok"] else "NOT READY"))
    return 0 if report["ok"] else 1


# --------------------------------------------------------------------------- launch
def _launch(exe, wait=90):
    """Start Blender GUI detached and wait for the socket server. Returns (ok, waited_seconds)."""
    start = time.time()
    if ping_server(timeout=2):
        return True, 0.0
    kwargs = {}
    if IS_WIN:
        kwargs["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)
    while time.time() - start < wait:
        if ping_server(timeout=2):
            return True, round(time.time() - start, 1)
        time.sleep(1)
    return False, round(time.time() - start, 1)


def cmd_launch(wait=90, exe=None):
    exe = exe or find_blender()
    if not exe or not os.path.isfile(exe):
        print(json.dumps({"status": "error", "message": "Blender executable not found; set BLENDER_EXE"}, ensure_ascii=False))
        return 1
    if ping_server(timeout=2):
        print(json.dumps({"status": "success", "message": "server already online"}, ensure_ascii=False))
        return 0
    ok, waited = _launch(exe, wait)
    if ok:
        print(json.dumps({"status": "success", "exe": exe, "waitedSeconds": waited}, ensure_ascii=False))
        return 0
    print(json.dumps({"status": "error", "exe": exe, "message": "server not reachable within %ss" % wait}, ensure_ascii=False))
    return 2


# --------------------------------------------------------------------------- selftest
def cmd_selftest():
    """Connectivity round-trip: ping + one execute_code call."""
    if not ping_server(timeout=3):
        print("[TODO] 连通性测试：本地服务未响应。先运行 `python scripts/blender_env.py launch --wait 90`。")
        return 1
    code = (
        "import bpy, json\n"
        "print('B3D_SELFTEST ' + json.dumps({'blender': bpy.app.version_string, "
        "'scene': bpy.context.scene.name, 'objects': len(bpy.context.scene.objects), 'file': bpy.data.filepath}))\n"
    )
    try:
        reply = blender_rpc.send("execute_code", {"code": code}, timeout=30)
    except Exception as exc:  # noqa: BLE001
        print("[FAIL] 连通性测试：发送命令失败 %r" % (exc,))
        return 1
    if reply.get("status") != "success":
        print("[FAIL] 连通性测试：Blender 返回错误 %s" % str(reply.get("message"))[:300])
        return 1
    out = str(reply.get("result", {}).get("result", ""))
    for line in out.splitlines():
        if "B3D_SELFTEST" in line:
            try:
                info = json.loads(line.split("B3D_SELFTEST", 1)[1].strip())
            except ValueError:
                break
            print("[PASS] 连通性测试：Blender %s · 场景 '%s' · 对象 %d" % (info.get("blender"), info.get("scene"), info.get("objects", 0)))
            st = read_state()
            first = not st.get("deployed") or not st.get("deployed_at")
            if first:
                st["deployed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")   # 只在首次部署时记时间
            st.update({
                "deployed": True,
                "blender": info.get("blender"),
                "scene": info.get("scene"),
            })
            write_state(st)
            return 0
    print("[FAIL] 连通性测试：没有拿到预期回执：%s" % out[:200])
    return 1


# --------------------------------------------------------------------------- addon install helpers
MIRRORS = [
    ("jsdelivr", "https://cdn.jsdelivr.net/gh/ahujasid/mcp-for-blender@main/addon.py", "raw"),
    ("raw.githubusercontent", "https://raw.githubusercontent.com/ahujasid/mcp-for-blender/main/addon.py", "raw"),
    ("api.github", "https://api.github.com/repos/ahujasid/mcp-for-blender/contents/addon.py", "api"),
]


def _fetch_bytes(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "blender-3d-builder-setup/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _download_addon(dest_path):
    """Download the official addon.py. Tries env override first, then mirrors (raw/CDN/API)."""
    import base64

    custom = os.getenv("BLENDER_MCP_ADDON_URL", "").strip()
    sources = [("custom", custom, "raw")] if custom else MIRRORS
    errors = []
    for name, url, kind in sources:
        try:
            data = _fetch_bytes(url)
            if kind == "api":
                payload = json.loads(data.decode("utf-8"))
                if payload.get("encoding") != "base64" or "content" not in payload:
                    raise RuntimeError("GitHub API 响应缺少 content")
                data = base64.b64decode(payload["content"])
            if len(data) < 100000 or b"import bpy" not in data[:60000]:
                raise RuntimeError("内容不像 Blender addon.py（%d bytes）" % len(data))
            with open(dest_path, "wb") as fh:
                fh.write(data)
            print("  下载来源: %s（%d bytes）" % (name, len(data)))
            return len(data)
        except Exception as exc:  # noqa: BLE001
            errors.append("%s: %r" % (name, exc))
            print("  下载来源 %s 失败：%s" % (name, repr(exc)[:140]))
    raise RuntimeError("所有下载来源均失败 -> " + " | ".join(errors)[:400])


def _install_addon_from_file(exe, addon_py_path):
    """Install a single-file addon as module 'blender_mcp' and enable it (headless Blender)."""
    code = (
        "import bpy, addon_utils, json\n"
        "res = {}\n"
        "try:\n"
        "    res['install'] = list(bpy.ops.preferences.addon_install(filepath=%r, overwrite=True))\n"
        "except Exception as e:\n"
        "    res['install_error'] = repr(e)\n"
        "try:\n"
        "    res['enable'] = list(bpy.ops.preferences.addon_enable(module='blender_mcp'))\n"
        "except Exception as e:\n"
        "    res['enable_error'] = repr(e)\n"
        "try:\n"
        "    bpy.ops.wm.save_userpref()\n"
        "except Exception as e:\n"
        "    res['savepref_error'] = repr(e)\n"
        "res['check'] = list(addon_utils.check('blender_mcp'))\n"
        "print('ADDON_INSTALL_RESULT ' + json.dumps(res))\n"
    ) % addon_py_path
    out = subprocess.run([exe, "-b", "--python-expr", code], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    for line in (out.stdout or "").splitlines():
        if "ADDON_INSTALL_RESULT" in line:
            try:
                return json.loads(line.split("ADDON_INSTALL_RESULT", 1)[1].strip())
            except ValueError:
                pass
    return {"raw_tail": ((out.stdout or "") + (out.stderr or ""))[-400:]}


def _install_bridge_from_file(exe, addon_py_path):
    """Install the self-built single-file addon as module 'b3d_bridge', enable it, disable legacy blender_mcp, save prefs."""
    code = (
        "import bpy, addon_utils, json\n"
        "res = {}\n"
        "try:\n"
        "    res['install'] = list(bpy.ops.preferences.addon_install(filepath=%r, overwrite=True))\n"
        "except Exception as e:\n"
        "    res['install_error'] = repr(e)\n"
        "try:\n"
        "    res['enable'] = list(bpy.ops.preferences.addon_enable(module='b3d_bridge'))\n"
        "except Exception as e:\n"
        "    res['enable_error'] = repr(e)\n"
        "try:\n"
        "    res['disable_legacy'] = list(bpy.ops.preferences.addon_disable(module='blender_mcp'))\n"
        "except Exception as e:\n"
        "    res['disable_legacy_error'] = repr(e)\n"
        "try:\n"
        "    bpy.ops.wm.save_userpref()\n"
        "except Exception as e:\n"
        "    res['savepref_error'] = repr(e)\n"
        "res['check'] = list(addon_utils.check('b3d_bridge'))\n"
        "print('BRIDGE_INSTALL_RESULT ' + json.dumps(res))\n"
    ) % addon_py_path
    out = subprocess.run([exe, "-b", "--python-expr", code], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    for line in (out.stdout or "").splitlines():
        if "BRIDGE_INSTALL_RESULT" in line:
            try:
                return json.loads(line.split("BRIDGE_INSTALL_RESULT", 1)[1].strip())
            except ValueError:
                pass
    return {"raw_tail": ((out.stdout or "") + (out.stderr or ""))[-400:]}


def _auto_install_addon(exe):
    """Download official addon.py and install it as blender_mcp. Returns True on success."""
    tmpd = tempfile.mkdtemp(prefix="b3d_addon_")
    dest = os.path.join(tmpd, "blender_mcp.py")   # file name decides module name
    try:
        size = _download_addon(dest)
        print("  已下载官方 addon.py（%d bytes）→ 正在安装到 Blender ..." % size)
        res = _install_addon_from_file(exe, dest)
        print("  安装结果:", json.dumps(res, ensure_ascii=False)[:400])
    except Exception as exc:  # noqa: BLE001
        print("  自动安装失败:", repr(exc))
        print("  → 可改用：`uvx mcp-for-blender install-addon`，或按 references/installation.md 手动安装 addon.py")
        return False
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    state, _ = addon_status(exe)
    return state == "ok"


def _uvx_install_addon():
    uvx = shutil.which("uvx")
    if not uvx:
        print("  未找到 uvx。先安装 uv（Windows: winget install --id=astral-sh.uv -e），或改用自动下载方式。")
        return False
    try:
        out = subprocess.run([uvx, "mcp-for-blender", "install-addon"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
        tail = ((out.stdout or "") + (out.stderr or "")).strip()[-300:]
        print("  uvx 返回码 %s：%s" % (out.returncode, tail))
        return out.returncode == 0
    except Exception as exc:  # noqa: BLE001
        print("  uvx 执行失败:", repr(exc))
        return False


# --------------------------------------------------------------------------- setup guide
def _ask(prompt, options, default="1"):
    """options: list of (key, label). Returns chosen key (default when input empty/EOF)."""
    for key, label in options:
        print("    [%s] %s" % (key, label))
    try:
        choice = input("  选择 (默认 %s): " % default).strip() or default
    except EOFError:
        choice = default
    keys = [k for k, _ in options]
    return choice if choice in keys else default


def bridge_installed_file(exe):
    """已安装的 b3d_bridge.py 在 Blender 里的实际路径（找不到返回 ''）"""
    code = (
        "import importlib.util, json\n"
        "spec = importlib.util.find_spec('b3d_bridge')\n"
        "print('B3D_BRIDGE_FILE ' + json.dumps(getattr(spec, 'origin', '') if spec else ''))\n"
    )
    try:
        out = subprocess.run([exe, "-b", "--python-expr", code], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=120)
    except Exception:  # noqa: BLE001
        return ""
    for line in (out.stdout or "").splitlines():
        if "B3D_BRIDGE_FILE" in line:
            try:
                return json.loads(line.split("B3D_BRIDGE_FILE", 1)[1].strip())
            except ValueError:
                return ""
    return ""


def cmd_setup(yes=False):
    print("== blender-3d-builder 首次部署向导 ==")
    print("依次检查：Python → Blender → b3d_bridge 插件 → 启动 Blender → 连通性测试\n")
    ok_all = True

    # 1) Python
    py_ok = sys.version_info >= (3, 8)
    print("[%s] 1/5 Python %s (>=3.8)" % ("PASS" if py_ok else "TODO", platform.python_version()))
    if not py_ok:
        print("  需要 Python 3.8 或更高版本：https://www.python.org/downloads/")
        return 1

    # 2) Blender
    exe = find_blender()
    if not exe:
        print("[TODO] 2/5 未找到 Blender。")
        print("  下载地址：https://www.blender.org/download/ （建议 5.x；Windows 默认可装到 C:\\Program Files\\Blender Foundation）")
        while not exe:
            if yes:
                if IS_WIN and shutil.which("winget"):
                    print("  尝试 winget 自动安装 Blender（可能需要几分钟）...")
                    try:
                        subprocess.run(
                            ["winget", "install", "--id", "BlenderFoundation.Blender", "-e",
                             "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"],
                            timeout=1800)
                    except Exception as exc:  # noqa: BLE001
                        print("  winget 执行异常:", repr(exc))
                    exe = find_blender()
                    if not exe:
                        print("  仍未找到 Blender：请手动安装后重跑 setup。")
                        return 1
                else:
                    print("  请手动安装 Blender 后重跑 setup（或设环境变量 BLENDER_EXE 指向 blender 可执行文件）。")
                    return 1
            else:
                choice = _ask("  请选择：", [("1", "用 winget 自动安装 Blender（仅 Windows）"),
                                          ("2", "我已手动装好，重新检测"),
                                          ("3", "退出向导")])
                if choice == "1" and IS_WIN and shutil.which("winget"):
                    print("  正在 winget 安装 Blender（可能需要几分钟）...")
                    try:
                        subprocess.run(
                            ["winget", "install", "--id", "BlenderFoundation.Blender", "-e",
                             "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"],
                            timeout=1800)
                    except Exception as exc:  # noqa: BLE001
                        print("  winget 执行异常:", repr(exc))
                    exe = find_blender()
                elif choice == "2":
                    exe = find_blender()
                    if not exe:
                        print("  仍然没找到：确认已安装，或设环境变量 BLENDER_EXE 指向 blender 可执行文件。")
                else:
                    return 1
    print("[PASS] 2/5 Blender: %s  %s" % (blender_version(exe), exe))

    # 3) addon: prefer the bundled self-built b3d_bridge.py, fall back to legacy mcp-for-blender
    probe = addon_probe(exe)          # 一次 blender -b 同时拿：装没装/启用没/已装路径
    state, detail = probe["state"], probe["detail"]
    need_upgrade = False
    if state == "ok" and "legacy" not in detail and os.path.isfile(BRIDGE_LOCAL) and probe.get("path"):
        try:
            with open(BRIDGE_LOCAL, "rb") as f1, open(probe["path"], "rb") as f2:
                need_upgrade = (f1.read() != f2.read())
        except Exception:  # noqa: BLE001
            need_upgrade = False
    if state != "ok" or "legacy" in detail or need_upgrade:
        print("[TODO] 3/5 b3d_bridge 插件：%s%s" % (detail, " → 包里版本更新，升级安装" if need_upgrade else ""))
        if os.path.isfile(BRIDGE_LOCAL):
            tmpd = tempfile.mkdtemp(prefix="b3d_bridge_")
            dest = os.path.join(tmpd, "b3d_bridge.py")   # file name decides module name
            shutil.copyfile(BRIDGE_LOCAL, dest)
            print("  本地安装 b3d_bridge.py（%d bytes）→ %s" % (os.path.getsize(dest), exe))
            res = _install_bridge_from_file(exe, dest)
            shutil.rmtree(tmpd, ignore_errors=True)
            print("  安装结果:", json.dumps(res, ensure_ascii=False)[:400])
        else:
            print("  未找到 scripts/b3d_bridge.py，回退旧方案：下载 mcp-for-blender addon.py")
            _auto_install_addon(exe)
        state, detail = addon_status(exe)
        if state != "ok":
            print("[TODO] 3/5 b3d_bridge 插件仍未就绪（%s）。" % detail)
            print("  手动方式：Blender：Edit > Preferences > Add-ons > Install from Disk… 选 scripts/b3d_bridge.py 并启用 → 重启 Blender。")
            return 1
    print("[PASS] 3/5 %s" % detail)

    # 4) launch
    if ping_server(timeout=2):
        print("[PASS] 4/5 本地服务已在线（Blender 已打开）")
    else:
        print("  正在启动 Blender GUI 并等待本地服务就绪 ...（首次启动给 90 秒）")
        ok, waited = _launch(exe, 90)
        if not ok:
            print("[TODO] 4/5 90 秒内未等到 127.0.0.1:%s 的服务。" % blender_rpc.PORT)
            print("  排查：只开一个 Blender 实例；确认插件已启用；若手动点过 Stop，在 3D 视图按 N → MCP for Blender → Start MCP Server。")
            return 1
        print("[PASS] 4/5 本地服务已就绪（等待 %.1f 秒）" % waited)

    # 5) connectivity
    if cmd_selftest() != 0:
        ok_all = False
    print("\nSETUP RESULT: " + ("READY ✔ 现在可以直接对 AI 说：用 blender-3d-builder 技能搭一个 3D 试试" if ok_all else "NOT READY"))
    return 0 if ok_all else 1


# --------------------------------------------------------------------------- main
def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Preflight / setup / launcher for blender-3d-builder")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_check = sub.add_parser("check")
    p_check.add_argument("--json", dest="as_json", action="store_true")
    p_launch = sub.add_parser("launch")
    p_launch.add_argument("--wait", type=float, default=90)
    p_launch.add_argument("--exe", default=None)
    sub.add_parser("selftest")
    p_state = sub.add_parser("state")
    p_state.add_argument("--reset", action="store_true", help="clear the first-run record (next load counts as first run again)")
    p_setup = sub.add_parser("setup")
    p_setup.add_argument("--yes", action="store_true", help="non-interactive: take the default option at each step")
    args = parser.parse_args()
    if args.cmd == "check":
        return cmd_check(args.as_json)
    if args.cmd == "launch":
        return cmd_launch(args.wait, args.exe)
    if args.cmd == "selftest":
        return cmd_selftest()
    if args.cmd == "state":
        return cmd_state(args.reset)
    if args.cmd == "setup":
        return cmd_setup(args.yes)
    return 1


if __name__ == "__main__":
    sys.exit(main())
