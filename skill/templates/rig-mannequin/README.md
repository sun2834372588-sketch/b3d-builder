# rig-mannequin 模板

可摆姿势的小人台：19 骨人形骨架（`b3d_rig.humanoid_bones`，T-pose 朝 -Y）+ 27 个部件全部 `bind_bone` 刚体绑到对应骨骼 + 姿态库关键帧动画（帧 1 rest → 14 `<姿态>` → 28 cheer → 42 rest，24 fps，frame_end 48，预览渲染定格在帧 14）。

- 运行：`run_build.py --template rig-mannequin --name my_rig --out-dir "<工作区>/my_rig"`
- 变体：`--variants wave,cheer,point`（`B3D_VARIANT` = 定格姿态名；内置 rest/relaxed/wave/cheer/point/bow/run + `~/.blender-3d-builder/poses.json` 用户姿态）
- 改动作：改 `R.animate(arm, [(1,"rest"), (14,POSE_NAME), (28,"cheer"), (42,"rest")], fps=24, frame_end=48)`；换造型改 `R.humanoid_bones(height=…)` 与 `parts` 表
- 实测（Blender 5.3.1 / EEVEE 48 samples / 1200×1200）：33 对象（28 meshes + 骨架 + 3 灯 + 相机）、6 材质、CHECK pass（subject_frac 0.126 / edge 0.113）、GLB 281,160 B：`skins:1`（joints 19）、`animations:1`（57 通道 = 19 骨 × translation/rotation/scale）；`--variants wave,cheer` 两变体成功 + 拼图 1070×540
