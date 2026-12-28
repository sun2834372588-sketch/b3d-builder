# 已验证样例

> 历史样例（产物不在技能包内，按命令可复现同类结果）：3 组基础样例 + 模板 / 变体 / 增量 / 转台 / 绑定 / 形态键实测 3 组 + 对话式黄金样例。

## 对话式黄金样例（照这个节奏走）

> 铁律：有图/需求 → 同一回合先出**规格确认卡**并停等（用户说过「直接做 / 不用确认」才免门）；确认后同一回合做到交付，拿到 `BUILD_SUMMARY` 才算执行。

### 样例 0 · 填好的规格确认卡（照这个形状输出）

```
【规格确认卡 · 智能手表】
① 对象：银色圆角方形智能手表 + 淡紫编织表带，正面朝相机悬浮
② 关键尺寸/比例（估）：表壳宽 40 × 高 46 × 厚 11.8 mm（估）· 表带环高 ≈ 1.9 倍表壳高 · 表冠直径 ≈ 8.6 mm
③ 待确认（给默认值，可改）：
  - 壳体厚度：默认 11.8 mm（备选 10 / 12.5）
  - 表带颜色：默认 淡紫 #7d7fc2（备选 奶白 / 墨黑）
  - 屏幕内容：默认 骑行数据（56:27.18 / 219 / 16:58 / 91 RPM）
④ 回「按默认开」即可开工，或直接改数字（例：壳体厚 11.8→10）
```

### 例 1 · 一句话、无图
- **用户**：用 blender-3d-builder 搭一个圣诞礼物堆，蓝白配色
- **AI**：`state → check → selftest` 自检 + 状态卡 → 写 8–15 行规格 → 发**规格确认卡**（对象／尺寸 5–8 项／待确认 2–3 项）→ 用户回「按默认开」
- **执行**：`python <技能目录>/scripts/run_build.py --template gift-stack --name gifts --out-dir <工作区>/gift-stack-demo --variants classic,ice`
- **验收**：`CHECK_REPORT` pass · `VARIANTS_DONE ok=2/2` · `gifts_sheet.png` 拼图 · `GLB_CHECK` ok
- **交付**：`file_upload` 预览图内嵌 + 列 `.blend / .png / .glb / _package.zip` + 「要改细节直接发『改款：…』」

### 例 2 · 给参考图
- **用户**：[附图] 按这张图做一个 3D 模型
- **AI**：读图 1 次 → 规格确认卡（估的尺寸标「估」，最不确定的 2–3 项带默认值放「待确认」）→ 用户确认
- **执行**：`python <技能目录>/scripts/run_build.py build_<name>.py --name <name> --out-dir <工作区>/<name>-demo --ref <参考图> --timeout 420`
- **验收**：`CHECK_REPORT` + `REVIEW_PAIR` 并排拼图 + `COLOR_COMPARE`（≥0.5 为宜）；硬表面加 `D.compare_reference(iou_min=0.75)`（IoU <0.75 或宽高比偏差 >8% 不交付）
- **交付**：同上；并说明「单图＝概念/展示级」边界

### 例 3 · 改款（交付后的二次修改）
- **用户**：改款：壳体厚度再收窄 15%
- **AI**：看上次 `build_<name>.py` / `<name>_scene.blend` → 回「改款方案」小卡（部件 / 方向 / 幅度 / 输出到 `<工作区>/<name>-v2/`）等确认
- **执行**：改脚本顶部常量重跑，或 `run_build.py edit_x.py --name <name>-v2 --out-dir <工作区>/<name>-v2 --from-blend <上次 _scene.blend>`（不写 `B.reset()`）
- **验收 / 交付**：同上；说明改了哪里、幅度、原目录未动

### 例 4 · 扩产物（按需）
- **用户**：再来个转台动画 / 摆个挥手姿势看看
- **执行**：`B.turntable_glb(name, out_dir)` → `<name>_turntable.glb`；或 `R.apply_pose(arm, "wave")` + `R.animate(arm, [(1,"rest"),(14,"wave"),(42,"rest")])` → `scene.frame_set(14)` → `B.finish(...)`

### 例 5 · 首次部署缺插件（降级）
- **用户**：用 blender-3d-builder 搭个马克杯
- **AI**：`check` → 缺 b3d_bridge 插件（状态卡 B：还差几步）→ 本地 `setup --yes`（不联网、不问）→ 启动 Blender → `selftest` 过 → 状态卡 A → 规格确认卡推进建模

### 例 6 · 用中掉线（降级）
- **用户**：继续把刚才的小夜灯做完
- **AI**：`check`（服务离线）→ `launch --wait 90` → `selftest` → 重发状态卡 → 用已有 build 脚本重跑 → `BUILD_SUMMARY` 交付（不当作首次部署）

### 例 7 · 没装 Blender 本体（先问再装）
- **用户**：用 blender-3d-builder 搭个马克杯
- **AI**：`check` → 缺 Blender 本体（状态卡 B：还差几步，未通过项是 Blender）→ 一句问：winget 自动装（需联网、几分钟）还是官网手动装 → 用户选「winget 自动装」→ `setup --yes`（装 Blender + 本地装 b3d_bridge）→ `selftest` 过 → 状态卡 A → 规格确认卡推进建模
- 对照：Blender 已装、只缺插件时不要问，直接 `setup --yes`（见例 5）；用户说不想联网 → 给 [安装文档](installation.md) 手动步骤并停

## 触发语句 → 流程速查

| 用户说 | 走哪条 |
|---|---|
| 只选中技能没写需求（「请使用「blender-3d-builder」技能…：」） | 开场 `state → check → selftest` → 状态卡 → 只问一句“发我一张图或一句话描述即可” |
| 「用 Blender 搭一个… / 按这张图做个 3D 文件」 | 开场自检 → 规格确认卡 → 建模 → 验收 → 交付 |
| 「改款：… / 太宽太厚太小」 | 改款方案卡 → 改常量重跑或 `--from-blend` → 新目录 `<name>-v2/` |
| 「加个转台 / 多视角 / 绑骨 / 形态键」 | 交付阶段加对应产物（`turntable_glb` / `views="three"` / `b3d_rig` / 形态键） |
| 「刚才那个换个蓝色 / 导出 FBX / 再来个角度」 | 多轮指代：按改款或扩展走，先找上次交付的脚本与产物，不重新问需求 |
| 「建个模 / 出张渲染图 / 摆个 3D 小人儿」 | 口语近义＝触发：照常开场自检 → 规格确认卡 → 建模 |
| 「按图做 3D，顺便排张海报」 | 多意图：3D 归本技能，海报交对应能力（交付物含 3D 文件就触发） |
| 「让这张图转起来」 / 「要个能旋转的 3D 模型」 | 前者是转台视频（图生视频，不触发）；后者要 3D 文件才触发 |
| 「让模特穿上这件试试 / 换个模特」 | 服装试穿 / 换装，不触发 3D 建模 |
| 只要 2D 图或视频、只问安装、要生产纸样 | 不触发建模：说明边界 → 给对应能力 / 安装文档 |

## 错误示范 → 正确做法（评审高频扣分）

| 错误示范 | 正确做法 |
|---|---|
| 只回“好的，马上开始搭建”，没有脚本也没有 `BUILD_SUMMARY` | 写出 `build_<name>.py` → `run_build.py` 跑到 `BUILD_SUMMARY` 回执才算执行 |
| 有图/需求就直接开建，跳过规格确认卡 | 先发 6–10 行规格确认卡并停等（用户说过「直接做 / 不用确认」才免门） |
| 照图看完就承诺“1:1 毫米级还原 / 可直接生产” | 一句话边界（单图＝概念/展示级）＋ 给概念级交付；生产版型要纸样/多视图/尺寸 |
| 没装 Blender 就直接 `setup --yes`（会静默 winget 装大软件） | 先问一句「winget 自动装还是官网手动装」，同意后再 `setup --yes` |
| 用户说不想联网 / 没网，还反复劝安装 | 给 [安装文档](installation.md) 的手动步骤，本轮到此为止，等用户装好再继续 |
| 照图说“和官方一模一样 / 正品 / 官方同款” | 只说概念示意：「外观近似，不代表与品牌官方产品一致」 |

## 三组基础样例（手写建模）

三组样例都在同一台机器上完整跑通过：**连接插件 → 搭建 → 渲染 → 存 .blend → 导 .glb**（历史产物目录名：`blender-demo/`、`robot-demo/`、`kitten-demo/`；产物不随包分发）。

> 注：以下三组为早期手写脚本口径（helper 名如 `add_limb` / `_grow_fur` / `add_sphere`），仅作造型思路与参数参考；当前落地请用 `b3d_lib` 公共库 + `run_build.py`（见上面「对话式黄金样例」与 playbook §5）。

| # | 样例 | 输入 | 规模 | 主要手法 | 分辨率 | 产物 |
|---|---|---|---|---|---|---|
| 1 | 服装人台（dress form） | 一句话需求（无参考图） | 8 个对象：人台 + 支杆 + 底座 + 地面 + 3 灯 + 相机 | 17 环椭圆放样 + Subsurf(2) + Noise→Bump 亚麻材质；金属杆/圆台 Bevel；EEVEE 渲染 | 1080×1350 | `dressform_scene.blend` / `dressform_preview.png` / `dressform.glb` |
| 2 | CORA 机器人 | 自己想的造型（无参考图） | 62 个对象：57 个 CORA_ 部件 + 3 灯 + 相机 + 地面 | 圆角盒 + 球 + 杆 + 锥组合；白壳/珊瑚/石墨/发光青 4 类材质；挥手姿势；发光圆台 | 1080×1350 | `cora_robot_scene.blend` / `cora_robot_preview.png` / `cora_robot.glb` |
| 3 | 长毛 Q 版暹罗小猫 | 参考图（950×975，白底 3D 渲染风） | 70 个网格部件 + 3 个毛发 Curves 对象（45,290 根毛）+ 3 灯 + 相机 + 地面 | 看图拆特征（重点色/大头/大圆眼/粉鼻/胡须/三角耳）→ 球/杆/锥/管搭建 → 3 轮视觉迭代 → 毛发曲线系统 → 腮红高光 | 1200×1200 | `kitten_scene.blend` / `kitten_preview.png` / `kitten.glb` |

## 样例 1：服装人台（放样躯干）

- **关键尺寸**：躯干 z 0.70–1.585 m；腰围半径 0.126×0.090、臀 0.184×0.131、肩 0.150×0.082；底座 R 0.25、杆 R 0.020。
- **材质**：亚麻 (0.70, 0.62, 0.50) rough 0.88 + Noise(260)→Bump(0.12)；支杆金属 metallic 1.0 rough 0.32。
- **可调参数**：`profile` 各环的 (z, rx, ry) 改胖瘦/高矮；换材质颜色即换面料观感；相机 `lens`/位置改构图。
- **验证点**：渲染图里人台-支杆-底座连接正常，无穿模；`.blend` 可直接打开继续编辑。

## 样例 2：CORA 机器人（圆角角色）

- **结构**：头（圆角盒 0.34×0.30×0.28）+ 黑色面屏 + 两只发光眼 + 嘴线 + 耳盘 + 天线；躯干圆角盒 0.44×0.26×0.34 + 胸板发光条 + 双按钮灯；背包 + 散热槽；球关节（肩/肘/腕/髋/膝/踝）+ 圆柱四肢 + 两指钳手；圆台 + 发光环。
- **姿势**：+X 侧手臂举起挥手（肩 (0.265,0,1.105)→肘 (0.465,-0.02,1.275)→腕 (0.55,-0.055,1.50)），另一侧自然下垂；用 `add_limb(p1,p2,…)` 直接给关节坐标即可换姿势。
- **可调参数**：shell/coral/glow 三组色值即换配色主题；`OUT_DIR` 与名字前缀（CORA_）换新角色。
- **验证点**：57 个部件命名清晰可单独修改；EEVEE 渲染 1080×1350；GLB 约 1.2 MB。

## 样例 3：长毛 Q 版暹罗小猫（参考图 → 毛茸茸）

- **读图结论**：奶油白底 + 巧克力重点色（面罩/耳外/前腿下段与爪/后爪团/尾巴）+ 粉鼻 + 大圆眼星点高光 + “w” 微笑 + 白胡须；头占整体约一半；蛋形躯干、短前腿、坐姿正面。
- **迭代轨迹（照实记录）**：
  1. 初版：整体成形但尾巴上翘贴脸、嘴型呆、整体发灰 → 尾巴改贴地绕身、嘴改微笑弧线、调光
  2. 加绒：先试“尖刺毛簇”被指出像刺猬 → 改**圆润毛球**（脸颊 3 团/侧、胸口 3 团、尾尖毛球）+ 腮红 + 眼神光加大 + sheen/边缘光
  3. 长毛：接入**毛发曲线系统** 45,290 根（奶油/巧克力/摩卡三色），波浪下垂、脸部留空；再加密棕色区到 45,290（尾 6500、后爪 750/侧等）
- **可调参数**：`_grow_fur(对象名, 根数, 毛长, 毛色类)`；毛长 0.042–0.070、密度、droop 1.5 / wave_amp 0.32；换毛色改 `KIT_FurCream/Choc/Mocha`。
- **验证点**：渲染图中眼/鼻/嘴/腮红清晰；`.blend` 3.9 MB 含毛发曲线；GLB 只含底模与 13 个材质（不含毛）。

## 复用检查清单（换新对象时照此走）

1. 开场门槛：`state → check → selftest` → 状态卡（有图/需求同一回合继续）
2. 写出 8–15 行建模规格（部件 / 形状尺寸 / 位置 / 材质）
3. 规格确认门：出规格确认卡 → 等「按默认开 / 确认」或改数（说过「直接做」才免门）
4. 选现成配方：圆角盒 / 球 / 杆 / 锥 / 管 / 放样 / 毛发曲线，或 `--template`
5. `run_build.py` 跑：影棚三件套（灯、相机、地面）+ EEVEE + 三文件输出 + `BUILD_SUMMARY` + `CHECK_REPORT`
6. 渲染回看 → 对照参考图列问题 → 一次改完重跑（≤3 轮）
7. 交付：预览图 + 文件清单 + 边界说明 + 可继续方向（要改走「改款：…」）

---

## 新增已验证样例（2026-12-24.13 · 模板 / 变体 / 增量 / 转台 / 对照）

| 样例 | 工作区产物 | 命令 | 规模 | 结果 |
|---|---|---|---|---|
| gift-stack 变体 ×2 | `gift-stack-demo/classic/`、`gift-stack-demo/ice/`、`gift-stack-demo/gifts_sheet.png` | `run_build.py --template gift-stack --name gifts --out-dir ... --variants classic,ice` | 每变体 76 obj / 72 meshes / 9 材质 | 两变体 CHECK pass、GLB ok(410 KB)、拼图 1070×540、`VARIANTS_DONE ok=2/2` |
| cake-diorama 模板 + 参考验收 | `cake-template-demo/`（含 `cake_tpl_review_pair.png`） | `run_build.py --template cake-diorama --name cake_tpl --out-dir ... --ref ref/image.png` | 102 obj / 98 meshes / 9 材质 | CHECK pass、GLB 646,752 B、`REVIEW_PAIR` + `COLOR_COMPARE score=0.4556`（模板配色比参考图更冷，提示可调 THEMES） |
| 增量修改 + 断点快照 + 转台动画 | `cake-edit-demo/`（`cake_edit_turntable.glb` 等 6 文件）、`~/.blender-3d-builder/checkpoints/cake_tpl_before_edit.blend` | `run_build.py edit_cake_tpl.py --name cake_edit --out-dir ... --from-blend cake-template-demo/cake_tpl_scene.blend --views none` | 102→109 obj（挪 GiftA + 新增 1 个礼物盒） | CHECK pass、GLB 671,236 B、快照 284 KB、转台 GLB 672,904 B（animations:1 → TT_Pivot，children 104） |

说明：`edit_cake_tpl.py` 在本次工作区根目录，可当 `--from-blend` 增量脚本范本（不写 `B.reset()`，`B.find` 定位、`B.checkpoint` 快照、`B.world()+B.frame_scene` 重新取景、`B.finish` 输出到新目录、`B.turntable_glb` 出动画）。

## 新增已验证样例（2026-12-24.14 · 骨骼绑定 / 姿态库 / 形态键动画）

| 样例 | 工作区产物 | 命令 | 规模 | 结果 |
|---|---|---|---|---|
| rig-mannequin（骨骼+姿态库） | `rig-mannequin-demo/`；`rig-pose-variants/{wave,cheer}/` + `rig_pose_sheet.png` | `run_build.py --template rig-mannequin --name rig_demo --out-dir ...`；`--variants wave,cheer --views none` | 33 对象 = 28 meshes + 骨架(19 骨) + 3 灯 + 相机；27 部件 `bind_bone` | CHECK pass（subject_frac 0.126 / edge 0.113）、GLB 281,160 B：`skins:1` joints 19、`animations:1` 57 通道（19 骨×T/R/S）；两姿态变体 + 拼图 1070×540 |
| morph-blob（形态键动画） | `morph-blob-demo/` | `run_build.py --template morph-blob --name blob_demo --out-dir ...` | 5 对象（身体+五官 join 成 `MB_Blob`，2 个形态键 Squash/Stretch，底座等） | CHECK pass（subject_frac 0.208）、GLB 194,236 B：4 primitives 带 targets、`targetNames=['Squash','Stretch']`、`animations:1` 通道 `weights`（32 采样 0.042–1.333 s）、`morph=true` |
| 蒙皮实测（探针脚本） | — | `probe_skin.py`（工作区根目录） | 1344 顶点手臂圆柱 × 2 | 自动权重成功：max_disp 0.200；nearest 回退：max_disp 0.274；`bind_bone` 世界位置差 0.0 |

姿态符号约定（实测）：rx+ 抬臂 / 脊柱前倾 / 腿后摆；rz+ 左臂后摆、右臂前摆；腿前摆 rx−；肘/膝弯曲 rx+。改姿态后可 `R.probe(arm)` 核对手/脚/头世界坐标，或跑 `tests/test_rig.py` 防回归。

