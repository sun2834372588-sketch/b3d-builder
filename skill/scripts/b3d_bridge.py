bl_info = {
    "name": "B3D Bridge",
    "author": "StyleWork (self-built replacement for mcp-for-blender)",
    "version": (1, 1, 0),
    "blender": (4, 2, 0),
    "location": "3D View > Sidebar > B3D Bridge",
    "description": "Loopback JSON bridge for the StyleWork blender-3d-builder skill",
    "category": "Interface",
}

import contextlib
import hmac
import io
import json
import os
import queue
import secrets
import socket
import threading
import time
import traceback

import bpy

ADDON_ID = "b3d_bridge"
DEFAULT_PORT = 9876
HOST = "127.0.0.1"
STATE_DIR = os.path.join(os.path.expanduser("~"), ".blender-3d-builder")
LOG_PATH = os.path.join(STATE_DIR, "bridge.log")
TOKEN_PATH = os.path.join(STATE_DIR, "bridge_token")
BRIDGE_PORT_FILE = os.path.join(STATE_DIR, "bridge_port")
MAX_REQUEST = 4 * 1024 * 1024   # 4 MB 上限：防本机异常客户端把内存打爆
MAX_QUEUE = 32                  # 请求队列上限：满了直接回 busy
IDLE_TICKS_MAX = 5              # 空连接 2s×5 无数据自动断开（防线程泄漏）
LOG_MAX_BYTES = 512 * 1024      # bridge.log 超过 512KB 轮转为 .1

_server = None


def _log(message):
    line = "%s [pid %s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getpid(), message)
    try:
        print("[B3D Bridge] " + message)
    except Exception:
        pass
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        try:
            if os.path.isfile(LOG_PATH) and os.path.getsize(LOG_PATH) > LOG_MAX_BYTES:
                os.replace(LOG_PATH, LOG_PATH + ".1")
        except Exception:
            pass
        with open(LOG_PATH, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except Exception:
        pass


def _explicit_port():
    """仅当环境变量显式给了端口时才固定用它（此时不做端口协商）"""
    raw = (os.environ.get("B3D_BRIDGE_PORT") or os.environ.get("BLENDER_PORT") or "").strip()
    if raw.isdigit() and 1 <= int(raw) <= 65535:
        return int(raw)
    return None


def _env_port():
    return _explicit_port() or DEFAULT_PORT


def _load_or_create_token():
    """Every bridge instance authenticates requests with ~/.blender-3d-builder/bridge_token."""
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        if os.path.isfile(TOKEN_PATH):
            with open(TOKEN_PATH, "r", encoding="utf-8") as handle:
                token = handle.read().strip()
            if len(token) >= 16:
                return token
        token = secrets.token_hex(24)
        with open(TOKEN_PATH, "w", encoding="utf-8") as handle:
            handle.write(token + "\n")
        try:
            os.chmod(TOKEN_PATH, 0o600)
        except Exception:
            pass
        return token
    except Exception as exc:
        _log("token setup failed: %r" % (exc,))
        return ""


def _error_message(exc):
    return json.dumps({
        "exception_type": type(exc).__name__,
        "message": str(exc),
        "traceback": traceback.format_exc(),
    }, ensure_ascii=False)


class B3DBridgeServer:
    def __init__(self, host=HOST, port=None):
        self.host = host
        self.port = int(port) if port else _env_port()
        self._authz = _load_or_create_token()
        self.running = False
        self.last_error = ""
        self._sock = None
        self._accept_thread = None
        self._queue = queue.Queue(maxsize=MAX_QUEUE)
        self._drain_cb = self._drain

    # ---------------- lifecycle
    def start(self):
        if self.running:
            return True
        explicit = _explicit_port()
        if explicit is not None:
            candidates = [explicit]                      # 显式指定端口：只用它，不协商
        else:
            candidates = [self.port] + [p for p in range(self.port + 1, self.port + 5) if p <= 65535]  # 9876 → 9877..9880
        sock = None
        errors = []
        for cand in candidates:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((self.host, cand))
                s.listen(8)
                s.settimeout(0.5)
                sock = s
                self.port = cand
                break
            except OSError as exc:
                errors.append("%s: %s" % (cand, exc))
                try:
                    s.close()
                except Exception:
                    pass
        if sock is None:
            self.last_error = "端口被占（" + "; ".join(errors) + "）——关掉旧窗口，或在面板里点 Start"
            _log("not started - " + self.last_error)
            return False
        self._sock = sock
        self.running = True
        self.last_error = ""
        try:
            os.makedirs(STATE_DIR, exist_ok=True)
            with open(BRIDGE_PORT_FILE, "w", encoding="utf-8") as fh:
                fh.write(str(self.port))   # 客户端(blender_rpc)读它来跟随协商后的端口
        except Exception:
            pass
        self._accept_thread = threading.Thread(target=self._accept_loop,
                                               name="b3d-bridge-accept", daemon=True)
        self._accept_thread.start()
        self._register_timer()
        _log("listening on %s:%s (token file: %s)" % (self.host, self.port, TOKEN_PATH))
        return True

    def stop(self):
        self.running = False
        try:
            if self._sock is not None:
                self._sock.close()
        except Exception:
            pass
        self._sock = None
        try:
            with open(BRIDGE_PORT_FILE, "r", encoding="utf-8") as fh:
                if fh.read().strip() == str(self.port):
                    os.remove(BRIDGE_PORT_FILE)
        except Exception:
            pass
        while True:
            try:
                item = self._queue.get_nowait()
            except queue.Empty:
                break
            if not item["event"].is_set():
                item["holder"]["response"] = {"status": "error", "message": "bridge stopped"}
                item["event"].set()
        self._unregister_timer()
        _log("stopped")

    def _register_timer(self):
        try:
            if not bpy.app.timers.is_registered(self._drain_cb):
                bpy.app.timers.register(self._drain_cb, first_interval=0.05, persistent=True)
        except Exception as exc:
            _log("timer register failed: %r" % (exc,))

    def _unregister_timer(self):
        try:
            if bpy.app.timers.is_registered(self._drain_cb):
                bpy.app.timers.unregister(self._drain_cb)
        except Exception:
            pass

    def ensure_timer(self):
        if self.running:
            self._register_timer()

    # ---------------- socket side (worker threads)
    def _accept_loop(self):
        while self.running:
            try:
                conn, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._client_thread, args=(conn,),
                             name="b3d-bridge-client", daemon=True).start()

    def _client_thread(self, conn):
        try:
            conn.settimeout(2.0)
            buf = b""
            cmd = None
            idle = 0
            too_big = False
            while True:
                try:
                    chunk = conn.recv(65536)
                    idle = 0
                except socket.timeout:
                    if buf:
                        break
                    idle += 1
                    if idle >= IDLE_TICKS_MAX:      # 空连接挂着不发数据 → 断开，避免线程泄漏
                        break
                    continue
                if not chunk:
                    break
                buf += chunk
                if len(buf) > MAX_REQUEST:
                    too_big = True
                    break
                try:
                    cmd = json.loads(buf.decode("utf-8"))
                    break
                except (ValueError, UnicodeDecodeError):
                    continue
            if cmd is None and buf and not too_big:
                try:
                    cmd = json.loads(buf.decode("utf-8"))
                except Exception:
                    cmd = None
            if too_big:
                response = {"status": "error", "message": "request too large (> %d bytes)" % MAX_REQUEST}
            elif cmd is None:
                response = {"status": "error", "message": "invalid or empty JSON request"}
            else:
                item = {"cmd": cmd, "holder": {}, "event": threading.Event()}
                try:
                    self._queue.put(item, timeout=2.0)
                except queue.Full:
                    item = None
                    response = {"status": "error", "message": "bridge busy: request queue is full"}
                if item is not None:
                    got = False
                    while True:
                        if item["event"].wait(0.5):
                            got = True
                            break
                        if not self.running:
                            break
                    response = item["holder"].get("response") if got else None
                    if response is None:
                        response = {"status": "error",
                                    "message": "bridge stopped" if not self.running else "no response produced"}
            try:
                conn.sendall(json.dumps(response, ensure_ascii=False).encode("utf-8"))
            except OSError:
                pass
        finally:
            try:
                conn.close()
            except Exception:
                pass

    # ---------------- main-thread side (bpy.app.timers callback)
    def _drain(self):
        if not self.running:
            return None
        deadline = time.time() + 0.25
        while time.time() < deadline:
            try:
                item = self._queue.get_nowait()
            except queue.Empty:
                break
            holder = item["holder"]
            try:
                holder["response"] = self._execute(item["cmd"])
            except BaseException as exc:  # noqa: BLE001
                holder["response"] = {"status": "error", "message": _error_message(exc)}
            item["event"].set()
            if not self.running:
                break
        return 0.02 if self.running else None

    # ---------------- request dispatch
    def _override(self):
        try:
            wins = bpy.context.window_manager.windows
            if not wins:
                return None
            win = wins[0]
            area = None
            for candidate in win.screen.areas:
                if candidate.type == "VIEW_3D":
                    area = candidate
                    break
            if area is None:
                for candidate in win.screen.areas:
                    if candidate.type not in ("TOPBAR", "STATUSBAR"):
                        area = candidate
                        break
            if area is None:
                return None
            region = None
            for reg in area.regions:
                if reg.type == "WINDOW":
                    region = reg
                    break
            kwargs = {"window": win, "area": area}
            if region is not None:
                kwargs["region"] = region
            return bpy.context.temp_override(**kwargs)
        except Exception:
            return None

    def _in_context(self, fn):
        override = self._override()
        if override is None:
            return fn()
        with override:
            return fn()

    def _execute(self, command):
        if not isinstance(command, dict):
            return {"status": "error", "message": "invalid request: JSON object expected"}
        ctype = command.get("type")
        params = command.get("params")
        if not isinstance(params, dict):
            params = {}
        if self._authz:
            supplied = command.get("token")
            if not isinstance(supplied, str):
                supplied = params.get("token") if isinstance(params.get("token"), str) else ""
            if not hmac.compare_digest(supplied, self._authz):
                _log("rejected %r: bad or missing token" % (ctype,))
                return {"status": "error",
                        "message": "unauthorized: missing or invalid token (read ~/.blender-3d-builder/bridge_token)"}
        _log("request %s" % (ctype,))
        if ctype == "ping":
            return {"status": "success", "result": {"pong": True}}
        if ctype == "get_scene_info":
            return self._get_scene_info()
        if ctype == "get_object_info":
            return self._get_object_info(params)
        if ctype == "execute_code":
            return self._execute_code(params)
        if ctype == "get_viewport_screenshot":
            return self._screenshot(params)
        return {"status": "error", "message": "unknown command type: %r" % (ctype,)}

    def _get_scene_info(self):
        def go():
            scene = getattr(bpy.context, "scene", None)
            if scene is None:
                wins = bpy.context.window_manager.windows
                scene = wins[0].scene if wins else None
            objects = []
            if scene is not None:
                for ob in scene.objects:
                    objects.append({
                        "name": ob.name,
                        "type": ob.type,
                        "location": [round(float(v), 6) for v in ob.location],
                    })
            return {
                "status": "success",
                "result": {
                    "name": scene.name if scene is not None else "",
                    "object_count": len(objects),
                    "objects": objects,
                    "materials_count": len(bpy.data.materials),
                },
            }
        return self._in_context(go)

    def _get_object_info(self, params):
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return {"status": "error", "message": "get_object_info requires params.name"}

        def go():
            ob = bpy.data.objects.get(name)
            if ob is None:
                return {"status": "error", "message": "object not found: %r" % (name,)}
            return {
                "status": "success",
                "result": {
                    "name": ob.name,
                    "type": ob.type,
                    "location": [float(v) for v in ob.location],
                    "rotation_euler": [float(v) for v in ob.rotation_euler],
                    "scale": [float(v) for v in ob.scale],
                    "dimensions": [float(v) for v in ob.dimensions],
                    "materials": [m.name for m in ob.data.materials if m] if hasattr(ob.data, "materials") else [],
                },
            }
        return self._in_context(go)

    def _execute_code(self, params):
        code = params.get("code")
        if not isinstance(code, str):
            return {"status": "error", "message": "execute_code requires params.code (string)"}
        out = io.StringIO()
        namespace = {"__name__": "__main__", "__builtins__": __builtins__}

        def go():
            import sys as _sys
            _sys.dont_write_bytecode = True  # 不在技能目录生成 __pycache__（桌面端会把新增 .pyc 当本地修改）
            with contextlib.redirect_stdout(out):
                exec(compile(code, "<b3d_bridge>", "exec"), namespace)

        try:
            self._in_context(go)
            return {"status": "success", "result": {"executed": True, "result": out.getvalue()}}
        except BaseException as exc:  # noqa: BLE001
            _log("execute_code failed: %s: %s" % (type(exc).__name__, exc))
            return {"status": "error", "message": _error_message(exc)}

    def _screenshot(self, params):
        filepath = params.get("filepath")
        if not isinstance(filepath, str) or not filepath:
            return {"status": "error", "message": "get_viewport_screenshot requires params.filepath"}
        filepath = os.path.abspath(os.path.expanduser(filepath))

        def go():
            bpy.ops.screen.screenshot_area(filepath=filepath)
            return {"status": "success", "result": {"executed": True, "filepath": filepath}}

        try:
            return self._in_context(go)
        except BaseException as exc:  # noqa: BLE001
            return {"status": "error", "message": _error_message(exc)}

    @property
    def status_text(self):
        if self.running:
            return "运行中 · %s:%s" % (self.host, self.port)
        if self.last_error:
            return "未运行 · " + self.last_error
        return "未运行"


def _on_load_post(*_args):
    if _server is not None:
        _server.ensure_timer()


class B3D_OT_bridge_start(bpy.types.Operator):
    bl_idname = "b3d_bridge.start"
    bl_label = "Start B3D Bridge"
    bl_description = "Start the local B3D Bridge socket server"

    def execute(self, context):
        global _server
        if _server is None:
            _server = B3DBridgeServer()
        ok = _server.start()
        self.report({"INFO"} if ok else {"ERROR"}, _server.status_text)
        return {"FINISHED"} if ok else {"CANCELLED"}


class B3D_OT_bridge_stop(bpy.types.Operator):
    bl_idname = "b3d_bridge.stop"
    bl_label = "Stop B3D Bridge"
    bl_description = "Stop the local B3D Bridge socket server"

    def execute(self, context):
        if _server is not None:
            _server.stop()
        return {"FINISHED"}


class B3D_PT_bridge(bpy.types.Panel):
    bl_label = "B3D Bridge"
    bl_idname = "B3D_PT_bridge"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "B3D Bridge"

    def draw(self, context):
        layout = self.layout
        server = _server
        if server is not None and server.running:
            layout.label(text=server.status_text, icon="LINKED")
            layout.operator("b3d_bridge.stop", text="Stop", icon="PAUSE")
        else:
            text = server.status_text if server is not None else "未运行"
            layout.label(text=text, icon="UNLINKED")
            layout.operator("b3d_bridge.start", text="Start", icon="PLAY")
        if server is not None:
            layout.label(text="鉴权：bridge_token（已启用）")
            layout.label(text="端口：%s" % server.port)
        else:
            layout.label(text="鉴权：bridge_token（已启用）")
            layout.label(text="端口：%s" % _env_port())
        layout.label(text="日志：~/.blender-3d-builder/bridge.log")


_CLASSES = (B3D_OT_bridge_start, B3D_OT_bridge_stop, B3D_PT_bridge)


def register():
    global _server
    for cls in _CLASSES:
        try:
            bpy.utils.register_class(cls)
        except Exception:
            pass
    if bpy.app.background:
        _log("background mode: server not started")
    else:
        try:
            _server = B3DBridgeServer()
            _server.start()
        except Exception as exc:
            _log("startup failed: %r" % (exc,))
            _server = None
    try:
        if _on_load_post not in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.append(_on_load_post)
    except Exception:
        pass


def unregister():
    global _server
    try:
        if _on_load_post in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(_on_load_post)
    except Exception:
        pass
    if _server is not None:
        try:
            _server.stop()
        except Exception:
            pass
        _server = None
    for cls in reversed(_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
