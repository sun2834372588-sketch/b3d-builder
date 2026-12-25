# 三组已验证样例

三组样例都在同一台机器上完整跑通过：**连接插件 → 搭建 → 渲染 → 存 .blend → 导 .glb**，
产物分别保存在本次工作区的 `blender-demo/`、`robot-demo/`、`kitten-demo/` 三个目录里。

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

1. 写出 8–15 行建模规格（部件/形状尺寸/位置/材质）
2. 选现成配方：圆角盒 / 球 / 杆 / 锥 / 管 / 放样 / 毛发曲线
3. 影棚三件套（灯、相机、地面）+ EEVEE + 三文件输出 + BUILD_SUMMARY
4. 渲染回看 → 对照参考图列问题 → 一次改完重跑（≤3 轮）
5. 交付：预览图 + 文件清单 + 边界说明 + 可继续方向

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

