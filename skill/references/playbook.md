# blender-3d-builder · 细节手册（playbook）

> 主文件 `SKILL.md` 只留“必须做”的短清单；模板、命令、阈值、格式都在这里。
> 配套版本：`rules_version: 2026-12-24.12`（selfcheck 第 1 步会校验这一行与 SKILL.md 顶部一致）。

## 1. 状态卡模板（普通消息文本，直接按行发）

> **首选：用命令生成（与状态页同源、永不走样）**：`python <技能目录>/scripts/status_page.py card` → 直接打印「状态卡」文本（已就绪 / 还差几步 + 下一步），复制粘贴即可。下面是它的输出形态（默认精简版）：
```
🔌 blender-3d-builder · 联通自检　✅ 已就绪
✅ Python 3.11.15　✅ Blender 5.3.1　✅ 插件（b3d_bridge） 已启用　✅ 本地服务 127.0.0.1:9876 在线　✅ 连通性往返 pong
配置进度 ██████████ 5 / 5 · 全部就绪，可以开工
怎么用：发我一张参考图，或一句话描述，我会在 Blender 里搭好并交付 .blend + .glb + 渲染预览图
状态页：http://127.0.0.1:8765/（右侧边栏）
```
> 未就绪时 `card` 自动给出：`⏳ 未就绪 · 还差 N 步` + 未通过项（❌/⚪）+ 部分进度条 + `下一步 · …`。
> 需要逐项展示时（可选）再用下面的**详细版**：

**状态卡 A · 已就绪（详细版）**
```
🔌 blender-3d-builder · 联通自检　✅ 已就绪
✅ Python 3.11.15　　✅ Blender 5.3.1
✅ b3d_bridge 插件 已启用　　✅ 本地服务 127.0.0.1:9876 在线
✅ 连通性往返 pong　　✅ 首次部署记录 已完成
配置进度 ██████████ 5 / 5 · 全部就绪，可以开工
怎么用：发我一张参考图，或一句话描述，我会在 Blender 里搭好并交付 .blend + .glb + 渲染预览图
```

**状态卡 B · 未就绪（还差几步）**
```
🔌 blender-3d-builder · 联通自检　⏳ 未就绪 · 还差 3 步
✅ Python 3.11.15　　✅ Blender 5.3.1
❌ b3d_bridge 插件 · 未安装　　❌ 本地服务 127.0.0.1:9876 · 未连
⚪ 连通性往返 · 待测试　　⚪ 首次部署记录 · 未完成
配置进度 ████░░░░░░ 2 / 5
下一步 · ③ 安装 b3d_bridge 插件：本地安装 scripts/b3d_bridge.py → 启用 → 禁用旧 blender_mcp（不联网，约 10 秒）
```
随后用 `question` 卡片给选项：`继续安装` ／ `暂不安装 · 给手动步骤`。

**状态卡 C · 安装/启动失败**
```
🔌 blender-3d-builder · 联通自检　⚠️ 未成功
<哪一步失败>：<一句话原因>
手动处理：<1–2 步，详见 references/installation.md>
处理完回我一句「好了」，我马上重测连通性
```

说明：`selftest` 通过会写部署记录 `~/.blender-3d-builder/state.json`；`state --reset` 可重做首次部署。
5 个检查项的固定叫法：**Python / Blender / 插件（b3d_bridge）/ 本地服务 / 连通性往返**（状态页步骤条同名）。

## 2. 进度播报（对话里，每次建模都做）

每个节点一行（只写当前步；下一步开头可用 ✅ 回带上一步）：

```
⏳ 使用中 · 3 / 6 · 正在执行文件 → run_build.py build_xmas_cake.py（execute_code）
```

| # | 节点名 | 典型 detail |
|---|---|---|
| 1 | 思考 · 读图分析 | 识别到〈对象〉、拆成 N 组部件 |
| 2 | 开始执行 · 写入文件 | `build_<name>.py`（行数） |
| 3 | 正在执行文件 | `run_build.py build_<name>.py --name <name> --out-dir …` |
| 4 | 渲染预览 | `<name>_preview.png`（分辨率） |
| 5 | 导出 GLB | `<name>.glb` |
| 6 | 交付 | 预览图 + 文件清单 + 说明 |

- 对话卡片是消息，不能原地刷新——进度是“每节点一条新消息”，无秒级动画
- 快速任务（< 30 s）可合并成「开始」一条 +「完成」一条
- 3→6 节点 `run_build.py` / `B.finish` 会自动写状态页，不必手敲 `status_page.py set`

## 3. 右侧实时状态页（127.0.0.1:8765）

```bash
python <技能目录>/scripts/status_page.py serve --detach   # 幂等；回执带 url
python <技能目录>/scripts/status_page.py set --new --stage 1 --state running --label "思考 · 读图分析" \
       --detail "识别到小屋 · 8 组部件" --name tudor_house --out-dir "<工作区>/tudor-house-demo" --log "读图完成"
python <技能目录>/scripts/status_page.py set --sub "3/10 贴窗格"        # 细进度（可空串清除）
python <技能目录>/scripts/status_page.py set --stage 2 --label "开始执行 · 写入文件" --detail "build_tudor_house.py（128 行）"
python <技能目录>/scripts/status_page.py set --stage 6 --state done --label "交付 · 完成" --summary '{"objects":486}'
python <技能目录>/scripts/status_page.py reset            # 回「待命」（历史保留）
python <技能目录>/scripts/status_page.py restart          # 重启（改了 status_page.py / blender_env.py 后必须）
python <技能目录>/scripts/status_page.py card             # 从真实状态打印「状态卡」文本（与状态页同源）
python <技能目录>/scripts/status_page.py stop
```
- **状态卡同源**：`status_page.py card` 直接按当前真实探测结果打印状态卡（就绪 / 还差几步 + 下一步）→ 模型不用手写、不走样
- 状态页版本 `STATUS_VERSION = "st-1.1"`（独立于 SKILL.md 的 `rules_version`）；`/api/ping` 回 `{"ok":true,"version":"st-1.1"}`，`ensure_detached()` 发现旧版本进程会自动 kill+重启
- 打开/顶到前台：`stylework_browser` → `list` → 有 8765 tab 就 `select`，否则 `open` URL；每回合开始 + 每节点 `set` 后都做
- 页面：5 项联通灯 + 五步步骤条（Python / Blender / 插件 / 本地服务 / 连通性往返）+ 怎么用 + 当前任务（6 步时间线、细进度条、日志、BUILD_SUMMARY 摘要 chips、预览缩略图 `/preview.png`）+ 最近任务历史（最多 6 条）+「其他会话正在跑」列表
- 推送：长轮询 `/api/wait?since=<ver>&timeout=20`（后台 0.8 s 巡检，有变化立即返回）；断线自动重试并在页面顶部显示“服务连不上 → 立即重试”
- **版本自检**：`/api/ping` 回 `{"ok":true,"version":"st-1.1"}`（状态页自己的 `STATUS_VERSION`，与 rules_version 解耦）；`ensure_detached()`（run_build 每轮会调）发现端口上是旧版本进程 → 自动 kill 并重启；也可手动 `restart`
- **多会话隔离**：`set --owner <会话/目录名>`（`run_build.py` 自动传：`--owner` 默认 env `B3D_TASK_OWNER` 或当前目录名）。当前任务是别的 owner 在跑时再 `--new` → 旧任务不丢，进「其他会话正在跑」列表（`others`，保留 4 条）
- 状态文件：`~/.blender-3d-builder/status.json`（`state/stage/label/detail/name/log/sub/summary/outDir/startedAt/elapsed/history/owner/others`）
- `run_build.py` 会自动 ensure 服务（没开就 `serve --detach`），不用手动先起

## 4. run_build.py（推荐入口）

```bash
python <技能目录>/scripts/run_build.py build_<name>.py --name <name> --out-dir "<工作区>/<name>-demo" [--timeout 420] [--no-check] [--owner <会话>] [--views three|none]
```
依次做：ensure 状态页（旧版本自动重启）→ `api_set(new, stage 3 running, owner)` → 把脚本送进 Blender（默认注入 `B3D_VIEWS=three` → 不传 `views` 也会出 3 张多视角；`--views none` 关掉）→ 超时/离线 → 自动 `launch` 一次或等 2 s → **重试一次** → 抓 `BUILD_SUMMARY` 打印 → 老脚本没写状态就补 `stage 6 done` → 对 `<out-dir>/<name>_preview.png` 跑 `check_render.py` 打印 `CHECK_REPORT`。
输出行：`BUILD_SUMMARY {...}`、`CHECK_REPORT {...}`（失败时 `RUN_FAILED {...}`，退出码 1）。

## 5. b3d_lib 速查（build 脚本里 `import b3d_lib as B` + `importlib.reload(B)`）

```python
import sys, importlib
sys.path.insert(0, r"<技能目录>/scripts")
import b3d_lib as B
importlib.reload(B)          # Blender 进程会缓存旧模块 → 必须 reload
B.reset()                    # 删对象 + orphans_purge
P = B.preset_materials()     # wood/wood_dark/snow/stone/gold/glow/glass/red/green/blue/white/black
B.box("Wall", (0,0,0.5), (2,1.5,1), P["wood"], bevel=0.05)
B.cyl / B.cone / B.sphere / B.torus / B.limb(p1,p2,r) / B.tube([(x,y,z,r),...]) / B.text(...) / B.loft(rings,mat) / B.prism(pts_xz,y0,y1,mat)
for k,(x,y,a) in enumerate(B.around(8, 0.9)): B.cyl(f"Post{k}", (x,y,0.3), 0.03, 0.4, P["gold"])   # 环形阵列
for (x,y) in B.grid(3, 2, 0.4, 0.5): ...                                                            # 窗格阵列
B.image_material("Tex", r"...png")                                                                    # 贴图材质
B.apply_spec(spec_dict)                                                                               # 规格驱动（见 §9）
B.studio_lights((0,0,0.6), scale=1.0)   # 主/辅/轮廓三灯 + 世界色
B.frame_scene(az_deg=-28, el_deg=24, lens=55)     # 按包围盒自动取景；或 B.camera(loc, target, lens)
B.progress(2, 5, "贴窗格")                        # 细粒度进度 → 状态页 sub
B.finish("name", r"<out_dir>", res=(1200,1200), samples=64, views="three")
```
`B.finish` 自动完成：写状态（4 渲染预览 → 5 导出 GLB → 6 交付·完成 + `summary`）→ 存 `_scene.blend` → 渲染 `_preview.png` → 导出 `.glb` → 复制 `_preview_vN.png`（**只保留最近 3 版**）→ 删 `.blend1` → 写 `<name>_README.txt` 并打包 `_package.zip`（README+blend+png+vN+glb+视角图）→ `views="three"`（或 env `B3D_VIEWS=three`）时渲染 `_view_left34/_side/_top.png` → `B.progress` 细进度 → `BUILD_SUMMARY`。
- `B.text(..., font_path=None)`：含中文时**自动加载系统 CJK 字体**（Windows msyh.ttc / simhei.ttf），不再只能英文；`apply_spec` 的 `text` 项可传 `font_path`
- `B.set_status_enabled(False)` 可让本次调用不写状态（冒烟测试用）；`B.progress(i, n, "文字")` → 状态页「细进度 i / n」
- **细进度自动化 `B.stage(...)`**：`with B.stage("墙体", total=8): ...` 期间，每建 1 个对象（box/sphere/cyl/cone/torus/limb/tube/loft/prism/text）自动写一次状态页细进度，不用手动 `B.progress`；`total` 可省（→ 显示「细进度 · 墙体 × N」）；`every=2` 每 2 个对象写一次
- `run_build.py` 跑完还会打印 `GLB_CHECK {...}`（`scripts/glb_check.py` 读 GLB 头：magic/version/length/meshes/BIN chunk）

## 6. 防单次生成触顶（按优先级）

1. **必须用 `b3d_lib`**：场景脚本只写“部件+参数”，目标 ≤ 150 行；不要重写辅助函数
2. **两步法**：V1 最小可跑版 ≤ 120 行 → `B.finish` 出图 → V2 用 `edit` 分批加细节（每批 ≤ 100 行）
3. **单次输出限量**：一次 `write` ≤ 120 行；思考只写 1–3 句计划
4. **回执从简**：只报 `BUILD_SUMMARY` / `CHECK_REPORT` 关键值
5. **已触顶的旧会话**：别只发「继续」→ 开新会话，或发「先只写 ≤80 行最小版：<轮廓>，立刻写文件并执行 `B.finish`；细节下一轮加」；或换输出上限更大的模型

## 7. 质检（check_render.py）

```
python <技能目录>/scripts/check_render.py <preview.png>    # 输出 CHECK_REPORT {...}
```
指标与阈值（`verdict = fail | warn | pass`）：

| check | 通过条件 | 不通过提示 |
|---|---|---|
| `not_blank` (fail) | `std_lum ≥ 6` | 纯色/空白：查相机是否对着主体、灯是否开了 |
| `exposure` (warn) | `mean_lum 30–240` 且 `over_frac ≤ 0.14` 且 `dark_frac ≤ 0.35` | 降主光/曝光或发光 strength；或加灯/调亮世界光（雪景/白底等高调场景 `over_frac` 略高属正常，可忽略） |
| `subject_present` (fail) | `subject_frac ≥ 0.04`（与角落背景色差 > 84 的像素占比） | 主体太小/与背景太接近 |
| `subject_center` (warn) | `|center_x| ≤ 0.25` 且 `|center_y| ≤ 0.28` | 用 `B.frame_scene` 重新取景 |
| `not_clipped` (warn) | `edge_margin ≥ 0.008` | 相机拉远（fits 调大） |
| `contrast` (warn) | `std_lum ≥ 12` | 减辅光/提主光，或加材质对比 |

数字过完再看图（多模态）：对照上一轮问题清单逐条核对。`views="three"` 出 3 张多视角便于判断侧面/俯视问题。
（`check_render.read_png` 纯标准库解 8/16-bit 灰度/RGB/RGBA 非隔行 PNG；遇到调色板/隔行 PNG 会尝试用 PIL 兜底，没装 PIL 时抛原异常——自家 Blender 渲染的 PNG 不受影响。）

**参考图 vs 渲染图 并排评审**（有参考图时做）：
```
python <技能目录>/scripts/review_pair.py <ref.png> <render.png> <out_pair.png> [--h 640]
→ REVIEW_IMAGE {"out": "...", "w": ..., "h": ...}
```
把 `out_pair.png` 交给会看图的工具/模型，按固定 4 问逐项回答（不要只给总分）：
1. 主体类别/姿态是否一致；2. 部件清单逐项 ✓/✗（缺了哪个、多了哪个）；3. 主色/点缀色是否一致；4. 比例/构图是否一致 → 结论「可交付 / 需改（列点）」

## 8. 交付清单

- 上传 `_preview.png` 并内嵌（`file_upload`）
- 列出：`<name>_scene.blend` · `<name>_preview.png` · `<name>_preview_vN.png` · `<name>.glb` · `<name>_package.zip` · `<name>_view_{left34,side,top}.png`
- `.blend1` 已由 `finish` 清理；`status_page.py reset`
- 边界：GLB 只含网格+材质（曲线/修改器/灯光/相机以 .blend 为准）；单图 = 概念/展示级
- 给 1–2 个下一步（换色 / 加细节 / 多视角 / 动画）

## 9. 规格驱动 apply_spec（大场景压缩脚本）

```python
B.apply_spec({
  "materials": {"stone2": {"color": "#6b7280", "rough": 0.9}, "glow2": {"color": "#ffd93b", "emission": "#ffc233", "strength": 1.2}},
  "parts": [
    {"type": "box",    "name": "Base", "center": [0,0,0.25], "size": [1.6,1.6,0.5], "mat": "wood", "bevel": 0.05},
    {"type": "cyl",    "name": "Tower", "center": [0.8,0,0.9], "radius": 0.35, "depth": 1.8, "mat": "stone2", "bevel": 0.03},
    {"type": "cone",   "name": "Roof", "center": [0.8,0,2.2], "r1": 0.5, "r2": 0.05, "depth": 0.8, "mat": "red"},
    {"type": "sphere", "name": "Ball", "center": [0,0,1.2], "scale": [0.3,0.3,0.3], "mat": "snow"},
    {"type": "torus",  "name": "Ring", "center": [0,0,0.5], "major": 0.5, "minor": 0.03, "mat": "gold", "rot": [1.5708,0,0]},
    {"type": "limb",   "name": "Pole", "p1": [0,0,0], "p2": [0,0,1], "radius": 0.02, "mat": "wood"},
    {"type": "tube",   "name": "Pipe", "pts": [[0,0,0,0.03],[0,0.5,0.3,0.02],[0,1,0.6,0.01]], "mat": "gold"},
    {"type": "prism",  "name": "Gable", "pts": [[-0.5,1.0],[0.5,1.0],[0,1.4]], "y0": -0.05, "y1": 0.05, "mat": "wood"},
    {"type": "loft",   "name": "Cone2", "rings": [[[0.5,0,0.5],[0,0.5,0.5],[-0.5,0,0.5],[0,-0.5,0.5]], [[0.2,0,0.9],[0,0.2,0.9],[-0.2,0,0.9],[0,-0.2,0.9]]], "cap_top": true, "mat": "gold"},
    {"type": "text",   "name": "Sign", "text": "SHOP 中", "center": [0,-0.3,1.0], "size": 0.2, "mat": "gold"}
  ],
  "group": {"origin": [0,0,0.66], "yaw": -14},      # 可选：整体平移+偏航
  "lights": "studio", "world": {"color": [0.0045,0.012,0.052], "strength": 0.8},
  "camera": {"az": -28, "el": 24, "lens": 55}
})
```
也可以 `B.apply_spec(r"spec.json")` 读 JSON 文件。`text` 含中文会自动加载系统 CJK 字体（或传 `font_path`）。

## 10. 元维护

- **一键全量自检**：`python <技能目录>/scripts/selfcheck.py` → 必须 `SELFCHECK_OK {...}`；`--json` 只打一行 `SELFCHECK_JSON {"summary":…,"steps":[…]}`（机器可读）；`--fast` 跳过 run_build。8 步：py_compile + **文档版本一致**（SKILL.md `rules_version` = 本页「配套版本」，且两文件里没有旧版本引用）→ check → selftest → **token 负向（无/错 token 必须被拒）** → smoke_test → 状态页（版本一致 + ready）→ run_build 小场景（apply_spec / loft / 中文 text / 多视角 + `GLB_CHECK` + `D.compare_reference` 剪影比对）→ `tests/run_tests.py`
- **Vendor 参考**：`references/vendor/README.md` 记录了 `hard-surface`、`blender-image-to-3d` 两份 MIT 上游参考的来源/许可/何时读——**只作离线参考，不逐篇读**（占上下文）
- **备份/还原**：`python <技能目录>/tools/backup.py backup [--note "…"]` → `~/.blender-3d-builder/backups/blender-3d-builder-<ts>.zip`；`list` 列出；`restore <zip> --force`（先自动 pre-restore 安全备份再解压）
- **单测**：`python <技能目录>/tests/run_tests.py`（纯 Python，不依赖 Blender：check_render 阈值/解码、review_pair 拼图、status_page 状态机/多会话/history/sub）
- 改 `SKILL.md` / playbook 后：bump 顶部 `rules_version`，并在 `CHANGELOG.md` 加一行；改 `status_page.py` 后 `status_page.py restart`（或等 `ensure_detached` 自动发现旧版本重启）
- 安全：`blender_rpc.py` 只允许回环地址（非 127.0.0.1/localhost 会拒绝启动；确需远程设 `BLENDER_ALLOW_REMOTE=1`）；b3d_bridge 要求请求带 `token`（`~/.blender-3d-builder/bridge_token`）；请求 ≤ 4 MB、队列 32、空连接 12 s 自动断、日志 512 KB 轮转（`.1`）
- 端口：b3d_bridge 默认 9876，被占时自动 9877–9880 并写 `~/.blender-3d-builder/bridge_port`；`blender_rpc.resolve_port()` 每次发送时按 `B3D_BRIDGE_PORT → BLENDER_PORT → bridge_port 文件 → 9876` 重算（客户端自动跟随）
- **`b3d_detail` / `fine/` 只能在 Blender 内调**（`execute_code` 里）——它们依赖 numpy（Blender 自带 OK，系统 Python 不行）；Playbook 写明：低密度网格会提示 `low vertex density` → 先 `bake_maps` 曲率图或把主体分段加密
- **others 多会话**：压栈按 `name+owner` 去重；条目 >10 分钟没更新标 `stale`（页面显示「可能已结束」）
- `manifest.json` 保持原字段未动（宿主 schema 未知，未冒险加字段）；版本信息以 `SKILL.md` 的 `rules_version` + `CHANGELOG.md` 为准
- 交付清单含 `<name>_README.txt`（也在 `_package.zip` 内）；`_preview_vN.png` 只留最近 3 版

## 硬表面 / 展示级出图（b3d_detail · EL4CTEO MIT 脚本）

所有工具都在 `scripts/fine/`，在 build 脚本里 `import b3d_detail as D` 后调用；每个调用返回 dict 并打印一行 `DETAIL {...}`。

| 工具 | 调用示例 | 说明 |
|---|---|---|
| apply_stack | `D.apply_stack(["KIT_Body"], preset="render", width=0.008, segments=4, cutters=["Cutter1"], apply=True)` | 安装 HS_ 前缀修改器栈（布尔→Bevel→WeightedNormal）；preset=`midpoly`/`subd`/`render`；重跑幂等；对象自身已有 bevel 时别重复叠 |
| gn_builder | `D.gn_builder(spec={...}, apply_to="KIT_Body")`；`D.gn_builder(describe_types=["GeometryNodeSetShadeSmooth"])` | 用 JSON spec 建 geometry/shader/compositor 节点树并挂为修改器；返回 ok/tree/nodes/links/evaluated/modifier |
| turntable | `D.turntable(["KIT_Body", ...], rig="studio", frames=1, lens=85.0, backdrop=False, elevation=15.0)` | 建 `LD_Lookdev` 集合：LD_Pivot / LD_Cam / LD_Key / LD_Fill / LD_Rim；rig=`studio`/`hdri`/`both`（hdri 需 .exr 路径）；frames=1 静帧；backdrop=True 会加展台网格（导出 GLB 前关掉或不导） |
| camera_frame | `D.camera_frame(objects=["KIT_Body"], create="B3D_FrameCam", activate=True, lens=50.0)` | 新建并激活相机并把主体框入安全区（返回 pass / fill / bounds）；或传 camera="<name>" 只做校验 |
| auto_retopo | `D.auto_retopo(["Sculpt"], method="decimate", tris=400)` | 生成 `<obj>_low` 副本并隐藏源对象（源名在返回 objects.<name>.low）；method=quadriflow/decimate/planar；quadriflow 可能慢 |
| uv_pack | `D.uv_pack(["Mesh"], method="smart")` | 重展/打包 UV（smart / seams / …） |
| texel_density | `D.texel_density(["Mesh"], res=1024, set=256)` | 设定纹素密度（px/m） |
| qa_check / smart_material / bake_maps | `D.qa_check(objects=[...])` / `D.smart_material([...], wear=0.45, grime=0.35, dust=0.25)` / `D.bake_maps(low=[...], high=[...])` | 质检 / 做旧材质层 / 贴图烘焙 |

**硬表面件推荐顺序**：搭件 → 建布尔切割体 → `D.apply_stack(...)` → 紧固件阵列（bpy 循环或 `gn_builder`）→（可选）`D.smart_material` → 出图/导出。

**展示级静帧**（和 `b3d_lib.studio_lights()/frame_scene()` 二选一，别叠加）：
```python
import b3d_detail as D, bpy
D.turntable(["KIT_Body", "KIT_Roof"], rig="studio", frames=1, lens=85.0, backdrop=False, elevation=15.0)
D.camera_frame(objects=["KIT_Body", "KIT_Roof"], create="B3D_FrameCam", activate=True, lens=50.0)
sc = bpy.context.scene
sc.render.filepath = r"<OUT_DIR>/<name>_preview.png"
bpy.ops.render.render(write_still=True)
```
说明：`turntable` 把 `sc.camera` 指到 `LD_Cam`；随后 `camera_frame(activate=True)` 会改指 `B3D_FrameCam`（fit 更紧），两者选一即可。`B.finish()` 自己会建相机灯光并渲染，若已用 turntable/camera_frame 自行出图，就别再让 finish 重复布景。

**gn_builder 实测可用示例（SetShadeSmooth）**：
```python
spec = {"name": "B3D_GN_Smooth", "tree": "geometry",
        "inputs": [["Geometry", "GEOMETRY"]], "outputs": [["Geometry", "GEOMETRY"]],
        "nodes": {"smooth": ["GeometryNodeSetShadeSmooth", {}, {"Shade Smooth": True}]},
        "links": [["in.Geometry", "smooth.Geometry"], ["smooth.Geometry", "out.Geometry"]]}
D.gn_builder(spec=spec, apply_to="KIT_Body")
```

## 参考图剪影比对（compare_reference · 自有 MIT 模块 scripts/fine/reference_compare.py）

用途：把“像不像参考图”变成可量化的验收——参考图 vs 当前模型剪影叠图 + IoU + 宽高比。

```python
import b3d_detail as D
r = D.compare_reference(
    ref=r"<REF_IMAGE_PATH>",          # 参考图（PNG/JPG；透明底/纯色底可自动抠剪影）
    objects=["KIT_Body", "KIT_Head"], # 只测这些网格（None=场景全部 MESH）
    camera=None,                        # None=场景当前相机；或传相机对象名
    mask=r"<MASK_PNG_PATH>",           # 可选：复杂背景时给白底黑身剪影掩码（white=主体）
    iou_min=0.75,                       # 阈值：剪影 IoU 下限
    aspect_tol=0.08,                    # 阈值：包围盒宽高比偏差上限（8%）
    out_dir=r"<OUT_DIR>", tag="hero",   # 生成 <OUT_DIR>/hero_compare.png
)
print(r["pass"], r["iou"], r["aspect_ref"], r["aspect_model"], r["hint"])
```

返回字段：`ok / pass / verdict / iou / iou_min / aspect_ref / aspect_model / aspect_delta / aspect_tol / ref_source / ref_bbox / model_bbox / camera / board / hint`。

做法：①用 Workbench `FILM_TRANSPARENT` 从相机渲出当前模型剪影（按 `objects` 临时隐藏其它网格，完成后恢复引擎/分辨率/相机/隐藏状态）；②参考剪影：显式 `mask` 文件 > 图像 alpha > 边缘泛洪抠纯色背景（`bg_tol`，默认 0.06，日志里 `ref_source` 会写明用的哪种）；③两边各自裁到包围盒并重采样到 320×320 后算 IoU；另比包围盒宽高比；④输出 4 格对比板 `参考原图 | 参考剪影 | 模型剪影 | 叠图（红=仅参考，绿=仅模型，黄=重合）`。

判定：`iou >= iou_min` 且 `aspect_delta <= aspect_tol` 才 `pass`；否则 `hint` 指出是轮廓不匹配、还是宽高比偏差多少。

实测（Blender 5.3.1）：同一相机渲出的参考图自比对 → `iou 0.9768, aspect_ref 1.6087, aspect_model 1.6049, aspect_delta 0.0023 → pass`；把方体 Z 压到 0.35 后再测 → `iou 0.7195 (<0.8), aspect_model 2.0155, aspect_delta 0.2529 → fail`，hint=`iou 0.720 < 0.800: silhouette/proportion mismatch vs reference; aspect 2.016 vs ref 1.609 (delta 25.3% > 8.0%): fix width/height ratio`。

注意：复杂背景照片（如带网格墙面的实拍参考）自动泛洪可能抠不干净——先用 `mask=` 传剪影掩码；`bg_tol` 可在 0.03–0.12 间调；参考图与模型渲染宽高比不同也会体现在 `aspect_delta`，建议保持参考相机/裁剪一致或只看 `iou` 趋势。

## b3d_hardsurface 硬表面积木（自有 MIT：scripts/b3d_hardsurface.py）

在 build 脚本里 `import b3d_hardsurface as HS`，与 `b3d_lib` 混用；所有函数返回创建的 bpy 对象列表，子件命名 `<name>_rivet_NN` / `<name>_bolt_NN` / `<name>_ring_NN`，材质传 `B.material(...)` 得到的 bpy 材质。

| 函数 | 签名（常用参数） | 产出 |
|---|---|---|
| `HS.annulus` | `(name, center=(0,0,0), r_out=0.35, r_in=0.22, thickness=0.06, mat=None, axis="Z", segments=64, bevel=0.008, bevel_segs=2)` | 带厚度与倒角的平环（法兰盘/内衬环） |
| `HS.flange_ring` | `(name, center, normal="-Y", r_in=0.22, r_out=0.35, thickness=0.06, rivets=8, rivet_r=0.05, rivet_h=0.045, rivet_at=None, phase_deg=0.0, mat=None, axis=None, segments=64, bevel=0.008, rivet_radial_offset=None)` | 平环 + 均匀分布在朝外端面上的半球铆钉（`rivet_at` 可指定铆钉环半径，默认 `(r_in+r_out)/2`） |
| `HS.bolt_ring` | `(name, center, axis="Z", radius=0.55, count=6, bolt_r=0.06, bolt_h=0.06, mat=None, radial=True, start_deg=0.0, embed=0.004, bevel=0.008, vertices=28)` | 螺栓头阵列。`radial=True`：腰环径向朝外（只支持 axis=Z/-Z；角度从 +X 向 +Y）；`radial=False`：沿轴向凸出的平面螺栓圈 |
| `HS.collar_stack` | `(name, center, axis="Z", radius=0.083, count=4, pitch=0.123, ring_h=0.028, ring_extra=0.012, mat=None, bevel=0.006, vertices=48)` | 沿轴等距叠放的凸起环箍（伸缩腿管/手柄/桅杆） |
| `HS.hex_cap` | `(name, center, axis="Z", radius=0.23, depth=0.11, mat=None, bevel=0.012, vertices=6)` | 六角帽/螺母/王冠块（平面+倒角） |

示例（fig 2 潜水头盔机器人）：
```python
import b3d_lib as B, b3d_hardsurface as HS
W = B.material("clay_white", (0.78, 0.78, 0.765), rough=0.45)
HS.flange_ring("PortFlange", center=(0, -0.35, 1.25), normal="-Y", r_in=0.20, r_out=0.34, thickness=0.07, rivets=8, rivet_r=0.05, rivet_h=0.05, mat=W)
HS.bolt_ring("WaistBolts", center=(0, 0, 0.75), axis="Z", radius=0.545, count=6, bolt_r=0.066, bolt_h=0.075, mat=W, radial=True, start_deg=-60)
HS.collar_stack("LegCollars", center=(-0.2, 0, 0.30), axis="Z", radius=0.083, count=4, pitch=0.123, mat=W)
HS.hex_cap("CrownNut", center=(0, 0.05, 1.98), axis="Z", radius=0.23, depth=0.11, mat=W)
```

实测（Blender 5.3.1，b3d_bridge）：上述 four 调用共创建 20 个 MESH（PortFlange + 8 rivets、6 WaistBolts、4 LegCollars ring、CrownNut），`hs_kit_test.png` 渲染成功 310,612 B；铆钉均匀成圈、螺栓清晰凸出、环箍叠层可见。

参考比对补充：`D.compare_reference(..., mask_out=True)` 可把自动提取的参考剪影另存为 `<out_dir>/<tag>_ref_mask.png` 供人工检查；带阴影的 EEVEE 预览自比对 IoU 只有约 0.65–0.67（参考剪影被阴影/暗部吃掉），所以**阈值只在参考剪影干净（透明底/自带 mask）时有意义**；实拍复杂背景请传 `mask=`。
