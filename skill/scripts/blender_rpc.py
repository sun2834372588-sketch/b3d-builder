"""Minimal client for the B3D Bridge addon socket server (also works with legacy mcp-for-blender).

Default endpoint: 127.0.0.1:9876 (override with env BLENDER_PORT or B3D_BRIDGE_PORT).
Auth: if ~/.blender-3d-builder/bridge_token exists (or B3D_BRIDGE_TOKEN / B3D_BRIDGE_TOKEN_FILE),
      the token is sent with every request in the top-level "token" field.

Usage examples:
  python blender_rpc.py ping --timeout 5
  python blender_rpc.py ping --wait 90
  python blender_rpc.py get_scene_info
  python blender_rpc.py execute_code --code-file build_model.py --timeout 280 --summary
  python blender_rpc.py execute_code --code-file build_model.py --timeout 280 --out reply.json
  python blender_rpc.py execute_code --params '{"code": "import bpy; print(len(bpy.data.objects))"}'
  python blender_rpc.py get_viewport_screenshot --params '{"filepath": "viewport.png", "max_size": 1000}'

Notes (Windows / PowerShell):
  - ALWAYS pass the build script with --code-file (written as UTF-8; a BOM is stripped automatically).
    Never inline JSON with --params in PowerShell: quote escaping breaks the command line.
  - --summary prints only the BUILD_SUMMARY line (or the error tail) instead of the whole reply.

Exit code 0 = {"status": "success"}; 1 = Blender-side error; 2 = not reachable / timeout.
"""
import argparse
import json
import os
import socket
import sys
sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改、拦住「更新」）
import time

HOST = os.getenv("BLENDER_HOST", "127.0.0.1")
PORT_FILE = os.path.join(os.path.expanduser("~"), ".blender-3d-builder", "bridge_port")


def resolve_port():
    """端口解析（与 b3d_bridge 的优先级一致）：
    B3D_BRIDGE_PORT → BLENDER_PORT → ~/.blender-3d-builder/bridge_port（bridge 端口协商后写入）→ 9876
    每次 send 都重算 → Blender 窗口换了/协商到 9877 时客户端自动跟随。"""
    for key in ("B3D_BRIDGE_PORT", "BLENDER_PORT"):
        val = (os.getenv(key) or "").strip()
        if val.isdigit() and 1 <= int(val) <= 65535:
            return int(val)
    try:
        with open(PORT_FILE, "r", encoding="utf-8") as fh:
            val = int(fh.read().strip())
        if 1 <= val <= 65535:
            return val
    except Exception:  # noqa: BLE001
        pass
    return 9876


PORT = resolve_port()

TOKEN_FILE = os.getenv("B3D_BRIDGE_TOKEN_FILE") or os.path.join(
    os.path.expanduser("~"), ".blender-3d-builder", "bridge_token")

# 安全：只允许连本机回环地址（socket 只绑 127.0.0.1，别把它暴露到网络）。
# 确需远程时显式设 BLENDER_ALLOW_REMOTE=1。
if HOST not in ("127.0.0.1", "localhost", "::1") and os.getenv("BLENDER_ALLOW_REMOTE", "") != "1":
    raise SystemExit("refuse non-loopback BLENDER_HOST=%r (set BLENDER_ALLOW_REMOTE=1 to override)" % (HOST,))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def read_token():
    """Return the bridge token: env override -> token file -> empty string."""
    env_token = os.getenv("B3D_BRIDGE_TOKEN", "").strip()
    if env_token:
        return env_token
    try:
        with open(TOKEN_FILE, "r", encoding="utf-8") as handle:
            token = handle.read().strip()
        return token
    except OSError:
        return ""


def send(command_type, params=None, timeout=300, connect_timeout=5):
    """Send one JSON command over TCP and read one JSON reply."""
    payload = {"type": command_type, "params": params or {}}
    token = read_token()
    if token:
        payload["token"] = token
    with socket.create_connection((HOST, resolve_port()), timeout=connect_timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(json.dumps(payload).encode("utf-8"))
        buf = b""
        while True:
            try:
                chunk = sock.recv(65536)
            except socket.timeout:
                raise TimeoutError("timeout waiting for Blender response")
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
        if not buf:
            return {"status": "error", "message": "empty response from Blender"}
        return json.loads(buf.decode("utf-8"))


def ping_wait(seconds=90):
    """Poll the addon until it answers a ping or the wait expires."""
    start = time.time()
    while time.time() - start < seconds:
        try:
            reply = send("ping", timeout=3, connect_timeout=2)
            if reply.get("status") == "success":
                return True
        except OSError:
            pass
        time.sleep(1)
    return False


def summarize(reply):
    """Print only the key lines of a reply: BUILD_SUMMARY lines, or the error tail."""
    if reply.get("status") != "success":
        msg = reply.get("message")
        if not isinstance(msg, str):
            msg = json.dumps(msg, ensure_ascii=False)
        print(json.dumps({"status": reply.get("status"), "message": msg[-1500:]}, ensure_ascii=False))
        return
    res = reply.get("result")
    text = ""
    if isinstance(res, dict):
        text = str(res.get("result") or res.get("message") or "")
    elif isinstance(res, str):
        text = res
    lines = [ln for ln in text.splitlines() if "BUILD_SUMMARY" in ln]
    if lines:
        print("\n".join(lines))
        return
    tail_lines = [ln for ln in text.strip().splitlines() if ln.strip()][-8:]
    tail = "\n".join(tail_lines)
    print(tail[-1500:] if tail else json.dumps(reply, ensure_ascii=False)[:800])


def main():
    parser = argparse.ArgumentParser(description="Client for the B3D Bridge (or legacy mcp-for-blender) addon socket.")
    parser.add_argument("cmd", help="Command type: ping / get_scene_info / execute_code / get_viewport_screenshot ...")
    parser.add_argument("--params", help="JSON object string for params")
    parser.add_argument("--code-file", help="Python file whose source is sent as execute_code params.code (UTF-8, BOM stripped)")
    parser.add_argument("--wait", type=float, default=0, help="Wait up to N seconds for the server to come up")
    parser.add_argument("--timeout", type=float, default=300, help="Seconds to wait for the reply (default 300)")
    parser.add_argument("--out", help="Also write the raw reply JSON to this file")
    parser.add_argument("--summary", action="store_true",
                        help="Print only BUILD_SUMMARY line(s) / error tail instead of the full reply")
    args = parser.parse_args()

    if args.wait and not ping_wait(args.wait):
        print(json.dumps({"status": "error", "message": "Blender addon server not reachable"}, ensure_ascii=False))
        return 2

    if args.code_file:
        # utf-8-sig strips a UTF-8 BOM (PowerShell 5 Set-Content / Out-File add one; Blender would raise
        # SyntaxError: invalid non-printable character U+FEFF without this).
        with open(args.code_file, "r", encoding="utf-8-sig") as handle:
            code = handle.read()
        params = {"code": code}
    elif args.params:
        params = json.loads(args.params)
    else:
        params = {}

    try:
        reply = send(args.cmd, params, timeout=args.timeout)
    except (OSError, TimeoutError) as exc:
        print(json.dumps({"status": "error", "message": "%s: %s" % (type(exc).__name__, exc)}, ensure_ascii=False))
        return 2

    text = json.dumps(reply, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
    if args.summary:
        summarize(reply)
    else:
        print(text)
    return 0 if reply.get("status") == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
