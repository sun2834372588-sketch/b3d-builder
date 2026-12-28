# 安装与首次使用（换电脑 / 同事拿到 ZIP 后）

本技能包只含文本与零依赖的 Python 脚本；**真正干活的是本机的 Blender**。
所以“任何人可用”需要两样软件到位：Blender 5.x + 自研插件 `b3d_bridge`（`scripts/b3d_bridge.py`，旧 mcp-for-blender / `blender_mcp` 作兼容回退）。

> **2026-12-25 更新**：`python scripts/blender_env.py setup --yes` 会**优先本地安装** `scripts/b3d_bridge.py`（不联网）→ 启用 → 禁用旧 `blender_mcp` → 保存偏好；之后重启 Blender 即由 b3d_bridge 在 `127.0.0.1:9876` 服务。鉴权 token：`~/.blender-3d-builder/bridge_token`（首启自动生成，`blender_rpc.py` 自动读取）；日志：`~/.blender-3d-builder/bridge.log`；侧栏面板：**B3D Bridge**。
全部步骤不需要 StyleWork 以外的任何账号或 API Key；技能包不内置解释器（Blender 与 Python 用本机已有的）；随包自带自研插件 `b3d_bridge`，第三方 MIT 子集与许可见 `THIRD_PARTY_NOTICES.md`。

## 零、最省事：让技能自己做“首次部署”（推荐）

装好技能后对 AI 说一句“先帮我部署环境”，或自己运行：

```
python scripts/blender_env.py setup
```

向导会按下面 5 步依次处理并逐步验证，每一步失败都会给中文提示：

| 步骤 | 做什么 | 缺失时怎么办 |
|---|---|---|
| 1/5 Python | 检查版本 ≥ 3.8 | — |
| 2/5 Blender | 自动找 Blender（`BLENDER_EXE` → PATH → 常见安装目录） | Windows：先经用户同意后可 `winget` 自动安装 `BlenderFoundation.Blender`；或给官网链接 https://www.blender.org/download/ 装好后重测 |
| 3/5 b3d_bridge 插件 | 检查已安装且已启用 | ①（默认）本地安装 `scripts/b3d_bridge.py` → `addon_enable('b3d_bridge')` → `addon_disable('blender_mcp')` → 保存偏好（不联网）；仅当找不到本地文件时才回退下载官方 addon.py；② 手动：`Install from Disk…` 选 `scripts/b3d_bridge.py` |
| 4/5 本地服务 | 启动 Blender GUI，等 `127.0.0.1:9876` 就绪 | 只开一个 Blender；手动停过服务就在侧栏「**B3D Bridge**」面板点 **Start**（或重启 Blender） |
| 5/5 连通性测试 | `ping` + 一次 `execute_code` 往返（回执：Blender 版本 / 当前场景 / 对象数） | 按提示看 `blender-socket-protocol.md` 排障表 |

结尾出现 `SETUP RESULT: READY ✔` 即部署完成。无人值守可加 `--yes`（每步取默认选项）。

> 没装 Blender 时先别直接 `setup --yes`：先问用户一句「winget 自动安装（联网、下载较大、几分钟）还是官网手动装」，同意后再跑——Blender 缺失时 `--yes` 会调用 winget 安装并自动接受其协议。

**之后每次用前只跑自检**：

```
python scripts/blender_env.py state      # FIRST_RUN: yes/no —— no 表示已做过首次部署，不用再跑 setup
python scripts/blender_env.py check      # 四行 PASS = READY
python scripts/blender_env.py launch --wait 90   # 只差服务离线时：一键拉起 Blender
python scripts/blender_env.py selftest   # 单独重测连通性
```

> 首次部署（`selftest` 成功）会在用户目录写入部署记录 `~/.blender-3d-builder/state.json`。
> 之后**每次新会话** `state` 返回 `FIRST_RUN: no`，技能直接进入建模流程、不再重复首次部署；
> 想重做首次部署（换机器 / 清理后）可以运行 `state --reset`。

> 主路径是随包自带的 **b3d_bridge**（本地安装，不联网）。只有回退到旧插件 mcp-for-blender 时才联网获取官方 `addon.py`
>（可用环境变量 `BLENDER_MCP_ADDON_URL` 指向内部镜像；该源码为 GPL-3.0，在“安装时”获取，不随技能包分发）。

## 一、手动四步（向导不可用/离线时照做）

### 1. 安装 Blender（5.x，建议 5.3+）

- 官方安装包：blender.org → Download
- Windows 默认会装到 `C:\Program Files\Blender Foundation\Blender 5.x\blender.exe`
- macOS：`/Applications/Blender.app`
- Linux：包管理器或官方 tar 包
- 装完先打开一次 GUI，确认能进主界面再关掉

### 2. 安装插件 b3d_bridge（随包自带，优先本地）

| 方式 | 做法 | 适合 |
|---|---|---|
| A. 向导一键装（推荐） | `python scripts/blender_env.py setup --yes`：本地安装 `scripts/b3d_bridge.py` → 启用 → 禁用旧 `blender_mcp` → 保存偏好（不联网） | 大多数人 |
| B. 手动装 b3d_bridge | Blender：`Edit → Preferences → Add-ons → Install from Disk…` → 选 `<技能目录>/scripts/b3d_bridge.py` → 勾选启用「B3D Bridge」→ 重启 Blender | 想自己控制 / 向导不可用 |
| C. 兼容回退（旧 mcp-for-blender） | 仅当 b3d_bridge 无法使用时：`uvx mcp-for-blender install-addon`，或下载仓库 addon.py 手动安装 | 旧环境兼容 |

> 本技能只走本地 socket 服务，**不需要**任何 MCP 客户端；旧 mcp-for-blender 为 GPL-3.0，**不要**把它拷进技能包。

### 3. 把技能包放好

- 草稿卡可直接在 StyleWork 桌面端保存 / 安装为本地技能；ZIP（`skill-exports/blender-3d-builder.zip`）可发给同事
- 想让全团队都能看到并安装：由企业管理员在 StyleWork 里发布到团队技能库（可见范围由平台设置）
- 自己用的话，把 ZIP 解压到任意目录即可，技能里所有脚本只用相对路径 + 环境变量，不依赖作者电脑路径

### 4. 自检 + 启动

```
python <技能目录>/scripts/blender_env.py check
```

输出 4 行 PASS（Python / Blender / b3d_bridge 插件 / 9876 服务在线）= READY。任何一行 TODO，按后面的 `->` 提示做。

服务离线时一条命令拉起：

```
python <技能目录>/scripts/blender_env.py launch --wait 90
```

- 自动按 环境变量 `BLENDER_EXE` → PATH → 常见安装目录 找 Blender（Windows / macOS / Linux 都覆盖）
- 启动 GUI 并轮询 ping，90 秒内就绪返回 0
- 找不到 Blender 时：设置 `BLENDER_EXE=<blender 可执行文件完整路径>`

## 二、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `check` 报 Blender 未找到 | 没装 / 装在非默认目录 | 安装 Blender 5.x；或设 `BLENDER_EXE` 指向 `blender.exe` |
| 插件显示 `not installed` | 没装插件，或装在别的 Blender 版本上 | 跑 `python scripts/blender_env.py setup --yes` 本地装 `scripts/b3d_bridge.py`；或按上面第 2 步 B 手动装；装完重启 Blender |
| 插件显示 `installed but not enabled` | 已安装未勾选 | Blender：Edit → Preferences → Add-ons → 勾选「**B3D Bridge**」（旧回退插件为 “MCP for Blender”） |
| 插件 OK，但服务 `online=False` | Blender 没开；或用 `blender -b` 开的；或手动点过 Stop | `blender_env.py launch`；若手动停过：3D 视图按 `N` → 「**B3D Bridge**」标签 → **Start**（旧回退：「MCP for Blender」→ Start MCP Server）；重启 Blender 也行 |
| 报 token / unauthorized 之类的错误 | 请求没带 token 或 token 文件损坏 | `~/.blender-3d-builder/bridge_token` 由插件自动生成、`blender_rpc.py` 自动读取；删掉该文件后重启 Blender 会重新生成；仍失败看 `~/.blender-3d-builder/bridge.log` |
| 端口被占 / 两个 Blender | 9876 端口同一时间只能一个 Blender 占 | 只开一个 Blender 实例 |
| 换机器后 `ping` 超时 | 防火墙/安全软件拦本地回环 | 放行本机 127.0.0.1:9876（仅本机，不需要对外网开放） |
| 中文界面下建模脚本报节点为 None | 节点名被本地化 | 这是技能里已写明的规则：按 `bl_idname` 找节点（见 `modeling-recipes.md`） |

## 三、首次跑通建议（3 分钟）

1. 先 `python scripts/blender_env.py setup --yes`（或 `launch --wait 90`），再 `check` → 应显示 READY
2. `python scripts/blender_rpc.py ping` → `{"status": "success", "result": {"pong": true}}`
3. 让 AI 按 SKILL.md「工作流程 第 4 步」写 `build_<name>.py` 并用 `run_build.py` 跑（或直接说：“用 blender-3d-builder 技能搭一个 3D 小人”）
4. 看输出目录里的 `<name>_preview.png / .blend / .glb` 是否生成

如仍有问题：看 [连接协议与排障](blender-socket-protocol.md) 的排障表。

## 四、升级说明（2026-12-24.8 起）

- `scripts/b3d_bridge.py` 随包更新后，`python scripts/blender_env.py setup --yes` 会**自动发现“已装但与包内不一致”并本地升级安装**（一次 `blender -b` 探测 + 一次安装），之后重启 Blender 生效（新插件会写 `~/.blender-3d-builder/bridge_port`）。
- 旧 `blender_mcp` 被禁用，仅作兼容回退；`blender_rpc.py` 会自动带 token 并按 `bridge_port` 跟随端口。
- 改完包后跑：`python scripts/selfcheck.py`（`--json` 机器可读）；备份/还原：`python tools/backup.py backup|list|restore <zip> --force`；GLB 粗验：`python scripts/glb_check.py <file.glb>`。
