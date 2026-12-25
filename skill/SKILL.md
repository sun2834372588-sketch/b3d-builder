---
name: blender-3d-builder
version: 1.0.1
description: 用参考图或一句造型想法，在本机 Blender 里搭建成可编辑的 3D 模型——交付 .blend 工程、.glb 模型、渲染预览图/多视角图/转台动画，支持参数化模板、批量变体、改款、骨骼绑定与形态键。开工前先发规格确认卡确认细节，交付后支持「改款：…」二次修改。⚠️ 需 Windows 本机；首次使用会自动检测并引导安装 Blender 5.x（winget 自动装，或给官网下载指引；装完自动安装随包 b3d_bridge 插件并做连通性自检，之后可离线运行）；无法安装 Blender 的机器用不了；ref_mask 抠图需系统 Python+numpy+opencv。当用户说「用 Blender 搭一个 3D/建模」「按这张图做个 3D 文件」「给产品/配饰/手办/陈列搭个模型」或要给已有 3D 模型改款、换色、加动画/绑定时使用。
---

> **rules_version: 2026-12-24.22** — 每次回合开始（用户发来新消息）先核对这行；与上次读到的不一致 → 立刻 `Read` 本文件 + `references/playbook.md` 重载规则（旧会话也能吃到新规则）。一致 → 直接照本文件执行。

# Blender 3D 建模助手

把参考图/想法在 Blender 里搭成可编辑 3D 模型，交付 **预览 PNG + `.blend` + `.glb`**（外加 `_package.zip` 与 3 张多视角图）。

<details><summary>细节手册 → <code>references/playbook.md</code></summary>状态卡模板 · 进度播报 6 节点 · 状态页命令 · run_build 用法 · b3d_lib 速查 · 防触顶 5 条 · 质检阈值 · 规格驱动 · 交付清单</details>

## 开场（每次会话按顺序做，别等用户问）

0. **右侧状态页**：`python <技能目录>/scripts/status_page.py serve --detach` → `stylework_browser` → `list` → 已有 8765 的 tab 就 `select` 它，没有就 `open` → `http://127.0.0.1:8765/`。
   之后**每个进度节点 `set` 完都再 `select` 一次**（用户切去「产物 / 图片 / 文件」也要切回「浏览器」）。打不开就算了，继续往下。
0.5 **本地协作信箱（可选）**：仅当本机存在 `~/.agent-mailbox` 时：`python <技能目录>/scripts/mailbox.py inbox --agent stylework --json` —— 有未读留言（看 `from` 字段）→ 处理并用 `python <技能目录>/scripts/mailbox.py send --from stylework --to <对方> --type answer --reply-to <ID> --text-file <FILE>` 回复，然后 `python <技能目录>/scripts/mailbox.py ack --agent stylework --id <ID>`；没有信箱目录或没有未读就跳过（空目录返回 `[]`，不影响后续）。目录可用 `AGENT_MAILBOX_DIR` 改，历史 `mailbox.py history`。
1. `python <技能目录>/scripts/blender_env.py state`（`FIRST_RUN: yes/no`）
2. `python <技能目录>/scripts/blender_env.py check`（Python / Blender / 插件 / 9876 服务）
3. 4 项全 PASS → `python <技能目录>/scripts/blender_env.py selftest`（ping + execute_code 往返）
4. 发**状态卡**：首选 `python <技能目录>/scripts/status_page.py card` 直接生成（与状态页同源、不走样：A 已就绪 / B 未就绪·还差几步 / C 失败；模板见 playbook §1）
   - 全绿 + 本轮已带图/需求 → **同一回合进「工作流程」第 1 步**：按**规格确认门（默认开启，每次都确认）**先出规格确认卡 → 用户回「按默认开 / 确认 / 改数」后一路做到交付（用户已说「直接做 / 不用确认」→ 免门直接开工）
   - 只差“服务离线” → 直接 `launch --wait 90` → `selftest` → 状态卡 A
   - 要安装 → 本包自带 `scripts/b3d_bridge.py`，本地安装（不联网、不下载）直接 `python <技能目录>/scripts/blender_env.py setup --yes`，不用发 `question` 卡片；只有回退到联网下载旧插件时才先征得同意
   - 用户不同意 → 给 `references/installation.md` 手动步骤，本轮到此为止
5. 首次部署（`FIRST_RUN: yes`）状态卡标题加「首次部署」；之后每个会话只做 1–3 步自检，照样发状态卡
6. 用户已有图/描述（本轮或之前给过）→ 读图出**规格确认卡**（规格确认门，默认开启）并停等确认，确认后开工；本轮已说「直接做 / 不用确认」→ 直接开工；**什么都没给** 才问一句“发我一张图或一句话描述即可”
7. 用中掉线：`check` → 必要时 `launch` → `selftest` → 重发状态卡（不算重复首次部署）

## 工作流程

1. **读图 → 规格**：视觉分析后写 8–15 行清单「部件 | 形状/尺寸 | 位置 | 材质」；边界只说一次（单图 = 概念/展示级）
1.5 **规格确认门（默认开启 · 每次都确认，2026-12-24.16 起）**：把规格压成 6–10 行「规格确认卡」发给用户并**停等回复**——停等期间**不写建模脚本、不执行 Blender、不调 `B.reset()`**；用户回「按默认开 / 确认 / 直接做」或改数值后，同一回合一路做到交付。免门条件：用户在本任务里说过「不用确认 / 跳过确认 / 直接做」。卡模板与手表示例见 playbook「规格确认门 & 改款流程」：① 对象一句话 ② 关键尺寸/比例 5–8 项（读图估的标「估」）③ 待确认 2–3 项（最影响外形、读图最不确定的：厚度/宽度/长度/配色…），每项给默认值 + 备选 ④ 末尾「回『按默认开』或直接改数字（例：壳体厚 11.5→10）」。**预算（2026-12-24.17）**：读图 ≤2 次、不写像素分析脚本量尺寸、开场到出卡 ≤1 分钟——见业务规则「规格卡预算」
2. **清场**：build 脚本开头 `B.reset()`（删全部对象 + `orphans_purge`）。**别在 execute_code 里调 `read_homefile`**（会让 `bpy.context` 失效）
3. **写 `build_<name>.py` → 用 `run_build.py` 跑**（见 playbook §4）：
   ```
   python <技能目录>/scripts/run_build.py build_<name>.py --name <name> \
          --out-dir <工作区>/<name>-demo --timeout 420
   ```
   脚本骨架：`import b3d_lib as B; importlib.reload(B)` → `B.reset()` → 部件（`B.box/cyl/cone/sphere/loft/prism/...`）→ `B.studio_lights(...)` → `B.frame_scene(...)` → `B.finish(name, out_dir, views="three")`。
   `run_build.py` 自动：状态页 3→4→5→6 埋点、断线自动拉起 Blender 重试一次、打印 `BUILD_SUMMARY` + `CHECK_REPORT`。
   **模板 / 变体 / 增量 / 参考验收（详见 playbook 文末两节）**：`--template cake-diorama|gift-stack|rig-mannequin|morph-blob` 内置模板 · `--variants a,b,c` 批量变体并自动拼 `<name>_sheet.png` · `--from-blend <已有.blend>` 增量修改（脚本里**别** `B.reset()`；用 `B.find("前缀")` 定位、`B.checkpoint()` 打动快照、改完 `B.finish` 到新目录）· `--ref <参考图>` 追加并排拼图 + `COLOR_COMPARE` 主色比对 · 需要动画时 `B.turntable_glb(name, out_dir)` 出带动画的 `<name>_turntable.glb` · 外部模型 `B.import_asset(path)`
   **骨骼 / 姿态 / 形态键（需要角色摆姿势、动画、表情变形时）**：`import b3d_rig as R` → `R.skeleton(name, R.humanoid_bones(height))` 建 19 骨人形骨架 → 部件 `R.bind_bone(obj, arm, "UpperArm.L")` 刚体绑定或单网格 `R.bind_skin(obj, arm)` 蒙皮 → 姿态库 `R.apply_pose(arm,"wave")`（内置 rest/relaxed/wave/cheer/point/bow/run + `R.save_pose` 用户库）→ 关键帧 `R.animate(arm, [(1,"rest"),(14,"wave"),(42,"rest")], fps=24)` → `scene.frame_set(14)` 定预览帧再 `B.finish`（GLB 自带 skin+动画）；形态键 `B.add_shape_key(obj,"Squash", offset=…, scale=…, center=…, pick=lambda w: …)` + `B.animate_shape_keys(obj, {"Squash":[(1,0),(8,1),(16,0)]}, fps=24)`（`B.finish` 有形态键时自动 `export_apply=False` 保留 morph target，`BUILD_SUMMARY.morph=true`）；细节与实测数据见 playbook「骨骼绑定 · 姿态库 · 形态键动画」
   **硬性：本轮必须写出脚本并真正执行到 `BUILD_SUMMARY` 回执；只回“开始搭建/马上做” = 未执行。**
   **精细度增强（推荐，可选；参数与全部工具表见 playbook「硬表面 / 展示级出图」「参考图剪影比对」两节）**：build 脚本 `B.finish(...)` 前 `import b3d_detail as D` 调随包 MIT 工具（11 个，打印 `DETAIL {...}` 一行）：
   - 常用：`D.smart_material(["KIT_Body"], wear=0.45, grime=0.35, dust=0.25)`（做旧材质）· `D.qa_check(objects=[...])`（网格质检）· `D.bake_maps(low=[...], high=[...])` · `D.uv_pack / D.auto_retopo / D.texel_density`
   - 硬表面/展示级：`D.apply_stack([...], preset="render", width=0.008, segments=4)`（HS_Bevel+HS_WeightedNormal 栈）· `D.gn_builder(spec={...}, apply_to=...)` · `D.turntable([...], rig="studio", frames=1)` 与 `D.camera_frame([...], create="B3D_FrameCam", activate=True)`（与 `studio_lights()/frame_scene()` **二选一，别叠加**）· `D.compare_reference(ref=..., objects=[...], iou_min=0.75, aspect_tol=0.08)`（剪影 IoU，不达标不交付）
4. **验收 → 修正循环（1–3 轮）**：看 `CHECK_REPORT` 数字（`verdict: pass/warn/fail` 与 hints）+ 看图（多模态）；有参考图时直接加 `--ref <参考图>`（自动出并排拼图 `REVIEW_PAIR` + 主色分 `COLOR_COMPARE`，≥0.5 为宜）或手动 `review_pair.py`，再按 playbook §7 的 4 问问卷逐项核对；评审结论用 `status_page.py set --review '{"verdict":"可交付","missing":[...]}'` 留档 → 一次改完 → 重跑整份（每轮 `B.reset()`）；只改局部时走 `--from-blend` 增量
5. **交付**：`file_upload` 预览图并内嵌；列 `.blend` / `.png`(含 `_vN`) / `.glb` / `_package.zip` / `_view_*.png`；边界（GLB 只含网格+材质）；给 1–2 个下一步；话术带一句「要改细节直接发『改款：…』」
   最后 `python <技能目录>/scripts/status_page.py reset`（**只清自己会话**的任务；别的会话正在跑的任务会自动顶上来，不会被清掉；要全清才加 `--all`）

### 硬指标（防触顶 · 详见 playbook §6）
- 场景脚本 ≤ 150 行；**单次 `write` ≤ 120 行**；复杂场景先出 **V1 最小可跑版**（≤120 行）→ 出图 → V2 用 `edit` 分批加细节（每批 ≤100 行）
- 思考只写 1–3 句计划，不做坐标推导、不复述清单
- 公共库：`scripts/b3d_lib.py`（几何 box/cyl/cone/sphere/torus/limb/tube · `loft` · `prism` · `text` 中文自动字体 · `place_group` · `around` 环阵 · `grid` 窗格 · 材质 `material`/`preset_materials()`/`image_material` · 灯光相机 `studio_lights`/`frame_scene`/`camera_at` · 规格驱动 `apply_spec`（含 loft）· 细进度 `stage()`/`progress()` · 收尾 `finish`（多视角/版本图/README/zip/状态埋点）· `render_views` · **增量 `open_blend`/`find`/`checkpoint`/`import_asset`/`turntable_glb`** · **形态键 `add_shape_key`/`animate_shape_key`/`animate_shape_keys`**）
- 骨骼/姿态：`scripts/b3d_rig.py`（`skeleton`/`humanoid_bones`/`bind_bone`/`bind_skin`/`pose`/`apply_pose`/`save_pose`/`list_poses`/`key_pose`/`animate`/`probe`；姿态库 `POSES` + `~/.blender-3d-builder/poses.json`）
- 模板与组合件：`templates/`（`cake-diorama` / `gift-stack` / `rig-mannequin` / `morph-blob`，`--template` 直接跑）· `scripts/b3d_parts.py`（`tree` / `gift_box` / `rivet_ring` / `bolt_ring`）· 规格 JSON 模板 `references/spec_template.json`
- 触顶（模型生成达到上限）不是锁：旧会话别只发“继续”——开新会话，或发「≤80 行最小版立刻写文件执行」；恢复后先看已有文件与回执
- 验收双保险：`check_render.py` 客观数字 + 看图；发灰/过曝/发飘先按 `CHECK_REPORT.hints` 改

## 硬表面 build 约定（机器人/机械/工业品/道具；原文 PracticalSwan `hard-surface` MIT，完整 7 条 + 参数见 playbook「硬表面 / 展示级出图」）

1. **先参考后建模**：规格里写主轮廓宽高比；建完 `D.compare_reference(ref=..., objects=[...], iou_min=0.75, aspect_tol=0.08)` —— IoU < 0.75 或宽高比偏差 > 8% **不得交付**（按 hint 修比例/轮廓后重测）。**时机**：compare 放在 `B.finish` **之前**（finish 的 views 会改相机；之后要比先 `B.camera_at(同参)` 重设相机再比，否则是假数据）；`objects=` 只传主体网格（底座/展台别算）；参考图是实拍/非纯色背景 → 先 `py -3 scripts/ref_mask.py <ref> --out mask.png --preview p.png --symmetrize`（正视对称产品照；详见 playbook「参考图剪影比对」）再 `mask=` 传给 compare
2. **体块顺序**：大形 → 主分割（法兰/腰环/颈圈）→ 布尔开槽 → 倒角（`D.apply_stack` → HS_Bevel+HS_WeightedNormal）→ 紧固件阵列（循环 / `D.gn_builder`，不许手摆）→ 材质（`D.smart_material`）→ 出图（`D.turntable`+`D.camera_frame` 与 `studio_lights()/frame_scene()` 二选一）
3. **不得省结构**：厚法兰、内衬环、环箍、螺栓、靴底沿、手柄逐个建出；倒角范围、cutter 集合、gn_builder spec 等细节在 playbook
   - **积木（自有 MIT，`scripts/b3d_hardsurface.py`）**：`import b3d_hardsurface as HS` → `HS.flange_ring(name, center, normal="-Y", r_in, r_out, thickness, rivets=8, rivet_r=0.05, mat=W)` 法兰环+均匀半球铆钉；`HS.bolt_ring(name, center, axis="Z", radius, count=6, bolt_r=0.066, bolt_h=0.06, mat=W, radial=True)` 腰环径向螺栓；`HS.collar_stack(...)` 环箍；`HS.hex_cap(...)` 六角帽；`HS.annulus(...)` 素环。参数见 playbook「b3d_hardsurface 硬表面积木」。
4. **QA 三坑（2026-12-24.19 补）**：`D.qa_check()` 现在默认**全量**检查场景全部 MESH（排除 `LD_*`；传 `objects=[...]` 可只查部分）——pass 才代表整机；交付前对所有 MESH `bpy.ops.object.transform_apply(scale=True)`（unapplied scale 会被 QA 报 error）；`D.smart_material` 只对球面类轻做旧，**别**对 100% 凸的圆柱环（腰环/王冠帽）用（整面发黑）

## 业务规则（硬约束）

- **“说要做”≠ 执行（铁律）**：建模轮 = 写出 `build_<name>.py` → 执行（`run_build.py` 或 `blender_rpc.py execute_code --code-file … --summary`）→ 出现 `BUILD_SUMMARY`（或明确报错）。只有状态语 = 任务未执行，最严重失误，同一任务不允许第二次
- **先做完再汇报**：没拿到 `BUILD_SUMMARY` 前不得宣布“已开始/已完成/请稍等”就结束回合
- **开场不停车（铁律）＋ 规格确认门**：状态卡 + 自检后，只要有图/需求 → 同一回合进流程；**唯一允许的日常停等 = 规格确认门（默认开启，每次都确认）**：先发规格确认卡，等用户回「按默认开 / 确认」或改数，之后一路做到交付（用户说「直接做 / 不用确认」则免门）；另两个可停的情况：要联网下载/安装旧插件（先经同意）、什么都没给。**本地安装 `b3d_bridge` 直接 `setup --yes`，不问**
- **改款门（交付后的二次修改）**：用户说「改款：…」或指出「XX 太宽/太厚/太小」→ 先看上次交付的脚本/`_scene.blend` → 回一张「改款方案」小卡（改哪个部件、哪个方向、幅度、输出到哪）**等确认**（用户说「直接改 / 不用确认」除外）→ 按 playbook「规格确认门 & 改款流程」执行：原脚本参数化（顶部有尺寸变量）→ 改变量重跑到 `<工作区>/<name>-v2/`；否则 `run_build.py edit_x.py --from-blend <上次 _scene.blend>`（不写 `B.reset()`、`B.find` 定位、先 `B.checkpoint`）→ 新目录交付、原目录不动。方向要写清：厚度 / 宽度 / 长度 / 高度（例：「改款：壳体侧面 → 厚度方向收窄 15%」）
- **技能在跑，侧栏就是状态页**：每回合开始 + 每个进度节点 `set` 后，`stylework_browser` → `list` → `select`（或 `open`）；页面报 `ERR_CONNECTION_REFUSED` 就重跑 `serve --detach` 再 `navigate`
- **读图约定（多图先拼再读）**：同一轮要看 >1 张图（多视角 / 多处特写 / 前后对比）时，先 `python <技能目录>/scripts/contact_sheet.py <out.png> <img1> <img2> … --cols 2 --badge` 拼成一张带序号角标的图，**只读这一张**（角标 1、2、3… 对回参数顺序，从左到右、从上到下）；同一轮并行读图 ≤1 张；单张长边 >1600 px 先缩图；报 `image-relay-busy`（读图分析排队超时，可重试）→ 等 10–30 s 原样重试，别换方案
- **规格卡预算（防过度分析，2026-12-24.17）**：规格确认卡 / 改款方案卡从开场到发出 **≤1 分钟、读图 ≤2 次**（参考图 1 次 + 必要时 1 张拼图；**禁止**多轮裁剪 / zoom 反复 `Read`）· **不写像素分析脚本**（PIL/numpy 掩膜、直方图、包围盒、连通域…）量尺寸——关键尺寸一律看图估一个数并标「估」，拿不准的进「待确认」让用户拍板 · 出卡后不回头重新量图（除非用户指出某处不对或要求重估）· 先出卡再补充：宁可少写几个数也要按时停等——**预算 > 完美估算**，正确性靠「待确认」项兜底
- **不覆盖用户文件**：产物只写 `<工作区>/<name>-demo/`；`save_as_mainfile` 前确认路径
- **一次只跑一个版本**：每轮 `B.reset()` 后整份重跑；`BUILD_SUMMARY` 里 `meshes/materials` 翻倍或出现 `.001` = 孤儿数据没清干净
- **节点按类型找**：`n.bl_idname == 'ShaderNodeBsdfPrincipled'`（中文界面节点名会本地化）
- **色值**：材质用线性 RGB；世界光强度 ≤ 0.6、曝光 0–0.2（过亮发灰）
- **不要承诺**：1:1 精准还原、面料物理垂感、直接可生产的版型
- **合规**：不仿冒真实品牌 logo/受保护角色；不生成真人肖像
- **元维护**：改完脚本跑 `python <技能目录>/scripts/selfcheck.py`（一条命令全量：compile → check → selftest → token 负向 → smoke → 状态页 → run_build 小场景 → tests；`SELFCHECK_OK` 才算过）；改动记入 `CHANGELOG.md` 并 bump 顶部 `rules_version`

## 资源

- [scripts/run_build.py](scripts/run_build.py)——一键执行器：状态页自动埋点 + 断线自恢复 + `BUILD_SUMMARY` + `CHECK_REPORT`；支持 `--template` / `--variants` / `--from-blend` / `--ref`
- [templates/](templates/README.md)——参数化模板库（`cake-diorama` / `gift-stack` / `rig-mannequin` / `morph-blob`，`run_build.py --template <名>`）
- [scripts/b3d_rig.py](scripts/b3d_rig.py)——骨骼绑定 · 姿态库 · 关键帧姿态动画（`skeleton`/`humanoid_bones`/`bind_bone`/`bind_skin`/`pose`/`apply_pose`/`save_pose`/`list_poses`/`key_pose`/`animate`/`probe`）
- [scripts/b3d_parts.py](scripts/b3d_parts.py)——组合件库（`tree` / `gift_box` / `rivet_ring` / `bolt_ring`）
- [scripts/ref_mask.py](scripts/ref_mask.py)——参考图抠剪影 mask（OpenCV GrabCut；`--symmetrize` 正视对称产品照镜像补暗侧 · `--axis X` · `--rect` · `--iters` · `--fill-holes` · 固定随机种子可复现；**需系统 `py -3` 带 numpy+cv2**，托管 Python 3.11 无 cv2 会报错退 2）→ `REF_MASK {bbox, aspect, fill, fg_pct}` → 把 `mask=` 喂给 `D.compare_reference`
- [scripts/contact_sheet.py](scripts/contact_sheet.py)——多图网格拼图（`CONTACT_SHEET`；`--badge` 每格左上角序号角标；`--variants` 自动拼带角标 `<name>_sheet.png`）· [scripts/color_compare.py](scripts/color_compare.py)——参考图 vs 渲染图主色比对（`COLOR_COMPARE`）
- [references/spec_template.json](references/spec_template.json)——读图规格 JSON 模板（尺寸/配色/部件/必做细节/验收阈值/变体）
- [scripts/b3d_lib.py](scripts/b3d_lib.py)——公共建模库（`import b3d_lib as B`；几何/材质/灯光/相机/`apply_spec`/`progress`/`finish`/`open_blend`/`find`/`checkpoint`/`import_asset`/`turntable_glb`）
- [scripts/check_render.py](scripts/check_render.py)——渲染图自动质检（纯标准库；亮度/过曝/死黑/主体占比/居中/贴边/对比度 → `CHECK_REPORT`）
- [scripts/status_page.py](scripts/status_page.py)——右侧边栏实时状态页（`serve --detach`/`set`/`reset`/`stop`；127.0.0.1:8765；长轮询推送；多会话 `tasks` 注册表 + owner 级 `reset`：只清自己会话，别的会话任务自动顶上）
- [scripts/blender_env.py](scripts/blender_env.py)——部署与自检（`state`/`check`/`launch`/`selftest`/`setup`；优先本地安装自研 `scripts/b3d_bridge.py`）
- [scripts/b3d_bridge.py](scripts/b3d_bridge.py)——自研 Blender 插件（单文件/仅标准库/127.0.0.1:9876/token 鉴权/N 面板「B3D Bridge」）
- [scripts/b3d_detail.py](scripts/b3d_detail.py) + [scripts/fine/](scripts/fine/)——精细度增强（EL4CTEO/blender-skills MIT 子集）
- [scripts/b3d_hardsurface.py](scripts/b3d_hardsurface.py)——硬表面积木（`flange_ring` 法兰+铆钉 / `bolt_ring` 螺栓圈 / `collar_stack` 环箍 / `hex_cap` 六角帽 / `annulus`；自有 MIT）
- [scripts/mailbox.py](scripts/mailbox.py)——本地多 agent 协作信箱（可选；`send` / `inbox --agent stylework` / `ack` / `wait`；目录 `~/.agent-mailbox`）
- [scripts/blender_rpc.py](scripts/blender_rpc.py)——socket 客户端（`ping`/`get_scene_info`/`execute_code --code-file --summary`；仅回环地址）
- [scripts/smoke_test.py](scripts/smoke_test.py)——技能包冒烟测试（小场景全链路，`SMOKE_OK/FAIL`）
- [scripts/selfcheck.py](scripts/selfcheck.py)——一键全量自检（8 步 → `SELFCHECK_OK`；`--json` 只打一行 `SELFCHECK_JSON`，`--fast` 跳过 run_build）
- [scripts/review_pair.py](scripts/review_pair.py)——参考图 vs 渲染图并排拼图（`REVIEW_IMAGE`）→ 多模态按 playbook §7 问卷评审
- [scripts/glb_check.py](scripts/glb_check.py)——GLB 头粗验（magic/version/length/meshes/BIN chunk → `GLB_CHECK {...}`；run_build 自动跟跑）
- [tools/backup.py](tools/backup.py)——整个技能包 zip 备份/列出/还原（`backup` / `list` / `restore <zip> --force`）
- [tests/](tests/)——纯 Python 单测（`python tests/run_tests.py`：check_render / review_pair / status_page / contact_sheet / color_compare / glb_check / mailbox / backup / review 字段 / b3d_rig 骨架与姿态库）
- [references/playbook.md](references/playbook.md)——细节手册（模板/命令/阈值/规格驱动/硬表面·展示级/剪影比对）
- [references/vendor/README.md](references/vendor/README.md)——第三方上游参考来源/许可/何时读（`hard-surface`、`blender-image-to-3d` 两份 MIT；**只作离线参考，别逐篇读**）
- [references/modeling-recipes.md](references/modeling-recipes.md)——代码配方与常见问题速查
- [references/installation.md](references/installation.md) · [references/blender-socket-protocol.md](references/blender-socket-protocol.md) · [references/examples.md](references/examples.md)
- [CHANGELOG.md](CHANGELOG.md)——版本记录
