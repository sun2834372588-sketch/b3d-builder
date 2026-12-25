# cake-diorama 模板

圣诞蛋糕雪地小景：蛋糕体 + 糖霜滴落裙边（128 段放样）+ 2 棵 4 层波浪圣诞树（带雪帽/彩灯）+ 3 个礼物盒 + 雪堆 + 发光糖球。

- 运行：`run_build.py --template cake-diorama --name my_cake --out-dir "<工作区>/my_cake"`（默认出 3 张多视角 + zip）
- 主题：`--variants classic,ice,gold`（或设 env `B3D_VARIANT`）；改色改顶部 `THEMES`
- 可调：`drops`（糖霜滴落的角度/长度/宽度）、`K.tree(...)` 的 `h/base_r/phase/z0`、礼物盒 `K.gift_box(...)` 的 `w/d/h/yaw/z0`
- 实测（Blender 5.3.1，EEVEE 48 samples，1200×1200）：102 个对象 / 98 meshes / 9 材质，渲染 ~1.6 s，GLB 646,752 B，`CHECK_REPORT verdict=pass`
