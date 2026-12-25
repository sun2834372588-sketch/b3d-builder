# morph-blob 模板

软糖小人（粉色椭圆身体 + 眼睛高光 + 嘴 + 底座）：身体与五官 join 成一个网格 `MB_Blob` → 加两个形态键 `Squash`（z>0.42 的上半部压扁变宽）/ `Stretch`（拉高变细）→ `animate_shape_keys` 打权重关键帧（帧 1/8/16/24/32，24 fps：静止 → 压扁 → 静止 → 拉高 → 静止）。

- 运行：`run_build.py --template morph-blob --name my_blob --out-dir "<工作区>/my_blob"`
- 变体：`--variants squash,stretch,rest`（`B3D_VARIANT` 决定预览定格帧：8 / 24 / 1）
- 实测：5 对象、CHECK pass（subject_frac 0.208 / edge 0.19）、GLB 194,236 B：1 mesh / 4 primitives 每个都带 `targets`、`extras.targetNames=['Squash','Stretch']`、`animations:1` 通道 `weights`（32 个采样，0.042–1.333 s）；`BUILD_SUMMARY.morph=true`
- 注意：`B.finish` 检测到场景里有形态键时会自动改用 `export_apply=False`（否则 glTF 导出器会丢 morph target；代价是该 GLB 里未应用的倒角修改器不烘焙——需要倒角就先把修改器 apply 掉再加形态键）
