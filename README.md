# b3d-builder — StyleWork「blender-3d-builder」技能包 + 自研 b3d_bridge + 精细度增强

> 仓库当前为 **私有（PRIVATE）**；公开前需确认 StyleWork 技能包发布授权与品牌声明。

自有代码 MIT；第三方许可见 `THIRD_PARTY_NOTICES.md`。本目录可直接 `git init` 成独立仓库。

## 目录

```
b3d-builder-repo/
├─ LICENSE                      自有代码 MIT
├─ THIRD_PARTY_NOTICES.md       第三方来源 / 版本 / 许可清单
├─ README.md
├─ skill/                       当前 StyleWork blender-3d-builder 技能包快照（rules_version 2026-12-24.18）
│  ├─ SKILL.md                  含「硬表面 build 约定（PracticalSwan hard-surface MIT 改写）」
│  ├─ CHANGELOG.md / manifest.json
│  ├─ references/               含 playbook.md「参考图剪影比对（compare_reference）」及 vendor/ 第三方技能副本
│  └─ scripts/
│     ├─ b3d_bridge.py          自研 Blender 插件（v1.1.0，可接替 mcp-for-blender）
│     ├─ b3d_detail.py          精细度工具总入口（11 个工具）
│     ├─ fine/                  EL4CTEO MIT 脚本 + reference_compare.py（自有 MIT）
│     └─ b3d_lib.py / run_build.py / blender_env.py / blender_rpc.py / mailbox.py ...
├─ skills/
│  ├─ hard-surface/             PracticalSwan/Agentic-Skills 的 hard-surface 技能（MIT）
│  └─ blender-image-to-3d/      majidmanzarpour/blender-game-skills 的 blender-image-to-3d 技能（MIT）
├─ third_party_licenses/
│  ├─ groomlab-LICENSE.txt      Apache-2.0
│  └─ groomlab-NOTICE.txt
└─ third_party/groomlab/README.md   状态与接入计划（尚未编译进 Blender）
```

## 核心能力

### 1. 硬表面 build 约定（PracticalSwan `hard-surface` MIT 改写）
已写入 `skill/SKILL.md` 的「硬表面 build 约定」一节：先参考后建模、体块顺序、倒角分级与 `apply_stack`、紧固件阵列、不得省结构、展示级出图、参考比对阈值。

### 2. `D.compare_reference(...)`（自有 MIT：`scripts/fine/reference_compare.py`）
参考图（或自备掩码）与当前模型剪影对比：IoU + 包围盒宽高比 + 4 格对比板（参考 | 参考剪影 | 模型剪影 | 叠图）。

```python
import b3d_detail as D
r = D.compare_reference(ref=r"<REF_IMAGE_PATH>", objects=["KIT_Body", "KIT_Head"],
                        iou_min=0.75, aspect_tol=0.08, out_dir=r"<OUT_DIR>", tag="hero")
# r: ok, pass, verdict, iou, iou_min, aspect_ref, aspect_model, aspect_delta, aspect_tol,
#    ref_source, ref_bbox, model_bbox, camera, board, hint
```
- 参考剪影来源优先级：`mask=`（白=主体）> 图像 alpha > 边缘泛洪抠纯色背景（`bg_tol=0.06`）。
- 模型剪影：Workbench `FILM_TRANSPARENT` 渲染（按 `objects` 临时隐藏其它网格），渲完恢复相机/引擎/分辨率。
- 判定：`iou >= iou_min` 且 `aspect_delta <= aspect_tol` 才 `pass`，否则 `hint` 报告偏差。
- 实测（Blender 5.3.1）：自比对 `iou 0.9768 → pass`；把方体 Z 压到 0.35 后 `iou 0.7195 / aspect_delta 0.2529 → fail`。

### 3. 精细度工具（`D.*`，`scripts/fine/`，EL4CTEO MIT + 自有）
`apply_stack`、`gn_builder`、`turntable`、`camera_frame`、`smart_material`、`bake_maps`、`qa_check`、`auto_retopo`、`uv_pack`、`texel_density`、`compare_reference`。

### 4. 硬表面细节积木 `b3d_hardsurface.py`（自有 MIT）
`HS.annulus / HS.flange_ring`（法兰环+均匀半球铆钉）、`HS.bolt_ring`（径向/平面螺栓圈）、`HS.collar_stack`（环箍叠层）、`HS.hex_cap`（六角帽）；在 build 脚本里 `import b3d_hardsurface as HS` 直接调用，详见 `skill/references/playbook.md`「b3d_hardsurface 硬表面积木」。

### 5. GroomLab（Apache-2.0，待接入）
来源 https://github.com/thekesslereffect/groomlab —— 毛发/绒毛/羽毛系统（C++ 核心 + Maya/独立 app/Blender add-on）。已登记许可与 NOTICE；需要 CMake 构建（含 Blender 薄层），本轮未编译/未接入；详见 `third_party/groomlab/README.md`。

## 同步与维护

```
python tools/sync_skill.py --check   # 检查仓库快照 skill/ 是否落后于 StyleWork 技能包
python tools/sync_skill.py           # 同步并打印 ADDED / CHANGED / REMOVED
```

## 许可
- 自有代码：MIT（根 `LICENSE`）。
- 第三方：MIT（EL4CTEO、PracticalSwan、majidmanzarpour、TripoSR）、Apache-2.0（GroomLab）；详见 `THIRD_PARTY_NOTICES.md`。

### 6. 参考照片抠图 	ools/ref_mask.py（自有 MIT；系统 Python + numpy + opencv-python）
把非纯色背景（网格墙/照片）转成白底黑身剪影 mask 供 D.compare_reference(mask=...) 使用，并输出规格用比例数字：
`python tools/ref_mask.py <REF_IMAGE> --out <MASK_PNG> --preview <PNG> [--rect x0,y0,x1,y1 | --margin 0.06,0.01] [--iters 5] [--fill-holes]`
输出 `REF_MASK {"ok":true,"mask":"...","image_size":[868,1162],"bbox":[136,32,774,1150],"aspect":0.5707,"fill":0.5638,"fg_pct":39.87,"seconds":2.65}`（实测用户参考图：OpenCV GrabCut，2.65 s）。
注意：这张参考的左侧暗部对比过低，GrabCut 只拿到亮部主连通域（漏左侧暗面），所以该 mask 只适合粗指标（bbox/aspect）；要精确剪影仍建议透明底参考图或手工修 mask。
- 实测（robo_dome_scene.blend，57 网格，相机 Cam）：用 GrabCut mask 跑 `D.compare_reference` → `iou 0.5107, aspect_ref 0.5707, aspect_model 0.6683, aspect_delta 0.1711 → fail`（hint: 模型偏宽/偏矮；另注意 GrabCut 漏参考照左侧暗部，IoU 为偏保守值）。GrabCut 的 kmeans 初始化有随机性，已 `cv2.setRNGSeed(1234)` 固定。
- 兼容方式（不需要任何下载模型 / 不依赖 rembg·u2net）：	ools/ref_mask.py（系统 Python 的 numpy + opencv-python，离线、约 2.6 s）用 OpenCV GrabCut 出初始掩码，再以 `--symmetrize` 沿主体中轴镜像并联合补回暗部；实测参考照 `fg_pct 44.93%、fill 0.6353、bbox [136,32,774,1150]`。非对称或复杂场景请用透明底参考图/手工 mask。不使用 u2net.onnx。
