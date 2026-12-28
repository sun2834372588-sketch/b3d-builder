# blender-3d-builder · 细节手册（playbook）

> 主文件 `SKILL.md` 只留“必须做”的短清单；模板、命令、阈值、格式都在这里。
> 配套版本：`rules_version: 2026-12-25.10`（selfcheck 第 1 步会校验这一行与 SKILL.md 顶部一致）。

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
随后按缺项走：只缺 `b3d_bridge`（Blender 已装）→ 直接 `setup --yes`，不用问；**缺 Blender 本体** → 先问一句「winget 自动装（联网）/ 官网手动装」再装。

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
python <技能目录>/scripts/status_page.py reset            # 只清自己会话的任务（st-1.2；别的会话任务自动顶上）；--all 才全清；历史保留
python <技能目录>/scripts/status_page.py restart          # 重启（改了 status_page.py / blender_env.py 后必须）
python <技能目录>/scripts/status_page.py card             # 从真实状态打印「状态卡」文本（与状态页同源）
python <技能目录>/scripts/status_page.py stop
```
- **状态卡同源**：`status_page.py card` 直接按当前真实探测结果打印状态卡（就绪 / 还差几步 + 下一步）→ 模型不用手写、不走样
- 状态页版本 `STATUS_VERSION = "st-1.2"`（独立于 SKILL.md 的 `rules_version`）；`/api/ping` 回 `{"ok":true,"version":"st-1.2"}`，`ensure_detached()` 发现旧版本进程会自动 kill+重启
- 打开/顶到前台（桌面端 1.12.4+ 工具为参数式）：`stylework_browser {"action":"list"}` → 有 8765 的页就 `{"action":"select","tabId":"<id>"}`，否则 `{"action":"open","url":"http://127.0.0.1:8765/"}`；每回合开始 + 每节点 `set` 后都做；工具不可用时在回复里贴地址让用户点
- 页面：5 项联通灯 + 五步步骤条（Python / Blender / 插件 / 本地服务 / 连通性往返）+ 怎么用 + 当前任务（6 步时间线、细进度条、日志、BUILD_SUMMARY 摘要 chips、预览缩略图 `/preview.png`）+ 最近任务历史（最多 6 条）+「其他会话正在跑」列表
- 推送：长轮询 `/api/wait?since=<ver>&timeout=20`（后台 0.8 s 巡检，有变化立即返回）；断线自动重试并在页面顶部显示“服务连不上 → 立即重试”
- **版本自检**：`/api/ping` 回 `{"ok":true,"version":"st-1.2"}`（状态页自己的 `STATUS_VERSION`，与 rules_version 解耦）；`ensure_detached()`（run_build 每轮会调）发现端口上是旧版本进程 → 自动 kill 并重启；也可手动 `restart`
- **多会话隔离（st-1.2 起：owner 级 reset + tasks 注册表）**：`set --owner <会话/目录名>`（`run_build.py` 自动传：`--owner` 默认 env `B3D_TASK_OWNER` 或当前目录名）。
  - `status.json.tasks = {owner: 任务快照}`：每次 `api_set` 与 Blender 内 `B.status()/B.progress()` 写入都会刷新本会话快照（`b3d_lib._write_status` 同步）。
  - `reset`（无 owner 参数/CLI）：默认 **owner 级**（owner = env `B3D_TASK_OWNER` 或当前目录名）——只删自己；若当前显示的正是自己（或面板已待命）→ 注册表里别的会话最近在跑的任务顶上来（无 running → 取 30 分钟内的最近任务；再没有才回待命）；当前显示的是别人 → 显示不动。`reset --all` 或 `api_set(reset=True)`（不带 owner）= 旧的全清行为。
  - `others`（「其他会话正在跑」）由注册表实时派生：别的 owner、`state=running`、30 分钟内更新过、按更新时间倒序最多 4 条（>30 分钟没更新自动消失，不再残留「可能已结束」旧条目）。
  - 教训（2026-12-25）：旧版任何会话收尾 `reset` 都是全清 → 把另一会话正在跑的任务清成「待命」；st-1.2 后各会话只清自己。
- 状态文件：`~/.blender-3d-builder/status.json`（`state/stage/label/detail/name/log/sub/summary/outDir/startedAt/elapsed/history/owner/others/tasks`）
- `run_build.py` 会自动 ensure 服务（没开就 `serve --detach`），不用手动先起

## 4. run_build.py（推荐入口）

```bash
python <技能目录>/scripts/run_build.py build_<name>.py --name <name> --out-dir "<工作区>/<name>-demo" [--timeout 420] [--no-check] [--owner <会话>] [--views three|none]
```
依次做：ensure 状态页（旧版本自动重启）→ `api_set(new, stage 3 running, owner)` → 把脚本送进 Blender（默认注入 `B3D_VIEWS=three` → 不传 `views` 也会出 3 张多视角；`--views none` 关掉）→ 超时/离线 → 自动 `launch` 一次或等 2 s → **重试一次** → 抓 `BUILD_SUMMARY` 打印 → 老脚本没写状态就补 `stage 6 done` → 对 `<out-dir>/<name>_preview.png` 跑 `check_render.py` 打印 `CHECK_REPORT`。
输出行：`BUILD_SUMMARY {...}`、`CHECK_REPORT {...}`（失败时 `RUN_FAILED {...}`，退出码 1）。

新增可选参数（详见文末「增量修改 · 模板库 · 批量变体」节）：
```bash
# 模板（templates/<名>/build.py，默认 name=模板名）
python <技能目录>/scripts/run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my_gifts"
# 批量变体：逐个注入 env B3D_VARIANT=<v>，输出到 <out-dir>/<v>/ 并拼 <name>_sheet.png（CONTACT_SHEET / VARIANTS_DONE）
python <技能目录>/scripts/run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my_gifts" --variants classic,ice,gold
# 增量修改：先 append 已有 .blend 再跑脚本（脚本里不要再 B.reset()）
python <技能目录>/scripts/run_build.py edit_x.py --name cake_edit --out-dir "<工作区>/cake-edit" --from-blend "<工作区>/cake-demo/cake_scene.blend"
# 参考图验收：额外输出并排拼图包 + 主色比对（REVIEW_PAIR / COLOR_COMPARE）
python <技能目录>/scripts/run_build.py build_x.py --name x --out-dir "<工作区>/x-demo" --ref "<参考图.png>"
```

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
- **增量 / 快照 / 导入 / 转台（2026-12-24.13 新增）**：
  - `B.open_blend(path, reset_first=True)`：用 `bpy.data.libraries.load` append 全部对象（不走 `open_mainfile`，不破坏 `bpy.context`）；若 path 正是当前打开的 .blend，会先把文件指针切到 `~/.blender-3d-builder/tmp/` 副本再 append。返回对象列表；打印 `OPEN_BLEND {...}`
  - `B.find("前缀或子串")`：按名字找对象（增量修改定位部件）；`B.checkpoint(name, tag)`：当前场景快照存 `~/.blender-3d-builder/checkpoints/<name>_<tag>.blend`（copy=True 不改当前文件路径），供 `--from-blend` 续跑；打印 `CHECKPOINT {...}`
  - `B.import_asset(path)`：导入 `.glb/.gltf/.obj/.fbx/.stl` → 返回新增对象；打印 `IMPORT_ASSET {...}`
  - `B.turntable_glb(name, out_dir, frames=72, fps=24)`：全部顶层 mesh 挂到 `TT_Pivot` 空物体 → 绕 Z 0→360° 关键帧（线性）→ 导出 `<name>_turntable.glb`（带动画的 GLB，任意 glTF 查看器打开即自转）；打印 `TURNTABLE {...}`
  - 模块 `b3d_parts`（`import b3d_parts as K`，组合件库）：`K.tree(name, cx, cy, h, base_r, leaf, snow, bulb_mats, phase, z0)` 分层圣诞树 · `K.gift_box(name, cx, cy, w, d, h, box_mat, rib_mat, yaw, z0)` 礼物盒+蝴蝶结 · `K.rivet_ring(name, cx, cy, z, ring_r, n, r, mat, dome=True)` 铆钉环 · `K.bolt_ring(name, cx, cy, z, ring_r, n, r, h, mat)` 六角螺栓环（均返回对象 list）
- **骨骼 / 姿态 / 形态键（2026-12-24.14 新增，详见文末「骨骼绑定 · 姿态库 · 形态键动画」节）**：
  - `import b3d_rig as R`：`R.humanoid_bones(height=1.0)` 19 骨人形骨架 · `R.skeleton(name, bones)` · `R.bind_bone(obj, arm, "UpperArm.L")` 刚体骨骼父级 · `R.bind_skin(obj, arm, mode="auto")` 蒙皮（auto 失败回退最近骨权重）· `R.pose(arm, {骨:(rx,ry,rz) 度})` · `R.apply_pose(arm,"wave")` / `R.save_pose(arm,"my")` / `R.list_poses()` 姿态库（内置 rest/relaxed/wave/cheer/point/bow/run + `~/.blender-3d-builder/poses.json`）· `R.key_pose(arm, frame, "wave")` · `R.animate(arm, [(1,"rest"),(14,"wave"),(42,"rest")], fps=24)` · `R.probe(arm)` 打印骨骼尾端世界坐标
  - `B.add_shape_key(obj, "Squash", offset=(0,0,-0.11), scale=(1.14,1.14,0.70), center=(0,0,0.42), pick=lambda w: w.z > 0.42)` · `B.animate_shape_key(obj, "Squash", [(1,0),(8,1),(16,0)])` · `B.animate_shape_keys(obj, {"Squash": [...], "Stretch": [...]}, fps=24, frame_end=32)`；`B.finish` 的 GLB 现在带 `export_animations=True`，有形态键时自动 `export_apply=False` + `export_morph=True`，`BUILD_SUMMARY.morph` 标记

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

### 构建版数硬上限（最多 3 版，之后必须交付）
- 计数：看 `<out_dir>/<name>_preview_v*.png` 的最大 N（= 日志 `vN`）= 已构建版数；**N=3 → 不许再跑 `run_build.py`**，直接进 §8 交付（CHECK pass / warn / fail 都一样）
- 预算用法：v1 出轮廓 → v2 只修最关键（轮廓 / 比例 / 穿模 / 发黑）→ v3 最后修一次 → 交付；没解决的写进「已知小瑕疵」+ 下一步
- 不许换目录 / 改名 / 删 `_preview_v*.png` 规避计数；用户明确说「改款：…」「再来一版」→ 走改款流程（`<name>-v2/`，重新从 v1 计 1–3）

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

- **一键全量自检**：`python <技能目录>/scripts/selfcheck.py` → 必须 `SELFCHECK_OK {...}`；`--json` 只打一行 `SELFCHECK_JSON {"summary":…,"steps":[…]}`（机器可读）；`--fast` 跳过 run_build。9 步：py_compile + **文档版本一致**（SKILL.md `rules_version` = 本页「配套版本」，且两文件里没有旧版本引用）→ check → selftest → **token 负向（无/错 token 必须被拒）** → smoke_test → 状态页（版本一致 + ready）→ run_build 小场景（apply_spec / loft / 中文 text / 多视角 + `GLB_CHECK` + `D.compare_reference` 剪影比对）→ `tests/run_tests.py` → **文档 lint**（SKILL.md 相对链接存在 / description ≤450 / version 一致 / 占位词 / evals.json 覆盖 5 类）
- **Vendor 参考（1.1.6 起不再随包）**：原 `references/vendor/`（`hard-surface`、`blender-image-to-3d` 两份 MIT 上游参考，40 条 ZIP 条目）因服务端 ZIP 条目上限（≤100，文件+目录）已移出技能包；来源与许可仍记在 `THIRD_PARTY_NOTICES.md`
- **发布前校验**：ZIP 条目（文件 + 目录）≤ 100（服务端限制）；当前 73 条 —— 增删文件后先数条目再发布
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

**QA / 材质三坑（2026-12-24.19 补，来自 robo_hs2–hs5 实测）**：① `D.qa_check()` 现在默认**全量**枚举场景全部 MESH（排除 `LD_*`；传 `objects=[...]` 只查部分）——`pass=true` 才代表整机；② 交付前所有 MESH `bpy.ops.object.transform_apply(scale=True)`（unapplied scale 会被 QA 报 error）；③ `D.smart_material` 只对球面类轻做旧（wear/grime/dust 小值）——**100% 凸的圆柱环（WaistRing、CrownCap）别用**，会被整面吃成深灰近黑；这类件用 `D.apply_stack(preset="render", width=0.008, segments=4)` + 平材质。另：`qa_check` 报的 z-fighting 多来自相邻环件共面/相交（robo_hs4 的 BootRim 半径 0.285 与 x=±0.20 的靴共面）——删掉该环或改半径即清。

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

### 参考太杂先抠 mask：`scripts/ref_mask.py`（2026-12-24.19 接入，自有 MIT）

实拍/带背景（灰墙、网格、渐变）的参考照自动泛洪抠不干净 → 先跑（**系统 `py -3`**）：
```bash
py -3 <技能目录>/scripts/ref_mask.py <参考图> --out <mask.png> --preview <preview.png> \
      [--symmetrize [--axis X]] [--rect x0,y0,x1,y1 | --margin 0.06,0.01] [--iters 5] [--fill-holes] [--max-side N]
# → REF_MASK {"ok":true,"mask":"...","image_size":[w,h],"rect":[...],"bbox":[x0,y0,x1,y1],"aspect":w/h,"fill":..,"fg_pct":..,"seconds":..}
```
再 `D.compare_reference(ref="<参考图>", mask="<mask.png>", objects=[...], iou_min=0.75, aspect_tol=0.08)`。
- **环境**：系统 `py -3`（Python 3.13 + numpy + opencv 5.1 实测可用）；托管 Python 3.11 有 numpy 无 cv2 → 打印 `{"ok": false, "error": "opencv (cv2) not available ..."}` 并退 2。无 cv2 时退回透明底/纯色底参考 + 泛洪，或手画 mask。
- **算法**：OpenCV GrabCut(GC_INIT_WITH_RECT) → 最大连通前景 → 可选 `--fill-holes`；`cv2.setRNGSeed(1234)` 固定 kmeans 初始化 → 同图两次跑字节一致（不固定时 fg% 会在 35.6↔39.9 漂）。
- **`--symmetrize`**：正视对称产品照（机器人/手表/玩偶）左侧暗面常被漏检 → 掩码沿主体竖直中轴（默认 bbox 中心，`--axis X` 可手动）镜像并集再取最大连通域 → 补回暗侧。**只对正视对称物用**，非对称物别开。实测 `ref_user.png`（868×1162 潜水盔机器人）：不开 fg 39.87% / fill 0.5638 → 开 `--symmetrize` fg **44.93%** / fill 0.6353 / bbox [136,32,774,1150] / aspect **0.5707**，2.64 s；两次输出与参考归档 `robo_ref_mask_sym.png` 字节一致。
- 另两例实测：手表 `watch_ref.png`（587×560）→ bbox [61,84,513,527]、aspect 1.0203、fill 0.7377、fg 44.93%、0.57 s（预览干净、表带环内空洞留白）；万字纹饰件 `ref.png`（743×693）→ aspect 1.4529、fill 0.6731、fg 29.34%、2.06 s（两枚圆环主体完整、外圈白边残留 → 调 `--rect` / `--iters` / `--fill-holes` 或手画）。
- `--rect` 主体矩形（像素；x1/y1 不含）；默认 `--margin 0.06,0.01` 内缩；`--max-side` 先缩图提速；`--preview` 出「原图 | mask」对照；多张预览可先 `contact_sheet.py --badge` 拼一张再读（在预算内）。
- **已知局限**：GrabCut 对暗部/低对比/阴影会漏（aspect_ref 有 ±5% 不确定）、复杂背景受影响；要最准用透明底原图 / 手工 mask / 外部抠图；rembg/u2net 已弃用（不下载模型）。
- 测试：`tests/test_ref_mask.py`（源码含 `--symmetrize/--axis/--rect/--iters/--fill-holes/setRNGSeed(1234)` 选项、py_compile、子进程 `--help`：有 cv2 退 0 含 `--symmetrize`；无 cv2 退 2 且打印含 opencv 的 JSON 错误）。

### compare 的时机与 `objects=`（2026-12-24.19 约定，必看）
- **compare 放在 `B.finish(...)` 之前**；或 finish 后再测时，先 `B.camera_at(center=…, radius=…, az_deg=…, el_deg=…, lens=…, fits=…)` 用**相同参数**重设相机再比。`B.finish` 的 `views` 会动相机/视图状态 → 紧接着 compare 得到假数据（实测：直接比 aspect_delta 0.574 假结果；重设相机后 0.0504 真结果）。
- **`objects=` 只传主体网格**：不要带底座/展台/地面/灯（HS 首版把半径 0.84 的 Plinth 底座算进剪影 → 宽度 1.68、aspect 跑偏）；`objects=None` = 场景全部 MESH，也会把底座算进去。
- 读数建议：`aspect_delta ≤ 0.08` 是硬门槛；IoU 受参考 mask 漏检影响偏保守（ref_user 用 `--symmetrize` 后约 0.62–0.68）→ **mask 不干净时 IoU 不达标 ≠ 模型一定错**，先看 aspect + 对比板 + 肉眼再决定改不改；mask 干净（透明底/自绘）时以 IoU ≥ 0.75 为准。
- robo_hs5 实测（mask=--symmetrize）：iou 0.6821、aspect_ref 0.5707、aspect_model 0.5419、aspect_delta 0.0504（达标）→ 仍 fail 仅因 IoU 偏保守。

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

---

## 增量修改 · 模板库 · 批量变体 · 断点续跑 · 转台动画（2026-12-24.13 新增，均已实测）

### A. 增量修改已有模型（`--from-blend`）
适用：手上已有 `.blend`（自己上一轮交付的、或用户给的），只想挪部件/加细节/换色，不重跑整份脚本。
1. 写 `edit_<name>.py`：**不要写 `B.reset()`**；直接 `import b3d_lib as B`（run_build 已在前面设好 `sys.path` / 环境变量并 `B.open_blend(<blend>)`）。
   ```python
   ga = B.find("TD_GiftA")            # 按名字前缀/子串定位（返回对象 list）
   for o in ga: o.location.x += 0.22
   ck = B.checkpoint("cake_tpl", "before_edit")          # 改动前先打快照，可回滚/续跑
   K.gift_box("TD_GiftG", -0.62, -0.42, 0.16, 0.14, 0.12, new_box_mat, new_rib_mat, yaw=0.4, z0=0.645)
   B.world(); B.frame_scene(az_deg=-26, el_deg=23, lens=55, fits=1.10)   # append 不带 world/场景相机 → 重新取景；灯光对象已随 append 进来
   B.finish(NAME, OUT, res=(1200, 1200), samples=40)     # 输出到新目录（别覆盖源目录），名字自定
   ```
2. 运行：`run_build.py edit_<name>.py --name cake_edit --out-dir "<工作区>/cake-edit-demo" --from-blend "<源>/cake_tpl_scene.blend" --views none`
3. 注意：append 载入的是**对象**（mesh/材质/灯/相机）；world 节点树与场景设置不随 append 恢复 → 重新 `B.world()` + `B.frame_scene()`；旧灯仍在，别再 `B.studio_lights()` 叠一份（会翻倍亮度）；改色用 `mat = bpy.data.materials.get("TD_Ribbon")` 改节点/或换 `o.data.materials[0]`。
4. 实测：`cake_tpl_scene.blend`(102 obj) → edit（挪 GiftA + 加 1 个礼物盒）→ 109 obj / 104 meshes / 11 材质，CHECK pass，输出 6 个新增对象。

### B. 参数化模板库（`templates/`）
- 两个内置模板：`cake-diorama`（蛋糕雪景）、`gift-stack`（圆台礼物堆）；`run_build.py --template <名>` 等价于跑 `templates/<名>/build.py`，并注入 `B3D_SCRIPTS_DIR`、`B3D_NAME`、`B3D_OUT_DIR`、`B3D_VARIANT`。
- 模板读 `os.environ.get("B3D_VARIANT")` 选 `THEMES` 色表；改模板/建新模板见 `templates/README.md`（新目录不需要改 run_build）。

### C. 批量变体（`--variants`）
- `--variants classic,ice`：对每个取值 `run(..., name=<name>_<v>, out_dir=<out-dir>/<v>, variant=v)`；跑完 `contact_sheet` 把各变体 `_preview.png` 拼成 `<out-dir>/<name>_sheet.png`，末行 `VARIANTS_DONE {"ok":2,"total":2,"sheet":...}`。
- 实测 gift-stack classic+ice：76 obj/变体，CHECK pass，GLB 410 KB，拼图 1070×540。

### D. 断点续跑（`B.checkpoint`）
- `B.checkpoint("name", "tag")` → `~/.blender-3d-builder/checkpoints/name_tag.blend`（`save_as_mainfile(copy=True)`，不动当前文件与源目录）；`--from-blend <快照>` + 剩余脚本即可续跑。实测生成 `cake_tpl_before_edit.blend` 284 KB 可用。

### E. 转台动画 GLB（`B.turntable_glb`）
- 把全部顶层 mesh 挂到中心空物体 `TT_Pivot`，绕 Z 从 0 到 2π（帧 1 → frames+1，线性插值，`scene.frame_start/end=1/frames+1`，fps 写入场景），导出 `<name>_turntable.glb`（`export_apply=True`、`export_animations=True`）。
- 实测 48 帧 24 fps：GLB 672,904 B，JSON 里 `animations:1`、目标节点 `TT_Pivot`、`children:104`（自转对任意查看器可见，不依赖相机）。
- `unparent_after=True` 会在导出后解除父子并删 `TT_Pivot`。说明：这是「转台/自转」级动画（旋转关键帧）；骨骼绑定、姿态库、形态键动画本轮未做。

### F. 资产导入
- `B.import_asset(path)` 支持 glb/gltf（`import_scene.gltf`）、obj（`wm.obj_import`）、fbx（`import_scene.fbx`）、stl（`wm.stl_import`）；返回新增对象列表，打印 `IMPORT_ASSET {...}`。

### G. 质检加深：主色比对 + 拼图 + 评审留档
- `scripts/color_compare.py <ref.png> <render.png>`：各自量化（默认每通道 6 档，采样≤256px）取 top6 主色簇（占比+簇内平均色），对每个参考主色在渲染 top 色里找最近者，`sim = max(0, 1 - ΔRGB/120)`，`score = Σ 参考占比×sim`；`pass = score ≥ min_score(0.5)`。输出 `COLOR_COMPARE {"score":..,"pass":..,"ref_colors":[..],"render_colors":[..],"matched":[..]}`。只反映主色/色调，不判断版型。
- `scripts/contact_sheet.py <out.png> <img...> [--cols 2] [--h 420] [--gap 10] [--badge]`：纯标准库拼网格图；`--badge` 每格左上角画序号角标（1、2、3…，accent 橙框+深底白字 3×5 位图放大）；`run_build --variants` 自动调用并带角标（序号=变体顺序，见 `CONTACT_SHEET.order` / `VARIANTS_DONE.variants`）。
- `run_build --ref <ref.png>`：完成后追加 `REVIEW_PAIR {...}`（`<name>_review_pair.png`）与 `COLOR_COMPARE {...}`。实测 cake-diorama vs 旧蛋糕参考图 score 0.4556（模板配色更冷）→ 供判断是否要按参考图调色。
- 评审结论留档到状态页：`python scripts/status_page.py set --review '{"verdict":"可交付","missing":["顶部压力表"],"score":0.86}'` → `status.json.task.review`，状态页显示「评审：…」一行；`--review ""` 清除；`api_set(review=dict|None)` 等价；`--new` 新任务时 review 重置。
- 规格 JSON 模板：`references/spec_template.json`（dimensions_m / palette / parts / must_have_details / silhouette_notes / acceptance 阈值 / variants 写法）。

### H. 验收阈值速查（建议）
| 项目 | 工具 | 建议阈值 |
|---|---|---|
| 渲染图技术质量 | `check_render.py` | `verdict == pass`（hard fail 必须改） |
| 主体占比/居中/贴边 | `CHECK_REPORT.metrics` | subject_frac ≥ 0.10；中心偏移 ≤ 0.15；edge_margin ≥ 0.05 |
| 参考剪影 | `D.compare_reference`（干净剪影） | IoU ≥ 0.75 且 aspect_delta ≤ 0.08 |
| 主色/色调 | `color_compare.py` | score ≥ 0.5（硬表面/主题色严格时可提到 0.6） |
| GLB 结构 | `glb_check.py` | ok=true 且 meshes 数≈场景 mesh 数 |
| 评审结论 | `status_page.py set --review` | verdict + missing 列表留档 |

---

## 骨骼绑定 · 姿态库 · 形态键动画（b3d_rig，2026-12-24.14 新增，已实测）

模块 `scripts/b3d_rig.py`（`import b3d_rig as R`；自有 MIT）。纯 Python 下也能 import（bpy 缺失时只有数据函数可用：`humanoid_bones / POSES / load_poses / list_poses`）。

### A. 骨架
- `R.humanoid_bones(height=1.0)` → 19 骨 T-pose 人形骨架（朝 -Y，脚底 z≈0.02×height）：Hips / Spine / Chest / Neck / Head / Shoulder|UpperArm|ForeArm|Hand.{L,R} / Thigh|Shin|Foot.{L,R}（父级已按顺序排好）
- `R.skeleton(name, bones)` → 建 Armature 对象（EDIT 模式建骨、可选 parent/connect/roll 度）；打印 `RIG_SKELETON {"bones":19,...}`
- `R.probe(arm, ["Hand.L", ...], label="")` → 打印骨骼尾端世界坐标 `RIG_PROBE`（验证绑定/姿态方向）
- **姿态角度约定（实测校准）**：rx+ = 手臂上抬（左右同号）/ 脊柱前倾低头 / 腿后摆；rz+ = 左臂后摆、右臂前摆；腿前摆 = rx−；肘/膝弯曲 = rx+（前臂上卷、小腿后收）

### B. 绑定
- 刚体：`R.bind_bone(obj, arm, "UpperArm.L")` —— bone parent，保持世界位置/旋转（实测绑定前后位置差 0.0，随后随手运动）。适合积木/机械角色、多部件小人。
- 蒙皮（单网格）：`R.bind_skin(obj, arm, mode="auto")` 先试 Blender 自动权重 `ARMATURE_AUTO`（失败/无顶点组自动回退 nearest）；`mode="nearest"` 直接最近骨权重：每顶点取到各 deform 骨线段最近的 `max_infl` 根、权重 ∝ 1/d^power 归一 → 顶点组 + Armature 修改器（实测 1344 顶点圆柱：auto max_disp 0.200 / nearest 0.274，随 ForeArm.L 弯曲正常）
- 统一入口：`R.bind(obj, arm, bone=None, **kw)`（给了 bone → 刚体，否则蒙皮）

### C. 姿态库
- 内置 `R.POSES`：`rest`（全零）/ `relaxed`（垂手）/ `wave`（单手挥）/ `cheer`（双手高举）/ `point`（右臂前指）/ `bow`（鞠躬）/ `run`（屈肘跑步）
- 用户库 `~/.blender-3d-builder/poses.json`（同名覆盖内置）：`R.save_pose(arm, "my_pose")` 把当前姿态（非零骨 euler 度）写入；`R.load_poses(path=None)` / `R.list_poses()` 读
- `R.apply_pose(arm, "wave")` · `R.pose(arm, {"UpperArm.L": (60,0,0)})`（角度制 XYZ 局部欧拉，`clear=True` 先归零，支持 `{"rot":.., "loc":..}`）

### D. 关键帧姿态动画
- `R.key_pose(arm, 14, "wave")`（姿态名或字典；全部骨打 rotation_euler 键，`locs={骨名:(x,y,z)}` 可选打 location 键）
- `R.animate(arm, [(1,"rest"), (14,"wave"), (28,"cheer"), (42,"rest")], fps=24, frame_end=48)` → 一次成段并设 frame_start/end/fps，回帧 1，打印 `RIG_ANIM`
- 预览定格：`bpy.context.scene.frame_set(14)` 再 `B.frame_scene()/B.finish()` → 预览与多视角都 Render 该帧姿态
- 导出：`B.finish` 的 GLB 现在带 `export_animations=True` → 实测 rig-mannequin：`skins:1`（joints 19）、`animations:1`（57 通道 = 19 骨 × translation/rotation/scale）

### E. 形态键（morph target）与权重动画（b3d_lib）
- `B.add_shape_key(obj, name, offset=(0,0,0), scale=(1,1,1), center=None, radius=None, pick=None, value=0.0)`：世界坐标变形 `w' = (w-center)*scale + center + offset`；区域用 `pick(w)->bool`（或 `center + radius` 球；都不传=全部顶点）；自动补 Basis；返回 key_block，打印 `SHAPE_KEY`
- `B.animate_shape_key(obj, "Squash", [(1,0),(8,1),(16,0)])` / `B.animate_shape_keys(obj, {"Squash": [...], "Stretch": [...]}, fps=24, frame_end=32)` → 给 `key_blocks[...].value` 打关键帧（打印 `SHAPE_ANIM`）
- 多部件角色：先 `join` 成一个网格（五官与身体一起变形）再加键
- **`B.finish` 行为变化**：检测到场景里有形态键 → 自动 `export_apply=False` + `export_morph=True`（否则 glTF 导出器会丢 target）；`BUILD_SUMMARY` 新增 `morph` 布尔；代价：该 GLB 里未应用的修改器不烘焙（要倒角就先 apply 修改器再加键）
- 实测（morph-blob）：`MB_Blob` 4 个 primitive 全带 `targets`、`targetNames=['Squash','Stretch']`、`animations:1` 通道 `weights`（32 采样 0.042–1.333 s）；CHECK pass
- 边界：同一 GLB 里骨架动画与形态键动画会导出为多条 animation（各管骨架 / 权重）

### F. 模板（现已 4 个）
- `rig-mannequin`：19 骨 + 27 部件 `bind_bone` + 姿态库动画；`--variants wave,cheer,point` 换定格姿态。实测：33 对象 / 6 材质、CHECK pass、GLB 281,160 B（skin+anim）、`--variants wave,cheer` 两变体成功 + 拼图 1070×540
- `morph-blob`：join + 2 形态键 + 权重动画；`--variants squash,stretch,rest`。实测：5 对象、CHECK pass、GLB 194,236 B（morph targets + weights 动画）

### G. 验收补充
| 项目 | 检查 | 建议 |
|---|---|---|
| 骨架/蒙皮导出 | GLB JSON `skins`≥1 且 `joints`=骨数 | 有骨架的交付必须带 skin |
| 动画 | `animations` 通道数 > 0，时间范围覆盖预期秒数 | 姿态动画 57 通道（19 骨×3）属正常 |
| 形态键 | `meshes[].primitives[].targets` 非空 + `targetNames` 与键名一致 | `BUILD_SUMMARY.morph == true` |
| 形态键动画 | `animations[].channels[].target.path == "weights"` | 采样数 = 关键帧区间最大值 |
| 姿态方向 | 改过姿势后用 `R.probe` 核对手/脚/头坐标 | 或跑 `tests/test_rig.py` 符号约定回归 |

---

## 读图约定（多图先拼再读 · 串行 · 重试；2026-12-24.15 加入）

### 背景：为什么会 `image-relay-busy`
- 本地读图（`Read` 图片）走**图片分析排队通道**：`image-relay.config.json` 默认 `maxConcurrency: 2`（同一时刻最多处理 2 张）、`queueTimeoutMs: 30000`（排队等 30 s 超时）、`timeoutMs: 120000`（单张处理上限 2 分钟）、`maxImageDimension: 2000`。
- 同一轮并行读多张图 / 单张图很大处理慢 / 别的会话也在大量读图 → 新请求排队超过 30 s → 报错 `image-relay-busy：图片分析排队超时，请稍后重试。`（错误标记为**可重试**，不是文件坏了，与技能包/账号无关）。

### 做法（按优先级）
1. **多图先拼一张再读**（最稳，已实测）：
   ```bash
   python <技能目录>/scripts/contact_sheet.py <out.png> <img1> <img2> [img3 ...] --cols 2 --h 620 --gap 12 --badge
   # → CONTACT_SHEET {"out":..,"w":..,"h":..,"n":..,"cols":..,"rows":..,"badge":true}
   ```
   然后**只 `Read` 这一张**（可带 `imagePrompt` 问“每个序号格分别是什么…”）。角标 1、2、3… 对回参数顺序（从左到右、从上到下）；`contact_sheet.py` 纯标准库、只依赖 `review_pair/check_render`。
   实测案例：手表参考图的 `crop_crown.png` + `crop_band.png` 并行读触发 busy → 拼成 `crops_sheet.png`（1376×584，`--badge`，1=表冠、2=表带）后单次读图成功并返回完整分析（红圈表冠/银色壳体/淡紫编织表带/“时长”字样）。
2. **串行读图**：同一轮并行读图 ≤1 张；上一张返回后再读下一张。
3. **先缩图**：长边 >1600 px 的图先压到 ≤1600 px（截屏/特写原图不必原尺寸读）；平台默认也会压到 2000 px，原图越大预处理越慢。
4. **报 busy 就重试**：等 10–30 s 原样再读一次（可重试错误），别换工具、别改文件、别重传。
5. **错峰**：多个会话同时批量读图时最容易排队，错开时间。

### `--badge` 参数（contact_sheet.py 2026-12-24.15 新增）
- `build_sheet(images, out, cols=2, cell_h=420, gap=10, bg=BG, badge=False)`；`badge=True` 每格图片左上角画角标：accent 橙 `(255,138,42)` 外框 + 深底 `(16,18,26)` + 白字 `(250,250,252)`，字号 `badge_scale(cell_h)=max(2, min(12, round(cell_h/22)))`（3×5 数字位图）。
- 尺寸/排布不变（角标画在图上，不占额外空间）；`CONTACT_SHEET` 输出新增 `"badge": true|false`（变体模式另附 `"order": [变体列表]`）。
- `run_build --variants` 自动拼的 `<name>_sheet.png` 现在自带角标：序号 1、2、3… 依次对应 `--variants` 列表顺序（见 `VARIANTS_DONE.variants`）。

### 平台配置层（频繁 busy 时可调，属于部署设置）
- 位置：账号配置目录的 `image-relay.config.json`（当前默认值见上）。可考虑 `maxConcurrency: 4`（上限 16）、`queueTimeoutMs: 90000`、`timeoutMs: 180000`、`maxImageDimension: 1500–1600`。
- 注意：**启动配置**，改后需重启/重建运行时才生效；桌面端可能用安装模板覆盖该文件（长期生效要改模板或找管理员）；不建议切 `legacy`（主模型若无视觉能力则读图失效）。

---

## 规格确认门 & 改款流程（2026-12-24.16 起默认开启 · 用户选定模式 A：每次都确认）

### 一、规格确认门（开工前）
规则：读图/读需求 → 压成「规格确认卡」→ **停等用户确认** → 确认后同一回合一路做到交付。
- **停等期间禁止**：写 `build_*.py`、调用 `run_build.py` / `blender_rpc execute_code`、`B.reset()`、修改模型文件或输出目录。状态页可 `set --stage 1 --state running --label "等待确认规格"`（表示在等确认）。
- **免门（直接开工）**：用户在本任务内明确说过「不用确认 / 跳过确认 / 直接做 / 按默认开」；用户回复里改了数值（如「壳体厚 10，表带 20」）→ 把改动写进规格直接开工，不必二次确认。
- 待确认项 **2–3 个封顶**：挑「最影响轮廓/比例」且「读图最不确定」的（厚度、宽度、直径、长度、配色、数量）；每项给默认值 + 1 个备选；没依据的数值标「估」。别把整张清单都抛给用户。
- 数值用**方向词**命名：厚度 / 宽度 / 长度 / 高度 / 直径——后续「改款」直接引用这些词。
- 状态卡 + 自检照常先发；规格确认卡紧跟在后面（同一回合只停这一次）。
- 模式开关（写在 SKILL.md，想换随时说）：A 每次都确认（**当前**）· B 有歧义才确认 · C 口令才确认。

#### 规格确认卡模板（照抄改数字）
```
📐 规格确认 · <对象名>
<一句话：对象 + 风格/用途>
• 外形：<直径/长×宽×高> ｜ <主轮廓特征>
• 关键尺寸（单位 mm，读图估算标「估」）：
  壳体直径 Ø44 ｜ 壳体厚度 11.5 ｜ 表带宽 22 ｜ 表冠 Ø6 ｜ 表耳到表耳 50
• 配色/材质：银色抛光壳体 ｜ 淡紫编织表带 ｜ 红圈表冠 ｜ 黑玻璃屏
• 待确认（不回就按默认）：
  1) 壳体厚度 11.5 → 选 9 / 10？（默认 11.5）
  2) 表带宽 22 → 选 20 / 24？（默认 22）
  3) 表冠配色：红圈（默认）/ 银
回「按默认开」或直接改数字（例：壳体厚 10）→ 我立刻开工。
```

#### 手表示例（2026-12-25 那次「侧面太宽」的教训）
- 当时没确认：侧视厚度、表带宽全由模型自己拍 → 交付后用户回看才发现侧面比例不对 → 返工。
- 若走门：卡里就有 `壳体厚度 11.5（估）→ 待确认：9 / 10`，用户改一个数即可，不返工。

### 二、改款门（交付后二次修改）
触发：用户说「**改款：…**」或「XX 太宽 / 太厚 / 太小 / 颜色不对」等。
1. 先回「改款方案」小卡并等确认（用户说「直接改 / 不用确认」除外）：
```
✏️ 改款方案 · <对象名> v2
• 改哪：<部件名，如 W_Case 壳体侧面>
• 方向：厚度 ｜ 幅度：收窄 15%（11.5 → 9.8）
• 不动：表带/屏幕/配色/机位
• 输出：<工作区>/<name>-v2/（原交付目录不动）
回「确认」或直接改幅度（例：收窄 20%）→ 我执行。
```
2. 执行两条路（优先 A）：
   - **A. 参数化重跑（首选）**：原 build 脚本顶部有尺寸变量（或 `apply_spec` 的 spec JSON）→ 复制脚本 → 改那几个变量 → `run_build.py build_<name>_v2.py --name <name> --out-dir "<工作区>/<name>-v2"`；整份重跑，关联部件一起变。
   - **B. 对象级增量（没有可用脚本 / 只给了 .blend）**：`run_build.py edit_<name>.py --name <name> --out-dir "<工作区>/<name>-v2" --from-blend "<原>/<name>_scene.blend"`；脚本**不写 `B.reset()`**；`B.find("W_Case")` 按前缀取一组、先 `B.checkpoint("<name>", "before_v2")`、改 `o.scale / o.location / o.dimensions` 或材质；`B.world()` + `B.frame_scene()` 重新取景；`B.finish(NAME, OUT)`。改「厚度方向」前先确认轴向：打印 `o.dimensions` / `o.location`（或 `tuple(round(v,4) for v in o.dimensions)`）再改对应轴。
   - 改完照常看 `CHECK_REPORT` / `GLB_CHECK`（run_build 自动）→ 交付 `<name>-v2/`（新预览、新 zip）；README/交付语写一行「改款自 <源目录>：<部件> · <方向> <幅度>」。
3. 建模时为改款留口（写脚本时的约定）：
   - 关键尺寸集中写成顶部常量，用方向词命名：`CASE_R = 0.022; CASE_THICK = 0.0115; BAND_W = 0.022`；
   - 部件命名带部位前缀：`W_Case_*` / `W_Band_*` / `W_Crown_*` / `W_Screen_*`（方便 `B.find` 或参数化定位）；
   - 交付 `.blend` 时把 build 脚本一起放进目录（或 README 注明脚本名），A 路才走得通。
4. 版本约定：改款 = 新目录 `<name>-v2/`、`-v3/`…（原目录完全不动，文件名沿用原 `<name>`）；同一目录内重跑时 `_preview_vN` 自动递增并保留最近 3 版——`vN` 同时是构建计数：**N=3 → 停止重跑、直接交付**（见 §7「构建版数硬上限」）。

### 三、规格卡预算（防过度分析，2026-12-24.17 新增）
- **背景**：2026-12-25 10:25 的新会话开场 4–5 分钟还在量图——连写 7 个 PIL/numpy 像素分析脚本（金银掩膜、直方图、包围盒）+ 多轮 crop/zoom 读图，迟迟没出规格确认卡 → 用户体感「变慢了」。
- **硬预算（规格确认卡与改款方案卡通用）**：
  1. **读图 ≤2 次**：参考图 1 次（用户当轮附件直接读）+ 必要时 1 张 `contact_sheet --badge` 拼图；**不要**为了「看得更清」多轮裁剪 / 放大反复 `Read`。想放大确认的细节 → 写进「待确认」交用户拍板。
  2. **不写像素分析脚本**：PIL / numpy 掩膜、直方图、包围盒、连通域等量尺寸脚本一律不用；关键尺寸看图估一个数，标「估」，拿不准 → 待确认（默认值 + 备选）。
  3. **时限**：从开场（自检）到发出规格确认卡 **≤1 分钟**（约 3–5 个工具步骤：env check → 读图 ≤2 → 规格卡）；环境已 READY 时 `check` 通过即可，不必反复 `selftest`。
  4. **出卡后不回头**：卡发出后停等；用户回「按默认开 / 确认 / 改数」后直接开工，不再重新量图——除非用户指出某处不对或要求重估。
  5. **兜底原则**：预算 > 完美估算。正确性靠「待确认」项兜底（让用户拍板），不靠像素测量。
  6. **构建预算**：同一任务（同一 out-dir）自动改版最多 3 版（v1–v3），第 3 版后无论验收结果直接交付；用户说「改款：…」「再来一版」才重新计 1–3。
- **自查口令**：出卡前问自己一句——「我已经读了几次图？写了几行量图脚本？」超过预算（>2 次读图 / 写过像素分析脚本 / 超过 1 分钟）→ 立刻停手，用现有信息出卡，不确定的写进待确认。




