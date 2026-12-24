# GroomLab（待接入，Apache-2.0）

- 上游：https://github.com/thekesslereffect/groomlab
- 许可：Apache-2.0；许可原文 `third_party_licenses/groomlab-LICENSE.txt`，NOTICE `third_party_licenses/groomlab-NOTICE.txt`
- 是什么：头发 / 皮毛 / 羽毛系统。Tonic 风格的分层引导毛 + Yeti 风格程序化图（scatter / interpolate / multi-level clump / noise / curl）；C++ 独立核心，Maya 插件、独立 app、**Blender add-on**、Python 模块、C API、无头 CLI 都是薄层；同一份 `.groom` 可在各端打开。能力还包括：毛发/羽毛/鳞片、风与抖动、Arnold/RenderMan/V-Ray 渲染及 Alembic/USD 导出、游戏用发片卡 + LOD + 烘焙贴图、Unreal/Unity/glTF strands。
- 下载：https://www.getgroomlab.com （README 称 free for any use，see License）
- 当前状态（本仓库）：**仅登记许可与来源，未收录源码、未编译、未接入 Blender 运行时**。
- 接入前置（待办，[?] 需实测确认）：
  1. 按上游 `BUILDING.md` / `CMakePresets.json` 构建 Windows 版（C++17 工具链；看是否提供预编译发布包 `https://www.getgroomlab.com`）。
  2. 将 Blender add-on（`hosts/` 下 Blender 薄层）安装到 Blender 5.3.1 并验证 `import` / 绑定 `.groom`。
  3. 在技能包加 `b3d_detail.groomlab(...)` 包装与 build 约定（角色/动物毛发阶段使用）。
- 用途定位：机器人/硬表面用不上；毛发、绒毛、羽毛类角色与生物模型才启用。
