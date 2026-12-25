# templates/ · 参数化场景模板

每个模板 = `build.py`（完整可跑场景，参数在顶部 / THEMES / boxes 表）+ 本 README 风格的说明。
都用 `run_build.py --template <名字>` 跑（自动注入 `B3D_SCRIPTS_DIR` / `B3D_NAME` / `B3D_OUT_DIR` / `B3D_VARIANT`，并预先把 scripts 目录加入 `sys.path`）：

```bash
# 单跑
python <技能目录>/scripts/run_build.py --template cake-diorama --name my_cake --out-dir "<工作区>/my_cake"
# 批量变体（读 env B3D_VARIANT 切主题；逐个输出到 <out-dir>/<v>/ 并自动拼 _sheet.png）
python <技能目录>/scripts/run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my_gifts" --variants classic,ice,gold,pastel
```

| 模板 | 内容 | 变体主题 `--variants` | 用到的公共件 |
|---|---|---|---|
| `cake-diorama` | 圣诞蛋糕雪地小景：蛋糕体 + 糖霜滴落放样 + 2 棵分层圣诞树 + 3 个礼物盒 + 雪堆 + 糖球 | classic / ice / gold | `b3d_parts.tree` `gift_box` `b3d_lib.loft` |
| `gift-stack` | 圆台底座 + 6 个礼物盒堆叠 + 六角螺栓环 | classic / ice / gold / pastel | `b3d_parts.gift_box` `bolt_ring` |
| `rig-mannequin` | 可摆姿势的小人台：19 骨人形骨架 + 27 个部件刚体绑定（`bind_bone`）+ 姿态库关键帧动画 rest→姿态→cheer→rest，GLB 带 skin + 动画 | 预览姿态 wave / cheer / point / bow / run / relaxed | `b3d_rig.skeleton` `bind_bone` `animate` `probe` `b3d_lib` |
| `morph-blob` | 软糖小人：五官 join 进身体 → 形态键 Squash/Stretch → 权重关键帧动画，GLB 带 morph targets + weights 动画 | 预览帧 squash / stretch / rest | `b3d_lib.add_shape_key` `animate_shape_keys` |

## 自己改模板 / 新建模板

- 复制 `cake-diorama/build.py` 到 `templates/<新名字>/build.py`，改顶部 `THEMES` + 部件调用即可（别改开头那 12 行环境读取）。新模板不用改 `run_build.py` 就能 `--template <新名字>`。
- 想从已有成品继续改（不重跑整份）：`run_build.py edit_x.py --from-blend "<工作区>/my_cake/my_cake_scene.blend"`，脚本里不写 `B.reset()`，直接 `B.find("前缀")` 定位部件、改 `o.location / o.scale / material`，再 `B.finish(...)`（详见 playbook「增量修改」）。
- 模板使用注意：`--from-blend` 时模板开头的 `B.reset()` 会清掉刚载入的场景 → 增量脚本请自己写（不要套模板）；模板开头的 `B.reset()` 仅用于从零搭建。
