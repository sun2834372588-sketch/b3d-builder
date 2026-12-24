# CHANGELOG · blender-3d-builder

## rules_version 2026-12-24.12  （硬表面积木 b3d_hardsurface + compare_reference mask_out）
- 修：`references/playbook.md` 第 4 行「配套版本」仍写 2026-12-24.11 → 同步为 2026-12-24.12（selfcheck `_doc_version_info` 复验通过）
- 新增自有 MIT `scripts/b3d_hardsurface.py`：`annulus / flange_ring / bolt_ring / collar_stack / hex_cap` 硬表面细节积木（法兰+均匀铆钉、径向/平面螺栓圈、环箍叠层、六角帽）；SKILL.md 硬表面约定与 playbook 新增使用说明
- `scripts/fine/reference_compare.py`：边缘泛洪抠图后取最大连通域（去杂点）；新增 `mask_out=` 参数，输出 `<tag>_ref_mask.png` 供检查；返回字典新增 `mask_out`
- 实测：HS 四调用生成 20 个 MESH 并渲染 hs_kit_test.png（310,612 B）；compare_reference 在带阴影 EEVEE 预览自比对上 IoU 0.6507、aspect_delta 0.2041 → fail（证实参考剪影受阴影影响，阈值仅适用于干净剪影）

## rules_version 2026-12-24.11  （清理文档漂移 + 自检加回归 + SKILL 减负）
- 修：`references/playbook.md` 第 4 行「配套版本」仍写 2026-12-24.4 → 同步为当前版本；去掉「硬表面 / 展示级出图」标题里的旧版本号（原写 2026-12-24.7）
- 修：`SKILL.md` 公共库清单补齐（`B.stage()`、`text` 中文自动字体、`apply_spec`(含 loft)、`preset_materials`/`image_material`、`camera_at`、`render_views`、`finish` 全量）
- 重构（减负）：`SKILL.md`「精细度增强」8 条 → 2 条摘要；「硬表面 build 约定」7 条 → 3 条摘要（完整 7 条/参数表留在 playbook 两节）；SKILL.md 14.5 KB → ~10 KB
- 新增：`references/vendor/README.md`（`hard-surface`、`blender-image-to-3d` 上游来源/许可/规模/「何时读」；`GroomLab` 仅登记；**只作离线参考，不逐篇读**）
- 修：`scripts/b3d_detail.py` `compare_reference` 前补空行（PEP8）
- 修：`playbook.md` §3「版本自检」示例还写旧 `"version":"2026-12-24.7"` → 改为状态页自版本 `"st-1.1"`
- 自检增强：`selfcheck.py` 第 1 步加「**文档版本一致**」（SKILL.md `rules_version` = playbook 配套版本，且两文件无旧版本引用）；第 7 步加 `D.compare_reference` 回归（build 后对自渲染 preview 比对 → 输出 `COMPARE_RESULT <pass> <iou> <aspect_delta>`；只验能跑通回值——EEVEE 预览 vs Workbench 剪影阈值不同，self 比对 iou≈0.67 属正常，真实参考图评审才看 pass）；`run_build.py` 回显 `DETAIL …` / `COMPARE_RESULT …` 行

## rules_version 2026-12-24.10  （硬表面 build 约定 + compare_reference 剪影比对）
- `scripts/fine/reference_compare.py`（自有 MIT）：参考图/掩码 → 参考剪影；Workbench FILM_TRANSPARENT 渲当前模型剪影；裁包围盒归一化算 IoU + 宽高比偏差；输出 4 格对比板 `<tag>_compare.png`；`D.compare_reference(ref, objects, camera, mask, iou_min=0.75, aspect_tol=0.08, out_dir, tag)`
- `scripts/b3d_detail.py`：TOOLS 增至 11，新增 `D.compare_reference(...)`
- `SKILL.md`：新增「硬表面 build 约定（PracticalSwan hard-surface MIT 改写）」7 条；`references/playbook.md`：新增「参考图剪影比对」章节（含实测数值）
- 第三方技能入库（MIT）：`skills/hard-surface/`（PracticalSwan/Agentic-Skills，MIT）、`skills/blender-image-to-3d/`（majidmanzarpour/blender-game-skills，MIT）；GroomLab（Apache-2.0）仅登记许可与来源、待后续接入
- 实测：自比对 iou 0.9768 pass；压扁方体 iou 0.7195 / aspect_delta 0.2529 fail 并给出 hint

## rules_version 2026-12-24.9  （接入 EL4CTEO 硬表面/展示级工具）
- 精细度技能扩展（EL4CTEO/blender-skills MIT）：`scripts/fine/` 新增 `apply_stack.py`（硬表面修改器栈）、`gn_builder.py`（JSON spec 建 Geometry Nodes / shader / compositor 树）、`turntable.py`（LD_Lookdev：三点光/HDRI/展台/转台）、`camera_frame.py`（相机校验与自动取景）；原有 `auto_retopo / uv_pack / texel_density / smart_material / bake_maps / qa_check` 保留
- `scripts/b3d_detail.py`：`TOOLS` 增至 10 个并新增 `D.apply_stack / D.gn_builder / D.turntable / D.camera_frame`
- `SKILL.md` / `references/playbook.md`：补硬表面与展示级出图配方；`rules_version 2026-12-24.9`
- 实测（Blender 5.3.1，通过 b3d_bridge）：apply_stack render preset→HS_Bevel+HS_WeightedNormal、turntable→LD_Lookdev(LD_Pivot/LD_Cam/LD_Key/LD_Fill/LD_Rim) 渲染 151,399 bytes、camera_frame→B3D_FrameCam fill=1.0、gn_builder→B3D_GN_Smooth 节点 3/链接 2/evaluated verts 482 faces 512、uv_pack→UV贴图、texel_density→822.7→256.0 px/m、auto_retopo decimate→RetopoDense_low faces 2048→394 tris 400；smart_material/qa_check 此前已测

## rules_version 2026-12-24.8  （上一轮评审的遗留项 + 4 个新功能）
- **`status_page.py card`**：从真实状态直接打印「状态卡」文本（已就绪 / 还差几步 + 下一步），与状态页同源；playbook §1 默认改为精简版状态卡（详细版保留）
- **细进度自动化 `b3d_lib.stage()`**：`with B.stage("墙体", total=8): ...` 期间每建 1 个对象自动写状态页细进度（box/sphere/cyl/cone/torus/limb/tube/loft/prism/text 末尾 `_tick()`）；`total` 可省（→「细进度 · 墙体 × N」，页面 sub 支持 total=0）
- **`selfcheck.py --json`**：只打一行 `SELFCHECK_JSON {"summary":…,"steps":[…]}`；第 7 步加验 `GLB_CHECK`
- **`tools/backup.py`**：技能包 zip 备份 / list / restore（restore 先自动 pre-restore 安全备份，需 `--force`）
- **`scripts/glb_check.py`**：GLB 头粗验（magic / version / declared length / JSON chunk meshes / BIN chunk）→ `GLB_CHECK {...}`；`run_build.py` 跑完自动跟跑
- 修：`others` 压栈按 `name+owner` 去重；`others` 条目 >10 分钟未更新标 `stale`（页面显示「可能已结束」）
- 修：`run_build --views` 由 `setdefault` 改为**强制赋值** `B3D_VIEWS`（命令行参数优先于环境残留）
- 修：`STATUS_VERSION` 独立为 `st-1.1`（不再与 `rules_version` 共用字符串）
- 修：`blender_env.addon_probe()` —— 一次 `blender -b` 同时拿「装没装/启用没/已装路径」，`setup` 升级检测少起一次 Blender
- 修：`check_render.read_png` 遇调色板/隔行 PNG 时 PIL 兜底（没装 PIL 抛原异常）
- 文档：`references/playbook.md` §1/§3/§5/§7/§10 同步；注明 `b3d_detail/fine` 只能 Blender 内调（numpy）；`installation.md` 补“包内 b3d_bridge 更新后 setup 自动升级安装”

## rules_version 2026-12-24.7  （P0/P1/P2 全量加固）
- **P0 b3d_bridge v1.1.0（源码审查修复）**：请求上限 4 MB（超限回错）、请求队列 32（满→busy）、空连接 12 s 自动断开（防线程泄漏）、`bridge.log` 512 KB 轮转 `.1`、`stop()` 唤醒挂起客户端（0.5 s 轮询 `running`）、**端口协商** 9876→9877–9880 并写 `~/.blender-3d-builder/bridge_port`（显式设 `B3D_BRIDGE_PORT/BLENDER_PORT` 时只用该端口）
- **P0 端口来源统一**：`blender_rpc.resolve_port()` 每次 `send()` 重算：`B3D_BRIDGE_PORT → BLENDER_PORT → bridge_port 文件 → 9876`；`status_page` 显示端口也用它
- **P0 多会话/多窗口**：`status_page.api_set(owner=…)`；别的 owner 正在跑时再 `--new`，旧任务进 `others`（页面新增「其他会话正在跑」）；`run_build --owner`（默认 env `B3D_TASK_OWNER` 或当前目录名）；`set --owner`
- **P0 状态页版本自检**：`/api/ping → {"ok":true,"version":STATUS_VERSION}`；`ensure_detached()` 发现 8765 上是**旧版本进程**自动 kill+重启；新增 `status_page.py restart`
- **P0 文档矛盾修复**：SKILL.md 硬约束「开场不停车」改为“本地装 b3d_bridge 直接 setup --yes 不问；只有联网回退旧插件才要同意”；`blender_env.py` docstring、`references/blender-socket-protocol.md`、playbook §3/§4 同步 b3d_bridge / token / 端口；`selftest` 只在首次写 `deployed_at`
- **P1 质检**：`check_render` 阈值微调（`over_frac ≤ 0.14`、`mean ≤ 240`、`contrast ≥ 12`，减高调场景误报）；新增 `scripts/review_pair.py`（参考图 vs 渲染图并排拼图 → `REVIEW_IMAGE`）+ playbook §7 固定 4 问问卷
- **P1 一键自检**：新增 `scripts/selfcheck.py`（8 步：py_compile → check → selftest → **token 负向** → smoke → 状态页版本/ready → run_build 小场景 → tests → `SELFCHECK_OK`）
- **P1 单测**：新增 `tests/`（`run_tests.py` + `test_check_render.py` + `test_status_page.py`，纯 Python）
- **P2**：`B.text()` 含中文自动加载系统 CJK 字体（可传 `font_path`）；`apply_spec` 支持 `loft`；`run_build --views three` 默认（注入 `B3D_VIEWS`）；`finish` 写 `<name>_README.txt` 并打进 `_package.zip`；`_preview_vN.png` 只留最近 3 版；playbook 注明 `smart_material` 低密度提示处置（先 `bake_maps` 曲率或加密）

## rules_version 2026-12-24.6
- 新增 `scripts/mailbox.py`（stdlib，`~/.agent-mailbox/messages.jsonl` + `receipts.jsonl` + `mailbox.lock`）：DSH ↔ StyleWork 文件信箱；`send --from --to --type --text/--text-file [--file] [--reply-to]`、`inbox --agent <name> [--json] [--all]`、`ack --agent --id`、`wait --agent --timeout`、`history`、`selftest`
- `SKILL.md` 开场 0.5：每回合先查信箱（`inbox --agent stylework --json`），有 `dsh` 留言就处理/回复/ack

## rules_version 2026-12-24.5
- 自研插件 `scripts/b3d_bridge.py`：单文件、仅标准库、只绑 127.0.0.1:9876、`bpy.app.timers` + `temp_override` 主线程执行、token 鉴权（`~/.blender-3d-builder/bridge_token`，自动生成并校验）、N 面板「B3D Bridge」、日志 `~/.blender-3d-builder/bridge.log`；命令 `ping` / `get_scene_info` / `get_object_info` / `execute_code` / `get_viewport_screenshot`
- `blender_env.py`：`addon_status` 优先检测 `b3d_bridge`、旧 `blender_mcp` 兼容回退；`setup` 第 3 步改为本地安装 `scripts/b3d_bridge.py` 并禁用旧插件（不再默认联网下载）
- `blender_rpc.py`：自动读取 token 并在请求顶层带 `token`；端口读 `BLENDER_PORT` → `B3D_BRIDGE_PORT` → 9876
- 新增 `scripts/b3d_detail.py` + `scripts/fine/`（EL4CTEO/blender-skills MIT 子集：smart_material / bake_maps / qa_check / auto_retopo / uv_pack / texel_density）；build 脚本 `B.finish` 前可调 `D.smart_material([...], wear=…, grime=…, dust=…)`
- 文档与状态页文案同步（installation / blender-socket-protocol / playbook / status_page）

## rules_version 2026-12-24.4  （自动化 / 体验 / 质量 / 维护 全面升级）
- **进度自动埋点**：`b3d_lib.finish()` 自动写状态页（4 渲染预览 → 5 导出 GLB → 6 交付·完成 + `summary`）；新增 `B.progress(i, n, text)` 细粒度进度（状态页显示「细进度 3 / 10 · 贴窗格」）；新增 `scripts/run_build.py` 包装器（执行前后自动写 stage 3 / 6、自动 ensure 状态页）
- **状态页自动恢复**：`status_page.ensure_detached()`；`run_build.py` 自动拉起服务；页面断线自动重试 + 顶部提示条「立即重试」
- **错误自恢复**：`run_build.py` 在超时/离线时自动 `launch` Blender 一次（或等 2s）后重试一次；`blender_rpc.py` 仅允许回环地址（`BLENDER_ALLOW_REMOTE=1` 可覆盖）
- **规则热更新**：`SKILL.md` 顶部 `rules_version`，每回合开始先核对、不同则重读 `SKILL.md` + `references/playbook.md`
- **状态页升级**：长轮询 `/api/wait`（有变化立即推送，替代 1.5s 轮询）；BUILD_SUMMARY 摘要 chips；`/preview.png` 预览缩略图；最近任务历史（6 条）；步骤条与检查项统一命名（Python / Blender / 插件 / 本地服务 / 连通性往返）；页面离线提示条
- **交付增强**：`finish()` 自动生成 `_preview_vN.png` 版本图、清 `.blend1`、打包 `_package.zip`；`views="three"` 多视角图（left34 / side / top）
- **自动质检**：新增 `scripts/check_render.py`（纯标准库 PNG 解码；`not_blank/exposure/subject_present/subject_center/not_clipped/contrast` → `CHECK_REPORT`，`verdict: pass|warn|fail` + hints）
- **b3d_lib 扩充**：`around()` 环阵、`grid()` 窗格、`text()`、`image_material()`、`preset_materials()`、`studio_lights()`、`scene_bounds()`、`camera_at()`、`frame_scene()`、`apply_spec()` 规格驱动、`render_views()`、`set_status_enabled()`
- **瘦身**：`SKILL.md` 269 → ~120 行（只留必须做清单），细节移入 `references/playbook.md`；新增 `scripts/smoke_test.py`（`SMOKE_OK/FAIL`）与本文件
- 修复：`finish(status=…)` 参数与 `status()` 函数重名（改 `update_status=`）；Blender 进程模块缓存 → 脚本需 `importlib.reload(B)`

## rules_version 2026-12-24.3
- 新增 `scripts/b3d_lib.py` 公共建模库（几何/放样/材质/灯光/相机/`finish`）→ 场景脚本 ≤150 行
- 防触顶 5 条（两步法、单次 write ≤120 行、思考从简、触顶恢复）
- 开场流程加第 0 步：右侧状态页 `serve --detach` → `stylework_browser list → select / open`
- 每个进度节点 `set` 后 `select` 顶回前台；硬约束「技能在跑，侧栏就是状态页」
- 「开场不停车（铁律）」：有图/需求时同一回合做到交付；只有要安装或什么都没给才停

## rules_version 2026-12-24.2
- 新增 `scripts/status_page.py`（方案 B 右侧边栏实时状态页，127.0.0.1:8765，纯标准库）
- 状态卡模板 A/B/C 取代旧话术；`question` 卡片做「继续安装 / 暂不安装」确认
- 进度播报 6 节点模板
- `blender_rpc.py`：`--code-file` 去 BOM（utf-8-sig）、`--summary`、超时结构化退出码

## rules_version 2026-12-24.1
- 修复：`execute_code` 内禁用 `read_homefile`（破坏 bpy.context）→ 删对象 + `orphans_purge(do_recursive=True)`
- 硬性规则：说了“开始搭建”必须真正写脚本并执行拿到 `BUILD_SUMMARY`
- 文档：PowerShell 调用纪律（`--code-file`、无 BOM、禁止内联 JSON）
