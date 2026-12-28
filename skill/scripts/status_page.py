#!/usr/bin/env python3
"""blender-3d-builder · 右侧边栏实时状态页（方案 B，零依赖，仅标准库）

用法：
  python status_page.py serve --detach        # 后台启动本地状态页（默认 http://127.0.0.1:8765/）
  python status_page.py serve --port 8765     # 前台运行（Ctrl+C 退出）
  python status_page.py set --new --stage 3 --state running --label "正在执行文件" --detail "..." --name xmas_cake --out-dir <目录> --log "run build_x.py"
  python status_page.py set --sub "3/10 贴窗格"     # 单次调用内的细粒度进度
  python status_page.py set --stage 6 --state done --label "交付 · 完成" --summary '{"objects":486}'
  python status_page.py reset                 # 回到「待命」
  python status_page.py stop                  # 关闭后台服务
  python status_page.py url                   # 打印访问地址

页面特性：长轮询 /api/wait（服务端有变化立即推送）、5 项联通灯、配置进度、怎么用、
当前任务 6 步时间线 + 细粒度进度 + 日志、BUILD_SUMMARY 摘要、预览缩略图、任务历史。
"""
import argparse
import json
import os
import platform
import signal
import subprocess
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_env  # noqa: E402
import blender_rpc  # noqa: E402

DEFAULT_PORT = int(os.getenv("BLENDER_STATUS_PORT", "8765"))
STATE_DIR = blender_env.STATE_DIR
STATUS_FILE = os.path.join(STATE_DIR, "status.json")
PID_FILE = os.path.join(STATE_DIR, "status_page.pid")
LOG_FILE = os.path.join(STATE_DIR, "status_page.log")
STATUS_VERSION = "st-1.2"   # 状态页自己的版本（与 SKILL.md rules_version 解耦）；/api/ping 回它 → 旧进程会被自动重启

TOTAL_STAGES = 6
STAGES = ["思考 · 读图分析", "开始执行 · 写入文件", "正在执行文件", "渲染预览", "导出 GLB", "交付"]
# 与联通检查的 5 项同名（措辞统一）
STEP_NAMES = ["Python", "Blender", "插件", "本地服务", "连通性往返"]

_lock = threading.Lock()
_cache = {"blender": (0.0, None), "addon": (0.0, None), "net": (0.0, None)}
_resp_cache = {"ts": 0.0, "data": None}
_ver = {"n": 0}
_cond = threading.Condition()
_last_sig = {"sig": None}


# --------------------------------------------------------------------------- checks
def _check_blender(now):
    ts, val = _cache["blender"]
    ttl = 120.0 if (val and val.get("ok")) else 8.0
    if val is not None and now - ts < ttl:
        return val
    exe = blender_env.find_blender()
    ok, value = False, "未找到"
    if exe:
        ver = blender_env.blender_version(exe) or ""
        if ver.startswith("Blender"):
            ok = True
            parts = ver.replace("Blender", " ").split()
            value = parts[0] if parts else ver
    val = {"ok": ok, "exe": exe, "value": value}
    _cache["blender"] = (now, val)
    return val


def _check_addon(now, blender):
    ts, val = _cache["addon"]
    ttl = 60.0 if (val and val.get("ok")) else 10.0
    if val is not None and now - ts < ttl:
        return val
    if not blender.get("ok"):
        val = {"ok": False, "value": "—"}
    else:
        try:
            st, detail = blender_env.addon_status(blender["exe"])
        except Exception:  # noqa: BLE001
            st, detail = "error", ""
        if st == "ok":
            val = {"ok": True, "value": "已启用"}
        elif st == "missing":
            val = {"ok": False, "value": "未启用" if "not enabled" in (detail or "") else "未安装"}
        else:
            val = {"ok": False, "value": "检测失败"}
    _cache["addon"] = (now, val)
    return val


def _check_net(now):
    ts, val = _cache["net"]
    if val is not None and now - ts < 1.0:
        return val
    try:
        online = bool(blender_env.ping_server(timeout=1.2))
    except Exception:  # noqa: BLE001
        online = False
    val = {"online": online, "pong": online}
    _cache["net"] = (now, val)
    return val


def _default_task():
    return {"state": "idle", "stage": 0, "total": TOTAL_STAGES, "label": "", "detail": "",
            "name": "", "log": [], "startedAt": 0, "updated": 0, "elapsed": 0,
            "sub": None, "summary": None, "review": None, "outDir": "", "history": [], "owner": "", "others": [], "tasks": {}}


def read_task():
    try:
        with open(STATUS_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            return _default_task()
        base = _default_task()
        base.update(data)
        if not isinstance(base.get("log"), list):
            base["log"] = []
        if not isinstance(base.get("history"), list):
            base["history"] = []
        if not isinstance(base.get("others"), list):
            base["others"] = []
        return base
    except Exception:  # noqa: BLE001
        return _default_task()


def write_task(task):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        tmp = STATUS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(task, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, STATUS_FILE)
        return True
    except Exception:  # noqa: BLE001
        return False


def _push_history(task, history):
    """把上一个任务的摘要压进 history（保留最多 6 条）"""
    if not task.get("name") or task.get("state") == "idle":
        return history
    history = list(history or [])
    history.insert(0, {
        "name": task.get("name"), "state": task.get("state"), "stage": task.get("stage", 0),
        "elapsed": task.get("elapsed", 0), "at": time.strftime("%H:%M",
                                                                 time.localtime(task.get("updated") or time.time())),
        "objects": (task.get("summary") or {}).get("objects"),
    })
    return history[:6]


def _snap_task(t):
    """tasks 注册表里的单会话任务快照（不含 history / others / tasks 嵌套）"""
    keys = ("state", "stage", "total", "label", "detail", "name", "startedAt", "updated",
            "elapsed", "sub", "summary", "review", "outDir", "owner")
    s = {k: t.get(k) for k in keys if k in t}
    s["log"] = list(t.get("log") or [])
    return s


def _others_from(tasks, cur_owner, now, max_age=1800.0):
    """从 tasks 注册表派生「其他会话正在跑」：别的 owner、state=running、30 分钟内更新过（按更新时间倒序，最多 4 条）"""
    out = []
    for own, t in (tasks or {}).items():
        if not own or own == cur_owner or not isinstance(t, dict):
            continue
        if t.get("state") != "running":
            continue
        if now - float(t.get("updated") or 0) > max_age:
            continue
        out.append({"name": t.get("name"), "owner": own, "stage": t.get("stage", 0), "total": TOTAL_STAGES,
                    "label": t.get("label", ""), "state": "running", "updated": t.get("updated", 0)})
    out.sort(key=lambda o: -float(o.get("updated") or 0))
    return out[:4]


def _reset_owner(cur, owner, now):
    """owner 级 reset（st-1.2）：只清自己会话的任务，不再把别的会话的「当前任务」清成待命。
    - 当前显示的是自己的任务（或面板已待命）→ 注册表里其他会话最近的 running 任务顶上来；没有 running 就取最近 30 分钟内的任务；再没有才回待命。
    - 当前显示的是别人的任务 → 显示不动，只把自己从注册表删掉。"""
    tasks = dict(cur.get("tasks") or {})
    tasks.pop(owner, None)
    hist = cur.get("history") or []
    cur_owner = cur.get("owner") or ""
    need_pick = (cur_owner == owner) or (not cur_owner) or (cur.get("state") == "idle")
    if not need_pick:
        cur["tasks"] = tasks
        cur["others"] = _others_from(tasks, cur_owner, now)
        cur["updated"] = now
        write_task(cur)
        _bump()
        return cur
    cand = None
    for own, t in tasks.items():
        if not isinstance(t, dict) or t.get("state") != "running":
            continue
        if cand is None or float(t.get("updated") or 0) > float(cand.get("updated") or 0):
            cand = t
    if cand is None:
        for own, t in tasks.items():
            if isinstance(t, dict) and now - float(t.get("updated") or 0) <= 1800:
                if cand is None or float(t.get("updated") or 0) > float(cand.get("updated") or 0):
                    cand = t
    if cand is None:
        fresh = _default_task()
        fresh["history"] = hist
        fresh["others"] = _others_from(tasks, "", now)
        fresh["tasks"] = tasks
        fresh["updated"] = now
        write_task(fresh)
        _bump()
        return fresh
    new_cur = _default_task()
    new_cur.update({k: v for k, v in cand.items() if k not in ("history", "others", "tasks")})
    new_cur["history"] = hist
    new_cur["owner"] = cand.get("owner") or new_cur.get("owner") or ""
    new_cur["others"] = _others_from(tasks, new_cur["owner"], now)
    new_cur["tasks"] = tasks
    write_task(new_cur)
    _bump()
    return new_cur


def api_set(new=False, stage=None, state=None, label=None, detail=None, name=None, log=None,
            summary=None, sub="__keep__", outDir=None, reset=False, owner=None, review="__keep__"):
    """程序化更新状态（与 CLI `set` 同义；run_build.py / status_page CLI 都走这里）
    多会话隔离：owner 通常传会话标识（run_build 默认用当前工作目录名）。
    当 `new=True` 且当前任务是【别的 owner 正在跑】时，旧任务不丢——挪到 `others` 列表（页面显示「其他会话正在跑」）。"""
    cur = read_task()
    now = time.time()
    prev_tasks = dict(cur.get("tasks") or {})
    _old_owner = cur.get("owner") or ""
    if _old_owner and cur.get("name") and _old_owner not in prev_tasks and cur.get("state") in ("running", "done", "error"):
        prev_tasks[_old_owner] = _snap_task(cur)   # 旧版 status.json 没有 tasks 注册表 → 首次写入时把现有任务补登记
    if reset:
        if owner:
            return _reset_owner(cur, owner, now)   # st-1.2：只清自己会话 → 其他会话正在跑的任务顶上来
        fresh = _default_task()
        fresh["history"] = cur.get("history") or []
        fresh["others"] = cur.get("others") or []
        fresh["updated"] = now
        fresh["tasks"] = {}
        write_task(fresh)
        _bump()
        return fresh
    if new:
        hist = _push_history(cur, cur.get("history") or [])
        others = list(cur.get("others") or [])
        if owner:
            others = [o for o in others if o.get("owner") != owner]   # 同一 owner 回来接手 → 自己旧快照不再是“其他会话”
        prev_owner = cur.get("owner") or ""
        if cur.get("state") == "running" and cur.get("name") and prev_owner and owner and prev_owner != owner:
            others = [o for o in others if not (o.get("name") == cur.get("name") and o.get("owner") == prev_owner)]  # 去重
            others.insert(0, {"name": cur.get("name"), "owner": prev_owner, "stage": cur.get("stage", 0),
                              "total": TOTAL_STAGES, "label": cur.get("label", ""), "state": "running",
                              "updated": cur.get("updated", 0)})
            others = others[:4]
        cur = _default_task() | {"history": hist, "others": others, "tasks": prev_tasks}
        if owner:
            cur["owner"] = owner
        if state is None:
            state = "running"
    elif owner is not None:
        cur["owner"] = owner
    if stage is not None:
        cur["stage"] = max(0, min(TOTAL_STAGES, int(stage)))
    if state is not None:
        cur["state"] = state
        if state == "running" and not cur.get("startedAt"):
            cur["startedAt"] = now
        if state in ("done", "error") and cur.get("startedAt"):
            cur["elapsed"] = round(now - cur["startedAt"], 1)
        if state == "idle":
            cur["startedAt"], cur["elapsed"] = 0, 0
    if label is not None:
        cur["label"] = label
    if detail is not None:
        cur["detail"] = detail
    if name is not None:
        cur["name"] = name
    if outDir is not None:
        cur["outDir"] = outDir
    if summary is not None:
        cur["summary"] = summary
    if review != "__keep__":
        cur["review"] = review or None
    if sub != "__keep__":
        cur["sub"] = sub or None
    if log:
        cur.setdefault("log", []).append({"t": time.strftime("%H:%M:%S"), "text": log})
        cur["log"] = cur["log"][-14:]
    cur["total"] = TOTAL_STAGES
    cur["updated"] = now
    # 多会话注册表（st-1.2）：每次写入都刷新本会话快照 → owner 级 reset / 新任务切换时其他会话的任务不丢
    tasks = dict(cur.get("tasks") or {})
    if owner and not cur.get("owner"):
        cur["owner"] = owner
    _key = cur.get("owner") or ""
    tasks[_key] = _snap_task(cur)
    cur["tasks"] = tasks
    cur["others"] = _others_from(tasks, _key, now)
    write_task(cur)
    _bump()
    return cur


def collect_status(force=False):
    now = time.time()
    with _lock:
        if (not force) and _resp_cache["data"] is not None and now - _resp_cache["ts"] < 1.0:
            return _resp_cache["data"]

    py_ok = sys.version_info >= (3, 8)
    py_ver = platform.python_version()
    bl = _check_blender(now)
    ad = _check_addon(now, bl)
    net = _check_net(now)
    host = blender_rpc.HOST
    port = blender_rpc.resolve_port() if hasattr(blender_rpc, "resolve_port") else blender_rpc.PORT
    online = net["online"]

    checks = [
        {"key": "python", "label": "Python", "value": py_ver, "ok": py_ok},
        {"key": "blender", "label": "Blender", "value": bl["value"], "ok": bl["ok"]},
        {"key": "addon", "label": "插件（b3d_bridge）", "value": ad["value"], "ok": ad["ok"]},
        {"key": "server", "label": "本地服务",
         "value": ("%s:%d 在线" % (host, port)) if online else ("%s:%d 离线" % (host, port)), "ok": online},
        {"key": "ping", "label": "连通性往返", "value": "pong" if online else "待测试", "ok": online},
    ]
    done = sum(1 for c in checks if c["ok"])
    total = len(checks)
    ready = done == total
    if not py_ok:
        nxt = "升级 Python 到 3.8 以上"
    elif not bl["ok"]:
        nxt = "安装 Blender：运行 blender_env.py setup 向导（或到 blender.org 下载）"
    elif not ad["ok"]:
        nxt = "本地安装 scripts/b3d_bridge.py → 启用 → 禁用旧 blender_mcp（约 10 秒）"
    elif not online:
        nxt = "启动 Blender 并等待服务就绪（约 5–10 秒）"
    else:
        nxt = "全部就绪，可以开工"

    task = read_task()
    others = []
    for o in (task.get("others") or []):
        o = dict(o)
        o["stale"] = bool(now - float(o.get("updated") or 0) > 600)   # >10 分钟没更新 → 可能已结束
        others.append(o)
    data = {
        "ts": now, "ready": ready, "done": done, "total": total,
        "checks": checks, "next": nxt, "task": task, "history": task.get("history") or [],
        "others": others,
        "ver": _ver["n"], "url": "http://127.0.0.1:%d/" % DEFAULT_PORT, "status_version": STATUS_VERSION,
    }
    with _lock:
        _resp_cache["ts"] = now
        _resp_cache["data"] = data
    return data


def card_text(data=None):
    """从「当前真实状态」生成可直接粘贴的「状态卡」文本（与状态页同源，模型不用手写、永不走样）"""
    d = data if data is not None else collect_status(force=True)
    checks = d.get("checks") or []
    done, total = d.get("done", 0), (d.get("total") or len(checks) or 5)
    ready = bool(d.get("ready"))

    def item(c):
        v = str(c.get("value", ""))
        mark = "✅" if c.get("ok") else ("⚪" if v in ("待测试", "—", "未测试") else "❌")
        return "%s %s %s" % (mark, c.get("label"), v)

    oks = [item(c) for c in checks if c.get("ok")]
    bads = [item(c) for c in checks if not c.get("ok")]
    head = "🔌 blender-3d-builder · 联通自检　"
    lines = []
    if ready:
        lines.append(head + "✅ 已就绪")
        lines.append("　".join(oks))
        lines.append("配置进度 ██████████ %d / %d · 全部就绪，可以开工" % (done, total))
        lines.append("怎么用：发我一张参考图，或一句话描述，我会在 Blender 里搭好并交付 .blend + .glb + 渲染预览图")
        lines.append("状态页：http://127.0.0.1:%d/（右侧边栏）" % DEFAULT_PORT)
    else:
        lines.append(head + "⏳ 未就绪 · 还差 %d 步" % (total - done))
        if oks:
            lines.append("　".join(oks))
        if bads:
            lines.append("　".join(bads))
        n = int(round(10 * done / float(max(1, total))))
        lines.append("配置进度 %s %d / %d" % ("█" * n + "░" * (10 - n), done, total))
        lines.append("下一步 · %s" % (d.get("next") or "运行 blender_env.py check 查看"))
    return "\n".join(lines)


def _signature(d):
    t = d.get("task") or {}
    return json.dumps([
        d.get("ready"), d.get("done"),
        [(c["key"], c["ok"], c["value"]) for c in d.get("checks", [])],
        t.get("state"), t.get("stage"), t.get("label"), t.get("detail"), t.get("name"),
        len(t.get("log") or []), t.get("sub"), t.get("summary"), t.get("review"), t.get("updated"),
        len(d.get("history") or []), [(o.get("name"), o.get("stale")) for o in (d.get("others") or [])],
    ], ensure_ascii=False, sort_keys=True)


def _bump():
    with _cond:
        _ver["n"] += 1
        _cond.notify_all()


def _poller_loop():
    """后台轮询：状态有变化就 bump 版本号并唤醒长轮询"""
    while True:
        try:
            data = collect_status(force=True)
            sig = _signature(data)
            if sig != _last_sig["sig"]:
                _last_sig["sig"] = sig
                _bump()
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.8)


# --------------------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "B3DStatus/1.1"

    def log_message(self, fmt, *args):  # silence default access log
        return

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:  # noqa: BLE001
            pass

    def _preview_path(self):
        t = read_task()
        d = t.get("outDir") or ""
        n = t.get("name") or ""
        if d and n:
            p = os.path.join(d, n + "_preview.png")
            if os.path.isfile(p):
                return p
        return None

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        qs = self.path.split("?", 1)[1] if "?" in self.path else ""
        if path in ("/", "/index.html"):
            self._send(200, PAGE_HTML, "text/html; charset=utf-8")
        elif path == "/api/ping":
            self._send(200, json.dumps({"ok": True, "version": STATUS_VERSION}, ensure_ascii=False))
        elif path == "/api/status":
            try:
                self._send(200, json.dumps(collect_status(), ensure_ascii=False))
            except Exception as exc:  # noqa: BLE001
                self._send(500, json.dumps({"error": repr(exc)}, ensure_ascii=False))
        elif path == "/api/wait":
            # long-poll: /api/wait?since=12&timeout=20 → 有变化立即返回
            try:
                since = int((dict(p.split("=", 1) for p in qs.split("&") if "=" in p)).get("since", "-1"))
            except Exception:  # noqa: BLE001
                since = -1
            try:
                to = float((dict(p.split("=", 1) for p in qs.split("&") if "=" in p)).get("timeout", "20"))
            except Exception:  # noqa: BLE001
                to = 20.0
            deadline = time.time() + max(1.0, min(30.0, to))
            with _cond:
                while _ver["n"] <= since and time.time() < deadline:
                    _cond.wait(timeout=max(0.05, deadline - time.time()))
                v = _ver["n"]
            data = collect_status(force=True)
            data["ver"] = v
            self._send(200, json.dumps({"ver": v, "data": data}, ensure_ascii=False))
        elif path == "/preview.png":
            p = self._preview_path()
            if p:
                try:
                    with open(p, "rb") as fh:
                        body = fh.read()
                    self._send(200, body, "image/png")
                except Exception:  # noqa: BLE001
                    self._send(404, '{"error":"no preview"}')
            else:
                self._send(404, '{"error":"no preview"}')
        elif path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
        else:
            self._send(404, '{"error":"not found"}')


# --------------------------------------------------------------------------- CLI helpers
def _ping_info(port=None):
    port = port or DEFAULT_PORT
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/api/ping" % port, timeout=1.5) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:  # noqa: BLE001
        return None


def _port_busy(port=None):
    """端口上有任何状态页服务在应答（无论版本）"""
    return _ping_info(port) is not None


def _alive(port=None):
    """端口上跑的是不是「当前版本」的状态页服务"""
    info = _ping_info(port)
    return bool(info and info.get("ok") and info.get("version") == STATUS_VERSION)


def _kill_by_pidfile(timeout=3.0):
    """按 pid 文件杀掉旧状态页进程并等端口释放；返回是否杀过"""
    killed = False
    pid = None
    try:
        with open(PID_FILE, "r", encoding="utf-8") as fh:
            pid = int(fh.read().strip())
    except Exception:  # noqa: BLE001
        pass
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
            killed = True
            t0 = time.time()
            while time.time() - t0 < timeout:
                time.sleep(0.15)
                if not _port_busy():
                    break
        except Exception:  # noqa: BLE001
            pass
    try:
        os.remove(PID_FILE)
    except OSError:
        pass
    return killed


def _write_pid(pid=None):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(PID_FILE, "w", encoding="utf-8") as fh:
            fh.write(str(pid or os.getpid()))
    except Exception:  # noqa: BLE001
        pass


def ensure_detached(port=None):
    """确保「当前版本」的状态页服务在跑；端口上是旧版本进程 → 自动重启。返回 (ok, url, started)"""
    port = port or DEFAULT_PORT
    url = "http://127.0.0.1:%d/" % port
    if _alive(port):
        return True, url, False
    if _port_busy(port):           # 旧版本进程（代码已更新、进程还是老的）→ 杀掉重启
        _kill_by_pidfile()
        time.sleep(0.3)
    try:
        subprocess.run([sys.executable, os.path.join(HERE, "status_page.py"), "serve", "--port", str(port), "--detach"],
                       capture_output=True, text=True, timeout=40)
    except Exception:  # noqa: BLE001
        pass
    return _alive(port), url, True


def serve(port, detach=False):
    url = "http://127.0.0.1:%d/" % port
    if _alive(port):
        print(json.dumps({"status": "success", "message": "already running", "url": url, "port": port}, ensure_ascii=False))
        return 0
    if detach:
        if _port_busy(port):
            _kill_by_pidfile()      # 旧版本进程占着 → 先杀
            time.sleep(0.2)
        os.makedirs(STATE_DIR, exist_ok=True)
        args = [sys.executable, os.path.abspath(__file__), "serve", "--port", str(port)]
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED | NEW_GROUP | NO_WINDOW
        else:
            kwargs["start_new_session"] = True
        logf = open(LOG_FILE, "a", encoding="utf-8")
        proc = subprocess.Popen(args, stdout=logf, stderr=logf, stdin=subprocess.DEVNULL, **kwargs)
        for _ in range(80):
            if _alive(port):
                break
            time.sleep(0.2)
        if _alive(port):
            _write_pid(proc.pid)
            print(json.dumps({"status": "success", "message": "status page started in background",
                              "url": url, "port": port}, ensure_ascii=False))
            return 0
        print(json.dumps({"status": "error", "message": "server did not start; see %s" % LOG_FILE}, ensure_ascii=False))
        return 1
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    _write_pid()
    t = threading.Thread(target=_poller_loop, daemon=True)
    t.start()
    print(json.dumps({"status": "success", "message": "serving (Ctrl+C to stop)", "url": url, "port": port}, ensure_ascii=False), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def cmd_stop(port=None):
    killed = _kill_by_pidfile()
    print(json.dumps({"status": "success" if killed else "info", "stopped": killed}, ensure_ascii=False))
    return 0


def cmd_restart(port=None):
    port = port or DEFAULT_PORT
    cmd_stop(port)
    time.sleep(0.2)
    return serve(port, detach=True)


def _parse_sub(text):
    """'3/10 贴窗格' → {'done':3,'total':10,'text':'贴窗格'}；'' → None"""
    if not text:
        return None
    head, _, rest = text.partition(" ")
    try:
        d, _, t = head.partition("/")
        return {"done": int(d), "total": int(t), "text": rest.strip()}
    except Exception:  # noqa: BLE001
        return {"done": 0, "total": 0, "text": text}


def cmd_set(args):
    summary = None
    if getattr(args, "summary", None):
        try:
            summary = json.loads(args.summary)
        except Exception:  # noqa: BLE001
            summary = {"text": args.summary}
    sub = "__keep__"
    if getattr(args, "sub", None) is not None:
        sub = _parse_sub(args.sub)
    review = "__keep__"
    if getattr(args, "review", None) is not None:
        if not args.review.strip():
            review = None
        else:
            try:
                review = json.loads(args.review)
            except Exception:  # noqa: BLE001
                review = {"verdict": args.review}
    task = api_set(new=bool(getattr(args, "new", False)), stage=args.stage, state=args.state, label=args.label,
                   detail=args.detail, name=args.name, log=args.log, summary=summary, sub=sub,
                   outDir=getattr(args, "out_dir", None), reset=bool(getattr(args, "reset", False)),
                   owner=getattr(args, "owner", None), review=review)
    print(json.dumps({"status": "success", "task": task}, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(description="blender-3d-builder live status page")
    sub = parser.add_subparsers(dest="cmd")

    p_serve = sub.add_parser("serve", help="start the local status page server")
    p_serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_serve.add_argument("--detach", action="store_true", help="run in background")

    p_stop = sub.add_parser("stop", help="stop the background server")
    p_stop.add_argument("--port", type=int, default=DEFAULT_PORT)

    p_set = sub.add_parser("set", help="update the current task stage")
    p_set.add_argument("--stage", type=int, default=None)
    p_set.add_argument("--state", choices=["idle", "running", "done", "error"], default=None)
    p_set.add_argument("--label", default=None)
    p_set.add_argument("--detail", default=None)
    p_set.add_argument("--name", default=None)
    p_set.add_argument("--log", default=None)
    p_set.add_argument("--summary", default=None, help="BUILD_SUMMARY 摘要 JSON 字符串")
    p_set.add_argument("--review", default=None, help='评审结论 JSON（如 {"verdict":"可交付","missing":["..."]}）；空串清除')
    p_set.add_argument("--sub", default=None, help='细粒度进度，如 "3/10 贴窗格"（空串清除）')
    p_set.add_argument("--out-dir", dest="out_dir", default=None)
    p_set.add_argument("--owner", default=None, help="会话标识（多会话隔离用；run_build 默认传当前目录名）")
    p_set.add_argument("--new", action="store_true", help="start a fresh task record")
    p_set.add_argument("--reset", action="store_true", help="same as reset")

    p_reset = sub.add_parser("reset", help="reset YOUR session's task to idle (other sessions' tasks are kept; --all wipes everything)")
    p_reset.add_argument("--owner", default=None, help="会话标识（默认 env B3D_TASK_OWNER 或当前目录名）")
    p_reset.add_argument("--all", action="store_true", help="清空全部会话的任务（旧行为，慎用）")
    sub.add_parser("card", help="print a ready-to-paste status card generated from the live state")
    p_restart = sub.add_parser("restart", help="stop (if running) and start the background server again")
    p_restart.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_url = sub.add_parser("url", help="print the page url")
    p_url.add_argument("--port", type=int, default=DEFAULT_PORT)

    args = parser.parse_args()
    if args.cmd == "serve":
        return serve(args.port, args.detach)
    if args.cmd == "stop":
        return cmd_stop(args.port)
    if args.cmd == "card":
        print(card_text())
        return 0
    if args.cmd == "restart":
        return cmd_restart(args.port)
    if args.cmd == "set":
        return cmd_set(args)
    if args.cmd == "reset":
        if getattr(args, "all", False):
            api_set(reset=True)                       # 旧行为：全部清空
        else:
            _own = getattr(args, "owner", None) or os.getenv("B3D_TASK_OWNER") or os.path.basename(os.getcwd())
            api_set(reset=True, owner=_own)           # st-1.2：只清自己会话，别的会话正在跑的任务保留/顶上来
        print(json.dumps({"status": "success", "task": read_task()}, ensure_ascii=False))
        return 0
    if args.cmd == "url":
        print("http://127.0.0.1:%d/" % args.port)
        return 0
    parser.print_help()
    return 0


# --------------------------------------------------------------------------- page
PAGE_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>blender-3d-builder · 实时状态</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg: #edf0f7; --card: #ffffff; --ink: #1c2333; --muted: #6e7a92; --line: #e3e8f2;
    --green: #0f9d58; --green-bg: #e1f6ea; --green-ink: #0b7a44;
    --orange: #e8730c; --orange-bg: #fff0dc; --orange-ink: #b34f00;
    --purple: #5b33e0; --purple-bg: #eee9ff; --purple-ink: #4322c9;
    --grey: #9aa3b5; --grey-bg: #eef1f6;
  }
  html { background: var(--bg); }
  body { font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif; color: var(--ink);
         background: radial-gradient(900px 420px at 50% -8%, #ffffff 0%, #edf0f7 60%);
         min-height: 100vh; padding: 14px 12px 22px; }
  .wrap { max-width: 560px; margin: 0 auto; display: flex; flex-direction: column; gap: 12px; }

  .offbar { display: none; background: #fff3e6; border: 1px solid #ffd2a1; color: #8a4a00; border-radius: 14px;
            padding: 10px 12px; font-size: 12.5px; line-height: 1.5; align-items: center; gap: 8px; }
  .offbar.show { display: flex; }
  .offbar button { margin-left: auto; border: 0; background: #ff8a1e; color: #fff; font-weight: 700; font-size: 12px;
                   border-radius: 8px; padding: 5px 10px; cursor: pointer; flex: none; }

  .top { display: flex; align-items: center; gap: 10px; padding: 2px 4px; }
  .logo { width: 34px; height: 34px; border-radius: 11px; background: linear-gradient(140deg, #7c4dff, #4b26d6);
          color: #fff; display: flex; align-items: center; justify-content: center; font-size: 17px;
          box-shadow: 0 6px 16px rgba(91, 51, 224, .35); flex: none; }
  .top h1 { font-size: 16px; font-weight: 800; letter-spacing: .2px; }
  .top small { display: block; font-size: 11.5px; color: var(--muted); font-weight: 400; margin-top: 1px; }
  .top .pill { margin-left: auto; }

  .pill { font-size: 12px; font-weight: 700; border-radius: 99px; padding: 4px 11px; white-space: nowrap; }
  .pill.ready { background: var(--green-bg); color: var(--green-ink); }
  .pill.off { background: var(--orange-bg); color: var(--orange-ink); }

  .hero { background: var(--card); border-radius: 20px; padding: 16px 18px 15px; box-shadow: 0 10px 30px rgba(23, 38, 80, .08);
          display: flex; align-items: center; gap: 14px; position: relative; overflow: hidden; }
  .hero::after { content: ""; position: absolute; right: -40px; top: -50px; width: 170px; height: 170px; border-radius: 50%;
                 background: radial-gradient(circle, rgba(18, 161, 80, .13), rgba(18, 161, 80, 0) 70%); pointer-events: none; }
  .hero.off::after { background: radial-gradient(circle, rgba(232, 115, 12, .15), rgba(232, 115, 12, 0) 70%); }
  .orb { width: 46px; height: 46px; border-radius: 50%; flex: none; display: flex; align-items: center; justify-content: center; }
  .orb .core { width: 16px; height: 16px; border-radius: 50%; }
  .orb.ready { background: var(--green-bg); }
  .orb.ready .core { background: var(--green); animation: pulse 2.2s infinite; }
  .orb.off { background: var(--orange-bg); }
  .orb.off .core { background: var(--orange); }
  @keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(18, 161, 80, .45); } 70% { box-shadow: 0 0 0 14px rgba(18, 161, 80, 0); } 100% { box-shadow: 0 0 0 0 rgba(18, 161, 80, 0); } }
  .hero .txt { flex: 1; min-width: 0; }
  .hero h2 { font-size: 20px; font-weight: 800; letter-spacing: .3px; }
  .hero p { font-size: 12.5px; color: var(--muted); margin-top: 3px; }
  .bar { height: 8px; border-radius: 99px; background: #e9edf5; overflow: hidden; }
  .bar i { display: block; height: 100%; border-radius: 99px; transition: width .4s ease; }
  .bar i.g { background: linear-gradient(90deg, #2fc070, #0f9d58); }
  .bar i.o { background: linear-gradient(90deg, #ffab3d, #e8730c); }
  .bar i.p { background: linear-gradient(90deg, #8f6cff, #5b33e0); }
  .pct { font-size: 12px; font-weight: 800; color: var(--muted); text-align: right; margin-top: 4px; }
  .hero .right { flex: none; width: 118px; }

  .card { background: var(--card); border-radius: 18px; padding: 14px 16px; box-shadow: 0 6px 22px rgba(23, 38, 80, .06); }
  .sec { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
  .sec b { font-size: 13.5px; font-weight: 800; }
  .sec .sp { flex: 1; }
  .sec .hint { font-size: 11.5px; color: var(--muted); }

  .chk { display: flex; align-items: center; gap: 9px; padding: 7px 2px; border-bottom: 1px dashed #e8ecf4; font-size: 13.5px; }
  .chk:last-child { border-bottom: 0; }
  .chk .ic { width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
             font-size: 11px; font-weight: 800; flex: none; }
  .chk.ok .ic { background: var(--green-bg); color: var(--green-ink); }
  .chk.bad .ic { background: var(--orange-bg); color: var(--orange-ink); }
  .chk .nm { color: #27324a; }
  .chk .dots { flex: 1; border-bottom: 1px dotted #d7dde8; height: 8px; margin: 0 4px; }
  .chk .vl { font-family: Consolas, "Cascadia Mono", monospace; font-size: 12px; color: var(--muted); }
  .chk.ok .vl { color: var(--green-ink); font-weight: 700; }
  .chk.bad .vl { color: var(--orange-ink); font-weight: 700; }

  .steps { display: flex; gap: 4px; margin-top: 8px; }
  .st { flex: 1; text-align: center; }
  .st .d { width: 22px; height: 22px; border-radius: 50%; margin: 0 auto 5px; display: flex; align-items: center;
           justify-content: center; font-size: 11px; font-weight: 800; background: var(--grey-bg); color: var(--grey); }
  .st .l { font-size: 11px; color: var(--muted); white-space: nowrap; }
  .st.ok .d { background: var(--green-bg); color: var(--green-ink); }
  .st.ok .l { color: var(--green-ink); }
  .st.cur .d { background: var(--orange); color: #fff; box-shadow: 0 0 0 4px var(--orange-bg); }
  .st.cur .l { color: var(--orange-ink); font-weight: 700; }

  .how { display: flex; flex-direction: column; gap: 7px; }
  .how .h { display: flex; gap: 8px; font-size: 13px; color: #2d3852; align-items: flex-start; }
  .how .n { width: 18px; height: 18px; border-radius: 6px; background: var(--purple-bg); color: var(--purple-ink);
            font-size: 11px; font-weight: 800; display: flex; align-items: center; justify-content: center; flex: none; margin-top: 1px; }

  .taskstate { display: flex; align-items: center; gap: 10px; }
  .spin { width: 20px; height: 20px; border-radius: 50%; border: 3px solid #d7c9ff; border-top-color: var(--purple);
          flex: none; animation: spin .9s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .taskstate b { font-size: 15px; }
  .taskstate small { display: block; font-size: 11.5px; color: var(--muted); margin-top: 1px; }
  .taskstate .tt { margin-left: auto; text-align: right; font-size: 11.5px; color: var(--muted); white-space: nowrap; }
  .detail { margin-top: 8px; font-family: Consolas, "Cascadia Mono", monospace; font-size: 11px; color: #55617a;
            background: #f4f6fb; border-radius: 9px; padding: 6px 9px; word-break: break-all; display: none; }
  .subline { margin-top: 8px; display: none; }
  .subline .sb { display: flex; justify-content: space-between; font-size: 11.5px; color: var(--purple-ink); font-weight: 700; margin-bottom: 4px; }
  .tl { margin-top: 10px; display: flex; flex-direction: column; }
  .ti { display: flex; align-items: center; gap: 8px; font-size: 12.5px; padding: 4px 0; color: #97a1b3; }
  .ti .m { width: 16px; height: 16px; border-radius: 50%; flex: none; display: flex; align-items: center; justify-content: center;
           font-size: 9px; font-weight: 800; background: #eef1f6; color: #97a1b3; }
  .ti.done { color: #27324a; }
  .ti.done .m { background: var(--green-bg); color: var(--green-ink); }
  .ti.now { color: var(--purple-ink); font-weight: 700; background: var(--purple-bg); border-radius: 8px; padding: 4px 7px;
            box-shadow: inset 3px 0 0 var(--purple); }
  .ti.now .m { background: #fff; color: var(--purple-ink); }
  .ti.err { color: #b3261e; font-weight: 700; }
  .ti.err .m { background: #ffe5e3; color: #b3261e; }
  .con { margin-top: 10px; background: #111a2c; border-radius: 12px; padding: 8px 10px; font-family: Consolas, "Cascadia Mono", monospace;
         font-size: 10.5px; line-height: 1.65; color: #c7d3e8; display: none; max-height: 132px; overflow: auto; }
  .con .t { color: #7383a0; }
  .con .ok { color: #8fe3ac; }

  .result { margin-top: 10px; background: #f7fbf9; border: 1px solid #d7f0e2; border-radius: 12px; padding: 9px 11px; display: none; }
  .result .rg { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
  .result .rc { font-size: 11px; background: #fff; border: 1px solid #d9e8e0; border-radius: 8px; padding: 3px 8px; color: #1f4d38; font-weight: 700; }
  .result .rt { font-size: 11.5px; color: #2f6b50; font-weight: 800; }
  .thumbbox { margin-top: 10px; display: none; }
  .thumbbox img { width: 100%; border-radius: 12px; border: 1px solid #e3e8f2; display: block; background: #f2f4f8; }

  .hist { display: flex; flex-direction: column; gap: 4px; }
  .hrow { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #3a4560; padding: 3px 2px; }
  .hrow .hd { width: 7px; height: 7px; border-radius: 50%; background: var(--green); flex: none; }
  .hrow .hd.e { background: #d93025; }
  .hrow .hn { font-weight: 700; }
  .hrow .hs { margin-left: auto; color: var(--muted); font-size: 11px; }
  .hempty { font-size: 12px; color: var(--muted); }

  footer { text-align: center; font-size: 11px; color: #97a1b3; padding-top: 2px; }
</style>
</head>
<body>
<div class="wrap">
  <div class="offbar" id="offbar">
    <span>⚠ 状态页服务连不上（可能被关掉了）——正在自动重试…</span>
    <button onclick="location.reload()">立即重试</button>
  </div>

  <div class="top">
    <div class="logo">◈</div>
    <div><h1>blender-3d-builder</h1><small>实时状态页 · 有变化立即推送（长轮询）</small></div>
    <span class="pill off" id="hdrPill">连接中…</span>
  </div>

  <div class="hero" id="hero">
    <div class="orb off" id="orb"><span class="core"></span></div>
    <div class="txt">
      <h2 id="heroTitle">正在检测…</h2>
      <p id="heroSub">读取 Python / Blender / 插件 / 本地服务 …</p>
    </div>
    <div class="right">
      <div class="bar"><i class="o" id="heroBar" style="width:0%"></i></div>
      <div class="pct" id="heroPct">0 / 5</div>
    </div>
  </div>

  <div class="card">
    <div class="sec"><b>联通检查</b><span class="sp"></span><span class="hint" id="chkHint"></span></div>
    <div id="checks"></div>
    <div class="steps" id="steps"></div>
  </div>

  <div class="card">
    <div class="sec"><b>怎么用</b></div>
    <div class="how">
      <div class="h"><span class="n">1</span><span>输入框里选「blender-3d-builder」技能</span></div>
      <div class="h"><span class="n">2</span><span>发一张参考图，或一句话描述想法</span></div>
      <div class="h"><span class="n">3</span><span>我在 Blender 里搭好 → 交付 .blend + .glb + 渲染预览图</span></div>
    </div>
  </div>

  <div class="card">
    <div class="sec"><b>当前任务</b><span class="sp"></span><span class="hint" id="taskName"></span></div>
    <div class="taskstate" id="tsIdle">
      <span style="font-size:18px;color:#9aa3b5">◌</span>
      <div><b>待命</b><small>收到任务后，这里会实时显示进行到哪一步</small></div>
    </div>
    <div class="taskstate" id="tsRun" style="display:none">
      <div class="spin" id="tsSpin"></div>
      <div style="flex:1;min-width:0"><b id="tsLabel"></b><small id="tsSub"></small></div>
      <div class="tt" id="tsElapsed"></div>
    </div>
    <div class="detail" id="tsDetail"></div>
    <div class="detail" id="reviewLine" style="display:none;background:#2b2413;border-color:#6b5a2a;color:#f3d98b"></div>
    <div class="subline" id="subline">
      <div class="sb"><span id="subText">正在建 0 / 0</span><span id="subPct"></span></div>
      <div class="bar"><i class="p" id="subBar" style="width:0%"></i></div>
    </div>
    <div class="bar" id="tsBarWrap" style="margin-top:10px;display:none"><i class="p" id="tsBar" style="width:0%"></i></div>
    <div class="tl" id="timeline"></div>
    <div class="result" id="result">
      <div class="rt">最近 BUILD_SUMMARY</div>
      <div class="rg" id="resultChips"></div>
    </div>
    <div class="thumbbox" id="thumbbox"><img id="thumb" alt="preview" src=""></div>
    <div class="con" id="console"></div>
  </div>

  <div class="card" id="othersCard" style="display:none">
    <div class="sec"><b>其他会话正在跑</b><span class="sp"></span><span class="hint" id="othersHint"></span></div>
    <div class="hist" id="others"></div>
  </div>

  <div class="card">
    <div class="sec"><b>最近任务</b><span class="sp"></span><span class="hint" id="histHint"></span></div>
    <div class="hist" id="history"></div>
  </div>

  <footer id="foot">加载中…</footer>
</div>
<script>
var STAGES = ["思考 · 读图分析", "开始执行 · 写入文件", "正在执行文件", "渲染预览", "导出 GLB", "交付"];
var STEPS = ["Python", "Blender", "插件", "本地服务", "连通性往返"];
var lastTask = null;
function $(id) { return document.getElementById(id); }
function esc(s) { return String(s == null ? "" : s).replace(/[&<>]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]; }); }
function fmt(sec) { sec = Math.max(0, Math.round(sec)); var m = Math.floor(sec / 60), s = sec % 60; return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s; }
function kb(n) { if (n == null || n < 0) return "-"; return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.round(n / 1024) + " KB"; }
function setOffline(on) { $("offbar").className = "offbar" + (on ? " show" : ""); }

function render(d) {
  var ready = !!d.ready;
  var hp = $("hdrPill");
  hp.className = "pill " + (ready ? "ready" : "off");
  hp.textContent = ready ? "已联通" : "未联通";
  $("hero").className = "hero" + (ready ? "" : " off");
  $("orb").className = "orb " + (ready ? "ready" : "off");
  $("heroTitle").textContent = ready ? "全部联通 · 可以开工" : ("未联通 · 还差 " + (d.total - d.done) + " 步");
  $("heroSub").textContent = ready ? (d.done + " / " + d.total + " 项通过 · " + (d.next || "可以开工")) : (d.next || "");
  $("heroBar").className = ready ? "g" : "o";
  $("heroBar").style.width = Math.round(100 * d.done / d.total) + "%";
  $("heroPct").textContent = d.done + " / " + d.total;

  var html = "";
  d.checks.forEach(function (c) {
    html += '<div class="chk ' + (c.ok ? "ok" : "bad") + '"><span class="ic">' + (c.ok ? "✓" : "!") + '</span><span class="nm">' + esc(c.label) + '</span><span class="dots"></span><span class="vl">' + esc(c.value) + '</span></div>';
  });
  $("checks").innerHTML = html;
  $("chkHint").textContent = ready ? "5 项全绿" : "还差 " + (d.total - d.done) + " 步";

  var sh = "";
  for (var i = 0; i < 5; i++) {
    var ok = d.checks[i].ok;
    var cur = (!ok) && d.checks.slice(0, i).every(function (x) { return x.ok; });
    sh += '<div class="st ' + (ok ? "ok" : (cur ? "cur" : "")) + '"><div class="d">' + (ok ? "✓" : (i + 1)) + '</div><div class="l">' + STEPS[i] + '</div></div>';
  }
  $("steps").innerHTML = sh;

  var t = d.task || { state: "idle", stage: 0, total: 6, label: "", detail: "", name: "", log: [], startedAt: 0, updated: 0 };
  lastTask = t;
  var running = (t.state === "running" || t.state === "done" || t.state === "error");
  $("tsIdle").style.display = running ? "none" : "flex";
  $("tsRun").style.display = running ? "flex" : "none";
  $("taskName").textContent = t.name ? ("任务 · " + t.name) : "";
  $("tsBarWrap").style.display = running ? "block" : "none";
  $("tsDetail").style.display = (running && t.detail) ? "block" : "none";
  $("tsDetail").textContent = t.detail || "";
  var rv = t.review;
  if (rv && (rv.verdict || rv.text || (rv.missing && rv.missing.length))) {
    var rtxt = "评审：" + (rv.verdict || rv.text || "");
    if (rv.missing && rv.missing.length) rtxt += " · 缺 " + rv.missing.join("、");
    if (rv.verdict && rv.text) rtxt += " · " + rv.text;
    if (rv.score !== undefined) rtxt += " · score " + rv.score;
    $("reviewLine").style.display = "block";
    $("reviewLine").textContent = rtxt;
  } else { $("reviewLine").style.display = "none"; }
  var sub = (running && t.sub && (t.sub.total || t.sub.text)) ? t.sub : null;
  $("subline").style.display = sub ? "block" : "none";
  if (sub) {
    if (sub.total) {
      $("subText").textContent = "细进度 " + sub.done + " / " + sub.total + (sub.text ? " · " + sub.text : "");
      $("subPct").textContent = Math.round(100 * Math.min(1, sub.done / sub.total)) + "%";
      $("subBar").style.width = Math.round(100 * Math.min(1, sub.done / sub.total)) + "%";
    } else {
      $("subText").textContent = "细进度 · " + (sub.text || "");
      $("subPct").textContent = String(sub.done || "");
      $("subBar").style.width = "100%";
    }
  }
  if (running) {
    $("tsSpin").style.display = (t.state === "running") ? "block" : "none";
    $("tsLabel").textContent = (t.state === "done" ? "✅ " : (t.state === "error" ? "⚠️ " : "")) + (t.label || ("阶段 " + t.stage));
    $("tsSub").textContent = "第 " + Math.max(1, t.stage) + " / " + (t.total || 6) + " 步" + (t.state === "running" ? " · 运行中…" : (t.state === "done" ? " · 已完成" : " · 出错"));
    if (t.startedAt) {
      var el = (t.state === "running") ? (Date.now() / 1000 - t.startedAt) : (t.elapsed || (t.updated - t.startedAt));
      $("tsElapsed").textContent = "已用 " + fmt(el);
    } else { $("tsElapsed").textContent = ""; }
    $("tsBar").style.width = Math.round(100 * Math.min(1, t.stage / (t.total || 6))) + "%";
  }
  var th = "";
  for (var j = 0; j < 6; j++) {
    var n = j + 1, cls = "", mark = "";
    if (running && t.state === "done") { cls = "done"; mark = "✓"; }
    else if (running && t.state === "error" && n === t.stage) { cls = "err"; mark = "!"; }
    else if (running && n < t.stage) { cls = "done"; mark = "✓"; }
    else if (running && n === t.stage) { cls = "now"; mark = "●"; }
    th += '<div class="ti ' + cls + '"><span class="m">' + mark + '</span>' + STAGES[j] + '</div>';
  }
  $("timeline").innerHTML = th;

  var s = t.summary;
  if (s && typeof s === "object") {
    $("result").style.display = "block";
    var chips = [];
    chips.push("objects " + s.objects);
    chips.push("render " + s.render_sec + "s");
    if (s.version) chips.push("v" + s.version);
    chips.push("png " + kb(s.png_bytes));
    chips.push("glb " + (s.glb_ok ? kb(s.glb_bytes) : "失败"));
    if (s.zip_bytes) chips.push("zip " + kb(s.zip_bytes));
    if (s.views && s.views.length) chips.push(s.views.length + " 张多视角");
    $("resultChips").innerHTML = chips.map(function (c) { return '<span class="rc">' + esc(c) + "</span>"; }).join("");
  } else { $("result").style.display = "none"; }

  if (t.name && (t.state === "done" || t.state === "running" || t.state === "error")) {
    var src = "/preview.png?t=" + Math.round(t.updated || 1);
    if ($("thumb").getAttribute("data-src") !== src) {
      $("thumb").setAttribute("data-src", src);
      $("thumb").src = src;
    }
    $("thumbbox").style.display = "block";
  } else {
    $("thumbbox").style.display = "none";
  }

  var log = t.log || [];
  if (log.length) {
    $("console").style.display = "block";
    $("console").innerHTML = log.map(function (x) {
      var okc = (x.text.indexOf("✅") === 0 || x.text.indexOf("BUILD_SUMMARY") >= 0) ? "ok" : "";
      return '<div><span class="t">' + esc(x.t) + '</span> <span class="' + okc + '">' + esc(x.text) + '</span></div>';
    }).join("");
    $("console").scrollTop = $("console").scrollHeight;
  } else { $("console").style.display = "none"; }

  var h = d.history || [];
  if (h.length) {
    $("histHint").textContent = "最近 " + h.length + " 条";
    $("history").innerHTML = h.map(function (x) {
      return '<div class="hrow"><span class="hd ' + (x.state === "error" ? "e" : "") + '"></span><span class="hn">' + esc(x.name) + '</span>' +
        '<span class="hs">' + (x.objects != null ? (x.objects + " 对象 · ") : "") + (x.elapsed ? (Math.round(x.elapsed) + "s · ") : "") + esc(x.at || "") + '</span></div>';
    }).join("");
  } else {
    $("histHint").textContent = "";
    $("history").innerHTML = '<div class="hempty">还没有完成任务</div>';
  }

  var ot = d.others || [];
  if (ot.length) {
    $("othersCard").style.display = "block";
    $("othersHint").textContent = ot.length + " 个";
    $("others").innerHTML = ot.map(function (x) {
      return '<div class="hrow"><span class="hd" style="background:#e8730c"></span><span class="hn">' + esc(x.name) + '</span>' +
        '<span class="hs">' + (x.stage || 0) + "/" + (x.total || 6) + " · " + esc(x.label || "") + (x.owner ? (" · " + esc(x.owner)) : "") + (x.stale ? " · 可能已结束" : "") + '</span></div>';
    }).join("");
  } else {
    $("othersCard").style.display = "none";
  }
  $("foot").textContent = "最后更新 " + new Date().toLocaleTimeString("zh-CN", { hour12: false }) + " · 长轮询实时推送 · 127.0.0.1";
}

setInterval(function () {
  var t = lastTask;
  if (t && t.state === "running" && t.startedAt) { $("tsElapsed").textContent = "已用 " + fmt(Date.now() / 1000 - t.startedAt); }
}, 1000);

var ver = -1;
function loop() {
  var url = (ver < 0) ? "/api/status" : ("/api/wait?since=" + ver + "&timeout=20");
  fetch(url, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
    if (d && d.data) { ver = d.ver; render(d.data); }
    else { if (d && typeof d.ver === "number") ver = d.ver; render(d); }
    setOffline(false);
    setTimeout(loop, 250);
  }).catch(function () {
    setOffline(true);
    $("hdrPill").className = "pill off";
    $("hdrPill").textContent = "状态页离线";
    $("foot").textContent = "无法连接本地状态服务 … 重试中";
    setTimeout(loop, 1500);
  });
}
loop();
setInterval(function () {
  if (ver >= 0) {
    fetch("/api/ping", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function () { setOffline(false); }).catch(function () { setOffline(true); });
  }
}, 5000);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
