# THIRD-PARTY NOTICES

本仓库自有代码以 MIT 许可发布（见根目录 `LICENSE.md`）。下列第三方组件按其原始许可收录或登记；所有原始版权与许可文本保留在各自目录 / `third_party_licenses/`。

## 1. 直接收录（Vendored）

| 组件 | 来源 | 许可 | 收取版本 / 日期 | 本仓库位置 |
|---|---|---|---|---|
| EL4CTEO/blender-skills 的 10 个脚本 + 共享 `_bpyx.py` | https://github.com/EL4CTEO/blender-skills | **MIT**（许可文本：`scripts/fine/LICENSE.md`） | main @ 2026-12-22，commit `04fbfe6f4e93a9c9df623144e4ba64e43645a58b`（拉取 2026-12-24） | `skill/scripts/fine/`：`_bpyx.py`、`apply_stack.py`、`auto_retopo.py`、`bake_maps.py`、`camera_frame.py`、`gn_builder.py`、`qa_check.py`、`smart_material.py`、`texel_density.py`、`turntable.py`、`uv_pack.py` |
| PracticalSwan/Agentic-Skills — `hard-surface` 技能（SKILL.md + references/） | https://github.com/PracticalSwan/Agentic-Skills （front-matter author: https://github.com/arjun988） | **MIT**（上游 `skills/hard-surface/LICENSE`；随包副本已于 v1.1.6 移除） | main @ 2026-12-14，commit `e6ef69b22da3c299ab7cec254b5162d78bb6ca17`，拉取 2026-12-24；版本 v2.1 | （技能包内副本已于 v1.1.6 移除）改编后的 build 约定并入 `SKILL.md`「硬表面 build 约定」 |
| majidmanzarpour/blender-game-skills — `blender-image-to-3d` 技能（SKILL.md + scripts/references/assets/evals） | https://github.com/majidmanzarpour/blender-game-skills | **MIT**（上游 `skills/LICENSE.upstream`；随包副本已于 v1.1.6 移除） | main @ 2026-12-03，commit `f5a1a73aad4a75911185df76dcafd60b1a506c6d`，拉取 2026-12-24 | （技能包内副本已于 v1.1.6 移除） |

> 注：`hard-surface`、`blender-image-to-3d` 两份上游参考副本，因服务端发布前校验的 ZIP 条目上限（≤100，文件 + 目录）已于 v1.1.6 移出技能包；如需查阅请直接访问上表 GitHub 仓库。

## 2. 已登记、待（或可选）接入

| 组件 | 来源 | 许可 | 状态 | 许可文本 |
|---|---|---|---|---|
| thekesslereffect/groomlab（毛发/绒毛 C++ 核心 + Maya/独立/Blender 薄层） | https://github.com/thekesslereffect/groomlab | **Apache-2.0**（+ NOTICE） | 已收许可与 NOTICE（上游 main commit `596391487a37e20f6216fed06666a637609be96e`，2026-12-14）；尚未编译/未接入 Blender 运行时（需 CMake 构建；作为后续头发/绒毛阶段的可选组件） | `third_party_licenses/groomlab-LICENSE.txt`、`third_party_licenses/groomlab-NOTICE.txt`；说明见 `third_party/groomlab/README.md` |
| VAST-AI-Research/TripoSR（图生 3D） | https://github.com/VAST-AI-Research/TripoSR | **MIT** | 可选，未收录代码；仅作独立图生 3D 工具 | — |

## 3. 自有代码（MIT，随根目录 LICENSE.md）

- `scripts/fine/reference_compare.py`（参考图剪影比对：IoU + 宽高比 + 对比板 + mask_out）
- `scripts/b3d_hardsurface.py`（硬表面细节积木：annulus / flange_ring / bolt_ring / collar_stack / hex_cap）
- `tools/sync_skill.py`（技能包 → 仓库快照同步与漂移检查）
- `b3d_detail.py` 中 `compare_reference` 包装
- `b3d_bridge.py`、`mailbox.py` 及 `skill/` 快照内其余自有脚本（b3d_lib.py、run_build.py、smoke_test.py、blender_env.py、blender_rpc.py、check_render.py、status_page.py、selfcheck.py 等由 StyleWork blender-3d-builder 团队维护的部分）

## 4. 未收录的评估对象（仅供记录，不在本仓库）

Dalizi2026/lizi-pbr-skill（CC BY-NC-SA 4.0 + 禁止倒卖附加条款）、Tencent-Hunyuan/Hunyuan3D-2 / 2.1（腾讯混元 3D 社区许可，含地域限制）、saferbayram/agsb3d（PyPI 0.1.0a4，Apache-2.0 AND GPL-3.0-or-later）、AIGODLIKE/Bbrush、LightHelper、Colorista（无许可文件）、neurospiritus/roomicon（GPL-3.0）、hsab/GrowthNodes（GPL-3.0、2023 年停更）、AIGODLIKE/RollLux（GPL-3.0，作为外部已装插件）、hlorus/CAD_Sketcher（GPL-3.0，外部可选）、nortikin/sverchok（GPL-3.0，外部可选）、microsoft/TRELLIS.2（MIT，外部 GPU 工具）、BlenderKit/Blendkit（GPL-2.0，外部资产库）、ifBars/blender-agent-studio（MIT，仅借鉴其参考比对思路并自行实现 `reference_compare.py`）。
