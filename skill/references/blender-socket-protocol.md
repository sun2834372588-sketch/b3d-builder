# 本地服务协议与排障（b3d_bridge，兼容旧 mcp-for-blender）

> **2026-12-25**：本技能包现用自研插件 **b3d_bridge**（`scripts/b3d_bridge.py`），socket 协议与本文件完全一致；旧 mcp-for-blender 仅作兼容回退。新插件差异：请求顶层需带 `token`（`~/.blender-3d-builder/bridge_token`，`blender_rpc.py` 自动读取并附上）；侧栏面板名为 **B3D Bridge**；日志 `~/.blender-3d-builder/bridge.log`；支持 `get_object_info`。

## 原理

本技能包自带自研插件 **`b3d_bridge`**（`scripts/b3d_bridge.py`，随包本地安装、不联网）：在 Blender GUI 内启动一个 TCP socket 服务（默认 `127.0.0.1:9876`，被占时 9877–9880 并写 `~/.blender-3d-builder/bridge_port`），把收到的命令排到主线程执行。请求顶层需带 `token`（`~/.blender-3d-builder/bridge_token`，`blender_rpc.py` 自动读取并附上）。

> 兼容回退：旧 **mcp-for-blender**（`blender_mcp`，GitHub：ahujasid/mcp-for-blender，GPL-3.0）由「Blender 插件 + MCP 服务端」组成；仅在 `b3d_bridge` 不可用时才回退（协议一致，但请求不需要 token）。本技能不需要 MCP 客户端，也不打包旧插件源码。

```
请求：{"type": "<命令>", "params": {...}, "token": "<b3d_bridge token；旧插件可省>"}
响应：{"status": "success", "result": {...}}
  或  {"status": "error", "message": "..."}          ← message 常是带 traceback 的 JSON 字符串
```

同一个连接可按顺序发多条命令，响应与命令一一对应。发送/接收实现见 `../scripts/blender_rpc.py`（自动读 token 并按 `bridge_port` 跟随端口）。

## 常用命令

| type | params | 说明 |
|---|---|---|
| `ping` | `{}` | 探活：`{"pong": true}` |
| `get_scene_info` | `{}` | 当前场景名、对象数、前 10 个对象、材质数 |
| `get_object_info` | `{"name": "..."}` | 单个对象的变换/材质/尺寸 |
| `execute_code` | `{"code": "..."}` | 在 Blender 主线程执行 Python；返回捕获到的 stdout；异常返回 `exception_type/message/traceback` |
| `get_viewport_screenshot` | `{"filepath": "...", "max_size": 1000}` | 视口截图存盘（见下方注意事项） |
| `export_scene` | `{...}` | 旧 mcp 插件自带封装；b3d_bridge 里直接在 `execute_code` 里用 `bpy.ops.export_scene.gltf` |

`execute_code` 就是本技能的全部生产力：建模、材质、渲染、保存、导出都在一段脚本里完成。

## 启动与停止

- 插件偏好里 `auto_start_server` 默认开启：**启动 Blender GUI 后约 1 秒内服务就绪**。
- 若用户在侧栏面板（**B3D Bridge**）里手动点过 Stop，需要点 **Start** 或重启 Blender 才会恢复。
- **后台模式（`blender -b`）不会启动服务**（插件主动拒绝）——必须用 GUI 实例。
- 同一时间只有一个 Blender 能用 9876 端口（被占时 b3d_bridge 自动协商 9877–9880 并写 `bridge_port`）。
- 只需 Python 标准库；Windows/macOS/Linux 通用。

## 已验证的行为（Blender 5.3.1，2026-12 实测）

- `bpy.ops.wm.read_homefile(use_empty=True)`、`bpy.ops.wm.open_mainfile(...)` 之后 **socket 服务仍存活**，可继续发命令；因此"每轮重置为空场景再整份重跑"是可行做法。
- `execute_code` 运行在 `bpy.app.timers` 回调里，但插件用 `temp_override(window, area, region)` 包了上下文：**常用 `bpy.ops.*` 可用**（`primitive_*_add`、`transform_apply`、`object.shade_auto_smooth`、`wm.save_as_mainfile`、`render.render`、`export_scene.gltf`、`screen.screenshot_area` 等均实测通过）。
- `render.render(write_still=True)` 会占住主线程直到渲完（1080×1350 EEVEE 约几秒；含 45,000 根毛发曲线约 3–4 秒级）。
- 新增的空 `read_homefile(use_empty=True)` 场景：`bpy.data.filepath == ""`、`bpy.data.is_dirty == False`。

## 注意事项（踩过的坑）

1. **中文界面节点名会本地化**：`mat.node_tree.nodes.get("Principled BSDF")` 返回 `None`，节点实际叫“原理化 BSDF”。
   → 一律按类型查找：`next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')`；
   World 的 Background 节点同理（`ShaderNodeBackground`）。Input socket 名（`Base Color`、`Roughness`、`Emission Color`、`Emission Strength`、`Sheen Weight`…）仍是英文标识，可照用。
2. **`get_viewport_screenshot` 的 offscreen 结果可能不可信**：计时器上下文里 `region_3d.view_matrix` 可能未刷新（画面像从很远看，模型缩成一点）；窗口最小化时 `screen.screenshot_area` 也只返回上一帧旧画面。
   → **拿 `render.render` 输出的 PNG 做验收**，不要用视口截图判断对错。
3. **渲染/构建阻塞**：`--timeout` 给足（执行完整建模+渲染用 `--timeout 280`）；超时多为脚本死循环或 Cycles 回退。
4. **重名叠加**：不重置场景就重跑脚本会得到 `KIT_Body.001` 之类副本。每轮先 reset。
5. **错误格式**：`execute_code` 失败时 `message` 是一段 JSON 字符串（含 `exception_type`、`message`、`traceback`），先看 traceback 最后一行定位。
6. **保存后出现 `.blend1` 备份**：交付前清理；`save_as_mainfile` 会把当前会话切换到你保存的新文件。
7. **超长路径/深目录**：Windows PowerShell `Expand-Archive` 遇到深层目录可能失败；下载/解压这类事用 Python `zipfile` 更稳。

## 排障表

| 症状 | 可能原因 | 处理 |
|---|---|---|
| `ConnectionRefusedError` / WinError 10061 | Blender 没开、服务没起、端口被改 | 启动 Blender GUI，`ping --wait 90`；确认侧栏「**B3D Bridge**」面板在运行（旧回退：「MCP for Blender」） |
| 报 token / unauthorized | 请求未带 token 或 token 文件损坏 | `~/.blender-3d-builder/bridge_token` 由插件生成、`blender_rpc.py` 自动读取；删掉该文件重启 Blender 重新生成；看 `~/.blender-3d-builder/bridge.log` |
| ping 成功，但脚本报 `'NoneType' object has no attribute 'inputs'` | 中文界面按名字找节点失败 | 改按 `bl_idname` 找节点 |
| `Object 'X' cannot be selected because it is not in View Layer` | 当前文件不是预期场景（用户切换了文件/场景） | 先 `get_scene_info` 重新确认；按当前实际对象写脚本；别动用户文件 |
| 命令返回 `status: error` 且含 traceback | 建模脚本自身异常 | 读 traceback；常见为空对象、属性名/枚举值在不同版本有差异 → 用 try/except 包可选属性 |
| 渲染很久 / 超时 | 场景过大、毛发过多、回退到 Cycles | 提高 `--timeout`；减少 strands/分辨率；确认引擎是 `BLENDER_EEVEE` |
| glTF 导出报错 | 对象不是网格或参数不兼容 | `export_scene.gltf(filepath=..., export_format='GLB', export_apply=True, use_selection=False)`；包 try/except 并打印 traceback |
| 连上但模型不在预期位置 | `region_3d`/视口状态或文件被切换 | 用渲染图验收；重设 `view_location/view_distance/view_rotation` |

## 许可说明

- `b3d_bridge`（`scripts/b3d_bridge.py`）为本技能包自有 MIT 代码（见包根 `LICENSE.md`）。
- 旧 `mcp-for-blender` 为 GPL-3.0：仅作兼容回退，只通过它公开的本地 socket 协议发送 JSON 指令，不复制其源码进技能包。
