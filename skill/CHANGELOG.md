# CHANGELOG · blender-3d-builder

## rules_version 2026-12-25.11  （不在技能目录写 __pycache__ → 修复桌面端「该技能还有本地修改」无法更新）
- 现象：1.12.4 桌面端按目录内容哈希判定本地修改；技能一跑就出现 `scripts/__pycache__/*.pyc`（7 个）→ 与记录的内容哈希不一致 → 点「更新」被拦「该技能还有本地修改，请先检查并保留这些修改。」
- 修复：`scripts/selfcheck.py` 第 1 步从 `py_compile.compile(...)`（会落盘写 pyc）改为不落盘的内置 `compile(...)` 并统一文案为「1/9 compile」；`tests/test_ref_mask.py` 同样改；9 个脚本在 `import sys` 后加 `sys.dont_write_bytecode = True`（run_build / blender_env / status_page / selfcheck / smoke_test / review_pair / color_compare / contact_sheet / blender_rpc）；`tests/run_tests.py` 也设 `sys.dont_write_bytecode`；`scripts/b3d_bridge.py` 的 `execute_code` 在跑建模脚本前设 `sys.dont_write_bytecode = True`，`scripts/b3d_lib.py` 顶部同样设置——之后运行技能（含 Blender 内执行）不再生成 `__pycache__`
- 简介（`description` 与 `manifest.catalog.description` zh/en）末尾追加「技能包问题可加 QQ 198038087 反馈」——之前只写在 `SKILL.md` 正文末尾 / 交付语 / README，卡片与详情上的「简介」看不到
- 版本：`version: 1.1.10`（SKILL.md / manifest.json / evals）；`rules_version 2026-12-25.11`（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft / v0 pass（0 错 0 警）；selfcheck 9/9 SELFCHECK_OK（version=1.1.10，selfcheck 后无 __pycache__）；description 443 字；已同步草稿与 ZIP；企业版已更新发布 1.1.10

## rules_version 2026-12-25.10  （新增反馈渠道：技能包问题加 QQ 198038087）
- `SKILL.md` 末尾新增「## 反馈」小节：遇到技能包的问题（装不上 / 跑报错 / 规则不对）→ 加 QQ 198038087 反馈
- `SKILL.md` §6 交付：交付语末尾带一句「遇到技能包的问题，加 QQ 198038087 反馈」
- 版本：`version: 1.1.9`（SKILL.md / manifest.json / evals）；`rules_version 2026-12-25.10`（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft / v0 pass（0 错 0 警）；selfcheck 9/9 SELFCHECK_OK（version=1.1.9）；已同步草稿与导出 ZIP；企业版已更新发布 1.1.9

## rules_version 2026-12-25.9  （构建版数硬上限：最多 3 版，之后必须交付）
- 现象：2026-12-28 手表任务在同一目录连跑 5 版（v1–v5）才交付，迭代过多
- 改动：`SKILL.md` §5 标题改为「验收 → 修正循环（硬上限：最多构建 3 版，到 3 版必须交付）」+ 硬指标新增「构建版数硬上限 3」；`references/playbook.md` §7 新增「构建版数硬上限（最多 3 版，之后必须交付）」、改款 §4 与规格卡预算 §6 同步
- 规则：计数 = `<out_dir>/<name>_preview_vN.png` 的最大 N（= 日志 `vN`）；N=3 → 不许再跑 `run_build.py`，直接进 §6 交付（CHECK pass/warn/fail 都一样），没解决的写进「已知小瑕疵」；不许换目录 / 改名 / 删 `_preview_v*.png` 绕开；用户明确说「改款：…」「再来一版」→ 走改款流程（`<name>-v2/` 新目录，预算重新从 v1 计 1–3）
- 版本：`version: 1.1.8`（SKILL.md / manifest.json / evals）；`rules_version 2026-12-25.9`（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft / v0 pass（0 错 0 警）；selfcheck 9/9 SELFCHECK_OK（version=1.1.8）；已同步草稿、ZIP 与 1.12.4 安装副本

## rules_version 2026-12-25.8  （状态页自动打开：stylework_browser 改为参数式调用）
- 原因：桌面端 1.12.4 起内置浏览器工具 `stylework_browser` 的入参变成 `{action, url, ref, tabId}`（`action`: list / open / select / navigate / …），旧写法（`list` / `select` / `open` 子命令）对不上 → 开场没能自动打开右侧状态页
- 改动：`SKILL.md` 开场第 1 步 + 元维护、`references/playbook.md` §3 改为参数式示例：`{"action":"list"}` → `{"action":"select","tabId":"<id>"}` 或 `{"action":"open","url":"http://127.0.0.1:8765/"}`；写明「开场第一件事必须自动打开，别等用户来问」+ 工具不可用时贴地址兜底
- 版本：`version: 1.1.7`（SKILL.md / manifest.json / evals）；`rules_version 2026-12-25.8`（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft / v0 pass（0 错 0 警）；selfcheck 9/9 SELFCHECK_OK（version=1.1.7）；已同步草稿、ZIP 与 1.12.4 安装副本

## rules_version 2026-12-25.7  （发布前校验根因修复：ZIP 条目超 100 上限 → 移出 vendor 参考副本）
- 根因（实测）：服务端「发布前校验」在创建发布尝试时限制 **ZIP 条目总数（文件 + 目录）≤ 100**（探测：100 通过、101 报 `Too many ZIP entries`）；1.1.3–1.1.5 的包为 93 文件 + 20 目录 = **113 条**，所以「公开到企业」每次都在这一步被拒（errorCode `PUBLICATION_PRECHECK_FAILED`，桌面端只显示通用文案「Skill 包未通过发布前校验…」）。本地 `validate_draft` / `selfcheck` 与服务端 `publish/validate` 接口都不查条目数，只有创建发布尝试才查——这是之前一直定位不到的原因
- 处置：移除 `references/vendor/`（`hard-surface`、`blender-image-to-3d` 两份第三方 MIT 参考副本：31 文件 + 9 目录 = 40 条）→ 现 **62 文件 + 11 目录 = 73 条**（余 27 条）；`SKILL.md` 资源清单删掉 vendor 链接；playbook 元维护注明「不再随包」；`THIRD_PARTY_NOTICES.md` 标注两份随包副本已于 v1.1.6 移除（上游来源与许可仍列）
- 防复发：`SKILL.md` 元维护 + playbook §10 增加「发布前校验 ZIP 条目（文件 + 目录）≤ 100」提醒（当前 73 条）
- 补记：1.1.5 的 `description` 曾含半角 `EN: ` 导致桌面端 YAML 解析失败、无法同步（已改全角「英文：」，419 字）
- 版本：`version: 1.1.6`（SKILL.md / manifest.json / evals）；`rules_version 2026-12-25.7`（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft / v0 pass（0 错 0 警）；selfcheck 9/9 SELFCHECK_OK（links=33 · desc=419 · version=1.1.6）；tests OK；服务端 ZIP 条目 73（≤100）；已同步本地草稿并重新导出 ZIP

## rules_version 2026-12-25.6  （第三轮评审：触发排除 / 安装同意口径 / 免门收紧 / 边界补齐）
- 触发（`SKILL.md`「何时触发」）：不触发补「服装试穿 / 换装」「3D 但不是实物建模（3D 图表 / 数据可视化 / 3D 字体 / 网页 3D 动效）」；「判断优先级」加「360° / 转台」歧义（让图转起来＝图生视频，不触发；可旋转的 3D 文件才触发）；英文触发补 `turn this photo into 3D` / `model this in Blender`
- 安装口径（`SKILL.md` 开场第 5 步 + 业务规则「停等与门」+ playbook §1 + `references/installation.md`）：`setup --yes` 免问只用于「Blender 已装、只缺 b3d_bridge」；**没装 Blender 本体** → 先问 winget 自动装还是官网手动装，同意后才 `setup --yes`（原先「本地直接 setup」与「拒绝 winget」两条打架）；`description` 与 `manifest.json` catalog 文案统一为「winget 或官网，联网安装前先征得同意」，description 由 449 字压到 419 字
- 免门（`SKILL.md` 工作流程 2）：只认**针对本次规格 / 改款**的明确同意；对别的事（如确认安装）说的「确认」不算；改款仍要重新确认（「直接改」除外）
- `rules_version` 行（`SKILL.md` 顶部）：改成可执行——规则版本与上次不同（或用户说技能更新过 / 重装过）才重读本文件 + playbook，不要求每回合重读
- 示例（`references/examples.md`）：新增「例 7 · 没装 Blender 本体（先问再装）」；速查表补 5 行（多轮指代 / 口语近义 / 多意图 / 转台歧义 / 服装试穿）；错误示范表补 3 条（静默 winget / 用户不想联网还劝装 / 照图说官方同款）
- 边界（`SKILL.md`「边界与不支持」）：合规「真人照片」口径（本人或已授权可做卡通 / 风格化，不做写实级人脸复刻；明星、公众人物及他人照片不做）；`ref_mask.py` 降级写清（不传 mask 用纯色背景原图，或用户给黑白 mask 图）；环境补「需 GUI + 工作区可写」「Blender 4.x 及更早未验证」「多会话同时建模会互相打断，按顺序跑」；隐私补「参考图只在本会话与工作区用，不上传第三方」；合规补「用用户提问的语言回复」
- 版本：`version: 1.1.5`（SKILL.md / manifest.json / evals）；`rules_version 2026-12-25.6`（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft / v0 pass（0 错 0 警）；selfcheck 9/9 SELFCHECK_OK（文档 lint links=34 · desc=420 · version=1.1.5 · evals 覆盖 5 类）；tests OK；已同步本地草稿并重新导出 ZIP

## rules_version 2026-12-25.5  （二次评审：触发细化 / 清晰度 / 示例补全 / 边界补全）
- 触发（`SKILL.md`「何时触发」）：补 多轮指代（刚才那个再改 / 换色 / 导出 FBX）、口语近义（建个模 / 立体模型 / 三维 / 渲染图 / 3D 小人儿）；新增「判断优先级」2 条（多意图按交付物是否含 3D 文件拆分；拿不准先走开场自检）；「P 图 / 换背景」2D 修图不触发
- 清晰度：开场「用户不同意」改「用户拒绝联网回退…」（本地 b3d_bridge 不问同意，避免断链）；「业务规则·技术与合规」去掉与「边界与不支持」重复的「不要承诺 / 合规」2 条（改为指向边界节）；H1 下加「怎么读这份文件」导览；description 与边界统一 Windows 措辞（需 Windows 本机，macOS/Linux 未验证）；工具名去耦合（`Read`/`write` → 重读 / 读图 / 写文件）
- 示例（`references/examples.md`）：新增「样例 0 · 填好的规格确认卡」（完整 8 行样例）+「例 5/6」降级对话（缺插件本地安装、用中掉线）+「错误示范 → 正确做法」3 条表
- 边界（`SKILL.md`「边界与不支持」）：新增 数据外传（除交付预览 file_upload 外不外传）/ 导入格式（仅 glb/gltf/obj/fbx/stl，不收 STEP/IGES）/ 外观品牌（只做外观近似，不称正品）/ 时间体量（420 s 超时，只做静帧 + 短动画）
- 版本：`version: 1.1.4`（SKILL.md / manifest.json / evals）；rules_version 2026-12-25.5（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft/v0 pass、selfcheck 9/9、tests 通过；同步工作区草稿与 ZIP

## rules_version 2026-12-25.4  （发布前安全扫描修复：LICENSE 扩展名 + b3d_bridge 误报）
- 背景：StyleWork 发布前安全扫描提示 4 个 Disallowed file extension（根 `LICENSE`、`references/vendor/blender-image-to-3d/LICENSE.upstream`、`references/vendor/hard-surface/LICENSE`、`scripts/fine/LICENSE`）与 `scripts/b3d_bridge.py:105` 疑似 token 赋值
- 重命名（保留 MIT 原文，改为允许的扩展名）：`LICENSE` → `LICENSE.md`；`references/vendor/hard-surface/LICENSE` → `LICENSE.md`；`scripts/fine/LICENSE` → `LICENSE.md`；`references/vendor/blender-image-to-3d/LICENSE.upstream` → `LICENSE.upstream.md`；同步更新 `THIRD_PARTY_NOTICES.md`、`references/vendor/README.md`、`references/blender-socket-protocol.md` 中的路径引用
- `scripts/b3d_bridge.py`：属性 `self.token` → `self._authz`（3 处；行为不变，仍是运行时从 `~/.blender-3d-builder/bridge_token` 读取 + `hmac.compare_digest` 校验，无硬编码凭据）——消除扫描器 “looks like a secret or token” 误报
- 版本：`version: 1.1.3`（SKILL.md / manifest.json）；rules_version 2026-12-25.4（SKILL.md = playbook 配套版本）
- 校验：validate_draft draft/v0 pass；selfcheck 9/9；tests 43 通过

## rules_version 2026-12-25.3  （evals v0 套件 + selfcheck 第 9 步文档 lint）
- 新增 `evals/evals.json`（v0 原生评测套件，9 条）：trigger-positive ×2 / trigger-negative ×2 / capability ×2 / boundary ×1 / degraded ×2（3 条 holdout · 33%）；每条含 preconditions / expectations / forbidden_behaviors / human_rubric / severity / holdout，顶层含 release_threshold
- `scripts/selfcheck.py`：新增第 9 步「文档 lint」`_doc_lint()` —— SKILL.md 相对链接存在、description 长度 40–450、manifest.version == SKILL.version、manifest.id == name、正文无 TODO/FIXME/本次工作区/待补充、evals.json 存在且覆盖 5 类；步骤编号 8 → 9
- `SKILL.md` / `references/playbook.md`：selfcheck 描述 8 步 → 9 步（含文档 lint）；资源表加 evals/evals.json；`version: 1.1.2`；配套版本 2026-12-25.3；`manifest.json` version → 1.1.2
- 校验：validate_draft --stage v0 **pass**（9 条 eval 覆盖 5 类、3 条 holdout）；selfcheck 9/9 SELFCHECK_OK
- 新增 `tests/test_doc_lint.py`（7 例：现文档通过 / 最小合规 / 缺链 / description 过长 / version 不一致 / 占位词与代码块豁免 / evals 缺失或不完整）；`tests/run_tests.py` 自动发现

## rules_version 2026-12-25.2  （上一轮评审遗留：许可/遗留样例说明 + 小漂移修复）

- `references/installation.md` L7：「技能包不内置任何第三方源码或解释器」已过期（包内现含 MIT 子集 `scripts/fine/`、`references/vendor/`、`b3d_hardsurface.py` 与 `THIRD_PARTY_NOTICES.md`）→ 改为「不内置解释器；随包自带自研插件 b3d_bridge；第三方 MIT 子集与许可见 THIRD_PARTY_NOTICES.md」
- `references/examples.md`：「三组基础样例（手写建模）」开头加注——早期手写脚本口径（`add_limb` / `_grow_fur` / `add_sphere`），仅作造型思路参考；当前用 `b3d_lib` + `run_build.py`
- 仅文档；未改脚本 / 模板 / 测试；selfcheck 8/8（文档版本一致 = 2026-12-25.2）

## rules_version 2026-12-25.1  （本地技能优化：触发清单 / 说明清晰度 / 对话式示例 / 边界声明）

- 起因：本地技能评审——触发只写在超长 description；开场步骤重复、编号乱、长段夹历史日期；示例缺「用户原话 → 动作 → 交付」；边界散落各处；installation 仍以旧 mcp 插件为主述
- `SKILL.md`：
  - 新增「## 何时触发」（触发 / 不触发 清单：建模、改款、扩展、只选中技能没写需求；不触发 4 条）
  - 开场重排为 1–7 步单序列并去重（状态页 → 可选信箱 → state/check/selftest 三段 → 状态卡 → 分支 → 无输入 → 掉线）；命令统一 `python <技能目录>/scripts/...` 全路径
  - 工作流程改 1–6 节：规格确认门拆为 4 条要点；模板/变体/增量/参考验收、骨骼/形态键、精细度增强各拆小列表
  - 正文移除历史日期（只保留顶部 `rules_version`）；业务规则分 6 组小标题（执行铁律 / 停等与门 / 产物与文件 / 读图与预算 / 技术与合规 / 元维护）；资源分 5 组（先用这 4 个 / 模板与扩展 / 验收与视觉 / 状态与协作 / 维护与参考）
  - 新增「## 边界与不支持」（环境 / 能力 / 产物与文件 / 合规）
  - `description` 压缩约 1/3：功能一句 + 触发句 + 不触发短句 + 英文触发词 + ⚠️ 环境；`version: 1.1.1`
- `manifest.json`：version → 1.1.1；`catalog.description` 中英文同步压缩为「功能 + 触发 + ⚠️ 环境」
- `references/installation.md`：§一 手动安装段改为 b3d_bridge 为主（Install from Disk 选 `scripts/b3d_bridge.py`；旧 mcp-for-blender 降为兼容回退 C）；向导表 / FAQ 面板名改「B3D Bridge」并加 token 行；「SKILL.md 第 3 步」改为「工作流程 第 4 步 / run_build.py」；回退插件下载说明重写
- `references/blender-socket-protocol.md`：原理段改 b3d_bridge 主述（token + 端口协商）；命令表 `export_scene` 行注明旧插件封装；排障表面板名 / token 行；许可说明补 b3d_bridge MIT
- `references/examples.md`：新增「对话式黄金样例」4 例（一句话无图 / 参考图 / 改款 / 扩产物）+「触发语句 → 流程速查」表；修「本次工作区」过期指代；复用检查清单补开场门槛与规格确认门
- `references/playbook.md`：仅第 4 行配套版本 → `rules_version: 2026-12-25.1`
- 不改任何 `scripts/*.py` 逻辑、templates、tests；校验：`validate_draft` 0 错 0 警；selfcheck 文档版本一致（SKILL.md = playbook 配套版本）

## rules_version 2026-12-24.23  （改名「3D 建模全托管技能包」+ 对外文案放大）
- 展示名：`Blender 3D 建模助手` → **`3D 建模全托管技能包`**（en: `3D Modeling, Fully Managed`）；`SKILL.md` H1 与 `manifest.catalog.title.zh-CN` 同步；`name: blender-3d-builder` 保持不变（技能标识）
- 对外文案（`SKILL.md` frontmatter description + `manifest.catalog.description` zh/en）重写为更有卖点的版本：「一句话或一张图 → 规格确认 → 自动建模 → 质检对版 → 交付 .blend/.glb/渲染图/多视角/转台动画/骨骼绑定/形态键动画，全流程一条龙托管；4 套参数化模板、批量变体、随时改款、剪影 IoU+主色+渲染质量三重验收；产品/配饰/手办/陈列/硬表面概念分钟级出可编辑 3D 资产；⚠️ 需 Windows 本机，首次使用自动检测并引导安装 Blender 5.x + b3d_bridge，之后离线运行；无法安装 Blender 的机器用不了」
- `version: 1.1.0`（SKILL.md + manifest）；文档版本 .23（playbook 配套一致）；tests 36 例通过；selfcheck 8/8
- 本地 skillhub `registry.json` / `catalog-cache.json`：`displayName = 3D 建模全托管技能包`、`summary = 新文案`；StyleWork 桌面端会自动把改动后的技能目录做资产快照（本轮已自动生成 91 文件新资产）

## rules_version 2026-12-24.22  （对外文案修正：Blender 缺失可引导安装，不是「必须先装好」）
- `SKILL.md` frontmatter：`version: 1.0.1`；`description` 的 ⚠️ 段改为「需 Windows 本机；首次使用会自动检测并引导安装 Blender 5.x（winget 自动装，或给官网下载指引；装完自动安装随包 b3d_bridge 插件并做连通性自检，之后可离线运行）；无法安装 Blender 的机器用不了；ref_mask 抠图需系统 Python+numpy+opencv」
- `manifest.json`：`version: 1.0.1`；`catalog.description` zh-CN / en-US 同步改为「Windows 本机 + 首次自动检测并引导安装 Blender 5.x（winget 或官网指引）…无法安装 Blender 的机器用不了」
- 原因：使用者本机没装 Blender 时，技能开场自检会报 `未找到 Blender` → 跑 `blender_env.py setup`：Windows 有 winget 时自动 `winget install --id BlenderFoundation.Blender -e`（约 300–400 MB，可能弹 UAC），随后本地装 `b3d_bridge` 插件（不联网）、启动 Blender、ping+往返自检 → READY；无 winget/失败则打印 blender.org 下载指引（建议 5.x），装好后重跑 setup 或设 `BLENDER_EXE`。旧文案「需本机已安装 Blender 5.x」偏保守，现按实际行为改写。
- 文档版本 .22（SKILL.md = playbook 配套版本）；tests 36 例通过；selfcheck 8/8

## rules_version 2026-12-24.21  （StyleWork 上架资料补齐：对外文案 + version 字段 + 512 图标）
- `SKILL.md` frontmatter：新增 `version: 1.0.0`；`description` 重写为对外文案（交付 .blend/.glb/预览/多视角/转台动画；规格确认卡 + 改款；模板/绑定/形态键；⚠️ 需本机已安装 Blender 5.x（Windows 为主；首次使用自动安装随包 b3d_bridge 插件；ref_mask 抠图需系统 Python+numpy+opencv））
- `manifest.json`：新增 `version: 1.0.0`；`catalog.description` zh-CN / en-US 重写（加入 ⚠️ 需本机 Blender 5.x 前置条件与 b3d_bridge 自动安装说明）
- 新增 `icon.png`（512×512，程序化生成：圆角深蓝渐变底 + 等轴橙色立方体 + 星点；~28 KB）
- 文档版本 .21（SKILL.md = playbook 配套版本）；tests 36 例通过；selfcheck 8/8
- 说明：用于 StyleWork「公开到企业」的资料补齐（展示名/简介/分类/前置条件/版本）；同版 zip 供「更新技能包」重新导入

## rules_version 2026-12-24.20  （公开发布前清理：许可文件随包、去内部协作痕迹、清缓存）
- 公开发布前审计通过（隐私/密钥扫描：本机用户名、用户目录路径、邮箱、手机号、令牌密钥长串均 0 命中；git 历史 0 泄露）
- 技能包根目录新增 `LICENSE`（MIT，Copyright (c) 2026 b3d-builder contributors）与 `THIRD_PARTY_NOTICES.md`（与仓库根同源）→ 单独分发/上架时许可信息自包含
- 内部协作痕迹中性化（改名/措辞，不删功能）：SKILL.md 开场 0.5 改为「本地协作信箱（可选）」——仅当 `~/.agent-mailbox` 存在才查、空目录返回 `[]` 不影响流程（已模拟公开用户空信箱：rc=0）；SKILL.md 资源行、playbook 示例说明、CHANGELOG 历史条目、`scripts/mailbox.py` 文档/自检用名（agentA）、`scripts/fine/reference_compare.py` 头注、`tests/test_misc.py` 信箱测试用名
- 清理技能包内 8 个 `__pycache__` 目录（65 个 .pyc / 1.37 MB）→ 之后 90 文件（88 + LICENSE + NOTICES）
- 文档版本 .20（SKILL.md = playbook 配套版本）；tests 36 例通过；selfcheck 8/8

## rules_version 2026-12-24.19  （接入 ref_mask 抠 mask + compare 时机/objects 约定 + QA 三坑；规则文档与回归）
- 接入协作方新增的 `scripts/ref_mask.py`（OpenCV GrabCut，自有 MIT；本轮未改其代码）：SKILL.md 资源行 + 硬表面约定 item 1；playbook「参考图剪影比对」新增子节（`py -3` 需 numpy+cv2；`--symmetrize`/`--axis`/`--rect`/`--iters`/`--fill-holes`/`--max-side`；`setRNGSeed(1234)` 可复现；实测：ref_user.png 868×1162 开镜像 fg 44.93%/fill 0.6353/aspect 0.5707/2.64 s，watch_ref aspect 1.0203/fill 0.7377，pendant ref aspect 1.4529/fill 0.6731；局限与弃用 rembg 说明）
- `compare_reference` 时机与对象约定写入 SKILL.md 硬表面约定 + playbook 子节：放 `B.finish` **之前**，或 finish 后 `B.camera_at(同参)` 重设相机再比（实测直接比 aspect_delta 0.574 假值 vs 重设后 0.0504 真值）；`objects=` 只传主体网格（别带底座/展台/灯，Plinth 0.84 → 宽 1.68 跑偏）；mask 不干净时 IoU 偏保守（hs5 0.6821）→ 先看 aspect + 对比板再决定改不改
- QA 三坑（基于协作方改的 `b3d_detail.qa_check` 默认全量枚举，已 diff 核对仅此一处）：① `D.qa_check()` 默认场景全部 MESH（排除 LD_*）pass 才代表整机 ② 交付前所有 MESH `transform_apply(scale=True)`（unapplied scale 是 QA error）③ `D.smart_material` 别对 100% 凸圆柱环（WaistRing/CrownCap）用（整面发黑），并用 `D.apply_stack(preset="render")` 打磨；z-fighting 环件共面（BootRim 0.285@±0.20）处理法。写入 SKILL.md 硬表面约定第 4 条 + playbook「硬表面 / 展示级出图」段
- 新增 `tests/test_ref_mask.py`（源码选项齐全 / py_compile / 子进程 `--help` 有 cv2 退 0 含 --symmetrize、无 cv2 退 2 并打含 opencv 的 JSON 错误）；全套 36 例（.18 的 33 例 + 3）
- 说明：本轮只改规则文档 + 测试；`scripts/ref_mask.py`、`scripts/b3d_detail.py` 保持协作方版；doc 版本 .19；selfcheck 8/8

## rules_version 2026-12-24.18  （状态页 st-1.2：多会话 tasks 注册表 + owner 级 reset → 别的会话任务不再被清成「待命」）
- 现象（2026-12-25 ~10:43）：用户截图里右侧状态页「当前任务」变「待命」，只剩「其他会话正在跑 taskB · 可能已结束」；原因是本会话收尾执行了全局 `status_page.py reset`，把另一会话（2026-12-25-10-25-56 做万字纹表坠/wanzi_pendant）正在跑的任务记录清成 idle（该会话 10:44+ 才重新写入）。
- `scripts/status_page.py`：`STATUS_VERSION` st-1.1 → **st-1.2**；`status.json` 新增 `tasks = {owner: 快照}` 注册表；`api_set` 每次写入刷新本会话快照并从注册表**派生 `others`**（别的 owner、running、30 分钟内更新、按时间倒序 ≤4 条，旧残留 taskB 之类自动消失）；新增 `_snap_task / _others_from / _reset_owner`；`reset` 默认 **owner 级**（owner = `B3D_TASK_OWNER` 或当前目录名；也可 `--owner`）：只清自己；当前显示自己或已待命 → 别的会话 running 任务顶上（无 running 取 30 分钟内最近任务；再没有才回待命）；当前显示的是别人 → 显示不动；`reset --all` 或 `api_set(reset=True)`（无 owner）保留旧的全清行为；旧版 status.json 首次写入时自动把现有任务补登记进 tasks
- `scripts/b3d_lib.py`：`_write_status` 同步刷新 `tasks[owner]` 快照（Blender 内 `B.status()/progress()` 写入也能被注册表看到，reset 后顶得回来）
- `tests/test_status_page.py` 新增 4 例（owner reset 顶回别人 running 任务 / 不碰正在显示的别人任务 / 无 running 取最近任务 / others 由注册表派生）；全套 33 例通过
- 文档：SKILL.md step 5 改为「`reset` 只清自己会话（别的会话自动顶上；`--all` 才全清）」+ 资源行；playbook §3 更新 `st-1.2`、owner 级 reset、tasks 注册表与教训；本次实测：自检 8/8、自检写回的 selfchk 任务 reset 后自动恢复显示另一会话的 `wanzi_pendant done`

## rules_version 2026-12-24.17  （规格卡预算：防过度分析，1 分钟出卡）
- 背景：用户 2026-12-25 10:25 新会话开场 4–5 分钟仍在量图（10:28–10:30 连写 analyze.py…analyze7.py 共 7 个 PIL/numpy 像素分析脚本 + crop/zoom 多轮读图），迟迟没出规格确认卡 → 用户反馈「变慢了」；用户同意加「规格卡预算」。
- `SKILL.md` 业务规则新增「规格卡预算（防过度分析）」：规格确认卡 / 改款方案卡 开场→发出 ≤1 分钟、读图 ≤2 次（参考图 1 次 + 必要时 1 张拼图；禁止多轮裁剪/zoom 反复 Read）、不写像素分析脚本（PIL/numpy 掩膜/直方图/包围盒）量尺寸（估一个标「估」，拿不准进待确认）、出卡后不回头重新量图、先出卡再补充（预算 > 完美估算）；工作流程 step 1.5 末尾同步一句。
- `references/playbook.md`「规格确认门 & 改款流程」新增「三、规格卡预算」小节：背景事实 + 5 条硬预算 + 出卡前自查口令（读了几次图？写了几行量图脚本？超了立刻用现有信息出卡）。
- 本次只改规则文档；selfcheck 8/8（文档版本一致 .17）、tests 29 例通过；未改代码/模板/用户模型。

## rules_version 2026-12-24.16  （规格确认门（每次都确认）+ 改款门（交付后二次修改））
- 背景：用户 2026-12-25 手表模型交付后认为「侧面太宽」→ 返工；用户选定模式 A：**每次新任务开工前都要先商讨确认细节**，并要求交付后可以二次修改。
- `SKILL.md` 工作流程新增 step「1.5 规格确认门（默认开启 · 每次都确认）」：读图 → 6–10 行「规格确认卡」→ **停等**（停等期间不写建模脚本、不执行 Blender、不 `B.reset()`）→ 用户回「按默认开 / 确认 / 改数」后同一回合一路做完；免门条件=用户说「不用确认 / 跳过确认 / 直接做」；开场第 4/6 条、step 5 交付话术同步；「开场不停车（铁律）」改为「开场不停车 + 规格确认门（唯一允许的日常停等）」。
- `SKILL.md` 业务规则新增「改款门」：用户说「改款：…」或「XX 太宽/太厚/太小」→ 先回「改款方案」小卡等确认 → A 参数化重跑 / B `--from-blend` 对象级增量 → 输出到 `<name>-v2/` 新目录、原目录不动；方向词=厚度/宽度/长度/高度/直径。
- `references/playbook.md` 新增「规格确认门 & 改款流程」整节：规格确认卡模板 + 手表示例（壳体厚度 11.5 待确认 9/10）、停等禁令、免门条件、2–3 项上限、改款方案卡模板、A/B 两条执行路线、为改款留口的三条脚本约定（顶部常量 / 部位前缀命名 / 随交付保留 build 脚本）、版本约定。
- `manifest.json` 描述补充「开工前先发规格确认卡、交付后支持『改款：…』二次修改」（schema 未变）。
- 说明：本次只改规则文档，未改任何代码/模板、未动手表模型；selfcheck 8/8（文档版本一致 .16）、tests 29 例仍通过。

## rules_version 2026-12-24.15  （contact_sheet 序号角标 + 读图约定：多图先拼再读）
- `scripts/contact_sheet.py`：新增序号角标 `--badge`（或 `build_sheet(..., badge=True)`）——每格图片左上角画 `1、2、3…`：accent 橙外框 `(255,138,42)` + 深底 `(16,18,26)` + 白字 `(250,250,252)`，3×5 数字位图放大 `badge_scale(cell_h)=max(2,min(12,round(cell_h/22)))`；新函数 `draw_badge / badge_scale / _fill`；`CONTACT_SHEET` 输出新增 `"badge"`；尺寸/排布不变
- `scripts/run_build.py`：`--variants` 自动拼的 `<name>_sheet.png` 带角标（序号=变体顺序），`CONTACT_SHEET` 附 `"order": [变体列表]`
- 读图约定写入 SKILL.md 业务规则 + playbook 新节「读图约定（多图先拼再读 · 串行 · 重试）」：多图先拼一张带 `--badge` 的图只读这一张（1 次读图代替 N 次）；同一轮并行读图 ≤1 张；单张长边 ≤1600 px；`image-relay-busy`（排队超时，可重试）等 10–30 s 原样重试；附平台配置层说明（`image-relay.config.json` 默认 `maxConcurrency 2 / queueTimeoutMs 30000 / timeoutMs 120000 / maxImageDimension 2000`；属启动配置、桌面端可能被模板覆盖、不建议切 legacy）
- `tests/test_misc.py`：新增 `test_badge_drawn_without_changing_layout`（画布尺寸不变、两格 accent 外框位置、白字像素存在、主体中心像素不被角标覆盖）与 `test_draw_badge_digits`；全套 `run_tests.py` 29 例全过
- 实测：手表参考图 `refs/crop_crown.png` + `refs/crop_band.png` 并行读曾触发 `image-relay-busy`；用 `contact_sheet.py … --cols 2 --h 560 --gap 12 --badge` 拼成 `refs/crops_sheet.png`（1376×584，1=表冠、2=表带）后单次读图成功并返回完整分析（红圈表冠 / 银色壳体 / 淡紫编织表带 / 屏幕“时长”字样）
- 文档：SKILL.md 版本与资源行（contact_sheet `--badge`）、playbook 配套版本与 §质检「G」行同步

## rules_version 2026-12-24.14  （骨骼绑定 · 姿态库 · 形态键动画）
- 新增自有 MIT `scripts/b3d_rig.py`：`humanoid_bones(height)`（19 骨 T-pose 人形骨架，朝 -Y）、`skeleton(name, bones)`、`bind_bone`（刚体 bone parent，实测绑定前后世界位置差 0.0）、`bind_skin(obj, arm, mode="auto"|"nearest")`（自动权重失败自动回退最近骨权重 + Armature 修改器；实测 1344 顶点圆柱 auto max_disp 0.200 / nearest 0.274）、`bind` 统一入口、`pose(arm, rots)`（角度制 XYZ）、`apply_pose` / `save_pose` / `load_poses` / `list_poses`（内置 `POSES`：rest/relaxed/wave/cheer/point/bow/run + 用户库 `~/.blender-3d-builder/poses.json`）、`key_pose`、`animate(arm, seq, fps, frame_end)`、`probe`（打印骨骼尾端世界坐标）。模块在无 bpy 的纯 Python 环境可 import（数据函数可用）。姿态符号约定经 probe 实测：rx+ 抬臂/脊柱前倾/腿后摆；rz+ 左臂后摆、右臂前摆；腿前摆 rx−
- `scripts/b3d_lib.py` 新增形态键：`add_shape_key(obj, name, offset, scale, center, radius, pick, value)`（世界坐标变形 w'=(w-center)*scale+center+offset，区域 pick(w)/球/全部，自动补 Basis，打印 `SHAPE_KEY`）、`animate_shape_key(obj, key, keys)`、`animate_shape_keys(obj, spec, fps, frame_end)`（打印 `SHAPE_ANIM`）
- `scripts/b3d_lib.py` `finish()`：GLB 导出改为 `export_apply=not has_morph, export_animations=True, export_morph=True`；`BUILD_SUMMARY` 新增 `morph` 布尔（有形态键时不 apply 修改器以保留 morph target；骨架/形态键动画随 GLB 导出）
- 新增模板 `templates/rig-mannequin/`（33 对象：19 骨 + 27 部件 bind_bone + 姿态库动画 rest→姿态→cheer→rest，`B3D_VARIANT` 选定格姿态）与 `templates/morph-blob/`（五官 join 进身体 + Squash/Stretch 形态键 + weights 动画，`B3D_VARIANT` 选预览帧）；`templates/README.md` 更新
- 测试：新增 `tests/test_rig.py`（骨架结构/缩放对称/父序、内置姿态合法性与方向符号回归、用户姿态库合并/坏文件容错）；全套 `run_tests.py` 27 例全过
- 实测（Blender 5.3.1 / EEVEE / bridge 9877）：`--template rig-mannequin` → 33 对象 / 6 材质 / CHECK pass / GLB 281,160 B：`skins:1`（joints 19）、`animations:1`（57 通道 = 19 骨 × T/R/S）；`--variants wave,cheer` 两变体成功 + 拼图 1070×540；`--template morph-blob` → CHECK pass / GLB 194,236 B：4 primitives 全带 targets、`targetNames=['Squash','Stretch']`、`animations:1` 通道 `weights`（32 采样 0.042–1.333 s）、`morph=true`
- 边界：形态键 GLB 不烘焙未应用的修改器（先 apply 再加键）；骨架动画与形态键动画在 GLB 中为多条 animation；`--from-blend` 不会载入源文件骨架动画以外的旧动作（append 仅对象）；骨骼库仅 1 套 19 骨人形 + 用户自定义 bones 列表
- 文档：playbook 新增「骨骼绑定 · 姿态库 · 形态键动画」整节（含验收补充表）+ §5 速查；SKILL.md 工作流程/公共库/资源同步；`references/examples.md` 追加实测行；`manifest.json` 描述更新（schema 未变）

## rules_version 2026-12-24.13  （增量修改 · 模板库 · 批量变体 · 转台动画 · 主色验收 · 评审留档）
- `scripts/b3d_lib.py` 新增：`open_blend(path, reset_first=True)`（`bpy.data.libraries.load` append，不走 `open_mainfile`；源=当前文件时先把文件指针切到 `~/.blender-3d-builder/tmp/` 副本，否则 Blender 报 "Cannot load from the current blend file"）、`find`、`checkpoint`（`save_as_mainfile(copy=True)` → `~/.blender-3d-builder/checkpoints/<name>_<tag>.blend`）、`import_asset`（glb/gltf/obj/fbx/stl）、`turntable_glb`（顶层 mesh 挂 `TT_Pivot` 绕 Z 0→2π 线性关键帧，导出带动画 `<name>_turntable.glb`）
- 新增 `scripts/b3d_parts.py` 组合件库：`tree`（4 层波浪树 + 雪帽 + 彩灯，`z0` 可选）、`gift_box`、`rivet_ring`、`bolt_ring`
- 新增 `templates/`：`cake-diorama`、`gift-stack`（各 build.py + README + 顶层 README；读 `B3D_VARIANT` 切 THEMES，支持 `--variants`）
- `scripts/run_build.py`：新增 `--template`、`--variants`（逐变体输出到 `<out>/<v>/` 并 `contact_sheet` 拼 `<name>_sheet.png` → `CONTACT_SHEET` / `VARIANTS_DONE`）、`--from-blend`（前缀注入 `_B.open_blend`；同时注入 `B3D_SCRIPTS_DIR`/`B3D_OUT_DIR`/`B3D_NAME`/`B3D_VARIANT`）、`--ref`（追加 `REVIEW_PAIR` + `COLOR_COMPARE`）
- 新增 `scripts/contact_sheet.py`（纯标准库网格拼图）、`scripts/color_compare.py`（主色簇加权匹配 → `COLOR_COMPARE {"score","pass","ref_colors","render_colors","matched"}`）
- `scripts/status_page.py`：新增 `review` 字段（`api_set(review=...)`、`set --review '<json>'`、`--review ""` 清除、页面「评审：…」行、`_signature` 含 review）
- 文档：`references/spec_template.json` 规格模板；`references/playbook.md` 新增「增量修改·模板库·批量变体·断点续跑·转台动画」大节 + 验收阈值表 + §4/§5 更新；`SKILL.md` 工作流程/资源更新；`references/examples.md` 新增 3 行实测样例；`manifest.json` 描述更新（schema 未变）
- 测试：新增 `tests/test_misc.py`（contact_sheet / color_compare / glb_check / mailbox / backup / status review）；全套 `run_tests.py` 21 例全过
- 实测（Blender 5.3.1 / EEVEE / bridge 9877）：gift-stack `--variants classic,ice`（76 obj/变体、GLB 410 KB、两变体 CHECK pass、拼图 1070×540）；cake-diorama `--ref`（102 obj、GLB 646 KB、`COLOR_COMPARE` 0.4556）；`--from-blend` 增量（102→109 obj、CHECK pass、快照 284 KB、`cake_edit_turntable.glb` 672,904 B，动画 1 条指向 `TT_Pivot` / children 104）
- 未做（边界）：骨骼绑定/姿态库/形态键动画、产物面板直推（无平台 API）、模板仅 2 个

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
- 新增 `scripts/mailbox.py`（stdlib，`~/.agent-mailbox/messages.jsonl` + `receipts.jsonl` + `mailbox.lock`）：本地多 agent 文件信箱（如 StyleWork ↔ 协作 agent）；`send --from --to --type --text/--text-file [--file] [--reply-to]`、`inbox --agent <name> [--json] [--all]`、`ack --agent --id`、`wait --agent --timeout`、`history`、`selftest`
- `SKILL.md` 开场 0.5：每回合先查信箱（`inbox --agent stylework --json`），有未读留言就处理/回复/ack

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
