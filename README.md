# b3d-builder — StyleWork「blender-3d-builder」技能包 + 自研 b3d_bridge

在 StyleWork 里用参考图或一句需求驱动本机 Blender 建模：**规格确认 → 搭建 → 客观验收 → 交付 `.blend` / `.glb` / 渲染图 / 多视角 / 动画 → 改款**。

- 自有代码 MIT（`LICENSE`）；第三方来源与许可见 `THIRD_PARTY_NOTICES.md`。
- 本仓库 `skill/` 目录 = StyleWork 技能包 `blender-3d-builder` 的镜像快照，当前 **`version 1.1.10` / `rules_version 2026-12-25.11`**（同步方法见「同步与维护」）。

## 它是什么

`blender-3d-builder` 是一个 StyleWork 技能（Skill）：读参考图 / 一句描述 → 发「规格确认卡」→ 本机 Blender 自动建模 → 客观验收（渲染质检 / 剪影比对 / 主色比对 / GLB 校验 / 全量 QA）→ 交付可编辑工程与模型 → 支持「改款：…」二次修改、模板与批量变体。

## 功能总览

| 模块 | 内容 |
|---|---|
| 建模基础 | `skill/scripts/b3d_lib.py`：box / cyl / cone / sphere / torus / limb / tube / loft / prism / text（中文自动字体）；材质、三灯影棚、自动取景；规格驱动 `apply_spec`；形态键 `add_shape_key` / `animate_shape_keys`；增量 `open_blend` / `find` / `checkpoint` / `import_asset`；转台动画 `turntable_glb` |
| 精细度工具 | `skill/scripts/b3d_detail.py` → `fine/`（EL4CTEO MIT + 自有）：`apply_stack`（倒角栈）、`gn_builder`、`turntable`、`camera_frame`、`smart_material`、`bake_maps`、`qa_check`、`auto_retopo`、`uv_pack`、`texel_density`、`compare_reference`（剪影 IoU + 宽高比 + 对比板） |
| 硬表面与剪影 | `skill/scripts/b3d_hardsurface.py`（法兰环 / 螺栓圈 / 环箍 / 六角帽 / 素环）；`skill/scripts/ref_mask.py`（参考照抠剪影 mask：GrabCut + `--symmetrize` / `--axis`，需系统 Python + numpy + opencv） |
| 骨骼 / 姿态 / 形态键 | `skill/scripts/b3d_rig.py`：19 骨人形骨架、刚体绑定 `bind_bone` / 蒙皮 `bind_skin`、姿态库（rest / relaxed / wave / cheer / point / bow / run + 用户 poses.json）、关键帧 `animate`；形态键与权重动画（GLB 带 skin / animation / morph target） |
| 模板与变体 | `skill/templates/`：`cake-diorama`、`gift-stack`、`rig-mannequin`、`morph-blob`（`run_build.py --template <名>`；`--variants a,b,c` 批量变体 + 序号角标拼图） |
| 质检 / 验收 | `check_render.py`（渲染图指标）、`glb_check.py`（GLB 结构）、`color_compare.py`（主色比对）、`review_pair.py` / `contact_sheet.py`（并排 / 网格拼图 `--badge`）、`compare_reference`、`qa_check` |
| 运行 / 运维 | `b3d_bridge.py` 自研 Blender 插件（token 鉴权、主线程队列、多端口回退，可接替 mcp-for-blender）、`blender_rpc.py`、`blender_env.py`（部署 / 自检 / 启动）、`run_build.py`（一键执行 + 状态埋点 + 自恢复）、`status_page.py`（127.0.0.1:8765 实时状态页，st-1.2 多会话 tasks 注册表 + owner 级 reset）、`selfcheck.py`（9 步自检）、`tools/backup.py` |
| 规则 / 文档 | `skill/SKILL.md`（主规则）+ `skill/references/playbook.md`（细节手册）+ `installation.md` / `examples.md` / `spec_template.json`；评测样例 `evals/evals.json` |
| 测试 | `skill/tests/`：43 个纯 Python 单测（`python tests/run_tests.py`） |

## 快速开始

**环境**：Blender 5.x；Windows 10/11（脚本以 Windows 路径 / PowerShell 为主）；Python 3.9+（StyleWork 托管 Python 可用；`ref_mask.py` 需系统 Python + numpy + opencv-python）。

1. 将 `skill/` 作为 StyleWork 技能安装（或按 `skill/SKILL.md` 的说明手动使用）。
2. 自检：`python skill/scripts/selfcheck.py` → 期望 `SELFCHECK_OK`（首次会安装随包 `b3d_bridge` 插件并启动 Blender：`blender_env.py setup --yes`）。
3. 跑模板：`python skill/scripts/run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my-gifts"`。

更多规则与坑清单见 `skill/SKILL.md`、`skill/references/playbook.md`。

## 目录

```
b3d-builder-repo/
├─ LICENSE                      自有代码 MIT
├─ THIRD_PARTY_NOTICES.md       第三方来源 / 版本 / 许可清单
├─ README.md
├─ skill/                       技能包镜像（version 1.1.10 / rules_version 2026-12-25.11；含 LICENSE.md / THIRD_PARTY_NOTICES.md）
│  ├─ SKILL.md / CHANGELOG.md / manifest.json
│  ├─ references/               playbook.md、installation.md、examples.md、spec_template.json、blender-socket-protocol.md
│  ├─ templates/                cake-diorama / gift-stack / rig-mannequin / morph-blob
│  ├─ tests/                    43 个单测
│  ├─ tools/backup.py
│  └─ scripts/                  b3d_bridge.py、b3d_lib.py、b3d_detail.py（fine/）、b3d_rig.py、b3d_hardsurface.py、
│                               b3d_parts.py、run_build.py、status_page.py、ref_mask.py、contact_sheet.py、
│                               color_compare.py、check_render.py、glb_check.py、blender_env.py、selfcheck.py…
├─ skills/                      上游第三方技能原文（PracticalSwan hard-surface、majidmanzarpour blender-image-to-3d；MIT）——仅仓库保留，skill/ 快照自 v1.1.6 起不再内置（ZIP 条目 ≤100 上限）
├─ third_party_licenses/        groomlab-LICENSE.txt（Apache-2.0）、groomlab-NOTICE.txt
├─ third_party/groomlab/README.md   状态与接入计划（未编译进 Blender）
└─ tools/                       sync_skill.py（快照同步 / 漂移检查）、ref_mask.py（同 skill 内脚本）、api_push.py 等维护脚本
```

## 核心能力（细化）

### 1. 硬表面 build 约定（PracticalSwan `hard-surface` MIT 改写）
已写入 `skill/SKILL.md` 的「硬表面 build 约定」一节：先参考后建模、体块顺序、倒角分级与 `apply_stack`、紧固件阵列、不得省结构、展示级出图、参考比对阈值；以及 2026-12-24.19 补的 QA/材质三坑（`qa_check` 默认全量、`transform_apply(scale=True)`、`smart_material` 别用于 100% 凸圆柱环）。

### 2. `D.compare_reference(...)`（自有 MIT：`skill/scripts/fine/reference_compare.py`）
参考图（或自备掩码）与当前模型剪影对比：IoU + 包围盒宽高比 + 4 格对比板（参考 | 参考剪影 | 模型剪影 | 叠图）。

```python
import b3d_detail as D
r = D.compare_reference(ref=r"<REF_IMAGE_PATH>", objects=["KIT_Body", "KIT_Head"],   # objects 只传主体网格
                        iou_min=0.75, aspect_tol=0.08, out_dir=r"<OUT_DIR>", tag="hero")
# r: ok, pass, verdict, iou, iou_min, aspect_ref, aspect_model, aspect_delta, aspect_tol,
#    ref_source, ref_bbox, model_bbox, camera, board, hint
```
- 参考剪影来源优先级：`mask=`（白=主体）> 图像 alpha > 边缘泛洪抠纯色背景（`bg_tol=0.06`）。
- 模型剪影：Workbench `FILM_TRANSPARENT` 渲染（按 `objects` 临时隐藏其它网格），渲完恢复相机/引擎/分辨率。
- 判定：`iou >= iou_min` 且 `aspect_delta <= aspect_tol` 才 `pass`，否则 `hint` 报告偏差。
- 实测（Blender 5.3.1）：自比对 `iou 0.9768 → pass`；把方体 Z 压到 0.35 后 `iou 0.7195 / aspect_delta 0.2529 → fail`。
- **时机**：compare 放在 `B.finish(...)` 之前；若 finish 之后再测，先 `B.camera_at(同参)` 重设相机再比（`B.finish` 的 views 会改相机 → 直接比得到假数据）。

### 3. 精细度工具（`D.*`，`skill/scripts/fine/`，EL4CTEO MIT + 自有）
`apply_stack`、`gn_builder`、`turntable`、`camera_frame`、`smart_material`、`bake_maps`、`qa_check`、`auto_retopo`、`uv_pack`、`texel_density`、`compare_reference`。

### 4. 硬表面细节积木 `b3d_hardsurface.py`（自有 MIT）
`HS.annulus / HS.flange_ring`（法兰环+均匀半球铆钉）、`HS.bolt_ring`（径向/平面螺栓圈）、`HS.collar_stack`（环箍叠层）、`HS.hex_cap`（六角帽）；在 build 脚本里 `import b3d_hardsurface as HS` 直接调用，详见 `skill/references/playbook.md`「b3d_hardsurface 硬表面积木」。

### 5. 参考照片抠图 `ref_mask.py`（自有 MIT；`skill/scripts/ref_mask.py` 与 `tools/ref_mask.py` 同源）
把非纯色背景（网格墙 / 照片）转成白底黑身剪影 mask 供 `D.compare_reference(mask=...)` 用，并输出规格用比例数字（系统 Python + numpy + opencv-python；**Windows 用 `py -3`**，其他系统用 `python3`）：

```bash
py -3 skill/scripts/ref_mask.py <REF_IMAGE> --out mask.png --preview preview.png \
      [--symmetrize [--axis X]] [--rect x0,y0,x1,y1 | --margin 0.06,0.01] [--iters 5] [--fill-holes] [--max-side N]
```

- 输出 `REF_MASK {"ok":true,"mask":"...","image_size":[868,1162],"bbox":[136,32,774,1150],"aspect":0.5707,"fill":0.6353,"fg_pct":44.93,"seconds":2.64}`。
- `--symmetrize`：正视对称产品照（机器人 / 手表等）的左侧暗面常被 GrabCut 漏检 → 掩码沿主体竖直中轴镜像并集补回暗侧（`--axis X` 可手动指定中轴）。实测用户参考照：不开 fg 39.87% / fill 0.5638 → 开 `--symmetrize` fg **44.93%** / fill **0.6353**（2.64 s）；`cv2.setRNGSeed(1234)` 固定随机种子 → 同图两次跑字节一致。**非对称物体不要开 `--symmetrize`**。
- 其余实测：手表参考（587×560）aspect 1.0203 / fill 0.7377 / fg 44.93%（0.57 s，剪影干净）；万字纹饰件参考（743×693）aspect 1.4529 / fill 0.6731 / fg 29.34%，圆环外圈有白边残留 → 调 `--rect` / `--iters` / `--fill-holes` 或手画 mask。
- 退化情况（未开 `--symmetrize` 且参考暗部对比低）：GrabCut 只拿到亮部主连通域（漏左侧暗面），该 mask 只适合粗指标；要精确剪影用透明底参考图或手工 mask。不依赖 rembg / u2net（不下载模型；`opencv-python` 即可）。

### 6. GroomLab（Apache-2.0，待接入）
来源 https://github.com/thekesslereffect/groomlab —— 毛发/绒毛/羽毛系统（C++ 核心 + Maya/独立 app/Blender add-on）。已登记许可与 NOTICE；需要 CMake 构建（含 Blender 薄层），当前未编译/未接入；详见 `third_party/groomlab/README.md`。

## 同步与维护

```
python tools/sync_skill.py --check   # 检查仓库快照 skill/ 是否落后于 StyleWork 技能包（需 STYLEWORK_SKILL_DIR 或 --src）
python tools/sync_skill.py           # 同步并打印 ADDED / CHANGED / REMOVED
```

## 许可

- 自有代码：MIT（根 `LICENSE`；`skill/LICENSE` 同源）。
- 第三方：MIT（EL4CTEO、PracticalSwan、majidmanzarpour、TripoSR 仅登记）、Apache-2.0（GroomLab 已登记未接入）；详见 `THIRD_PARTY_NOTICES.md` 与 `third_party_licenses/`。

## 反馈

遇到技能包的问题（装不上 / 跑报错 / 规则不对）：加 QQ **198038087** 反馈。
