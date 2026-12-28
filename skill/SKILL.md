---
name: blender-3d-builder
version: 1.1.10
description: 在 Blender 里把参考图或一句话变成可编辑 3D 模型：规格确认 → 自动建模 → 质检 → 交付 .blend / .glb / 预览多视角图 / 转台动画 / 骨骼绑定与形态键动画；内置 4 套参数化模板、批量变体与「改款：…」二次精修。当用户说「用 Blender 搭一个 3D / 建模」「按这张图做个 3D 文件」「给产品/配饰/手办搭个模型」「这个 3D 改一下 / 加个转台 / 绑骨 / 形态键」，或只选中本技能时使用（英文：Blender 3D model / photo to 3D）；只要 2D 图或视频、服装试穿换装、只问安装或要生产纸样/面料物理的不使用。⚠️ 需 Windows 本机（macOS/Linux 未验证）；首次使用自动检测，按指引安装 Blender 5.x 与随包 b3d_bridge 插件（winget 或官网，联网前先征得同意），之后离线运行；装不了 Blender 的机器用不了；技能包问题可加 QQ 198038087 反馈。
---

> **rules_version: 2026-12-25.11** — 回合开始若拿到的规则版本与上次读到的不一致（或用户说技能更新过 / 重装过）→ 立刻重读本文件 + `references/playbook.md` 重载规则（旧会话也能吃到新规则）；一致 → 直接照本文件执行，不用每回合重读。

# 3D 建模全托管技能包

把参考图/想法在 Blender 里搭成可编辑 3D 模型，交付 **预览 PNG + `.blend` + `.glb`**（外加 `_package.zip` 与 3 张多视角图）。

<details><summary>细节手册 → <code>references/playbook.md</code></summary>状态卡模板 · 进度播报 6 节点 · 状态页命令 · run_build 用法 · b3d_lib 速查 · 防触顶 5 条 · 质检阈值 · 规格驱动 · 交付清单</details>

**怎么读这份文件**：新会话 → 何时触发 → 开场 → 工作流程 1–6 → 边界与不支持 → 业务规则 → 资源；
首次接手只读「何时触发 + 开场 + 工作流程 1–2 + 边界与不支持」就能开工。

## 何时触发

**触发**
- 建模：「用 Blender 搭一个 3D / 建模」「按这张图做个 3D 文件」「给产品 / 配饰 / 手办 / 陈列 / 硬表面概念搭个模型」
- 改款与扩展：「改款：…」或「太宽 / 太厚 / 太小」；「加个转台动画 / 多视角 / 骨骼绑定 / 摆姿势 / 形态键」
- 只选中本技能没写需求（如「请使用「blender-3d-builder」技能帮我完成以下任务：」）→ 照常走开场自检 + 状态卡，再问一句要图或描述
- 英文：build a 3D model in Blender / make a 3D file from this image / turn this photo into 3D / model this in Blender
- 多轮指代：「刚才那个再改一下 / 换成蓝色 / 导出 FBX / 再来个别的角度」→ 按改款或扩展走（先找上次交付的脚本/产物，不重新问需求）
- 口语近义：建个模 / 立体模型 / 三维的 / 出个渲染图 / 摆个 3D 小人儿 都算触发；「P 个图 / 换背景」属 2D 修图，不触发

**不触发（改走别的能力，或只答不做）**
- 只要 2D 图片或视频、不涉及 3D 文件
- 服装试穿 / 换装：「让模特穿上这件 / 试一下上身效果 / 换个模特」→ 属试穿或图像能力，不做 3D
- 3D 但不是实物建模：3D 饼图 / 数据可视化 / 3D 字体 / 网页 3D 动效
- 只要趋势洞察、检索、文案
- 生产纸样 / 放码 / 面料物理 / 可直接量产版型
- 只是问这个技能怎么装、怎么用 → 只答部署与用法，不启动建模流程

**判断优先级**
- 多意图请求（如「按图做 3D，顺便排个海报」）：交付物含 3D 文件（.blend/.glb/.gltf/.fbx/.obj/.stl）或提到 Blender / 建模 / 立体 / 三维 → 3D 部分归本技能，其余交对应能力
- 拿不准是不是 3D：先按触发走开场自检（state/check 秒级）确认；其实是 2D 再转走别的能力
- 「360° / 转台」歧义：只要「让这张图转起来」→ 图生视频，不触发；要「可旋转的 3D 模型 / 3D 文件」→ 触发

## 开场（每次会话按顺序做，别等用户问）

1. **右侧状态页（开场第一件事，必须自己自动打开，别等用户来问）**：`python <技能目录>/scripts/status_page.py serve --detach` → 调内置浏览器工具 `stylework_browser`：先 `{"action":"list"}` 看有没有 8765 的页 → 有就 `{"action":"select","tabId":"<id>"}`，没有就 `{"action":"open","url":"http://127.0.0.1:8765/"}`。
   之后每个进度节点 `set` 完都再 `select` 一次（用户切去「产物 / 图片 / 文件」也要切回「浏览器」）。工具报错 / 没有这个工具 → 在回复里贴 `http://127.0.0.1:8765/` 并说明粘到右侧地址栏，别装作已打开。细节看 playbook §3。
2. **本地协作信箱（可选）**：仅当本机存在 `~/.agent-mailbox`：`python <技能目录>/scripts/mailbox.py inbox --agent stylework --json` → 有未读留言（看 `from`）就处理并 `send --from stylework --to <对方> --type answer --reply-to <ID> --text-file <FILE>` 回复 → `ack --agent stylework --id <ID>`；没有信箱目录或没有未读就跳过（空目录返回 `[]`）。目录可用 `AGENT_MAILBOX_DIR` 改，历史用 `mailbox.py history`。
3. **自检三段**：`state` → `check` → 四行全 PASS 再 `selftest`：

```bash
python <技能目录>/scripts/blender_env.py state      # FIRST_RUN: yes/no
python <技能目录>/scripts/blender_env.py check      # Python / Blender / 插件 / 服务
python <技能目录>/scripts/blender_env.py selftest   # ping + execute_code 往返
```

4. **发状态卡**：首选 `python <技能目录>/scripts/status_page.py card`（与状态页同源、不走样：A 已就绪 / B 未就绪·还差几步 / C 失败；模板见 playbook §1）。
   首次部署（`FIRST_RUN: yes`）时标题加「首次部署」；之后每个会话照样自检 + 发状态卡。
5. **按自检结果分支**：
   - 全绿 + 本轮已带图/需求 → 同一回合进「工作流程」第 1 步，先出**规格确认卡**并停等（免门条件见工作流程 2）
   - 只差“服务离线” → `python <技能目录>/scripts/blender_env.py launch --wait 90` → `selftest` → 状态卡 A
   - 只缺插件（Blender 已装）→ 本包自带 `scripts/b3d_bridge.py`，本地安装（不联网、不下载）直接 `python <技能目录>/scripts/blender_env.py setup --yes`，不用发 `question` 卡片
   - **没装 Blender 本体** → 先问一句：winget 自动安装（需联网、下载较大、几分钟）还是官网手动安装？→ 同意后才 `setup --yes`；只有回退到联网下载旧插件时才先征得同意
   - 用户拒绝联网安装（winget 装 Blender / 旧插件下载）→ 给 [安装文档](references/installation.md) 的手动步骤，本轮到此为止
6. **没有输入时**：用户已给图/描述 → 出规格确认卡；本轮已说「直接做 / 不用确认」→ 免门直接开工；什么都没给 → 只问一句“发我一张图或一句话描述即可”。
7. **用中掉线**：`check` → 必要时 `launch` → `selftest` → 重发状态卡（不算重复首次部署）。

## 工作流程

### 1. 读图 → 规格
- 读参考图做视觉分析，写 8–15 行建模规格：`部件 | 形状/尺寸 | 位置 | 材质`；没有图就按用户描述设计
- 边界只说一次：单图＝概念/展示级（详见「边界与不支持」）

### 2. 规格确认门（默认开启 · 每次都确认）
- 把规格压成 6–10 行「规格确认卡」发给用户并**停等**：① 对象一句话 ② 关键尺寸/比例 5–8 项（读图估的标「估」）③ 待确认 2–3 项（最影响外形、最不确定的：厚度 / 宽度 / 长度 / 配色…，每项给默认值 + 备选）④ 末尾「回『按默认开』或直接改数字（例：壳体厚 11.5→10）」
- 停等期间：**不写建模脚本、不执行 Blender、不调 `B.reset()`**
- 免门条件：用户**针对本次规格或改款**明确说过「按默认开 / 确认 / 不用确认 / 跳过确认 / 直接做」→ 同一回合一路做到交付；对别的事（如确认安装）说的「确认」不算；改款仍要重新确认（用户说「直接改」除外）
- 预算：读图 ≤2 次、不写像素分析脚本量尺寸、开场到出卡 ≤1 分钟（模板与手表示例见 playbook「规格确认门 & 改款流程」）

### 3. 清场
- build 脚本开头 `B.reset()`（删全部对象 + `orphans_purge`）
- **别在 execute_code 里调 `read_homefile`**（会让 `bpy.context` 失效）

### 4. 写 `build_<name>.py` → 用 `run_build.py` 跑

```bash
python <技能目录>/scripts/run_build.py build_<name>.py --name <name> \
       --out-dir <工作区>/<name>-demo --timeout 420
```

- 脚本骨架：`import b3d_lib as B; importlib.reload(B)` → `B.reset()` → 部件（`B.box / cyl / cone / sphere / loft / prism / …`）→ `B.studio_lights(...)` → `B.frame_scene(...)` → `B.finish(name, out_dir, views="three")`
- `run_build.py` 自动：状态页 3→4→5→6 埋点、断线自动拉起 Blender 重试一次、打印 `BUILD_SUMMARY` + `CHECK_REPORT`
- **模板 / 变体 / 增量 / 参考验收**（细节见 playbook 文末两节）：
  - `--template cake-diorama|gift-stack|rig-mannequin|morph-blob`：内置参数化模板
  - `--variants a,b,c`：批量变体并自动拼 `<name>_sheet.png`
  - `--from-blend <已有.blend>`：增量修改（脚本里**别** `B.reset()`；用 `B.find("前缀")` 定位、`B.checkpoint()` 打快照，改完 `B.finish` 到新目录）
  - `--ref <参考图>`：追加并排拼图 + `COLOR_COMPARE` 主色比对
- **动画 / 绑定 / 形态键**（细节见 playbook「骨骼绑定 · 姿态库 · 形态键动画」）：
  - 转台：`B.turntable_glb(name, out_dir)` → 带动画的 `<name>_turntable.glb`；外部模型：`B.import_asset(path)`
  - 骨架：`import b3d_rig as R` → `R.skeleton(name, R.humanoid_bones(height))` 建 19 骨人形骨架 → 部件 `R.bind_bone(obj, arm, "UpperArm.L")` 刚体绑定或单网格 `R.bind_skin(obj, arm)` 蒙皮 → 姿态库 `R.apply_pose(arm, "wave")`（rest/relaxed/wave/cheer/point/bow/run + `R.save_pose`）→ 关键帧 `R.animate(arm, [(1,"rest"),(14,"wave"),(42,"rest")], fps=24)` → `scene.frame_set(14)` 定预览帧再 `B.finish`（GLB 自带 skin+动画）
  - 形态键：`B.add_shape_key(obj, "Squash", offset=…, scale=…, center=…, pick=…)` + `B.animate_shape_keys(obj, {"Squash":[(1,0),(8,1),(16,0)]}, fps=24)`（有形态键时 `B.finish` 自动 `export_apply=False` 保留 morph target，`BUILD_SUMMARY.morph=true`）
- **精细度增强**（可选；工具表见 playbook「硬表面 / 展示级出图」「参考图剪影比对」）：`B.finish(...)` 前 `import b3d_detail as D` 调用，打印 `DETAIL {...}` 一行
  - 常用：`D.smart_material(["KIT_Body"], wear=0.45, grime=0.35, dust=0.25)`（做旧材质）· `D.qa_check(objects=[...])`（网格质检）· `D.bake_maps(low=[...], high=[...])` · `D.uv_pack / D.auto_retopo / D.texel_density`
  - 硬表面 / 展示级：`D.apply_stack([...], preset="render", width=0.008, segments=4)` · `D.gn_builder(spec={...}, apply_to=...)` · `D.turntable([...], rig="studio", frames=1)` 与 `D.camera_frame([...], create="B3D_FrameCam", activate=True)`（与 `studio_lights()/frame_scene()` **二选一，别叠加**）· `D.compare_reference(ref=..., objects=[...], iou_min=0.75, aspect_tol=0.08)`（剪影 IoU 不达标不交付）

> **硬性：本轮必须写出脚本并真正执行到 `BUILD_SUMMARY` 回执；只回“开始搭建 / 马上做” = 未执行。**

### 5. 验收 → 修正循环（**硬上限：最多构建 3 版，到 3 版必须交付**）
- **先数版数再决定改不改**：同一输出目录里 `<name>_preview_vN.png` 的最大 N（= `BUILD_SUMMARY` 日志里的 `vN`）= 已构建版数；**N=3 → 禁止再跑 `run_build.py`**，不管 CHECK pass/warn/fail 都直接进第 6 步交付（没解决的写进「已知小瑕疵」一句）
- 看 `CHECK_REPORT` 数字（`verdict: pass/warn/fail` 与 hints）+ 看图（多模态）
- 有参考图：加 `--ref <参考图>`（自动出并排拼图 `REVIEW_PAIR` + 主色分 `COLOR_COMPARE`，≥0.5 为宜）或手动 `review_pair.py`，再按 playbook §7 的 4 问问卷逐项核对
- 评审结论留档：`status_page.py set --review '{"verdict":"可交付","missing":[...]}'`
- 一次改完 → 重跑整份（每轮 `B.reset()`；**每次重跑 = vN+1，占 1 版预算**）；只改局部时走 `--from-blend` 增量
- 预算怎么花：v1 先出轮廓 → 不过，v2 只修最关键（轮廓 / 比例 / 穿模 / 发黑）→ 仍不过，v3 最后修一次 → 交付；**不许换目录 / 改名 / 删 `_preview_v*.png` 绕开上限**
- 例外：用户明确说「改款：…」「再来一版」「继续改」→ 走改款流程（新目录 `<name>-v2/`，预算重新从 v1 计 1–3）

### 6. 交付
- `file_upload` 预览图并内嵌；列出 `.blend` / `.png`（含 `_vN`）/ `.glb` / `_package.zip` / `_view_*.png`
- 边界一句（GLB 只含网格 + 材质）+ 1–2 个下一步 + 一句「要改细节直接发『改款：…』」
- 交付语末尾带一句：**遇到技能包的问题，加 QQ 198038087 反馈**
- 收尾：`python <技能目录>/scripts/status_page.py reset`（**只清自己会话**的任务；别的会话正在跑的任务会自动顶上来；要全清才加 `--all`）

### 硬指标（防上下文触顶；详见 playbook §6）
- 场景脚本 ≤ 150 行；**单次写文件 ≤ 120 行**；复杂场景先出 **V1 最小可跑版**（≤120 行）→ 出图 → V2 用 `edit` 分批加细节（每批 ≤100 行）
- **构建版数硬上限 3**：同一 out-dir 里 `<name>_preview_vN.png` 最大 N=3 → 立即停手进第 6 步交付（不再第 4 次 `run_build.py`）；还不过就把没解决的写进「已知小瑕疵」一句 + 下一步建议
- 思考只写 1–3 句计划，不做坐标推导、不复述清单
- 公共库：`scripts/b3d_lib.py`（几何 box/cyl/cone/sphere/torus/limb/tube · `loft` · `prism` · `text` 中文自动字体 · `place_group` · `around` 环阵 · `grid` 窗格 · 材质 `material`/`preset_materials()`/`image_material` · 灯光相机 `studio_lights`/`frame_scene`/`camera_at` · 规格驱动 `apply_spec`（含 loft）· 细进度 `stage()`/`progress()` · 收尾 `finish`（多视角/版本图/README/zip/状态埋点）· `render_views` · 增量 `open_blend`/`find`/`checkpoint`/`import_asset`/`turntable_glb` · 形态键 `add_shape_key`/`animate_shape_key`/`animate_shape_keys`）
- 骨骼/姿态：`scripts/b3d_rig.py`（`skeleton`/`humanoid_bones`/`bind_bone`/`bind_skin`/`pose`/`apply_pose`/`save_pose`/`list_poses`/`key_pose`/`animate`/`probe`；姿态库 `POSES` + `~/.blender-3d-builder/poses.json`）
- 模板与组合件：`templates/`（`cake-diorama` / `gift-stack` / `rig-mannequin` / `morph-blob`，`--template` 直接跑）· `scripts/b3d_parts.py`（`tree` / `gift_box` / `rivet_ring` / `bolt_ring`）· 规格 JSON 模板 `references/spec_template.json`
- 上下文触顶不是锁：旧会话别只发“继续”——开新会话，或发「≤80 行最小版立刻写文件执行」；恢复后先看已有文件与回执
- 验收双保险：`check_render.py` 客观数字 + 看图；发灰/过曝/发飘先按 `CHECK_REPORT.hints` 改

## 硬表面 build 约定（机器人/机械/工业品/道具；原文 PracticalSwan `hard-surface` MIT，完整 7 条 + 参数见 playbook「硬表面 / 展示级出图」）

1. **先参考后建模**：规格里写主轮廓宽高比；建完 `D.compare_reference(ref=..., objects=[...], iou_min=0.75, aspect_tol=0.08)` —— IoU < 0.75 或宽高比偏差 > 8% **不得交付**（按 hint 修比例/轮廓后重测）。**时机**：compare 放在 `B.finish` **之前**（finish 的 views 会改相机；之后要比先 `B.camera_at(同参)` 重设相机再比，否则是假数据）；`objects=` 只传主体网格（底座/展台别算）；参考图是实拍/非纯色背景 → 先 `py -3 scripts/ref_mask.py <ref> --out mask.png --preview p.png --symmetrize`（正视对称产品照；详见 playbook「参考图剪影比对」）再 `mask=` 传给 compare
2. **体块顺序**：大形 → 主分割（法兰/腰环/颈圈）→ 布尔开槽 → 倒角（`D.apply_stack` → HS_Bevel+HS_WeightedNormal）→ 紧固件阵列（循环 / `D.gn_builder`，不许手摆）→ 材质（`D.smart_material`）→ 出图（`D.turntable`+`D.camera_frame` 与 `studio_lights()/frame_scene()` 二选一）
3. **不得省结构**：厚法兰、内衬环、环箍、螺栓、靴底沿、手柄逐个建出；倒角范围、cutter 集合、gn_builder spec 等细节在 playbook
   - **积木（自有 MIT，`scripts/b3d_hardsurface.py`）**：`import b3d_hardsurface as HS` → `HS.flange_ring(name, center, normal="-Y", r_in, r_out, thickness, rivets=8, rivet_r=0.05, mat=W)` 法兰环+均匀半球铆钉；`HS.bolt_ring(name, center, axis="Z", radius, count=6, bolt_r=0.066, bolt_h=0.06, mat=W, radial=True)` 腰环径向螺栓；`HS.collar_stack(...)` 环箍；`HS.hex_cap(...)` 六角帽；`HS.annulus(...)` 素环。参数见 playbook「b3d_hardsurface 硬表面积木」
4. **QA 三坑**：`D.qa_check()` 默认**全量**检查场景全部 MESH（排除 `LD_*`；传 `objects=[...]` 可只查部分）——pass 才代表整机；交付前对所有 MESH `bpy.ops.object.transform_apply(scale=True)`（unapplied scale 会被 QA 报 error）；`D.smart_material` 只对球面类轻做旧，**别**对 100% 凸的圆柱环（腰环/王冠帽）用（整面发黑）

## 边界与不支持（先说清）

**环境**
- Windows 为主（macOS / Linux 未验证）；需要一台能安装 Blender 5.x 的机器——装不了 Blender 就用不了（winget / 官网指引见 [安装文档](references/installation.md)）
- 需要能启动 GUI 且工作区目录可写；纯服务器 / 容器等无 GUI 环境不支持
- Blender 4.x 及更早版本未验证（可以试，但不保证）
- `scripts/ref_mask.py` 需要系统 `py -3` + numpy + opencv；托管 Python 没有 cv2 会退 2 → 降级：不传 mask 直接用纯色背景原图比，或让用户手动给一张黑白 mask 图（主体全白、背景全黑）
- `b3d_detail.py` / `scripts/fine/` 只能在 Blender 内调用（依赖 numpy）
- 本地服务端口同一时间只服务一个 Blender 实例；多个会话同时建模会互相打断，按顺序跑

**能力**
- 单张参考图 = 概念 / 展示级还原；背面、被遮挡结构按常理补全
- 不做：1:1 量尺级复刻、面料物理垂感 / 布料解算、可直接生产的版型 / 纸样
- 骨骼仅 1 套 19 骨人形（`humanoid_bones`）；形态键 GLB 不会烘焙未应用的修改器；`--from-blend` 只 append 对象，不继承旧动作
- 剪影 IoU 阈值（0.75 / 8%）只适用于干净剪影；带阴影 / 非纯色背景先用 `ref_mask.py`
- 无平台产物面板 API：产物只落盘到工作区
- 时间 / 体量：单次 `run_build.py` 超时 420 s；只做静帧 + 短动画（转台 / 骨架 / 形态键），不接长片 / 实时动画；超体量先降级（减面 / 降分辨率）

**产物与文件**
- GLB 只含网格 + 材质（不含毛发曲线、灯光、相机）
- 只写 `<工作区>/<name>-demo/`（改款写 `<name>-v2/`）；不覆盖用户已有文件
- 数据外传与隐私：参考图只在本会话与工作区使用，不上传第三方；除交付用的预览图 `file_upload` 外，不把用户参考图 / 模型数据传到外部服务
- 导入格式：`import_asset` 仅支持 glb/gltf/obj/fbx/stl；不接受 STEP/IGES 等 CAD 原生格式；外部模型贴图可能丢

**合规**
- 不仿冒真实品牌 logo、受版权保护角色；真人照片：用户提供本人或已获授权的照片 → 可做卡通 / 风格化公仔，不做写实级人脸复刻；明星、公众人物及他人照片不做其形象
- 用用户提问的语言回复（规格确认卡、交付摘要同语言）
- 对外不承诺“分钟级 / 100% 还原”这类说法
- 照图只做外观近似，不宣称与品牌官方产品一致 / 正品；参考图带品牌特征时说明是「概念示意」

## 业务规则（硬约束）

**执行铁律**
- **“说要做”≠ 执行**：建模轮 = 写出 `build_<name>.py` → 执行（`run_build.py` 或 `blender_rpc.py execute_code --code-file … --summary`）→ 出现 `BUILD_SUMMARY`（或明确报错）。只有状态语 = 任务未执行，最严重失误，同一任务不允许第二次
- **先做完再汇报**：没拿到 `BUILD_SUMMARY` 前不得宣布“已开始 / 已完成 / 请稍等”就结束回合

**停等与门（模板见 playbook「规格确认门 & 改款流程」）**
- **开场不停车**：状态卡 + 自检后，只要有图/需求 → 同一回合进流程。唯一允许的日常停等 = **规格确认门**（默认开启，每次都确认）：先发规格确认卡，等用户回「按默认开 / 确认」或改数，之后一路做到交付（用户说「直接做 / 不用确认」则免门）
- **另外两个可停的情况**：要联网装 Blender 本体（winget）或下载旧插件（先经同意）；用户什么都没给。**Blender 已装、只缺 `b3d_bridge` → 本地直接 `setup --yes`，不问**
- **改款门**：用户说「改款：…」或指出「XX 太宽/太厚/太小」→ 先看上次交付的脚本 / `_scene.blend` → 回一张「改款方案」小卡（改哪个部件、哪个方向、幅度、输出到哪）**等确认**（用户说「直接改 / 不用确认」除外）→ 执行：原脚本参数化（顶部有尺寸变量）→ 改变量重跑到 `<工作区>/<name>-v2/`；否则 `run_build.py edit_x.py --from-blend <上次 _scene.blend>`（不写 `B.reset()`、`B.find` 定位、先 `B.checkpoint`）→ 新目录交付、原目录不动。方向要写清：厚度 / 宽度 / 长度 / 高度（例：「改款：壳体侧面 → 厚度方向收窄 15%」）

**产物与文件**
- **不覆盖用户文件**：产物只写 `<工作区>/<name>-demo/`；`save_as_mainfile` 前确认路径
- **一次只跑一个版本**：每轮 `B.reset()` 后整份重跑；`BUILD_SUMMARY` 里 `meshes/materials` 翻倍或出现 `.001` = 孤儿数据没清干净
- **技能在跑，侧栏就是状态页**：每回合开始 + 每个进度节点 `set` 后，`stylework_browser` 用参数式调用——`{"action":"list"}` → `{"action":"select","tabId":"<id>"}`（没有 8765 的页就 `{"action":"open","url":"http://127.0.0.1:8765/"}`）；页面报 `ERR_CONNECTION_REFUSED` 就重跑 `serve --detach` 再 `{"action":"navigate","url":"http://127.0.0.1:8765/","tabId":"<id>"}`。旧版子命令写法（`list`/`select`/`open` 单独作参数）在桌面端 1.12.4 起已换成 `action`/`url`/`tabId` 参数

**读图与预算**
- **读图约定（多图先拼再读）**：同一轮要看 >1 张图（多视角 / 多处特写 / 前后对比）时，先 `python <技能目录>/scripts/contact_sheet.py <out.png> <img1> <img2> … --cols 2 --badge` 拼成一张带序号角标的图，**只读这一张**（角标 1、2、3… 对回参数顺序，从左到右、从上到下）；同一轮并行读图 ≤1 张；单张长边 >1600 px 先缩图；报 `image-relay-busy` → 等 10–30 s 原样重试，别换方案
- **规格卡预算**：规格确认卡 / 改款方案卡从开场到发出 **≤1 分钟、读图 ≤2 次**（参考图 1 次 + 必要时 1 张拼图；**禁止**多轮裁剪 / zoom 反复读图）· **不写像素分析脚本**（PIL/numpy 掩膜、直方图、包围盒、连通域…）量尺寸——关键尺寸一律看图估一个数并标「估」，拿不准的进「待确认」让用户拍板 · 出卡后不回头重新量图（除非用户指出某处不对或要求重估）· 先出卡再补充——**预算 > 完美估算**

**技术**
- **节点按类型找**：`n.bl_idname == 'ShaderNodeBsdfPrincipled'`（中文界面节点名会本地化）
- **色值**：材质用线性 RGB；世界光强度 ≤ 0.6、曝光 0–0.2（过亮发灰）
- 承诺与合规口径 → 见「边界与不支持」（不在两处重复）

**元维护**
- 改完脚本跑 `python <技能目录>/scripts/selfcheck.py`（一条命令全量：compile+文档版本 → check → selftest → token 负向 → smoke → 状态页 → run_build 小场景 → tests → 文档 lint；`SELFCHECK_OK` 才算过）；改动记入 `CHANGELOG.md` 并 bump 顶部 `rules_version`
- **发布前校验的 ZIP 条目上限**：服务端「技能包校验」要求 ZIP 条目总数（**文件 + 目录都算**）≤ 100，超了报 `Too many ZIP entries`（桌面端只显示通用「未通过发布前校验」）→ 现 **62 文件 + 11 目录 = 73 条**；**加文件或恢复目录前先数条目**（1.1.6 已把原 `references/vendor/` 的 40 条移出以达标）

## 资源

**先用这 4 个（核心执行）**
- [scripts/run_build.py](scripts/run_build.py)——一键执行器：状态页自动埋点 + 断线自恢复 + `BUILD_SUMMARY` + `CHECK_REPORT`；支持 `--template` / `--variants` / `--from-blend` / `--ref`
- [scripts/b3d_lib.py](scripts/b3d_lib.py)——公共建模库（`import b3d_lib as B`；几何 / 材质 / 灯光 / 相机 / `apply_spec` / `progress` / `finish` / `open_blend` / `find` / `checkpoint` / `import_asset` / `turntable_glb`）
- [scripts/blender_env.py](scripts/blender_env.py)——部署与自检（`state` / `check` / `launch` / `selftest` / `setup`；优先本地安装随包 `scripts/b3d_bridge.py`）
- [scripts/b3d_bridge.py](scripts/b3d_bridge.py)——自研 Blender 插件（单文件 / 仅标准库 / 127.0.0.1:9876 / token 鉴权 / N 面板「B3D Bridge」）

**模板与扩展**
- [templates/](templates/README.md)——参数化模板库（`cake-diorama` / `gift-stack` / `rig-mannequin` / `morph-blob`，`run_build.py --template <名>`）
- [scripts/b3d_rig.py](scripts/b3d_rig.py)——骨骼绑定 · 姿态库 · 关键帧姿态动画
- [scripts/b3d_parts.py](scripts/b3d_parts.py)——组合件库（`tree` / `gift_box` / `rivet_ring` / `bolt_ring`）
- [scripts/b3d_hardsurface.py](scripts/b3d_hardsurface.py)——硬表面积木（`flange_ring` / `bolt_ring` / `collar_stack` / `hex_cap` / `annulus`；自有 MIT）
- [scripts/b3d_detail.py](scripts/b3d_detail.py) + [scripts/fine/](scripts/fine/)——精细度增强（EL4CTEO/blender-skills MIT 子集）
- [references/spec_template.json](references/spec_template.json)——读图规格 JSON 模板（尺寸 / 配色 / 部件 / 必做细节 / 验收阈值 / 变体）

**验收与视觉**
- [scripts/check_render.py](scripts/check_render.py)——渲染图自动质检（纯标准库；亮度 / 过曝 / 死黑 / 主体占比 / 居中 / 贴边 / 对比度 → `CHECK_REPORT`）
- [scripts/review_pair.py](scripts/review_pair.py)——参考图 vs 渲染图并排拼图（`REVIEW_IMAGE`）→ 多模态按 playbook §7 问卷评审
- [scripts/color_compare.py](scripts/color_compare.py)——主色比对（`COLOR_COMPARE`）
- [scripts/contact_sheet.py](scripts/contact_sheet.py)——多图网格拼图（`CONTACT_SHEET`；`--badge` 序号角标；`--variants` 自动拼 `<name>_sheet.png`）
- [scripts/ref_mask.py](scripts/ref_mask.py)——参考图抠剪影 mask（OpenCV GrabCut；`--symmetrize` / `--axis X` / `--rect` / `--iters` / `--fill-holes`；**需系统 `py -3` 带 numpy+cv2**，托管 Python 无 cv2 会报错退 2）→ 把 `mask=` 喂给 `D.compare_reference`
- [scripts/glb_check.py](scripts/glb_check.py)——GLB 头粗验（magic / version / length / meshes / BIN chunk → `GLB_CHECK`；run_build 自动跟跑）

**状态与协作**
- [scripts/status_page.py](scripts/status_page.py)——右侧边栏实时状态页（`serve --detach` / `set` / `reset` / `stop` / `card`；127.0.0.1:8765；多会话 `tasks` 注册表 + owner 级 reset）
- [scripts/mailbox.py](scripts/mailbox.py)——本地多 agent 协作信箱（可选；`send` / `inbox --agent stylework` / `ack` / `wait`；目录 `~/.agent-mailbox`）
- [scripts/blender_rpc.py](scripts/blender_rpc.py)——socket 客户端（`ping` / `get_scene_info` / `execute_code --code-file --summary`；仅回环地址，自动带 token）

**维护与参考**
- [scripts/selfcheck.py](scripts/selfcheck.py)——一键全量自检（9 步 → `SELFCHECK_OK`；`--json` 只打一行 `SELFCHECK_JSON`，`--fast` 跳过 run_build）
- [scripts/smoke_test.py](scripts/smoke_test.py)——技能包冒烟测试（小场景全链路，`SMOKE_OK/FAIL`）
- [tests/](tests/)——纯 Python 单测（`python tests/run_tests.py`）
- [evals/evals.json](evals/evals.json)——原生评测用例（v0：9 条，覆盖 trigger / capability / boundary / degraded，3 条 holdout）
- [tools/backup.py](tools/backup.py)——整个技能包 zip 备份/列出/还原（`backup` / `list` / `restore <zip> --force`）
- [references/playbook.md](references/playbook.md)——细节手册（模板 / 命令 / 阈值 / 规格驱动 / 硬表面·展示级 / 剪影比对 / 绑定）
- [references/modeling-recipes.md](references/modeling-recipes.md)——代码配方与常见问题速查
- [references/installation.md](references/installation.md) · [references/blender-socket-protocol.md](references/blender-socket-protocol.md) · [references/examples.md](references/examples.md)
- [CHANGELOG.md](CHANGELOG.md)——版本记录

## 反馈

- 遇到技能包的问题（装不上 / 跑报错 / 规则不对）：加 QQ **198038087** 反馈。
