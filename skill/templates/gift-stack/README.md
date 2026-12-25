# gift-stack 模板

圆台展台（双层 + 金属饰边）+ 6 个倒角礼物盒（堆叠，带十字丝带与蝴蝶结）+ 16 颗六角螺栓环。

- 运行：`run_build.py --template gift-stack --name my_gifts --out-dir "<工作区>/my_gifts"`
- 变体：`--variants classic,ice,gold,pastel` → 输出 `<out-dir>/<v>/<name>_<v>_preview.png` + 自动拼 `<out-dir>/<name>_sheet.png`
- 可调：顶部 `THEMES`（每主题 5 个盒色 + 2 个丝带色）、`boxes` 表 `(name, x, y, w, d, h, z0, yaw, box_idx, rib_idx)` 可增删盒位
- 实测：每个变体 76 个对象 / 72 meshes / 9 材质，GLB 410 KB；`--variants classic,ice` 两个变体 CHECK 均 pass，拼图 1070×540
