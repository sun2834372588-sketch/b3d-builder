# references/vendor — 第三方上游参考（MIT）

> **只作离线参考，不要逐篇读**（加起来 ~300 KB，会占上下文）。需要时按「何时读」只看对应的 1–2 篇。
> 这些是上游原文；**执行规则以 `SKILL.md` + `references/playbook.md` 为准**，冲突时以它们为准。

| 目录 | 上游 | 许可 | 规模 | 何时读 |
|---|---|---|---|---|
| `hard-surface/` | PracticalSwan/Agentic-Skills · `hard-surface`（author arjun988） | MIT（`hard-surface/LICENSE`） | ~50 KB：`SKILL.md` + 12 篇参考（倒角/布尔/命名/面数预算/参考图比对清单…） | 做机器人 / 机械 / 工业品 / 道具等硬表面时查细则 |
| `blender-image-to-3d/` | majidmanzarpour/blender-game-skills · `blender-image-to-3d` | MIT（`blender-image-to-3d/LICENSE.upstream`） | ~170 KB：`SKILL.md` + `assets/build_template.py` + 7 脚本（review_render / validate / roundtrip / world_gate / export_delivery / compose_review / init_master / bake_maps）+ 4 篇参考 + `evals/evals.json` | 需要「参考图→3D」流程细则、验收/交付清单、类目与绑定动画说明时（主链路已被 `b3d_lib` / `b3d_detail` 覆盖） |

仅登记未入库：`GroomLab`（Apache-2.0）—— 待后续接入，本目录暂无文件。

## 我们的适配
- `SKILL.md`「硬表面 build 约定」= hard-surface 7 条的压缩版（7 条全文在 playbook「硬表面 / 展示级出图」）
- `scripts/fine/apply_stack.py` `gn_builder.py` `turntable.py` `camera_frame.py` 等 = EL4CTEO/blender-skills 的 MIT 子集（`scripts/fine/LICENSE`）
- `scripts/fine/reference_compare.py` = 本技能自有 MIT 模块（吸收 hard-surface「参考图比对」思路的剪影 IoU 版本）
